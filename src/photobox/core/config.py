"""Konfiguration mit eingebauten Standardwerten.

Optional überschreibt eine Datei `photobox.toml` (auf dem USB-Stick) einzelne Werte.
Ungültige oder unbekannte Einträge werden gemeldet und ignoriert, die Box startet immer.
"""

from __future__ import annotations

import tomllib
from dataclasses import dataclass, field, fields, replace
from pathlib import Path

CONFIG_FILENAME = "photobox.toml"


@dataclass(frozen=True)
class FlowConfig:
    """Zeiten und Ablauf eines Durchgangs (Sekunden)."""

    shots: int = 4
    countdown_first: int = 5
    countdown_next: int = 3
    result_display: int = 30
    printing_enabled: bool = True


@dataclass(frozen=True)
class Config:
    flow: FlowConfig = field(default_factory=FlowConfig)


# Wertebereiche für Zahlen: (Minimum, Maximum)
_RANGES: dict[tuple[str, str], tuple[int, int]] = {
    ("flow", "shots"): (1, 4),
    ("flow", "countdown_first"): (1, 30),
    ("flow", "countdown_next"): (1, 30),
    ("flow", "result_display"): (5, 600),
}


@dataclass
class LoadResult:
    config: Config
    source: Path | None = None
    warnings: list[str] = field(default_factory=list)


def load_config(directory: Path | None) -> LoadResult:
    """Lädt `photobox.toml` aus `directory`, falls vorhanden. Fehler führen nie zum Abbruch."""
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
        result.warnings.append(f"{path.name} nicht lesbar, Standardwerte werden genutzt: {exc}")
        return result
    result.config = _apply(Config(), data, result.warnings)
    return result


def _apply(config: Config, data: dict, warnings: list[str]) -> Config:
    sections = {f.name: f for f in fields(config)}
    updates = {}
    for section_name, section_data in data.items():
        if section_name not in sections:
            warnings.append(f"Unbekannter Abschnitt [{section_name}] ignoriert")
            continue
        if not isinstance(section_data, dict):
            warnings.append(f"[{section_name}] ist kein Abschnitt, ignoriert")
            continue
        current = getattr(config, section_name)
        updates[section_name] = _apply_section(section_name, current, section_data, warnings)
    return replace(config, **updates)


def _apply_section(section_name: str, current, data: dict, warnings: list[str]):
    known = {f.name: f for f in fields(current)}
    updates = {}
    for key, value in data.items():
        if key not in known:
            warnings.append(f"Unbekannter Wert {section_name}.{key} ignoriert")
            continue
        default = getattr(current, key)
        expected = type(default)
        # bool ist in Python eine Unterklasse von int, daher genau prüfen
        if type(value) is not expected:
            warnings.append(
                f"{section_name}.{key}: erwartet {expected.__name__}, erhalten {value!r}, "
                f"Standardwert {default!r} bleibt"
            )
            continue
        bounds = _RANGES.get((section_name, key))
        if bounds and not bounds[0] <= value <= bounds[1]:
            warnings.append(
                f"{section_name}.{key}={value} außerhalb {bounds[0]}–{bounds[1]}, "
                f"Standardwert {default!r} bleibt"
            )
            continue
        updates[key] = value
    return replace(current, **updates)
