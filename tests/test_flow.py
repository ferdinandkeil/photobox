import pytest

from photobox.core.config import Config, FlowConfig
from photobox.core.errors import CATALOG, UNKNOWN_ID, lookup
from photobox.core.events import (AssemblyDone, AssemblyFailed, ButtonPressed, CaptureDone,
                                  DeviceFailed, DeviceReady, PrintDone, SaveDone, TimerExpired)
from photobox.core.flow import (BTN_CANCEL, BTN_CONTINUE, BTN_PRINT, BTN_TRIGGER, HINT_HOLD,
                                TIMER_FIXED, TIMER_HINT, TIMER_HOLD,
                                TIMER_RESULT, TIMER_TICK, Flow, State)

from .fakes import (FakeAssembler, FakeCamera, FakePanel, FakePrinter, FakeScheduler,
                    FakeStorage)


class Rig:
    """A flow wired to test doubles, plus helpers to drive it."""

    def __init__(self, **flow_cfg):
        cfg = Config(flow=FlowConfig(**{"countdown_first": 2, "countdown_next": 1, **flow_cfg}))
        self.camera, self.printer, self.storage = FakeCamera(), FakePrinter(), FakeStorage()
        self.panel, self.scheduler, self.assembler = FakePanel(), FakeScheduler(), FakeAssembler()
        self.flow = Flow(cfg, self.camera, self.printer, self.storage, self.panel,
                         self.scheduler, self.assembler)
        self.snapshots = []
        self.flow.subscribe(self.snapshots.append)

    @property
    def state(self):
        return self.flow.snapshot.state

    def send(self, *events):
        for ev in events:
            self.flow.handle(ev)

    def start(self):
        """Switch on and press "Los" after the checklist."""
        self.flow.start()
        assert self.state == State.STARTUP
        self.send(ButtonPressed(BTN_CONTINUE))

    def hold(self, button):
        """Press and hold a button until the hold time has passed."""
        self.send(ButtonPressed(button), TimerExpired(TIMER_HOLD))

    def all_ready(self):
        self.send(*(DeviceReady(d) for d in ("storage", "camera", "printer")))

    def confirm_fix(self):
        """Operator presses "Erledigt", all devices are fine, confirmation times out."""
        self.send(ButtonPressed(BTN_CONTINUE))
        assert self.state == State.VERIFYING
        self.all_ready()
        assert self.state == State.FIXED
        self.send(TimerExpired(TIMER_FIXED))

    def tick_until_capture(self):
        while self.state == State.COUNTDOWN:
            self.send(TimerExpired(TIMER_TICK))

    def run_session(self):
        """From READY to RESULT with all shots."""
        self.send(ButtonPressed(BTN_TRIGGER))
        for i in range(self.flow.snapshot.shots):
            self.tick_until_capture()
            assert self.state == State.CAPTURING
            self.send(CaptureDone(i, f"img{i}".encode()))
        assert self.state == State.ASSEMBLING
        self.send(AssemblyDone(b"collage"))
        assert self.state == State.SAVING
        self.send(SaveDone(1))


@pytest.fixture
def rig():
    r = Rig()
    r.start()
    return r


def test_start_checks_all_devices(rig):
    assert rig.state == State.CHECKING
    assert ("check",) in rig.camera.calls
    assert ("check",) in rig.printer.calls
    assert ("check",) in rig.storage.calls


def test_ready_after_all_devices(rig):
    rig.send(DeviceReady("camera"), DeviceReady("printer"))
    assert rig.state == State.CHECKING
    rig.send(DeviceReady("storage"))
    assert rig.state == State.READY
    assert rig.panel.lights == {BTN_TRIGGER}
    assert rig.flow.snapshot.label(BTN_TRIGGER) == "Start"


def test_full_session_and_print(rig):
    rig.all_ready()
    rig.run_session()
    assert rig.state == State.RESULT
    assert rig.flow.snapshot.collage == b"collage"
    assert rig.assembler.calls == [[b"img0", b"img1", b"img2", b"img3"]]
    assert rig.panel.lights == {BTN_CONTINUE, BTN_PRINT}
    assert rig.flow.snapshot.label(BTN_PRINT) == "Drucken"
    assert rig.flow.snapshot.label(BTN_TRIGGER) == ""
    assert TIMER_RESULT in rig.scheduler.running
    rig.send(ButtonPressed(BTN_PRINT))
    assert rig.state == State.PRINTING
    assert ("print", b"collage") in rig.printer.calls
    rig.send(PrintDone())
    assert rig.state == State.READY


