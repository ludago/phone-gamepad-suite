"""Servidor local, WebSocket y estado del volante virtual."""

from __future__ import annotations

import asyncio
import io
import json
import logging
import socket
import ssl
import sys
import time
import webbrowser
from pathlib import Path
from typing import Any

from aiohttp import WSMsgType, web

from . import APP_TITLE, __version__
from .certs import ensure_cert
from .config import Config, app_data_dir
from .controller import GamepadBackend, create_backend
from .input_state import InputMapper
from .network import local_ipv4_addresses, network_info
from .telemetry import NoneSource
from .tray import TrayHandle, start_tray

log = logging.getLogger(__name__)


def resource_path(*parts: str) -> Path:
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    return base.joinpath(*parts)


WEB_DIR = resource_path("web")


def log_paths() -> tuple[Path, Path]:
    """Rutas de log resueltas al usarlas (respeta --data-dir en caliente)."""
    log_dir = app_data_dir() / "logs"
    return log_dir, log_dir / "volante.log"


def _config_value(data: dict[str, Any], dotted: str) -> Any:
    node: Any = data
    for part in dotted.split("."):
        if not isinstance(node, dict):
            return None
        node = node.get(part)
    return node


class VolanteApp:
    def __init__(
        self,
        config: Config,
        *,
        open_browser: bool = True,
        use_tray: bool = True,
    ) -> None:
        self.config = config
        self.open_browser = open_browser
        self.use_tray = use_tray
        self.mapper = InputMapper(config)
        self.backend: GamepadBackend = create_backend(config)
        self.telemetry = NoneSource()

        self.control_clients: dict[web.WebSocketResponse, str] = {}
        self.dashboard_clients: set[web.WebSocketResponse] = set()

        self._stop = asyncio.Event()
        self._loop: asyncio.AbstractEventLoop | None = None
        self._apply_task: asyncio.Task | None = None
        self._runners: list[web.AppRunner] = []
        self._sites: list[web.TCPSite] = []
        self._tray: TrayHandle | None = None
        self._started_at = time.time()
        self._last_control = 0.0
        self._https_ready = False
        self._http_url = ""
        self._https_url: str | None = None
        self._http_port = 0
        self._https_port = 0
        self._shutdown_done = False
        self._server_error = ""

    # ------------------------------------------------------------------
    # Arranque / parada
    # ------------------------------------------------------------------
    async def run(self) -> None:
        self._loop = asyncio.get_running_loop()
        self._apply_task = asyncio.create_task(self._apply_loop())
        try:
            await self._start_servers()
            if not self._http_url and not self._https_url:
                detail = f" {self._server_error}" if self._server_error else ""
                raise RuntimeError(
                    "No se pudo iniciar ningún servidor."
                    " Revisá si los puertos están ocupados." + detail
                )
            self._log_banner()
            if self.open_browser:
                target = self._http_url or self._https_url
                if target:
                    webbrowser.open(target)
            if self.use_tray:
                self._start_tray()
            await self._stop.wait()
        finally:
            await self.shutdown()

    async def shutdown(self) -> None:
        if self._shutdown_done:
            return
        self._shutdown_done = True
        log.info("Cerrando Volante Telemetría")
        self._stop.set()
        for site in self._sites:
            try:
                await site.stop()
            except Exception:
                pass
        self._sites.clear()
        if self._apply_task is not None:
            self._apply_task.cancel()
            try:
                await self._apply_task
            except (asyncio.CancelledError, Exception):
                pass
            self._apply_task = None
        for runner in self._runners:
            try:
                await runner.cleanup()
            except Exception:
                pass
        self._runners.clear()
        try:
            self.backend.close()
        except Exception:
            pass
        if self._tray is not None:
            self._tray.stop()
            self._tray = None

    # ------------------------------------------------------------------
    # Servidores
    # ------------------------------------------------------------------
    async def _start_servers(self) -> None:
        host = str(self.config.get("host", "0.0.0.0"))
        http_port = int(self.config.get("http_port", 8766))
        https_port = int(self.config.get("https_port", 8767))
        https_enabled = bool(self.config.get("https_enabled", True))

        if await self._start_one(host, http_port, None, "http"):
            self._http_port = http_port

        if https_enabled:
            cert_path = app_data_dir() / "certs" / "cert.pem"
            key_path = app_data_dir() / "certs" / "key.pem"
            ips = local_ipv4_addresses() or ["127.0.0.1"]
            if ensure_cert(cert_path, key_path, ips):
                try:
                    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
                    context.load_cert_chain(str(cert_path), str(key_path))
                    if await self._start_one(host, https_port, context, "https"):
                        self._https_ready = True
                        self._https_url = f"https://127.0.0.1:{https_port}"
                        self._https_port = https_port
                except Exception as exc:
                    self._https_ready = False
                    self._https_url = None
                    self._https_port = 0
                    log.warning("No se pudo iniciar HTTPS: %s", exc)
            else:
                log.warning("HTTPS desactivado: no se pudo generar el certificado")

    async def _start_one(
        self,
        host: str,
        port: int,
        ssl_context: ssl.SSLContext | None,
        label: str,
    ) -> bool:
        app = self._make_web_app()
        runner = web.AppRunner(app, access_log=None)
        await runner.setup()
        site = web.TCPSite(runner, host, port, ssl_context=ssl_context)
        try:
            await site.start()
        except OSError as exc:
            await runner.cleanup()
            self._server_error = f"{label} {port}: {exc}"
            log.error("No se pudo abrir %s en el puerto %s: %s", label, port, exc)
            return False
        self._runners.append(runner)
        self._sites.append(site)
        if label == "http":
            self._http_url = f"http://127.0.0.1:{port}"
        log.info("Servidor %s escuchando en %s:%s", label, host, port)
        return True

    def _make_web_app(self) -> web.Application:
        app = web.Application(middlewares=[self._no_cache_middleware])
        app.router.add_get("/", self._page_index)
        app.router.add_get("/wheel", self._page_wheel)
        app.router.add_get("/dashboard", self._page_dashboard)
        app.router.add_get("/settings", self._page_settings)
        app.router.add_get("/test", self._page_test)

        app.router.add_get("/api/status", self._api_status)
        app.router.add_get("/api/health", self._api_health)
        app.router.add_get("/api/network", self._api_network)
        app.router.add_get("/api/config", self._api_config_get)
        app.router.add_post("/api/config", self._api_config_post)
        app.router.add_post("/api/config/reset", self._api_config_reset)
        app.router.add_get("/api/qr", self._api_qr)
        app.router.add_get("/api/logs", self._api_logs)
        app.router.add_post("/api/shutdown", self._api_shutdown)

        app.router.add_get("/ws/control", self._ws_control)
        app.router.add_get("/ws/dashboard", self._ws_dashboard)

        static_dir = WEB_DIR / "static"
        if static_dir.exists():
            app.router.add_static("/static", static_dir)
        return app

    @web.middleware
    async def _no_cache_middleware(self, request: web.Request, handler):
        response = await handler(request)
        if request.path.startswith("/ws/"):
            return response
        if request.path.startswith(("/api/", "/static/")):
            response.headers["Cache-Control"] = "no-store"
        elif response.content_type in {
            "text/html",
            "text/css",
            "application/javascript",
            "text/javascript",
        }:
            response.headers["Cache-Control"] = "no-store"
        return response

    # ------------------------------------------------------------------
    # Páginas
    # ------------------------------------------------------------------
    def _file_response(self, name: str) -> web.FileResponse:
        path = WEB_DIR / name
        if not path.exists():
            raise web.HTTPNotFound(text=f"Falta el archivo web/{name}")
        return web.FileResponse(path)

    async def _page_index(self, request: web.Request) -> web.FileResponse:
        return self._file_response("index.html")

    async def _page_wheel(self, request: web.Request) -> web.FileResponse:
        return self._file_response("wheel.html")

    async def _page_dashboard(self, request: web.Request) -> web.FileResponse:
        return self._file_response("dashboard.html")

    async def _page_settings(self, request: web.Request) -> web.FileResponse:
        return self._file_response("settings.html")

    async def _page_test(self, request: web.Request) -> web.FileResponse:
        return self._file_response("test.html")

    # ------------------------------------------------------------------
    # API
    # ------------------------------------------------------------------
    def _network(self) -> dict[str, Any]:
        return network_info(
            self._http_port or int(self.config.get("http_port", 8766)),
            self._https_port or int(self.config.get("https_port", 8767)),
            self._https_ready,
        )

    def _last_control_age(self) -> float | None:
        if not self._last_control:
            return None
        return round(time.monotonic() - self._last_control, 3)

    async def _api_status(self, request: web.Request) -> web.Response:
        state = self.mapper.snapshot()
        return web.json_response(
            {
                "app": APP_TITLE,
                "version": __version__,
                "uptime": round(time.time() - self._started_at, 1),
                "backend": self.backend.status(),
                "telemetry": self.telemetry.status(),
                "clients": {
                    "control": len(self.control_clients),
                    "dashboard": len(self.dashboard_clients),
                },
                "last_control_age": self._last_control_age(),
                "state": state,
                "network": self._network(),
                "https": self._https_ready,
                "server_error": self._server_error,
                "data_dir": str(app_data_dir()),
                "log_file": str(log_paths()[1]),
            }
        )

    async def _api_health(self, request: web.Request) -> web.Response:
        return web.json_response({"ok": True, "version": __version__})

    async def _api_network(self, request: web.Request) -> web.Response:
        return web.json_response(self._network())

    async def _api_config_get(self, request: web.Request) -> web.Response:
        return web.json_response(self.config.public())

    async def _api_config_post(self, request: web.Request) -> web.Response:
        try:
            patch = await request.json()
        except Exception:
            raise web.HTTPBadRequest(text="JSON inválido")
        if not isinstance(patch, dict):
            raise web.HTTPBadRequest(text="La configuración debe ser un objeto JSON")
        old = self.config.public()
        try:
            self.config.update(patch)
            self.config.save()
        except (ValueError, TypeError) as exc:
            raise web.HTTPBadRequest(text=str(exc))
        new = self.config.public()
        restart_keys = (
            "http_port",
            "https_port",
            "https_enabled",
            "host",
            "controller.backend",
        )
        restart_required = any(
            _config_value(old, key) != _config_value(new, key) for key in restart_keys
        )
        return web.json_response(
            {
                "ok": True,
                "config": new,
                "restart_required": restart_required,
            }
        )

    async def _api_config_reset(self, request: web.Request) -> web.Response:
        self.config.reset()
        return web.json_response(
            {"ok": True, "config": self.config.public(), "restart_required": True}
        )

    async def _api_qr(self, request: web.Request) -> web.Response:
        target = request.query.get("target", "http")
        network = self._network()
        url = network["https_url"] if target == "https" else network["http_url"]
        if not url:
            url = network["http_url"]
        try:
            import qrcode
            import qrcode.image.svg

            image = qrcode.make(
                url,
                image_factory=qrcode.image.svg.SvgPathImage,
                box_size=10,
                border=2,
            )
            buffer = io.BytesIO()
            image.save(buffer)
            return web.Response(
                body=buffer.getvalue(),
                content_type="image/svg+xml",
                headers={"Cache-Control": "no-store"},
            )
        except Exception as exc:
            log.debug("No se pudo generar el QR: %s", exc)
            return web.Response(text=url, content_type="text/plain")

    async def _api_logs(self, request: web.Request) -> web.Response:
        try:
            lines = int(request.query.get("lines", "120"))
        except ValueError:
            lines = 120
        lines = max(1, min(lines, 500))
        content: list[str] = []
        log_file = log_paths()[1]
        try:
            if log_file.exists():
                with log_file.open("r", encoding="utf-8", errors="replace") as handle:
                    content = handle.readlines()[-lines:]
        except OSError:
            content = []
        return web.json_response({"file": str(log_file), "lines": [line.rstrip() for line in content]})

    async def _api_shutdown(self, request: web.Request) -> web.Response:
        # Solo desde la propia PC: el servidor no tiene autenticación.
        remote = request.remote or ""
        if remote not in {"127.0.0.1", "::1", "::ffff:127.0.0.1"}:
            raise web.HTTPForbidden(text="Solo se puede cerrar desde la PC")
        log.info("Cierre solicitado desde la interfaz web")
        asyncio.get_running_loop().call_soon(self._stop.set)
        return web.json_response({"ok": True, "message": "Cerrando…"})

    # ------------------------------------------------------------------
    # WebSocket de control
    # ------------------------------------------------------------------
    async def _ws_control(self, request: web.Request) -> web.WebSocketResponse:
        ws = web.WebSocketResponse(heartbeat=10, max_msg_size=64 * 1024)
        await ws.prepare(request)
        client = (request.query.get("client") or "phone")[:40]
        self.control_clients[ws] = client
        self._last_control = time.monotonic()
        log.info("Control conectado: %s (%s)", client, request.remote or "?")
        try:
            await ws.send_json(
                {
                    "t": "hello",
                    "client": client,
                    "config": self.config.public(),
                    "server_ts": time.time(),
                    "version": __version__,
                }
            )
        except Exception:
            pass

        try:
            async for msg in ws:
                if msg.type == WSMsgType.TEXT:
                    if msg.data == "ping":
                        await self._safe_send(ws, {"t": "pong", "ts": time.time()})
                        continue
                    try:
                        data = json.loads(msg.data)
                    except json.JSONDecodeError:
                        await self._safe_send(ws, {"t": "error", "message": "JSON inválido"})
                        continue
                    if not isinstance(data, dict):
                        continue
                    if data.get("t") == "ping":
                        await self._safe_send(
                            ws,
                            {
                                "t": "pong",
                                "id": data.get("id"),
                                "ts": time.time(),
                            },
                        )
                        continue
                    if data.get("t") != "control":
                        continue
                    self.mapper.update_from_packet(data, client)
                    self._last_control = time.monotonic()
                elif msg.type == WSMsgType.ERROR:
                    log.warning("Error WebSocket control: %s", ws.exception())
        except Exception as exc:
            log.debug("Control desconectado con error: %s", exc)
        finally:
            self.control_clients.pop(ws, None)
            if not self.control_clients:
                self.mapper.reset()
                self._last_control = 0.0
            log.info("Control desconectado: %s", client)
        return ws

    async def _safe_send(self, ws: web.WebSocketResponse, payload: dict[str, Any]) -> None:
        try:
            await ws.send_json(payload)
        except Exception:
            pass

    # ------------------------------------------------------------------
    # WebSocket del dashboard
    # ------------------------------------------------------------------
    async def _ws_dashboard(self, request: web.Request) -> web.WebSocketResponse:
        ws = web.WebSocketResponse(heartbeat=10)
        await ws.prepare(request)
        self.dashboard_clients.add(ws)
        await self._safe_send(ws, self._state_message())
        try:
            async for msg in ws:
                if msg.type != WSMsgType.TEXT:
                    continue
                if msg.data == "ping":
                    await self._safe_send(ws, {"t": "pong", "ts": time.time()})
                    continue
                try:
                    data = json.loads(msg.data)
                except json.JSONDecodeError:
                    continue
                if isinstance(data, dict) and data.get("t") == "ping":
                    await self._safe_send(
                        ws,
                        {"t": "pong", "id": data.get("id"), "ts": time.time()},
                    )
        except Exception:
            pass
        finally:
            self.dashboard_clients.discard(ws)
        return ws

    # ------------------------------------------------------------------
    # Loop de aplicación
    # ------------------------------------------------------------------
    async def _apply_loop(self) -> None:
        tick = 0
        while not self._stop.is_set():
            now = time.monotonic()
            if not self.control_clients:
                if self.mapper.state.active:
                    self.mapper.reset()
                self._last_control = 0.0
            elif self._last_control and now - self._last_control > 0.5:
                log.info("Watchdog: sin controles por 0.5 s, liberando entradas")
                self.mapper.reset()
                self._last_control = 0.0

            self.backend.update(self.mapper.state)

            if tick % 2 == 0 and self.dashboard_clients:
                await self._broadcast_dashboard()
            tick += 1
            await asyncio.sleep(1 / 60)

    def _state_message(self) -> dict[str, Any]:
        return {
            "t": "state",
            "ts": time.time(),
            "state": self.mapper.snapshot(),
            "backend": self.backend.status(),
            "telemetry": self.telemetry.status(),
            "clients": {
                "control": len(self.control_clients),
                "dashboard": len(self.dashboard_clients),
            },
            "last_control_age": self._last_control_age(),
        }

    async def _broadcast_dashboard(self) -> None:
        if not self.dashboard_clients:
            return
        message = self._state_message()
        for ws in list(self.dashboard_clients):
            try:
                await ws.send_json(message)
            except Exception:
                self.dashboard_clients.discard(ws)

    # ------------------------------------------------------------------
    # Bandeja y utilidades
    # ------------------------------------------------------------------
    def _tray_status(self) -> str:
        return f"{self.backend.name} · {len(self.control_clients)} control"

    def _start_tray(self) -> None:
        if self._loop is None:
            return
        http = self._http_url or (self._https_url or "")

        def quit_app() -> None:
            if self._loop is not None:
                self._loop.call_soon_threadsafe(self._stop.set)

        self._tray = start_tray(
            on_open=lambda: webbrowser.open(http),
            on_wheel=lambda: webbrowser.open(http + "/wheel"),
            on_dashboard=lambda: webbrowser.open(http + "/dashboard"),
            on_quit=quit_app,
            status_text=self._tray_status,
        )

    def _log_banner(self) -> None:
        network = self._network()
        lines = [
            "",
            "=" * 62,
            f" {APP_TITLE} {__version__}",
            "-" * 62,
            f" Salida:  {self.backend.name} — {self.backend.status().get('message', '')}",
            f" PC:      {self._http_url}",
        ]
        for url in network["http_urls"]:
            if not url.startswith("http://127."):
                lines.append(f" Celular: {url}")
        if network.get("https_url"):
            lines.append(f" HTTPS:   {network['https_url']}  (giroscopio / wake lock)")
        if not network["http_urls"]:
            lines.append(" Celular: revisá la conexión Wi-Fi")
        lines.extend(
            [
                "-" * 62,
                " Escaneá el QR desde el panel o abrí la URL en el celular.",
                "=" * 62,
                "",
            ]
        )
        text = "\n".join(lines)
        print(text)
        log.info("Servidor iniciado. Backend=%s http=%s https=%s", self.backend.name, self._http_url, self._https_url)
