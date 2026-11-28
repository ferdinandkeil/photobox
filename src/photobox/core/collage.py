"""Collage composition.

Phase 1: a simple grid as a placeholder. Layout, safety margin and background follow in phase 3.
"""

from __future__ import annotations

import io

from PIL import Image, ImageOps

# Native print size of the SELPHY CP1300 postcard incl. overscan, landscape, 300 dpi
PRINT_SIZE = (1872, 1248)
MARGIN = 72  # px, ~6 mm safety margin at 300 dpi
GAP = 24  # px between photos


def compose(images: list[bytes], size: tuple[int, int] = PRINT_SIZE) -> bytes:
    """Arrange up to four JPEG images in a 2×2 grid and return the collage as JPEG."""
    if not images:
        raise ValueError("no images")
    width, height = size
    canvas = Image.new("RGB", size, "white")
    cols, rows = (1, 1) if len(images) == 1 else (2, 2) if len(images) > 2 else (2, 1)
    cell_w = (width - 2 * MARGIN - (cols - 1) * GAP) // cols
    cell_h = (height - 2 * MARGIN - (rows - 1) * GAP) // rows
    for i, data in enumerate(images[: cols * rows]):
        with Image.open(io.BytesIO(data)) as img:
            # Let the JPEG decoder downscale (1/2, 1/4, 1/8) to at least the cell size:
            # decoding a 10 MP photo at full size takes seconds on a Raspberry Pi 3
            img.draft("RGB", (cell_w, cell_h))
            tile = ImageOps.fit(img.convert("RGB"), (cell_w, cell_h), Image.LANCZOS)
        x = MARGIN + (i % cols) * (cell_w + GAP)
        y = MARGIN + (i // cols) * (cell_h + GAP)
        canvas.paste(tile, (x, y))
    out = io.BytesIO()
    canvas.save(out, "JPEG", quality=92, dpi=(300, 300))
    return out.getvalue()
