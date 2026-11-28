"""Logging without wall-clock time.

Every line carries the start number and the time since start (monotonic). The start
number is derived from the log files already present in the log directory (on the stick).
"""

from __future__ import annotations

import logging
import re
import sys
import time
from pathlib import Path

LOG_DIRNAME = "photobox-log"
_LOGFILE_RE = re.compile(r"^start-(\d{4,})\.log$")


class MonotonicFormatter(logging.Formatter):
    def __init__(self, start_number: int):
        super().__init__()
        self._start_number = start_number
        self._t0 = time.monotonic()

    def format(self, record: logging.LogRecord) -> str:
        elapsed = time.monotonic() - self._t0
        base = (f"[{self._start_number:04d} +{elapsed:9.3f}s] {record.levelname:<7} "
                f"{record.name}: {record.getMessage()}")
        if record.exc_info:
            base += "\n" + self.formatException(record.exc_info)
        return base


def next_start_number(log_dir: Path | None) -> int:
    """Highest existing start number + 1, or 1."""
    if log_dir is None or not log_dir.is_dir():
        return 1
    numbers = [int(m.group(1)) for p in log_dir.iterdir() if (m := _LOGFILE_RE.match(p.name))]
    return max(numbers, default=0) + 1


def setup_logging(log_dir: Path | None, level: int = logging.INFO) -> tuple[int, Path | None]:
    """Configure logging. Returns the start number and the log file (if created).

    If `log_dir` is not writable, logging goes to stderr only (the journal under systemd).
    """
    start_number = next_start_number(log_dir)
    formatter = MonotonicFormatter(start_number)
    root = logging.getLogger()
    root.setLevel(level)
    for handler in list(root.handlers):
        root.removeHandler(handler)

    console = logging.StreamHandler(sys.stderr)
    console.setFormatter(formatter)
    root.addHandler(console)

    logfile = None
    if log_dir is not None:
        try:
            log_dir.mkdir(parents=True, exist_ok=True)
            logfile = log_dir / f"start-{start_number:04d}.log"
            file_handler = logging.FileHandler(logfile, encoding="utf-8")
            file_handler.setFormatter(formatter)
            root.addHandler(file_handler)
        except OSError as exc:
            logfile = None
            logging.getLogger(__name__).warning("cannot create log file: %s", exc)
    return start_number, logfile
