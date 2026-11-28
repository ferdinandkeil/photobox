"""CupsPrinter against fake CUPS and a fake root helper: normal print and error paths."""

import io
import time

import pytest
from PIL import Image

from photobox.core.events import DeviceFailed, DeviceReady, PrintDone
from photobox.devices.real.printer import (QUEUE, CupsPrinter, Helper, Status,
                                           error_from_message)

URI_A = "gutenprint53+usb://canon-cp1300/AAA111"
URI_B = "gutenprint53+usb://canon-cp1300/BBB222"


def collage() -> bytes:
    out = io.BytesIO()
    Image.new("RGB", (1872, 1248), "white").save(out, "JPEG")
    return out.getvalue()


class FakeHelper:
    def __init__(self):
        self.uri = URI_A
        self.statuses = [Status("Idle")]  # consumed one per call; the last one repeats
        self.calls = []

    def status(self):
        self.calls.append("status")
        return self.statuses.pop(0) if len(self.statuses) > 1 else self.statuses[0]

    def reset(self):
        self.calls.append("reset")

    def detect(self):
        self.calls.append("detect")
        return self.uri

    def attach(self, uri):
        self.calls.append(("attach", uri))

    def enable(self):
        self.calls.append("enable")


class FakeConnection:
    def __init__(self, cups):
        self._c = cups

    def getPrinters(self):  # noqa: N802 (pycups API)
        return {QUEUE: {"device-uri": self._c.queue_uri}}

    def getJobs(self, which_jobs="not-completed"):  # noqa: N802
        return dict.fromkeys(self._c.stale_jobs, {})

    def cancelJob(self, job_id, purge_job=False):  # noqa: N802
        self._c.cancelled.append(job_id)
        if job_id in self._c.stale_jobs:
            self._c.stale_jobs.remove(job_id)

    def printFile(self, queue, path, title, options):  # noqa: N802
        with Image.open(path) as img:
            self._c.printed.append((queue, img.size, dict(options)))
        return 42

    def getPrinterAttributes(self, queue, requested_attributes=None):  # noqa: N802
        return self._c.printer_states.pop(0) if len(self._c.printer_states) > 1 \
            else self._c.printer_states[0]

    def getJobAttributes(self, job, requested_attributes=None):  # noqa: N802
        return {"job-state": self._c.job_states.pop(0) if len(self._c.job_states) > 1
                else self._c.job_states[0]}


class FakeCups:
    def __init__(self):
        self.queue_uri = URI_A
        self.stale_jobs = []
        self.cancelled = []
        self.printed = []
        self.printer_states = [{"printer-state": 4, "printer-state-message": ""}]
        self.job_states = [5, 9]  # processing, then completed

    def Connection(self):  # noqa: N802
        return FakeConnection(self)


class Rig:
    def __init__(self, watch_interval=60):
        self.cups, self.helper, self.events = FakeCups(), FakeHelper(), []
        self.printer = CupsPrinter(self.events.append, cups=self.cups, helper=self.helper,
                                   poll=0, job_timeout=1, finish_timeout=1, retained_timeout=1,
                                   watch_interval=watch_interval)

    def wait(self, n=1, timeout=3):
        end = time.monotonic() + timeout
        while len(self.events) < n and time.monotonic() < end:
            time.sleep(0.005)
        return self.events


@pytest.fixture
def rig():
    r = Rig()
    yield r
    r.printer.close()


def test_error_messages_map_to_catalog():
    assert error_from_message("Printer error: No Paper (03)") == "printer.no_tray"
    assert error_from_message("Printer error: Paper Feed (02)") == "printer.no_paper"
    assert error_from_message("Printer error: No Ink (07)") == "printer.no_ink"
    assert error_from_message("Printer error: Unknown Error (1F)") == "printer.unknown"
    assert error_from_message("No Paper") == "printer.no_tray"  # backend -s text, 5.3.4
    assert error_from_message("Paper Feed (No Paper?)") == "printer.no_paper"  # 5.3.5
    assert error_from_message("Paper jam") == "printer.paper_jam"


def test_helper_parses_status_lines():
    helper = Helper(lambda args: "state=Feeding Paper\nmedia=P\nerror=No Paper\n")
    assert helper.status() == Status("Feeding Paper", "No Paper", "P")
    assert Helper(lambda args: "state=absent\n").status().present is False


def test_check_ready(rig):
    rig.printer.check()
    assert rig.wait() == [DeviceReady("printer")]
    assert "enable" in rig.helper.calls


def test_check_without_printer(rig):
    rig.helper.uri = None
    rig.printer.check()
    assert rig.wait()[0].error_id == "printer.not_found"


def test_swapped_printer_is_attached(rig):
    rig.helper.uri = URI_B
    rig.printer.check()
    rig.wait()
    assert ("attach", URI_B) in rig.helper.calls


def test_check_cancels_stale_jobs(rig):
    rig.cups.stale_jobs = [7]
    rig.printer.check()
    rig.wait()
    assert rig.cups.cancelled == [7]


def test_print_done_after_handover_and_next_print_waits(rig):
    rig.helper.statuses = [Status("Idle"), Status("Printing Cyan"), Status("Idle")]
    rig.printer.print_image(collage())
    assert rig.wait() == [PrintDone()]
    queue, size, options = rig.cups.printed[0]
    assert queue == QUEUE and size == (1248, 1872)  # portrait, 1:1 pixels
    assert options["ppi"] == "300" and options["StpBorderless"] == "True"


def test_print_error_cancels_job_and_reports_code(rig):
    rig.cups.printer_states = [{"printer-state": 5,
                                "printer-state-message": "Printer error: No Paper (03)"}]
    rig.printer.print_image(collage())
    event = rig.wait()[0]
    assert isinstance(event, DeviceFailed) and event.error_id == "printer.no_tray"
    assert 42 in rig.cups.cancelled  # no automatic re-print by CUPS later


