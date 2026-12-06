"""Artwork for the collage: SVG rendering and the motif text.

SVG files are rendered with librsvg (full SVG incl. patterns, filters, masks and CSS) via
PyGObject and cairo. A motif may contain a text field: an invisible element with
`id="text"` (e.g. `<rect id="text" ... fill="none"/>`). The text (the configured motif text or
the field's `data-text`) is set centred into that field, as large as fits. Optional
attributes on the field: `data-font` (a font file of the user interface, e.g.
"GreatVibes-Regular.ttf"), `data-color` (e.g. "#3d4a3a") and `data-text` (default text).
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

PACKAGE_DIR = Path(__file__).resolve().parent.parent
THEMES_DIR = PACKAGE_DIR / "themes"  # per style: <style>/background.svg, <style>/motif.svg
FONTS_DIR = PACKAGE_DIR / "ui" / "fonts"
DEFAULT_FONT = "Nunito-Bold.ttf"
DEFAULT_COLOR = "#1d2433"
TEXT_ID = "text"
LINE_BREAK = "|"  # in the configured motif text: "Anna & Ben|12.06.2027"
LINE_SPACING = 1.15  # line height relative to the font size


class ArtworkError(Exception):
    """An SVG file cannot be rendered (librsvg missing, invalid file)."""


@dataclass(frozen=True)
class TextField:
    box: tuple[float, float, float, float]  # x, y, width, height in pixels of the rendering
    font: str = DEFAULT_FONT
    color: str = DEFAULT_COLOR
    default: str = ""


def theme_file(style: str, kind: str) -> Path:
    """Built-in artwork of a style; `kind` is "background" or "motif"."""
    return THEMES_DIR / style / f"{kind}.svg"


def _rsvg():
    try:
        import gi
        gi.require_version("Rsvg", "2.0")
        from gi.repository import Rsvg
        import cairo
    except (ImportError, ValueError) as exc:
        raise ArtworkError(f"librsvg not available: {exc}") from exc
    return Rsvg, cairo


def _open(path: Path):
    Rsvg, cairo = _rsvg()
    try:
        handle = Rsvg.Handle.new_from_file(str(path))
    except Exception as exc:  # GLib.Error: parse errors and unreadable files
        raise ArtworkError(f"invalid SVG: {exc}") from exc
    ok, width, height = handle.get_intrinsic_size_in_pixels()
    if not ok:  # only a viewBox, no width/height: its proportions count
        _, _, _, _, _, has_viewbox, viewbox = handle.get_intrinsic_dimensions()
        if not has_viewbox or viewbox.width <= 0 or viewbox.height <= 0:
            raise ArtworkError("SVG without size and viewBox")
        width, height = viewbox.width, viewbox.height
    if width <= 0 or height <= 0:
        raise ArtworkError("SVG with empty size")
    return Rsvg, cairo, handle, (width, height)


def svg_aspect(path: Path) -> float:
    """Width / height of the drawing."""
    width, height = _open(path)[3]
    return width / height


def render_svg(path: Path, size: tuple[int, int]) -> tuple[Image.Image, TextField | None]:
    """Render the SVG into an RGBA image of `size` (stretched only if the proportions differ;
    callers pass the drawing's proportions) and find its text field."""
    Rsvg, cairo, handle, natural = _open(path)
    width, height = size
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, width, height)
    ctx = cairo.Context(surface)
    viewport = Rsvg.Rectangle()
    viewport.x, viewport.y, viewport.width, viewport.height = 0, 0, width, height
    try:
        handle.render_document(ctx, viewport)
    except Exception as exc:
        raise ArtworkError(f"SVG not rendered: {exc}") from exc
    surface.flush()
    # cairo stores premultiplied ARGB in native byte order (little endian: B, G, R, A)
    image = Image.frombuffer("RGBa", size, bytes(surface.get_data()), "raw", "BGRa",
                             surface.get_stride(), 1).convert("RGBA")
    field = None
    # librsvg returns the geometry for the drawing's natural size, whatever the viewport:
    # ask for that size and scale to the rendering
    natural_viewport = Rsvg.Rectangle()
    natural_viewport.x, natural_viewport.y = 0, 0
    natural_viewport.width, natural_viewport.height = natural
    try:
        found, _ink, logical = handle.get_geometry_for_layer(f"#{TEXT_ID}", natural_viewport)
    except Exception:  # no element with this id
        found = False
    if found and logical.width > 0 and logical.height > 0:
        attrs = _text_attributes(path)
        sx, sy = width / natural[0], height / natural[1]
        field = TextField((logical.x * sx, logical.y * sy, logical.width * sx, logical.height * sy),
                          font=attrs.get("data-font") or DEFAULT_FONT,
                          color=attrs.get("data-color") or DEFAULT_COLOR,
                          default=attrs.get("data-text", ""))
    return image, field


def _text_attributes(path: Path) -> dict[str, str]:
    """Attributes of the text field (librsvg does not expose them)."""
    try:
        for element in ET.parse(path).iter():
            if element.get("id") == TEXT_ID:
                return dict(element.attrib)
    except (ET.ParseError, OSError):
        pass
    return {}


def _font_path(name: str) -> Path:
    path = (FONTS_DIR / name).resolve()
    if path.parent != FONTS_DIR or not path.is_file():
        return FONTS_DIR / DEFAULT_FONT
    return path


def draw_text(image: Image.Image, field: TextField, text: str) -> None:
    """Set `text` (lines separated by "|") centred into the field, as large as fits."""
    lines = [line.strip() for line in text.split(LINE_BREAK) if line.strip()]
    if not lines:
        return
    x, y, width, height = field.box
    font_path = _font_path(field.font)
    draw = ImageDraw.Draw(image)

    def measure(size: int):
        font = ImageFont.truetype(str(font_path), size)
        widths = [draw.textlength(line, font=font) for line in lines]
        # ascent + descent of the font: the same height for every line, whatever its letters
        ascent, descent = font.getmetrics()
        return font, widths, ascent + descent, ascent

    def fits(size: int) -> bool:
        _, widths, line_h, _ = measure(size)
        total = line_h + (len(lines) - 1) * size * LINE_SPACING
        return max(widths) <= width and total <= height

    low, high = 4, max(4, int(height))
    while low < high:  # largest size that fits
        mid = (low + high + 1) // 2
        if fits(mid):
            low = mid
        else:
            high = mid - 1
    font, widths, line_h, ascent = measure(low)
    total = line_h + (len(lines) - 1) * low * LINE_SPACING
    top = y + (height - total) / 2
    for i, (line, line_w) in enumerate(zip(lines, widths)):
        baseline = top + ascent + i * low * LINE_SPACING
        draw.text((x + (width - line_w) / 2, baseline), line, font=font, fill=field.color,
                  anchor="ls")
