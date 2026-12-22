"""Compose a circular sticker from a square seasonal wreath."""
import argparse
import random
import secrets
from pathlib import Path

import numpy as np
import qrcode
import zxingcpp
from PIL import ImageChops, ImageFilter, Image, ImageDraw, ImageFont, ImageOps, PngImagePlugin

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
    if any(.37 < v < .57 for v in hues) and any(.18 < v < .37 for v in hues):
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


def garlands(sheet, margin, caption):
    """Fit four isolated arches into the free segments of the disk."""
    paper = Image.new("RGB", sheet.size, "white")
    paper.paste(sheet, mask=sheet.getchannel("A"))
    ink = np.min(np.asarray(paper), axis=2) < 204
    h, width = ink.shape
    # Trace a white path between staggered tips, even when no row is empty.
    rows = np.arange(h)[:, None]
    cuts = [np.zeros(width, dtype=int)]
    for i in (1, 2, 3):
        start = int(h*(i/4-.095))
        stop = int(h*(i/4+.095))
        cost = ink[start:stop].astype(float)*1e6 + abs(rows[start:stop]-h*i/4)/h
        links = np.zeros_like(cost, dtype=int)
        for col in range(1, width):
            prev = np.pad(cost[:, col-1], 1, constant_values=np.inf)
            options = np.stack((prev[:-2]+.04, prev[1:-1], prev[2:]+.04))
            links[:, col] = options.argmin(axis=0)-1
            cost[:, col] += options.min(axis=0)
        seam = np.empty(width, dtype=int)
        seam[-1] = cost[:, -1].argmin()
        if cost[seam[-1], -1] >= 1e6:
            raise ValueError("Потрібні чотири гілки з білими проміжками")
        for col in range(width-1, 0, -1):
            seam[col-1] = seam[col] + links[seam[col], col]
        cuts.append(seam+start)
    cuts.append(np.full(width, h))
    canvas = Image.new("RGB", (SIZE, SIZE), "white")
    for k, angle in enumerate((0, 90, 270, 180)):
        region = (rows >= cuts[k]) & (rows < cuts[k+1])
        y, x = np.where(ink & region)
        top = 0
        isolated = Image.composite(paper, Image.new("RGB", paper.size, "white"),
                                   Image.fromarray(region))
        if not x.size:
            raise ValueError("Порожній ряд")
        box = (int(x.min()), top+int(y.min()), int(x.max()+1), top+int(y.max()+1))
        sprig = isolated.crop(box)
        gap = margin + 6 + (100 if k == 3 and caption else 0)
        # Constrain every tip by the circular cut and the inner clear zone.
        dx = x - x.min() - sprig.width/2
        dy = y.max() - y
        lo, hi = 0., (2*gap-16)/sprig.width
        for _ in range(14):
            scale = (lo+hi)/2
            if ((dx*scale)**2 + (gap+dy*scale*.76)**2).max() <= (C-44)**2:
                lo = scale
            else:
                hi = scale
        w, height = int(lo*sprig.width), int(lo*sprig.height)
        if w < 600:
            raise ValueError("Згенеруй ширші й нижчі гілки")
        room = np.sqrt((C-44)**2 - (dx*lo)**2) - gap
        stretch = np.min(room / (dy+1)) / lo
        height = int(height * min(1.28, stretch))
        tile = sprig.resize((w, height), Image.Resampling.LANCZOS)
        layer = Image.new("RGB", canvas.size, "white")
        layer.paste(tile, (C-w//2, C-gap-height))
        canvas = ImageChops.darker(canvas, layer.rotate(angle))
    return canvas


def accents(canvas, margin, caption, rng, ink):
    """Fill larger pockets between sprigs with small, spaced pigment dots."""
    small = np.asarray(canvas.resize((512, 512)))
    occupied = small.min(axis=2) < 223
    y, x = np.ogrid[:512, :512]
    dx, dy = abs(x-256), abs(y-256)
    occupied |= (dx**2 + dy**2 > 243**2) | (np.maximum(dx, dy) <= margin/4)
    if caption:
        occupied |= (y >= 256) & (y < 256+margin/4+26) & (dx < 134)
    draw = ImageDraw.Draw(canvas)
    warm = (224, 144, 36) if np.any((small[:,:,0]>165) & (small[:,:,2]<90)) else ink
    for r in (21, 16, 12, 9):
        for _ in range(3500):
            a, b = rng.randrange(512), rng.randrange(512)
            pad = r//4+2
            if occupied[b,a] or occupied[b-pad:b+pad+1, a-pad:a+pad+1].any():
                continue
            color = rng.choice([warm, warm, ink])
            draw.ellipse((4*a-r,4*b-r,4*a+r,4*b+r), fill=color)
            occupied[b-pad:b+pad+1, a-pad:a+pad+1] = True


def render(source, output, url=URL, label="@salvation_church.rv", strips=False):
    seed = secrets.randbits(64)
    rng = random.Random(seed)
    side = round(SIZE * .92)
    art = ImageOps.fit(Image.open(source).convert("RGBA"), (side, side))
    base = Image.new("RGB", (SIZE, SIZE), "white")
    base.paste(art, ((SIZE-side)//2,)*2, mask=art.getchannel("A"))

    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_H, border=0)
    qr.add_data(url)
    matrix = qr.get_matrix()
    n = len(matrix)
    step = round(540 / n) * 2
    if step < 10:
        raise ValueError("Використай коротше посилання")
    half = n * step // 2
    margin = half + 4 * step
    if strips:
        base = garlands(Image.open(source).convert("RGBA"), margin, bool(label))
    elif art.convert("RGB").getcolors(1) is None:
        # A flat color swatch is supported for palette tests. For a painted
        # wreath, never cover artwork with the quiet zone or caption.
        bounds = [(C-margin, C-margin, C+margin, C+margin)]
        if label:
            font = ImageFont.truetype(str(ASSETS / "Montserrat-Bold.ttf"), 76)
            half_label = int(font.getlength(label)/2)+26
            bounds.append((C-half_label, C+margin, C+half_label, C+margin+99))
        if any(np.asarray(base.crop(box)).min() < 204 for box in bounds):
            raise ValueError("Вінок заходить на QR або підпис. Згенеруй чотири гілки для --strips.")
    inks = palette(base)
    if strips:
        accents(base, margin, label, rng, inks[1])
    draw = ImageDraw.Draw(base)
    draw.rounded_rectangle((C-margin, C-margin, C+margin, C+margin), 42, "white")
    if label:
        font = ImageFont.truetype(str(ASSETS / "Montserrat-Bold.ttf"), 76)
        y = C + margin + 49
        width = int(draw.textlength(label, font=font)) // 2 + 26
        if width**2 + (y+50-C)**2 > (C-32)**2:
            raise ValueError("Скороти підпис")
        draw.rounded_rectangle((C-width, y-49, C+width, y+49), 42, "white")
        social = label == "@salvation_church.rv"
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
    parser.add_argument("--strips", action="store_true")
    args = parser.parse_args()
    options = {} if args.label is None and args.url == URL else {"label": args.label or ""}
    render(args.art, args.output, args.url, strips=args.strips, **options)