def test_retained_job_is_not_printed_twice(rig):
    # First print fails (tray), job is cancelled ...
    rig.cups.printer_states = [{"printer-state": 5,
                                "printer-state-message": "Printer error: No Paper (03)"}]
    rig.printer.print_image(collage())
    assert rig.wait()[0].error_id == "printer.no_tray"
    # ... the tray is fixed and the firmware prints the kept data by itself
    rig.helper.statuses = [Status("Feeding Paper"), Status("Printing Yellow"), Status("Idle")]
    rig.printer.print_image(collage())
    assert rig.wait(2)[1] == PrintDone()
    assert len(rig.cups.printed) == 1  # only the first, failed submission


def test_busy_printer_without_previous_error_is_waited_for(rig):
    # e.g. a print from before a restart is still finishing: wait, then print normally
    rig.helper.statuses = [Status("Printing Cyan"), Status("Printing LAMINATE"), Status("Idle")]
    rig.printer.print_image(collage())
    assert rig.wait() == [PrintDone()]
    assert len(rig.cups.printed) == 1


def test_pending_firmware_error_is_reset_before_printing(rig):
    rig.helper.statuses = [Status("Idle", "Paper Feed"), Status("Idle"), Status("Idle")]
    rig.printer.print_image(collage())
    assert rig.wait() == [PrintDone()]
    assert "reset" in rig.helper.calls and len(rig.cups.printed) == 1


def test_error_persisting_after_reset_fails_without_printing(rig):
    rig.helper.statuses = [Status("Idle", "No Ink")]
    rig.printer.print_image(collage())
    assert rig.wait()[0].error_id == "printer.no_ink"
    assert rig.cups.printed == []


def test_job_aborted_by_media_mismatch(rig):
    rig.cups.printer_states = [{"printer-state": 4, "printer-state-message":
                                "Printer error: Incorrect media for job (0A)"}]
    rig.cups.job_states = [8]  # aborted
    rig.printer.print_image(collage())
    assert rig.wait()[0].error_id == "printer.wrong_media"


def test_error_after_handover_is_reported_with_next_print(rig):
    # paper jam while finishing in the background: no event then, reported at the next print
    rig.helper.statuses = [Status("Idle"), Status("Printing Cyan", "Paper jam"), Status("Idle")]
    rig.printer.print_image(collage())
    assert rig.wait() == [PrintDone()]
    time.sleep(0.1)
    assert len(rig.events) == 1
    rig.printer.print_image(collage())
    assert rig.wait(2)[1].error_id == "printer.paper_jam"


def test_printer_switched_off_after_handover_reported_at_next_check(rig):
    rig.helper.statuses = [Status("Idle"), Status("absent"), Status("Idle")]
    rig.printer.print_image(collage())
    rig.wait()
    rig.printer.check()
    assert rig.wait(2)[1].error_id == "printer.not_found"


def test_job_timeout(rig):
    rig.cups.job_states = [5]  # never completes
    rig.printer.print_image(collage())
    assert rig.wait(timeout=5)[0].error_id == "printer.unknown"


def test_silent_printer_while_finishing_is_not_an_error(rig):
    # Seen on the device: one status call without answer while the printer prints
    rig.helper.statuses = [Status("Idle"), Status("unknown", detail="ERROR: timeout"),
                           Status("Printing LAMINATE"), Status("Idle")]
    rig.printer.print_image(collage())
    assert rig.wait() == [PrintDone()]
    time.sleep(0.1)
    rig.printer.check()
    assert rig.wait(2)[1] == DeviceReady("printer")


def test_silent_printer_at_check_is_retried(rig):
    rig.helper.statuses = [Status("unknown"), Status("unknown"), Status("Idle")]
    rig.printer.check()
    assert rig.wait() == [DeviceReady("printer")]


def test_helper_reports_silent_printer():
    helper = Helper(lambda args: "state=unknown\ndetail=ERROR: Printer open failure\n")
    status = helper.status()
    assert status.present and not status.answered and status.detail.startswith("ERROR")


def test_retained_job_printed_by_firmware_is_reported_without_command():
    # Seen on the device: code 06, new ink cassette, the printer prints at once by itself
    rig = Rig(watch_interval=0.01)
    try:
        rig.cups.printer_states = [{"printer-state": 5, "printer-state-message":
                                    "Printer error: Ink Cassette Empty (06)"}]
        rig.printer.print_image(collage())
        assert rig.wait()[0].error_id == "printer.no_ink"
        rig.helper.statuses = [Status("Feeding Paper", "Ink Cassette Empty"),
                               Status("Feeding Paper"), Status("Printing Yellow"), Status("Idle")]
        assert rig.wait(2)[1] == PrintDone()
        assert len(rig.cups.printed) == 1
        time.sleep(0.1)
        assert len(rig.events) == 2  # reported once, watching ends
    finally:
        rig.printer.close()


def test_no_watching_after_successful_print():
    rig = Rig(watch_interval=0.01)
    try:
        rig.printer.print_image(collage())
        rig.wait()
        rig.helper.statuses = [Status("Printing Yellow")]
        time.sleep(0.1)
        assert rig.events == [PrintDone()]
    finally:
        rig.printer.close()


def test_printer_switched_off_while_printing_is_not_found(rig):
    rig.cups.printer_states = [{"printer-state": 5, "printer-state-message":
                                "Failure to send data to printer (libusb error -1)"}]
    rig.helper.statuses = [Status("Idle"), Status("absent")]
    rig.printer.print_image(collage())
    assert rig.wait()[0].error_id == "printer.not_found"
