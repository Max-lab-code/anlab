"""Bibliothek und Entwicklungs-Warteschlange.

Ablage pro Film in ~/Pictures/Filmlabor/<Ordner>/
    Negative/        Original-RAWs (von der Karte kopiert)
    Abzuege/         entwickelte Bilder (Bild_01.jpg ...)
    Abzuege_vorher/  Abzüge vom Stand davor (nach dem Neu-Entwickeln, mit film.json und Kontaktabzug)
    .vorschau/       kleine und große Vorschaubilder für die Oberfläche
    Kontaktabzug.jpg
    film.json        was, wann, womit entwickelt (ändert sich danach nicht)
    auswahl.json     Sterne und Markierungen (ändert die Oberfläche)
    umschlag.json    Fotoumschlag: noch zu oder geöffnet, Ort und Notiz

Zwei Quellen:
- "rx100": Filme aus der Filmkamera-App (Karte mit FILMCAM/BILDER.TXT)
- "import": RAWs einer beliebigen Kamera (z. B. Alpha 7C), Film frei gewählt
- "iphone": Filme der iPhone-Filmkamera aus dem iCloud-Postfach (postfach.py)
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import threading
import time
import traceback
from dataclasses import dataclass, field
from pathlib import Path

from . import card as cardmod
from . import marke
from .films import stock_for

ARCHIVE = Path(os.environ.get("FILMLABOR_ARCHIVE", marke.BILDER))
LAB_VERSION = 2
CREDITS = "Farbfilme: spektrafilm by Andrea Volpato, https://github.com/andreavolpato/spektrafilm, CC BY-SA 4.0"
CREDITS_EIGEN = ("Eigene Filmsimulation des Filmlabors nach Datenblättern von Kodak und Fujifilm" if marke.SPRACHE == "de"
                 else f"{marke.NAME} film simulation based on Kodak and Fujifilm data sheets")
_lock = threading.RLock()
SETTINGS = ARCHIVE / ".einstellungen.json"
ENGINES = ("spektrafilm", "eigen")


def settings() -> dict:
    """Einstellungen des Labors. engine: welche Filmsimulation neue Entwicklungen nutzen."""
    s = {"engine": "spektrafilm"}
    s.update(_read_json(SETTINGS, {}))
    if s["engine"] not in ENGINES:
        s["engine"] = "spektrafilm"
    return s


def set_settings(**changes) -> dict:
    s = settings()
    if changes.get("engine") in ENGINES:
        s["engine"] = changes["engine"]
    ARCHIVE.mkdir(parents=True, exist_ok=True)
    _write_json(SETTINGS, s)
    return s


# ----- Lesen ------------------------------------------------------------------------

def _read_json(p: Path, default):
    try:
        return json.loads(p.read_text("utf-8"))
    except (OSError, ValueError):
        return default


def _write_json(p: Path, data) -> None:
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), "utf-8")
    os.replace(tmp, p)


def _normalize(meta: dict, folder: Path) -> dict:
    """Ältere film.json (Version 1) auf das aktuelle Format bringen."""
    meta = dict(meta)
    meta["id"] = folder.name
    meta.setdefault("source", "rx100")
    meta.setdefault("camera", "RX100 III")
    if "title" not in meta:
        nr = meta.get("roll_number")
        meta["title"] = f"Film {nr:02d} – {meta.get('film_name', '')}" if nr is not None else meta.get("film_name", "")
    frames = []
    for f in meta.get("frames", []):
        f = dict(f)
        f.setdefault("print", f"{marke.ABZUEGE}/{marke.BILD}_{int(f['number']):02d}.jpg")
        f.setdefault("meta", {})
        frames.append(f)
    meta["frames"] = frames
    return meta


def list_rolls() -> list[dict]:
    rolls = []
    if ARCHIVE.exists():
        for meta_file in ARCHIVE.glob("*/film.json"):
            folder = meta_file.parent
            meta = _read_json(meta_file, None)
            if not meta:
                continue
            meta = _normalize(meta, folder)
            sel = _read_json(folder / "auswahl.json", {})
            env = _read_json(folder / ENVELOPE, {})
            ratings = [sel.get(str(f["number"]), {}) for f in meta["frames"]]
            cover = None
            best = sorted(((r.get("rating", 0), r.get("flag", 0) == 1, -i) for i, r in enumerate(ratings)), reverse=True)
            if meta["frames"]:
                idx = -best[0][2] if best else 0
                cover = _preview_url(folder, meta["frames"][idx], "klein", _version(meta))
            rolls.append({
                "id": meta["id"], "title": meta["title"], "film_id": meta.get("film_id"),
                "film_name": meta.get("film_name"), "camera": meta.get("camera"), "source": meta["source"],
                "first_time": meta.get("first_time", ""), "developed_at": meta.get("developed_at", ""),
                "frames": len(meta["frames"]), "complete": meta.get("complete", False), "cover": cover,
                "frames_shot": len(meta["frames"]) + sum(len(e.get("frames", [])) for e in meta.get("geloescht", [])),
                "picked": sum(1 for r in ratings if r.get("flag") == 1),
                "rated": sum(1 for r in ratings if r.get("rating", 0) > 0),
                "rejected": sum(1 for r in ratings if r.get("flag") == -1),
                "key": meta.get("key"),
                "revision": meta.get("revision", 1),
                "sealed": env.get("opened") is False, "place": env.get("place", ""),
                "roll_number": meta.get("roll_number"),
            })
    rolls.sort(key=lambda r: (r["first_time"], r["developed_at"]), reverse=True)
    return rolls


def _version(meta: dict) -> str:
    return f"{meta.get('developed_at', '')}r{meta.get('revision', 1)}"


def _url(p: Path, version: str = "") -> str:
    from urllib.parse import quote
    # resolve(): /var ist auf dem Mac ein Verweis auf /private/var (z. B. Archiv im Temp-Ordner)
    url = "/archive/" + "/".join(quote(x) for x in p.resolve().relative_to(ARCHIVE.resolve()).parts)
    # Version anhängen: nach dem Neu-Entwickeln lädt der Browser die neuen Bilder
    return url + (f"?v={quote(version)}" if version else "")


def _preview_url(folder: Path, frame: dict, size: str, version: str = "") -> str:
    stem = Path(frame["print"]).stem
    p = folder / ".vorschau" / f"{stem}_{size}.jpg"
    return _url(p if p.exists() else folder / frame["print"], version)


def _backfill(folder: Path) -> None:
    """Ältere Filme: fehlende Vorschaubilder und Aufnahmedaten nachtragen."""
    from PIL import Image
    from .develop import PREVIEW_SIZES
    from .metadata import read_exif

    raw_meta = _read_json(folder / "film.json", {})
    meta = _normalize(raw_meta, folder)
    changed = False
    prev = folder / ".vorschau"
    for f, rf in zip(meta["frames"], raw_meta.get("frames", [])):
        src = folder / f["print"]
        stem = Path(f["print"]).stem
        if src.exists() and not (prev / f"{stem}_klein.jpg").exists():
            prev.mkdir(exist_ok=True)
            for name, size in PREVIEW_SIZES.items():
                with Image.open(src) as im:
                    im.draft("RGB", (size, size))   # JPEG verkleinert dekodieren: schnell
                    im = im.convert("RGB")
                    im.thumbnail((size, size), Image.LANCZOS)
                    im.save(prev / f"{stem}_{name}.jpg", "JPEG", quality=86)
        if not rf.get("meta"):
            raw = folder / rf["raw"] if rf.get("raw") else None
            if raw is None:
                # Version 1 kannte die Datei nicht: über die Aufnahmezeit nicht nötig, Nummer reicht nicht.
                raw = _guess_raw(folder, rf)
            if raw and raw.exists():
                rf["meta"] = read_exif(raw)
                rf["raw"] = f"Negative/{raw.name}"
                changed = True
    if changed:
        _write_json(folder / "film.json", raw_meta)


def _guess_raw(folder: Path, frame: dict) -> Path | None:
    """Version 1: Datei aus dem Bildprotokoll-Eintrag ("DCIM/100MSDCF/DSC00224")."""
    import re
    m = re.search(r"(\d+)$", frame.get("file", "") or "")
    if not m:
        return None
    num = int(m.group(1)) % 10000
    for p in (folder / marke.NEGATIVE).glob("*.ARW"):
        if re.fullmatch(rf"_?DSC0*{num:04d}", p.stem, re.IGNORECASE):
            return p
    return None


def roll_detail(roll_id: str) -> dict:
    folder = _roll_folder(roll_id)
    with _lock:
        _backfill(folder)
    meta = _normalize(_read_json(folder / "film.json", {}), folder)
    sel = _read_json(folder / "auswahl.json", {})
    for f in meta["frames"]:
        s = sel.get(str(f["number"]), {})
        f["rating"] = s.get("rating", 0)
        f["flag"] = s.get("flag", 0)
        v = _version(meta)
        f["orig_large"] = _preview_url(folder, f, "gross", v)
        f["orig_full"] = _url(folder / f["print"], v)
        crop = s.get("crop")
        cut = _crop_files(folder, f)
        if crop and cut["print"].exists():
            cv = v + "c" + "-".join(f"{c:.4f}" for c in crop)
            f["crop"] = crop
            f["thumb"] = _url(cut["klein"] if cut["klein"].exists() else cut["print"], cv)
            f["large"] = _url(cut["gross"] if cut["gross"].exists() else cut["print"], cv)
            f["full"] = _url(cut["print"], cv)
            f["export"] = str(cut["print"].relative_to(folder))
        else:
            f["crop"] = None
            f["thumb"] = _preview_url(folder, f, "klein", v)
            f["large"] = f["orig_large"]
            f["full"] = f["orig_full"]
            f["export"] = f["print"]
        f["exists"] = (folder / f["print"]).exists()
    meta["folder"] = str(folder)
    meta["envelope"] = _read_json(folder / ENVELOPE, {})
    meta["contact"] = _url(folder / marke.KONTAKTABZUG, _version(meta))
    meta.setdefault("revision", 1)
    return meta


def all_frames() -> dict:
    """Alle Bilder aller geöffneten Filme (verschlossene Umschläge bleiben zu), neueste zuerst.
    Jedes Bild trägt seinen Film (roll, roll_title, film_name)."""
    frames = []
    for r in list_rolls():
        if r["sealed"]:
            continue
        try:
            d = roll_detail(r["id"])
        except (ValueError, OSError):
            continue
        for f in d["frames"]:
            f.update(roll=r["id"], roll_title=d["title"], film_name=d.get("film_name", ""),
                     film_id=d.get("film_id"), camera=d.get("camera", ""))
            if not f.get("time"):
                f["time"] = (f.get("meta", {}).get("date") or d.get("first_time") or "").replace(":", "-", 2)
            frames.append(f)
    # neueste Tage zuerst, innerhalb eines Tages in Aufnahme-Reihenfolge
    frames.sort(key=lambda f: (str(f.get("time") or ""), f["roll"], f["number"]))
    frames.sort(key=lambda f: str(f.get("time") or "")[:10], reverse=True)
    return {"id": "__alle", "all": True, "title": "Alle Bilder", "frames": frames,
            "sealed": sum(1 for r in list_rolls() if r["sealed"])}


def _roll_folder(roll_id: str) -> Path:
    folder = (ARCHIVE / roll_id).resolve()
    if folder.parent != ARCHIVE.resolve() or not (folder / "film.json").exists():
        raise ValueError("Unbekannter Film")
    return folder


def set_selection(roll_id: str, number: int, rating: int | None = None, flag: int | None = None) -> dict:
    """Sterne (0–5) und Markierung (1 = ausgewählt, -1 = abgelehnt, 0 = keine)."""
    folder = _roll_folder(roll_id)
    with _lock:
        sel = _read_json(folder / "auswahl.json", {})
        cur = sel.get(str(number), {})
        if rating is not None:
            cur["rating"] = max(0, min(5, int(rating)))
        if flag is not None:
            cur["flag"] = max(-1, min(1, int(flag)))
        sel[str(number)] = cur
        _write_json(folder / "auswahl.json", sel)
    return cur


# ----- Zuschnitt ----------------------------------------------------------------------

CROP_DIR = marke.ZUSCHNITT


def _crop_files(folder: Path, frame: dict) -> dict:
    stem = Path(frame["print"]).stem
    return {"print": folder / CROP_DIR / f"{stem}.jpg",
            "klein": folder / ".vorschau" / f"{stem}_klein_z.jpg",
            "gross": folder / ".vorschau" / f"{stem}_gross_z.jpg"}


def _clean_crop(crop) -> list[float] | None:
    if not crop:
        return None
    x0, y0, x1, y1 = (min(1.0, max(0.0, float(c))) for c in crop)
    x0, x1 = sorted((x0, x1))
    y0, y1 = sorted((y0, y1))
    if x1 - x0 < 0.02 or y1 - y0 < 0.02:
        raise ValueError("Der Zuschnitt ist zu klein.")
    if x0 < 0.001 and y0 < 0.001 and x1 > 0.999 and y1 > 0.999:
        return None                          # ganzes Bild = kein Zuschnitt
    return [round(x0, 5), round(y0, 5), round(x1, 5), round(y1, 5)]


def _make_crop(folder: Path, frame: dict, crop: list[float] | None) -> None:
    """Zugeschnittenen Abzug und Vorschauen schreiben (oder entfernen). Der volle Abzug bleibt."""
    from PIL import Image
    from .develop import PREVIEW_SIZES

    files = _crop_files(folder, frame)
    if crop is None:
        for p in files.values():
            p.unlink(missing_ok=True)
        return
    src = folder / frame["print"]
    with Image.open(src) as im:
        exif = im.info.get("exif")
        w, h = im.size
        box = (round(crop[0] * w), round(crop[1] * h), round(crop[2] * w), round(crop[3] * h))
        cut = im.convert("RGB").crop(box)
    files["print"].parent.mkdir(exist_ok=True)
    tmp = files["print"].with_suffix(".tmp.jpg")
    cut.save(tmp, "JPEG", quality=95, subsampling=0, **({"exif": exif} if exif else {}))
    os.replace(tmp, files["print"])
    files["klein"].parent.mkdir(exist_ok=True)
    for name, size in PREVIEW_SIZES.items():
        p = cut.copy()
        p.thumbnail((size, size), Image.LANCZOS)
        p.save(files[name], "JPEG", quality=86)


def set_crop(roll_id: str, number: int, crop) -> dict:
    """Bild beschneiden: crop = [x0, y0, x1, y1] als Anteil des Bildes (0–1), None = ganzes Bild.
    Nicht zerstörend: der volle Abzug bleibt in Abzuege/, der Zuschnitt liegt in Zuschnitt/."""
    folder = _roll_folder(roll_id)
    crop = _clean_crop(crop)
    meta = _normalize(_read_json(folder / "film.json", {}), folder)
    frame = next((f for f in meta["frames"] if int(f["number"]) == int(number)), None)
    if frame is None:
        raise ValueError("Unbekanntes Bild")
    with _lock:
        _make_crop(folder, frame, crop)
        sel = _read_json(folder / "auswahl.json", {})
        cur = sel.get(str(number), {})
        if crop is None:
            cur.pop("crop", None)
        else:
            cur["crop"] = crop
        sel[str(number)] = cur
        _write_json(folder / "auswahl.json", sel)
    return next(f for f in roll_detail(roll_id)["frames"] if int(f["number"]) == int(number))


def _reapply_crops(folder: Path, frames: list[dict]) -> None:
    """Nach dem Neu-Entwickeln: Zuschnitte auf die neuen Abzüge anwenden."""
    sel = _read_json(folder / "auswahl.json", {})
    for f in frames:
        crop = sel.get(str(f["number"]), {}).get("crop")
        if crop:
            try:
                _make_crop(folder, f, crop)
            except OSError:
                pass


# ----- Löschen (Papierkorb des Labors) -------------------------------------------------------

TRASH = ".papierkorb"
TRASH_DAYS = 30


def delete_frames(items: list[tuple[str, int]]) -> dict:
    """Bilder löschen: Abzug, Zuschnitt, Vorschauen und Negativ wandern in den Papierkorb des
    Labors (ARCHIVE/.papierkorb). Rückgängig mit restore_frames(token). Nach 30 Tagen weg."""
    by_roll: dict[str, set[int]] = {}
    for roll_id, number in items:
        by_roll.setdefault(roll_id, set()).add(int(number))
    token = time.strftime("%Y%m%d-%H%M%S") + f"-{time.time_ns() % 1000000:06d}"
    count = 0
    with _lock:
        for roll_id, numbers in by_roll.items():
            folder = _roll_folder(roll_id)
            raw_meta = _read_json(folder / "film.json", {})
            keep, gone = [], []
            for f in raw_meta.get("frames", []):
                (gone if int(f["number"]) in numbers else keep).append(f)
            if not gone:
                continue
            dest = ARCHIVE / TRASH / token / folder.name
            moved = []
            for f in gone:
                nf = _normalize({"frames": [f]}, folder)["frames"][0]
                stem = Path(nf["print"]).stem
                paths = [folder / nf["print"], *_crop_files(folder, nf).values(),
                         *(folder / ".vorschau" / f"{stem}_{n}.jpg" for n in ("klein", "gross"))]
                if f.get("raw"):
                    raw = folder / f["raw"]
                    paths += [raw, raw.with_suffix(".JPG")]
                for p in paths:
                    if p.exists():
                        rel = p.relative_to(folder)
                        (dest / rel).parent.mkdir(parents=True, exist_ok=True)
                        shutil.move(str(p), dest / rel)
                        moved.append(str(rel))
            sel = _read_json(folder / "auswahl.json", {})
            raw_meta["frames"] = keep
            raw_meta.setdefault("geloescht", []).append({
                "token": token, "at": time.strftime("%Y-%m-%d %H:%M"), "frames": gone,
                "auswahl": {str(f["number"]): sel.pop(str(f["number"]), {}) for f in gone}, "files": moved})
            _write_json(folder / "auswahl.json", sel)
            _write_json(folder / "film.json", raw_meta)
            count += len(gone)
            _contact_later(folder)
    return {"token": token, "count": count}


GANZE = "ganze_filme.json"      # im Papierkorb eines Löschvorgangs: welche ganzen Filme darin liegen


def _busy_folder(name: str) -> bool:
    with _cv:
        return any(j.folder_name == name and j.state in ("wartet", "läuft") for j in _jobs)


def delete_rolls(roll_ids: list[str]) -> dict:
    """Ganze Filme löschen: Der Filmordner (Abzüge, Negative, Sterne, Umschlag) wandert als Ganzes
    in den Papierkorb des Labors. Rückgängig mit restore_frames(token), nach 30 Tagen weg.
    Karte und Originaldateien bleiben unberührt; der Film lässt sich also neu entwickeln."""
    folders = [_roll_folder(r) for r in dict.fromkeys(roll_ids)]
    if not folders:
        raise ValueError("Kein Film ausgewählt.")
    for f in folders:
        if _busy_folder(f.name):
            raise RuntimeError("Dieser Film wird gerade entwickelt. Lösche ihn, wenn er fertig ist.")
    token = time.strftime("%Y%m%d-%H%M%S") + f"-{time.time_ns() % 1000000:06d}"
    dest = ARCHIVE / TRASH / token
    gone = []
    with _lock:
        dest.mkdir(parents=True, exist_ok=True)
        for folder in folders:
            meta = _normalize(_read_json(folder / "film.json", {}), folder)
            shutil.move(str(folder), dest / folder.name)
            gone.append({"folder": folder.name, "title": meta["title"], "frames": len(meta["frames"]),
                         "film_name": meta.get("film_name", "")})
        _write_json(dest / GANZE, {"at": time.strftime("%Y-%m-%d %H:%M"), "rolls": gone})
    return {"token": token, "count": len(gone), "frames": sum(g["frames"] for g in gone)}


def _restore_rolls(token: str) -> int:
    """Ganze Filme eines Löschvorgangs zurückholen. Ist der Name inzwischen belegt (der Film wurde
    neu entwickelt), kommt der alte Stand unter „… (2)“ zurück."""
    src = ARCHIVE / TRASH / token
    info = _read_json(src / GANZE, {})
    count = 0
    with _lock:
        for r in info.get("rolls", []):
            if not (src / r["folder"]).is_dir():
                continue
            target, n = ARCHIVE / r["folder"], 2
            while target.exists():
                target, n = ARCHIVE / f"{r['folder']} ({n})", n + 1
            shutil.move(str(src / r["folder"]), target)
            count += r.get("frames", 0)
        shutil.rmtree(src, ignore_errors=True)
    return count


def restore_frames(token: str) -> int:
    """Gelöschte Bilder (oder ganze Filme) eines Löschvorgangs zurückholen."""
    if (ARCHIVE / TRASH / token / GANZE).exists():
        return _restore_rolls(token)
    count = 0
    with _lock:
        for meta_file in ARCHIVE.glob("*/film.json"):
            folder = meta_file.parent
            raw_meta = _read_json(meta_file, {})
            entries = [e for e in raw_meta.get("geloescht", []) if e.get("token") == token]
            if not entries:
                continue
            src = ARCHIVE / TRASH / token / folder.name
            sel = _read_json(folder / "auswahl.json", {})
            for e in entries:
                for rel in e.get("files", []):
                    if (src / rel).exists():
                        (folder / rel).parent.mkdir(parents=True, exist_ok=True)
                        shutil.move(str(src / rel), folder / rel)
                raw_meta["frames"] = sorted(raw_meta.get("frames", []) + e["frames"], key=lambda f: int(f["number"]))
                sel.update(e.get("auswahl", {}))
                count += len(e["frames"])
            raw_meta["geloescht"] = [e for e in raw_meta.get("geloescht", []) if e.get("token") != token]
            _write_json(folder / "auswahl.json", sel)
            _write_json(meta_file, raw_meta)
            shutil.rmtree(src, ignore_errors=True)
            _contact_later(folder)
        shutil.rmtree(ARCHIVE / TRASH / token, ignore_errors=True) if count else None
    return count


def trash_info() -> dict:
    n, size, rolls = 0, 0, []
    for meta_file in ARCHIVE.glob("*/film.json") if ARCHIVE.exists() else []:
        n += sum(len(e.get("frames", [])) for e in _read_json(meta_file, {}).get("geloescht", []))
    t = ARCHIVE / TRASH
    if t.exists():
        size = sum(p.stat().st_size for p in t.rglob("*") if p.is_file())
        for g in sorted(t.glob("*/" + GANZE), reverse=True):
            info = _read_json(g, {})
            for r in info.get("rolls", []):
                rolls.append({**r, "token": g.parent.name, "at": info.get("at", "")})
                n += r.get("frames", 0)
    return {"frames": n, "mb": round(size / 1e6), "rolls": rolls}


def empty_trash(older_than_days: float = 0) -> int:
    """Papierkorb leeren (endgültig). older_than_days > 0: nur ältere Löschvorgänge."""
    limit = time.time() - older_than_days * 86400
    gone = 0
    with _lock:
        for meta_file in ARCHIVE.glob("*/film.json") if ARCHIVE.exists() else []:
            raw_meta = _read_json(meta_file, {})
            entries = raw_meta.get("geloescht", [])
            keep = []
            for e in entries:
                try:
                    t = time.mktime(time.strptime(e.get("at", ""), "%Y-%m-%d %H:%M"))
                except ValueError:
                    t = 0
                if older_than_days and t > limit:
                    keep.append(e)
                else:
                    shutil.rmtree(ARCHIVE / TRASH / e.get("token", "-") / meta_file.parent.name, ignore_errors=True)
                    gone += len(e.get("frames", []))
            if len(keep) != len(entries):
                raw_meta["geloescht"] = keep
                _write_json(meta_file, raw_meta)
        t = ARCHIVE / TRASH
        # ganze Filme: samt der Bilder, die vorher schon einzeln aus ihnen gelöscht wurden
        for g in list(t.glob("*/" + GANZE)) if t.exists() else []:
            info = _read_json(g, {})
            try:
                when = time.mktime(time.strptime(info.get("at", ""), "%Y-%m-%d %H:%M"))
            except ValueError:
                when = 0
            if older_than_days and when > limit:
                continue
            for r in info.get("rolls", []):
                for e in _read_json(g.parent / r["folder"] / "film.json", {}).get("geloescht", []):
                    shutil.rmtree(t / e.get("token", "-") / r["folder"], ignore_errors=True)
                gone += r.get("frames", 0)
            shutil.rmtree(g.parent, ignore_errors=True)
        if t.exists():
            for d in t.iterdir():
                if d.is_dir() and not any(d.iterdir()):
                    d.rmdir()
    return gone


def _contact_later(folder: Path) -> None:
    """Kontaktabzug im Hintergrund neu setzen (nach Löschen oder Wiederherstellen)."""
    def run():
        from .contact import make_contact_sheet
        try:
            meta = _normalize(_read_json(folder / "film.json", {}), folder)
            if meta["frames"]:
                make_contact_sheet(meta["title"], meta.get("film_name", ""), meta["frames"], folder,
                                   folder / marke.KONTAKTABZUG)
        except Exception:  # noqa: BLE001 - Kontaktabzug ist ein Extra
            traceback.print_exc()
    threading.Thread(target=run, daemon=True).start()


ENVELOPE = "umschlag.json"


def set_envelope(roll_id: str, opened: bool | None = None, place: str | None = None,
                 note: str | None = None) -> dict:
    """Fotoumschlag öffnen, Ort und Notiz merken. Ein neu entwickelter Film kommt
    verschlossen aus dem Labor; ältere Filme haben keinen Umschlag (= offen)."""
    folder = _roll_folder(roll_id)
    with _lock:
        env = _read_json(folder / ENVELOPE, {})
        if opened is not None:
            if opened and env.get("opened") is False:
                env["opened_at"] = time.strftime("%Y-%m-%d %H:%M")
            env["opened"] = bool(opened)
        if place is not None:
            env["place"] = place.strip()[:80]
        if note is not None:
            env["note"] = note.strip()[:400]
        _write_json(folder / ENVELOPE, env)
    return env


def imported_files() -> set[str]:
    """Schon entwickelte Quelldateien ("Pfad|Größe"), um sie beim Import zu markieren."""
    out: set[str] = set()
    if ARCHIVE.exists():
        for meta_file in ARCHIVE.glob("*/film.json"):
            out.update(_read_json(meta_file, {}).get("source_files", []))
    return out


def developed_keys() -> set[str]:
    return {r["key"] for r in list_rolls() if r.get("key") and r["complete"]}


# ----- Entwickeln -----------------------------------------------------------------

@dataclass
class Source:
    number: int
    time: str
    raw: Path | None
    jpg: Path | None = None
    korrektur_ev: float | None | str = "exif"   # gewollte Abweichung; "exif" = aus dem RAW, None = messen
    extra: dict = field(default_factory=dict)  # weitere Angaben je Bild (z. B. fotograf, ort)


@dataclass
class Job:
    id: str
    key: str
    title: str
    film_id: str
    source_kind: str
    sources: list[Source]
    quality: str = "fast"
    print_adjust: float = 0.0        # Abzug heller (+) / dunkler (−) in Blenden
    engine: str = ""                 # Filmsimulation: spektrafilm oder eigen; leer = Einstellung des Labors
    roll_number: int | None = None
    folder_name: str = ""
    extra: dict = field(default_factory=dict)  # zusätzliche Angaben für film.json (z. B. iPhone-Rolle)
    total: int = 0
    done: int = 0
    step: str = "wartet"
    state: str = "wartet"          # wartet | läuft | fertig | fehler
    error: str | None = None
    started: float | None = None
    finished: float | None = None
    seconds_per_frame: float | None = None

    def as_dict(self) -> dict:
        d = {k: v for k, v in self.__dict__.items() if k not in ("sources", "extra")}
        if self.seconds_per_frame and self.state == "läuft":
            d["eta_seconds"] = int(self.seconds_per_frame * (self.total - self.done))
        return d


QUALITY = {"fast": (None, "fast"), "full": (3000, "full")}
_jobs: list[Job] = []
_worker: threading.Thread | None = None
_cv = threading.Condition()


def jobs() -> list[dict]:
    with _cv:
        return [j.as_dict() for j in _jobs[-12:]]


def volume_busy(volume: Path) -> bool:
    """Liest ein wartender oder laufender Auftrag noch Bilder von diesem Laufwerk?"""
    def drauf(f: Path | None) -> bool:
        return f is not None and (f == volume or volume in Path(f).parents)
    with _cv:
        return any(j.state in ("wartet", "läuft") and any(drauf(s.raw) or drauf(s.jpg) for s in j.sources)
                   for j in _jobs)


def _enqueue(job: Job) -> Job:
    global _worker
    from .eigen import katalog as eigen_katalog
    job.engine = job.engine if job.engine in ENGINES else settings()["engine"]
    if stock_for(job.film_id).eigen_only:
        job.engine = "eigen"                 # eigener Film: nur die eigene Simulation kennt ihn
    elif job.engine == "eigen" and stock_for(job.film_id).film_profile is not None \
            and job.film_id not in eigen_katalog.supported():
        job.engine = "spektrafilm"           # Film (noch) nicht in der eigenen Simulation
    with _cv:
        if any(j.key == job.key and j.state in ("wartet", "läuft") for j in _jobs):
            raise RuntimeError("Dieser Film ist schon in der Warteschlange.")
        job.total = len(job.sources)
        _jobs.append(job)
        if _worker is None or not _worker.is_alive():
            _worker = threading.Thread(target=_work, daemon=True, name="Labor")
            _worker.start()
        _cv.notify_all()
    return job


def enqueue_card_roll(card: Path, roll: cardmod.Roll, quality: str = "fast") -> Job:
    stock = stock_for(roll.film)
    sources = []
    for fr in roll.frames:
        raw, jpg = cardmod.resolve_files(card, fr)
        sources.append(Source(fr.number, fr.time, raw, jpg))
    date = roll.first_time[:10] or "ohne Datum"
    title = f"{'Film' if marke.SPRACHE == 'de' else 'Roll'} {roll.number:02d} – {stock.name}"   # steht auch auf dem Kontaktabzug
    folder_name = cardmod.safe_folder_name(f"{title} ({date})")
    # Schon entwickelt? Dann in denselben Ordner (Sterne und Umschlag bleiben), mit seinem Titel
    vorhanden = next((r for r in list_rolls() if r.get("key") == roll.key), None)
    if vorhanden:
        folder_name, title = vorhanden["id"], vorhanden["title"]
    # im Labor gelöschte Bilder nicht wieder entwickeln
    old = _read_json(ARCHIVE / folder_name / "film.json", {})
    if old.get("key") == roll.key:
        deleted = {int(f["number"]) for e in old.get("geloescht", []) for f in e.get("frames", [])}
        sources = [s for s in sources if s.number not in deleted]
    return _enqueue(Job(id=f"job{time.time_ns()}", key=roll.key, title=title, film_id=roll.film,
                        source_kind="rx100", sources=sources, quality=quality, roll_number=roll.number,
                        folder_name=folder_name))


def enqueue_import(files: list[Path], film_id: str, title: str | None, quality: str = "fast") -> Job:
    from .importer import aufnahmezeit, in_cloud
    from .metadata import read_exif

    files = sorted(files)
    if not files:
        raise ValueError("Keine Bilder ausgewählt.")
    stock = stock_for(film_id)
    # Cloud-Dateien hier nicht lesen, sonst wartet der Klick, bis alle geladen sind.
    # Das Laden geschieht beim Sichern der Negative und läuft unter „Aktivität“.
    sources = [Source(i, aufnahmezeit(f), f) for i, f in enumerate(files, 1)]
    sources.sort(key=lambda s: (s.time, s.raw.name))
    for i, s in enumerate(sources, 1):
        s.number = i
    auf_dem_mac = next((f for f in files if not in_cloud(f)), None)
    camera = (read_exif(auf_dem_mac).get("camera") if auf_dem_mac else None) or "Kamera"
    date = sources[0].time[:10] or time.strftime("%Y-%m-%d")
    key = "import_" + hashlib.sha1(("|".join(str(f) for f in files) + film_id).encode()).hexdigest()[:16]
    title = (title or "").strip() or f"{camera} – {stock.name}"
    folder = cardmod.safe_folder_name(f"{date} – {title}")
    return _enqueue(Job(id=f"job{time.time_ns()}", key=key, title=title, film_id=film_id, source_kind="import",
                        sources=sources, quality=quality, folder_name=folder))


def enqueue_iphone_roll(rolle: dict, files: dict[int, Path], quality: str = "fast") -> Job:
    """Rolle der iPhone-Filmkamera (postfach.lesen) mit ihren entpackten RAWs."""
    stock = stock_for(rolle["film"])
    sources = [Source(b["nr"], b["zeit"], files[b["nr"]], None, b["korrektur_ev"],
                      {k: b[k] for k in ("fotograf", "ort") if b.get(k)})
               for b in rolle["bilder"]]
    nr = rolle.get("nummer")
    nr = int(nr) if isinstance(nr, (int, float)) or str(nr or "").isdigit() else None
    title = f"iPhone-Film {nr:02d} – {stock.name}" if nr is not None else f"iPhone-Film – {stock.name}"
    date = (sources[0].time[:10] if sources and sources[0].time else "") or time.strftime("%Y-%m-%d")
    extra = {"iphone": {k: rolle.get(k) for k in ("id", "geraet", "app_version", "eingelegt", "zurueckgespult",
                                                  "labor")}}
    key = f"iphone_{rolle['id']}"
    folder = cardmod.safe_folder_name(f"{title} ({date})")
    if _read_json(ARCHIVE / folder / "film.json", {}).get("key", key) != key:
        folder = cardmod.safe_folder_name(f"{title} ({date}) {rolle['id'][:6]}")   # gleicher Name, anderer Film
    return _enqueue(Job(id=f"job{time.time_ns()}", key=key, title=title, film_id=rolle["film"],
                        source_kind="iphone", sources=sources, quality=quality, roll_number=nr,
                        folder_name=folder, extra=extra))


def enqueue_redevelop(roll_id: str, quality: str = "fast", print_adjust: float | None = None,
                      engine: str | None = None) -> Job:
    """Einen Film aus seinen gesicherten Negativen neu entwickeln (ohne Karte).
    Sterne und Markierungen bleiben erhalten."""
    folder = _roll_folder(roll_id)
    meta = _normalize(_read_json(folder / "film.json", {}), folder)
    raw_meta = _read_json(folder / "film.json", {})
    sources = []
    for f, rf in zip(meta["frames"], raw_meta.get("frames", [])):
        raw = folder / rf["raw"] if rf.get("raw") else _guess_raw(folder, rf)
        if raw is None or not raw.exists():
            continue
        jpg = raw.with_suffix(".JPG")
        sources.append(Source(int(f["number"]), f.get("time", ""), raw, jpg if jpg.exists() else None,
                              rf.get("korrektur_ev", "exif"), {k: rf[k] for k in ("fotograf", "ort") if rf.get(k)}))
    if not sources:
        raise ValueError("Keine Negative (RAWs) in diesem Film gefunden.")
    return _enqueue(Job(id=f"job{time.time_ns()}", key=meta.get("key") or roll_id, title=meta["title"],
                        film_id=meta.get("film_id") or "portra400", source_kind=meta.get("source", "rx100"),
                        sources=sources, quality=quality, roll_number=meta.get("roll_number"),
                        print_adjust=float(raw_meta.get("print_adjust", 0.0) if print_adjust is None else print_adjust),
                        engine=engine or "", folder_name=folder.name,
                        extra={k: raw_meta[k] for k in ("iphone",) if k in raw_meta}))


def _work():
    while True:
        with _cv:
            job = next((j for j in _jobs if j.state == "wartet"), None)
            if job is None:
                _cv.wait(timeout=5)
                continue
            job.state = "läuft"
            job.started = time.time()
        try:
            _develop(job)
            job.state = "fertig"
            job.step = "fertig"
        except Exception as e:  # noqa: BLE001 - Fehler in der Oberfläche anzeigen
            job.state = "fehler"
            job.error = str(e)
            job.step = "Fehler"
            traceback.print_exc()
        finally:
            job.finished = time.time()


PREVIOUS = marke.VORHER


def _keep_previous_prints(folder: Path) -> None:
    """Vor dem Neu-Entwickeln: Abzüge, Kontaktabzug und film.json des bisherigen Stands
    nach Abzuege_vorher/ verschieben. Aufbewahrt wird nur der letzte Stand davor."""
    prints, keep = folder / marke.ABZUEGE, folder / PREVIOUS
    if keep.exists():
        shutil.rmtree(keep)
    prints.rename(keep)
    for name in (marke.KONTAKTABZUG, "film.json"):
        if (folder / name).exists():
            shutil.copy2(folder / name, keep / name)


def _develop(job: Job) -> None:
    from .develop import develop_file
    from .contact import make_contact_sheet

    folder = ARCHIVE / job.folder_name
    neg, prints, prev = folder / marke.NEGATIVE, folder / marke.ABZUEGE, folder / ".vorschau"
    if prints.exists():
        _keep_previous_prints(folder)    # neu entwickeln: bisherige Abzüge aufbewahren (Auswahl bleibt)
    for d in (neg, prints, prev):
        d.mkdir(parents=True, exist_ok=True)

    from .importer import herunterladen, in_cloud

    job.step = "Negative sichern"
    local: list[Source] = []
    for nr, s in enumerate(job.sources, 1):
        copies = []
        for src in (s.raw, s.jpg):
            if src and src.exists():
                dst = neg / src.name
                if not dst.exists() or dst.stat().st_size != src.stat().st_size:
                    if in_cloud(src):
                        job.step = f"Aus der Cloud laden: {nr} von {len(job.sources)}"
                        herunterladen(src)
                    shutil.copy2(src, dst)
                copies.append(dst)
            else:
                copies.append(None)
        local.append(Source(s.number, s.time, copies[0], copies[1], s.korrektur_ev, s.extra))

    stock = stock_for(job.film_id)
    frames = []
    size, method = QUALITY.get(job.quality, QUALITY["fast"])
    t0 = time.time()
    camera = None
    for i, s in enumerate(local):
        job.step = f"Bild {i + 1} von {len(local)}"
        out = prints / f"{marke.BILD}_{s.number:02d}.jpg"
        meta = {}
        if s.raw is not None:
            meta = develop_file(s.raw, job.film_id, out, method=method, max_size=size, preview_dir=prev,
                                print_adjust_ev=job.print_adjust, engine=job.engine, korrektur_ev=s.korrektur_ev)
        elif s.jpg is not None:
            meta = _develop_from_jpeg(s.jpg, job.film_id, out, prev)
        camera = camera or meta.get("camera")
        frame = {
            "number": s.number, "time": s.time or (meta.get("date") or "").replace(":", "-", 2),
            "raw": f"{marke.NEGATIVE}/{s.raw.name}" if s.raw else None, "print": f"{marke.ABZUEGE}/{out.name}", "meta": meta,
            **s.extra,
        }
        if s.korrektur_ev != "exif":
            frame["korrektur_ev"] = s.korrektur_ev
        frames.append(frame)
        job.done = i + 1
        job.seconds_per_frame = (time.time() - t0) / job.done

    job.step = "Kontaktabzug"
    make_contact_sheet(job.title, stock.name, frames, folder, folder / marke.KONTAKTABZUG)
    _reapply_crops(folder, frames)
    previous = _read_json(folder / "film.json", {})
    if not previous:
        # frisch aus dem Labor: kommt im verschlossenen Fotoumschlag
        _write_json(folder / ENVELOPE, {"opened": False, "sealed_at": time.strftime("%Y-%m-%d %H:%M")})
    _write_json(folder / "film.json", {
        "revision": previous.get("revision", 1) + 1 if previous else 1,
        "print_adjust": job.print_adjust,
        "key": job.key, "title": job.title, "source": job.source_kind, "camera": camera or "",
        "roll_number": job.roll_number, "film_id": job.film_id, "film_name": stock.name,
        "film_profile": stock.film_profile, "print_profile": stock.print_profile,
        "first_time": frames[0]["time"] if frames else "", "last_time": frames[-1]["time"] if frames else "",
        "frames": frames, "frames_developed": len(frames), "complete": True,
        # beim Neu-Entwickeln die ursprünglichen Quellen behalten (Import-Markierung)
        "source_files": sorted(set(_read_json(folder / "film.json", {}).get("source_files", [])) |
                               {f"{src.raw}|{src.raw.stat().st_size}" for src in job.sources
                                if src.raw and src.raw.exists() and folder not in src.raw.parents}),
        "developed_at": time.strftime("%Y-%m-%d %H:%M"), "method": method, "lab_version": LAB_VERSION,
        "engine": job.engine,
        "credits": CREDITS if job.engine == "spektrafilm" else CREDITS_EIGEN,
        **job.extra,
        **({"geloescht": previous["geloescht"]} if previous.get("geloescht") else {}),
    })


def _develop_from_jpeg(jpg: Path, film_id: str, out: Path, prev: Path) -> dict:
    """Notbehelf ohne RAW: Kamera-JPEG als Ersatz-Negativ."""
    import colour
    import numpy as np
    from PIL import Image
    from .develop import develop_array, save_jpeg, save_previews, camera_exif

    with Image.open(jpg) as im:
        srgb = np.asarray(im.convert("RGB"), dtype=np.float32) / 255.0
    lin = np.where(srgb <= 0.04045, srgb / 12.92, ((srgb + 0.055) / 1.055) ** 2.4)
    pro = colour.RGB_to_RGB(lin, colour.RGB_COLOURSPACES["sRGB"], colour.RGB_COLOURSPACES["ProPhoto RGB"],
                            chromatic_adaptation_transform="Bradford").astype(np.float32)
    res = develop_array(pro, film_id)
    save_jpeg(res, out, camera_exif(jpg))
    save_previews(res, prev, out.stem)
    return {}
