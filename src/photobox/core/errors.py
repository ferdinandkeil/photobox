"""Error catalog: every error cause with text, guide and permitted actions.

Devices report ids from this catalog. Unknown ids map to `general.unknown` so that no
error ever goes unshown. Titles and texts are shown to guests and therefore in German.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class Action(Enum):
    RETRY = "retry"  # cause fixed, check again
    CANCEL = "cancel"  # discard the operation, back to ready


@dataclass(frozen=True)
class ErrorInfo:
    id: str
    title: str
    text: str
    guide: str  # name of the guide (ui/guides), "" = no dedicated guide
    actions: tuple[Action, ...] = (Action.RETRY,)
    check_text: str = "Wird geprüft …"  # shown while verifying the fix
    # True: the fix can only be verified by retrying the failed operation (e.g. the SELPHY
    # reports paper/tray errors only during a print job, not while idle)
    verify_by_retry: bool = False


UNKNOWN_ID = "general.unknown"

_ENTRIES = [
    ErrorInfo("camera.not_found", "Kamera nicht gefunden",
              "Ist die Kamera eingeschaltet und mit dem Kabel verbunden?", "camera_power",
              check_text="Verbindung zur Kamera wird geprüft …"),
    ErrorInfo("camera.hung", "Kamera reagiert nicht",
              "Bitte die Kamera aus- und nach 3 Sekunden wieder einschalten.", "camera_restart",
              check_text="Verbindung zur Kamera wird geprüft …"),
    ErrorInfo("camera.lens_cap", "Kein Bild",
              "Ist der Objektivdeckel noch aufgesetzt?", "lens_cap",
              (Action.RETRY, Action.CANCEL), check_text="Kamerabild wird geprüft …"),
    ErrorInfo("camera.capture_failed", "Foto fehlgeschlagen",
              "Die Kamera konnte kein Foto machen. Bitte noch einmal versuchen.", "",
              (Action.RETRY, Action.CANCEL), check_text="Kamera wird geprüft …"),
    ErrorInfo("printer.not_found", "Drucker nicht gefunden",
              "Ist der Drucker eingeschaltet und mit dem Kabel verbunden?", "printer_power",
              check_text="Verbindung zum Drucker wird geprüft …"),
    ErrorInfo("printer.no_paper", "Kein Papier",
              "Bitte Papier in die Papierkassette nachlegen.", "paper_refill",
              (Action.RETRY, Action.CANCEL), check_text="Druck wird erneut versucht …",
              verify_by_retry=True),
    ErrorInfo("printer.no_tray", "Papierkassette fehlt",
              "Bitte die Papierkassette ganz einschieben.", "paper_tray",
              (Action.RETRY, Action.CANCEL), check_text="Druck wird erneut versucht …",
              verify_by_retry=True),
    ErrorInfo("printer.no_ink", "Tintenkassette fehlt oder ist leer",
              "Bitte die Tintenkassette prüfen oder ersetzen.", "ink_cassette",
              (Action.RETRY, Action.CANCEL), check_text="Druck wird erneut versucht …",
              verify_by_retry=True),
    ErrorInfo("printer.wrong_media", "Papier und Tintenkassette passen nicht",
              "Papierkassette und Tintenkassette müssen beide für Postkarten sein.", "media_match",
              (Action.RETRY, Action.CANCEL), check_text="Druck wird erneut versucht …",
              verify_by_retry=True),
    ErrorInfo("printer.paper_jam", "Papierstau",
              "Bitte das gestaute Papier vorsichtig aus dem Drucker ziehen.", "paper_jam",
              (Action.RETRY, Action.CANCEL), check_text="Druck wird erneut versucht …",
              verify_by_retry=True),
    ErrorInfo("printer.unknown", "Druckerfehler",
              "Der Drucker meldet einen Fehler. Bitte Papier und Kassetten prüfen.", "printer_general",
              (Action.RETRY, Action.CANCEL), check_text="Druck wird erneut versucht …",
              verify_by_retry=True),
    ErrorInfo("storage.missing", "USB-Stick fehlt",
              "Bitte den USB-Stick einstecken.", "stick_insert",
              check_text="USB-Stick wird geprüft …"),
    ErrorInfo("storage.full", "USB-Stick voll",
              "Bitte die Fotos sichern und den USB-Stick leeren.", "stick_full",
              check_text="USB-Stick wird geprüft …"),
    ErrorInfo("storage.readonly", "USB-Stick schreibgeschützt",
              "Der USB-Stick lässt sich nicht beschreiben. Bitte einen anderen Stick verwenden.",
              "stick_insert", check_text="USB-Stick wird geprüft …"),
    ErrorInfo("photo.assembly_failed", "Collage fehlgeschlagen",
              "Die Fotos konnten nicht zusammengesetzt werden.", "",
              (Action.RETRY, Action.CANCEL), check_text="Collage wird erneut erstellt …"),
    ErrorInfo(UNKNOWN_ID, "Unbekannter Fehler",
              "Ein unerwarteter Fehler ist aufgetreten.", "",
              (Action.RETRY,)),
]

CATALOG: dict[str, ErrorInfo] = {e.id: e for e in _ENTRIES}


def lookup(error_id: str) -> ErrorInfo:
    """Catalog entry for the id; the generic error for unknown ids."""
    return CATALOG.get(error_id, CATALOG[UNKNOWN_ID])
