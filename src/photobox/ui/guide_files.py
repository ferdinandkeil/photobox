"""Where guides (QML) and their illustrations live.

Guides are part of the package (`ui/guides/<name>.qml`). Their illustrations come from the
Canon user guide and are not in the repository: `tools/extract_guide_images.py` renders them
into `assets/guides/`. PHOTOBOX_GUIDE_ASSETS overrides that location.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

GUIDES_DIR = Path(__file__).parent / "guides"
_REPO_ASSETS = Path(__file__).resolve().parents[3] / "assets" / "guides"


def assets_dir() -> Path:
    return Path(os.environ.get("PHOTOBOX_GUIDE_ASSETS", _REPO_ASSETS))


def guide_path(name: str) -> Path | None:
    """QML file of a guide, None if there is no such guide (the box then shows text only)."""
    if not name or not name.replace("_", "").isalnum():
        return None
    path = GUIDES_DIR / f"{name}.qml"
    return path if path.is_file() else None


def guide_names() -> list[str]:
    return sorted(p.stem for p in GUIDES_DIR.glob("*.qml") if p.stem[0].islower())


def scenes() -> dict[str, dict]:
    """Geometry of the layered scenes (`<name>.json` written by the extraction script)."""
    result = {}
    for path in sorted(assets_dir().glob("*.json")):
        try:
            result[path.stem] = json.loads(path.read_text())
        except (OSError, ValueError):
            pass  # a broken file only costs the animation, the guide shows a placeholder
    return result
