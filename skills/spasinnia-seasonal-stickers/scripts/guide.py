"""Layout reference for one continuous illustration."""
import argparse
import math
from PIL import Image, ImageDraw
from sticker import C, SIZE, URL, geometry, caption_box


def guide(url=URL, label="@salvation_church.rv", color="#89bfab"):
    page = Image.new("RGB", (SIZE, SIZE), "white")
    d = ImageDraw.Draw(page)
    # Independent placement marks, no solid edge for the artist to trace.
    _, _, margin = geometry(url)
    caption = caption_box(label, margin)[-1] if label else None
    for i in range(72):
        a = math.radians(i*5)
        u, v = math.sin(a), -math.cos(a)
        inner = margin / max(abs(u), abs(v))
        if caption and v > 0 and abs(u)*(caption[3]-C) < (caption[2]-C)*v:
            inner = max(inner, (caption[3]-C)/v)
        r = (inner + C-50)/2
        size = max(6, (C-50-inner)/2)
        x, y = C+r*u, C+r*v
        if i%3 == 0:
            # Tapered foliage silhouettes convey rhythm without a stencil.
            for j in (-1, 0, 1):
                angle = a + .67*j
                dx, dy = math.cos(angle), math.sin(angle)
                length = min(118, size*.85)
                points = []
                for k in range(32):
                    t = math.pi*k/16
                    p, q = length*math.cos(t), length*.34*math.sin(t)
                    points.append((x+p*dx-q*dy+j*u*size*.38,
                                   y+p*dy+q*dx+j*v*size*.38))
                d.polygon(points, fill=color)
        elif i%3 == 1:
            b = min(size*.31, 31)
            for offset in (-.5, .5):
                xx, yy = x+offset*u*size, y+offset*v*size
                d.ellipse((xx-b, yy-b, xx+b, yy+b), color)
    return page


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default=URL)
    parser.add_argument("--label")
    args = parser.parse_args()
    label = args.label if args.label is not None else ("@salvation_church.rv" if args.url == URL else "")
    guide(args.url, label).save("guide.png")
