"""Bandeja del sistema (opcional)."""

from __future__ import annotations

import logging
from typing import Callable

log = logging.getLogger(__name__)


class TrayHandle:
    def __init__(self, icon):
        self.icon = icon

    def stop(self) -> None:
        try:
            self.icon.stop()
        except Exception:
            pass


def start_tray(
    *,
    on_open: Callable[[], None],
    on_wheel: Callable[[], None],
    on_dashboard: Callable[[], None],
    on_quit: Callable[[], None],
    status_text: Callable[[], str],
) -> TrayHandle | None:
    try:
        import pystray
        from PIL import Image, ImageDraw
    except Exception as exc:
        log.warning("Bandeja del sistema no disponible: %s", exc)
        return None

    image = Image.new("RGBA", (64, 64), (11, 11, 13, 255))
    draw = ImageDraw.Draw(image)
    draw.ellipse((6, 6, 58, 58), outline=(60, 204, 102, 255), width=5)
    draw.line((32, 12, 32, 52), fill=(60, 204, 102, 255), width=4)
    draw.line((12, 32, 52, 32), fill=(60, 204, 102, 255), width=4)
    draw.ellipse((26, 26, 38, 38), fill=(60, 204, 102, 255))

    def quit_clicked(icon, item):
        try:
            on_quit()
        finally:
            icon.stop()

    menu = pystray.Menu(
        pystray.MenuItem("Abrir panel", lambda icon, item: on_open(), default=True),
        pystray.MenuItem("Volante", lambda icon, item: on_wheel()),
        pystray.MenuItem("Dashboard", lambda icon, item: on_dashboard()),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem(lambda item: status_text(), None, enabled=False),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Salir", quit_clicked),
    )
    icon = pystray.Icon("volante_telemetria", image, "Volante Telemetría", menu)
    try:
        icon.run_detached()
        log.info("Bandeja del sistema iniciada")
        return TrayHandle(icon)
    except Exception as exc:
        log.warning("No se pudo iniciar la bandeja: %s", exc)
        return None
