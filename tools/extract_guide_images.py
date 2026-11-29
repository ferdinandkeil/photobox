#!/usr/bin/env python3
"""Extract the guide illustrations from local copies of the Canon user guides.

Printer: SELPHY CP1300 user guide; camera: EOS 1000D user guide (both German editions).
The illustrations are copyrighted by Canon and therefore not part of the repository. This
script renders them reproducibly from the PDF (German edition, 85 pages) into assets/guides/.

    tools/extract_guide_images.py SELPHY_CP1300_Printer_User_Guide_DE.pdf \
        --camera CUG_EOS1000D_DE_Flat.pdf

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
CALLOUT_BLUE = (0.27, 0.58, 0.82)  # outline of a magnified detail
CYAN = (0.0, 0.68, 0.74)  # first of two numbered arrows
LABEL_CYAN = (0.17, 0.78, 0.81)  # leader line of a label
LID_CYAN = (0.71, 0.91, 0.92)  # outer lid of the paper cassette
FLAP_OUTSIDE = (0.55, 0.67, 0.84)  # drawn for the outside of the flap (not in the guide)

# Plain pictures: name -> (page, x, y, width, height) in PDF points, trimmed automatically
PICTURES: dict[str, tuple[int, float, float, float, float]] = {
    "ink_cassette": (16, 4, 115, 124, 84),  # cassette with format label
}


# ---- vector paths --------------------------------------------------------------------------

# PyMuPDF before 1.26 (Raspberry Pi OS 13: python3-fitz 1.25) converts the guides' CMYK colours
# to RGB without colour management, newer versions with it. Colours are compared and drawn in
# the newer values; this table maps the older ones to them (measured on the used pages).
_OLD_TO_NEW = {
    (0.0, 0.56, 1.0): (0.0, 0.47, 0.76),
    (0.0, 0.66, 0.71): (0.0, 0.68, 0.74),
    (0.0, 0.0, 0.0): (0.14, 0.12, 0.12),
    (0.25, 0.76, 0.79): (0.17, 0.78, 0.81),
    (0.3, 0.69, 1.0): (0.27, 0.58, 0.82),
    (0.3, 0.3, 0.3): (0.43, 0.43, 0.44),
    (0.49, 0.83, 0.85): (0.49, 0.85, 0.87),
    (0.6, 0.82, 1.0): (0.58, 0.73, 0.89),
    (0.6, 0.87, 0.88): (0.61, 0.88, 0.89),
    (0.6, 0.6, 0.6): (0.66, 0.66, 0.67),
    (0.7, 0.9, 0.91): (0.71, 0.91, 0.92),
    (0.7, 0.7, 0.7): (0.74, 0.74, 0.75),
    (0.8, 0.8, 0.8): (0.82, 0.83, 0.83),
}
_OLD_COLOURS = False  # set by detect_colour_conversion()


def detect_colour_conversion(doc) -> None:
    """Find out which colour conversion this PyMuPDF uses: the cover flap on page 16 is
    (0.6, 0.82, 1.0) with the older, (0.58, 0.73, 0.89) with the newer one."""
    global _OLD_COLOURS
    fills = {tuple(round(x, 2) for x in d["fill"]) for d in doc[15].get_drawings() if d.get("fill")}
    _OLD_COLOURS = (0.6, 0.82, 1.0) in fills


def _colour(c):
    """A colour of a path in the values of newer PyMuPDF versions."""
    if c is None or not _OLD_COLOURS:
        return c
    key = tuple(round(x, 2) for x in c)
    return _OLD_TO_NEW.get(key, c)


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
    """Paths whose centre lies in rect or which are clipped to a frame inside rect (the
    guide's pictures are clipped, so their extent may exceed the visible frame). Each path keeps its innermost clipping path ("clip"),
    e.g. the circle of a magnified detail."""
    rect = pymupdf.Rect(rect)
    clips: dict[int, dict] = {}
    result = []
    for d in page.get_drawings(extended=True):
        if d["type"] == "clip":
            clips = {lvl: c for lvl, c in clips.items() if lvl < d["level"]}
            clips[d["level"]] = d
            continue
        if d["type"] not in ("f", "s", "fs"):
            continue
        outer = [c for lvl, c in clips.items() if lvl < d["level"]]
        # large outlines may have their centre outside; they are clipped to the picture
        framed = any(rect.contains(c["scissor"]) for c in outer)
        if rect.contains(centre(d)) or framed:
            result.append(dict(d, clip=outer[-1] if outer else None,
                               fill=_colour(d.get("fill")), color=_colour(d.get("color"))))
    return result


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


def outline(d, steps: int = 12) -> list[tuple[float, float]]:
    """Polygon of a path, curves sampled."""
    pts = []
    for item in d["items"]:
        if item[0] == "l":
            pts += [(item[1].x, item[1].y), (item[2].x, item[2].y)]
        elif item[0] == "c":
            p0, p1, p2, p3 = item[1:]
            for i in range(steps + 1):
                t = i / steps
                k = ((1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t ** 2, t ** 3)
                pts.append((k[0] * p0.x + k[1] * p1.x + k[2] * p2.x + k[3] * p3.x,
                            k[0] * p0.y + k[1] * p1.y + k[2] * p2.y + k[3] * p3.y))
        elif item[0] == "re":
            r = item[1]
            pts += [(r.x0, r.y0), (r.x1, r.y0), (r.x1, r.y1), (r.x0, r.y1)]
        elif item[0] == "qu":
            q = item[1]
            pts += [(p.x, p.y) for p in (q.ul, q.ur, q.lr, q.ll)]
    return pts


def _draw(shape, d, m) -> None:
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


def render_paths(page, paths: list[dict], clip, opaque: bool = False,
                 recolour: Callable[[dict], dict] | None = None,
                 shift: tuple[float, float] = (0, 0)) -> Image.Image:
    """Draw the selected paths on an empty page and render the clip area. Paths keep their
    clipping paths: consecutive paths with the same clip are rendered together and masked."""
    clip = pymupdf.Rect(clip)
    m = pymupdf.Matrix(1, 0, 0, 1, *shift)
    paths = sorted(paths, key=lambda d: d["seqno"])  # keep the guide's painting order
    groups: list[tuple[dict | None, list[dict]]] = []
    for d in paths:
        if groups and groups[-1][0] is d.get("clip"):
            groups[-1][1].append(d)
        else:
            groups.append((d.get("clip"), [d]))
    result = None
    for clip_path, group in groups:
        tmp = pymupdf.open()
        out = tmp.new_page(width=page.rect.width, height=page.rect.height)
        shape = out.new_shape()
        for d in group:
            _draw(shape, recolour(d) if recolour else d, m)
        shape.commit()
        pix = out.get_pixmap(dpi=DPI, clip=clip, alpha=True)
        img = Image.frombytes("RGBA", (pix.width, pix.height), pix.samples)
        if clip_path is not None:
            scale = pix.width / clip.width
            keep = Image.new("L", img.size, 0)
            ImageDraw.Draw(keep).polygon(
                [((x + shift[0] - clip.x0) * scale, (y + shift[1] - clip.y0) * scale)
                 for x, y in outline(clip_path)], fill=255)
            img.putalpha(ImageChops.multiply(img.getchannel("A"), keep))
        result = img if result is None else Image.alpha_composite(result, img)
    if result is None:
        scale = DPI / 72
        result = Image.new("RGBA", (round(clip.width * scale), round(clip.height * scale)), (0, 0, 0, 0))
    if opaque:
        background = Image.new("RGBA", result.size, "white")
        result = Image.alpha_composite(background, result).convert("RGB")
    return result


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

def hinge_geometry(flap: dict, clip) -> dict:
    """Hinge of a flap drawn open: its longest straight edge A-B. Outer corner C: on the far
    edge (opposite the hinge), the end on the side of B, so that C - B spans the flap.
    Closed, the flap stands upright with that depth."""
    lines = [(it[1], it[2]) for it in flap["items"] if it[0] == "l"]
    a, b = max(lines, key=lambda ln: abs(ln[1] - ln[0]))
    if a.x > b.x:
        a, b = b, a
    hinge = b - a

    def dist(p):  # distance from the hinge line
        return abs(hinge.x * (p.y - a.y) - hinge.y * (p.x - a.x)) / abs(hinge)

    pts = points(flap)
    far = max(dist(p) for p in pts)
    c = max((p for p in pts if dist(p) > 0.8 * far),
            key=lambda p: (p - a).x * hinge.x + (p - a).y * hinge.y)
    return {"hingeA": norm(a, clip), "hingeB": norm(b, clip), "outer": norm(c, clip)}


def is_arrow(d) -> bool:
    return is_fill(d, ARROW_BLUE) or (is_fill(d, WHITE) and is_stroke(d, WHITE))


def part(group: list[dict], colour=PART_BLUE) -> list[dict]:
    """The largest part of the given colour and every black or white detail on it."""
    body = max((d for d in group if is_fill(d, colour)), key=lambda d: d["rect"].width * d["rect"].height)
    hull = _hull([(p.x, p.y) for p in points(body)])
    return [d for d in group if d is body or (
        not is_arrow(d) and not is_fill(d, GREY_FILL) and not is_stroke(d, GREY_LINE)
        and not is_fill(d, colour) and inside_polygon(centre(d), hull))]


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

    return layers, hinge_geometry(flap, clip)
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


def scene_ink_remove(doc) -> tuple[dict[str, Image.Image], dict]:
    """Removing the empty cassette (user guide p. 24, step 6): push the lock lever up (shown
    magnified), then pull the cassette out."""
    page = doc[23]
    clip = (10, 162, 138, 285)
    paths = drawings_in(page, clip)
    callout = next(d for d in paths if is_stroke(d, CALLOUT_BLUE))
    # the magnified detail is clipped to a small circle; the picture itself to its frame
    zoom_clip = next(d["clip"] for d in paths
                     if d["clip"] is not None and d["clip"]["scissor"].width < 60)
    zoomed = [d for d in paths if d["clip"] is zoom_clip]
    main = [d for d in paths if d["clip"] is not zoom_clip and d is not callout]

    cassette = part(main)
    lever = part(zoomed)
    arrow_out = [d for d in main if is_arrow(d)]
    arrow_lock = [d for d in zoomed if is_arrow(d)]
    printer = [d for d in main if d not in cassette and d not in arrow_out]
    detail = [callout] + [d for d in zoomed if d not in lever and d not in arrow_lock]
    visible = [(18, 285), (18, 228), (30, 220), (52, 211), (52, 162), (138, 162), (138, 285)]
    back = render_paths(page, printer, clip, opaque=True)
    layers = {
        "printer": back,
        "cassette": render_paths(page, cassette, clip),
        "front": front(back, clip, visible),
        "detail": render_paths(page, detail, clip),
        "lever": render_paths(page, lever, clip),
        "arrow_lock": render_paths(page, arrow_lock, clip),
        "arrow_out": render_paths(page, arrow_out, clip),
    }
    return layers, {}


def scene_tray(doc, page: int, clip) -> tuple[dict[str, Image.Image], dict]:
    """Paper cassette moving in or out of the printer: printer, cassette, front, arrow.
    "front" are the printer parts the guide paints after the cassette: they hide it."""
    pg = doc[page - 1]
    paths = drawings_in(pg, clip)
    tray = part(paths)
    arrow = [d for d in paths if is_arrow(d)]
    printer = [d for d in paths if d not in tray and d not in arrow]
    first = min(d["seqno"] for d in tray)
    return {
        "printer": render_paths(pg, printer, clip, opaque=True),
        "tray": render_paths(pg, tray, clip),
        "front": render_paths(pg, [d for d in printer if d["seqno"] > first], clip),
        "arrow": render_paths(pg, arrow, clip),
    }, {}


def scene_paper_remove(doc):
    """Pulling the paper cassette out (user guide p. 24, step 5)."""
    return scene_tray(doc, 24, (10, 25, 138, 118))


def scene_paper_insert(doc):
    """Pushing the paper cassette in (user guide p. 18, step 5)."""
    return scene_tray(doc, 18, (10, 336, 142, 430))


def scene_paper_lids(doc):
    """Opening the outer (1) and then the inner (2) lid (user guide p. 17, step 1)."""
    page = doc[16]
    clip = (10, 198, 132, 302)
    paths = drawings_in(page, clip)

    def coloured(d, colour):
        return is_fill(d, colour) or is_stroke(d, colour)

    first = [d for d in paths if coloured(d, CYAN)]
    second = [d for d in paths if coloured(d, ARROW_BLUE)]
    rest = [d for d in paths if d not in first and d not in second]
    return {
        "tray": render_paths(page, rest, clip, opaque=True),
        "arrow_1": render_paths(page, first, clip),
        "arrow_2": render_paths(page, second, clip),
    }, {}


def scene_paper_load(doc):
    """Putting the paper stack into the cassette (user guide p. 17, step 2). The label
    "glossy side" is text in the guide and left out; the caption says it."""
    page = doc[16]
    clip = (10, 303, 140, 433)
    paths = drawings_in(page, clip)
    label = [d for d in paths if is_fill(d, LABEL_CYAN) or is_stroke(d, LABEL_CYAN)
             or (is_stroke(d, WHITE) and "f" not in d["type"])]
    arrow = [d for d in paths if is_fill(d, ARROW_BLUE)]
    tray = [d for d in paths if (is_stroke(d, GREY_LINE) or is_fill(d, GREY_FILL)
                                  or is_stroke(d, GREY_FILL) or d["type"] == "f" and is_fill(d, WHITE)
                                  or (is_fill(d, WHITE) and is_stroke(d, GREY_LINE)))
            and d not in label]
    # white halos: around the arrow (moves with it) and around the label's dot (left out)
    halos = [d for d in paths if is_fill(d, WHITE) and is_stroke(d, WHITE)]
    arrow_rect = pymupdf.Rect(arrow[0]["rect"]) if arrow else pymupdf.Rect()
    for d in arrow[1:]:
        arrow_rect |= d["rect"]
    def area(r):
        return r.width * r.height

    arrow += [d for d in halos if d["rect"].intersects(arrow_rect)
              and area(d["rect"]) < 2 * area(arrow_rect)]
    # the large halo behind paper and hand stays with the paper
    label += [d for d in halos if d not in arrow and area(d["rect"]) < 30]
    paper = [d for d in paths if d not in tray and d not in arrow and d not in label]
    return {
        "tray": render_paths(page, tray, clip, opaque=True),
        "paper": render_paths(page, paper, clip),
        "arrow": render_paths(page, arrow, clip),
    }, {}


def scene_paper_inner_close(doc):
    """Closing the inner lid (user guide p. 18, step 3)."""
    page = doc[17]
    clip = (10, 138, 142, 212)
    paths = drawings_in(page, clip)
    arrow = [d for d in paths if is_fill(d, ARROW_BLUE) or is_stroke(d, ARROW_BLUE)]
    rest = [d for d in paths if d not in arrow]
    return {
        "tray": render_paths(page, rest, clip, opaque=True),
        "arrow": render_paths(page, arrow, clip),
    }, {}


def scene_paper_cover(doc):
    """Opening the cover of the paper cassette compartment (user guide p. 18, step 4)."""
    page = doc[17]
    clip = (22, 238, 142, 336)
    paths = drawings_in(page, clip)
    cover = part(paths)
    body = next(d for d in cover if is_fill(d, PART_BLUE))
    # small blue parts (hinge pins) move with the cover
    cover += [d for d in paths if is_fill(d, PART_BLUE) and d not in cover]
    arrow = [d for d in paths if is_arrow(d)]
    printer = [d for d in paths if d not in cover and d not in arrow]

    def outside(d):
        return dict(d, fill=FLAP_OUTSIDE)

    return {
        "printer": render_paths(page, printer, clip, opaque=True),
        "flap_inside": render_paths(page, cover, clip),
        "flap_outside": render_paths(page, [body], clip, recolour=outside),
        "arrow": render_paths(page, arrow, clip),
    }, hinge_geometry(body, clip)


def scene_split(doc, page: int, clip, **layers: Callable[[dict], bool]):
    """A picture split by colour: one layer per predicate, the rest as opaque "base"."""
    pg = doc[page - 1]
    paths = drawings_in(pg, clip)
    groups, taken = {}, set()
    for name, test in layers.items():  # in order: a path belongs to the first match
        groups[name] = [d for d in paths if id(d) not in taken and test(d)]
        taken |= {id(d) for d in groups[name]}
    out = {"base": render_paths(pg, [d for d in paths if id(d) not in taken], clip, opaque=True)}
    out.update({name: render_paths(pg, group, clip) for name, group in groups.items()})
    return out, {}


def arrow_like(d) -> bool:
    """Arrows incl. their white halo and grey shadow."""
    return (is_fill(d, ARROW_BLUE) or (is_fill(d, WHITE) and is_stroke(d, WHITE))
            or (is_stroke(d, WHITE) and "f" not in d["type"]) or is_fill(d, (0.74, 0.74, 0.75)))


def scene_power_cable(doc):
    """Power adapter cable plugged into the printer (user guide p. 20, step 1)."""
    return scene_split(doc, 20, (10, 58, 140, 132), arrow=arrow_like)


def scene_power_on(doc):
    """Holding the power button until "Canon" appears (user guide p. 20, step 3)."""
    layers, meta = scene_split(
        doc, 20, (10, 212, 140, 300),
        # the arrow at the power button, with its white halo
        arrow=lambda d: arrow_like(d) or (is_fill(d, WHITE) and d["rect"].x1 < 40),
        frame=lambda d: is_stroke(d, ARROW_BLUE),
        screen=lambda d: (is_fill(d, BLACK) and d["rect"].width > 10)
        or (d["type"] == "f" and is_fill(d, WHITE) and d["rect"].width < 15 and d["rect"].y0 > 225),
        button=lambda d: is_fill(d, PART_BLUE))
    # the pressed button is blue; the power symbol and the key's outline lie on top of it
    page, clip = doc[19], (10, 212, 140, 300)
    paths = drawings_in(page, clip)
    blue = next(d for d in paths if is_fill(d, PART_BLUE))
    on_top = [d for d in paths if d["seqno"] > blue["seqno"] and blue["rect"].intersects(d["rect"])
              and not arrow_like(d) and not is_fill(d, WHITE) and d["rect"].x1 < 40]
    layers["button"] = render_paths(page, [blue] + on_top, clip)
    return layers, meta


SCENES = {
    "power_cable": scene_power_cable,
    "power_on": scene_power_on,
    "paper_remove": scene_paper_remove,
    "paper_lids": scene_paper_lids,
    "paper_load": scene_paper_load,
    "paper_inner_close": scene_paper_inner_close,
    "paper_cover": scene_paper_cover,
    "paper_insert": scene_paper_insert,
    "ink_remove": scene_ink_remove,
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
    """A plain picture, redrawn from its paths (colours as in newer PyMuPDF versions) plus its
    labels in Helvetica, so that it looks the same with every PyMuPDF version."""
    src = doc[page - 1]
    clip = pymupdf.Rect(x, y, x + w, y + h)
    img = render_paths(src, drawings_in(src, clip), clip, opaque=True).convert("RGBA")
    tmp = pymupdf.open()
    out = tmp.new_page(width=src.rect.width, height=src.rect.height)
    for block in src.get_text("dict", clip=clip)["blocks"]:
        for line in block.get("lines", []):
            for span in line["spans"]:
                c = span["color"]
                rgb = _colour(((c >> 16) / 255, ((c >> 8) & 255) / 255, (c & 255) / 255))
                out.insert_text(span["origin"], span["text"], fontname="helv",
                                fontsize=span["size"], color=rgb)
    pix = out.get_pixmap(dpi=DPI, clip=clip, alpha=True)
    text = Image.frombytes("RGBA", (pix.width, pix.height), pix.samples)
    return trim(Image.alpha_composite(img, text).convert("RGB"))


# ---- camera (Canon EOS 1000D user guide, German edition) -----------------------------------

CAMERA_PAGES = 196
BOX_GREY = (0.82, 0.83, 0.83)  # background box behind every picture: left out


def _camera_paths(page, clip) -> list[dict]:
    """Paths of a picture without its grey box and the box's outline."""
    clip = pymupdf.Rect(clip)

    def is_box(d):  # the box itself and its outline span (nearly) the whole picture
        return d["rect"].width > 0.85 * clip.width and d["rect"].height > 0.75 * clip.height

    return [d for d in drawings_in(page, clip) if not is_fill(d, BOX_GREY) and not is_box(d)]


def _halos(paths, arrows) -> list[dict]:
    """White halos lying mostly under one of the given arrows."""
    def overlap(a, b):
        r = pymupdf.Rect(a) & b
        return 0 if r.is_empty else r.width * r.height

    return [h for h in paths if is_fill(h, WHITE) and is_stroke(h, WHITE)
            and any(overlap(h["rect"], a["rect"]) > 0.5 * a["rect"].width * a["rect"].height
                    for a in arrows)]


def _camera_split(page, clip, arrow_test, ring: bool = True):
    paths = _camera_paths(page, clip)
    arrows = [d for d in paths if arrow_test(d) and (is_fill(d, GREY_LINE))]
    arrows += _halos(paths, arrows)
    rings = [d for d in paths if ring and is_stroke(d, GREY_LINE) and "f" not in d["type"]]
    base = [d for d in paths if d not in arrows and d not in rings]
    return paths, base, arrows, rings


def scene_camera_on(doc):
    """Power switch turned to ON (EOS 1000D user guide p. 27)."""
    page, clip = doc[26], (26, 76, 120, 133)
    _, base, arrows, rings = _camera_split(page, clip, lambda d: True)
    return {"base": render_paths(page, base, clip, opaque=True),
            "arrow": render_paths(page, arrows, clip),
            "ring": render_paths(page, rings, clip)}, {}


def scene_camera_off(doc):
    """Power switch turned to OFF (EOS 1000D user guide p. 134, step 1)."""
    page, clip = doc[133], (15, 85, 109, 142)
    _, base, arrows, rings = _camera_split(page, clip, lambda d: True)
    return {"base": render_paths(page, base, clip, opaque=True),
            "arrow": render_paths(page, arrows, clip),
            "ring": render_paths(page, rings, clip)}, {}


def scene_lens_cap(doc):
    """Removing the lens cap: squeeze both tabs (1), pull it off (2) (EOS 1000D p. 33)."""
    page, clip = doc[32], (27, 288, 120, 345)
    paths = _camera_paths(page, clip)
    grey = [d for d in paths if is_fill(d, GREY_LINE)]
    pull = [d for d in grey if 55 <= centre(d).x <= 75]
    squeeze = [d for d in grey if d not in pull]

    squeeze, pull = squeeze + _halos(paths, squeeze), pull + _halos(paths, pull)
    # the cap: the largest white shape with a black outline around the middle of the lens front
    cap_body = max((d for d in paths if is_fill(d, WHITE) and is_stroke(d, BLACK)
                    and 45 < centre(d).x < 85), key=lambda d: d["rect"].width * d["rect"].height)
    hull = _hull([(p.x, p.y) for p in points(cap_body)])
    cap = [cap_body] + [d for d in paths if d["seqno"] > cap_body["seqno"]
                        and d not in squeeze and d not in pull and inside_polygon(centre(d), hull)]
    base = [d for d in paths if d not in cap and d not in squeeze and d not in pull]
    return {"base": render_paths(page, base, clip, opaque=True),
            "cap": render_paths(page, cap, clip),
            "arrow_1": render_paths(page, squeeze, clip),
            "arrow_2": render_paths(page, pull, clip)}, {}


CAMERA_SCENES = {
    "camera_on": scene_camera_on,
    "camera_off": scene_camera_off,
    "lens_cap": scene_lens_cap,
}


def save_scene(out: Path, name: str, layers: dict[str, Image.Image], meta: dict) -> None:
    directory = out / name
    directory.mkdir(exist_ok=True)
    size = next(iter(layers.values())).size
    for layer, img in layers.items():
        img.save(directory / f"{layer}.png", optimize=True)
    meta = {"width": size[0], "height": size[1], **meta}
    (out / f"{name}.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(f"{name}/  {', '.join(layers)}  {size[0]}x{size[1]}  {meta}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("pdf", type=Path, help="local copy of the SELPHY CP1300 user guide (German)")
    parser.add_argument("--camera", type=Path,
                        help="local copy of the Canon EOS 1000D user guide (German), e.g. "
                             "CUG_EOS1000D_DE_Flat.pdf")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT, help="output directory")
    args = parser.parse_args(argv)

    doc = pymupdf.open(str(args.pdf))
    if doc.page_count != EXPECTED_PAGES:
        print(f"warning: expected {EXPECTED_PAGES} pages, found {doc.page_count}; "
              "regions may not match this edition", file=sys.stderr)
    pymupdf.TOOLS.set_icc(True)  # colour-managed rendering of the plain pictures, as in newer versions
    detect_colour_conversion(doc)
    args.out.mkdir(parents=True, exist_ok=True)
    for name, (page, x, y, w, h) in PICTURES.items():
        img = picture(doc, page, x, y, w, h)
        img.save(args.out / f"{name}.png", optimize=True)
        print(f"{name}.png  {img.width}x{img.height}")
    for name, build in SCENES.items():
        save_scene(args.out, name, *build(doc))
    if args.camera:
        camera = pymupdf.open(str(args.camera))
        if camera.page_count != CAMERA_PAGES:
            print(f"warning: expected {CAMERA_PAGES} pages in the camera guide, found "
                  f"{camera.page_count}", file=sys.stderr)
        for name, build in CAMERA_SCENES.items():
            save_scene(args.out, name, *build(camera))
    return 0


if __name__ == "__main__":
    sys.exit(main())
