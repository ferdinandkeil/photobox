import pytest
from PIL import Image

from photobox.core.artwork import (THEMES_DIR, ArtworkError, TextField, draw_text, render_svg,
                                   svg_aspect, theme_file)
from photobox.core.collage import PRINT_SIZE, load_design
from photobox.core.config import STYLES, THEME_ARTWORK, CollageConfig

SVG = """<svg xmlns="http://www.w3.org/2000/svg" width="200" height="100" viewBox="0 0 200 100">
  <defs><pattern id="p" width="10" height="10" patternUnits="userSpaceOnUse">
    <rect width="5" height="10" fill="#0000ff"/></pattern></defs>
  <rect width="100" height="100" fill="url(#p)"/>
  <rect id="text" x="110" y="20" width="80" height="60" fill="none"
        data-font="Lobster-Regular.ttf" data-color="#ff0000" data-text="Hallo"/>
</svg>"""


def ink_box(img: Image.Image) -> tuple[int, int, int, int] | None:
    """Bounding box of non-transparent pixels."""
    return img.getchannel("A").getbbox()


def test_render_svg_with_pattern_and_text_field(tmp_path):
    path = tmp_path / "motiv.svg"
    path.write_text(SVG)
    assert svg_aspect(path) == 2.0
    img, field = render_svg(path, (400, 200))  # twice the natural size
    assert img.size == (400, 200) and img.mode == "RGBA"
    assert img.getpixel((2, 2))[2] > 200 and img.getpixel((12, 2))[3] == 0  # pattern stripes
    assert field.box == (220, 40, 160, 120)  # scaled to the rendering
    assert (field.font, field.color, field.default) == ("Lobster-Regular.ttf", "#ff0000", "Hallo")


def test_text_is_centred_inside_the_field():
    img = Image.new("RGBA", (400, 200), (0, 0, 0, 0))
    draw_text(img, TextField((100, 50, 200, 100), color="#ff0000"), "Anna & Ben|12.06.2027")
    left, top, right, bottom = ink_box(img)
    assert 100 <= left and right <= 300 and 50 <= top and bottom <= 150
    assert abs((left + right) / 2 - 200) < 4
    assert right - left > 180  # as large as fits: nearly the full width


def test_unknown_font_falls_back_to_default():
    img = Image.new("RGBA", (200, 100), (0, 0, 0, 0))
    draw_text(img, TextField((0, 0, 200, 100), font="../../etc/passwd"), "Hallo")
    assert ink_box(img) is not None


def test_invalid_svg_is_an_artwork_error(tmp_path):
    path = tmp_path / "kaputt.svg"
    path.write_text("<svg")
    with pytest.raises(ArtworkError):
        render_svg(path, (10, 10))


@pytest.mark.parametrize("style", STYLES)
def test_every_style_has_artwork_with_text_field(style):
    background, field = render_svg(theme_file(style, "background"), PRINT_SIZE)
    assert field is None and background.getchannel("A").getextrema() == (255, 255)
    motif_path = theme_file(style, "motif")
    motif, field = render_svg(motif_path, (841, 529))
    assert abs(svg_aspect(motif_path) - 841 / 529) < 0.01  # the shape of a tile
    assert field is not None and field.default
    assert (THEMES_DIR.parent / "ui" / "fonts" / field.font).is_file()


def test_theme_artwork_with_custom_text(tmp_path):
    cfg = CollageConfig(background=THEME_ARTWORK, motif=THEME_ARTWORK,
                        motif_text="Anna & Ben|12.06.2027")
    design, warnings = load_design(None, cfg, style="hochzeit")
    assert warnings == []
    assert design.background.size == PRINT_SIZE and design.background.mode == "RGB"
    assert design.motif.width == PRINT_SIZE[0]  # rendered large, sharp in any tile
    default, _ = load_design(None, CollageConfig(motif=THEME_ARTWORK), style="hochzeit")
    assert design.motif.tobytes() != default.motif.tobytes()  # the text differs


def test_svg_from_the_stick(tmp_path):
    (tmp_path / "motiv.svg").write_text(SVG)
    (tmp_path / "hintergrund.svg").write_text(SVG)
    design, warnings = load_design(
        tmp_path, CollageConfig(background="hintergrund.svg", motif="motiv.svg",
                                motif_text="Hallo Welt"))
    assert warnings == []
    assert design.background.size == PRINT_SIZE
    assert design.motif.size == (PRINT_SIZE[0], PRINT_SIZE[0] // 2)


def test_motif_text_needs_a_text_field(tmp_path):
    Image.new("RGB", (40, 30), "red").save(tmp_path / "motiv.png")
    design, warnings = load_design(tmp_path, CollageConfig(motif="motiv.png", motif_text="Hallo"))
    assert design.motif is not None
    assert "motif_text not shown" in warnings[0]


def test_preview_builds_the_collage(tmp_path):
    import io

    from photobox.ui.collage_preview import build
    (tmp_path / "photobox.toml").write_text('[ui]\nstyle = "disco"\n[collage]\nmotif = "stil"\n')
    data, warnings = build(tmp_path, {"background": THEME_ARTWORK}, {})
    assert warnings == []
    assert Image.open(io.BytesIO(data)).size == PRINT_SIZE
