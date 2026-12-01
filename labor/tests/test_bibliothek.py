"""Tests der Bibliothek: Zuschnitt, Löschen mit Papierkorb, Ansicht „Alle Bilder“.

Aufruf aus dem Projektordner:
    tools/labor-venv/bin/python -m unittest discover -s labor/tests
"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "labor"))

from PIL import Image  # noqa: E402

from filmlabor import library  # noqa: E402


def film_anlegen(archiv: Path, name: str, n: int = 3, sealed: bool = False, zeit="2026-11-05") -> str:
    folder = archiv / name
    (folder / "Abzuege").mkdir(parents=True)
    (folder / "Negative").mkdir()
    frames = []
    for i in range(1, n + 1):
        Image.new("RGB", (300, 200), (40 * i, 90, 120)).save(folder / "Abzuege" / f"Bild_{i:02d}.jpg", "JPEG")
        (folder / "Negative" / f"DSC{i:05d}.ARW").write_bytes(b"RAW" * 10)
        frames.append({"number": i, "time": f"{zeit} 10:0{i}:00", "raw": f"Negative/DSC{i:05d}.ARW",
                       "print": f"Abzuege/Bild_{i:02d}.jpg", "meta": {"camera": "RX100 III"}})
    (folder / "film.json").write_text(json.dumps({
        "key": "k_" + name, "title": name, "film_id": "portra400", "film_name": "Kodak Portra 400",
        "frames": frames, "complete": True, "developed_at": "2026-11-05 12:00", "first_time": frames[0]["time"]}))
    if sealed:
        (folder / "umschlag.json").write_text(json.dumps({"opened": False}))
    return name


class Bibliothek(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.alt = library.ARCHIVE, library._contact_later
        library.ARCHIVE = Path(self.tmp.name)
        library._contact_later = lambda folder: None      # Kontaktabzug nicht im Hintergrund

    def tearDown(self):
        library.ARCHIVE, library._contact_later = self.alt
        self.tmp.cleanup()

    def test_zuschnitt(self):
        rid = film_anlegen(library.ARCHIVE, "Film A")
        f = library.set_crop(rid, 2, [0.1, 0.2, 0.6, 0.9])
        self.assertEqual(f["crop"], [0.1, 0.2, 0.6, 0.9])
        self.assertIn("Zuschnitt", f["full"])
        self.assertIn("Abzuege", f["orig_full"])
        with Image.open(library.ARCHIVE / rid / f["export"]) as im:
            self.assertEqual(im.size, (150, 140))
        # Abzug selbst bleibt unverändert
        with Image.open(library.ARCHIVE / rid / "Abzuege" / "Bild_02.jpg") as im:
            self.assertEqual(im.size, (300, 200))
        # ganzes Bild = Zuschnitt aufheben
        f = library.set_crop(rid, 2, [0, 0, 1, 1])
        self.assertIsNone(f["crop"])
        self.assertFalse((library.ARCHIVE / rid / "Zuschnitt" / "Bild_02.jpg").exists())
        with self.assertRaises(ValueError):
            library.set_crop(rid, 2, [0.5, 0.5, 0.505, 0.9])

    def test_loeschen_und_zurueckholen(self):
        a = film_anlegen(library.ARCHIVE, "Film A")
        b = film_anlegen(library.ARCHIVE, "Film B", n=2)
        library.set_selection(a, 2, rating=4)
        library.set_crop(a, 2, [0.1, 0.1, 0.9, 0.9])
        r = library.delete_frames([(a, 2), (a, 3), (b, 1)])
        self.assertEqual(r["count"], 3)
        self.assertEqual([f["number"] for f in library.roll_detail(a)["frames"]], [1])
        self.assertFalse((library.ARCHIVE / a / "Negative" / "DSC00002.ARW").exists())
        self.assertFalse((library.ARCHIVE / a / "Zuschnitt" / "Bild_02.jpg").exists())
        rolls = {x["id"]: x for x in library.list_rolls()}
        self.assertEqual((rolls[a]["frames"], rolls[a]["frames_shot"]), (1, 3))
        self.assertEqual(library.trash_info()["frames"], 3)

        self.assertEqual(library.restore_frames(r["token"]), 3)
        fa = library.roll_detail(a)["frames"]
        self.assertEqual([f["number"] for f in fa], [1, 2, 3])
        self.assertEqual(fa[1]["rating"], 4)
        self.assertEqual(fa[1]["crop"], [0.1, 0.1, 0.9, 0.9])     # Zuschnitt kommt mit zurück
        self.assertTrue((library.ARCHIVE / a / "Negative" / "DSC00002.ARW").exists())
        self.assertEqual(library.trash_info()["frames"], 0)

    def test_papierkorb_leeren(self):
        a = film_anlegen(library.ARCHIVE, "Film A")
        r = library.delete_frames([(a, 1)])
        self.assertEqual(library.empty_trash(30), 0)       # noch jung
        self.assertEqual(library.empty_trash(), 1)
        self.assertEqual(library.restore_frames(r["token"]), 0)
        self.assertEqual(library.trash_info(), {"frames": 0, "mb": 0, "rolls": []})

    def test_ganzen_film_loeschen_und_zurueckholen(self):
        a = film_anlegen(library.ARCHIVE, "Film A")
        b = film_anlegen(library.ARCHIVE, "Film B", n=2)
        library.set_selection(a, 2, rating=5)
        einzeln = library.delete_frames([(a, 3)])          # vorher ein Bild einzeln gelöscht
        r = library.delete_rolls([a])
        self.assertEqual((r["count"], r["frames"]), (1, 2))
        self.assertEqual([x["id"] for x in library.list_rolls()], [b])
        info = library.trash_info()
        self.assertEqual([x["title"] for x in info["rolls"]], ["Film A"])
        self.assertEqual(info["frames"], 2)                # das einzeln gelöschte Bild reist im Film mit
        with self.assertRaises(ValueError):
            library.delete_rolls(["gibt es nicht"])

        self.assertEqual(library.restore_frames(r["token"]), 2)
        fa = library.roll_detail(a)["frames"]
        self.assertEqual([f["number"] for f in fa], [1, 2])
        self.assertEqual(fa[1]["rating"], 5)               # Sterne kommen mit zurück
        self.assertEqual(library.restore_frames(einzeln["token"]), 1)
        self.assertEqual(len(library.roll_detail(a)["frames"]), 3)

    def test_zurueckholen_wenn_name_belegt(self):
        a = film_anlegen(library.ARCHIVE, "Film A")
        r = library.delete_rolls([a])
        film_anlegen(library.ARCHIVE, "Film A")             # inzwischen neu entwickelt
        library.restore_frames(r["token"])
        self.assertEqual(sorted(x["id"] for x in library.list_rolls()), ["Film A", "Film A (2)"])

    def test_geloeschten_film_endgueltig_leeren(self):
        a = film_anlegen(library.ARCHIVE, "Film A")
        einzeln = library.delete_frames([(a, 1)])
        library.delete_rolls([a])
        self.assertEqual(library.empty_trash(30), 0)       # noch jung
        self.assertEqual(library.empty_trash(), 2)
        self.assertFalse((library.ARCHIVE / library.TRASH / einzeln["token"]).exists())
        self.assertEqual(library.trash_info(), {"frames": 0, "mb": 0, "rolls": []})

    def test_film_in_arbeit_nicht_loeschen(self):
        a = film_anlegen(library.ARCHIVE, "Film A")
        job = library.Job(id="j", key="k", title="t", film_id="portra400", source_kind="rx100", sources=[],
                          folder_name=a, state="läuft")
        alt = library._jobs[:]
        library._jobs[:] = [job]
        try:
            with self.assertRaises(RuntimeError):
                library.delete_rolls([a])
        finally:
            library._jobs[:] = alt

    def test_alle_bilder(self):
        film_anlegen(library.ARCHIVE, "Film A", zeit="2026-11-01")
        film_anlegen(library.ARCHIVE, "Film B", n=2, zeit="2026-11-03")
        film_anlegen(library.ARCHIVE, "Zu", n=2, sealed=True)
        d = library.all_frames()
        self.assertEqual(len(d["frames"]), 5)                  # verschlossener Umschlag bleibt zu
        self.assertEqual(d["sealed"], 1)
        self.assertEqual(d["frames"][0]["roll"], "Film B")     # neuester Tag zuerst …
        self.assertEqual([f["number"] for f in d["frames"][:2]], [1, 2])   # … darin in Reihenfolge
        self.assertEqual({f["roll_title"] for f in d["frames"]}, {"Film A", "Film B"})


if __name__ == "__main__":
    unittest.main()
