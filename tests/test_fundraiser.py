import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw
from tools.compose import Poster, build_prompts, render_output

ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads((ROOT / 'spasinnia-config.json').read_text())
TEXTS = {'title': 'Збір на генератор', 'recipient': 'Для центру допомоги',
         'description': 'Резервне живлення', 'fundraising_goal': '80 000 грн'}


class FundraiserTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)
        self.photo = self.dir / 'photo.png'
        Image.new('RGB', (1200, 800), '#606553').save(self.photo)
        # Raster fixture for compositing only; deliberately not a scannable code.
        self.qr = self.dir / 'qr.png'
        fixture = Image.new('RGB', (99, 99), 'white')
        ImageDraw.Draw(fixture).rectangle((12, 12, 86, 86), fill='black')
        fixture.save(self.qr)

    def poster(self, fmt='4:5', texts=None, **extra):
        spec = {'preset': 'fundraiser', 'format': fmt,
                'background': str(self.photo), 'texts': dict(TEXTS if texts is None else texts),
                'out': str(self.dir / (fmt.replace(':', 'x') + '.png'))}
        spec.update(extra)
        return Poster(spec, CONFIG)

    def test_route_precedes_volunteer(self):
        rules = CONFIG['event_router']['rules']
        ids = [r['preset'] for r in rules]
        self.assertLess(ids.index('fundraiser'), ids.index('volunteer'))
        self.assertEqual(CONFIG['presets']['volunteer']['layout'], 'photo_panel')

    def test_adaptive_text_and_goal(self):
        full = self.poster()
        short = self.poster(texts={'title': 'Збір'})
        self.assertGreater(short.layout_geometry()['photo'][3], full.layout_geometry()['photo'][3])
        self.assertNotIn('goal_label', short.texts)
        self.assertEqual(full.texts['goal_label'], 'Ціль збору')
        self.assertGreater(full.style('fundraising_goal')['size'], full.style('recipient')['size'])

    def test_formats_and_qr_default(self):
        for fmt, dims in [('4:5', (1080, 1350)), ('9:16', (1080, 1920)),
                          ('1:1', (1080, 1080)), ('16:9', (1920, 1080))]:
            with self.subTest(fmt=fmt):
                poster = self.poster(fmt, qr_code=str(self.qr))
                report = render_output(poster)
                with Image.open(report['out']) as im:
                    self.assertEqual(im.size, dims)
                with Image.open(report['preview_320']) as im:
                    self.assertEqual(im.width, 320)
                metrics = report['layout_metrics']
                self.assertEqual(metrics['qr_included'], fmt == '16:9')
                self.assertGreaterEqual(metrics['body_utilization'], .55)
                self.assertLessEqual(metrics['body_utilization'], 1.02)
                self.assertGreaterEqual(metrics['body_bbox'][0], .06 * dims[0])
                self.assertLessEqual(metrics['body_bbox'][2], .94 * dims[0])
                if fmt == '9:16':
                    self.assertGreaterEqual(metrics['body_bbox'][1], .12 * dims[1])
                    self.assertLessEqual(metrics['body_bbox'][3], .83 * dims[1])
                if fmt == '16:9':
                    self.assertLess(metrics['body_bbox'][3], metrics['qr_bbox'][1])
                    self.assertFalse(metrics['qr_scan_verified'])
                self.assertFalse(any('виходить за межі' in w for w in report['warnings']), report['warnings'])

    def test_explicit_qr_policy(self):
        self.assertFalse(self.poster('16:9', qr_code=str(self.qr), show_qr=False)._qr_path)
        self.assertTrue(self.poster('4:5', qr_code=str(self.qr), show_qr=True)._qr_path)
        self.assertIn('QR запитано, але файл не знайдено', self.poster(show_qr=True).warnings)
        invalid = self.dir / 'invalid.png'
        Image.new('RGB', (99, 50), 'white').save(invalid)
        poster = self.poster('16:9', qr_code=str(invalid))
        self.assertFalse(poster._qr_path)
        self.assertTrue(any('QR не додано' in warning for warning in poster.warnings))

    def test_legacy_volunteer(self):
        p = Poster({'preset': 'volunteer', 'format': '4:5', 'texts': {'title': 'Волонтерство'}}, CONFIG)
        self.assertEqual(p.layout_geometry()['photo'][3], .5)
        self.assertEqual(p.layout_geometry()['anchor'], 'top')

    def test_prompt_all(self):
        spec = {'preset': 'fundraiser', 'format': 'all', 'config': str(ROOT / 'spasinnia-config.json'),
                'texts': TEXTS, 'prompt_scene': 'a generator in a workshop'}
        jobs = build_prompts(spec)
        self.assertEqual([j['format'] for j in jobs], CONFIG['formats']['production'])
        self.assertTrue(all('no text, graphics, or QR codes' in j['prompt'] for j in jobs))


if __name__ == '__main__':
    unittest.main()
