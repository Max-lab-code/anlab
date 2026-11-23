"""Filmvergleich: dasselbe Negativ (RAW) mit anderen Filmen entwickeln.

Für die Vergleichsansicht reicht Bildschirmgröße (1600 px). Gerechnet wird wie
beim echten Abzug (gleiches Belichtungsmodell, Nachtaufhellung, Wunsch heller/
dunkler des Films), damit der Unterschied wirklich nur vom Film kommt.
Ergebnisse liegen in ~/Library/Caches/Filmlabor/vergleich.
"""

from __future__ import annotations

import hashlib
import json
import threading
from pathlib import Path

from . import develop, fast, library
from . import marke

SIZE = 1600
CACHE = marke.CACHES / "vergleich"
_lock = threading.Lock()          # immer nur ein Bild gleichzeitig (Speicher, Rechenkerne)
_last: tuple[str, object] | None = None  # zuletzt gelesenes RAW (meist kommen mehrere Filme nacheinander)


def _source(roll_id: str, number: int) -> tuple[Path, float]:
    folder = library._roll_folder(roll_id)
    meta = library._read_json(folder / "film.json", {})
    for f in meta.get("frames", []):
        if int(f["number"]) == number and f.get("raw"):
            raw = folder / f["raw"]
            if raw.exists():
                return raw, float(meta.get("print_adjust", 0.0))
    raise FileNotFoundError("Zu diesem Bild gibt es kein Negativ (RAW).")


def _key(raw: Path, film_id: str, adjust: float, engine: str) -> str:
    st = raw.stat()
    lab = [develop.PRINT_EXPOSURE, develop.LAB_COLOR_CORRECTION, develop.CALIBRATION_BY_MODEL,
           develop.EXPOSURE_CALIBRATION_EV, develop.NIGHT_EV, develop.NIGHT_LIFT_PER_EV, develop.NIGHT_LIFT_MAX,
           fast.LUT_FORMAT, SIZE]
    if engine == "spektrafilm":
        lab.append(fast.spektrafilm_stand())
    if engine == "eigen":
        from .eigen import eigene_filme, engine as eg
        lab += eg.stand()
        lab.append(eigene_filme.get(film_id))          # eigener Film: geänderte Datei → neu entwickeln
    return hashlib.sha1(json.dumps([str(raw), st.st_size, st.st_mtime, film_id, round(adjust, 3), lab, engine],
                                   default=str).encode()).hexdigest()[:24]


def render(roll_id: str, number: int, film_id: str, engine: str = "spektrafilm") -> bytes:
    """JPEG des Bildes, entwickelt als film_id."""
    global _last
    from .films import all_stocks
    from .metadata import read_exif

    stocks = all_stocks()
    if film_id not in stocks:
        raise ValueError("Unbekannter Film")
    raw, adjust = _source(roll_id, number)
    if engine == "spektrafilm" and stocks[film_id].eigen_only:
        raise ValueError("Eigene Filme gibt es nur in der eigenen Simulation.")
    if engine == "eigen":
        from .eigen import katalog as ek
        if film_id not in ek.supported() and stocks[film_id].film_profile is not None:
            raise ValueError("Diesen Film gibt es in der eigenen Simulation noch nicht.")
    out = CACHE / (_key(raw, film_id, adjust, engine) + ".jpg")
    if out.exists():
        return out.read_bytes()
    with _lock:
        if out.exists():
            return out.read_bytes()
        meta = read_exif(raw)
        if _last is not None and _last[0] == str(raw):
            img = _last[1]
        else:
            img = develop.load_raw(raw, max_size=SIZE)
            _last = (str(raw), img)
        deviation = float(meta["bias_ev"]) if meta.get("program") != 1 and meta.get("bias_ev") is not None else None
        result = develop.develop_array(img.copy(), film_id, deviation_ev=deviation,
                                       cal_ev=develop.calibration_for(meta.get("model")),
                                       lift_ev=develop.night_lift_ev(meta), adjust_ev=adjust, engine=engine)
        data = develop.jpeg_bytes(result, quality=90)
        CACHE.mkdir(parents=True, exist_ok=True)
        tmp = out.with_suffix(".tmp")
        tmp.write_bytes(data)
        tmp.replace(out)
        return data
