from photobox.core.config import Config, load_config


def write(tmp_path, text):
    (tmp_path / "photobox.toml").write_text(text, encoding="utf-8")


def test_without_directory_uses_defaults():
    result = load_config(None)
    assert result.config == Config()
    assert result.source is None
    assert result.warnings == []


def test_missing_file_uses_defaults(tmp_path):
    result = load_config(tmp_path)
    assert result.config == Config()
    assert result.warnings == []


def test_valid_values_override_defaults(tmp_path):
    write(tmp_path, "[flow]\ncountdown_first = 7\nprinting_enabled = false\n")
    result = load_config(tmp_path)
    assert result.config.flow.countdown_first == 7
    assert result.config.flow.printing_enabled is False
    assert result.config.flow.shots == 4
    assert result.warnings == []


def test_broken_file_falls_back_to_defaults(tmp_path):
    write(tmp_path, "[flow\ncountdown_first = ")
    result = load_config(tmp_path)
    assert result.config == Config()
    assert len(result.warnings) == 1


def test_wrong_type_is_ignored(tmp_path):
    write(tmp_path, '[flow]\ncountdown_first = "fünf"\nshots = true\n')
    result = load_config(tmp_path)
    assert result.config == Config()
    assert len(result.warnings) == 2


def test_out_of_range_is_ignored(tmp_path):
    write(tmp_path, "[flow]\nshots = 9\ncountdown_next = 2\n")
    result = load_config(tmp_path)
    assert result.config.flow.shots == 4
    assert result.config.flow.countdown_next == 2
    assert len(result.warnings) == 1


def test_unknown_entries_are_reported(tmp_path):
    write(tmp_path, "lose = 2\n[flow]\nfoo = 1\n[bar]\nx = 1\n")
    result = load_config(tmp_path)
    assert result.config == Config()
    # lose (not a section), flow.foo (unknown), [bar] (unknown)
    assert len(result.warnings) == 3


def test_float_values_accept_ints(tmp_path):
    write(tmp_path, "[flash]\nidle = 0\ncapture = 1\n")
    result = load_config(tmp_path)
    assert result.config.flash.idle == 0.0 and result.config.flash.capture == 1.0
    assert result.warnings == []


# ---- template and repair ------------------------------------------------------------------

from photobox.core.config import (BACKUP_SUFFIX, CONFIG_FILENAME, render_config,  # noqa: E402
                                  repair_config)


def test_template_is_written_and_reads_back_as_defaults(tmp_path):
    result = load_config(tmp_path)
    assert "template" in repair_config(tmp_path, result)
    text = (tmp_path / CONFIG_FILENAME).read_text(encoding="utf-8")
    assert 'style = "standard"' in text and "hochzeit" in text
    again = load_config(tmp_path)
    assert again.config == Config() and again.warnings == []
    assert repair_config(tmp_path, again) is None  # a valid file is left alone


def test_faulty_file_keeps_valid_values_and_backs_up(tmp_path):
    original = '[ui]\nstyle = "Hochzeitt"\n[flow]\nshots = 9\ncountdown_first = 7\n'
    write(tmp_path, original)
    result = load_config(tmp_path)
    assert result.config.flow.countdown_first == 7
    assert result.config.ui.style == "standard"
    assert "repaired" in repair_config(tmp_path, result)
    assert (tmp_path / (CONFIG_FILENAME + BACKUP_SUFFIX)).read_text(encoding="utf-8") == original
    text = (tmp_path / CONFIG_FILENAME).read_text(encoding="utf-8")
    assert "Korrigiert" in text and "Hochzeitt" in text
    again = load_config(tmp_path)
    assert again.warnings == [] and again.config.flow.countdown_first == 7


def test_syntax_error_backs_up_and_resets(tmp_path):
    write(tmp_path, '[ui]\nstyle = "disco\n')
    result = load_config(tmp_path)
    assert result.config == Config()
    repair_config(tmp_path, result)
    assert (tmp_path / (CONFIG_FILENAME + BACKUP_SUFFIX)).exists()
    assert load_config(tmp_path).warnings == []


def test_style_is_read(tmp_path):
    write(tmp_path, '[ui]\nstyle = "disco"\n')
    assert load_config(tmp_path).config.ui.style == "disco"


def test_bom_and_ansi_are_accepted(tmp_path):
    (tmp_path / CONFIG_FILENAME).write_bytes('﻿[ui]\nstyle = "rocknroll"\n'.encode("utf-8"))
    result = load_config(tmp_path)
    assert result.config.ui.style == "rocknroll" and result.warnings == []
    (tmp_path / CONFIG_FILENAME).write_bytes('# Größe\n[flow]\nshots = 2\n'.encode("cp1252"))
    result = load_config(tmp_path)
    assert result.config.flow.shots == 2 and len(result.notes) == 1  # rewritten as UTF-8


def test_read_only_stick_is_no_error(tmp_path):
    tmp_path.chmod(0o500)
    try:
        assert "not written" in repair_config(tmp_path, load_config(tmp_path))
    finally:
        tmp_path.chmod(0o700)


def test_strings_round_trip():
    from dataclasses import replace
    config = replace(Config(), camera=replace(Config().camera, focusmode='A "quoted" \\ value'))
    import tomllib
    data = tomllib.loads(render_config(config))
    assert data["camera"]["focusmode"] == 'A "quoted" \\ value'


def test_dark_ready_and_christmas(tmp_path):
    write(tmp_path, '[ui]\nstyle = "weihnachten"\ndark_ready = true\n')
    ui = load_config(tmp_path).config.ui
    assert ui.style == "weihnachten" and ui.dark_ready is True


def test_collage_settings(tmp_path):
    write(tmp_path, '[collage]\nbackground = "hintergrund.jpg"\nmotif = "motiv.png"\n'
                    'motif_position = 5\n')
    result = load_config(tmp_path)
    assert result.config.collage.background == "hintergrund.jpg"
    assert result.config.collage.motif == "motiv.png"
    assert result.config.collage.motif_position == 1  # out of range: default
    assert len(result.warnings) == 1


def test_schema_describes_every_setting():
    import json
    from dataclasses import fields

    from photobox.core.config import STYLES, THEME_ARTWORK, schema

    data = json.loads(json.dumps(schema()))  # plain data
    config = Config()
    assert [s["name"] for s in data["sections"]] == [f.name for f in fields(config)]
    for section in data["sections"]:
        values = getattr(config, section["name"])
        assert section["description"]
        assert [v["key"] for v in section["values"]] == [f.name for f in fields(values)]
        for value in section["values"]:
            assert value["default"] == getattr(values, value["key"])
            assert value["type"] == type(value["default"]).__name__
    style = data["sections"][0]["values"][0]
    assert style["choices"] == list(STYLES)
    shots = next(v for s in data["sections"] for v in s["values"] if v["key"] == "shots")
    assert (shots["min"], shots["max"]) == (1, 4)
    assert data["theme_artwork"] == THEME_ARTWORK
    assert render_config(config).startswith(data["header"])
