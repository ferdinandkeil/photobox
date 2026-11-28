import logging

from photobox.core.logs import next_start_number, setup_logging


def test_start_number_without_directory():
    assert next_start_number(None) == 1


def test_start_number_counts_up(tmp_path):
    for name in ("start-0001.log", "start-0007.log", "andere.txt", "start-x.log"):
        (tmp_path / name).write_text("")
    assert next_start_number(tmp_path) == 8


def test_setup_creates_logfile_with_start_number(tmp_path):
    log_dir = tmp_path / "photobox-log"
    number, logfile = setup_logging(log_dir)
    logging.getLogger("test").info("Hallo")
    for handler in logging.getLogger().handlers:
        handler.flush()
    assert number == 1
    assert logfile == log_dir / "start-0001.log"
    line = logfile.read_text(encoding="utf-8").strip()
    assert line.startswith("[0001 +")
    assert "Hallo" in line
    # Zweiter Start bekommt die nächste Nummer
    assert setup_logging(log_dir)[0] == 2
