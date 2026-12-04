"""Lee el mando Xbox virtual con XInput para verificar la salida de la app.

Uso:
    python tools/read_xinput.py
    python tools/read_xinput.py --index 1 --seconds 10
"""

from __future__ import annotations

import argparse
import ctypes
import sys
import time
from ctypes import wintypes

# XInput usa un bitmask, no índices secuenciales (XINPUT_GAMEPAD_*).
BUTTONS = [
    ("DPadUp", 0x0001),
    ("DPadDown", 0x0002),
    ("DPadLeft", 0x0004),
    ("DPadRight", 0x0008),
    ("Start", 0x0010),
    ("Back", 0x0020),
    ("L3", 0x0040),
    ("R3", 0x0080),
    ("LB", 0x0100),
    ("RB", 0x0200),
    ("A", 0x1000),
    ("B", 0x2000),
    ("X", 0x4000),
    ("Y", 0x8000),
]


class XINPUT_GAMEPAD(ctypes.Structure):
    _fields_ = [
        ("wButtons", wintypes.WORD),
        ("bLeftTrigger", ctypes.c_ubyte),
        ("bRightTrigger", ctypes.c_ubyte),
        ("sThumbLX", ctypes.c_short),
        ("sThumbLY", ctypes.c_short),
        ("sThumbRX", ctypes.c_short),
        ("sThumbRY", ctypes.c_short),
    ]


class XINPUT_STATE(ctypes.Structure):
    _fields_ = [
        ("dwPacketNumber", wintypes.DWORD),
        ("Gamepad", XINPUT_GAMEPAD),
    ]


def load_xinput():
    if sys.platform != "win32":
        raise RuntimeError("XInput solo está disponible en Windows")
    for name in ("xinput1_4.dll", "xinput9_1_0.dll", "xinput1_3.dll"):
        try:
            return ctypes.WinDLL(name)
        except OSError:
            continue
    raise RuntimeError("No se encontró ninguna DLL de XInput")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--index", type=int, default=0, help="Índice del mando (0-3)")
    parser.add_argument("--seconds", type=float, default=0, help="Duración; 0 = infinito")
    parser.add_argument("--hz", type=float, default=30)
    args = parser.parse_args()

    try:
        xinput = load_xinput()
    except RuntimeError as exc:
        print(exc, file=sys.stderr)
        return 2

    xinput.XInputGetState.argtypes = [wintypes.DWORD, ctypes.POINTER(XINPUT_STATE)]
    xinput.XInputGetState.restype = wintypes.DWORD

    print(f"Leyendo mando {args.index}. Mové el volante en la página /test.")
    print("Ctrl+C para salir.\n")
    started = time.monotonic()
    connected_once = False

    try:
        while True:
            state = XINPUT_STATE()
            result = xinput.XInputGetState(args.index, ctypes.byref(state))
            if result != 0:
                if not connected_once:
                    print(f"Sin mando en el índice {args.index} (código {result}).")
                time.sleep(0.5)
                if args.seconds and time.monotonic() - started >= args.seconds:
                    break
                continue
            connected_once = True
            pad = state.Gamepad
            pressed = [name for name, mask in BUTTONS if pad.wButtons & mask]
            steer = pad.sThumbLX / 32767.0
            brake = pad.bLeftTrigger / 255.0
            throttle = pad.bRightTrigger / 255.0
            print(
                f"\rX={steer:+.3f}  gas={throttle:.3f}  freno={brake:.3f}  "
                f"botones={','.join(pressed) or '-'}   ",
                end="",
                flush=True,
            )
            if args.seconds and time.monotonic() - started >= args.seconds:
                print()
                break
            time.sleep(1 / args.hz)
    except KeyboardInterrupt:
        print("\nCortado.")
    if not connected_once:
        print("No apareció ningún mando. Revisá que ViGEmBus esté instalado y la app abierta.")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
