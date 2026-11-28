#!/usr/bin/env python3
"""Extract the guide illustrations from a local copy of the Canon SELPHY CP1300 user guide.

The illustrations are copyrighted by Canon and therefore not part of the repository. This
script renders them reproducibly from the PDF (German edition, 85 pages) into assets/guides/.

    tools/extract_guide_images.py SELPHY_CP1300_Printer_User_Guide_DE.pdf

The drawings in the user guide are vector graphics. Besides plain pictures, the script
builds *scenes*: the drawing split into layers (e.g. printer, cover flap, cassette, arrow)
by selecting the vector paths by colour and position, so that guides can move the parts.
Every layer of a scene has the same size; `<scene>.json` holds the geometry the guide needs
(e.g. the hinge of a flap), relative to the scene size (0..1).

Requires PyMuPDF (Raspberry Pi OS: python3-fitz) and Pillow.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from collections import Counter
from collections.abc import Callable
from pathlib import Path

try:
    import pymupdf
except ImportError:  # Debian's python3-fitz
    import fitz as pymupdf
from PIL import Image, ImageChops, ImageDraw

REPO = Path(__file__).resolve().parent.parent
DEFAULT_OUT = REPO / "assets" / "guides"
EXPECTED_PAGES = 85
DPI = 600
PADDING = 16  # px of white kept around a trimmed picture

# Colours used in the user guide (RGB 0..1, compared with a tolerance)
GREY_LINE = (0.43, 0.43, 0.44)
GREY_FILL = (0.66, 0.66, 0.67)
BLACK = (0.14, 0.12, 0.13)
WHITE = (1.0, 1.0, 1.0)
PART_BLUE = (0.58, 0.73, 0.89)  # highlighted part (cover flap, cassette)
ARROW_BLUE = (0.0, 0.47, 0.76)
FLAP_OUTSIDE = (0.55, 0.67, 0.84)  # drawn for the outside of the flap (not in the guide)

# Plain pictures: name -> (page, x, y, width, height) in PDF points, trimmed automatically
PICTURES: dict[str, tuple[int, float, float, float, float]] = {
    "ink_cassette": (16, 4, 115, 124, 84),  # cassette with format label
    "ink_lock": (17, 282, 42, 122, 116),
    "paper_open": (17, 10, 198, 122, 104),
    "paper_load": (17, 10, 303, 130, 130),
    "paper_inner_close": (18, 10, 138, 132, 74),
    "paper_cover_open": (18, 22, 238, 120, 98),
    "paper_insert": (18, 10, 336, 132, 94),
}


# ---- vector paths --------------------------------------------------------------------------

def same(a, b, tol=0.02) -> bool:
    return a is not None and b is not None and all(abs(x - y) <= tol for x, y in zip(a, b))


def is_fill(d, colour) -> bool:
    return "f" in d["type"] and same(d.get("fill"), colour)


def is_stroke(d, colour) -> bool:
    return "s" in d["type"] and same(d.get("color"), colour)


def centre(d):
    r = d["rect"]
    return pymupdf.Point((r.x0 + r.x1) / 2, (r.y0 + r.y1) / 2)


def drawings_in(page, rect) -> list[dict]:
    """Paths whose centre lies in rect (the guide's pictures are clipped, so their extent
    may exceed the visible frame)."""
    rect = pymupdf.Rect(rect)
    return [d for d in page.get_drawings() if rect.contains(centre(d))]


def points(d) -> list[pymupdf.Point]:
    pts = []
    for item in d["items"]:
        if item[0] == "l":
            pts.extend(item[1:])
        elif item[0] == "c":  # end points only: control points lie off the curve
            pts.extend([item[1], item[4]])
        elif item[0] == "re":
            r = item[1]
            pts.extend([r.tl, r.tr, r.br, r.bl])
        elif item[0] == "qu":
            q = item[1]
            pts.extend([q.ul, q.ur, q.lr, q.ll])
    return pts


def inside_polygon(p, poly) -> bool:
    hit = False
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        if (y1 > p.y) != (y2 > p.y) and p.x < (x2 - x1) * (p.y - y1) / (y2 - y1) + x1:
            hit = not hit
    return hit


def translation(src: list[dict], dst: list[dict]) -> tuple[float, float]:
    """Offset between two copies of the same drawing, from equally sized grey details."""
    a = [d["rect"] for d in src if is_fill(d, GREY_FILL)]
    b = [d["rect"] for d in dst if is_fill(d, GREY_FILL)]
    votes = Counter((round(y.x0 - x.x0, 1), round(y.y0 - x.y0, 1)) for x in a for y in b
                    if abs(x.width - y.width) < 0.05 and abs(x.height - y.height) < 0.05)
    (dx, dy), n = votes.most_common(1)[0]
    if n < 10:
        raise RuntimeError("drawings could not be aligned; different edition of the guide?")
    return dx, dy


def render_paths(page, paths: list[dict], clip, opaque: bool = False,
                 recolour: Callable[[dict], dict] | None = None,
                 shift: tuple[float, float] = (0, 0)) -> Image.Image:
    """Draw the selected paths on an empty page and render the clip area."""
    tmp = pymupdf.open()
    out = tmp.new_page(width=page.rect.width, height=page.rect.height)
    shape = out.new_shape()
    m = pymupdf.Matrix(1, 0, 0, 1, *shift)
    for d in paths:
        if recolour:
            d = recolour(d)
        for item in d["items"]:
            op, *args = item
            if op == "l":
                shape.draw_line(args[0] * m, args[1] * m)
            elif op == "c":
                shape.draw_bezier(*(p * m for p in args))
            elif op == "re":
                shape.draw_rect(args[0] * m)
            elif op == "qu":
                shape.draw_quad(args[0] * m)
        stroke = "s" in d["type"]
        cap = d.get("lineCap") or 0
        shape.finish(fill=d.get("fill") if "f" in d["type"] else None,
                     color=d.get("color") if stroke else None,
                     width=d.get("width") or 0 if stroke else 0,
                     closePath=d.get("closePath", False), even_odd=d.get("even_odd", False),
                     lineCap=max(cap) if isinstance(cap, (list, tuple)) else cap,
                     lineJoin=d.get("lineJoin") or 0,
                     fill_opacity=d.get("fill_opacity") or 1,
                     stroke_opacity=d.get("stroke_opacity") or 1)
    shape.commit()
    pix = out.get_pixmap(dpi=DPI, clip=pymupdf.Rect(clip), alpha=not opaque)
    mode = "RGB" if opaque else "RGBA"
    return Image.frombytes(mode, (pix.width, pix.height), pix.samples)


def norm(p, clip) -> list[float]:
    clip = pymupdf.Rect(clip)
    return [round((p.x - clip.x0) / clip.width, 4), round((p.y - clip.y0) / clip.height, 4)]


def front(back: Image.Image, clip, visible_pt) -> Image.Image:
    """The opaque background, transparent inside the polygon where a moving part is visible."""
    clip = pymupdf.Rect(clip)
    scale = back.width / clip.width
    alpha = Image.new("L", back.size, 255)
    ImageDraw.Draw(alpha).polygon([((x - clip.x0) * scale, (y - clip.y0) * scale)
                                   for x, y in visible_pt], fill=0)
    out = back.convert("RGBA")
    out.putalpha(alpha)
    return out


# ---- scenes --------------------------------------------------------------------------------

def scene_ink_flap(doc) -> tuple[dict[str, Image.Image], dict]:
    """Printer seen from the front right; the cover of the ink cassette compartment as its
    own layer, plus the opening and closing arrows (user guide p. 16, pictures 2 and 4)."""
    page = doc[15]
    clip = (10, 371, 138, 462)  # picture 4: complete printer with the open flap
    paths = drawings_in(page, clip)
    opening = drawings_in(page, (10, 198, 138, 289))  # picture 2: same drawing, other arrow
    shift = translation(opening, paths)

    flap_fill = [d for d in paths if is_fill(d, PART_BLUE)]
    flap = max(flap_fill, key=lambda d: d["rect"].width * d["rect"].height)
    outline = [(p.x, p.y) for p in points(flap)]
    flap_detail = [d for d in paths if is_stroke(d, BLACK) and not is_fill(d, PART_BLUE)
                   and inside_polygon(centre(d), outline)]
    arrow = [d for d in paths if is_fill(d, ARROW_BLUE) or (is_fill(d, WHITE) and is_stroke(d, WHITE))]
    printer = [d for d in paths if d not in flap_fill and d not in flap_detail and d not in arrow]

    arrow_open = [d for d in opening if is_fill(d, ARROW_BLUE)
                  or (is_fill(d, WHITE) and is_stroke(d, WHITE))]

    def outside(d):
        return dict(d, fill=FLAP_OUTSIDE)

    layers = {
        "printer": render_paths(page, printer, clip, opaque=True),
        "flap_inside": render_paths(page, flap_fill + flap_detail, clip),
        "flap_outside": render_paths(page, [flap], clip, recolour=outside),
        "arrow_close": render_paths(page, arrow, clip),
        "arrow_open": render_paths(page, arrow_open, clip, shift=shift),
    }

    # Hinge: the longest straight edge of the flap. Outer corner: the point of the flap
    # furthest along the hinge direction. Closed, the flap stands upright with that depth.
    lines = [(it[1], it[2]) for it in flap["items"] if it[0] == "l"]
    a, b = max(lines, key=lambda ln: abs(ln[1] - ln[0]))
    if a.x > b.x:
        a, b = b, a
    hinge = b - a
    c = max(points(flap), key=lambda p: (p - a).x * hinge.x + (p - a).y * hinge.y)
    meta = {"hingeA": norm(a, clip), "hingeB": norm(b, clip), "outer": norm(c, clip),
            "depth": round(abs(c - b) / pymupdf.Rect(clip).height, 4)}
    return layers, meta


def scene_ink_insert(doc) -> tuple[dict[str, Image.Image], dict]:
    """Cassette half inserted (user guide p. 16, picture 3): printer, cassette, arrow and the
    area in which the cassette is visible (it disappears behind the printer's front)."""
    page = doc[15]
    clip = (10, 290, 138, 372)
    paths = drawings_in(page, clip)
    body = [d for d in paths if is_fill(d, PART_BLUE)]
    outline = [(p.x, p.y) for d in body for p in points(d)]
    # cassette: the blue body and every black or white detail on it (incl. the circle)
    cassette = [d for d in paths if d in body or (
        not is_fill(d, ARROW_BLUE) and not is_fill(d, GREY_FILL) and not is_stroke(d, GREY_LINE)
        and inside_polygon(centre(d), _hull(outline)))]
    arrow = [d for d in paths if d not in cassette and (
        is_fill(d, ARROW_BLUE) or (is_fill(d, WHITE) and is_stroke(d, WHITE)))]
    printer = [d for d in paths if d not in cassette and d not in arrow]
    visible = [(34.3, 380), (34.3, 334.7), (53.1, 325), (64.1, 318), (68.8, 315.3), (68.8, 290),
               (138, 290), (138, 380)]
    back = render_paths(page, printer, clip, opaque=True)
    layers = {
        "printer": back,
        "cassette": render_paths(page, cassette, clip),
        # the printer once more, only where it hides the cassette: drawn above the cassette
        "front": front(back, clip, visible),
        "arrow": render_paths(page, arrow, clip),
    }
    return layers, {}


def _hull(pts: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """Convex hull (monotone chain), enough to tell what lies on the cassette."""
    pts = sorted(set(pts))
    if len(pts) < 3:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


SCENES = {
    "ink_flap": scene_ink_flap,
    "ink_insert": scene_ink_insert,
}


# ---- pictures --------------------------------------------------------------------------------

def trim(img: Image.Image) -> Image.Image:
    """Cut away the white surroundings, keep a small margin."""
    background = Image.new("RGB", img.size, "white")
    diff = ImageChops.difference(img, background).convert("L").point(lambda v: 255 if v > 12 else 0)
    box = diff.getbbox()
    if box is None:
        return img
    left, top, right, bottom = box
    return img.crop((max(0, left - PADDING), max(0, top - PADDING),
                     min(img.width, right + PADDING), min(img.height, bottom + PADDING)))


def picture(doc, page: int, x: float, y: float, w: float, h: float) -> Image.Image:
    pix = doc[page - 1].get_pixmap(dpi=DPI, clip=pymupdf.Rect(x, y, x + w, y + h))
    return trim(Image.frombytes("RGB", (pix.width, pix.height), pix.samples))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("pdf", type=Path, help="local copy of the SELPHY CP1300 user guide (German)")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT, help="output directory")
    args = parser.parse_args(argv)

    doc = pymupdf.open(str(args.pdf))
    if doc.page_count != EXPECTED_PAGES:
        print(f"warning: expected {EXPECTED_PAGES} pages, found {doc.page_count}; "
              "regions may not match this edition", file=sys.stderr)
    args.out.mkdir(parents=True, exist_ok=True)
    for name, (page, x, y, w, h) in PICTURES.items():
        img = picture(doc, page, x, y, w, h)
        img.save(args.out / f"{name}.png", optimize=True)
        print(f"{name}.png  {img.width}x{img.height}")
    for name, build in SCENES.items():
        layers, meta = build(doc)
        directory = args.out / name
        directory.mkdir(exist_ok=True)
        size = next(iter(layers.values())).size
        for layer, img in layers.items():
            img.save(directory / f"{layer}.png", optimize=True)
        meta = {"width": size[0], "height": size[1], **meta}
        (args.out / f"{name}.json").write_text(json.dumps(meta, indent=2) + "\n")
        print(f"{name}/  {', '.join(layers)}  {size[0]}x{size[1]}  {meta}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
