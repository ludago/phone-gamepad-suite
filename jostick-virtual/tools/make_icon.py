"""Genera el icono de la app (assets/icon.ico)."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "assets" / "icon.ico"

SIZE = 256
image = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
draw = ImageDraw.Draw(image)

draw.ellipse((8, 8, 248, 248), fill=(11, 11, 13, 255))
draw.ellipse((20, 20, 236, 236), outline=(61, 220, 132, 255), width=12)

# Jostick estilizado: aros, rayos y centro.
draw.ellipse((48, 48, 208, 208), outline=(61, 220, 132, 255), width=10)
draw.line((128, 52, 128, 132), fill=(61, 220, 132, 255), width=12)
draw.line((52, 128, 132, 128), fill=(61, 220, 132, 255), width=12)
draw.line((128, 128, 204, 168), fill=(61, 220, 132, 255), width=12)
draw.line((128, 128, 204, 88), fill=(61, 220, 132, 255), width=12)
draw.ellipse((108, 108, 148, 148), fill=(61, 220, 132, 255))

OUTPUT.parent.mkdir(parents=True, exist_ok=True)
image.save(OUTPUT, sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
print(f"Icono generado: {OUTPUT}")

