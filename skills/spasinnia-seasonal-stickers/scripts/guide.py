"""Draw placement cues for one square illustration, never a clipping mask."""
import argparse
import math
import random
import secrets

from PIL import Image, ImageDraw

from sticker import C, SIZE, URL, caption_box, geometry, resolve_label


def guide(url=URL, label=None, color=None, seed=None, compact=False):
    """Sketch separate silhouettes with enough space for complete tips."""
    rng = random.Random(seed)
    page = Image.new("RGB", (SIZE, SIZE), "white")
    _, _, margin = geometry(url, compact=compact)
    label = resolve_label(url, label)
    caption = caption_box(label, margin)[-1] if label else None
    foliage = color or "#478c82"
    secondary = color or "#82b6a0"
    berry = color or "#b3584d"
    gold = color or "#db9a38"

    # Coordinates below are in a 1024-unit square. Reject a cue as a whole
    # if it cannot fit. Shrinking a cue never changes the final artwork.
    outer = C - (84 if compact else 50)
    def fits(x, y):
        dx, dy = 2*x-C, 2*y-C
        if math.hypot(dx, dy) > outer or max(abs(dx), abs(dy)) < margin+10:
            return False
        if caption:
            l, t, r, b = caption
            if l-12 < 2*x < r+12 and t-12 < 2*y < b+12:
                return False
        return True

    def motif(cx, cy, degrees, length, shape):
        if compact:
            # Use the inward ends of the broad regions, while keeping the
            # diagonal positions free for small accents near the QR corners.
            if abs(cx-512) > abs(cy-512):
                cx += 21 if cx < 512 else -21
            else:
                cy += 22 if cy < 512 else -22
            length *= 1.11
        angle = math.radians(degrees + rng.uniform(-6, 6))
        for k in range(18):
            scale = length * .95**k / 100
            paths = []

            def polygon(points, fill):
                c, s = math.cos(angle)*scale, math.sin(angle)*scale
                paths.append(([(cx+x*c-y*s, cy+x*s+y*c) for x, y in points], fill))

            def leaf(x, y, end_x, end_y, breadth, fill):
                dx, dy = end_x-x, end_y-y
                w = breadth / math.hypot(dx, dy)
                outline = []
                for i in range(32):
                    t = i*math.pi/16
                    u, v = (1-math.cos(t))/2, math.sin(t)*w
                    outline.append((x+u*dx-v*dy, y+u*dy+v*dx))
                polygon(outline, fill)

            if shape == "large":
                leaf(-47, 0, 48, 0, 31, foliage)
                leaf(-50, 0, 18, -34, 19, foliage)
                leaf(-46, 0, 25, 32, 17, foliage)
                leaf(-57, 0, 34, -2, 1.6, secondary)
            elif shape == "spray":
                leaf(-52, 0, 37, 0, 2, foliage)
                leaf(-36, 0, 0, -27, 9, secondary)
                leaf(-21, 0, 13, 26, 10, foliage)
                leaf(2, 0, 49, -12, 11, foliage)
            else:
                leaf(-50, 0, 35, 0, 1.8, foliage)
                leaf(-42, 0, -5, -22, 9, secondary)
                leaf(-24, 0, 12, 22, 8, foliage)
                for x, y in [(10, -12), (34, 0), (20, 12)]:
                    leaf(x-10, y, x+10, y, 10, berry)
            if all(fits(x, y) for points, _ in paths for x, y in points):
                for points, fill in paths:
                    pen.polygon([(round(2*x), round(2*y)) for x, y in points], fill)
                return

    pen = ImageDraw.Draw(page)
    # Offsets between the two sides keep the large motifs out of mirror symmetry.
    for x, y, a, length in [(511, 99, -15, 193), (100, 424, 76, 187),
                             (924, 510, -114, 192)]:
        motif(x, y, a, length, "large")
    groups = [
        (313, 117, -20, 201), (706, 112, 21, 193), (131, 266, -63, 155),
        (111, 610, 62, 175), (133, 745, 58, 144), (892, 259, 64, 157),
        (913, 364, -112, 111), (907, 688, 125, 166), (880, 765, 122, 102),
        (297, 914, 27, 112), (419, 938, -153, 148), (570, 932, -13, 145),
        (715, 919, 148, 106), (220, 864, 40, 106), (807, 866, -41, 94),
    ]
    if not label:
        groups[9:13] = [(300, 894, 37, 137), (466, 919, -166, 180),
                        (603, 917, -23, 135), (739, 887, 153, 127)]
    phase = rng.randrange(2)
    for i, (x, y, a, length) in enumerate(groups):
        motif(x, y, a, length, "berries" if (i+phase) % 2 else "spray")

    for x, y, a in [(213, 151, -34), (811, 151, 37), (148, 806, 55), (877, 808, -55)]:
        motif(x, y, a, 84, "spray")

    # Only place small marks in the remaining gaps, outside the quiet zone.
    for _ in range(4000 if compact else 2100):
        x, y = rng.randrange(32, 992), rng.randrange(32, 992)
        r = rng.randrange(5, 12) if compact else rng.randrange(4, 11)
        if not all(fits(x+i*r, y+j*r) for i in (-1, 1) for j in (-1, 1)):
            continue
        p = r+9
        patch = page.crop((2*(x-p), 2*(y-p), 2*(x+p), 2*(y+p)))
        if patch.getcolors(1) and page.getpixel((2*x, 2*y)) == (255, 255, 255):
            pen.ellipse((2*(x-r), 2*(y-r), 2*(x+r), 2*(y+r)), gold)
    return page


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default=URL)
    parser.add_argument("--label")
    parser.add_argument("--output", default="guide.png")
    parser.add_argument("--compact", action="store_true")
    args = parser.parse_args()
    guide(args.url, args.label, seed=secrets.randbits(64), compact=args.compact).save(args.output)
