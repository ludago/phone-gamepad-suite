"""Salidas de control: gamepad virtual ViGEmBus, teclado o modo prueba."""

from __future__ import annotations

import ctypes
import logging
import math
import sys
from typing import Any

from .input_state import ControlState

log = logging.getLogger(__name__)

BUTTON_ATTRS = {
    "a": "XUSB_GAMEPAD_A",
    "b": "XUSB_GAMEPAD_B",
    "x": "XUSB_GAMEPAD_X",
    "y": "XUSB_GAMEPAD_Y",
    "lb": "XUSB_GAMEPAD_LEFT_SHOULDER",
    "rb": "XUSB_GAMEPAD_RIGHT_SHOULDER",
    "back": "XUSB_GAMEPAD_BACK",
    "start": "XUSB_GAMEPAD_START",
    "dpad_up": "XUSB_GAMEPAD_DPAD_UP",
    "dpad_down": "XUSB_GAMEPAD_DPAD_DOWN",
    "dpad_left": "XUSB_GAMEPAD_DPAD_LEFT",
    "dpad_right": "XUSB_GAMEPAD_DPAD_RIGHT",
    # Alias cómodos para el volante.
    "shift_up": "XUSB_GAMEPAD_RIGHT_SHOULDER",
    "shift_down": "XUSB_GAMEPAD_LEFT_SHOULDER",
    "drs": "XUSB_GAMEPAD_Y",
    "pause": "XUSB_GAMEPAD_START",
    "handbrake": "XUSB_GAMEPAD_A",
    "clutch": "XUSB_GAMEPAD_X",
}

KEYBOARD_KEYS = {
    "steer_left": 0x41,   # A
    "steer_right": 0x44,  # D
    "throttle": 0x57,     # W
    "brake": 0x53,        # S
    "shift_up": 0x45,     # E
    "shift_down": 0x51,   # Q
    "handbrake": 0x20,    # Space
    "pause": 0x1B,        # Escape
    "drs": 0x52,          # R
}


class GamepadBackend:
    name = "base"

    def open(self) -> None:
        pass

    def close(self) -> None:
        pass

    def update(self, state: ControlState) -> None:
        pass

    def status(self) -> dict[str, Any]:
        return {"name": self.name, "available": False, "message": ""}


class ViGEmBackend(GamepadBackend):
    """Gamepad Xbox 360 virtual usando ViGEmBus."""

    name = "vigem"

    def __init__(self) -> None:
        self.gamepad: Any = None
        self.vg: Any = None
        self.available = False
        self.message = ""
        self._buttons_down: set[int] = set()
        self._last_signature: tuple | None = None

    def open(self) -> None:
        try:
            import vgamepad as vg  # type: ignore

            self.vg = vg
            self.gamepad = vg.VX360Gamepad()
            self.available = True
            self.message = "Xbox 360 virtual listo (ViGEmBus)"
            self._last_signature = None
            self._reset()
            log.info("Gamepad virtual creado con ViGEmBus")
        except Exception as exc:  # pragma: no cover - depende del driver
            self.available = False
            self.message = f"No se pudo crear el gamepad virtual: {exc}"
            self.gamepad = None
            log.warning(self.message)

    def _desired_buttons(self, state: ControlState) -> set[int]:
        desired: set[int] = set()
        if self.vg is None:
            return desired
        for name, pressed in state.buttons.items():
            if not pressed:
                continue
            attr = BUTTON_ATTRS.get(name)
            if not attr:
                continue
            button = getattr(self.vg.XUSB_BUTTON, attr, None)
            if button is not None:
                desired.add(button)
        return desired

    def _reset(self) -> None:
        if not self.available or self.gamepad is None:
            return
        try:
            self.gamepad.left_joystick_float(0.0, 0.0)
            self.gamepad.left_trigger_float(0.0)
            self.gamepad.right_trigger_float(0.0)
            for button in list(self._buttons_down):
                self.gamepad.release_button(button)
            self._buttons_down.clear()
            self.gamepad.update()
            self._last_signature = None
        except Exception as exc:  # pragma: no cover
            log.debug("No se pudo resetear el gamepad: %s", exc)

    def update(self, state: ControlState) -> None:
        if not self.available or self.gamepad is None:
            return

        pressed_names = tuple(sorted(name for name, value in state.buttons.items() if value))
        signature = (
            round(state.steer, 4),
            round(state.throttle, 4),
            round(state.brake, 4),
            pressed_names,
        )
        if signature == self._last_signature:
            return

        try:
            gamepad = self.gamepad
            gamepad.left_joystick_float(float(state.steer), 0.0)
            gamepad.left_trigger_float(float(state.brake))
            gamepad.right_trigger_float(float(state.throttle))

            desired = self._desired_buttons(state)
            for button in desired - self._buttons_down:
                gamepad.press_button(button)
            for button in self._buttons_down - desired:
                gamepad.release_button(button)
            self._buttons_down = desired
            gamepad.update()
            self._last_signature = signature
        except Exception as exc:  # pragma: no cover
            self.available = False
            self.message = f"Error del gamepad virtual: {exc}"
            log.exception("Falló la actualización de ViGEm")

    def close(self) -> None:
        self._reset()
        self.gamepad = None
        self.available = False

    def status(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "available": self.available,
            "message": self.message,
            "device": "Xbox 360 Controller (virtual)",
        }


