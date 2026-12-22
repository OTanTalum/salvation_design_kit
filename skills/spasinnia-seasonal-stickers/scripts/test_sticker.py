import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from guide import guide
from sticker import ASSETS, C, HANDLE, SIZE, URL, geometry, layout, render, verify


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
