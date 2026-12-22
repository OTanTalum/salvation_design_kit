import tempfile
import unittest
from pathlib import Path

from PIL import Image
from sticker import C, SIZE, URL, render, verify


class StickerTest(unittest.TestCase):
    def test_variants(self):
        with tempfile.TemporaryDirectory() as folder:
            art = Path(folder) / "art.png"
            out = Path(folder) / "result.png"
            seeds, designs = set(), set()
            for color, url in [("#a13515", URL), ("#a13515", URL),
                               ("#3087ad", "https://example.org/")]:
                Image.new("RGB", (128, 128), color).save(art)
                render(art, out, url, "@salvation_church.rv" if url == URL else "")
                with Image.open(out) as image:
                    self.assertEqual(image.size, (SIZE, SIZE))
                    self.assertEqual(image.getpixel((0, 0))[3], 0)
                    self.assertTrue(verify(image, url))
                    seeds.add(image.info["seed"])
                    designs.add(image.crop((C-500, C-500, C+500, C+500)).tobytes())
            self.assertEqual(len(seeds), 3)
            self.assertEqual(len(designs), 3)
