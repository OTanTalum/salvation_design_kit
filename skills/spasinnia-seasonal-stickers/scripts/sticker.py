"""Compose a circular sticker from a square seasonal wreath."""
import argparse
import random
import secrets
from pathlib import Path

import numpy as np
import qrcode
import zxingcpp
from PIL import ImageFilter, Image, ImageDraw, ImageFont, PngImagePlugin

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
    # Keep one family of pigments. Prefer fir over olive for mixed foliage.
    hues = [colorsys.rgb_to_hsv(*(np.array(c)/255))[0] for c in inks]
    h = hues[0]
    if sum(len(bins.get(i, [])) for i in (4, 5, 6)) > .08 * len(colors):
        h = .45
    if .18 < h < .48:
        h = min(.52, max([h] + [v for v in hues if .38 < v < .57]))
        h = max(.405, h)
    def tone(offset, value):
        color = np.array(colorsys.hsv_to_rgb((h+offset)%1, .84, value))
        color *= min(1, 102 / (color @ [.299, .587, .114]))
        return tuple(map(int, color))
    if not chroma.max() > 20:
        return [(32, 42, 46), (82, 92, 96)]
    return [tone(.016, 71), tone(-.044, 154)]


def wash(width, inks, rng):
    gen = np.random.default_rng(rng.getrandbits(64))

    def noise(n):
        field = gen.standard_normal((n, n)).astype("float32")
        return np.asarray(Image.fromarray(field).resize((width, width),
                                                       Image.Resampling.BICUBIC))

    y, x = np.ogrid[-1:1:complex(width), -1:1:complex(width)]
    mix = .46 + .22*np.sin(4*x-3*y) + .19*noise(7) + .09*noise(24)
    pigment = inks[0] + mix.clip(0, 1)[..., None] * np.subtract(inks[1], inks[0])
    density = .97 + .065*noise(36) + .035*noise(110) + .018*noise(width)
    return Image.fromarray((pigment * density.clip(.62, 1.15)[..., None]).astype("uint8"))


