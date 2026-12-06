"""Collage composition.

Photos are arranged in a grid of up to four tiles inside a safety margin. Optionally a
background image fills the print behind the photos, and a motif (e.g. names and date of the
event) takes one tile instead of a photo. Both are files on the USB stick (JPG, PNG or SVG) or
the artwork of the chosen style (`themes/`), named in `photobox.toml` ([collage]); they are
loaded once at start (`load_design`).
"""

from __future__ import annotations

import io
import logging
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageOps

from photobox.core.artwork import ArtworkError, draw_text, render_svg, svg_aspect, theme_file
from photobox.core.config import THEME_ARTWORK, CollageConfig

log = logging.getLogger(__name__)

# Native print size of the SELPHY CP1300 postcard incl. overscan, landscape, 300 dpi
PRINT_SIZE = (1872, 1248)
# Margin at 300 dpi, set after test prints on the CP1300 (crop at the perforation measured:
# left 6 mm, right 4 mm, top 4 mm, bottom 3 mm, varying by about 1 mm). 7 mm all round keeps
# every photo inside the perforation whatever the feed; the white border is uneven instead
# (a 2 mm bleed cut up to 3 mm off the photos, decided 29.11.2026).
MARGIN_X = 83  # px, 7 mm left and right
MARGIN_Y = 83  # px, 7 mm top and bottom
GAP = 24  # px between photos
MAX_TILES = 4


@dataclass(frozen=True)
class Design:
    """Background and motif, decoded and ready to paste."""

    background: Image.Image | None = None  # RGB, exactly the print size
    motif: Image.Image | None = None  # RGBA
    motif_position: int = 1  # tile in reading order, 1 = top left


def photo_count(shots: int, design: Design) -> int:
    """Photos per session: the motif takes one of the (at most four) tiles."""
    return min(shots, MAX_TILES - 1) if design.motif is not None else shots


def load_design(directory: Path | None, cfg: CollageConfig, style: str = "standard",
                size: tuple[int, int] = PRINT_SIZE) -> tuple[Design, list[str]]:
    """Load background and motif named in the configuration: files on the stick (`directory`)
    or the artwork of `style`. A missing or unreadable file is reported and left out; the box
    works without it."""
    warnings: list[str] = []

    def locate(name: str, kind: str) -> Path | None:
        if name == THEME_ARTWORK:
            path = theme_file(style, kind)
            if not path.is_file():
                warnings.append(f"no {kind} artwork for style {style!r}, left out")
                return None
            return path
        if directory is None:
            warnings.append(f"{name}: no stick, left out")
            return None
        root = directory.resolve()
        path = (root / name).resolve()
        if not path.is_relative_to(root):
            warnings.append(f"{name}: outside the stick, left out")
            return None
        if not path.is_file():
            warnings.append(f"{name}: not found, left out")
            return None
        return path

    def load_raster(path: Path, bounds: tuple[int, int]) -> Image.Image:
        with Image.open(path) as img:
            img.draft("RGB", bounds)  # JPEG only: decode a large picture at reduced size
            return ImageOps.exif_transpose(img).convert("RGBA")

    background = None
    if cfg.background and (path := locate(cfg.background, "background")):
        try:
            if path.suffix.lower() == ".svg":
                # render large enough to cover the print, keeping the drawing's proportions
                aspect = svg_aspect(path)
                scale = max(size[0] / aspect, size[1])
                background, _ = render_svg(path, (max(size[0], round(scale * aspect)),
                                                  max(size[1], round(scale))))
            else:
                background = load_raster(path, size)
            background = ImageOps.fit(_flatten(background), size, Image.LANCZOS)
        except (OSError, ValueError, Image.DecompressionBombError, ArtworkError) as exc:
            warnings.append(f"{cfg.background}: unreadable, left out ({exc})")
            background = None

    motif = None
    if cfg.motif and (path := locate(cfg.motif, "motif")):
        try:
            if path.suffix.lower() == ".svg":
                # render at the largest size within the print: sharp in any tile
                aspect = svg_aspect(path)
                width = min(size[0], round(size[1] * aspect))
                motif, field = render_svg(path, (width, max(1, round(width / aspect))))
                if field is not None:
                    draw_text(motif, field, cfg.motif_text or field.default)
                elif cfg.motif_text:
                    warnings.append(f"{cfg.motif}: no text field, motif_text not shown")
            else:
                motif = load_raster(path, size)
                if motif.width > size[0] or motif.height > size[1]:
                    motif = ImageOps.contain(motif, size, Image.LANCZOS)  # never needed larger
                if cfg.motif_text:
                    warnings.append(f"{cfg.motif}: not an SVG, motif_text not shown")
        except (OSError, ValueError, Image.DecompressionBombError, ArtworkError) as exc:
            warnings.append(f"{cfg.motif}: unreadable, left out ({exc})")
            motif = None
    return Design(background, motif, cfg.motif_position), warnings


def _flatten(img: Image.Image) -> Image.Image:
    """RGBA → RGB on white (transparent parts of a PNG become white)."""
    canvas = Image.new("RGB", img.size, "white")
    canvas.paste(img, mask=img.getchannel("A"))
    return canvas


def compose(images: list[bytes], size: tuple[int, int] = PRINT_SIZE,
            progress: Callable[[int, int], None] | None = None,
            design: Design = Design()) -> bytes:
    """Arrange up to four tiles (the JPEG images and the motif, if any) in a grid and return
    the collage as JPEG. `progress(done, total)` is called after each photo."""
    if not images:
        raise ValueError("no images")
    width, height = size
    has_motif = design.motif is not None
    images = images[: MAX_TILES - (1 if has_motif else 0)]
    tiles = len(images) + (1 if has_motif else 0)
    cols, rows = (1, 1) if tiles == 1 else (2, 2) if tiles > 2 else (2, 1)
    cell_w = (width - 2 * MARGIN_X - (cols - 1) * GAP) // cols
    cell_h = (height - 2 * MARGIN_Y - (rows - 1) * GAP) // rows

    def cell(index: int) -> tuple[int, int]:
        return (MARGIN_X + (index % cols) * (cell_w + GAP),
                MARGIN_Y + (index // cols) * (cell_h + GAP))

    if design.background is not None:
        canvas = ImageOps.fit(design.background, size, Image.LANCZOS) \
            if design.background.size != size else design.background.copy()
    else:
        canvas = Image.new("RGB", size, "white")
    cells = list(range(tiles))
    if has_motif:
        # The motif stays whole (text must not be cut off) and is centred in its tile;
        # the background shows around it and through transparent parts
        motif_cell = cells.pop(min(design.motif_position, tiles) - 1)
        motif = ImageOps.contain(design.motif, (cell_w, cell_h), Image.LANCZOS)
        x, y = cell(motif_cell)
        canvas.paste(motif, (x + (cell_w - motif.width) // 2, y + (cell_h - motif.height) // 2),
                     mask=motif.getchannel("A"))
    for i, (data, index) in enumerate(zip(images, cells)):
        with Image.open(io.BytesIO(data)) as img:
            # Let the JPEG decoder downscale (1/2, 1/4, 1/8) to at least the cell size:
            # decoding a 10 MP photo at full size takes seconds on a Raspberry Pi 3
            img.draft("RGB", (cell_w, cell_h))
            tile = ImageOps.fit(img.convert("RGB"), (cell_w, cell_h), Image.LANCZOS)
        canvas.paste(tile, cell(index))
        if progress:
            progress(i + 1, len(images))
    out = io.BytesIO()
    canvas.save(out, "JPEG", quality=92, dpi=(300, 300))
    return out.getvalue()
