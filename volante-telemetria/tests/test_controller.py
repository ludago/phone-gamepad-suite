"""Tests del backend ViGEm sin depender del driver instalado."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import create_autospec

import pytest

from volante_telemetria.controller import ViGEmBackend
from volante_telemetria.input_state import ControlState

try:
    vgamepad = pytest.importorskip("vgamepad")
except RuntimeError as exc:  # vgamepad instalado pero sin el driver ViGEmBus
    pytest.skip(f"ViGEmBus no disponible: {exc}", allow_module_level=True)


def make_backend():
    backend = ViGEmBackend()
    backend.vg = SimpleNamespace(
        XUSB_BUTTON=SimpleNamespace(
            XUSB_GAMEPAD_Y=8,
            XUSB_GAMEPAD_RIGHT_SHOULDER=9,
            XUSB_GAMEPAD_LEFT_SHOULDER=10,
        )
    )
    # create_autospec respeta la firma real de vgamepad: si el código usa
    # keywords inexistentes (x=, value=, button=), el test falla igual que
    # falló en la PC con el driver instalado.
    backend.gamepad = create_autospec(vgamepad.VX360Gamepad, instance=True)
    backend.available = True
    return backend


def test_reset_uses_real_vgamepad_api():
    backend = make_backend()
    backend._buttons_down = {8}
    backend._reset()
    backend.gamepad.left_joystick_float.assert_called_once_with(0.0, 0.0)
    backend.gamepad.left_trigger_float.assert_called_once_with(0.0)
    backend.gamepad.right_trigger_float.assert_called_once_with(0.0)
    backend.gamepad.release_button.assert_called_once_with(8)
    backend.gamepad.update.assert_called_once_with()
    assert backend._buttons_down == set()


def test_update_maps_axes_and_buttons():
    backend = make_backend()
    state = ControlState(
        steer=-0.6,
        throttle=0.8,
        brake=0.3,
        buttons={"drs": True, "shift_up": True},
        active=True,
    )
    backend.update(state)

    backend.gamepad.left_joystick_float.assert_called_once_with(-0.6, 0.0)
    backend.gamepad.left_trigger_float.assert_called_once_with(0.3)
    backend.gamepad.right_trigger_float.assert_called_once_with(0.8)
    assert backend.gamepad.press_button.call_count == 2
    backend.gamepad.update.assert_called_once_with()
    assert backend.available is True


def test_update_skips_unchanged_state():
    backend = make_backend()
    state = ControlState(steer=0.5, throttle=1.0)
    backend.update(state)
    backend.update(state)
    assert backend.gamepad.update.call_count == 1


def test_update_releases_previous_buttons():
    backend = make_backend()
    backend.update(ControlState(buttons={"drs": True}))
    backend.update(ControlState(buttons={}))
    backend.gamepad.release_button.assert_called_once_with(8)


def test_backend_stays_available():
    backend = make_backend()
    backend.update(ControlState(steer=1.0))
    status = backend.status()
    assert status["name"] == "vigem"
    assert status["available"] is True
    assert status["device"] == "Xbox 360 Controller (virtual)"
