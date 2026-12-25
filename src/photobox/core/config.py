"""Configuration with built-in defaults.

An optional file `photobox.toml` (on the USB stick) overrides individual values.
Invalid or unknown entries are reported and ignored; the box always starts.

The file is meant to be edited with any plain text editor on any computer. `repair_config`
therefore writes a commented template onto a stick without one, and rewrites a faulty file
with the valid values and defaults for the rest (the original is kept as
`photobox.toml.fehlerhaft`). Comments in the file are German: they are read by operators.
"""

from __future__ import annotations

import tomllib
from dataclasses import dataclass, field, fields, replace
from pathlib import Path

CONFIG_FILENAME = "photobox.toml"
BACKUP_SUFFIX = ".fehlerhaft"

# Styles of the user interface (ui/qml/styles); names without umlauts, easy to type anywhere
STYLES = ("standard", "disco", "hochzeit", "geburtstag", "babyparty", "rocknroll",
          "weihnachten")
# Value of [collage] background / motif for the built-in artwork of the chosen style
THEME_ARTWORK = "stil"


@dataclass(frozen=True)
class UiConfig:
    """Look of the user interface."""

    style: str = "standard"
    dark_ready: bool = False  # dark start screen, e.g. for evening events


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
class CollageConfig:
    """Optional background and motif of the collage: file names relative to the stick
    (JPG, PNG or SVG), or THEME_ARTWORK for the artwork of the chosen style."""

    background: str = ""  # fills the print behind the photos; empty = white
    motif: str = ""  # takes one tile instead of a photo; empty = photos only
    motif_position: int = 1  # tile of the motif in reading order (1 = top left)
    motif_text: str = ""  # text in the motif's text field, "|" = new line; empty = its default


@dataclass(frozen=True)
class Config:
    ui: UiConfig = field(default_factory=UiConfig)
    flow: FlowConfig = field(default_factory=FlowConfig)
    collage: CollageConfig = field(default_factory=CollageConfig)
    camera: CameraConfig = field(default_factory=CameraConfig)
    flash: FlashConfig = field(default_factory=FlashConfig)


# Allowed ranges for numbers: (minimum, maximum)
_RANGES: dict[tuple[str, str], tuple[float, float]] = {
    ("flow", "shots"): (1, 4),
    ("flow", "countdown_first"): (1, 30),
    ("flow", "countdown_next"): (1, 30),
    ("flow", "result_display"): (5, 600),
    ("collage", "motif_position"): (1, 4),
    ("flash", "idle"): (0.0, 1.0),
    ("flash", "preview"): (0.0, 1.0),
    ("flash", "capture"): (0.0, 1.0),
}


# Allowed values for texts
_CHOICES: dict[tuple[str, str], tuple[str, ...]] = {
    ("ui", "style"): STYLES,
}

# Descriptions of sections and values (German: read by operators), in the file and in the
# configurator. The file adds what only matters when editing it by hand (`_FILE_NOTES`) and
# the allowed values of yes/no and choice settings (`_file_comment`).
_COMMENTS: dict[str, str] = {
    "ui": "Aussehen der Oberfläche",
    "ui.style": "Stil",
    "ui.dark_ready": "Startbildschirm dunkel",
    "flow": "Ablauf eines Durchgangs (Zeiten in Sekunden)",
    "flow.shots": "Anzahl Fotos pro Durchgang (1 bis 4)",
    "flow.countdown_first": "Countdown vor dem ersten Foto (1 bis 30)",
    "flow.countdown_next": "Countdown vor den weiteren Fotos (1 bis 30)",
    "flow.result_display": "So lange bleibt das Ergebnis stehen (5 bis 600)",
    "flow.printing_enabled": "Drucken anbieten",
    "collage": "Collage",
    "collage.background": "Hintergrund hinter den Fotos",
    "collage.motif": "Motiv anstelle eines Fotos",
    "collage.motif_position": "Platz des Motivs: 1 oben links, 2 oben rechts, 3 unten links, 4 unten rechts",
    "collage.motif_text": "Text im Motiv",
    "camera": "Kamera (Werte wie in gphoto2, nur für Fortgeschrittene)",
    "camera.whitebalance": "Weißabgleich",
    "camera.imageformat": "Bildformat",
    "camera.focusmode": "Fokus",
    "flash": "Helligkeit des Blitzlichts (0.0 bis 1.0)",
    "flash.idle": "In Bereitschaft",
    "flash.preview": "Während der Live-Vorschau",
    "flash.capture": "Bei der Aufnahme",
}

