"""SD-Karte der Kamera: Filmtasche, Verbrauch, Bildprotokoll, Bilddateien.

Dateinamen auf der Karte müssen kurze 8.3-Namen sein (die Kamera kennt nur
diese): FILMCAM/TASCHE.TXT, STATUS.TXT, BILDER.TXT, REZEPTE.TXT.
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
BUILTIN_RECIPES = REPO / "app" / "src" / "main" / "assets" / "recipes.json"


# ----- Karte finden -------------------------------------------------------------

def find_cards() -> list[Path]:
    """Alle eingesteckten Laufwerke mit einem FILMCAM-Ordner oder DCIM-Ordner."""
    test = os.environ.get("FILMLABOR_CARD")  # zum Ausprobieren ohne echte Karte
    if test:
        return [Path(test)]
    vols = Path("/Volumes")
    cards = []
    if vols.exists():
        for v in sorted(vols.iterdir()):
            if (v / "FILMCAM").is_dir() or (v / "DCIM").is_dir():
                cards.append(v)
    return cards


# ----- Rezepte (Filme) -------------------------------------------------------------

def _strip_comments(text: str) -> str:
    return "\n".join(l for l in text.splitlines() if not l.lstrip().startswith("//"))


def load_recipes(card: Path | None) -> list[dict]:
    """Eingebaute Filme der App plus eigene Filme aus FILMCAM/REZEPTE.TXT."""
    recipes = json.loads(BUILTIN_RECIPES.read_text("utf-8"))["recipes"]
    if card is not None:
        custom = card / "FILMCAM" / "REZEPTE.TXT"
        if custom.exists():
            try:
                extra = json.loads(_strip_comments(custom.read_text("utf-8-sig")))
                ids = {r["id"] for r in recipes}
                recipes += [r for r in extra.get("recipes", []) if r.get("id") not in ids]
            except (ValueError, KeyError):
                pass
    return recipes


# ----- Filmtasche ------------------------------------------------------------------

def read_bag(card: Path) -> dict | None:
    f = card / "FILMCAM" / "TASCHE.TXT"
    if not f.exists():
        return None
    try:
        return json.loads(f.read_text("utf-8-sig"))
    except ValueError:
        return None


def read_status(card: Path) -> dict | None:
    f = card / "FILMCAM" / "STATUS.TXT"
    if not f.exists():
        return None
    try:
        return json.loads(f.read_text("utf-8-sig"))
    except ValueError:
        return None


LAB_MARK = "Filmlabor"


def write_recipes(card: Path) -> Path | None:
    """Rezepte aller Katalogfilme und eigenen Filme, die nicht in die Kamera-App eingebaut
    sind, nach FILMCAM/REZEPTE.TXT. So kennt die Kamera neue Filme ohne neue App.
    Eine vorhandene eigene REZEPTE.TXT (nicht vom Labor) wird vorher als
    REZEPTE.BAK gesichert."""
    from .catalog import all_films, camera_recipe

    builtin = {r["id"] for r in json.loads(BUILTIN_RECIPES.read_text("utf-8"))["recipes"]}
    recipes = [camera_recipe(f) for f in all_films() if f["id"] not in builtin]
    d = card / "FILMCAM"
    d.mkdir(exist_ok=True)
    target = d / "REZEPTE.TXT"
    if target.exists():
        try:
            old = json.loads(_strip_comments(target.read_text("utf-8-sig")))
        except ValueError:
            old = {}
        if old.get("erstelltVon") != LAB_MARK:
            os.replace(target, d / "REZEPTE.BAK")
    data = {"version": 1, "erstelltVon": LAB_MARK,
            "hinweis": "Vom Filmlabor geschrieben: Filme aus dem Katalog. Nicht von Hand bearbeiten.",
            "recipes": recipes}
    tmp = d / "REZEPTE.TMP"
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", "utf-8")
    os.replace(tmp, target)
    return target


def write_bag(card: Path, name: str, films: list[dict]) -> Path:
    """Neue Filmtasche schreiben. Ein neuer Name gilt in der Kamera als neu gepackt."""
    name = name.strip()
    if not name:
        raise ValueError("Die Filmtasche braucht einen Namen.")
    clean = []
    for f in films:
        count = int(f.get("count", 0))
        if count > 0:
            if count > 99:
                raise ValueError("Höchstens 99 Filme pro Sorte.")
            clean.append({"film": str(f["film"]), "count": count})
    if not clean:
        raise ValueError("Die Filmtasche ist leer.")
    data = {"version": 1, "name": name, "films": clean}
    write_recipes(card)
    d = card / "FILMCAM"
    d.mkdir(exist_ok=True)
    tmp = d / "TASCHE.TMP"
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", "utf-8")
    os.replace(tmp, d / "TASCHE.TXT")
    return d / "TASCHE.TXT"


# ----- Bildprotokoll -------------------------------------------------------------------

@dataclass
class Frame:
    number: int
    time: str
    file: str          # z. B. "DCIM/100MSDCF/DSC00176" (ohne Endung) oder ""
    mode: str
    aperture: str
    shutter: str
    ev: float
    iso: int


@dataclass
class Roll:
    number: int
    film: str
    frames: list[Frame] = field(default_factory=list)

    @property
    def first_time(self) -> str:
        return self.frames[0].time if self.frames else ""

    @property
    def key(self) -> str:
        """Eindeutig über Kamera-Neuinstallationen hinweg: Nummer + Startzeit."""
        return f"{self.number:03d}_{self.first_time[:10]}_{self.film}"


def read_rolls(card: Path) -> list[Roll]:
    f = card / "FILMCAM" / "BILDER.TXT"
    if not f.exists():
        return []
    rolls: dict[tuple[int, str], Roll] = {}
    order = []
    lines = f.read_text("utf-8", errors="replace").splitlines()
    for line in lines[1:]:
        parts = line.split(";")
        if len(parts) < 10:
            continue
        try:
            nr, film, bild = int(parts[0]), parts[1], int(parts[2])
            ev = float(parts[8])
            iso = int(parts[9]) if parts[9].strip().isdigit() else 0
        except ValueError:
            continue
        k = (nr, film)
        if k not in rolls:
            rolls[k] = Roll(nr, film)
            order.append(k)
        rolls[k].frames.append(Frame(bild, parts[3], parts[4].strip(), parts[5], parts[6], parts[7], ev, iso))
    return [rolls[k] for k in order]


def resolve_files(card: Path, frame: Frame) -> tuple[Path | None, Path | None]:
    """(RAW, JPEG) zu einem Bild. Ohne Dateinamen: über die Uhrzeit (EXIF) suchen."""
    if frame.file:
        # Die Kamera meldet "DSC00219", auf der Karte heißt die Datei aber
        # "_DSC0219.ARW" (8.3-Name; "_" = Adobe-RGB). Deshalb über die Nummer suchen.
        base = card / frame.file
        m = re.search(r"(\d+)$", base.name)
        if m and base.parent.is_dir():
            num = int(m.group(1)) % 10000
            raw = jpg = None
            for p in base.parent.iterdir():
                if p.name.startswith("._"):
                    continue
                if re.fullmatch(rf"_?DSC0*{num:04d}", p.stem, re.IGNORECASE):
                    if p.suffix.upper() == ".ARW":
                        raw = p
                    elif p.suffix.upper() == ".JPG":
                        jpg = p
            if raw or jpg:
                return raw, jpg
    return None, None


def safe_folder_name(text: str) -> str:
    return re.sub(r'[\\/:*?"<>|]+', "-", text).strip()
