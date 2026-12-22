"""Compose a circular sticker from a square seasonal wreath."""
import argparse
import random
import secrets
from pathlib import Path

import numpy as np
import qrcode
import zxingcpp
from PIL import Image, ImageDraw, ImageFont, ImageOps, PngImagePlugin

ASSETS = Path(__file__).resolve().parents[1] / "assets"
URL = "https://www.instagram.com/salvation_church.rv/"
SIZE = 2048
C = SIZE // 2


def palette(art, rng):
    pixels = np.asarray(art.resize((160, 160)), dtype=float)
    colors = pixels[(pixels.max(2) < 240) | (np.ptp(pixels, axis=2) > 45)]
    if not len(colors):
        colors = np.array([[65, 65, 65]])
    # Keep sampled hues, cap brightness for contrast on white.
    def ink(color, limit):
        return tuple((color * min(1, limit / max(1, color.max()))).astype(int))
    return [ink(rng.choice(colors), limit) for limit in (83, 125, 112)]


def verify(image, url):
    for size in (SIZE, 512):
        rgb = Image.new("RGB", image.size, "white")
        rgb.paste(image, mask=image.getchannel("A"))
        code = zxingcpp.read_barcode(np.asarray(rgb.resize((size, size)).convert("L")),
                                     formats=zxingcpp.BarcodeFormat.QRCode)
        if not code or code.text != url:
            return False
    return True


def render(source, output, url=URL, label="@salvation_church.rv"):
    seed = secrets.randbits(64)
    rng = random.Random(seed)
    art = ImageOps.fit(Image.open(source).convert("RGBA"), (SIZE, SIZE))
    base = Image.new("RGB", art.size, "white")
    base.paste(art, mask=art.getchannel("A"))
    inks = palette(base, rng)
    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_H, border=0)
    qr.add_data(url)
    matrix = qr.get_matrix()
    n = len(matrix)
    step = 1080 // n // 2 * 2
    if step < 10:
        raise ValueError("Використай коротше посилання")
    half = n * step // 2
    margin = half + 4 * step
    draw = ImageDraw.Draw(base)
    draw.rounded_rectangle((C-margin, C-margin, C+margin, C+margin), 42, "white")
    if label:
        font = ImageFont.truetype(str(ASSETS / "Montserrat-Bold.ttf"), 64)
        y = C + margin + 49
        width = int(draw.textlength(label, font=font)) // 2 + 26
        if width**2 + (y+50-C)**2 > (C-32)**2:
            raise ValueError("Скороти підпис")
        draw.rounded_rectangle((C-width, y-49, C+width, y+49), 42, "white")
        draw.text((C, y), label, inks[0], font, anchor="mm")
    draw.ellipse((12, 12, SIZE-13, SIZE-13), outline="#e6e1db", width=4)
    mask = Image.new("L", base.size)
    ImageDraw.Draw(mask).ellipse((0, 0, SIZE-1, SIZE-1), fill=255)
    base.putalpha(mask)
    for logo, styled in [(True, True), (False, True), (False, False)]:
        result = base.copy()
        draw = ImageDraw.Draw(result)
        for row, line in enumerate(matrix):
            for col, dark in enumerate(line):
                if dark:
                    x, y = C-half+col*step, C-half+row*step
                    color = rng.choice(inks) if styled else inks[0]
                    draw.rounded_rectangle((x, y, x+step-1, y+step-1),
                                           step//6 if styled else 0, color)
        if logo:
            radius = half // 6
            draw.ellipse((C-radius, C-radius, C+radius, C+radius), "white")
            mark = Image.open(ASSETS / "logo-mark-black.png").getchannel("A")
            mark = mark.crop(mark.getbbox())
            mark.thumbnail((int(radius*1.35), int(radius*1.35)))
            result.paste(inks[0], (C-mark.width//2, C-mark.height//2,
                                   C-mark.width//2+mark.width, C-mark.height//2+mark.height), mark)
        if verify(result, url):
            meta = PngImagePlugin.PngInfo()
            meta.add_text("seed", str(seed))
            result.save(output, "PNG", pnginfo=meta, dpi=(300, 300))
            print(f"seed={seed} logo={logo} styled={styled} url={url}")
            return
    raise ValueError("QR не зчитується. Зміни фон або скороти URL.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("art")
    parser.add_argument("output")
    parser.add_argument("--url", default=URL)
    parser.add_argument("--label")
    args = parser.parse_args()
    options = {} if args.label is None and args.url == URL else {"label": args.label or ""}
    render(args.art, args.output, args.url, **options)
