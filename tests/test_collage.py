import io

import pytest
from PIL import Image

from photobox.core.collage import (GAP, MARGIN_X, MARGIN_Y, PRINT_SIZE, Design, compose,
                                   load_design, photo_count)
from photobox.core.config import CollageConfig

RED, GREEN, BLUE, YELLOW = (220, 30, 30), (30, 200, 30), (30, 30, 220), (230, 220, 20)
WIDTH, HEIGHT = PRINT_SIZE
CELL_W = (WIDTH - 2 * MARGIN_X - GAP) // 2
CELL_H = (HEIGHT - 2 * MARGIN_Y - GAP) // 2


def jpeg(color, size=(600, 400)) -> bytes:
    out = io.BytesIO()
    Image.new("RGB", size, color).save(out, "JPEG")
    return out.getvalue()


def decode(data: bytes) -> Image.Image:
    return Image.open(io.BytesIO(data)).convert("RGB")


def centre(index: int) -> tuple[int, int]:
    """Centre of a tile of the 2×2 grid, reading order from 0."""
    return (MARGIN_X + (index % 2) * (CELL_W + GAP) + CELL_W // 2,
            MARGIN_Y + (index // 2) * (CELL_H + GAP) + CELL_H // 2)


def close(pixel, color, tolerance=30) -> bool:
    return all(abs(a - b) <= tolerance for a, b in zip(pixel, color))


def test_plain_collage_is_white_around_the_photos():
    img = decode(compose([jpeg(RED)] * 4))
    assert img.size == PRINT_SIZE
    assert close(img.getpixel((10, 10)), (255, 255, 255))
    assert close(img.getpixel(centre(3)), RED)


def test_background_fills_margin_and_gaps():
    design = Design(background=Image.new("RGB", PRINT_SIZE, BLUE))
    img = decode(compose([jpeg(RED)] * 4, design=design))
    assert close(img.getpixel((10, 10)), BLUE)
    assert close(img.getpixel((WIDTH // 2, HEIGHT // 2)), BLUE)  # gap between the tiles
    assert close(img.getpixel(centre(0)), RED)


@pytest.mark.parametrize("position", [1, 2, 3, 4])
def test_motif_takes_its_tile_and_photos_fill_the_rest(position):
    design = Design(motif=Image.new("RGBA", (300, 200), GREEN), motif_position=position)
    img = decode(compose([jpeg(RED), jpeg(BLUE), jpeg(YELLOW)], design=design))
    others = iter([RED, BLUE, YELLOW])
    for index in range(4):
        expected = GREEN if index == position - 1 else next(others)
        assert close(img.getpixel(centre(index)), expected), index


def test_motif_is_not_cut_and_background_shows_around_it():
    # a very wide motif keeps its proportions: above and below it the background is visible
    design = Design(background=Image.new("RGB", PRINT_SIZE, BLUE),
                    motif=Image.new("RGBA", (800, 100), GREEN), motif_position=1)
    img = decode(compose([jpeg(RED)] * 3, design=design))
    x, y = centre(0)
    assert close(img.getpixel((x, y)), GREEN)
    assert close(img.getpixel((MARGIN_X + 2, y)), GREEN)  # full width of the tile
    assert close(img.getpixel((x, MARGIN_Y + 5)), BLUE)  # above the motif


def test_transparent_parts_of_the_motif_show_the_background():
    motif = Image.new("RGBA", (300, 200), (0, 0, 0, 0))
    motif.paste((*GREEN, 255), (100, 50, 200, 150))
    design = Design(background=Image.new("RGB", PRINT_SIZE, BLUE), motif=motif)
    img = decode(compose([jpeg(RED)] * 3, design=design))
    x, y = centre(0)
    assert close(img.getpixel((x, y)), GREEN)
    assert close(img.getpixel((MARGIN_X + 5, MARGIN_Y + 5)), BLUE)


def test_motif_with_fewer_photos_uses_a_smaller_grid():
    design = Design(motif=Image.new("RGBA", (300, 200), GREEN), motif_position=4)
    img = decode(compose([jpeg(RED)], design=design))  # 2 tiles side by side
    assert close(img.getpixel((MARGIN_X + 20, HEIGHT // 2)), RED)
    assert close(img.getpixel((WIDTH - MARGIN_X - 20, HEIGHT // 2)), GREEN)


def test_progress_counts_photos_only():
    calls = []
    design = Design(motif=Image.new("RGBA", (30, 20), GREEN))
    compose([jpeg(RED)] * 3, design=design, progress=lambda d, t: calls.append((d, t)))
    assert calls == [(1, 3), (2, 3), (3, 3)]


def test_photo_count():
    assert photo_count(4, Design()) == 4
    motif = Design(motif=Image.new("RGBA", (1, 1)))
    assert photo_count(4, motif) == 3
    assert photo_count(2, motif) == 2


def test_load_design_reads_files_from_the_stick(tmp_path):
    Image.new("RGB", (400, 300), BLUE).save(tmp_path / "hintergrund.jpg")
    Image.new("RGBA", (300, 200), GREEN).save(tmp_path / "motiv.png")
    design, warnings = load_design(
        tmp_path, CollageConfig(background="hintergrund.jpg", motif="motiv.png", motif_position=3))
    assert warnings == []
    assert design.background.size == PRINT_SIZE  # scaled to fill the print
    assert design.motif.mode == "RGBA"
    assert design.motif_position == 3


def test_load_design_without_settings_is_empty(tmp_path):
    assert load_design(tmp_path, CollageConfig()) == (Design(), [])


def test_load_design_leaves_out_bad_files(tmp_path):
    (tmp_path / "kaputt.jpg").write_bytes(b"no image")
    (tmp_path.parent / "fremd.png").write_bytes(jpeg(RED))
    design, warnings = load_design(
        tmp_path, CollageConfig(background="fehlt.jpg", motif="kaputt.jpg"))
    assert design == Design()
    assert len(warnings) == 2
    design, warnings = load_design(tmp_path, CollageConfig(motif="../fremd.png"))
    assert design.motif is None and "outside" in warnings[0]
    design, warnings = load_design(None, CollageConfig(motif="motiv.png"))
    assert design.motif is None and len(warnings) == 1