def test_countdown_values_and_flash(rig):
    rig.all_ready()
    rig.send(ButtonPressed(BTN_TRIGGER))
    assert rig.state == State.COUNTDOWN
    assert rig.flow.snapshot.countdown == 2
    assert rig.panel.flash == 0.2
    rig.send(TimerExpired(TIMER_TICK))
    assert rig.flow.snapshot.countdown == 1
    rig.send(TimerExpired(TIMER_TICK))
    assert rig.state == State.CAPTURING
    assert rig.panel.flash == 1.0
    assert ("capture", 0) in rig.camera.calls
    assert TIMER_TICK not in rig.scheduler.running


def test_cancel_during_countdown(rig):
    rig.all_ready()
    rig.send(ButtonPressed(BTN_TRIGGER))
    rig.hold(BTN_CANCEL)
    assert rig.state == State.READY
    assert TIMER_TICK not in rig.scheduler.running


def test_result_times_out_to_ready(rig):
    rig.all_ready()
    rig.run_session()
    rig.send(TimerExpired(TIMER_RESULT))
    assert rig.state == State.READY
    assert rig.flow.snapshot.collage is None


def test_printing_disabled_ignores_print_button():
    r = Rig(printing_enabled=False)
    r.start()
    r.all_ready()
    r.run_session()
    assert BTN_PRINT not in r.panel.lights
    r.send(ButtonPressed(BTN_PRINT))
    assert r.state == State.RESULT


def test_device_failure_while_checking_shows_error(rig):
    rig.send(DeviceFailed("storage", "storage.missing", "no stick"))
    assert rig.state == State.ERROR
    assert rig.flow.snapshot.error.id == "storage.missing"
    assert rig.panel.lights == {BTN_CONTINUE}
    assert rig.flow.snapshot.label(BTN_CONTINUE) == "Erledigt"
    rig.send(ButtonPressed(BTN_TRIGGER))  # red is only the trigger
    assert rig.state == State.ERROR
    rig.send(ButtonPressed(BTN_CONTINUE))
    assert rig.state == State.VERIFYING
    assert rig.flow.snapshot.error.check_text == "USB-Stick wird geprüft …"
    assert rig.panel.lights == frozenset()


def test_camera_failure_during_countdown_stops_timer(rig):
    rig.all_ready()
    rig.send(ButtonPressed(BTN_TRIGGER), DeviceFailed("camera", "camera.hung"))
    assert rig.state == State.ERROR
    assert TIMER_TICK not in rig.scheduler.running
    assert rig.panel.flash == 0.02


def test_printer_error_then_retry_prints_same_collage(rig):
    rig.all_ready()
    rig.run_session()
    rig.send(ButtonPressed(BTN_PRINT), DeviceFailed("printer", "printer.no_paper", "code 02"))
    assert rig.state == State.ERROR
    assert rig.panel.lights == {BTN_CONTINUE, BTN_CANCEL}
    rig.send(ButtonPressed(BTN_CONTINUE))
    assert rig.state == State.VERIFYING
    rig.all_ready()
    # paper errors can only be verified by printing again: still verifying while printing
    assert rig.state == State.VERIFYING
    assert rig.printer.calls.count(("print", b"collage")) == 2
    rig.send(PrintDone())
    assert rig.state == State.FIXED
    rig.send(TimerExpired(TIMER_FIXED))
    assert rig.state == State.READY


def test_printer_error_then_cancel_returns_to_ready(rig):
    rig.all_ready()
    rig.run_session()
    rig.send(ButtonPressed(BTN_PRINT), DeviceFailed("printer", "printer.no_tray"))
    rig.hold(BTN_CANCEL)
    rig.all_ready()
    assert rig.state == State.READY
    assert rig.printer.calls.count(("print", b"collage")) == 1


def test_cancel_not_offered_for_retry_only_errors(rig):
    rig.send(DeviceFailed("camera", "camera.hung"))
    rig.send(ButtonPressed(BTN_CANCEL))
    assert rig.state == State.ERROR


def test_assembly_failure(rig):
    rig.all_ready()
    rig.send(ButtonPressed(BTN_TRIGGER))
    for i in range(4):
        rig.tick_until_capture()
        rig.send(CaptureDone(i, b"x"))
    rig.send(AssemblyFailed("boom"))
    assert rig.flow.snapshot.error.id == "photo.assembly_failed"


