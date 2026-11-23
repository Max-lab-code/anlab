"""Auswahl weitergeben: in die Fotos-App (eigenes Album) oder in einen Ordner.

Exportierte Kopien bekommen die Sternebewertung als XMP-Rating, so dass
Lightroom, Bridge oder Capture One sie lesen. Die Fotos-App liest keine
Sterne; dort landet die Auswahl in einem Album, 5-Sterne-Bilder werden
zusätzlich als Favorit markiert.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from . import marke
from .library import ARCHIVE

EXPORT_DIR = ARCHIVE / marke.AUSWAHL


def _write_rating(path: Path, rating: int) -> None:
    if rating <= 0:
        return
    try:
        import exiv2
        img = exiv2.ImageFactory.open(str(path))
        img.readMetadata()
        xmp = img.xmpData()
        xmp["Xmp.xmp.Rating"] = str(int(rating))
        img.setXmpData(xmp)
        img.writeMetadata()
    except Exception:  # noqa: BLE001 - Bewertung ist ein Extra, Export geht trotzdem
        pass


def to_folder(roll_title: str, items: list[tuple[Path, int]]) -> Path:
    """items: (Abzug, Sterne). Kopien nach ~/Pictures/Filmlabor/Auswahl/<Film>/."""
    from .card import safe_folder_name

    dest = EXPORT_DIR / safe_folder_name(roll_title)
    dest.mkdir(parents=True, exist_ok=True)
    for src, rating in items:
        dst = dest / src.name
        shutil.copy2(src, dst)
        _write_rating(dst, rating)
    return dest


def _as(s: str) -> str:
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def to_photos(album: str, items: list[tuple[Path, int]]) -> str:
    """Import in die Fotos-App, Album wird angelegt bzw. ergänzt.
    Beim ersten Mal fragt macOS, ob das Filmlabor die Fotos-App steuern darf."""
    if not items:
        raise ValueError("Keine Bilder ausgewählt.")
    files = ", ".join(f"POSIX file {_as(str(p))}" for p, _ in items)
    favs = [p.name for p, r in items if r >= 5]
    script = f'''
tell application "Photos"
    activate
    if not (exists album {_as(album)}) then make new album named {_as(album)}
    set imported to import {{{files}}} into album {_as(album)} skip check duplicates false
    repeat with m in imported
        if {{{", ".join(_as(f) for f in favs)}}} contains (filename of m) then set favorite of m to true
    end repeat
    return count of imported
end tell'''
    r = subprocess.run(["osascript", "-e", script], capture_output=True, text=True, timeout=600)
    if r.returncode != 0:
        msg = r.stderr.strip()
        if "-1743" in msg or "not allowed" in msg.lower():
            raise RuntimeError("macOS hat den Zugriff auf die Fotos-App nicht erlaubt. "
                               "Systemeinstellungen → Datenschutz & Sicherheit → Automation: " + marke.NAME + "/Terminal → Fotos erlauben.")
        raise RuntimeError(msg or "Import in Fotos fehlgeschlagen.")
    return r.stdout.strip()
