"""Normalización y mapeo de controles del gamepad móvil."""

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
    "lt_btn",
    "rt_btn",
    "back",
    "start",
    "guide",
    "l3",
    "r3",
    "dpad_up",
    "dpad_down",
    "dpad_left",
    "dpad_right",
)

BUTTON_ALIASES = {
    "dpadUp": "dpad_up",
    "dpadDown": "dpad_down",
    "dpadLeft": "dpad_left",
    "dpadRight": "dpad_right",
    "select": "back",
    "menu": "start",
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


def apply_stick_deadzone(x: float, y: float, deadzone: float) -> tuple[float, float]:
    deadzone = clamp(deadzone, 0.0, 0.49)
    mag = math.hypot(x, y)
    if mag <= deadzone:
        return 0.0, 0.0
    if mag <= 1e-6:
        return 0.0, 0.0
    scaled = (mag - deadzone) / (1.0 - deadzone)
    scaled = clamp(scaled, 0.0, 1.0)
    nx, ny = x / mag, y / mag
    return nx * scaled, ny * scaled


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
    lx: float = 0.0
    ly: float = 0.0
    rx: float = 0.0
    ry: float = 0.0
    lt: float = 0.0
    rt: float = 0.0
    buttons: dict[str, bool] = field(default_factory=lambda: {name: False for name in BUTTON_NAMES})
    seq: int = 0
    client: str = ""
    updated_at: float = 0.0
    active: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "lx": round(self.lx, 4),
            "ly": round(self.ly, 4),
            "rx": round(self.rx, 4),
            "ry": round(self.ry, 4),
            "lt": round(self.lt, 4),
            "rt": round(self.rt, 4),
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
        deadzone = _number(cfg.get("stick_deadzone"), 0.08)
        trigger_deadzone = _number(cfg.get("trigger_deadzone"), 0.03)
        curve = _number(cfg.get("stick_curve"), 1.0)
        smoothing = clamp(_number(cfg.get("smoothing"), 0.0), 0.0, 0.95)
        invert_ly = bool(cfg.get("invert_ly", False))
        invert_ry = bool(cfg.get("invert_ry", False))

        lx = clamp(_number(data.get("lx")), -1.0, 1.0)
        ly = clamp(_number(data.get("ly")), -1.0, 1.0)
        rx = clamp(_number(data.get("rx")), -1.0, 1.0)
        ry = clamp(_number(data.get("ry")), -1.0, 1.0)
        lt = clamp(_number(data.get("lt")), 0.0, 1.0)
        rt = clamp(_number(data.get("rt")), 0.0, 1.0)

        lx, ly = apply_stick_deadzone(lx, ly, deadzone)
        rx, ry = apply_stick_deadzone(rx, ry, deadzone)
        lx = apply_curve(lx, curve)
        ly = apply_curve(ly, curve)
        rx = apply_curve(rx, curve)
        ry = apply_curve(ry, curve)
        lt = apply_deadzone(lt, trigger_deadzone, centered=False)
        rt = apply_deadzone(rt, trigger_deadzone, centered=False)

        if invert_ly:
            ly = -ly
        if invert_ry:
            ry = -ry

        previous = self.state
        if smoothing > 0.0:
            factor = 1.0 - smoothing
            lx = previous.lx + (lx - previous.lx) * factor
            ly = previous.ly + (ly - previous.ly) * factor
            rx = previous.rx + (rx - previous.rx) * factor
            ry = previous.ry + (ry - previous.ry) * factor
            lt = previous.lt + (lt - previous.lt) * factor
            rt = previous.rt + (rt - previous.rt) * factor

        seq = 0
        try:
            seq = int(data.get("seq", 0))
        except (TypeError, ValueError):
            seq = 0

        self.state = ControlState(
            lx=clamp(lx, -1.0, 1.0),
            ly=clamp(ly, -1.0, 1.0),
            rx=clamp(rx, -1.0, 1.0),
            ry=clamp(ry, -1.0, 1.0),
            lt=clamp(lt, 0.0, 1.0),
            rt=clamp(rt, 0.0, 1.0),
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
