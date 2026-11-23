"""Zeichnet das App-Symbol von Anlab (a + Filmstreifen in Cognac auf Nachtblau) als .icns.

Aufruf aus dem Projektordner (braucht Pillow, z. B. aus tools/labor-venv):
    tools/labor-venv/bin/python scripts/anlab/design/icon.py
Schreibt scripts/anlab/design/Anlab.icns. Geometrie wie logo.py (anlab-mark.svg).
"""
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
BG = (19, 26, 34)          # #131a22
ACCENT = (185, 115, 63)    # #b9733f Cognac
HOLES = [-8, -3.2, 1.6, 6.4, 11.2, 16, 20.8]


def draw(size: int) -> Image.Image:
    ss = 4                                   # Überabtastung für glatte Kanten
    S = size * ss
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # macOS-Symbol: abgerundetes Quadrat mit Rand (824 von 1024)
    m = S * 100 / 1024
    d.rounded_rectangle([m, m, S - m, S - m], radius=S * 185 / 1024, fill=BG)
    # Zeichen (Logo-Einheiten): x 0 … 36,5, y -10,5 … 24 → mittig, 46 % der Kachelhöhe
    u = S * 0.46 / 34.5
    ox = S / 2 - 18.25 * u
    oy = S / 2 - 6.75 * u
    P = lambda x, y: (ox + x * u, oy + y * u)
    w = 5 * u
    # a: Bogen (Kreis, Mittellinie r 7,5) + Stamm mit runden Enden
    cx, cy, r = P(10, 14)[0], P(10, 14)[1], 7.5 * u
    d.ellipse([cx - r - w / 2, cy - r - w / 2, cx + r + w / 2, cy + r + w / 2], fill=ACCENT)
    d.ellipse([cx - r + w / 2, cy - r + w / 2, cx + r - w / 2, cy + r - w / 2], fill=BG)
    x0, (_, y1), (_, y2) = P(17.5, 0)[0], P(0, 6.5), P(0, 21.5)
    d.rectangle([x0 - w / 2, y1, x0 + w / 2, y2], fill=ACCENT)
    for y in (y1, y2):
        d.ellipse([x0 - w / 2, y - w / 2, x0 + w / 2, y + w / 2], fill=ACCENT)
    # Filmstreifen mit ausgestanzter Perforation
    sx, sy = P(27.5, -10.5)
    d.rounded_rectangle([sx, sy, sx + 9 * u, sy + 34.5 * u], radius=1.6 * u, fill=ACCENT)
    for y in HOLES:
        for dx in (1.1, 6):
            hx, hy = P(27.5 + dx, y)
            d.rounded_rectangle([hx, hy, hx + 1.9 * u, hy + 2.4 * u], radius=0.5 * u, fill=BG)
    return im.resize((size, size), Image.LANCZOS)


def main():
    with tempfile.TemporaryDirectory() as tmp:
        iconset = Path(tmp) / "Anlab.iconset"
        iconset.mkdir()
        for px in (16, 32, 128, 256, 512):
            draw(px).save(iconset / f"icon_{px}x{px}.png")
            draw(px * 2).save(iconset / f"icon_{px}x{px}@2x.png")
        draw(1024).save(HERE / "anlab-icon-1024.png")
        subprocess.run(["iconutil", "-c", "icns", str(iconset), "-o", str(HERE / "Anlab.icns")], check=True)
    print("ok:", HERE / "Anlab.icns")


if __name__ == "__main__":
    main()
