"""Import von RAWs anderer Kameras (z. B. Alpha 7C): Quellen finden, Bilder
mit Vorschau auflisten. Den Film wählt man beim Import frei.

Liegt ein Ordner in iCloud Drive, sind manche Dateien nur Platzhalter ohne Inhalt.
Liest man sie, lädt macOS sie erst herunter und lässt das Programm so lange warten.
Deshalb bleiben sie beim Auflisten ungelesen, geladen wird erst auf Wunsch (laden_starten)."""

from __future__ import annotations

import hashlib
import io
import json
import math
import subprocess
import threading
import time
from pathlib import Path

from .metadata import is_raw, read_exif, summary
from . import marke

CACHE = marke.CACHES / "thumbs"
SETTINGS = marke.SUPPORT / "settings.json"
_exif_cache: dict[str, dict] = {}
SF_DATALESS = 0x40000000          # macOS: Datei liegt nur in der Cloud (Inhalt noch nicht auf dem Mac)
LADE_THREADS = 3

_laden_lock = threading.Lock()
_laden_warten: list[str] = []
_laden_jetzt: set[str] = set()
_laden_aktiv = 0
_laden_gesamt = 0
_laden_fertig: list[dict] = []
_laden_fehler: dict[str, str] = {}


def _settings() -> dict:
    try:
        return json.loads(SETTINGS.read_text("utf-8"))
    except (OSError, ValueError):
        return {}


def _save_settings(d: dict) -> None:
    SETTINGS.parent.mkdir(parents=True, exist_ok=True)
    SETTINGS.write_text(json.dumps(d, ensure_ascii=False, indent=2), "utf-8")


def sources() -> list[dict]:
    out = []
    vols = Path("/Volumes")
    if vols.exists():
        for v in sorted(vols.iterdir()):
            if (v / "DCIM").is_dir():
                out.append({"path": str(v / "DCIM"), "name": v.name, "kind": "karte",
                            "filmkamera": (v / "FILMCAM").is_dir()})
    for f in _settings().get("folders", []):
        if Path(f).is_dir():
            out.append({"path": f, "name": Path(f).name, "kind": "ordner", "filmkamera": False})
    return out


def choose_folder() -> str | None:
    """Ordner-Auswahl des Mac (Finder-Dialog)."""
    # Der Dialog wählt Ordner, Bilder darin erscheinen nur grau. Deshalb sagt der Text, wie es geht.
    prompt = ("Choose the folder with your RAW files: open it, then click the blue button." if marke.SPRACHE == "en"
              else "Ordner mit RAW-Bildern wählen: Ordner öffnen, dann den blauen Knopf klicken.")
    r = subprocess.run(["osascript", "-e", f'POSIX path of (choose folder with prompt "{prompt}")'],
                       capture_output=True, text=True)
    path = r.stdout.strip()
    if r.returncode != 0 or not path:
        return None
    s = _settings()
    folders = [f for f in s.get("folders", []) if f != path]
    s["folders"] = [path] + folders[:7]
    _save_settings(s)
    return path


def _meta(p: Path) -> dict:
    st = p.stat()
    k = f"{p}|{st.st_size}|{int(st.st_mtime)}"
    if k not in _exif_cache:
        _exif_cache[k] = read_exif(p)
    return _exif_cache[k]


def in_cloud(p: Path) -> bool:
    """Liegt der Inhalt nur in der Cloud? Fragt nur den Dateieintrag, lädt also nichts."""
    try:
        return bool(getattr(p.stat(), "st_flags", 0) & SF_DATALESS)
    except OSError:
        return False


def aufnahmezeit(p: Path) -> str:
    """„YYYY-MM-DD HH:MM:SS“, ohne etwas zu laden: bei Cloud-Dateien die Änderungszeit der Datei."""
    if in_cloud(p):
        return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(p.stat().st_mtime))
    return (_meta(p).get("date") or "").replace(":", "-", 2)


def lichtwert(m: dict) -> float | None:
    """Lichtwert der Szene (EV bei ISO 100) aus Blende, Zeit, ISO und Belichtungskorrektur.
    Sonne etwa 15, bewölkt etwa 12, Innenraum etwa 6, Nacht unter 4. Mit Blitz oder ohne
    vollständige Angaben gibt es keinen Wert, denn dann sagt die Belichtung nichts über das Licht."""
    n, t, iso = m.get("fnumber"), m.get("exposure_s"), m.get("iso")
    if not (n and t and iso) or m.get("flash"):
        return None
    try:
        ev = math.log2(n * n / t) - math.log2(iso / 100) + (m.get("bias_ev") or 0.0)
    except (ValueError, ZeroDivisionError):
        return None
    return round(ev, 1)


def volume_of(path: str) -> Path | None:
    """Das Laufwerk unter /Volumes, auf dem `path` liegt (z. B. /Volumes/KARTE/DCIM → /Volumes/KARTE).
    None für alles andere, auch für die Festplatte des Mac."""
    p = Path(path).resolve()
    if len(p.parts) < 3 or p.parts[:2] != ("/", "Volumes"):
        return None
    return Path("/Volumes", p.parts[2])


