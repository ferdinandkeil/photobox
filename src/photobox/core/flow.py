"""Flow control: the photobox state machine.

Runs on the main thread. Events are fed in through `handle()` and processed in order.
Events raised while processing (e.g. by a simulation without delay) are queued, never
processed re-entrantly.

Errors are regular states. Unexpected events are logged, never swallowed silently.
"""

from __future__ import annotations

import logging
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass, replace
from enum import Enum

from .config import Config
from .errors import UNKNOWN_ID, Action, ErrorInfo, lookup
from .events import (AssemblyDone, AssemblyFailed, ButtonPressed, ButtonReleased, CaptureDone,
                     DeviceFailed, DeviceReady, Event, PrintDone, Progress, SaveDone,
                     TimerExpired)
from .ports import Assembler, Camera, Panel, Printer, Scheduler, Storage

log = logging.getLogger(__name__)

# Buttons from right to left as on the box. The red button is only the trigger.
BTN_TRIGGER = 1
BTN_PRINT = 2
BTN_CANCEL = 3
BTN_CONTINUE = 4

# Button labels shown on screen above the buttons (German: read by guests)
LABEL_START = "Start"
LABEL_PRINT = "Drucken"
LABEL_CANCEL = "Abbrechen"
LABEL_DONE = "Fertig"
LABEL_FIXED = "Erledigt"
LABEL_GO = "Los"

TIMER_TICK = "countdown"
TIMER_RESULT = "result"
TIMER_FIXED = "fixed"
FIXED_DISPLAY_SECONDS = 2.0
# "Abbrechen" discards photos or a print: it has to be held, a short press only shows a hint
TIMER_HOLD = "hold"
HOLD_SECONDS = 2.0
TIMER_HINT = "hint"
HINT_SECONDS = 3.0
HINT_HOLD = "Zum Abbrechen gedrückt halten"


DEVICES = ("camera", "printer", "storage")


class Resume(Enum):
    """Where to continue after an error has been fixed."""

    NONE = "none"  # back to ready
    SESSION = "session"  # next photo of the running session
    ASSEMBLY = "assembly"
    SAVE = "save"
    RESULT = "result"
    PRINT = "print"


_RESUME_FROM = {
    "countdown": Resume.SESSION,
    "capturing": Resume.SESSION,
    "assembling": Resume.ASSEMBLY,
    "saving": Resume.SAVE,
    "result": Resume.RESULT,
    "printing": Resume.PRINT,
}


class State(Enum):
    STARTUP = "startup"  # checklist for the operator after switching on, then "Los"
    CHECKING = "checking"
    READY = "ready"
    COUNTDOWN = "countdown"
    CAPTURING = "capturing"
    ASSEMBLING = "assembling"
    SAVING = "saving"
    RESULT = "result"
    PRINTING = "printing"
    ERROR = "error"
    VERIFYING = "verifying"  # checking whether the operator's fix worked
    FIXED = "fixed"  # short confirmation, then continue


@dataclass(frozen=True)
class Snapshot:
    """Immutable state for the user interface."""

    state: State
    countdown: int = 0
    shot: int = 0  # number of photos taken so far
    shots: int = 4
    collage: bytes | None = None
    error: ErrorInfo | None = None
    not_fixed: bool = False  # error shown again after a failed fix attempt
    labels: tuple[tuple[int, str], ...] = ()  # (button, label) for buttons with a function
    # Progress of the running task 0..1 (device check; building and saving the collage),
    # -1 = no measurable progress. `progress_step` is the size of one step, so that the
    # display can move on smoothly without passing the next step.
    progress: float = -1.0
    progress_step: float = 0.0
    holding: int = 0  # button held for a hold action (its label fills up), 0 = none
    hint: str = ""  # short hint for the guest, e.g. after a too short press

    @property
    def lights(self) -> frozenset[int]:
        """Exactly the labelled buttons are lit, so light and label always agree."""
        return frozenset(button for button, _ in self.labels)

    def label(self, button: int) -> str:
        return dict(self.labels).get(button, "")


