"""Eigene Filme: abgewandelte Filme, beschrieben in einer kleinen JSON-Datei.

Ein eigener Film nimmt einen vorhandenen Film als Basis (Kennlinien, Empfindlichkeit,
Farbstoffe aus dessen Datenblatt) und ändert, was sich ein Labor oder ein
Filmhersteller anders wünschen könnte: Kontrast, Farbtrennung, Korn, Lichthof,
Papier, Grundton. Er erscheint im Laborkatalog, als Rezept in der Kamera
(FILMCAM/REZEPTE.TXT) und wird immer mit der eigenen Simulation entwickelt.

Ablage: ~/Pictures/Filmlabor/Eigene Filme/<id>.json (Ordner über die Umgebungs-
variable FILMLABOR_EIGENE_FILME änderbar, z. B. für Tests). Aufbau und Beispiele:
docs/EIGENE_FILME.md und eigen/beispiele/.

Fehlerhafte Dateien halten das Labor nicht auf: Sie werden übersprungen und mit
Grund in fehler() gemeldet.
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from .. import marke

ID = re.compile(r"^[a-z0-9_-]{1,40}$")

# Erlaubte Abwandlungen der Simulation: Name → (kleinster, größter Wert, Erklärung)
FILM_KEYS = {
    "kontrast": (0.5, 2.0, "Gradation des Negativs bzw. Dias, Faktor um Mittelgrau (1 = wie die Basis)"),
    "kontrast_schichten": (0.5, 2.0, "Gradation je Schicht [Blau, Grün, Rot]: Farbverschiebung zwischen Schatten und Lichtern"),
    "saettigung": (0.0, 3.0, "Farbtrennung durch DIR-Kuppler, Faktor (1 = wie die Basis, 0 = keine)"),
    "korn": (10, 100, "Print Grain Index (25 = kaum sichtbar, 37 = Portra 400, 50 = deutlich)"),
    "lichthof": (0.0, 1.0, "Lichthof um helle Lichter [Rot, Grün, Blau], 0,03/0,008/0 = mit Lichthofschutz, 0,3/0,07/0 = CineStill"),
    "lichthof_radius_um": (10.0, 300.0, "Weite des Lichthofs in µm auf dem Negativ"),
    "papier": (None, None, "Fotopapier: endura, portra_endura, supra_endura, ultra_endura, crystal_archive2, kodak2383"),
    "grundton": (-0.2, 0.2, "Grundton des Abzugs [warm, grün] als Dichte (Gold: [0,06, 0])"),
    "lichtart": (None, None, "Lichtart, auf die der Film abgestimmt ist: D55 (Tageslicht) oder 3200K (Kunstlicht)"),
}
PAPERS = ("endura", "portra_endura", "supra_endura", "ultra_endura", "crystal_archive2", "kodak2383")


def folder() -> Path:
    return Path(os.environ.get("FILMLABOR_EIGENE_FILME", marke.BILDER / marke.EIGENE_FILME))


_cache: dict = {"stamp": None, "filme": {}, "fehler": {}}


def _stamp() -> tuple:
    d = folder()
    if not d.is_dir():
        return (str(d),)
    return (str(d),) + tuple(sorted((p.name, p.stat().st_mtime) for p in d.glob("*.json")))


def _load() -> None:
    stamp = _stamp()
    if _cache["stamp"] == stamp:
        return
    filme, fehler = {}, {}
    d = folder()
    raw = {}
    for p in sorted(d.glob("*.json")) if d.is_dir() else []:
        try:
            data = json.loads(p.read_text("utf-8-sig"))
            if not isinstance(data, dict):
                raise ValueError("Die Datei muss ein JSON-Objekt { … } enthalten.")
            raw[data.get("id", p.stem)] = (p, data)
        except (ValueError, OSError) as e:
            fehler[p.name] = f"nicht lesbar: {e}"
    # Basis kann ein eingebauter oder ein anderer eigener Film sein: in Abhängigkeitsreihenfolge prüfen
    pending = dict(raw)
    for _ in range(len(pending) + 1):
        progress = False
        for fid, (p, data) in list(pending.items()):
            base = data.get("basis")
            if base in pending and base != fid:
                continue
            try:
                filme[fid] = validate(data, filme)
            except ValueError as e:
                fehler[p.name] = str(e)
            del pending[fid]
            progress = True
        if not progress:
            break
    for fid, (p, _) in pending.items():
        fehler[p.name] = "Basis bildet einen Kreis (Film verweist über andere Filme auf sich selbst)."
    _cache.update(stamp=stamp, filme=filme, fehler=fehler)


def validate(data: dict, known_custom: dict | None = None) -> dict:
    """Prüft einen eigenen Film und gibt ihn bereinigt zurück (ValueError mit Grund)."""
    from ..catalog import BY_ID
    from . import katalog
    known_custom = known_custom or {}
    fid = data.get("id")
    if not isinstance(fid, str) or not ID.match(fid):
        raise ValueError("„id“ fehlt oder ist ungültig: nur a–z, 0–9, - und _, höchstens 40 Zeichen.")
    if fid in BY_ID:
        raise ValueError(f"„id“ {fid} gibt es schon als eingebauten Film. Bitte einen eigenen Namen wählen.")
    base = data.get("basis")
    if base not in katalog.FILME and base not in known_custom:
        raise ValueError(f"„basis“ {base!r} ist kein Film der eigenen Simulation "
                         f"(möglich: {', '.join(list(katalog.FILME) + list(known_custom))}).")
    name = data.get("name")
    if not isinstance(name, str) or not name.strip():
        raise ValueError("„name“ fehlt.")
    film = data.get("film", {}) or {}
    if not isinstance(film, dict):
        raise ValueError("„film“ muss ein Objekt { … } sein.")
    for k, v in film.items():
        if k not in FILM_KEYS:
            raise ValueError(f"Unbekannte Angabe „film.{k}“. Möglich: {', '.join(FILM_KEYS)}.")
        lo, hi, _ = FILM_KEYS[k]
        if k == "papier":
            if v not in PAPERS:
                raise ValueError(f"„film.papier“ {v!r} gibt es nicht. Möglich: {', '.join(PAPERS)}.")
        elif k == "lichtart":
            if v not in ("D55", "3200K"):
                raise ValueError("„film.lichtart“ muss D55 oder 3200K sein.")
        else:
            vals = v if isinstance(v, list) else [v]
            want = {"kontrast_schichten": 3, "lichthof": 3, "grundton": 2}.get(k, 1)
            if len(vals) != want or not all(isinstance(x, (int, float)) for x in vals):
                raise ValueError(f"„film.{k}“ braucht {want} Zahl(en).")
            if not all(lo <= x <= hi for x in vals):
                raise ValueError(f"„film.{k}“ muss zwischen {lo} und {hi} liegen.")
    iso = data.get("iso")
    if iso is not None and not (isinstance(iso, (int, float)) and 6 <= iso <= 6400):
        raise ValueError("„iso“ muss zwischen 6 und 6400 liegen.")
    out = dict(data)
    out["film"] = film
    return out


def all_films() -> dict[str, dict]:
    _load()
    return dict(_cache["filme"])


def fehler() -> dict[str, str]:
    """Dateiname → Grund, warum ein eigener Film nicht geladen wurde."""
    _load()
    return dict(_cache["fehler"])


def get(film_id: str) -> dict | None:
    return all_films().get(film_id)


def root_base(film_id: str) -> str:
    """Der eingebaute Film am Ende der Basis-Kette."""
    seen = set()
    while film_id in all_films() and film_id not in seen:
        seen.add(film_id)
        film_id = all_films()[film_id]["basis"]
    return film_id


def settings(film_id: str, base_settings) -> dict | None:
    """Einstellungen der eigenen Simulation für einen eigenen Film (Basis + Abwandlungen)."""
    d = get(film_id)
    if d is None:
        return None
    cfg = dict(base_settings(d["basis"]))
    f = d["film"]
    gamma = [1.0, 1.0, 1.0]
    if "kontrast" in f:
        gamma = [g * f["kontrast"] for g in gamma]
    if "kontrast_schichten" in f:
        gamma = [g * s for g, s in zip(gamma, f["kontrast_schichten"])]
    if gamma != [1.0, 1.0, 1.0]:
        from . import material
        base_key, base_gamma = material.split_key(cfg["daten"])
        gamma = [g * b for g, b in zip(gamma, base_gamma)]
        cfg["daten"] = material.join_key(base_key, gamma)
    if "saettigung" in f:
        cfg["dir"] = float(cfg.get("dir", 0.0)) * f["saettigung"]
    if "korn" in f:
        cfg["korn_faktor"] = float(cfg.get("korn_faktor", 1.0)) * 2.0 ** ((f["korn"] - cfg["korn"]) / 18.0)
        cfg["korn"] = f["korn"]
    if "lichthof" in f or "lichthof_radius_um" in f:
        strength, radius = cfg["halation"]
        cfg["halation"] = (tuple(f.get("lichthof", strength)), float(f.get("lichthof_radius_um", radius)))
    if "papier" in f:
        cfg["papier"] = f["papier"]
    if "grundton" in f:
        cfg["ton"] = tuple(f["grundton"])
    if "lichtart" in f:
        cfg["licht"] = f["lichtart"]
    if d.get("iso"):
        cfg["iso"] = d["iso"]
    return cfg


def catalog_entries(by_id: dict) -> list[dict]:
    """Einträge für den Laborkatalog (Oberfläche, Kamera-Rezept), abgeleitet vom Basisfilm."""
    out = []
    for fid, d in all_films().items():
        base = dict(by_id[root_base(fid)])
        e = dict(base)
        e.update(id=fid, name=d["name"], shortName=d.get("kurzname", d["name"])[:24],
                 manufacturer="Eigener Film", iso=int(d.get("iso") or base["iso"]),
                 tagline=d.get("beschreibung", f"Eigener Film auf Basis von {base['name']}."),
                 description=d.get("beschreibung", f"Eigener Film auf Basis von {base['name']}."),
                 tip=d.get("tipp", base.get("tip", "")))
        if d.get("kamera"):
            cam = dict(base["camera"])
            cam.update(d["kamera"])
            e["camera"] = cam
        e["lab"] = {"eigen": True, "basis": d["basis"]}
        e["custom"] = True
        out.append(e)
    return out