def _eintrag(p: Path, already: set[str]) -> dict:
    cloud = in_cloud(p)
    m = {} if cloud else _meta(p)
    return {"path": str(p), "name": p.name, "date": aufnahmezeit(p), "camera": m.get("camera") or "",
            "summary": summary(m), "thumb": "" if cloud else "/thumb?path=" + _q(str(p)), "cloud": cloud,
            "ev": lichtwert(m), "developed": f"{p}|{p.stat().st_size}" in already}


def scan(root: str, already: set[str]) -> dict:
    base = Path(root)
    files = [p for p in base.rglob("*") if p.is_file() and is_raw(p)] if base.is_dir() else []
    items = [_eintrag(p, already) for p in files]
    items.sort(key=lambda i: (i["date"], i["name"]))
    days: dict[str, list] = {}
    for it in items:
        days.setdefault(it["date"][:10] or "ohne Datum", []).append(it)
    return {"root": root, "count": len(items), "days": [{"day": d, "items": v} for d, v in days.items()]}


def herunterladen(p: Path) -> None:
    """Holt eine Cloud-Datei auf den Mac: Der erste Lesezugriff wartet, bis sie ganz da ist."""
    with open(p, "rb") as f:
        f.read(1)


def _lade_arbeiter(already: set[str]) -> None:
    global _laden_aktiv
    while True:
        with _laden_lock:
            if not _laden_warten:
                _laden_aktiv -= 1
                return
            pfad = _laden_warten.pop(0)
            _laden_jetzt.add(pfad)
        try:
            p = Path(pfad)
            herunterladen(p)
            eintrag = _eintrag(p, already)
            with _laden_lock:
                _laden_fertig.append(eintrag)
        except Exception as e:  # noqa: BLE001 - ein Bild darf das Laden der anderen nicht beenden
            with _laden_lock:
                _laden_fehler[pfad] = getattr(e, "strerror", None) or str(e)
        finally:
            with _laden_lock:
                _laden_jetzt.discard(pfad)


def laden_starten(pfade: list[str], already: set[str]) -> dict:
    """Lädt Cloud-Dateien im Hintergrund, wenige zugleich. Bereits Vorgemerktes zählt nicht doppelt."""
    global _laden_aktiv, _laden_gesamt
    neu = [x for x in pfade if is_raw(Path(x)) and in_cloud(Path(x))]
    with _laden_lock:
        if not _laden_aktiv and not _laden_warten:      # voriger Durchgang ist fertig: Zähler neu
            _laden_gesamt = 0
            _laden_fertig.clear()
            _laden_fehler.clear()
        neu = [x for x in neu if x not in _laden_warten and x not in _laden_jetzt]
        _laden_warten.extend(neu)
        _laden_gesamt += len(neu)
        starten = min(LADE_THREADS - _laden_aktiv, len(_laden_warten))
        _laden_aktiv += max(starten, 0)
    for _ in range(max(starten, 0)):
        threading.Thread(target=_lade_arbeiter, args=(already,), daemon=True, name="Cloud laden").start()
    return laden_stand()


def laden_stoppen() -> dict:
    """Noch nicht begonnene Dateien bleiben in der Cloud; was gerade lädt, läuft zu Ende."""
    global _laden_gesamt
    with _laden_lock:
        _laden_gesamt -= len(_laden_warten)
        _laden_warten.clear()
    return laden_stand()


def laden_stand() -> dict:
    with _laden_lock:
        return {"gesamt": _laden_gesamt, "laeuft": bool(_laden_aktiv or _laden_warten),
                "offen": _laden_warten + sorted(_laden_jetzt),
                "fertig": list(_laden_fertig), "fehler": dict(_laden_fehler)}


def _q(s: str) -> str:
    from urllib.parse import quote
    return quote(s, safe="")


def thumbnail(path: str) -> bytes:
    """Eingebettete Vorschau des RAWs (schnell), auf 420 px, richtig gedreht."""
    from PIL import Image, ImageOps

    p = Path(path)
    if not is_raw(p) or not p.exists() or in_cloud(p):      # eine Vorschau darf keinen Download auslösen
        raise FileNotFoundError(path)
    st = p.stat()
    key = hashlib.sha1(f"{p}|{st.st_size}|{int(st.st_mtime)}".encode()).hexdigest()[:24]
    f = CACHE / f"{key}.jpg"
    if f.exists():
        return f.read_bytes()
    import rawpy
    with rawpy.imread(str(p)) as raw:
        flip = raw.sizes.flip
        th = raw.extract_thumb()
    if th.format == rawpy.ThumbFormat.JPEG:
        im = Image.open(io.BytesIO(th.data))
        im = ImageOps.exif_transpose(im)
    else:
        im = Image.fromarray(th.data)
    # Sony-Vorschauen sind oft ungedreht: Drehung des RAWs anwenden
    if flip in (5, 6) and im.width > im.height:
        im = im.transpose(Image.ROTATE_270 if flip == 6 else Image.ROTATE_90)
    im = im.convert("RGB")
    im.thumbnail((420, 420), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=82)
    CACHE.mkdir(parents=True, exist_ok=True)
    f.write_bytes(buf.getvalue())
    return buf.getvalue()
