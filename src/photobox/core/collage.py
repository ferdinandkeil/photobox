"""Collage composition.

Phase 1: a simple grid as a placeholder. Layout, safety margin and background follow in phase 3.
"""

from __future__ import annotations

import io
from collections.abc import Callable

from PIL import Image, ImageOps

# Native print size of the SELPHY CP1300 postcard incl. overscan, landscape, 300 dpi
PRINT_SIZE = (1872, 1248)
# Margin at 300 dpi, set after test prints on the CP1300 (crop at the perforation measured:
# left 6 mm, right 4 mm, top 4 mm, bottom 3 mm, varying by about 1 mm). 7 mm all round keeps
# every photo inside the perforation whatever the feed; the white border is uneven instead
# (a 2 mm bleed cut up to 3 mm off the photos, decided 29.11.2026).
MARGIN_X = 83  # px, 7 mm left and right
MARGIN_Y = 83  # px, 7 mm top and bottom
GAP = 24  # px between photos


def compose(images: list[bytes], size: tuple[int, int] = PRINT_SIZE,
            progress: Callable[[int, int], None] | None = None) -> bytes:
    """Arrange up to four JPEG images in a 2×2 grid and return the collage as JPEG.
    `progress(done, total)` is called after each photo."""
    if not images:
        raise ValueError("no images")
    width, height = size
    canvas = Image.new("RGB", size, "white")
    cols, rows = (1, 1) if len(images) == 1 else (2, 2) if len(images) > 2 else (2, 1)
    cell_w = (width - 2 * MARGIN_X - (cols - 1) * GAP) // cols
    cell_h = (height - 2 * MARGIN_Y - (rows - 1) * GAP) // rows
    for i, data in enumerate(images[: cols * rows]):
        with Image.open(io.BytesIO(data)) as img:
            # Let the JPEG decoder downscale (1/2, 1/4, 1/8) to at least the cell size:
            # decoding a 10 MP photo at full size takes seconds on a Raspberry Pi 3
            img.draft("RGB", (cell_w, cell_h))
            tile = ImageOps.fit(img.convert("RGB"), (cell_w, cell_h), Image.LANCZOS)
        x = MARGIN_X + (i % cols) * (cell_w + GAP)
        y = MARGIN_Y + (i // cols) * (cell_h + GAP)
        canvas.paste(tile, (x, y))
        if progress:
            progress(i + 1, min(len(images), cols * rows))
    out = io.BytesIO()
    canvas.save(out, "JPEG", quality=92, dpi=(300, 300))
    return out.getvalue()
