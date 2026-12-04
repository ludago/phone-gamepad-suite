"""Diagnóstico rápido de la instalación de Volante Telemetría.

Uso:
    python tools/diagnose.py
    python tools/diagnose.py --json
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import platform
import socket
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from volante_telemetria import __version__  # noqa: E402
from volante_telemetria.config import Config, app_data_dir  # noqa: E402
from volante_telemetria.network import local_ipv4_addresses  # noqa: E402


def check_modules() -> dict[str, bool]:
    names = ["aiohttp", "vgamepad", "qrcode", "cryptography", "pystray", "PIL"]
    return {name: importlib.util.find_spec(name) is not None for name in names}


def check_ports() -> dict[str, bool]:
    config = Config()
    result = {}
    for label in ("http_port", "https_port"):
        port = int(config.get(label))
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(0.2)
        try:
            sock.bind(("127.0.0.1", port))
            result[str(port)] = True
        except OSError:
            result[str(port)] = False
        finally:
            sock.close()
    return result


def check_firewall() -> str:
    if sys.platform != "win32":
        return "no aplica"
    try:
        result = subprocess.run(
            [
                "netsh", "advfirewall", "firewall", "show", "rule",
                "name=Volante Telemetria",
            ],
            capture_output=True,
            text=True,
            timeout=10,
        )
        output = result.stdout + result.stderr
        return "configurada" if "Volante Telemetria" in output and "enable" in output.lower() else "no encontrada"
    except Exception as exc:  # pragma: no cover
        return f"no se pudo consultar: {exc}"


def check_vigem() -> str:
    if sys.platform != "win32":
        return "no aplica"
    candidates = [
        r"system32\drivers\ViGEmBus.sys",
        r"SysWOW64\drivers\ViGEmBus.sys",
    ]
    windir = Path(os.environ.get("WINDIR", r"C:\Windows"))
    for candidate in candidates:
        if (windir / candidate).exists():
            return "instalado"
    return "no detectado"


def report() -> dict:
    config = Config()
    return {
        "version": __version__,
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "data_dir": str(app_data_dir()),
        "config": config.public(),
        "modules": check_modules(),
        "ips": local_ipv4_addresses(),
        "ports_available": check_ports(),
        "firewall": check_firewall(),
        "vigembus": check_vigem(),
        "web_present": (ROOT / "web" / "index.html").exists(),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help=" Salida en JSON")
    args = parser.parse_args()
    data = report()

    if args.json:
        print(json.dumps(data, indent=2, ensure_ascii=False))
        return 0

    print(f"Volante Telemetría {data['version']}")
    print(f"Python: {data['python']} · {data['platform']}")
    print(f"Carpeta de datos: {data['data_dir']}")
    print(f"Web: {'OK' if data['web_present'] else 'FALTA'}")
    print("\nMódulos:")
    for name, ok in data["modules"].items():
        print(f"  {'OK ' if ok else 'NO '} {name}")
    print("\nRed:")
    print(f"  IPs: {', '.join(data['ips']) or 'ninguna'}")
    print(f"  Puertos libres: {data['ports_available']}")
    print(f"  Firewall: {data['firewall']}")
    print(f"  ViGEmBus: {data['vigembus']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