def test_unknown_error_id_maps_to_generic(rig):
    rig.send(DeviceFailed("printer", "printer.something_new"))
    assert rig.flow.snapshot.error.id == UNKNOWN_ID


def test_unexpected_event_is_logged_not_fatal(rig, caplog):
    rig.all_ready()
    rig.send(PrintDone())
    assert rig.state == State.READY
    assert "not expected" in caplog.text


def test_exception_in_flow_leads_to_generic_error(rig):
    def broken(_index):
        raise RuntimeError("camera exploded")
    rig.camera.capture = broken
    rig.all_ready()
    rig.send(ButtonPressed(BTN_TRIGGER))
    rig.tick_until_capture()
    assert rig.state == State.ERROR
    assert rig.flow.snapshot.error.id == UNKNOWN_ID


def test_events_raised_during_processing_are_queued():
    """A device answering synchronously inside a command must not cause re-entrancy."""
    r = Rig()
    flow = r.flow
    r.storage.check = lambda: flow.handle(DeviceReady("storage"))
    r.camera.check = lambda: flow.handle(DeviceReady("camera"))
    r.printer.check = lambda: flow.handle(DeviceReady("printer"))
    r.start()
    assert r.state == State.READY


def test_catalog_entries_are_complete():
    for info in CATALOG.values():
        assert info.title and info.text and info.actions
    assert lookup("does.not.exist").id == UNKNOWN_ID


def test_done_button_on_result_returns_to_ready(rig):
    rig.all_ready()
    rig.run_session()
    rig.send(ButtonPressed(BTN_CONTINUE))
    assert rig.state == State.READY


def test_camera_error_mid_session_resumes_with_next_photo(rig):
    rig.all_ready()
    rig.send(ButtonPressed(BTN_TRIGGER))
    for i in range(2):
        rig.tick_until_capture()
        rig.send(CaptureDone(i, f"img{i}".encode()))
    rig.tick_until_capture()
    rig.send(DeviceFailed("camera", "camera.hung"))
    assert rig.state == State.ERROR
    rig.confirm_fix()
    assert rig.state == State.COUNTDOWN
    assert rig.flow.snapshot.shot == 2
    assert rig.flow.snapshot.countdown == 1  # countdown_next
    rig.tick_until_capture()
    assert ("capture", 2) in rig.camera.calls
    rig.send(CaptureDone(2, b"img2"))
    rig.tick_until_capture()
    rig.send(CaptureDone(3, b"img3"))
    assert rig.assembler.calls == [[b"img0", b"img1", b"img2", b"img3"]]


def test_failed_recheck_keeps_resume_point(rig):
    rig.all_ready()
    rig.send(ButtonPressed(BTN_TRIGGER))
    rig.tick_until_capture()
    rig.send(CaptureDone(0, b"img0"))
    rig.send(DeviceFailed("camera", "camera.hung"))
    assert not rig.flow.snapshot.not_fixed
    rig.send(ButtonPressed(BTN_CONTINUE), DeviceFailed("camera", "camera.hung"))
    assert rig.state == State.ERROR
    assert rig.flow.snapshot.not_fixed
    rig.confirm_fix()
    assert rig.state == State.COUNTDOWN
    assert rig.flow.snapshot.shot == 1


def test_cancel_after_camera_error_discards_session(rig):
    rig.all_ready()
    rig.send(ButtonPressed(BTN_TRIGGER))
    rig.tick_until_capture()
    rig.send(CaptureDone(0, b"img0"))
    rig.send(DeviceFailed("camera", "camera.capture_failed"))
    rig.hold(BTN_CANCEL)
    rig.all_ready()
    assert rig.state == State.READY
    rig.send(ButtonPressed(BTN_TRIGGER))
    assert rig.flow.snapshot.shot == 0


def test_assembly_failure_resumes_assembly(rig):
    rig.all_ready()
    rig.send(ButtonPressed(BTN_TRIGGER))
    for i in range(4):
        rig.tick_until_capture()
        rig.send(CaptureDone(i, b"x"))
    rig.send(AssemblyFailed("boom"))
    rig.confirm_fix()
    assert rig.state == State.ASSEMBLING
    assert len(rig.assembler.calls) == 2


