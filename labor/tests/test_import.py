"""Tests des RAW-Imports mit Dateien, die nur in der Cloud liegen (filmlabor/importer.py).

Echte Cloud-Dateien lassen sich im Test nicht anlegen. Deshalb wird die Abfrage `in_cloud`
getauscht; geprüft wird, dass solche Dateien erst auf Wunsch gelesen werden.

Aufruf aus dem Projektordner:
    tools/labor-venv/bin/python -m unittest discover -s labor/tests
"""

from __future__ import annotations

import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "labor"))

from filmlabor import importer  # noqa: E402


class CloudImport(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ordner = Path(self.tmp.name)
        self.wolke: set[str] = set()
        self.gelesen: list[str] = []
        for name in ("A.arw", "B.ARW", "C.dng"):
            (self.ordner / name).write_bytes(b"roh")
        (self.ordner / "D.jpg").write_bytes(b"jpg")
        os.utime(self.ordner / "A.arw", (1_790_000_000, 1_790_000_000))
        self.wolke.add(str(self.ordner / "A.arw"))
        self.wolke.add(str(self.ordner / "B.ARW"))

        def lesen(p):
            self.gelesen.append(str(p))
            return {"date": "2026:01:02 03:04:05", "camera": "Probe", "iso": 100}

        def holen(p):
            self.wolke.discard(str(p))

        for ziel, ersatz in (("in_cloud", lambda p: str(p) in self.wolke), ("read_exif", lesen), ("herunterladen", holen)):
            start = mock.patch.object(importer, ziel, ersatz)
            start.start()
            self.addCleanup(start.stop)
        importer._exif_cache.clear()
        importer._laden_gesamt = 0
        importer._laden_fertig.clear()
        importer._laden_fehler.clear()

    def warten(self):
        for _ in range(200):
            s = importer.laden_stand()
            if not s["laeuft"]:
                return s
            time.sleep(0.01)
        self.fail("Laden wird nicht fertig")

    def test_auflisten_liest_keine_cloud_dateien(self):
        s = importer.scan(str(self.ordner), set())
        self.assertEqual(s["count"], 3, "D.jpg ist kein RAW; Endung klein oder groß ist egal")
        items = {i["name"]: i for d in s["days"] for i in d["items"]}
        self.assertEqual(self.gelesen, [str(self.ordner / "C.dng")], "Nur die Datei auf dem Mac wird gelesen")
        self.assertTrue(items["A.arw"]["cloud"])
        self.assertEqual(items["A.arw"]["thumb"], "", "Keine Vorschau, sie würde das Laden auslösen")
        self.assertFalse(items["C.dng"]["cloud"])
        self.assertTrue(items["C.dng"]["thumb"])
        self.assertTrue(items["A.arw"]["date"].startswith(time.strftime("%Y-%m-%d", time.localtime(1_790_000_000))),
                        "Das Datum kommt ohne Laden aus der Datei")

    def test_vorschau_loest_keinen_download_aus(self):
        with self.assertRaises(FileNotFoundError):
            importer.thumbnail(str(self.ordner / "A.arw"))

    def test_laden_bringt_die_bilder_einzeln(self):
        a, b = str(self.ordner / "A.arw"), str(self.ordner / "B.ARW")
        importer.laden_starten([a, b, str(self.ordner / "C.dng")], set())
        s = self.warten()
        self.assertEqual(s["gesamt"], 2, "C.dng ist schon da")
        self.assertEqual({i["path"] for i in s["fertig"]}, {a, b})
        self.assertTrue(all(not i["cloud"] and i["thumb"] and i["camera"] == "Probe" for i in s["fertig"]))
        self.assertEqual(self.wolke, set())
        self.assertEqual(s["offen"], [])

    def test_stand_nennt_nur_was_wirklich_laedt(self):
        self.addCleanup(importer._laden_warten.clear)
        self.addCleanup(importer._laden_jetzt.clear)
        with importer._laden_lock:
            importer._laden_warten.append("x.arw")
            importer._laden_jetzt.add("y.arw")
        self.assertEqual(importer.laden_stand()["offen"], ["x.arw", "y.arw"])

    def test_fehler_betrifft_nur_das_eine_bild(self):
        a, b = str(self.ordner / "A.arw"), str(self.ordner / "B.ARW")

        def holen(p):
            if str(p) == a:
                raise OSError(60, "Zeitüberschreitung")
            self.wolke.discard(str(p))

        with mock.patch.object(importer, "herunterladen", holen):
            importer.laden_starten([a, b], set())
            s = self.warten()
        self.assertEqual(s["fehler"], {a: "Zeitüberschreitung"})
        self.assertEqual([i["path"] for i in s["fertig"]], [b])

    def test_anhalten_laesst_den_rest_in_der_cloud(self):
        with importer._laden_lock:
            importer._laden_warten.extend(["x.arw", "y.arw"])
            importer._laden_gesamt = 3
        s = importer.laden_stoppen()
        self.assertEqual(s["gesamt"], 1)
        self.assertEqual(importer._laden_warten, [])

    def test_echte_datei_gilt_nicht_als_cloud(self):
        mock.patch.stopall()
        self.assertFalse(importer.in_cloud(self.ordner / "A.arw"))
        self.assertFalse(importer.in_cloud(self.ordner / "fehlt.arw"))
        importer.herunterladen(self.ordner / "A.arw")


if __name__ == "__main__":
    unittest.main()
