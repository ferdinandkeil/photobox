"""Canon SELPHY CP1300 via CUPS and the Gutenprint driver.

Printing and job status go through CUPS (pycups, no root). Status and reset of the printer
firmware need direct USB access and run through the root helper
`photobox-printer-helper` (sudo). Findings from the device tests (docs/praxistest.md,
docs/selphy-fehler.md) that shape this module:

- The printer reports paper/tray errors only during a job, never while idle.
- After an error Gutenprint aborts the job and CUPS stops the queue. The printer firmware
  may nevertheless keep the data and print by itself once the cause is fixed (seen with
  code 03); re-enabling the queue then printed a second copy. Therefore: on an error the
  CUPS job is cancelled, and before the next print the printer is asked whether it is busy
  with such a retained job.
- The CUPS URI contains the serial number. The connected printer is detected on every check
  so that a printer can be swapped during an event.
- `status` must not run while a CUPS job uses the USB device.
- Errors show up at the start of a job (paper feed, ~13 s). The box therefore reports the print
  as done once CUPS has handed the job over to the printer (~20 s) and lets the next guest
  start; the printer finishes in the background (~1 min). A later print waits for it. An error
  during that background phase is kept and reported at the next print or check, so it never
  interrupts a running session.
"""

from __future__ import annotations

import io
import logging
import queue
import re
import subprocess
import tempfile
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from PIL import Image

from photobox.core.events import DeviceFailed, DeviceReady, PrintDone
from photobox.core.ports import EventSink, Printer

log = logging.getLogger(__name__)

QUEUE = "photobox"
STATUS_ATTEMPTS = 5  # a printer on USB that does not answer is asked again before giving up
HELPER = "/usr/local/sbin/photobox-printer-helper"
# Borderless at 300 dpi without scaling by CUPS (sharpest result in the device test)
PRINT_OPTIONS = {"PageSize": "Postcard", "StpBorderless": "True", "ppi": "300"}

# CUPS states (RFC 8011)
JOB_COMPLETED, JOB_CANCELED, JOB_ABORTED = 9, 7, 8
PRINTER_STOPPED = 5

# Gutenprint canonselphyneo error codes (docs/selphy-fehler.md) → error catalog
CODE_TO_ERROR = {
    0x02: "printer.no_paper",
    0x03: "printer.no_tray",
    0x04: "printer.wrong_media",
    0x05: "printer.wrong_media",
    0x06: "printer.no_ink",
    0x07: "printer.no_ink",
    0x08: "printer.wrong_media",
    0x09: "printer.no_paper",
    0x0A: "printer.wrong_media",
    0x0B: "printer.paper_jam",
    0x0C: "printer.paper_jam",
}
# Error texts of `backend -s` (no code there). Texts differ between Gutenprint 5.3.4/5.3.5.
TEXT_TO_ERROR = {
    "paper feed": "printer.no_paper",
    "paper feed (no paper?)": "printer.no_paper",
    "no paper": "printer.no_tray",  # 5.3.4 wording of code 03
    "no paper tray": "printer.no_tray",
    "incorrect paper tray": "printer.wrong_media",
    "incorrect paper loaded": "printer.wrong_media",
    "ink cassette empty": "printer.no_ink",
    "no ink": "printer.no_ink",
    "incorrect ink loaded": "printer.wrong_media",
    "no paper and ink": "printer.no_paper",
    "incorrect media for job": "printer.wrong_media",
    "incorrect paper tray and ink for job": "printer.wrong_media",
    "paper jam": "printer.paper_jam",
    "ink jam": "printer.paper_jam",
}
_CODE_IN_MESSAGE = re.compile(r"\(([0-9A-Fa-f]{2})\)\s*$")

Runner = Callable[[list[str]], str]


def run_command(args: list[str]) -> str:
    return subprocess.run(args, capture_output=True, text=True, timeout=30, check=True).stdout


def error_from_message(message: str) -> str:
    """Catalog id for a CUPS state message ("Printer error: No Paper (03)") or a backend text."""
    text = message.strip()
    if text.lower().startswith("printer error:"):
        text = text.split(":", 1)[1].strip()
    if m := _CODE_IN_MESSAGE.search(text):
        return CODE_TO_ERROR.get(int(m.group(1), 16), "printer.unknown")
    return TEXT_TO_ERROR.get(text.lower(), "printer.unknown")


@dataclass(frozen=True)
class Status:
    # "Idle", "Feeding Paper", …; "unknown" = on USB but no answer (seen while printing);
    # "absent" = not on USB
    state: str
    error: str | None = None
    media: str | None = None
    detail: str | None = None

    @property
    def present(self) -> bool:
        return self.state != "absent"

    @property
    def answered(self) -> bool:
        return self.state not in ("absent", "unknown")

    @property
    def idle(self) -> bool:
        return self.state.lower() == "idle"

    @property
    def printing(self) -> bool:
        # "Printing Yellow", "Printing LAMINATE", …; "Feeding Paper" alone is no proof: the
        # firmware shows it as well right before reporting the next error
        return self.state.lower().startswith("printing")


