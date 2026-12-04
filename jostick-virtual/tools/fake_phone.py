"""Simula el celular por WebSocket para probar el joystick sin teléfono.

Uso:
    python tools/fake_phone.py --pattern sweep
    python tools/fake_phone.py --pattern circle --seconds 20
"""

from __future__ import annotations

import argparse
import asyncio
import math
import sys
import time
from typing import Any

try:
    import aiohttp
except ImportError:  # pragma: no cover
    print("Necesitás aiohttp: .venv\\Scripts\\python.exe -m pip install aiohttp")
    raise SystemExit(2)


def sample(pattern: str, elapsed: float) -> dict[str, Any]:
    lx = ly = rx = ry = lt = rt = 0.0
    buttons: list[str] = []
    if pattern == "center":
        pass
    elif pattern == "sweep":
        lx = math.sin(elapsed * 1.2)
        ly = math.cos(elapsed * 0.9) * 0.6
        rx = math.sin(elapsed * 0.7)
        ry = math.cos(elapsed * 1.1) * 0.5
        rt = max(0.0, math.sin(elapsed * 0.8))
        lt = max(0.0, -math.sin(elapsed * 0.8))
    elif pattern == "circle":
        lx = math.sin(elapsed * 1.5)
        ly = math.cos(elapsed * 1.5)
        rx = math.cos(elapsed * 1.2)
        ry = math.sin(elapsed * 1.2)
    elif pattern == "buttons":
        cycle = int(elapsed) % 4
        buttons = [["a"], ["b"], ["x"], ["y"]][cycle]
    else:
        raise ValueError(f"Patrón desconocido: {pattern}")
    return {
        "t": "control",
        "seq": int(elapsed * 60),
        "ts": time.time(),
        "lx": round(lx, 4), "ly": round(ly, 4),
        "rx": round(rx, 4), "ry": round(ry, 4),
        "lt": round(lt, 4), "rt": round(rt, 4),
        "buttons": buttons,
    }


async def run(args: argparse.Namespace) -> int:
    url = args.url
    started = time.monotonic()
    async with aiohttp.ClientSession() as session:
        try:
            async with session.ws_connect(url, heartbeat=10) as ws:
                hello = await ws.receive_json()
                print(f"Conectado a {url}")
                print("Servidor:", hello.get("version"), "backend:", hello.get("config", {}).get("controller", {}).get("backend"))
                while True:
                    elapsed = time.monotonic() - started
                    if args.seconds and elapsed >= args.seconds:
                        break
                    payload = sample(args.pattern, elapsed)
                    await ws.send_json(payload)
                    if args.verbose:
                        print(f"lx={payload['lx']:+.2f} ly={payload['ly']:+.2f} rx={payload['rx']:+.2f} ry={payload['ry']:+.2f}", flush=True)
                    await asyncio.sleep(1 / args.hz)
                await ws.send_json(sample("center", elapsed))
        except aiohttp.ClientError as exc:
            print(f"No se pudo conectar: {exc}", file=sys.stderr)
            return 1
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="ws://127.0.0.1:8776/ws/control")
    parser.add_argument("--pattern", default="sweep", choices=["center", "sweep", "circle", "buttons"])
    parser.add_argument("--seconds", type=float, default=0)
    parser.add_argument("--hz", type=float, default=60)
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()
    try:
        return asyncio.run(run(args))
    except KeyboardInterrupt:
        print("\nCortado.")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