class KeyboardBackend(GamepadBackend):
    """Fallback digital: convierte el volante en teclas A/D/W/S."""

    name = "keyboard"

    def __init__(self) -> None:
        self.available = False
        self.message = ""
        self._down: set[int] = set()

    def open(self) -> None:
        if sys.platform != "win32":
            self.available = False
            self.message = "El fallback de teclado solo está disponible en Windows"
            return
        try:
            ctypes.windll.user32.keybd_event  # type: ignore[attr-defined]
            self.available = True
            self.message = "Teclado (fallback sin gamepad virtual)"
            log.info("Fallback de teclado activo")
        except Exception as exc:  # pragma: no cover
            self.available = False
            self.message = f"No se pudo usar el teclado: {exc}"

    def _key(self, vk: int, down: bool) -> None:
        if not self.available:
            return
        flags = 0 if down else 0x0002
        try:
            ctypes.windll.user32.keybd_event(vk, 0, flags, 0)  # type: ignore[attr-defined]
        except Exception:  # pragma: no cover
            pass

    def _set_keys(self, desired: set[int]) -> None:
        for vk in desired - self._down:
            self._key(vk, True)
        for vk in self._down - desired:
            self._key(vk, False)
        self._down = desired

    def update(self, state: ControlState) -> None:
        if not self.available:
            return
        desired: set[int] = set()
        if state.steer < -0.12:
            desired.add(KEYBOARD_KEYS["steer_left"])
        if state.steer > 0.12:
            desired.add(KEYBOARD_KEYS["steer_right"])
        if state.throttle > 0.08:
            desired.add(KEYBOARD_KEYS["throttle"])
        if state.brake > 0.08:
            desired.add(KEYBOARD_KEYS["brake"])
        for name in ("shift_up", "shift_down", "handbrake", "pause", "drs"):
            if state.buttons.get(name):
                desired.add(KEYBOARD_KEYS[name])
        self._set_keys(desired)

    def close(self) -> None:
        self._set_keys(set())
        self.available = False

    def status(self) -> dict[str, Any]:
        return {"name": self.name, "available": self.available, "message": self.message}


class MockBackend(GamepadBackend):
    """Modo prueba: guarda el estado pero no envía nada a ningún juego."""

    name = "mock"

    def __init__(self) -> None:
        self.available = True
        self.message = "Modo prueba: no se envía nada al juego"
        self.last_state: ControlState | None = None

    def open(self) -> None:
        self.available = True
        self.message = "Modo prueba: no se envía nada al juego"

    def update(self, state: ControlState) -> None:
        self.last_state = state

    def status(self) -> dict[str, Any]:
        return {"name": self.name, "available": self.available, "message": self.message}


def create_backend(config: Any) -> GamepadBackend:
    requested = str(config.get("controller.backend", "auto") or "auto").lower()

    if requested == "mock":
        backend: GamepadBackend = MockBackend()
        backend.open()
        return backend

    if requested == "keyboard":
        backend = KeyboardBackend()
        backend.open()
        return backend

    if requested == "vigem":
        backend = ViGEmBackend()
        backend.open()
        return backend

    # auto: ViGEm -> teclado -> mock
    vigem = ViGEmBackend()
    vigem.open()
    if vigem.available:
        return vigem

    log.warning("ViGEmBus no disponible; usando fallback de teclado")
    keyboard = KeyboardBackend()
    keyboard.open()
    if keyboard.available:
        return keyboard

    log.warning("Teclado no disponible; usando modo prueba")
    mock = MockBackend()
    mock.open()
    return mock


def safe_float(value: Any, default: float = 0.0) -> float:
    try:
        result = float(value)
    except (TypeError, ValueError):
        return default
    return result if math.isfinite(result) else default
