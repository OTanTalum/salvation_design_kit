"""Compose a circular sticker from a single square seasonal illustration."""
import argparse
import colorsys
import random
import secrets
from pathlib import Path

import numpy as np
import qrcode
import zxingcpp
from PIL import Image, ImageColor, ImageDraw, ImageFilter, ImageFont, PngImagePlugin

ASSETS = Path(__file__).resolve().parents[1] / "assets"
URL = "https://www.instagram.com/salvation_church.rv/"
HANDLE = "@salvation_church.rv"
SIZE = 2048
C = SIZE // 2


def resolve_label(url, label):
    if label is None:
        return HANDLE if url == URL else ""
    return label


def palette(art, overrides=None):
    """Return dark, middle and accent pigments with a luminance ceiling."""
    def shade(rgb, limit):
        rgb = np.array(rgb, dtype=float)
        lum = rgb @ [.299, .587, .114]
        return tuple(map(int, rgb * min(1, limit / max(1, lum))))

    if overrides:
        colors = [ImageColor.getrgb(code) for code in overrides]
        if len(colors) != 3 or any(len(rgb) != 3 for rgb in colors):
            raise ValueError("Вкажи три кольори без прозорості у форматі #RRGGBB")
        return [shade(rgb, cap) for rgb, cap in zip(colors, (63, 91, 118))]

    pixels = np.asarray(art.resize((256, 256)), dtype=float)
    y, x = np.indices(pixels.shape[:2])
    rim = pixels[np.hypot(x-127.5, y-127.5) > 84]
    chroma = np.ptp(rim, axis=1)
    colors = rim[chroma >= max(24, np.percentile(chroma, 75))]
    if not len(colors):
        return [(32, 42, 46), (48, 64, 72), (82, 92, 96)]
    hues = np.array([colorsys.rgb_to_hsv(*(c / 255))[0] for c in colors])
    hist = np.bincount(np.rint(hues*24).astype(int) % 24, minlength=24)
    hue = hist.argmax() / 24
    if .18 < hue < .48 or hist[8:13].sum() > .08 * len(colors):
        hue = .44

    def tone(offset, value, limit):
        channels = colorsys.hsv_to_rgb((hue+offset) % 1, .86, value)
        return shade(channels, limit)
    return [tone(.04, 78, 62), tone(-.02, 153, 90), tone(.086, 202, 118)]