class Flow:
    def __init__(self, config: Config, camera: Camera, printer: Printer, storage: Storage,
                 panel: Panel, scheduler: Scheduler, assembler: Assembler):
        self._cfg = config.flow
        self._flash = config.flash
        self._camera = camera
        self._printer = printer
        self._storage = storage
        self._panel = panel
        self._scheduler = scheduler
        self._assembler = assembler
        self._listeners: list[Callable[[Snapshot], None]] = []
        self._queue: deque[Event] = deque()
        self._busy = False

        self._snap = Snapshot(State.STARTUP, shots=self._cfg.shots)
        self._pending: set[str] = set()
        self._images: list[bytes] = []
        self._collage: bytes | None = None  # survives errors and re-checking
        self._resume = Resume.NONE  # where to continue after the error is fixed
        self._fixing: str | None = None  # id of the error whose fix is being verified

    # ---- public interface -----------------------------------------------------------------

    @property
    def result_seconds(self) -> float:
        """How long the result stays before the box returns to ready by itself."""
        return float(self._cfg.result_display)

    @property
    def printing_enabled(self) -> bool:
        return self._cfg.printing_enabled

    @property
    def snapshot(self) -> Snapshot:
        return self._snap

    def subscribe(self, listener: Callable[[Snapshot], None]) -> None:
        self._listeners.append(listener)

    def start(self) -> None:
        self._run(self._enter_startup)

    def handle(self, event: Event) -> None:
        self._queue.append(event)
        self._run(None)

    # ---- processing -----------------------------------------------------------------------

    def _run(self, action: Callable[[], None] | None) -> None:
        """Execute `action` and drain the event queue, never re-entrantly."""
        if self._busy:
            if action is not None:
                raise RuntimeError("re-entrant flow action")
            return
        self._busy = True
        try:
            if action is not None:
                self._guarded(action, "start")
            while self._queue:
                ev = self._queue.popleft()
                self._guarded(lambda: self._dispatch(ev), ev)
        finally:
            self._busy = False

    def _guarded(self, fn: Callable[[], None], what) -> None:
        # A bug in the flow must never silently stop the box: show the generic error.
        try:
            fn()
        except Exception:
            log.exception("error while processing %r", what)
            self._enter_error(lookup(UNKNOWN_ID))

    def _dispatch(self, ev: Event) -> None:
        # Holding a button and the hint are the same in every state
        if isinstance(ev, ButtonReleased):
            self._on_release(ev)
            return
        if isinstance(ev, TimerExpired) and ev.name == TIMER_HOLD:
            if self._snap.holding:
                self._update(holding=0)
                self._cancel_current()
            return
        if isinstance(ev, TimerExpired) and ev.name == TIMER_HINT:
            self._update(hint="")
            return
        state = self._snap.state
        handler = getattr(self, f"_on_{state.value}")
        if not handler(ev):
            log.warning("event %r not expected in state %s, ignored", ev, state.value)

    # Each handler returns True if it handled the event.

    def _on_startup(self, ev: Event) -> bool:
        if isinstance(ev, ButtonPressed):
            if ev.button == BTN_CONTINUE:
                self._enter_checking()
            return True  # other buttons have no function here
        return False

    def _on_checking(self, ev: Event) -> bool:
        if isinstance(ev, DeviceReady) and ev.device in self._pending:
            self._pending.discard(ev.device)
            self._update(progress=1 - len(self._pending) / len(DEVICES))
            if not self._pending:
                self._continue_after_check()
            return True
        if isinstance(ev, DeviceFailed):
            self._enter_error(lookup(ev.error_id), ev.detail)
            return True
        if isinstance(ev, ButtonPressed):
            return True  # no operation while checking
        return False

    def _on_ready(self, ev: Event) -> bool:
        if isinstance(ev, ButtonPressed):
            if ev.button == BTN_TRIGGER:
                self._enter_countdown(self._cfg.countdown_first)
            return True  # other buttons have no function here
        return self._device_failure(ev)

    def _on_countdown(self, ev: Event) -> bool:
        if isinstance(ev, TimerExpired) and ev.name == TIMER_TICK:
            remaining = self._snap.countdown - 1
            if remaining > 0:
                self._update(countdown=remaining)
            else:
                self._scheduler.cancel(TIMER_TICK)
                self._enter_capturing()
            return True
        if isinstance(ev, ButtonPressed):
            if ev.button == BTN_CANCEL:
                self._scheduler.cancel(TIMER_TICK)  # the countdown waits while held
                self._start_hold(BTN_CANCEL)
            return True
        return self._device_failure(ev)

    def _on_capturing(self, ev: Event) -> bool:
        if isinstance(ev, CaptureDone) and ev.index == len(self._images):
            self._fixing = None  # a successful step: earlier fixes are confirmed
            self._images.append(ev.image)
            if len(self._images) < self._cfg.shots:
                self._enter_countdown(self._cfg.countdown_next)
            else:
                self._enter_assembling()
            return True
        if isinstance(ev, ButtonPressed):
            return True  # no operation while capturing
        return self._device_failure(ev)

    def _on_assembling(self, ev: Event) -> bool:
        if isinstance(ev, Progress):
            # building and saving form one bar: photos read, then files written
            self._update(progress=ev.done / self._task_steps())
            return True
        if isinstance(ev, AssemblyDone):
            self._fixing = None
            self._collage = ev.image
            self._enter_saving()
            return True
        if isinstance(ev, AssemblyFailed):
            self._enter_error(lookup("photo.assembly_failed"), ev.detail)
            return True
        if isinstance(ev, ButtonPressed):
            return True
        return self._device_failure(ev)

    def _on_saving(self, ev: Event) -> bool:
        if isinstance(ev, Progress):
            self._update(progress=(len(self._images) + ev.done) / self._task_steps())
            return True
        if isinstance(ev, SaveDone):
            self._fixing = None
            self._enter_result(self._collage)
            return True
        if isinstance(ev, ButtonPressed):
            return True
        return self._device_failure(ev)

    def _on_result(self, ev: Event) -> bool:
        if isinstance(ev, ButtonPressed):
            if ev.button == BTN_PRINT and self._cfg.printing_enabled:
                self._scheduler.cancel(TIMER_RESULT)
                self._enter_printing()
            elif ev.button == BTN_CONTINUE:
                self._scheduler.cancel(TIMER_RESULT)
                self._collage = None
                self._enter_ready()
            return True
        if isinstance(ev, TimerExpired) and ev.name == TIMER_RESULT:
            self._collage = None
            self._enter_ready()
            return True
        return self._device_failure(ev)

    def _on_printing(self, ev: Event) -> bool:
        if isinstance(ev, PrintDone):
            self._fixing = None
            self._collage = None
            self._enter_ready()
            return True
        if isinstance(ev, ButtonPressed):
            return True
        return self._device_failure(ev)

    def _on_error(self, ev: Event) -> bool:
        if isinstance(ev, ButtonPressed):
            actions = self._snap.error.actions if self._snap.error else (Action.RETRY,)
            if ev.button == BTN_CONTINUE and Action.RETRY in actions:
                self._enter_verifying()
            elif ev.button == BTN_CANCEL and Action.CANCEL in actions:
                self._start_hold(BTN_CANCEL)
            return True
        if isinstance(ev, PrintDone) and self._resume == Resume.PRINT:
            # The printer firmware kept the failed job and printed it once the cause was
            # removed (e.g. new ink cassette): the print is done, nothing to send again
            self._resume = Resume.NONE
            self._collage = None
            if self._snap.error and self._snap.error.id.startswith("printer."):
                self._enter_fixed()
            return True
        if isinstance(ev, (DeviceFailed, DeviceReady, TimerExpired, CaptureDone, PrintDone,
                           AssemblyDone, AssemblyFailed, SaveDone, Progress)):
            return True  # late results are irrelevant; only the operator's confirmation counts
        return False

    def _on_verifying(self, ev: Event) -> bool:
        if isinstance(ev, DeviceReady) and ev.device in self._pending:
            self._pending.discard(ev.device)
            if not self._pending:
                info = self._snap.error
                if info and info.verify_by_retry and self._resume == Resume.PRINT:
                    # Only a new print job shows whether the fix worked: stay in VERIFYING
                    self._resume = Resume.NONE
                    self._printer.print_image(self._collage)
                else:
                    self._enter_fixed()
            return True
        if isinstance(ev, PrintDone):
            self._collage = None
            self._enter_fixed()
            return True
        if isinstance(ev, DeviceFailed):
            if self._snap.error and self._snap.error.verify_by_retry and ev.device == "printer":
                self._resume = Resume.PRINT  # still unprinted, retry after the next fix
            self._enter_error(lookup(ev.error_id), ev.detail)
            return True
        if isinstance(ev, ButtonPressed):
            return True
        return False

    def _on_fixed(self, ev: Event) -> bool:
        if isinstance(ev, TimerExpired) and ev.name == TIMER_FIXED:
            self._continue_after_check()
            return True
        if isinstance(ev, ButtonPressed):
            return True
        return self._device_failure(ev)

    # ---- holding "Abbrechen" ---------------------------------------------------------------

    def _start_hold(self, button: int) -> None:
        self._scheduler.cancel(TIMER_HINT)
        self._update(holding=button, hint="")
        self._scheduler.start(TIMER_HOLD, HOLD_SECONDS)

    def _on_release(self, ev: ButtonReleased) -> None:
        if not self._snap.holding or ev.button != self._snap.holding:
            return  # releasing a button without hold action: nothing to do
        # released too early: nothing is cancelled, the guest learns to hold
        self._scheduler.cancel(TIMER_HOLD)
        self._update(holding=0, hint=HINT_HOLD)
        self._scheduler.start(TIMER_HINT, HINT_SECONDS)
        if self._snap.state == State.COUNTDOWN:
            self._scheduler.start(TIMER_TICK, 1.0, repeat=True)

    def _cancel_current(self) -> None:
        """The held "Abbrechen": discard the session (countdown) or the failed operation."""
        if self._snap.state == State.COUNTDOWN:
            self._scheduler.cancel(TIMER_TICK)
            self._enter_ready()
        elif self._snap.state == State.ERROR:
            self._resume = Resume.NONE
            self._fixing = None
            self._images = []
            self._collage = None
            self._enter_checking()

    def _device_failure(self, ev: Event) -> bool:
        """Device failures lead from any state to the error display."""
        if isinstance(ev, DeviceFailed):
            self._enter_error(lookup(ev.error_id), ev.detail)
            return True
        return False

    # ---- state transitions ----------------------------------------------------------------

    def _enter_startup(self) -> None:
        # The operator prepares printer and camera following the checklist, then presses "Los"
        self._set(State.STARTUP, labels=((BTN_CONTINUE, LABEL_GO),))

    def _enter_checking(self) -> None:
        self._pending = set(DEVICES)
        self._set(State.CHECKING, labels=(), progress=0.0, progress_step=1 / len(DEVICES))
        self._storage.check()
        self._camera.check()
        self._printer.check()

    def _enter_verifying(self) -> None:
        info = self._snap.error
        self._fixing = info.id if info else None
        self._pending = set(DEVICES)
        self._set(State.VERIFYING, error=info, not_fixed=False, labels=())
        self._storage.check()
        self._camera.check()
        self._printer.check()

    def _enter_fixed(self) -> None:
        self._set(State.FIXED, labels=())
        self._scheduler.start(TIMER_FIXED, FIXED_DISPLAY_SECONDS)

    def _enter_ready(self) -> None:
        self._fixing = None
        self._resume = Resume.NONE
        self._images = []
        self._set(State.READY, labels=((BTN_TRIGGER, LABEL_START),))

    def _enter_countdown(self, seconds: int) -> None:
        self._set(State.COUNTDOWN, countdown=seconds, shot=len(self._images),
                  labels=((BTN_CANCEL, LABEL_CANCEL),))
        self._scheduler.start(TIMER_TICK, 1.0, repeat=True)

    def _enter_capturing(self) -> None:
        self._set(State.CAPTURING, countdown=0, labels=())
        self._camera.capture(len(self._images))

    def _task_steps(self) -> int:
        """Steps of building and saving: every photo read, every file written (+ collage)."""
        return 2 * len(self._images) + 1

    def _enter_assembling(self) -> None:
        self._set(State.ASSEMBLING, shot=len(self._images), labels=(), progress=0.0,
                  progress_step=1 / self._task_steps())
        self._assembler.assemble(list(self._images))

    def _enter_saving(self) -> None:
        # the collage is shown already while saving (saving takes ~5 s on a slow stick)
        self._set(State.SAVING, labels=(), collage=self._collage,
                  progress=len(self._images) / self._task_steps(),
                  progress_step=1 / self._task_steps())
        self._storage.save(list(self._images), self._collage)

    def _enter_result(self, collage: bytes) -> None:
        self._collage = collage
        labels = [(BTN_CONTINUE, LABEL_DONE)]
        if self._cfg.printing_enabled:
            labels.insert(0, (BTN_PRINT, LABEL_PRINT))
        self._set(State.RESULT, collage=collage, labels=tuple(labels))
        self._scheduler.start(TIMER_RESULT, float(self._cfg.result_display))

    def _enter_printing(self) -> None:
        self._set(State.PRINTING, collage=self._collage, labels=())
        self._printer.print_image(self._collage)

    def _enter_error(self, info: ErrorInfo, detail: str = "") -> None:
        log.error("error %s%s", info.id, f": {detail}" if detail else "")
        # Remember where to continue. A failed re-check keeps the original resume point.
        if self._snap.state.value in _RESUME_FROM:
            self._resume = _RESUME_FROM[self._snap.state.value]
        self._scheduler.cancel(TIMER_TICK)
        self._scheduler.cancel(TIMER_RESULT)
        self._scheduler.cancel(TIMER_FIXED)
        labels = []
        if Action.CANCEL in info.actions:
            labels.append((BTN_CANCEL, LABEL_CANCEL))
        if Action.RETRY in info.actions:
            labels.append((BTN_CONTINUE, LABEL_FIXED))
        # The same error again before any successful step: the fix did not work
        not_fixed = self._fixing == info.id
        self._set(State.ERROR, error=info, not_fixed=not_fixed, labels=tuple(labels))

    def _continue_after_check(self) -> None:
        """All devices ok after an error: continue where the error occurred."""
        resume, self._resume = self._resume, Resume.NONE
        if resume == Resume.SESSION:
            # photos taken so far are kept; continue with the next one
            first = not self._images
            self._enter_countdown(self._cfg.countdown_first if first else self._cfg.countdown_next)
        elif resume == Resume.ASSEMBLY:
            self._enter_assembling()
        elif resume == Resume.SAVE and self._collage is not None:
            self._enter_saving()
        elif resume in (Resume.RESULT, Resume.PRINT) and self._collage is not None:
            if resume == Resume.PRINT:
                self._enter_printing()
            else:
                self._enter_result(self._collage)
        else:
            self._enter_ready()

    # ---- helpers --------------------------------------------------------------------------

    def _set(self, state: State, **changes) -> None:
        if state not in (State.ERROR, State.VERIFYING):
            changes.setdefault("error", None)
        if state != State.ERROR:
            changes.setdefault("not_fixed", False)
        if state != self._snap.state or state == State.COUNTDOWN:
            # a new state (or the next photo) ends a hold and its hint
            if self._snap.holding:
                self._scheduler.cancel(TIMER_HOLD)
            changes.setdefault("holding", 0)
        if state != self._snap.state:
            changes.setdefault("hint", "")
        if state not in (State.CHECKING, State.ASSEMBLING, State.SAVING):
            changes.setdefault("progress", -1.0)
            changes.setdefault("progress_step", 0.0)
        if state in (State.READY, State.CHECKING):
            changes.setdefault("collage", None)
            changes.setdefault("shot", 0)
        old = self._snap.state
        self._snap = replace(self._snap, state=state, **changes)
        if old != state:
            log.info("state %s -> %s", old.value, state.value)
        self._panel.set_lights(self._snap.lights)
        # Light level depends only on the state
        self._panel.set_flash({State.CAPTURING: self._flash.capture,
                               State.COUNTDOWN: self._flash.preview}.get(state, self._flash.idle))
        self._notify()

    def _update(self, **changes) -> None:
        self._snap = replace(self._snap, **changes)
        self._notify()

    def _notify(self) -> None:
        for listener in self._listeners:
            listener(self._snap)
