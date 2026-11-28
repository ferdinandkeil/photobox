"""Buttons, button lights and LED flash on the photobox board (gpiozero with lgpio).

Pin assignment (verified on the device and against the board schematic, docs/praxistest.md):
buttons switch to ground and have external 10 kΩ pull-ups plus RC debouncing; lights are
driven through transistors; the 12 V LED flash through an opto-isolated MOSFET driver.
"""

from __future__ import annotations

import logging

from photobox.core.events import ButtonPressed
from photobox.core.ports import EventSink, Panel

log = logging.getLogger(__name__)

BUTTON_PINS = {1: 26, 2: 5, 3: 10, 4: 17}  # button number → GPIO (1 = red trigger)
LIGHT_PINS = {1: 19, 2: 11, 3: 22, 4: 4}
FLASH_PIN = 18
FLASH_PWM_HZ = 1000  # flicker-free in the device test
BOUNCE_SECONDS = 0.05  # software debouncing on top of the board's RC filter


class GpioPanel(Panel):
    def __init__(self, sink: EventSink, gpio=None):
        if gpio is None:
            import gpiozero as gpio  # system package on the Pi; injected in tests
        self._sink = sink
        self._flash = gpio.PWMLED(FLASH_PIN, frequency=FLASH_PWM_HZ, initial_value=0)
        self._lights = {n: gpio.LED(pin) for n, pin in LIGHT_PINS.items()}
        self._buttons = {}
        for number, pin in BUTTON_PINS.items():
            button = gpio.Button(pin, pull_up=True, bounce_time=BOUNCE_SECONDS)
            button.when_pressed = self._make_handler(number)
            self._buttons[number] = button
        log.info("GPIO panel ready (buttons %s, lights %s, flash GPIO %d)",
                 BUTTON_PINS, LIGHT_PINS, FLASH_PIN)

    def _make_handler(self, number: int):
        def handler():
            self._sink(ButtonPressed(number))  # called on a gpiozero thread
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
            try:
                device.close()
            except Exception as exc:
                log.warning("GPIO close failed: %s", exc)
