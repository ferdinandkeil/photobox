#!/usr/bin/env python3
"""Extract the guide illustrations from a local copy of the Canon SELPHY CP1300 user guide.

The illustrations are copyrighted by Canon and therefore not part of the repository. This
script renders them reproducibly from the PDF (German edition, 85 pages) into assets/guides/.

    tools/extract_guide_images.py SELPHY_CP1300_Printer_User_Guide_DE.pdf

Requires `pdftocairo` (poppler-utils) and Pillow.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageChops

REPO = Path(__file__).resolve().parent.parent
DEFAULT_OUT = REPO / "assets" / "guides"
EXPECTED_PAGES = 85
DPI = 600
PADDING = 16  # px of white kept around the trimmed drawing

# name: (page, x, y, width, height) in PDF points (1/72 inch), generously around the drawing;
# the result is trimmed to the drawing automatically.
REGIONS: dict[str, tuple[int, float, float, float, float]] = {
    # Page 16: inserting the ink cassette
    "ink_cassette": (16, 4, 115, 124, 84),  # cassette with format label
    "ink_open": (16, 10, 198, 128, 86),  # opening the cassette cover (handbook says "close")
    "ink_insert": (16, 10, 290, 128, 82),
    "ink_close": (16, 10, 371, 128, 86),
    # Page 17: cassette lock, paper cassette
    "ink_lock": (17, 282, 42, 122, 116),
    "paper_open": (17, 10, 198, 122, 104),
    "paper_load": (17, 10, 303, 130, 130),
    # Page 18: paper cassette
    "paper_inner_close": (18, 10, 138, 132, 74),
    "paper_cover_open": (18, 22, 238, 120, 98),
    "paper_insert": (18, 10, 336, 132, 94),
}


def page_count(pdf: Path) -> int:
    out = subprocess.run(["pdfinfo", str(pdf)], check=True, capture_output=True, text=True).stdout
    for line in out.splitlines():
        if line.startswith("Pages:"):
            return int(line.split()[1])
    return 0


def render(pdf: Path, page: int, x: float, y: float, w: float, h: float, tmp: Path) -> Image.Image:
    scale = DPI / 72
    base = tmp / "region"
    subprocess.run(["pdftocairo", "-png", "-singlefile", "-r", str(DPI),
                    "-f", str(page), "-l", str(page),
                    "-x", str(round(x * scale)), "-y", str(round(y * scale)),
                    "-W", str(round(w * scale)), "-H", str(round(h * scale)),
                    str(pdf), str(base)], check=True)
    with Image.open(base.with_suffix(".png")) as img:
        return img.convert("RGB")


def trim(img: Image.Image) -> Image.Image:
    """Cut away the white surroundings, keep a small margin."""
    background = Image.new("RGB", img.size, "white")
    # ignore faint anti-aliasing noise
    diff = ImageChops.difference(img, background).convert("L").point(lambda v: 255 if v > 12 else 0)
    box = diff.getbbox()
    if box is None:
        return img
    left, top, right, bottom = box
    return img.crop((max(0, left - PADDING), max(0, top - PADDING),
                     min(img.width, right + PADDING), min(img.height, bottom + PADDING)))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("pdf", type=Path, help="local copy of the SELPHY CP1300 user guide (German)")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT, help="output directory")
    args = parser.parse_args(argv)

    pages = page_count(args.pdf)
    if pages != EXPECTED_PAGES:
        print(f"warning: expected {EXPECTED_PAGES} pages, found {pages}; "
              "regions may not match this edition", file=sys.stderr)
    args.out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        for name, (page, x, y, w, h) in REGIONS.items():
            img = trim(render(args.pdf, page, x, y, w, h, Path(tmp)))
            img.save(args.out / f"{name}.png", optimize=True)
            print(f"{name}.png  {img.width}x{img.height}  (page {page})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