def painted_code(matrix, step, inks, rng):
    n = len(matrix)
    step *= 2
    size = n * step
    mask = Image.new("L", (size, size))
    pen = ImageDraw.Draw(mask)
    markers = [(0, 0), (n-7, 0), (0, n-7)]
    for j, row in enumerate(matrix):
        for i, dark in enumerate(row):
            if not dark or any(a <= i < a+7 and b <= j < b+7 for a, b in markers):
                continue
            x, y = i*step, j*step
            pen.rounded_rectangle((x, y, x+step-1, y+step-1), step*3//10, 255)
            if i and row[i-1]:
                pen.rectangle((x-step//2, y, x+step//2, y+step-1), 255)
            if j and matrix[j-1][i]:
                pen.rectangle((x, y-step//2, x+step-1, y+step//2), 255)
    for a, b in markers:
        for k, value in enumerate((255, 0, 255)):
            pen.rounded_rectangle(((a+k)*step, (b+k)*step,
                                   (a+7-k)*step-1, (b+7-k)*step-1),
                                  int(step*(1.38-.31*k)), value)
    # Soften concave junctions as well as the outline of each finder.
    mask = mask.filter(ImageFilter.GaussianBlur(step*.13))
    mask = mask.point(lambda v: max(0, min(255, (v-115)*10)))
    size //= 2
    return wash(size, inks, rng), mask.resize((size, size), Image.Resampling.LANCZOS)


def verify(image, url):
    for size in (SIZE, 512):
        rgb = Image.new("RGB", image.size, "white")
        rgb.paste(image, mask=image.getchannel("A"))
        code = zxingcpp.read_barcode(np.asarray(rgb.resize((size, size)).convert("L")),
                                     formats=zxingcpp.BarcodeFormat.QRCode)
        if not code or code.text != url:
            return False
    return True


def geometry(url):
    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_H, border=0)
    qr.add_data(url)
    matrix = qr.get_matrix()
    n = len(matrix)
    step = round(540 / n) * 2
    if step < 10:
        raise ValueError("Використай коротше посилання")
    half = n * step // 2
    margin = half + 4 * step
    return matrix, step, margin


def caption_box(label, margin, size=76):
    font = ImageFont.truetype(str(ASSETS / "Montserrat-Bold.ttf"), size)
    y = C + margin + 44
    width = int(font.getlength(label)) // 2 + 26
    social = label == "@salvation_church.rv"
    extent = width+32 if social else width
    if extent**2 + (y+42-C)**2 > (C-32)**2:
        raise ValueError("Скороти підпис")
    return font, y, width, social, (C-extent, y-37, C+extent, y+40)


def render(source, output, url=URL, label="@salvation_church.rv"):
    seed = secrets.randbits(64)
    rng = random.Random(seed)
    art = Image.open(source).convert("RGBA")
    if art.width != art.height:
        raise ValueError("Потрібна одна квадратна ілюстрація")
    # Fit the complete illustration uniformly within the circular trim.
    paper = Image.new("RGB", art.size, "white")
    paper.paste(art, mask=art.getchannel("A"))
    sample = np.asarray(paper.resize((SIZE, SIZE))).min(axis=2)
    ys, xs = np.where(sample < 204)
    radius = np.hypot(xs-C, ys-C).max(initial=1)
    side = 2 * int(C * min(1, (C-32)/radius))
    base = Image.new("RGB", (SIZE, SIZE), "white")
    base.paste(paper.resize((side, side), Image.Resampling.LANCZOS), ((SIZE-side)//2,)*2)

    matrix, target, _ = geometry(url)
    field = np.asarray(base).min(axis=2)
    for step in range(target, 9, -1):
        half = (len(matrix)*step + 1)//2
        margin = half + 4*step
        if half < SIZE*.20:
            break
        if field[C-margin:C+margin, C-margin:C+margin].min() < 204:
            continue
        if not label:
            break
        for size in (76, 72, 68, 64):
            font, y, width, social, box = caption_box(label, margin, size)
            if np.asarray(base.crop(box)).min() >= 204:
                break
        else:
            continue
        break
    else:
        raise ValueError("Залиш більше місця для QR і підпису")
    if half < SIZE*.20:
        raise ValueError("Згенеруй рамку повторно з більшим вільним центром")
    inks = palette(base)
    draw = ImageDraw.Draw(base)
    if label:
        if social:
            left = C-width-30
            draw.rounded_rectangle((left, y-33, left+66, y+33), 18, outline=inks[0], width=7)
            draw.ellipse((left+16, y-17, left+50, y+17), outline=inks[0], width=6)
            draw.ellipse((left+47, y-22, left+54, y-15), fill=inks[0])
            draw.line((left+89, y-32, left+89, y+32), inks[0], 5)
        draw.text((C+56 if social else C, y), label, inks[0], font, anchor="mm")
    draw.ellipse((12, 12, SIZE-13, SIZE-13), outline="#e6e1db", width=4)
    mask = Image.new("L", base.size)
    ImageDraw.Draw(mask).ellipse((0, 0, SIZE-1, SIZE-1), fill=255)
    base.putalpha(mask)
    paint, stencil = painted_code(matrix, step, inks, rng)
    for scale in (.262, .21, 0):
        result = base.copy()
        draw = ImageDraw.Draw(result)
        result.paste(paint, (C-half, C-half), stencil)
        if scale:
            radius = int(half * scale)
            draw.ellipse((C-radius, C-radius, C+radius, C+radius), "white")
            inset = radius - 12
            draw.ellipse((C-inset, C-inset, C+inset, C+inset), outline=inks[1], width=3)
            mark = Image.open(ASSETS / "logo-mark-black.png").getchannel("A")
            mark = mark.crop(mark.getbbox())
            mark.thumbnail((int(radius*1.35), int(radius*1.35)))
            result.paste(inks[0], (C-mark.width//2, C-mark.height//2,
                                   C-mark.width//2+mark.width, C-mark.height//2+mark.height), mark)
        if verify(result, url):
            meta = PngImagePlugin.PngInfo()
            meta.add_text("seed", str(seed))
            meta.add_text("qr_width", str(step*len(matrix)))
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