def test_different_error_during_verification_is_not_marked_not_fixed(rig):
    rig.send(DeviceFailed("storage", "storage.missing"))
    rig.send(ButtonPressed(BTN_CONTINUE), DeviceFailed("camera", "camera.not_found"))
    assert rig.flow.snapshot.error.id == "camera.not_found"
    assert not rig.flow.snapshot.not_fixed


def test_printer_still_without_paper_shows_not_fixed_and_retries_later(rig):
    rig.all_ready()
    rig.run_session()
    rig.send(ButtonPressed(BTN_PRINT), DeviceFailed("printer", "printer.no_paper"))
    rig.send(ButtonPressed(BTN_CONTINUE))
    rig.all_ready()
    rig.send(DeviceFailed("printer", "printer.no_paper"))
    assert rig.state == State.ERROR
    assert rig.flow.snapshot.not_fixed
    # third attempt succeeds
    rig.send(ButtonPressed(BTN_CONTINUE))
    rig.all_ready()
    assert rig.printer.calls.count(("print", b"collage")) == 3
    rig.send(PrintDone())
    rig.send(TimerExpired(TIMER_FIXED))
    assert rig.state == State.READY


def test_error_recurring_after_fixed_confirmation_is_marked_not_fixed(rig):
    rig.all_ready()
    rig.send(ButtonPressed(BTN_TRIGGER))
    rig.tick_until_capture()
    rig.send(DeviceFailed("camera", "camera.capture_failed"))
    rig.confirm_fix()  # connection fine, back to countdown
    rig.tick_until_capture()
    rig.send(DeviceFailed("camera", "camera.capture_failed"))
    assert rig.flow.snapshot.not_fixed


def test_successful_step_clears_not_fixed_tracking(rig):
    rig.all_ready()
    rig.send(ButtonPressed(BTN_TRIGGER))
    rig.tick_until_capture()
    rig.send(DeviceFailed("camera", "camera.capture_failed"))
    rig.confirm_fix()
    rig.tick_until_capture()
    rig.send(CaptureDone(0, b"img0"))
    rig.tick_until_capture()
    rig.send(DeviceFailed("camera", "camera.capture_failed"))
    assert not rig.flow.snapshot.not_fixed


def test_session_is_saved_before_result(rig):
    rig.all_ready()
    rig.send(ButtonPressed(BTN_TRIGGER))
    for i in range(4):
        rig.tick_until_capture()
        rig.send(CaptureDone(i, f"img{i}".encode()))
    rig.send(AssemblyDone(b"collage"))
    assert rig.state == State.SAVING
    assert ("save", 4, b"collage") in rig.storage.calls


def test_save_failure_retries_saving_after_fix(rig):
    rig.all_ready()
    rig.send(ButtonPressed(BTN_TRIGGER))
    for i in range(4):
        rig.tick_until_capture()
        rig.send(CaptureDone(i, b"x"))
    rig.send(AssemblyDone(b"collage"), DeviceFailed("storage", "storage.full"))
    assert rig.flow.snapshot.error.id == "storage.full"
    rig.confirm_fix()
    assert rig.state == State.SAVING
    assert rig.storage.calls.count(("save", 4, b"collage")) == 2
    rig.send(SaveDone(1))
    assert rig.state == State.RESULT
    assert rig.flow.snapshot.collage == b"collage"


def test_flash_levels_standby_preview_capture(rig):
    assert rig.panel.flash == 0.02  # standby while checking
    rig.all_ready()
    assert rig.panel.flash == 0.02
    rig.send(ButtonPressed(BTN_TRIGGER))
    assert rig.panel.flash == 0.2  # live view
    rig.tick_until_capture()
    assert rig.panel.flash == 1.0
    rig.send(CaptureDone(0, b"x"))
    assert rig.panel.flash == 0.2  # next countdown
    rig.hold(BTN_CANCEL)
    assert rig.state == State.READY and rig.panel.flash == 0.02


def test_print_by_firmware_after_fix_ends_error_without_second_print(rig):
    rig.all_ready()
    rig.run_session()
    rig.send(ButtonPressed(BTN_PRINT), DeviceFailed("printer", "printer.no_ink"))
    rig.send(PrintDone())  # firmware printed the kept job after the cassette was replaced
    assert rig.state == State.FIXED
    rig.send(TimerExpired(TIMER_FIXED))
    assert rig.state == State.READY
    assert rig.printer.calls.count(("print", b"collage")) == 1