# Appended to the description in the file only: how to write the value by hand
_FILE_NOTES: dict[str, str] = {
    "collage": (": Bilder vom Stick (JPG, PNG oder SVG, Dateiname in Anführungszeichen) "
                f'oder "{THEME_ARTWORK}" für die Bilder des gewählten Stils'),
    "collage.background": ', z. B. "hintergrund.jpg" (leer: weiß)',
    "collage.motif": (', z. B. "motiv.png" (leer: kein Motiv). '
                      "Mit Motiv macht die Box ein Foto weniger, höchstens 3"),
    "collage.motif_text": ', | für eine neue Zeile, z. B. "Anna & Ben|12.06.2027" (leer: Text des Stils)',
}

_HEADER = """\
# Photobox: Einstellungen
#
# Diese Datei lässt sich mit jedem einfachen Texteditor bearbeiten (Windows: Editor,
# macOS: TextEdit, dort „Format > In reinen Text umwandeln“, Linux: beliebig).
# Zeilen mit # sind Kommentare. Texte stehen in Anführungszeichen.
# Fehlerhafte Werte setzt die Box beim nächsten Start auf den Standard zurück; die alte
# Datei bleibt dann als photobox.toml.fehlerhaft erhalten.
"""


@dataclass
class LoadResult:
    config: Config
    source: Path | None = None
    warnings: list[str] = field(default_factory=list)  # for the log (English)
    notes: list[str] = field(default_factory=list)  # for the file (German)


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
        raw = path.read_bytes()
    except OSError as exc:
        result.warnings.append(f"{path.name} unreadable, using defaults: {exc}")
        result.notes.append(f"Datei nicht lesbar ({exc}), Standardwerte verwendet")
        return result
    try:
        text = raw.decode("utf-8-sig")  # editors on Windows may add a BOM
    except UnicodeDecodeError:
        text = raw.decode("cp1252")  # older Windows editors save as "ANSI"
        result.warnings.append(f"{path.name} is not UTF-8, read as cp1252")
        result.notes.append("Datei war nicht in UTF-8 gespeichert, jetzt in UTF-8")
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError as exc:
        result.warnings.append(f"{path.name} unreadable, using defaults: {exc}")
        result.notes.append(f"Datei nicht lesbar ({exc}), alle Werte auf Standard gesetzt")
        return result
    result.config = _apply(Config(), data, result)
    return result


def _apply(config: Config, data: dict, result: LoadResult) -> Config:
    sections = {f.name: f for f in fields(config)}
    updates = {}
    for section_name, section_data in data.items():
        if section_name not in sections:
            result.warnings.append(f"unknown section [{section_name}] ignored")
            result.notes.append(f"Unbekannter Abschnitt [{section_name}] entfernt")
            continue
        if not isinstance(section_data, dict):
            result.warnings.append(f"[{section_name}] is not a section, ignored")
            result.notes.append(f"{section_name} ist kein Abschnitt, entfernt")
            continue
        current = getattr(config, section_name)
        updates[section_name] = _apply_section(section_name, current, section_data, result)
    return replace(config, **updates)


def _apply_section(section_name: str, current, data: dict, result: LoadResult):
    known = {f.name: f for f in fields(current)}
    updates = {}
    for key, value in data.items():
        name = f"{section_name}.{key}"
        if key not in known:
            result.warnings.append(f"unknown value {name} ignored")
            result.notes.append(f"Unbekannter Wert {key} in [{section_name}] entfernt")
            continue
        default = getattr(current, key)
        expected = type(default)
        # bool is a subclass of int in Python, so compare types exactly;
        # an int is accepted where a float is expected (e.g. "capture = 1")
        if expected is float and type(value) is int:
            value = float(value)
        if type(value) is not expected:
            result.warnings.append(
                f"{name}: expected {expected.__name__}, got {value!r}, keeping default {default!r}")
            result.notes.append(f"{key} = {value!r} hat den falschen Typ, Standard {_toml(default)}")
            continue
        bounds = _RANGES.get((section_name, key))
        if bounds and not bounds[0] <= value <= bounds[1]:
            result.warnings.append(
                f"{name}={value} outside {bounds[0]}–{bounds[1]}, keeping default {default!r}")
            result.notes.append(f"{key} = {value} liegt nicht zwischen {bounds[0]} und {bounds[1]}, "
                                f"Standard {_toml(default)}")
            continue
        choices = _CHOICES.get((section_name, key))
        if choices and value not in choices:
            result.warnings.append(f"{name}={value!r} unknown, keeping default {default!r}")
            result.notes.append(f"{key} = {_toml(value)} ist unbekannt, Standard {_toml(default)}")
            continue
        updates[key] = value
    return replace(current, **updates)


