"""Punto de entrada de Volante Telemetría."""

from __future__ import annotations

import argparse
import asyncio
import logging
import os
import sys
from logging.handlers import RotatingFileHandler

from . import APP_TITLE, __version__
from .app import VolanteApp, log_paths
from .config import Config


def setup_logging(debug: bool = False) -> None:
    log_dir, log_file = log_paths()
    log_dir.mkdir(parents=True, exist_ok=True)
    level = logging.DEBUG if debug else logging.INFO
    formatter = logging.Formatter(
        "%(asctime)s %(levelname)-7s %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )

    root = logging.getLogger()
    root.setLevel(level)
    root.handlers.clear()

    console = logging.StreamHandler(sys.stdout)
    console.setLevel(level)
    console.setFormatter(formatter)
    root.addHandler(console)

    try:
        file_handler = RotatingFileHandler(
            log_file,
            maxBytes=1_500_000,
            backupCount=3,
            encoding="utf-8",
        )
        file_handler.setLevel(logging.DEBUG if debug else logging.INFO)
        file_handler.setFormatter(formatter)
        root.addHandler(file_handler)
    except OSError:
        pass

    logging.getLogger("aiohttp.access").setLevel(logging.WARNING)
    logging.getLogger("pystray").setLevel(logging.WARNING)
    logging.getLogger("PIL").setLevel(logging.WARNING)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="volante-telemetria",
        description=f"{APP_TITLE}: volante y dashboard para el celular.",
    )
    parser.add_argument("--http-port", type=int, help="Puerto HTTP (por defecto 8766)")
    parser.add_argument("--https-port", type=int, help="Puerto HTTPS (por defecto 8767)")
    parser.add_argument("--host", help="Interfaz de escucha (por defecto 0.0.0.0)")
    parser.add_argument(
        "--backend",
        choices=["auto", "vigem", "keyboard", "mock"],
        help="Salida de control (por defecto auto)",
    )
    parser.add_argument("--no-https", action="store_true", help="Desactivar HTTPS")
    parser.add_argument("--no-tray", action="store_true", help="No mostrar bandeja")
    parser.add_argument("--no-browser", action="store_true", help="No abrir el navegador")
    parser.add_argument("--data-dir", help="Carpeta de datos alternativa")
    parser.add_argument("--debug", action="store_true", help="Log detallado")
    parser.add_argument(
        "--version",
        action="version",
        version=f"{APP_TITLE} {__version__}",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.data_dir:
        os.environ["VOLANTE_DATA_DIR"] = args.data_dir

    setup_logging(args.debug)

    config = Config()
    if args.http_port is not None:
        config.data["http_port"] = args.http_port
    if args.https_port is not None:
        config.data["https_port"] = args.https_port
    if args.host:
        config.data["host"] = args.host
    if args.backend:
        config.data.setdefault("controller", {})["backend"] = args.backend
    if args.no_https:
        config.data["https_enabled"] = False
    try:
        config.validate()
    except ValueError as exc:
        print(f"Configuración inválida: {exc}", file=sys.stderr)
        return 2

    app = VolanteApp(
        config,
        open_browser=not args.no_browser,
        use_tray=not args.no_tray,
    )

    try:
        asyncio.run(app.run())
    except KeyboardInterrupt:
        print("\nCerrando…")
    except RuntimeError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
