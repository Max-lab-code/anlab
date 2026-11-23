"""Tests für eigene Filme (labor/filmlabor/eigen/eigene_filme.py).

Aufruf aus dem Projektordner:
    tools/labor-venv/bin/python -m unittest discover -s labor/tests
"""

from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
import unittest
import warnings
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "labor"))
warnings.filterwarnings("ignore")

from filmlabor import catalog, films  # noqa: E402
from filmlabor.eigen import eigene_filme, engine, katalog  # noqa: E402

BEISPIELE = ROOT / "labor" / "filmlabor" / "eigen" / "beispiele"


class EigeneFilme(unittest.TestCase):
    def setUp(self):
        self._dir = tempfile.TemporaryDirectory()
        self.folder = Path(self._dir.name)
        os.environ["FILMLABOR_EIGENE_FILME"] = str(self.folder)
        self._cache = engine.CACHE
        engine.CACHE = self.folder / "cache"

    def tearDown(self):
        os.environ.pop("FILMLABOR_EIGENE_FILME", None)
        engine.CACHE = self._cache
        self._dir.cleanup()

    def write(self, data: dict, name: str | None = None):
        (self.folder / (name or f"{data['id']}.json")).write_text(json.dumps(data), "utf-8")

    def test_beispiele_laden(self):
        for p in BEISPIELE.glob("*.json"):
            shutil.copy(p, self.folder / p.name)
        self.assertEqual(eigene_filme.fehler(), {})
        ids = set(eigene_filme.all_films())
        self.assertEqual(ids, {p.stem for p in BEISPIELE.glob("*.json")})
        for fid in ids:
            with self.subTest(film=fid):
                self.assertIn(fid, katalog.supported())
                self.assertTrue(films.stock_for(fid).eigen_only)
                self.assertTrue(any(f["id"] == fid for f in catalog.all_films()))
                rec = catalog.camera_recipe(catalog.find(fid))
                self.assertEqual(rec["id"], fid)

    def test_entwickeln(self):
        shutil.copy(BEISPIELE / "portra400-kraeftig.json", self.folder)
        img = np.random.default_rng(0).uniform(0, 0.7, (40, 60, 3)).astype(np.float32)
        out = engine.develop(img, "portra400-kraeftig", 0.2, 0.0, print_exposure=0.62, seed=1)
        self.assertTrue(np.isfinite(out).all() and out.shape == img.shape)

    def test_kontrast_wirkt(self):
        self.write({"id": "steil", "name": "Steil", "basis": "portra400", "film": {"kontrast": 1.3}})
        ramp = (0.184 * 2.0 ** np.array([-2.0, 2.0]))[:, None].repeat(3, axis=1)
        base = engine.render_patches(ramp, "portra400", 0.2, 0.0, 0.62)[:, 1]
        steep = engine.render_patches(ramp, "steil", 0.2, 0.0, 0.62)[:, 1]
        self.assertGreater(steep[1] - steep[0], base[1] - base[0])

    def test_saettigung_wirkt(self):
        self.write({"id": "bunt", "name": "Bunt", "basis": "portra400", "film": {"saettigung": 2.0}})
        red = np.array([[0.30, 0.06, 0.05]])
        a = engine.render_patches(red, "portra400", 0.2, 0.0, 0.62)[0]
        b = engine.render_patches(red, "bunt", 0.2, 0.0, 0.62)[0]
        self.assertGreater(np.ptp(b), np.ptp(a))

    def test_andere_iso_belichtet_anders(self):
        """Ein eigener Film mit doppelter ISO bekommt ein dünneres Negativ (eine Blende weniger Licht)."""
        self.write({"id": "push", "name": "Push", "basis": "portra400", "iso": 800})
        gray = np.full((1, 3), 0.184, np.float32)
        a = engine.scene_to_log_h(gray, katalog.settings("portra400"), 0.0)
        b = engine.scene_to_log_h(gray, katalog.settings("push"), 0.0)
        self.assertAlmostEqual(float((a - b).mean()), float(np.log10(2)), places=3)

    def test_basis_kette(self):
        self.write({"id": "a1", "name": "A", "basis": "portra400", "film": {"kontrast": 1.1}})
        self.write({"id": "a2", "name": "B", "basis": "a1", "film": {"kontrast": 1.1}})
        cfg = katalog.settings("a2")
        self.assertIn("g=1.21,1.21,1.21", cfg["daten"])
        self.assertEqual(eigene_filme.root_base("a2"), "portra400")

    def test_fehler_werden_gemeldet(self):
        self.write({"id": "portra400", "name": "x", "basis": "portra400"}, "doppelt.json")
        self.write({"id": "ohne-basis", "name": "x", "basis": "gibtsnicht"})
        self.write({"id": "zu-steil", "name": "x", "basis": "portra400", "film": {"kontrast": 9}})
        self.write({"id": "Gross", "name": "x", "basis": "portra400"})
        (self.folder / "kaputt.json").write_text("{ kein json", "utf-8")
        err = eigene_filme.fehler()
        self.assertEqual(set(err), {"doppelt.json", "ohne-basis.json", "zu-steil.json", "Gross.json", "kaputt.json"})
        self.assertEqual(eigene_filme.all_films(), {})


if __name__ == "__main__":
    unittest.main()
