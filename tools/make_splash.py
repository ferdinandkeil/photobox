#!/usr/bin/env python3
"""Draw the boot screen images for the Plymouth theme (own drawing, no third-party art).

    tools/make_splash.py <output directory>

Writes splash.png (camera symbol and the word "Photobox" on a transparent background, the
light background colour comes from the theme script) and dot.png (loading indicator).
"""

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

REPO = Path(__file__).resolve().parent.parent
FONT = REPO / "src" / "photobox" / "ui" / "fonts" / "Nunito-Bold.ttf"
INK = (29, 36, 51, 255)  # text colour of the standard style
BLUE = (26, 115, 200, 255)  # accent of the standard style


def splash() -> Image.Image:
    img = Image.new("RGBA", (900, 520), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # camera: body, viewfinder hump, lens, flash
    d.rounded_rectangle([270, 60, 630, 300], radius=44, outline=INK, width=14)
    d.polygon([(370, 60), (400, 20), (500, 20), (530, 60)], outline=INK, fill=None, width=14)
    d.ellipse([370, 110, 530, 270], outline=INK, width=14)
    d.ellipse([410, 150, 490, 230], fill=BLUE)
    d.rounded_rectangle([555, 90, 600, 120], radius=8, fill=BLUE)
    font = ImageFont.truetype(str(FONT), 120)
    w = d.textlength("Photobox", font=font)
    d.text(((img.width - w) / 2, 340), "Photobox", font=font, fill=INK)
    return img


def dot() -> Image.Image:
    img = Image.new("RGBA", (24, 24), (0, 0, 0, 0))
    ImageDraw.Draw(img).ellipse([0, 0, 23, 23], fill=BLUE)
    return img


def main() -> int:
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    splash().save(out / "splash.png")
    dot().save(out / "dot.png")
    return 0


if __name__ == "__main__":
    sys.exit(main())
