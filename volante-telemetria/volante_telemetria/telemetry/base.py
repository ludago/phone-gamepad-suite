"""Interfaz base para las fuentes de telemetría de la Fase 2."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Callable

TelemetryCallback = Callable[[dict[str, Any]], None]


class TelemetrySource(ABC):
    """Una fuente de telemetría normaliza los datos de un juego."""

    name = "none"

    @abstractmethod
    def start(self, callback: TelemetryCallback) -> None:
        ...

    @abstractmethod
    def stop(self) -> None:
        ...

    def status(self) -> dict[str, Any]:
        return {"name": self.name, "available": False, "message": ""}


class NoneSource(TelemetrySource):
    name = "none"

    def start(self, callback: TelemetryCallback) -> None:
        return

    def stop(self) -> None:
        return

    def status(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "available": True,
            "message": "Telemetría desactivada (Fase 1)",
        }
