import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw
import numpy as np
from guide import guide
from sticker import C, SIZE, URL, render, verify


class StickerTest(unittest.TestCase):
    def test_variants(self):
        with tempfile.TemporaryDirectory() as folder:
            art = Path(folder) / "art.png"
            out = Path(folder) / "result.png"
            seeds, designs = set(), set()
            for color, url in [("#a13515", URL), ("#a13515", URL),
                               ("#3087ad", "https://example.org/")]:
                guide(url, color=color).save(art)
                render(art, out, url, "@salvation_church.rv" if url == URL else "")
                with Image.open(out) as image:
                    self.assertEqual(image.size, (SIZE, SIZE))
                    self.assertEqual(image.getpixel((0, 0))[3], 0)
                    self.assertTrue(verify(image, url))
                    self.assertGreater(float(image.info["logo_scale"]), 0)
                    data = np.asarray(image)[C-560:C+560, C-560:C+560, :3]
                    ink = data[data.max(axis=2) < 210]
                    self.assertGreater(len(np.unique(ink[:, 0])), 12)
                    self.assertEqual(ink.mean(axis=0).argmax(), 0 if url == URL else 2)
                    if url == URL:
                        rows, cols = np.where(data.max(axis=2) < 210)
                        for axis in (rows, cols):
                            self.assertEqual(axis.max() + axis.min(), 1119)
                            self.assertTrue(.52 <= (np.ptp(axis)+1)/SIZE <= .55)
                    seeds.add(image.info["seed"])
                    designs.add(image.crop((C-500, C-500, C+500, C+500)).tobytes())
            self.assertEqual(len(seeds), 3)
            self.assertEqual(len(designs), 3)

    def test_clearance(self):
        with tempfile.TemporaryDirectory() as folder:
            art = Path(folder) / "art.png"
            out = Path(folder) / "out.png"
            for point in ((C, C), (C, C+680)):
                frame = guide()
                ImageDraw.Draw(frame).ellipse((*point, point[0]+12, point[1]+12), fill="red")
                frame.save(art)
                with self.assertRaises(ValueError):
                    render(art, out)
                self.assertFalse(out.exists())
            Image.new("RGB", (600, 400), "white").save(art)
            with self.assertRaises(ValueError):
                render(art, out)
