"""Test doubles for the flow ports. Commands are recorded; the test decides the results."""

from __future__ import annotations

from photobox.core.ports import Assembler, Camera, Panel, Printer, Scheduler, Storage


class FakeCamera(Camera):
    def __init__(self):
        self.calls: list[tuple] = []

    def check(self):
        self.calls.append(("check",))

    def capture(self, index):
        self.calls.append(("capture", index))

    def close(self):
        self.calls.append(("close",))


class FakePrinter(Printer):
    def __init__(self):
        self.calls: list[tuple] = []

    def check(self):
        self.calls.append(("check",))

    def print_image(self, image):
        self.calls.append(("print", image))

    def close(self):
        self.calls.append(("close",))


class FakeStorage(Storage):
    def __init__(self):
        self.calls: list[tuple] = []

    def check(self):
        self.calls.append(("check",))

    def save(self, photos, collage):
        self.calls.append(("save", len(photos), collage))

    def config_dir(self):
        return None


class FakePanel(Panel):
    def __init__(self):
        self.lights: frozenset[int] = frozenset()
        self.flash = 0.0

    def set_lights(self, lit):
        self.lights = lit

    def set_flash(self, level):
        self.flash = level

    def close(self):
        pass


class FakeScheduler(Scheduler):
    def __init__(self):
        self.running: dict[str, tuple[float, bool]] = {}

    def start(self, name, seconds, repeat=False):
        self.running[name] = (seconds, repeat)

    def cancel(self, name):
        self.running.pop(name, None)


class FakeAssembler(Assembler):
    def __init__(self):
        self.calls: list[list[bytes]] = []

    def assemble(self, images):
        self.calls.append(images)
