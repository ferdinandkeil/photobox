from photobox.core.events import ButtonPressed
from photobox.devices.real.panel import BUTTON_PINS, FLASH_PIN, LIGHT_PINS, GpioPanel


class FakeOutput:
    def __init__(self, pin, **kw):
        self.pin, self.kw, self.state, self.closed = pin, kw, False, False
        self.value = kw.get("initial_value", 0)

    def on(self):
        self.state = True

    def off(self):
        self.state = False

    def close(self):
        self.closed = True


class FakeButton:
    def __init__(self, pin, **kw):
        self.pin, self.kw, self.when_pressed, self.closed = pin, kw, None, False

    def close(self):
        self.closed = True


class FakeGpio:
    def __init__(self):
        self.devices = []

    def _make(self, cls, pin, **kw):
        device = cls(pin, **kw)
        self.devices.append(device)
        return device

    def LED(self, pin, **kw):  # noqa: N802 (mirrors gpiozero)
        return self._make(FakeOutput, pin, **kw)

    def PWMLED(self, pin, **kw):  # noqa: N802
        return self._make(FakeOutput, pin, **kw)

    def Button(self, pin, **kw):  # noqa: N802
        return self._make(FakeButton, pin, **kw)

    def by_pin(self, pin):
        return next(d for d in self.devices if d.pin == pin)


def test_buttons_send_events():
    gpio, events = FakeGpio(), []
    GpioPanel(events.append, gpio)
    for number, pin in BUTTON_PINS.items():
        gpio.by_pin(pin).when_pressed()
    assert events == [ButtonPressed(n) for n in BUTTON_PINS]
    assert gpio.by_pin(26).kw["pull_up"] is True


def test_lights_and_flash():
    gpio = FakeGpio()
    panel = GpioPanel(lambda e: None, gpio)
    assert gpio.by_pin(FLASH_PIN).kw["initial_value"] == 0
    panel.set_lights(frozenset({1, 4}))
    assert [gpio.by_pin(LIGHT_PINS[n]).state for n in (1, 2, 3, 4)] == [True, False, False, True]
    panel.set_flash(0.2)
    assert gpio.by_pin(FLASH_PIN).value == 0.2
    panel.set_flash(7)
    assert gpio.by_pin(FLASH_PIN).value == 1.0


def test_close_switches_flash_off_and_releases_pins():
    gpio = FakeGpio()
    panel = GpioPanel(lambda e: None, gpio)
    panel.set_flash(1.0)
    panel.close()
    assert gpio.by_pin(FLASH_PIN).value == 0
    assert all(d.closed for d in gpio.devices)
