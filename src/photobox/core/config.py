"""Configuration with built-in defaults.

An optional file `photobox.toml` (on the USB stick) overrides individual values.
Invalid or unknown entries are reported and ignored; the box always starts.
"""

from __future__ import annotations

import tomllib
from dataclasses import dataclass, field, fields, replace
from pathlib import Path

CONFIG_FILENAME = "photobox.toml"


@dataclass(frozen=True)
class FlowConfig:
    """Timing and flow of one session (seconds)."""

    shots: int = 4
    countdown_first: int = 5
    countdown_next: int = 3
    result_display: int = 30
    printing_enabled: bool = True


@dataclass(frozen=True)
class CameraConfig:
    """Camera settings applied on every connect. Values are gphoto2 choice names."""

    whitebalance: str = "Tungsten"  # proven setting of the previous box
    imageformat: str = "Large Fine JPEG"
    focusmode: str = "AI Focus"  # tested setting; refuses to release without focus


@dataclass(frozen=True)
class FlashConfig:
    """LED flash brightness, 0.0–1.0."""

    idle: float = 0.02  # standby, every state without live view (chosen on the device)
    preview: float = 0.2  # live view during the countdown
    capture: float = 1.0  # taking the photo


@dataclass(frozen=True)
class Config:
    flow: FlowConfig = field(default_factory=FlowConfig)
    camera: CameraConfig = field(default_factory=CameraConfig)
    flash: FlashConfig = field(default_factory=FlashConfig)


# Allowed ranges for numbers: (minimum, maximum)
_RANGES: dict[tuple[str, str], tuple[float, float]] = {
    ("flow", "shots"): (1, 4),
    ("flow", "countdown_first"): (1, 30),
    ("flow", "countdown_next"): (1, 30),
    ("flow", "result_display"): (5, 600),
    ("flash", "idle"): (0.0, 1.0),
    ("flash", "preview"): (0.0, 1.0),
    ("flash", "capture"): (0.0, 1.0),
}


@dataclass
class LoadResult:
    config: Config
    source: Path | None = None
    warnings: list[str] = field(default_factory=list)


def load_config(directory: Path | None) -> LoadResult:
    """Load `photobox.toml` from `directory` if present. Errors never abort."""
    result = LoadResult(config=Config())
    if directory is None:
        return result
    path = directory / CONFIG_FILENAME
    if not path.is_file():
        return result
    result.source = path
    try:
        with path.open("rb") as f:
            data = tomllib.load(f)
    except (OSError, tomllib.TOMLDecodeError) as exc:
        result.warnings.append(f"{path.name} unreadable, using defaults: {exc}")
        return result
    result.config = _apply(Config(), data, result.warnings)
    return result


def _apply(config: Config, data: dict, warnings: list[str]) -> Config:
    sections = {f.name: f for f in fields(config)}
    updates = {}
    for section_name, section_data in data.items():
        if section_name not in sections:
            warnings.append(f"unknown section [{section_name}] ignored")
            continue
        if not isinstance(section_data, dict):
            warnings.append(f"[{section_name}] is not a section, ignored")
            continue
        current = getattr(config, section_name)
        updates[section_name] = _apply_section(section_name, current, section_data, warnings)
    return replace(config, **updates)


def _apply_section(section_name: str, current, data: dict, warnings: list[str]):
    known = {f.name: f for f in fields(current)}
    updates = {}
    for key, value in data.items():
        if key not in known:
            warnings.append(f"unknown value {section_name}.{key} ignored")
            continue
        default = getattr(current, key)
        expected = type(default)
        # bool is a subclass of int in Python, so compare types exactly;
        # an int is accepted where a float is expected (e.g. "capture = 1")
        if expected is float and type(value) is int:
            value = float(value)
        if type(value) is not expected:
            warnings.append(
                f"{section_name}.{key}: expected {expected.__name__}, got {value!r}, "
                f"keeping default {default!r}"
            )
            continue
        bounds = _RANGES.get((section_name, key))
        if bounds and not bounds[0] <= value <= bounds[1]:
            warnings.append(
                f"{section_name}.{key}={value} outside {bounds[0]}–{bounds[1]}, "
                f"keeping default {default!r}"
            )
            continue
        updates[key] = value
    return replace(current, **updates)
