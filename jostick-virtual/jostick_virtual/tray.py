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
    on_joystick: Callable[[], None],
    on_test: Callable[[], None],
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
    draw.rounded_rectangle((10, 18, 54, 46), radius=10, outline=(80, 170, 255, 255), width=4)
    draw.ellipse((18, 26, 30, 38), outline=(80, 170, 255, 255), width=3)
    draw.ellipse((34, 26, 46, 38), outline=(80, 170, 255, 255), width=3)
    draw.ellipse((22, 30, 26, 34), fill=(80, 170, 255, 255))
    draw.ellipse((38, 30, 42, 34), fill=(80, 170, 255, 255))

    def quit_clicked(icon, item):
        try:
            on_quit()
        finally:
            icon.stop()

    menu = pystray.Menu(
        pystray.MenuItem("Abrir panel", lambda icon, item: on_open(), default=True),
        pystray.MenuItem("Joystick", lambda icon, item: on_joystick()),
        pystray.MenuItem("Prueba", lambda icon, item: on_test()),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem(lambda item: status_text(), None, enabled=False),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Salir", quit_clicked),
    )
    icon = pystray.Icon("jostick_virtual", image, "Jostick Virtual", menu)
    try:
        icon.run_detached()
        log.info("Bandeja del sistema iniciada")
        return TrayHandle(icon)
    except Exception as exc:
        log.warning("No se pudo iniciar la bandeja: %s", exc)
        return None
