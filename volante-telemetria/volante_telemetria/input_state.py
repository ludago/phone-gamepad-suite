"""Normalización y mapeo de los controles que manda el celular."""

from __future__ import annotations

import math
import time
from dataclasses import dataclass, field
from typing import Any

BUTTON_NAMES: tuple[str, ...] = (
    "a",
    "b",
    "x",
    "y",
    "lb",
    "rb",
    "back",
    "start",
    "dpad_up",
    "dpad_down",
    "dpad_left",
    "dpad_right",
    "shift_up",
    "shift_down",
    "drs",
    "pause",
    "handbrake",
    "clutch",
)

BUTTON_ALIASES = {
    "shiftUp": "shift_up",
    "shiftDown": "shift_down",
    "dpadUp": "dpad_up",
    "dpadDown": "dpad_down",
    "dpadLeft": "dpad_left",
    "dpadRight": "dpad_right",
    "handbrake": "handbrake",
    "clutch": "clutch",
}


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def _number(value: Any, default: float = 0.0) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return default
    if not math.isfinite(number):
        return default
    return number


def apply_deadzone(value: float, deadzone: float, centered: bool = True) -> float:
    deadzone = clamp(deadzone, 0.0, 0.49)
    if centered:
        magnitude = abs(value)
        if magnitude <= deadzone:
            return 0.0
        return math.copysign((magnitude - deadzone) / (1.0 - deadzone), value)
    if value <= deadzone:
        return 0.0
    return (value - deadzone) / (1.0 - deadzone)


def apply_curve(value: float, exponent: float) -> float:
    exponent = clamp(exponent, 0.25, 3.0)
    if exponent == 1.0 or value == 0.0:
        return value
    return math.copysign(abs(value) ** exponent, value)


def _normalize_buttons(raw: Any) -> dict[str, bool]:
    buttons = {name: False for name in BUTTON_NAMES}
    if isinstance(raw, dict):
        for key, value in raw.items():
            name = BUTTON_ALIASES.get(str(key), str(key))
            if name in buttons:
                buttons[name] = bool(value)
    elif isinstance(raw, (list, tuple, set)):
        for item in raw:
            name = BUTTON_ALIASES.get(str(item), str(item))
            if name in buttons:
                buttons[name] = True
    return buttons


@dataclass
class ControlState:
    steer: float = 0.0
    throttle: float = 0.0
    brake: float = 0.0
    buttons: dict[str, bool] = field(
        default_factory=lambda: {name: False for name in BUTTON_NAMES}
    )
    seq: int = 0
    client: str = ""
    updated_at: float = 0.0
    active: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "steer": round(self.steer, 4),
            "throttle": round(self.throttle, 4),
            "brake": round(self.brake, 4),
            "buttons": dict(self.buttons),
            "seq": self.seq,
            "client": self.client,
            "updated_at": self.updated_at,
            "active": self.active,
        }


class InputMapper:
    """Convierte paquetes del celular en un estado de gamepad estable."""

    def __init__(self, config: Any):
        self.config = config
        self.state = ControlState()

    def _controller_config(self) -> dict[str, Any]:
        value = self.config.get("controller", {})
        return value if isinstance(value, dict) else {}

    def update_from_packet(self, data: dict[str, Any], client: str) -> ControlState:
        cfg = self._controller_config()
        deadzone = _number(cfg.get("deadzone"), 0.04)
        trigger_deadzone = _number(cfg.get("trigger_deadzone"), 0.03)
        curve = _number(cfg.get("steer_curve"), 1.0)
        smoothing = clamp(_number(cfg.get("smoothing"), 0.0), 0.0, 0.95)
        invert = bool(cfg.get("steer_invert", False))

        steer = clamp(_number(data.get("steer")), -1.0, 1.0)
        throttle = clamp(_number(data.get("throttle")), 0.0, 1.0)
        brake = clamp(_number(data.get("brake")), 0.0, 1.0)

        steer = apply_deadzone(steer, deadzone, centered=True)
        throttle = apply_deadzone(throttle, trigger_deadzone, centered=False)
        brake = apply_deadzone(brake, trigger_deadzone, centered=False)
        steer = apply_curve(steer, curve)
        if invert:
            steer = -steer

        previous = self.state
        if smoothing > 0.0:
            factor = 1.0 - smoothing
            steer = previous.steer + (steer - previous.steer) * factor
            throttle = previous.throttle + (throttle - previous.throttle) * factor
            brake = previous.brake + (brake - previous.brake) * factor

        seq = 0
        try:
            seq = int(data.get("seq", 0))
        except (TypeError, ValueError):
            seq = 0

        self.state = ControlState(
            steer=clamp(steer, -1.0, 1.0),
            throttle=clamp(throttle, 0.0, 1.0),
            brake=clamp(brake, 0.0, 1.0),
            buttons=_normalize_buttons(data.get("buttons")),
            seq=seq,
            client=client,
            updated_at=time.time(),
            active=True,
        )
        return self.state

    def reset(self) -> ControlState:
        self.state = ControlState(updated_at=time.time(), active=False)
        return self.state

    def snapshot(self) -> dict[str, Any]:
        return self.state.to_dict()
