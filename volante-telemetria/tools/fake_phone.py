"""Simula el celular por WebSocket para probar el volante sin teléfono.

Uso:
    python tools/fake_phone.py --pattern sweep
    python tools/fake_phone.py --pattern circle --seconds 20
    python tools/fake_phone.py --url ws://127.0.0.1:8766/ws/control
"""

from __future__ import annotations

import argparse
import asyncio
import json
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
    if pattern == "center":
        steer, throttle, brake = 0.0, 0.0, 0.0
    elif pattern == "left":
        steer, throttle, brake = -1.0, 0.0, 0.0
    elif pattern == "right":
        steer, throttle, brake = 1.0, 0.0, 0.0
    elif pattern == "throttle":
        steer, throttle, brake = 0.0, 1.0, 0.0
    elif pattern == "brake":
        steer, throttle, brake = 0.0, 0.0, 1.0
    elif pattern == "sweep":
        steer = math.sin(elapsed * 1.2)
        throttle = max(0.0, math.sin(elapsed * 0.7))
        brake = 0.0
    elif pattern == "circle":
        steer = math.sin(elapsed * 1.5)
        throttle = (math.cos(elapsed * 1.5) + 1) / 2
        brake = 0.0
    else:
        raise ValueError(f"Patrón desconocido: {pattern}")

    return {
        "t": "control",
        "seq": int(elapsed * 60),
        "ts": time.time(),
        "steer": round(steer, 4),
        "throttle": round(throttle, 4),
        "brake": round(brake, 4),
        "buttons": {
            "a": False,
            "drs": elapsed % 6 < 0.15,
            "shift_up": elapsed % 4 < 0.12,
        },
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
                        print(
                            f"steer={payload['steer']:+.3f} "
                            f"gas={payload['throttle']:.3f} freno={payload['brake']:.3f}",
                            flush=True,
                        )
                    await asyncio.sleep(1 / args.hz)
                await ws.send_json(sample("center", elapsed))
        except aiohttp.ClientError as exc:
            print(f"No se pudo conectar: {exc}", file=sys.stderr)
            return 1
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--url", default="ws://127.0.0.1:8766/ws/control", help="URL del WebSocket de control"
    )
    parser.add_argument(
        "--pattern",
        default="sweep",
        choices=["center", "left", "right", "throttle", "brake", "sweep", "circle"],
    )
    parser.add_argument("--seconds", type=float, default=0, help="Duración; 0 = infinito")
    parser.add_argument("--hz", type=float, default=60, help="Paquetes por segundo")
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()
    try:
        return asyncio.run(run(args))
    except KeyboardInterrupt:
        print("\nCortado.")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