class Helper:
    """Root helper, called through sudo without password (sudoers rule)."""

    def __init__(self, runner: Runner = run_command, path: str = HELPER):
        self._run = runner
        self._cmd = ["sudo", "-n", path]

    def status(self) -> Status:
        values = {}
        for line in self._run(self._cmd + ["status"]).splitlines():
            key, _, value = line.partition("=")
            values[key.strip()] = value.strip()
        return Status(values.get("state", "absent"), values.get("error") or None,
                      values.get("media") or None, values.get("detail") or None)

    def reset(self) -> None:
        self._run(self._cmd + ["reset"])

    def detect(self) -> str | None:
        return self._run(self._cmd + ["detect"]).strip() or None

    def attach(self, uri: str) -> None:
        self._run(self._cmd + ["attach", uri])

    def enable(self) -> None:
        self._run(self._cmd + ["enable"])


class PrintFailed(Exception):
    def __init__(self, error_id: str, detail: str):
        super().__init__(detail)
        self.error_id = error_id


class CupsPrinter(Printer):
    def __init__(self, sink: EventSink, cups=None, helper: Helper | None = None,
                 poll: float = 1.0, job_timeout: float = 180.0, finish_timeout: float = 150.0,
                 retained_timeout: float = 150.0, watch_interval: float = 3.0,
                 spool_dir: Path | None = None):
        if cups is None:
            import cups  # python3-cups system package on the Pi; injected in tests
        self._cups = cups
        self._sink = sink
        self._helper = helper or Helper()
        self._poll = poll
        self._job_timeout = job_timeout
        self._finish_timeout = finish_timeout
        self._retained_timeout = retained_timeout
        self._watch_interval = watch_interval
        self._spool = spool_dir or Path(tempfile.gettempdir())
        self._jobs: queue.Queue = queue.Queue()
        self._deferred: PrintFailed | None = None  # error of a print finishing in the background
        # A job was cancelled after a printer error: the firmware may still print its data.
        # Only then does a busy printer mean "retained job" (otherwise it is just finishing).
        self._aborted_job = False
        self._thread = threading.Thread(target=self._work, name="printer", daemon=True)
        self._thread.start()

    # ---- Printer port ---------------------------------------------------------------------

    def check(self) -> None:
        self._jobs.put(self._do_check)

    def print_image(self, image: bytes) -> None:
        self._jobs.put(lambda: self._do_print(image))

    def close(self) -> None:
        self._jobs.put(None)
        self._thread.join(timeout=10)

    # ---- worker ---------------------------------------------------------------------------

    def _work(self) -> None:
        while True:
            try:
                # After a failed job the printer is watched while no command is pending
                job = self._jobs.get(timeout=self._watch_interval if self._aborted_job else None)
            except queue.Empty:
                job = self._watch_retained
            if job is None:
                return
            try:
                job()
            except PrintFailed as exc:
                log.error("printer: %s (%s)", exc.error_id, exc)
                self._sink(DeviceFailed("printer", exc.error_id, str(exc)))
            except Exception as exc:  # report every failure as an event
                log.exception("printer job failed")
                self._sink(DeviceFailed("printer", "printer.unknown", f"unexpected: {exc}"))

    def _report_deferred(self) -> None:
        if self._deferred is not None:
            error, self._deferred = self._deferred, None
            raise error

    def _watch_retained(self) -> None:
        """Detect the firmware printing the data of the failed job by itself.

        Seen with code 06: after the ink cassette is replaced the printer prints at once,
        without any command. That print is the one the guest asked for.
        """
        status = self._helper.status()
        if status.answered and not status.error and status.printing:
            log.info("printer prints the retained job by itself (%s)", status.state)
            self._aborted_job = False
            self._sink(PrintDone())
            self._finish_in_background("retained job", self._retained_timeout)

    def _do_check(self) -> None:
        self._report_deferred()
        conn = self._cups.Connection()
        self._attach(conn)
        self._cancel_all(conn)  # never let a stale job print by surprise
        status = self._answered_status()
        if status.error:
            # Errors pending in the firmware are cleared; whether the cause is really fixed
            # only shows with the next job (the printer reports most errors only then)
            log.info("printer reports '%s' while idle, sending reset", status.error)
            self._helper.reset()
        self._helper.enable()
        self._sink(DeviceReady("printer"))

    def _do_print(self, image: bytes) -> None:
        self._report_deferred()
        conn = self._cups.Connection()
        self._attach(conn)
        status = self._answered_status()
        if not status.idle and not status.error:
            if self._aborted_job:
                # The firmware kept the data of the failed job and prints it now: no new job
                log.info("printer busy (%s): finishing the retained job instead of printing again",
                         status.state)
                self._aborted_job = False
                self._sink(PrintDone())  # it is printing already: release the box
                self._finish_in_background("retained job", self._retained_timeout)
                return
            # Some other print is still finishing (e.g. from before a restart): wait for it
            log.info("printer busy (%s), waiting before printing", status.state)
            self._wait_until_idle(self._finish_timeout)
            status = self._answered_status()
        if status.error:
            self._helper.reset()
            status = self._helper.status()
            if status.error:
                raise PrintFailed(error_from_message(status.error), f"after reset: {status.error}")
        self._cancel_all(conn)
        self._helper.enable()
        path = self._spool_file(image)
        try:
            job = conn.printFile(QUEUE, str(path), "photobox", PRINT_OPTIONS)
            log.info("print job %d submitted", job)
            try:
                self._follow_job(conn, job)
            except PrintFailed as exc:
                self._aborted_job = True
                if exc.error_id == "printer.unknown" and not self._helper.status().present:
                    # Seen on the device: switched off while printing, CUPS only reports
                    # a USB transfer failure
                    raise PrintFailed("printer.not_found", f"printer gone: {exc}") from exc
                raise
        finally:
            path.unlink(missing_ok=True)
        self._aborted_job = False
        # Handed over without error: the next guest may start. The printer needs about a minute
        # more; this worker waits for it, so a following print starts only afterwards.
        log.info("print job %d handed over to the printer", job)
        self._sink(PrintDone())
        self._finish_in_background(f"print job {job}", self._finish_timeout)

    def _finish_in_background(self, what: str, timeout: float) -> None:
        """Wait until the paper is out; keep a late error for the next print or check."""
        try:
            self._wait_until_idle(timeout)
            log.info("%s finished", what)
        except PrintFailed as exc:
            log.error("%s failed while finishing: %s (%s), reported later", what, exc.error_id, exc)
            self._deferred = exc

    # ---- helpers --------------------------------------------------------------------------

    def _answered_status(self) -> Status:
        """Status with an answer from the printer; retried while it is on USB but silent."""
        for attempt in range(STATUS_ATTEMPTS):
            status = self._helper.status()
            if not status.present:
                raise PrintFailed("printer.not_found", "printer not on USB")
            if status.answered:
                return status
            log.info("printer did not answer (%s), retry %d", status.detail, attempt + 1)
            time.sleep(self._poll)
        raise PrintFailed("printer.unknown", f"printer does not answer: {status.detail}")

    def _attach(self, conn) -> None:
        uri = self._helper.detect()
        if uri is None:
            raise PrintFailed("printer.not_found", "no CP1300 connected")
        current = conn.getPrinters().get(QUEUE, {}).get("device-uri")
        if current != uri:
            log.info("printer queue %s: %s -> %s", QUEUE, current, uri)
            self._helper.attach(uri)

    def _cancel_all(self, conn) -> None:
        for job_id in list(conn.getJobs(which_jobs="not-completed")):
            log.info("cancelling stale job %d", job_id)
            conn.cancelJob(job_id, purge_job=True)

    def _spool_file(self, image: bytes) -> Path:
        """The collage is landscape; the Postcard page is portrait: rotate, keep 1:1 pixels."""
        with Image.open(io.BytesIO(image)) as img:
            if img.width > img.height:
                img = img.transpose(Image.Transpose.ROTATE_90)
            path = self._spool / "photobox-print.jpg"
            img.save(path, "JPEG", quality=95, dpi=(300, 300))
        return path

    def _follow_job(self, conn, job: int) -> None:
        deadline = time.monotonic() + self._job_timeout
        while True:
            printer = conn.getPrinterAttributes(QUEUE, requested_attributes=[
                "printer-state", "printer-state-message"])
            message = printer.get("printer-state-message", "")
            if printer.get("printer-state") == PRINTER_STOPPED and "error" in message.lower():
                conn.cancelJob(job, purge_job=True)
                raise PrintFailed(error_from_message(message), f"job {job}: {message}")
            state = conn.getJobAttributes(job, requested_attributes=["job-state"]).get("job-state")
            if state == JOB_COMPLETED:
                return
            if state in (JOB_CANCELED, JOB_ABORTED):
                # e.g. code 0A cancels only the job, the queue keeps running
                raise PrintFailed(error_from_message(message) if message else "printer.unknown",
                                  f"job {job} ended in state {state}: {message}")
            if time.monotonic() > deadline:
                conn.cancelJob(job, purge_job=True)
                raise PrintFailed("printer.unknown", f"job {job} timed out")
            time.sleep(self._poll)

    def _wait_until_idle(self, timeout: float) -> None:
        deadline = time.monotonic() + timeout
        while True:
            status = self._helper.status()
            if not status.present:
                raise PrintFailed("printer.not_found", "printer disappeared while printing")
            if not status.answered:
                log.info("printer busy and silent (%s), waiting", status.detail)
            elif status.error:
                raise PrintFailed(error_from_message(status.error), f"while printing: {status.error}")
            elif status.idle:
                return
            if time.monotonic() > deadline:
                raise PrintFailed("printer.unknown", f"printer still '{status.state}'")
            time.sleep(self._poll)
