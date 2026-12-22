"""Layout reference for one continuous illustration."""
import argparse
from PIL import Image, ImageDraw
from sticker import C, SIZE, URL, geometry, caption_box


def guide(url=URL, label="@salvation_church.rv", color="#89bfab"):
    page = Image.new("RGB", (SIZE, SIZE), "white")
    d = ImageDraw.Draw(page)
    d.ellipse((38, 38, SIZE-39, SIZE-39), color)
    _, _, margin = geometry(url)
    edge = margin + 4
    d.rectangle((C-edge, C-edge, C+edge, C+edge), "white")
    if label:
        left, _, right, bottom = caption_box(label, margin)[-1]
        d.rectangle((left-12, C+margin, right+12, bottom+14), "white")
    return page


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default=URL)
    parser.add_argument("--label")
    args = parser.parse_args()
    label = args.label if args.label is not None else ("@salvation_church.rv" if args.url == URL else "")
    guide(args.url, label).save("guide.png")