def wash(width, inks, rng):
    """Mix translucent, irregular pools of colour continuously across modules."""
    gen = np.random.default_rng(rng.getrandbits(64))

    def noise(n):
        field = gen.standard_normal((n, n)).astype("float32")
        return np.asarray(Image.fromarray(field).resize((width, width),
                                                       Image.Resampling.BICUBIC))

    mix = .47 + .24*noise(7) + .15*noise(18) + .07*noise(64)
    t = np.clip(2*mix, 0, 2)[..., None]
    pigments = np.array(inks, dtype=np.float32)
    paint = pigments[0] + t.clip(0, 1) * (pigments[1]-pigments[0])
    paint += (t-1).clip(0, 1) * (pigments[2]-pigments[1])
    grain = .95 + .085*noise(44) + .044*noise(148) + .025*noise(width)
    return Image.fromarray((paint * grain.clip(.68, 1.08)[..., None]).clip(0, 255).astype("uint8"))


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
    size = (size//4)*2  # even output after supersampling keeps the centre exact
    return wash(size, inks, rng), mask.resize((size, size), Image.Resampling.LANCZOS)


def verify(image, url, sizes=(SIZE, 512)):
    for size in sizes:
        rgb = Image.new("RGB", image.size, "white")
        rgb.paste(image, mask=image.getchannel("A"))
        code = zxingcpp.read_barcode(np.asarray(rgb.resize((size, size)).convert("L")),
                                     formats=zxingcpp.BarcodeFormat.QRCode)
        if not code or code.text != url:
            return False
    return True


def clearance(step, compact):
    # A compact digital preview is opt-in. Print always uses four modules.
    return min(4*step, round(.017*SIZE)) if compact else 4*step


def geometry(url, version=6, compact=False):
    # Version 6 keeps even short URLs at 41 or more modules, so a four-module
    # quiet zone still fits under the corners of the circle.
    qr = qrcode.QRCode(version=version, error_correction=qrcode.constants.ERROR_CORRECT_H, border=0)
    qr.add_data(url)
    qr.make(fit=True)
    matrix = qr.get_matrix()
    n = len(matrix)
    step = min(round(SIZE * .54 / n), int(SIZE * .55 / n))
    if step < 10:
        raise ValueError("Використай коротше посилання")
    return matrix, step, n*step//2 + clearance(step, compact)


def caption_box(label, margin, size=84):
    """Measure the full line including the camera symbol and divider."""
    font = ImageFont.truetype(str(ASSETS / "Montserrat-Bold.ttf"), size)
    text_width = font.getlength(label)
    left, top, right, bottom = font.getbbox(label, anchor="lt")
    icon = round(size * 1.14) if label == HANDLE else 0
    prefix = icon + 36 if icon else 0
    height = max(icon, bottom-top)
    x = round(C-(text_width+prefix)/2)
    y = C + margin + 6
    box = (x+min(left, 0)-2, y-2, x+prefix+right+2, y+height+2)
    return font, (x+prefix, y+(height-bottom+top)//2), (x, y, icon), box


def draw_caption(draw, label, layout, ink):
    font, origin, (x, y, icon), _ = layout
    if icon:
        draw.rounded_rectangle((x, y, x+icon, y+icon), icon//4, outline=ink, width=icon//10)
        gap = icon//4
        draw.ellipse((x+gap, y+gap, x+icon-gap, y+icon-gap), outline=ink, width=icon//10)
        draw.ellipse((x+.68*icon, y+.18*icon, x+.81*icon, y+.31*icon), fill=ink)
        draw.line((x+icon+17, y+5, x+icon+17, y+icon-5), ink, 6)
    draw.text(origin, label, ink, font, anchor="lt")


def fit_matrix(field, label, matrix, target, compact=False):
    for step in range(target, 9, -1):
        width = len(matrix)*step//2*2
        if width < SIZE*.50:
            break
        margin = width//2 + clearance(step, compact)
        if field[C-margin:C+margin, C-margin:C+margin].min() < 204:
            continue
        if not label:
            return matrix, step, None
        for size in (84, 82, 80, 78):
            caption = caption_box(label, margin, size)
            l, t, r, b = caption[-1]
            if max(C-l, r-C)**2 + (b-C)**2 > (C-32)**2:
                continue
            if field[t-2:b+4, l-10:r+10].min() >= 204:
                return matrix, step, caption


def artwork_gaps(field, half):
    """Median distance to a painted pixel along each edge, excluding the label."""
    start, end = C-half, C+half
    strips = (field[start-1::-1, start:end].T,
              field[start:end, start-1::-1], field[start:end, end:])
    gaps = []
    for band in strips:
        painted = band < 190
        distance = np.where(painted.any(axis=1), painted.argmax(axis=1), start)
        gaps.append(float(np.median(distance)) / SIZE)
    return gaps


def layout(field, url, label, compact=False):
    # Prefer large modules. Only use a denser matrix when it frees room for
    # intact motifs without reducing the selected mode's clearance.
    best = None
    last_n = 0
    for version in (6, 8, 11):
        matrix, target, _ = geometry(url, version, compact)
        if len(matrix) == last_n:
            continue
        last_n = len(matrix)
        candidate = fit_matrix(field, label, matrix, target, compact)
        if candidate is None:
            continue
        if best is None or last_n*candidate[1] > len(best[0])*best[1]:
            best = candidate
        if last_n*candidate[1] >= SIZE*.52:
            break
    if best:
        return best
    raise ValueError("QR або підпис перетинає малюнок. Відсунь мотиви від центру "
                     "під час нової генерації або скороти довгий підпис.")


def render(source, output, url=URL, label=None, inks=None, compact=False):
    label = resolve_label(url, label)
    if not url.strip():
        raise ValueError("Вкажи адресу для QR")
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

    field = np.asarray(base).min(axis=2)
    matrix, step, caption = layout(field, url, label, compact)
    width = len(matrix)*step//2*2
    half = width//2
    gaps = artwork_gaps(field, half)
    inks = palette(base, inks)
    draw = ImageDraw.Draw(base)
    if caption:
        draw_caption(draw, label, caption, inks[0])
    draw.ellipse((12, 12, SIZE-13, SIZE-13), outline="#e6e1db", width=4)
    mask = Image.new("L", base.size)
    ImageDraw.Draw(mask).ellipse((0, 0, SIZE-1, SIZE-1), fill=255)
    base.putalpha(mask)
    paint, stencil = painted_code(matrix, step, inks, rng)
    checks = (SIZE, 512, 320, 256) if compact else (SIZE, 512)
    gap = clearance(step, compact)
    mode = "compact" if compact else "print"
    for scale in (.28, .25, .21, 0):
        result = base.copy()
        draw = ImageDraw.Draw(result)
        result.paste(paint, (C-half, C-half), stencil)
        if scale:
            radius = int(half * scale)
            draw.ellipse((C-radius, C-radius, C+radius, C+radius), "white")
            mark = Image.open(ASSETS / "logo-mark-black.png").getchannel("A")
            mark = mark.crop(mark.getbbox())
            mark.thumbnail((int(radius*1.43), int(radius*1.43)))
            result.paste(inks[0], (C-mark.width//2, C-mark.height//2,
                                   C-mark.width//2+mark.width, C-mark.height//2+mark.height), mark)
        if verify(result, url, checks):
            meta = PngImagePlugin.PngInfo()
            meta.add_text("seed", str(seed))
            meta.add_text("qr_width", str(width))
            meta.add_text("module_px", str(step))
            meta.add_text("clearance_px", str(gap))
            meta.add_text("layout", mode)
            for side_name, distance in zip(("top", "left", "right"), gaps):
                meta.add_text("gap_" + side_name, f"{distance:.2%}")
            meta.add_text("caption_width", str(caption[-1][2]-caption[-1][0] if caption else 0))
            meta.add_text("logo_scale", str(scale))
            result.save(output, "PNG", pnginfo=meta, dpi=(300, 300))
            print(f"seed={seed} QR={width/SIZE:.1%} logo={scale} "
                  f"disc={width*scale/SIZE:.1%} mode={mode} quiet={gap}px url={url}")
            print("Медіанні відступи від матриці до декору — "
                  f"зверху {gaps[0]:.1%}, ліворуч {gaps[1]:.1%}, праворуч {gaps[2]:.1%}")
            if compact and max(gaps) > .07:
                print("Перевір великі проміжки на прев’ю та наблизь мотиви на відповідному боці.")
            if compact:
                print("Цифрова версія зі зменшеним полем. Для друку запусти без --compact.")
            return
    raise ValueError("QR не зчитується. Зміни фон або скороти URL.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("art")
    parser.add_argument("output")
    parser.add_argument("--url", default=URL)
    parser.add_argument("--label")
    parser.add_argument("--inks", nargs=3, metavar=("DARK", "MID", "ACCENT"))
    parser.add_argument("--compact", action="store_true", help="Щільніше розташування для екрана")
    args = parser.parse_args()
    render(args.art, args.output, args.url, args.label, args.inks, args.compact)
