"""Ejecuta los tests de la matemática del giroscopio (Node) desde pytest."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.skipif(shutil.which("node") is None, reason="Node.js no disponible")
def test_gyro_math_js() -> None:
    result = subprocess.run(
        ["node", str(ROOT / "tests" / "gyro_math.test.js")],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "gyro_math: OK" in result.stdout