def test_print_by_firmware_during_other_error_keeps_that_error(rig):
    rig.all_ready()
    rig.run_session()
    rig.send(ButtonPressed(BTN_PRINT), DeviceFailed("printer", "printer.no_ink"))
    rig.send(ButtonPressed(BTN_CONTINUE), DeviceFailed("camera", "camera.not_found"))
    rig.send(PrintDone())
    assert rig.state == State.ERROR
    rig.confirm_fix()
    assert rig.state == State.READY  # not printed again
    assert rig.printer.calls.count(("print", b"collage")) == 1


def test_startup_shows_checklist_until_go():
    r = Rig()
    r.flow.start()
    assert r.state == State.STARTUP
    assert r.flow.snapshot.label(BTN_CONTINUE) == "Los"
    assert r.panel.lights == {BTN_CONTINUE}
    assert ("check",) not in r.camera.calls  # nothing is checked before "Los"
    r.send(ButtonPressed(BTN_TRIGGER), ButtonPressed(BTN_PRINT))
    assert r.state == State.STARTUP
    r.send(ButtonPressed(BTN_CONTINUE))
    assert r.state == State.CHECKING
    assert ("check",) in r.camera.calls


def test_progress_of_device_check(rig):
    assert rig.flow.snapshot.progress == 0
    rig.send(DeviceReady("camera"))
    assert abs(rig.flow.snapshot.progress - 1 / 3) < 1e-9
    rig.all_ready()
    assert rig.state == State.READY and rig.flow.snapshot.progress == -1


def test_progress_of_building_and_saving_is_one_bar(rig):
    from photobox.core.events import Progress
    rig.all_ready()
    rig.send(ButtonPressed(BTN_TRIGGER))
    for i in range(4):
        rig.tick_until_capture()
        rig.send(CaptureDone(i, b"x"))
    assert rig.state == State.ASSEMBLING and rig.flow.snapshot.progress_step == 1 / 9
    rig.send(Progress(4, 4))
    assert rig.flow.snapshot.progress == 4 / 9
    rig.send(AssemblyDone(b"collage"))
    assert rig.state == State.SAVING and rig.flow.snapshot.progress == 4 / 9
    rig.send(Progress(5, 5))
    assert rig.flow.snapshot.progress == 1
    rig.send(SaveDone(1))
    assert rig.state == State.RESULT and rig.flow.snapshot.progress == -1


def test_collage_is_shown_while_saving(rig):
    rig.all_ready()
    rig.send(ButtonPressed(BTN_TRIGGER))
    for i in range(4):
        rig.tick_until_capture()
        rig.send(CaptureDone(i, b"x"))
    rig.send(AssemblyDone(b"collage"))
    assert rig.state == State.SAVING
    assert rig.flow.snapshot.collage == b"collage"
    assert rig.panel.lights == set()  # "Drucken" and "Fertig" only after saving



def test_short_press_on_cancel_only_shows_hint_and_countdown_goes_on(rig):
    from photobox.core.events import ButtonReleased
    rig.all_ready()
    rig.send(ButtonPressed(BTN_TRIGGER), ButtonPressed(BTN_CANCEL))
    snap = rig.flow.snapshot
    assert snap.holding == BTN_CANCEL and TIMER_TICK not in rig.scheduler.running  # paused
    rig.send(ButtonReleased(BTN_CANCEL))
    snap = rig.flow.snapshot
    assert rig.state == State.COUNTDOWN and snap.holding == 0 and snap.hint == HINT_HOLD
    assert TIMER_TICK in rig.scheduler.running and TIMER_HOLD not in rig.scheduler.running
    rig.send(TimerExpired(TIMER_HINT))
    assert rig.flow.snapshot.hint == ""


def test_hold_timer_after_release_does_nothing(rig):
    from photobox.core.events import ButtonReleased
    rig.all_ready()
    rig.send(ButtonPressed(BTN_TRIGGER), ButtonPressed(BTN_CANCEL), ButtonReleased(BTN_CANCEL))
    rig.send(TimerExpired(TIMER_HOLD))  # late timer event
    assert rig.state == State.COUNTDOWN


def test_releasing_other_buttons_is_ignored_quietly(rig, caplog):
    from photobox.core.events import ButtonReleased
    rig.all_ready()
    rig.send(ButtonReleased(BTN_TRIGGER))
    assert rig.state == State.READY and "not expected" not in caplog.text
