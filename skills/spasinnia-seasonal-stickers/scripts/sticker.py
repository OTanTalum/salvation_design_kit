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


def palette(art):
    pixels = np.asarray(art.resize((256, 256)), dtype=float)
    y, x = np.indices(pixels.shape[:2])
    rim = pixels[np.hypot(x-127.5, y-127.5) > 84]
    chroma = np.ptp(rim, axis=1)
    colors = rim[chroma > max(20, np.percentile(chroma, 75))]
    if not len(colors):
        colors = np.array([[65., 65., 65.]])
    # Cluster similar pigments by hue, preserving minority accents.
    import colorsys
    bins = {}
    for color in colors:
        hue = colorsys.rgb_to_hsv(*(color / 255))[0]
        bins.setdefault(round(hue * 12) % 12, []).append(color)
    groups = sorted(bins.values(), key=len, reverse=True)
    inks = []
    for group in groups[:4]:
        rgb = np.median(group, axis=0)
        rgb *= min(165 / rgb.max(), 94 / (rgb @ [0.299, 0.587, 0.114]))
        inks.append(tuple(map(int, rgb)))
    return inks


def wash(width, inks, rng):
    # Layer broad wet washes, smaller blooms and paper grain.
    gen = np.random.default_rng(rng.getrandbits(64))

    def noise(n):
        field = gen.standard_normal((n, n)).astype("float32")
        return np.asarray(Image.fromarray(field).resize((width, width),
                                                       Image.Resampling.BICUBIC))

    mix = noise(6) + .32 * noise(22)
    pigment = np.broadcast_to(np.array(inks[0], dtype=float), (width, width, 3))
    for i, color in enumerate(inks[1:]):
        weight = np.clip((mix if i == 0 else noise(6)) - .45*i, 0, 1)[..., None]
        pigment = pigment * (1-weight) + weight * color
    density = .92 + .12*noise(15) + .08*noise(60) + .04*noise(width)
    return Image.fromarray((pigment * density.clip(.62, 1.15)[..., None]).astype("uint8"))


def painted_code(matrix, step, inks, rng):
    n = len(matrix)
    size = n * step
    mask = Image.new("L", (size, size))
    pen = ImageDraw.Draw(mask)
    markers = [(0, 0), (n-7, 0), (0, n-7)]
    for j, row in enumerate(matrix):
        for i, dark in enumerate(row):
            if not dark or any(a <= i < a+7 and b <= j < b+7 for a, b in markers):
                continue
            x, y = i*step, j*step
            pen.rounded_rectangle((x, y, x+step-1, y+step-1), step//3, 255)
            if i and row[i-1]:
                pen.rectangle((x-step//2, y, x+step//2, y+step-1), 255)
            if j and matrix[j-1][i]:
                pen.rectangle((x, y-step//2, x+step-1, y+step//2), 255)
    for a, b in markers:
        for k, value in enumerate((255, 0, 255)):
            pen.rounded_rectangle(((a+k)*step, (b+k)*step,
                                   (a+7-k)*step-1, (b+7-k)*step-1),
                                  step*(4-k)//4, value)
    return wash(size, inks, rng), mask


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
    side = round(SIZE * .92)
    art = ImageOps.fit(Image.open(source).convert("RGBA"), (side, side))
    base = Image.new("RGB", (SIZE, SIZE), "white")
    base.paste(art, ((SIZE-side)//2,)*2, mask=art.getchannel("A"))
    inks = palette(base)
    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_H, border=0)
    qr.add_data(url)
    matrix = qr.get_matrix()
    n = len(matrix)
    step = round(540 / n) * 2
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
    paint, stencil = painted_code(matrix, step, inks, rng)
    for scale in (.245, .19, 0):
        result = base.copy()
        draw = ImageDraw.Draw(result)
        result.paste(paint, (C-half, C-half), stencil)
        if scale:
            radius = int(half * scale)
            draw.ellipse((C-radius, C-radius, C+radius, C+radius), "white")
            mark = Image.open(ASSETS / "logo-mark-black.png").getchannel("A")
            mark = mark.crop(mark.getbbox())
            mark.thumbnail((int(radius*1.35), int(radius*1.35)))
            result.paste(inks[0], (C-mark.width//2, C-mark.height//2,
                                   C-mark.width//2+mark.width, C-mark.height//2+mark.height), mark)
        if verify(result, url):
            meta = PngImagePlugin.PngInfo()
            meta.add_text("seed", str(seed))
            meta.add_text("logo_scale", str(scale))
            result.save(output, "PNG", pnginfo=meta, dpi=(300, 300))
            print(f"seed={seed} logo={scale} styled=True url={url}")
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
