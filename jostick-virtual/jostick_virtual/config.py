"""Configuración persistente de Jostick Virtual.

La configuración vive en %LOCALAPPDATA%\JostickVirtual\config.json.
Se puede sobreescribir con la variable de entorno JOSTICK_DATA_DIR.
"""

from __future__ import annotations

import copy
import json
import os
from pathlib import Path
from typing import Any

APP_NAME = "JostickVirtual"


def app_data_dir() -> Path:
    override = os.environ.get("JOSTICK_DATA_DIR")
    if override:
        base = Path(override)
    else:
        local = os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA")
        base = Path(local) / APP_NAME if local else Path.home() / f".{APP_NAME.lower()}"
    base.mkdir(parents=True, exist_ok=True)
    return base


def default_config() -> dict[str, Any]:
    return {
        "version": 1,
        "http_port": 8776,
        "https_port": 8777,
        "https_enabled": True,
        "host": "0.0.0.0",
        "controller": {
            "backend": "auto",
            "stick_deadzone": 0.08,
            "trigger_deadzone": 0.03,
            "stick_curve": 1.0,
            "smoothing": 0.0,
            "invert_ly": False,
            "invert_ry": False,
        },
        "gyro": {
            "enabled": False,
            "target": "right",  # right | left
            "sensitivity": 1.0,
        },
        "ui": {
            "haptics": True,
            "language": "es",
            "show_latency": True,
        },
    }


def _merge(base: dict[str, Any], override: dict[str, Any]) -> None:
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(base.get(key), dict):
            _merge(base[key], value)
        else:
            base[key] = value


def _valid_port(value: Any) -> int:
    port = int(value)
    if not 1 <= port <= 65535:
        raise ValueError(f"Puerto fuera de rango: {port}")
    return port


class Config:
    """Configuración con carga/guardado atómico."""

    def __init__(self, path: Path | None = None):
        self.path = Path(path) if path else app_data_dir() / "config.json"
        self.data = default_config()
        self.load()

    def load(self) -> None:
        if not self.path.exists():
            return
        try:
            loaded = json.loads(self.path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                _merge(self.data, loaded)
        except (OSError, json.JSONDecodeError, TypeError, ValueError):
            self.data = default_config()

    def save(self) -> None:
        self.validate()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(
            json.dumps(self.data, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        tmp.replace(self.path)

    def validate(self) -> None:
        self.data["http_port"] = _valid_port(self.data.get("http_port", 8776))
        self.data["https_port"] = _valid_port(self.data.get("https_port", 8777))
        if self.data["http_port"] == self.data["https_port"]:
            raise ValueError("El puerto HTTP y el HTTPS no pueden ser iguales")
        controller = self.data.setdefault("controller", {})
        controller["stick_deadzone"] = max(0.0, min(0.5, float(controller.get("stick_deadzone", 0.08))))
        controller["trigger_deadzone"] = max(0.0, min(0.5, float(controller.get("trigger_deadzone", 0.03))))
        controller["stick_curve"] = max(0.25, min(3.0, float(controller.get("stick_curve", 1.0))))
        controller["smoothing"] = max(0.0, min(0.95, float(controller.get("smoothing", 0.0))))
        if controller.get("backend") not in {"auto", "vigem", "keyboard", "mock"}:
            controller["backend"] = "auto"
        gyro = self.data.setdefault("gyro", {})
        gyro["sensitivity"] = max(0.1, min(3.0, float(gyro.get("sensitivity", 1.0))))
        if gyro.get("target") not in {"left", "right"}:
            gyro["target"] = "right"
        gyro["enabled"] = bool(gyro.get("enabled", False))

    def update(self, patch: dict[str, Any]) -> None:
        if not isinstance(patch, dict):
            raise ValueError("La configuración debe ser un objeto JSON")
        candidate = copy.deepcopy(self.data)
        _merge(candidate, patch)
        old = self.data
        self.data = candidate
        try:
            self.validate()
        except Exception:
            self.data = old
            raise

    def reset(self) -> None:
        self.data = default_config()
        self.save()

    def get(self, key: str, default: Any = None) -> Any:
        node: Any = self.data
        for part in key.split("."):
            if not isinstance(node, dict) or part not in node:
                return default
            node = node[part]
        return node

    def public(self) -> dict[str, Any]:
        return copy.deepcopy(self.data)
