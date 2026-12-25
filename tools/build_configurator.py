#!/usr/bin/env python3
"""Build the configurator web page for photobox.toml (published on GitHub Pages).

    tools/build_configurator.py --out _site [--screenshots]

Copies the page (web/configurator) and writes schema.json next to it: every setting from
config.py, the collage geometry, the rules of the motif text and, per style, its artwork.
The theme SVGs and the fonts of the user interface are copied as they are, so that the
preview uses the same drawings and the same fonts as the box.

With --screenshots the real start screen of every style is recorded, light and dark
(photobox-style-preview; needs PyQt5 and a display, in CI e.g. xvfb-run). Without it the
page shows the collage preview only.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "src"))

from PIL import Image  # noqa: E402

from photobox import __version__  # noqa: E402
from photobox.core import artwork, collage, config  # noqa: E402

WEB_DIR = REPO / "web" / "configurator"
START_SCREEN = "Bereit"
SCREEN_WIDTH = 800  # px of the recorded start screens on the page (the screen is 1280 wide)


def build_schema(styles: dict[str, dict[str, str]], fonts: list[str]) -> dict:
    return {
        "version": __version__,
        "config": config.schema(),
        "collage": {
            "print_size": list(collage.PRINT_SIZE),
            "margin_x": collage.MARGIN_X,
            "margin_y": collage.MARGIN_Y,
            "gap": collage.GAP,
            "max_tiles": collage.MAX_TILES,
        },
        "artwork": {
            "text_id": artwork.TEXT_ID,
            "line_break": artwork.LINE_BREAK,
            "line_spacing": artwork.LINE_SPACING,
            "default_font": artwork.DEFAULT_FONT,
            "default_color": artwork.DEFAULT_COLOR,
        },
        "fonts": fonts,
        "styles": styles,
    }


def record_start_screens(out: Path) -> dict[tuple[str, bool], str]:
    """Record the start screen of every style, light and dark; returns the page paths."""
    shots = {}
    with tempfile.TemporaryDirectory() as tmp:
        for style in config.STYLES:
            for dark in (False, True):
                cmd = [sys.executable, "-m", "photobox.ui.style_preview", "--style", style,
                       "--screenshots", tmp, "--screen", START_SCREEN]
                if dark:
                    cmd.append("--dark")
                subprocess.run(cmd, check=True, cwd=REPO,
                               env={**os.environ, "PYTHONPATH": str(REPO / "src")})
                variant = "-dunkel" if dark else ""
                png = next(Path(tmp).glob(f"{style}{variant}-*-{START_SCREEN}.png"))
                name = f"screens/{style}{variant}.jpg"
                with Image.open(png) as img:
                    height = round(img.height * SCREEN_WIDTH / img.width)
                    img.convert("RGB").resize((SCREEN_WIDTH, height), Image.LANCZOS).save(
                        out / name, "JPEG", quality=85)
                png.unlink()
                shots[(style, dark)] = name
    return shots


def build(out: Path, screenshots: bool) -> None:
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(WEB_DIR, out, ignore=shutil.ignore_patterns("tests", "package.json"))

    shutil.copytree(artwork.FONTS_DIR, out / "fonts")
    fonts = sorted(p.name for p in artwork.FONTS_DIR.iterdir() if p.suffix.lower() in (".ttf", ".otf"))

    shots = {}
    if screenshots:
        (out / "screens").mkdir()
        shots = record_start_screens(out)

    styles = {}
    for style in config.STYLES:
        entry = {}
        for kind in ("background", "motif"):
            source = artwork.theme_file(style, kind)
            if source.is_file():
                target = out / "themes" / style / source.name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, target)
                entry[kind] = f"themes/{style}/{source.name}"
        if shots:
            entry["screen"] = shots[(style, False)]
            entry["screen_dark"] = shots[(style, True)]
        styles[style] = entry

    schema = build_schema(styles, fonts)
    (out / "schema.json").write_text(json.dumps(schema, ensure_ascii=False, indent=1) + "\n",
                                     encoding="utf-8")
    (out / ".nojekyll").touch()  # serve the files as they are


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, required=True, help="output directory (replaced)")
    parser.add_argument("--screenshots", action="store_true",
                        help="record the start screens (needs PyQt5 and a display)")
    args = parser.parse_args(argv)
    build(args.out, args.screenshots)
    print(f"configurator built in {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
