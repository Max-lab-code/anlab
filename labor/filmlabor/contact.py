"""Kontaktabzug: alle Bilder eines Films als Negativstreifen auf einem Blatt."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .card import REPO
from . import marke

FONT_BOLD = REPO / "app" / "src" / "main" / "assets" / "fonts" / "BarlowCondensed-Bold.ttf"
FONT_MED = REPO / "app" / "src" / "main" / "assets" / "fonts" / "BarlowCondensed-Medium.ttf"

PER_STRIP = 6
THUMB_W = 420           # Bildfeld im Streifen (3:2)
THUMB_H = 280
BORDER = 56             # Filmrand oben/unten (Perforation + Randbeschriftung)
GAP = 14                # Steg zwischen zwei Bildern
PAPER = (244, 241, 234)
FILM = (24, 20, 16)
EDGE_TEXT = (226, 150, 58)


def _font(path: Path, size: int):
    try:
        return ImageFont.truetype(str(path), size)
    except OSError:
        return ImageFont.load_default()


def make_contact_sheet(title: str, film_name: str, frames: list[dict], folder: Path, out: Path) -> Path:
    """frames: [{"number": 1, "print": "Abzuege/Bild_01.jpg", "time": ...}, ...]"""
    strips = max(1, (len(frames) + PER_STRIP - 1) // PER_STRIP)
    strip_w = PER_STRIP * THUMB_W + (PER_STRIP + 1) * GAP
    strip_h = THUMB_H + 2 * BORDER
    margin = 90
    header = 150
    W = strip_w + 2 * margin
    H = header + strips * strip_h + (strips - 1) * 40 + margin
    sheet = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(sheet)

    d.text((margin, 50), title.upper(), font=_font(FONT_BOLD, 54), fill=(40, 34, 28))
    date = (frames[0].get("time") or "")[:10] if frames else ""
    d.text((margin, 108), (f"{len(frames)} Bilder  ·  {date}  ·  entwickelt im {marke.NAME}" if marke.SPRACHE == "de"
            else f"{len(frames)} frames  ·  {date}  ·  developed at {marke.NAME}"),
           font=_font(FONT_MED, 28), fill=(120, 110, 98))

    edge_font = _font(FONT_BOLD, 22)
    # Randbeschriftung: ganze Wörter, so viele ins Bildfeld passen
    words = film_name.upper().split()
    edge_name = words[0]
    for w in words[1:]:
        if d.textlength(edge_name + " " + w, font=edge_font) > THUMB_W - 40:
            break
        edge_name += " " + w
    for s in range(strips):
        x0 = margin
        y0 = header + s * (strip_h + 40)
        d.rectangle([x0, y0, x0 + strip_w, y0 + strip_h], fill=FILM)
        for px in range(x0 + 18, x0 + strip_w - 30, 46):          # Perforation
            for py in (y0 + 12, y0 + strip_h - 32):
                d.rounded_rectangle([px, py, px + 26, py + 20], radius=4, fill=PAPER)
        for i in range(PER_STRIP):
            idx = s * PER_STRIP + i
            if idx >= len(frames):
                break
            fr = frames[idx]
            fx = x0 + GAP + i * (THUMB_W + GAP)
            fy = y0 + BORDER
            img_path = folder / fr["print"]
            if img_path.exists():
                with Image.open(img_path) as im:
                    im = im.convert("RGB")
                    if im.height > im.width:
                        # Hochformat liegt auf dem Negativ quer im Streifen
                        im = im.transpose(Image.ROTATE_90)
                    im = im.resize((THUMB_W, THUMB_H), Image.LANCZOS) if abs(im.width / im.height - 1.5) < 0.05 \
                        else _fit(im)
                    sheet.paste(im, (fx + (THUMB_W - im.width) // 2, fy + (THUMB_H - im.height) // 2))
            nx, ny = fx + 6, y0 + strip_h - BORDER + 2
            d.text((nx, ny), str(fr["number"]), font=edge_font, fill=EDGE_TEXT)
            tx = nx + d.textlength(str(fr["number"]), font=edge_font) + 8
            d.polygon([(tx, ny + 8), (tx, ny + 22), (tx + 10, ny + 15)], fill=EDGE_TEXT)  # ▸ fehlt in der Schrift
            if i % 2 == 0:
                d.text((fx + THUMB_W - d.textlength(edge_name, font=edge_font) - 10, y0 + 34),
                       edge_name, font=edge_font, fill=EDGE_TEXT)

    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out, "JPEG", quality=90)
    return out


def _fit(im: Image.Image) -> Image.Image:
    im = im.copy()
    im.thumbnail((THUMB_W, THUMB_H), Image.LANCZOS)
    return im
