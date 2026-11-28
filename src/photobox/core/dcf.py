"""Photo storage following the camera standard DCF (Design rule for Camera File system).

Layout on the stick: DCIM/100PHOTO/PBOX0001.JPG … PBOX9999.JPG. One session occupies five
consecutive numbers (four single photos, then the collage). There is deliberately no
follow-up folder: when the numbers run out, the stick counts as full.

Files are written under a temporary name, flushed to disk and then renamed, so that a power
cut never leaves a truncated photo with a valid name.
"""

from __future__ import annotations

import os
import re
import shutil
from collections.abc import Callable
from pathlib import Path

DCIM = "DCIM"
FOLDER = "100PHOTO"
PREFIX = "PBOX"
MAX_NUMBER = 9999
FILES_PER_SESSION = 5  # 4 photos + collage
MIN_FREE_BYTES = 100 * 1024 * 1024  # room for a few sessions (~20 MB each)

# Any DCF-style file name counts for numbering, not only our own prefix
_DCF_FILE = re.compile(r"^[A-Za-z0-9_]{4}(\d{4})\.(JPG|jpg)$")


class StorageFull(Exception):
    """No free numbers or too little space left."""


def folder(root: Path) -> Path:
    return root / DCIM / FOLDER


def highest_number(directory: Path) -> int:
    if not directory.is_dir():
        return 0
    numbers = [int(m.group(1)) for p in directory.iterdir() if (m := _DCF_FILE.match(p.name))]
    return max(numbers, default=0)


def next_block(root: Path, count: int = FILES_PER_SESSION) -> int:
    """First number of the next free block of `count` numbers. Raises StorageFull."""
    first = highest_number(folder(root)) + 1
    if first + count - 1 > MAX_NUMBER:
        raise StorageFull(f"numbers exhausted (next would be {first})")
    return first


def check_room(root: Path, count: int = FILES_PER_SESSION) -> None:
    """Raise StorageFull if the next session would not fit (numbers or space)."""
    next_block(root, count)
    free = shutil.disk_usage(root).free
    if free < MIN_FREE_BYTES:
        raise StorageFull(f"only {free // (1024 * 1024)} MB free")


def file_name(number: int) -> str:
    return f"{PREFIX}{number:04d}.JPG"


def save_session(root: Path, photos: list[bytes], collage: bytes,
                 progress: Callable[[int, int], None] | None = None) -> list[Path]:
    """Write the photos and the collage as one block of consecutive numbers.
    `progress(done, total)` is called after each file."""
    files = list(photos) + [collage]
    first = next_block(root, len(files))
    target = folder(root)
    target.mkdir(parents=True, exist_ok=True)
    paths = []
    for offset, data in enumerate(files):
        path = target / file_name(first + offset)
        _write_atomic(path, data)
        paths.append(path)
        if progress:
            progress(offset + 1, len(files))
    _fsync_dir(target)
    return paths


def _write_atomic(path: Path, data: bytes) -> None:
    tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def _fsync_dir(directory: Path) -> None:
    try:
        fd = os.open(directory, os.O_RDONLY)
    except OSError:
        return  # not supported on every file system
    try:
        os.fsync(fd)
    except OSError:
        pass
    finally:
        os.close(fd)