# ---- writing -------------------------------------------------------------------------------

def _toml(value) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, str):
        return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'
    return repr(value)


def _file_comment(section_name: str, key: str, default) -> str:
    """The description of a value with its allowed values, as written into the file."""
    name = f"{section_name}.{key}"
    text = _COMMENTS.get(name, "") + _FILE_NOTES.get(name, "")
    if choices := _CHOICES.get((section_name, key)):
        return f"{text}: " + ", ".join(_toml(choice) for choice in choices)
    if type(default) is bool:
        return f"{text}: true oder false"
    return text


def render_config(config: Config, notes: list[str] = ()) -> str:
    """The configuration as commented TOML."""
    lines = [_HEADER]
    if notes:
        lines.append("# Korrigiert beim letzten Start:")
        lines += [f"#   {note}" for note in notes]
        lines.append("")
    for section in fields(config):
        values = getattr(config, section.name)
        lines.append(f"# {_COMMENTS.get(section.name, '')}{_FILE_NOTES.get(section.name, '')}".rstrip())
        lines.append(f"[{section.name}]")
        for f in fields(values):
            comment = _file_comment(section.name, f.name, getattr(values, f.name))
            if comment:
                lines.append(f"# {comment}")
            lines.append(f"{f.name} = {_toml(getattr(values, f.name))}")
        lines.append("")
    return "\n".join(lines)


def schema() -> dict:
    """Every setting with its type, default, allowed values and German description, as plain data
    (JSON-ready) for tools outside the box, e.g. the configurator web page. The file header,
    the notes added in the file (`file_note`) and the order of sections and values are those
    of `render_config`."""
    defaults = Config()
    sections = []
    for section in fields(defaults):
        values = []
        for f in fields(getattr(defaults, section.name)):
            default = getattr(getattr(defaults, section.name), f.name)
            name = f"{section.name}.{f.name}"
            entry = {"key": f.name, "type": type(default).__name__, "default": default,
                     "description": _COMMENTS.get(name, "")}
            if note := _FILE_NOTES.get(name):
                entry["file_note"] = note
            if bounds := _RANGES.get((section.name, f.name)):
                entry["min"], entry["max"] = bounds
            if choices := _CHOICES.get((section.name, f.name)):
                entry["choices"] = list(choices)
            values.append(entry)
        entry = {"name": section.name, "description": _COMMENTS.get(section.name, ""),
                 "values": values}
        if note := _FILE_NOTES.get(section.name):
            entry["file_note"] = note
        sections.append(entry)
    return {"filename": CONFIG_FILENAME, "header": _HEADER, "theme_artwork": THEME_ARTWORK,
            "sections": sections}


def repair_config(directory: Path | None, result: LoadResult) -> str | None:
    """Write a template if there is no file; rewrite a faulty file with the valid values and
    defaults for the rest, keeping the original as backup. Returns what was done (for the
    log), None if nothing was written. A read-only stick is no error."""
    if directory is None:
        return None
    path = directory / CONFIG_FILENAME
    try:
        if result.source is None:
            path.write_text(render_config(result.config), encoding="utf-8")
            return f"template written to {path}"
        if result.notes:
            backup = path.with_name(path.name + BACKUP_SUFFIX)
            backup.write_bytes(path.read_bytes())
            path.write_text(render_config(result.config, result.notes), encoding="utf-8")
            return f"{path.name} repaired, original kept as {backup.name}"
    except OSError as exc:
        return f"{path.name} not written: {exc}"
    return None
