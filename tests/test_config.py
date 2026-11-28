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
