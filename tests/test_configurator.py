"""The configurator web page: build output and the same rules as the box.

The rules of the page (web/configurator/settings.js) are run with Node and compared with
load_config / render_config; skipped where Node is not installed.
"""

import base64
import json
import shutil
import subprocess
import sys
from dataclasses import asdict
from pathlib import Path

import pytest

from photobox.core.artwork import _text_attributes, theme_file
from photobox.core.config import STYLES, Config, load_config, render_config, schema

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "tools"))
import build_configurator  # noqa: E402

CHECK = REPO / "web" / "configurator" / "tests" / "check.mjs"


def test_build_writes_page_schema_artwork_and_fonts(tmp_path):
    out = tmp_path / "site"
    build_configurator.build(out, screenshots=False)
    for name in ("index.html", "app.js", "settings.js", "preview.js", "style.css",
                 "vendor/smol-toml/parse.js", "vendor/smol-toml/LICENSE", ".nojekyll"):
        assert (out / name).is_file(), name
    assert not (out / "tests").exists() and not (out / "package.json").exists()
    data = json.loads((out / "schema.json").read_text(encoding="utf-8"))
    assert data["config"] == json.loads(json.dumps(schema()))
    assert list(data["styles"]) == list(STYLES)
    for style, entry in data["styles"].items():
        assert "screen" not in entry  # only with --screenshots
        for kind in ("background", "motif"):
            assert (out / entry[kind]).read_bytes() == theme_file(style, kind).read_bytes()
        font = _text_attributes(theme_file(style, "motif")).get("data-font")
        assert font in data["fonts"] and (out / "fonts" / font).is_file()
    assert data["artwork"]["default_font"] in data["fonts"]


SAMPLES = {
    "leer": b"",
    "gueltig": """
[ui]
style = "disco"
dark_ready = true
[flow]
shots = 3
printing_enabled = false
[collage]
background = "stil"
motif = "motiv.svg"
motif_position = 4
motif_text = 'Anna & Ben|"12.06." \\ Grüße'
[flash]
capture = 1
idle = 0.05
""".encode(),
    "fehlerhaft": """
nummer = 5
[ui]
style = "gibtsnicht"
dark_ready = "ja"
farbe = "rot"
[flow]
shots = 9
countdown_first = 0.5
[extra]
x = 1
[flash]
preview = 2.5
""".encode(),
    "syntaxfehler": b"[ui\nstyle = disco\n",
    "ansi": '[collage]\nmotif_text = "Grüße aus Köln"\n'.encode("cp1252"),
    "bom": '\ufeff[ui]\nstyle = "hochzeit"\n'.encode(),
}


@pytest.mark.skipif(shutil.which("node") is None, reason="Node not installed")
def test_page_reads_and_writes_files_like_the_box(tmp_path):
    files = [base64.b64encode(data).decode() for data in SAMPLES.values()]
    run = subprocess.run(["node", str(CHECK)], input=json.dumps({"schema": schema(), "files": files}),
                         capture_output=True, text=True, check=True)
    for (name, data), page in zip(SAMPLES.items(), json.loads(run.stdout)):
        stick = tmp_path / name
        stick.mkdir()
        (stick / "photobox.toml").write_bytes(data)
        box = load_config(stick)
        assert page["values"] == asdict(box.config), name
        assert len(page["notes"]) == len(box.notes), (name, page["notes"], box.notes)
        assert page["rendered"] == render_config(box.config), name
    assert json.loads(run.stdout)[0]["rendered"] == render_config(Config())
