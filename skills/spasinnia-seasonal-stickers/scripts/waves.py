"""Wrap the kit's pair of mirrored Bézier curves around a circular trim."""
import json
import math
from pathlib import Path

from PIL import Image, ImageColor, ImageDraw


def settings():
    skill = Path(__file__).resolve().parents[1]
    config = skill.parent.parent / "spasinnia-config.json"
    # The ZIP can also be installed outside the kit.
    if config.is_file():
        brand = json.loads(config.read_text(encoding="utf-8"))["brand"]
        return (brand["waves"]["geometry"],
                {k: brand["palette"][k]["hex"] for k in ("deep_blue", "paper", "azure", "ochre")})
    saved = json.loads((skill / "assets" / "waves.json").read_text(encoding="utf-8"))
    return saved["geometry"], saved["colors"]


def curve(points):
    """Sample the two cubic segments, sharing their middle control point."""
    for i in range(2):
        pts = points[3*i:3*i+4]
        for index in range(i, 401):
            t = index/400
            u = 1-t
            weights = u**3, 3*u*u*t, 3*u*t*t, t**3
            yield tuple(sum(w * p[axis] for w, p in zip(weights, pts)) for axis in (0, 1))


def add_waves(page):
    """Map height to angle and inset to radius. Keep the original line hierarchy."""
    g, colors = settings()
    scale = 3
    d = page.width * scale
    side = Image.new("RGBA", (d//2, d))
    pen = ImageDraw.Draw(side)
    inset = round(.025*d)
    pen.ellipse((inset, inset, d-inset-1, d-inset-1),
                outline=ImageColor.getrgb(colors["paper"])+(115,), width=round(d/1080))
    azure = ImageColor.getrgb(colors["azure"])
    path = list(curve(g["points"]))
    for i, (width, alpha) in enumerate(zip(g["stroke_px_at_1080"], g["opacity"])):
        line = []
        for x, y in path:
            r = d * (.5 - x - i*g["line_offset"])
            line.append((d/2 - r*math.sin(math.pi*y), d/2 - r*math.cos(math.pi*y)))
        pen.line(line, fill=azure+(round(255*alpha),),
                 width=round(width*d/1080), joint="curve")
    side = side.resize((page.width//2, page.height), Image.Resampling.LANCZOS)
    page.paste(side, (0, 0), side)
    side = side.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    page.paste(side, (page.width//2, 0), side)


def add_crests(paint, markers, modules, inks):
    """Echo the same S-curve inside the three dark 3×3 finder centres."""
    g, colors = settings()
    pitch = paint.width / modules
    size = round(3*pitch)
    d = 4*size
    tile = Image.new("RGB", (d, d), inks[2])
    pen = ImageDraw.Draw(tile)
    path = [(t*d, d*(.54 + (x-.021)*12 - .24*(t-.5))) for x, t in curve(g["points"])]
    pen.polygon(path + [(d, d), (0, d)], inks[0])
    # A full-strength ochre line breaks the dark run used to locate the code.
    ochre = tuple(round(.60*v) for v in ImageColor.getrgb(colors["ochre"]))
    pen.line(path, fill=ochre, width=round(d*.065))
    tile = tile.resize((size, size), Image.Resampling.LANCZOS)
    for x, y in markers:
        paint.paste(tile, (round((x+2)*pitch), round((y+2)*pitch)))
