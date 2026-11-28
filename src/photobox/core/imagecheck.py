"""Plausibility check of the live view before a capture.

The camera does not reliably report a lens cap or a failed focus, so the preview image is
inspected instead. Thresholds are preliminary and calibrated on the device in phase 2.
"""

from __future__ import annotations

import io
from dataclasses import dataclass

from PIL import Image, ImageFilter, ImageStat

# Preliminary thresholds (8-bit grey levels)
DARK_MEAN = 18.0  # mean brightness below this ...
DARK_STDDEV = 8.0  # ... with almost no contrast: lens cap or covered lens

_LAPLACE = ImageFilter.Kernel((3, 3), [0, 1, 0, 1, -4, 1, 0, 1, 0], 1, 128)


@dataclass(frozen=True)
class PreviewStats:
    mean: float  # brightness 0–255
    stddev: float  # contrast
    sharpness: float  # standard deviation of the Laplacian in the centre third


def analyse(jpeg: bytes) -> PreviewStats:
    with Image.open(io.BytesIO(jpeg)) as img:
        grey = img.convert("L")
    stat = ImageStat.Stat(grey)
    w, h = grey.size
    centre = grey.crop((w // 3, h // 3, 2 * w // 3, 2 * h // 3))
    sharpness = ImageStat.Stat(centre.filter(_LAPLACE)).stddev[0]
    return PreviewStats(stat.mean[0], stat.stddev[0], sharpness)


def looks_covered(stats: PreviewStats) -> bool:
    """True if the image is dark and almost uniform, as with a lens cap."""
    return stats.mean < DARK_MEAN and stats.stddev < DARK_STDDEV
