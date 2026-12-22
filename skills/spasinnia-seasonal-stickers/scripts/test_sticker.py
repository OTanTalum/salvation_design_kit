import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from guide import guide
from sticker import ASSETS, C, HANDLE, SIZE, URL, geometry, layout, palette, render, verify
from waves import add_waves, curve, settings


class StickerTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.art = Path(folder.name) / "art.png"
        self.out = Path(folder.name) / "sticker.png"

    def test_layout_guide(self):
        first = guide(seed=1)
        self.assertNotEqual(first.tobytes(), guide(seed=2).tobytes())
        self.assertEqual(first.tobytes(), guide(seed=1).tobytes())
        _, _, margin = geometry(URL)
        for seed in (1, 2, 379):
            field = np.asarray(guide(seed=seed)).min(axis=2)
            self.assertEqual(field[C-margin:C+margin, C-margin:C+margin].min(), 255)
            matrix, step, caption = layout(field, URL, HANDLE)
            self.assertAlmostEqual(len(matrix)*step/SIZE, .54, delta=.005)
            left, top, right, bottom = caption[-1]
            self.assertTrue(.50 <= (right-left)/SIZE <= .53)
            self.assertEqual(field[top:bottom, left:right].min(), 255)

    def test_variants(self):
        seeds, designs = set(), set()
        for color, url in [("#a13515", URL), ("#a13515", URL),
                           ("#3087ad", "https://example.org/")]:
            guide(url, color=color, seed=3).save(self.art)
            render(self.art, self.out, url)
            with Image.open(self.out) as image:
                self.assertEqual(image.size, (SIZE, SIZE))
                self.assertEqual(image.getpixel((0, 0))[3], 0)
                self.assertTrue(verify(image, url))
                self.assertGreater(float(image.info["logo_scale"]), 0)
                self.assertEqual(int(image.info["caption_width"]) > 0, url == URL)
                data = np.asarray(image)[C-560:C+560, C-560:C+560, :3]
                ink = data[data.max(axis=2) < 210]
                self.assertGreater(len(np.unique(ink[:, 0])), 12)
                self.assertEqual(ink.mean(axis=0).argmax(), 0 if url == URL else 2)
                rows, cols = np.where(data.max(axis=2) < 210)
                for axis in (rows, cols):
                    self.assertEqual(axis.max() + axis.min(), 1119)
                    self.assertTrue(.52 <= (np.ptp(axis)+1)/SIZE <= .55)
                seeds.add(image.info["seed"])
                designs.add(data.tobytes())
        self.assertEqual(len(seeds), 3)
        self.assertEqual(len(designs), 3)

    def test_winter_artwork(self):
        render(ASSETS / "winter-art.webp", self.out,
               inks=["#103F35", "#087350", "#298E9D"])
        with Image.open(self.out) as image:
            self.assertTrue(verify(image, URL))
            self.assertFalse(verify(image, "https://example.org/"))
            width = int(image.info["qr_width"])
            self.assertTrue(.52 <= width / SIZE <= .55)
            self.assertTrue(.50 <= int(image.info["caption_width"])/SIZE <= .53)
            self.assertGreater(float(image.info["logo_scale"]), 0)
            half = width//2
            margin = half + 4*int(image.info["module_px"])
            roi = np.asarray(image)[C-margin:C+margin, C-margin:C+margin, :3]
            ring = np.ones(roi.shape[:2], dtype=bool)
            ring[margin-half:margin+half, margin-half:margin+half] = False
            self.assertGreaterEqual(roi[ring].min(), 204)

    def test_compact_and_print_spacing(self):
        art = ASSETS / "winter-compact.webp"
        for compact in (True, False):
            render(art, self.out, compact=compact)
            with Image.open(self.out) as result:
                self.assertTrue(verify(result, URL, (SIZE, 512, 320, 256)))
                info = result.info
                half = int(info["qr_width"])//2
                gap = int(info["clearance_px"])
                margin = half + gap
                field = np.asarray(result)[:, :, :3].min(axis=2)
                area = field[C-margin:C+margin, C-margin:C+margin].copy()
                area[gap:-gap, gap:-gap] = 255
                self.assertGreaterEqual(area.min(), 204)
                if compact:
                    self.assertEqual(info["layout"], "compact")
                    self.assertAlmostEqual(2*half/SIZE, .54, delta=.005)
                    self.assertLess(gap, .02*SIZE)
                    for edge in ("top", "left", "right"):
                        self.assertLess(float(info["gap_"+edge].rstrip("%")), 7)
                else:
                    self.assertEqual(info["layout"], "print")
                    self.assertEqual(gap, 4*int(info["module_px"]))

    def test_compact_guide(self):
        field = np.asarray(guide(seed=15, compact=True)).min(axis=2)
        _, _, margin = geometry(URL, compact=True)
        self.assertEqual(field[C-margin:C+margin, C-margin:C+margin].min(), 255)
        matrix, step, _ = layout(field, URL, HANDLE, compact=True)
        self.assertAlmostEqual(len(matrix)*step/SIZE, .54, delta=.005)

    def test_clearance(self):
        for point in ((C, C), (C, C+490), (C, C+660)):
            frame = guide(seed=7)
            ImageDraw.Draw(frame).ellipse((*point, point[0]+12, point[1]+12), fill="red")
            frame.save(self.art)
            with self.assertRaises(ValueError):
                render(self.art, self.out)
            self.assertFalse(self.out.exists())
        frame = guide(seed=7)
        ImageDraw.Draw(frame).ellipse((C+645, C, C+660, C+20), fill="red")
        frame.save(self.art)
        render(self.art, self.out)
        with Image.open(self.out) as result:
            self.assertLess(int(result.info["qr_width"]), SIZE*.54)
            self.assertGreaterEqual(int(result.info["qr_width"]), SIZE*.50)
            self.assertEqual(result.getpixel((C+650, C+10))[:3], (255, 0, 0))
            self.assertTrue(verify(result, URL))

    def test_custom_label_and_invalid_input(self):
        field = np.full((SIZE, SIZE), 255, dtype=np.uint8)
        self.assertIsNone(layout(field, URL, "")[-1])
        self.assertIsNotNone(layout(field, "https://example.org/", "Події церкви")[-1])
        with self.assertRaises(ValueError):
            layout(field, URL, "Занадто довгий рядок " * 8)
        Image.new("RGB", (600, 400), "white").save(self.art)
        with self.assertRaises(ValueError):
            render(self.art, self.out)

    def test_palette_keeps_leaf_colours(self):
        colors = palette(Image.new("RGB", (256, 256), "#8BAE21"))
        for red, green, blue in colors:
            self.assertGreater(green, red)
            self.assertGreater(red, blue)

    def test_waves_follow_the_kit(self):
        geometry, colors = settings()
        snapshot = json.loads((ASSETS / "waves.json").read_text(encoding="utf-8"))
        self.assertEqual(snapshot, {"geometry": geometry, "colors": colors})
        path = list(curve(geometry["points"]))
        self.assertEqual(len(geometry["opacity"]), 3)
        self.assertEqual(path[::400], list(map(tuple, geometry["points"][::3])))
        page = Image.new("RGB", (512, 512), colors["deep_blue"])
        add_waves(page)
        data = np.asarray(page)
        self.assertTrue(np.array_equal(data, data[:, ::-1]))
        self.assertTrue(np.all(data[128:384, 128:384] == data[256, 256]))
        self.assertTrue(np.any(data[256, :32] != data[256, 256]))

    def test_themes(self):
        for theme in ("waves", "spring", "christmas"):
            for compact in (True, False):
                with self.subTest(theme=theme, compact=compact):
                    render(None, self.out, theme=theme, compact=compact)
                    with Image.open(self.out) as image:
                        info = image.info
                        self.assertEqual(info["theme"], theme)
                        self.assertGreater(float(info["logo_scale"]), 0)
                        self.assertTrue(verify(image, URL, (SIZE, 512, 320, 256)))
                        self.assertEqual(image.getpixel((0, 0))[3], 0)
                        if not compact:
                            self.assertEqual(int(info["clearance_px"]), 4*int(info["module_px"]))
                        if theme == "spring":
                            edge = C-int(info["qr_width"])//2
                            step = int(info["module_px"])
                            area = slice(edge+2*step, edge+5*step)
                            r, g, b = np.asarray(image)[area, area, :3].mean(axis=(0, 1))
                            self.assertGreater(r, g)
                            self.assertGreater(r, b)
