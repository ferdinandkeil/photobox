"""Buttons, button lights and LED flash on the photobox board.

Pin assignment (verified on the device and against the board schematic, docs/praxistest.md):
buttons switch to ground and have external 10 kΩ pull-ups plus RC debouncing; lights are
driven through transistors; the 12 V LED flash through an opto-isolated MOSFET driver.

Buttons and lights use gpiozero (lgpio). The flash is dimmed with the hardware PWM of the
SoC (GPIO 18 = PWM0, `dtoverlay=pwm,pin=18,func=2` in config.txt): software PWM flickered
visibly under load in the device test.
"""

from __future__ import annotations

import logging
import time
from pathlib import Path

from photobox.core.events import ButtonPressed, ButtonReleased
from photobox.core.ports import EventSink, Panel

log = logging.getLogger(__name__)

BUTTON_PINS = {1: 26, 2: 5, 3: 10, 4: 17}  # button number → GPIO (1 = red trigger)
LIGHT_PINS = {1: 19, 2: 11, 3: 22, 4: 4}
FLASH_PIN = 18
FLASH_PWM_HZ = 1000
BOUNCE_SECONDS = 0.05  # software debouncing on top of the board's RC filter

PWM_CHIP = Path("/sys/class/pwm/pwmchip0")
PWM_CHANNEL = 0  # PWM0 on GPIO 18


class HardwarePwm:
    """Kernel sysfs interface of the hardware PWM channel."""

    def __init__(self, chip: Path = PWM_CHIP, channel: int = PWM_CHANNEL, hz: int = FLASH_PWM_HZ):
        self._dir = chip / f"pwm{channel}"
        if not self._dir.exists():
            (chip / "export").write_text(str(channel))
            # udev adjusts the permissions of the new files shortly after the export
            for _ in range(50):
                if (self._dir / "enable").exists() and _writable(self._dir / "period"):
                    break
                time.sleep(0.02)
        self._period = 1_000_000_000 // hz
        self._write("enable", 0)
        self._write("duty_cycle", 0)
        self._write("period", self._period)
        self._write("enable", 1)

    @property
    def value(self) -> float:
        return int((self._dir / "duty_cycle").read_text()) / self._period

    @value.setter
    def value(self, level: float) -> None:
        self._write("duty_cycle", int(self._period * level))

    def close(self) -> None:
        self._write("duty_cycle", 0)
        self._write("enable", 0)

    def _write(self, name: str, value: int) -> None:
        (self._dir / name).write_text(str(value))


class DigitalFlash:
    """Fallback without hardware PWM: on (level ≥ 0.5) or off. No dimming."""

    def __init__(self, gpio):
        self._led = gpio.LED(FLASH_PIN)
        self._level = 0.0

    @property
    def value(self) -> float:
        return self._level

    @value.setter
    def value(self, level: float) -> None:
        self._level = level
        if level >= 0.5:
            self._led.on()
        else:
            self._led.off()

    def close(self) -> None:
        self._led.off()
        self._led.close()


def _writable(path: Path) -> bool:
    import os
    return os.access(path, os.W_OK)


class GpioPanel(Panel):
    def __init__(self, sink: EventSink, gpio=None, pwm_factory=HardwarePwm):
        if gpio is None:
            import gpiozero as gpio  # system package on the Pi; injected in tests
        self._sink = sink
        try:
            self._flash = pwm_factory()
        except OSError as exc:
            log.error("hardware PWM for the flash not available (dtoverlay=pwm,pin=18,func=2 "
                      "missing in config.txt?): %s – flash without dimming", exc)
            self._flash = DigitalFlash(gpio)
        self._lights = {n: gpio.LED(pin) for n, pin in LIGHT_PINS.items()}
        self._buttons = {}
        for number, pin in BUTTON_PINS.items():
            button = gpio.Button(pin, pull_up=True, bounce_time=BOUNCE_SECONDS)
            button.when_pressed = self._make_handler(number)
            button.when_released = self._make_release_handler(number)
            self._buttons[number] = button
        log.info("GPIO panel ready (buttons %s, lights %s, flash GPIO %d)",
                 BUTTON_PINS, LIGHT_PINS, FLASH_PIN)

    def _make_handler(self, number: int):
        def handler():
            self._sink(ButtonPressed(number))  # called on a gpiozero thread
        return handler

    def _make_release_handler(self, number: int):
        def handler():
            self._sink(ButtonReleased(number))  # "Abbrechen" has to be held
        return handler

    def set_lights(self, lit: frozenset[int]) -> None:
        for number, led in self._lights.items():
            if number in lit:
                led.on()
            else:
                led.off()

    def set_flash(self, level: float) -> None:
        self._flash.value = max(0.0, min(1.0, level))

    def close(self) -> None:
        self._flash.value = 0
        for device in [self._flash, *self._lights.values(), *self._buttons.values()]:
            # flash first: it must never stay on
            try:
                device.close()
            except Exception as exc:
                log.warning("GPIO close failed: %s", exc)
