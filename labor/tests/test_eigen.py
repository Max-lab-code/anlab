"""Tests der eigenen Filmsimulation (labor/filmlabor/eigen).

Aufruf aus dem Projektordner:
    tools/labor-venv/bin/python -m unittest discover -s labor/tests

Geprüft werden Eigenschaften, die jede Änderung an der Rechnung einhalten muss:
Grau ergibt die Datenblattkurven, die schnelle Rechnung je Pixel stimmt mit der
genauen überein, Mittelgrau wird neutral, hell bleibt hell, alle Filme lassen
sich entwickeln, die Filmdaten sind vollständig.
"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
import warnings
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "labor"))
warnings.filterwarnings("ignore")

from filmlabor.eigen import engine, katalog, material, spektrum as sp  # noqa: E402

NEGATIVE = [f for f in katalog.FILME if material.film(katalog.settings(f)["daten"]).kind == "negativ"]
SLIDES = [f for f in katalog.FILME if material.film(katalog.settings(f)["daten"]).kind == "dia"]


def lab(rgb_encoded: np.ndarray) -> np.ndarray:
    import colour
    d65 = colour.CCS_ILLUMINANTS["CIE 1931 2 Degree Standard Observer"]["D65"]
    return colour.XYZ_to_Lab(colour.sRGB_to_XYZ(np.clip(rgb_encoded, 0, 1)), d65)


class Grundlagen(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls._cache = engine.CACHE
        engine.CACHE = Path(cls._tmp.name)          # Tabellen nicht in den echten Cache schreiben

    @classmethod
    def tearDownClass(cls):
        engine.CACHE = cls._cache
        cls._tmp.cleanup()

    def test_filmdaten_vollstaendig(self):
        """Jede Datendatei hat Kennlinien, Empfindlichkeit und Farbstoffe in sinnvollen Bereichen."""
        for path in sorted(material.DATA.glob("*.json")):
            d = json.loads(path.read_text("utf-8"))
            with self.subTest(datei=path.name):
                self.assertIn(d["art"], ("negativ", "dia", "papier", "kinopositiv"))
                for k in "BGR":
                    c = np.array(d["char"][k])
                    self.assertGreater(len(c), 10)
                    self.assertTrue(np.all(np.diff(c[:, 0]) > 0), "Belichtung muss steigen")
                    s = np.array(d["sens"][k])
                    self.assertTrue(350 <= s[:, 0].min() and s[:, 0].max() <= 800)
                dye = d["dye"]
                self.assertTrue(all(k in dye for k in "YMC") or "neutral" in dye)

    def test_grau_ergibt_datenblatt(self):
        """Eine graue Belichtungsreihe ergibt trotz DIR-Kupplern die Datenblattkurven."""
        for fid in katalog.FILME:
            cfg = katalog.settings(fid)
            f = material.film(cfg["daten"])
            x = np.linspace(f.layer_x[0] + 2.5, f.layer_x[-1] - 2.5, 300)
            lh = np.repeat(x[:, None], 3, axis=1)
            got = f.status_from_amounts(engine.develop_layers(lh, cfg))
            ref = engine._corrected_densities(f, lh, cfg["daten"]) if f.kind == "dia" else f.densities(lh)
            with self.subTest(film=fid):
                self.assertLess(float(np.abs(got - ref).max()), 0.01)

    def test_glaettung_haelt_sich_ans_datenblatt(self):
        """Die geglätteten Schichtkurven weichen kaum von den Datenblattkurven ab."""
        for fid in katalog.FILME:
            f = material.film(katalog.settings(fid)["daten"])
            x = np.linspace(min(c.x.min() for c in f.curves), max(c.x.max() for c in f.curves), 300)
            st = np.column_stack([c(x) for c in f.curves])
            with self.subTest(film=fid):
                self.assertLess(float(np.abs(f.densities(np.repeat(x[:, None], 3, axis=1)) - st).max()), 0.04)

    def test_tonwert_abstimmung_haelt_grundlage(self):
        """Die Tonwert-Abstimmung (eigen/abstimmung) lässt Filmgrundlage und Empfindlichkeits-
        punkt wie im Datenblatt, und die Kennlinien steigen weiter."""
        for fid in NEGATIVE:
            cfg = katalog.settings(fid)
            if material.correction(cfg["daten"]) is None:
                continue
            f = material.film(cfg["daten"])
            # Grundlage der Datenblattkurve (steigend gemacht: manche ausgelesene Kurve hat im Fuß eine Delle)
            ref = np.array([np.maximum.accumulate(c.y).min() for c in f.reference_curves])
            with self.subTest(film=fid):
                self.assertLess(float(np.abs(f.dmin_status - ref).max()), 0.01)
                for c in f.curves:
                    self.assertTrue(np.all(np.diff(c.y) >= -1e-9))

    def test_gleichmaessige_flaeche_bleibt(self):
        """Die räumliche Hemmung verändert gleichmäßige Flächen nicht."""
        cfg = katalog.settings("portra400")
        img = np.full((24, 32, 3), -1.3, np.float32)
        img[..., 2] = -1.1
        flat = engine.develop_layers(img[:1, :1].reshape(1, 3), cfg)
        spatial = engine.develop_layers(img, cfg, sigma_px=2.0)
        self.assertLess(float(np.abs(spatial - flat).max()), 1e-4)

    def test_kanteneffekt_richtung(self):
        """An einer Kante wird die dichte Seite dichter, die dünne dünner (Eberhard-Effekt)."""
        cfg = katalog.settings("portra400")
        f = material.film(cfg["daten"])
        g = engine._gray_log_h(f)
        img = np.full((10, 80, 3), g - 0.6, np.float32)
        img[:, 40:] = g + 0.6
        d = engine.develop_layers(img, cfg, sigma_px=2.0)[5, :, 1]
        flat = engine.develop_layers(img, cfg)[5, :, 1]
        self.assertLess(d[38] - flat[38], 0)
        self.assertGreater(d[41] - flat[41], 0)

    def test_mittelgrau_neutral(self):
        """Mittelgrau bei Normalbelichtung wird ein neutrales Grau (Filterung des Vergrößerers)."""
        gray = np.full((1, 3), 0.184)
        for fid in NEGATIVE:
            out = engine.render_patches(gray, fid, 0.0, 0.0, 1.0)
            a, b = lab(out)[0, 1:]
            with self.subTest(film=fid):
                if katalog.settings(fid).get("ton", (0, 0))[0]:
                    # gewollter warmer Grundton (Gold, wie im spektrafilm-Weg): warm, aber nicht übertrieben
                    self.assertGreater(float(b), 3.0)
                    self.assertLess(float(np.hypot(a, b)), 15.0)
                else:
                    self.assertLess(float(np.hypot(a, b)), 1.5)

    def test_graukeil_steigt(self):
        """Mehr Licht gibt ein helleres Bild, bei jedem Film und jeder Belichtung."""
        ramp = (0.184 * 2.0 ** np.arange(-7, 6, 0.5))[:, None].repeat(3, axis=1)
        for fid in katalog.FILME:
            for dev in (-2.0, 0.0, 2.0):
                y = lab(engine.render_patches(ramp * 2.0 ** dev, fid, 0.2, dev, 0.62))[:, 0]
                with self.subTest(film=fid, abweichung=dev):
                    self.assertTrue(np.all(np.diff(y) > -0.3), f"Graukeil fällt: {np.round(y, 1)}")

    def test_papierweiss_und_schwarz(self):
        """Lichter enden am Papierweiß des Scans, Schatten in einem tiefen Schwarz."""
        ramp = (0.184 * 2.0 ** np.array([-9.0, 6.0]))[:, None].repeat(3, axis=1)
        for fid in NEGATIVE:
            out = engine.render_patches(ramp, fid, 0.2, 0.0, 0.62)
            lin = np.where(out <= 0.04045, out / 12.92, ((out + 0.055) / 1.055) ** 2.4)
            with self.subTest(film=fid):
                self.assertLess(abs(float(lin[1].mean()) - engine.SCAN_PAPER_WHITE), 0.08)
                self.assertLess(float(lin[0].mean()), 0.03)

    def test_tabellen_wie_genaue_rechnung(self):
        """Die schnelle Rechnung über Tabellen stimmt mit der genauen Rechnung überein."""
        rng = np.random.default_rng(1)
        patches = rng.uniform(0.005, 0.8, (6, 3)).astype(np.float32)
        img = np.repeat(np.repeat(patches[:, None, None, :], 8, axis=1), 8, axis=2).reshape(48, 8, 3)
        for fid in ("portra400", "superia400", "velvia100"):
            fast = engine.develop(img, fid, 0.2, 0.0, preview=True, print_exposure=0.62)
            exact = engine.render_patches(patches, fid, 0.2, 0.0, 0.62)
            got = fast.reshape(6, 8, 8, 3)[:, 4, 4]
            with self.subTest(film=fid):
                self.assertLess(float(np.abs(got - exact).max()), 0.02)

    def test_alle_filme_entwickeln(self):
        """Jeder Film lässt sich mit Korn, Halation und Nachbarschaft entwickeln."""
        rng = np.random.default_rng(2)
        img = rng.uniform(0.0, 0.7, (48, 72, 3)).astype(np.float32)
        for fid in katalog.FILME:
            out = engine.develop(img, fid, 0.2, -0.7, print_shift=0.3, preview=False, print_exposure=0.62, seed=3)
            with self.subTest(film=fid):
                self.assertEqual(out.shape, img.shape)
                self.assertTrue(np.isfinite(out).all())
                self.assertTrue((out >= 0).all() and (out <= 1).all())

    def test_belichtung_proportional_und_grau_neutral(self):
        """Doppeltes Licht = +0,301 log H in jeder Schicht; Grau belichtet alle Schichten gleich."""
        rng = np.random.default_rng(4)
        rgb = rng.uniform(0.01, 1, (200, 3)).astype(np.float32)
        for fid in ("portra400", "vision200t", "velvia100"):
            cfg = katalog.settings(fid)
            a = engine.scene_to_log_h(rgb, cfg, 0.0)
            b = engine.scene_to_log_h(rgb * 2, cfg, 0.0)
            g = engine.scene_to_log_h(np.full((1, 3), 0.184, np.float32), cfg, 0.0)[0]
            with self.subTest(film=fid):
                self.assertLess(float(np.abs(b - a - np.log10(2)).max()), 1e-3)
                self.assertLess(float(np.ptp(g)), 0.002)

    def test_spektren_treffen_echte_gegenstaende(self):
        """Gemessene Spektren (ColorChecker, CIE-Testfarben): Belichtung der Schichten aus der
        Kamerafarbe weicht im Mittel höchstens 0,04 log H je Schicht von der echten ab."""
        import colour
        sets = [list(colour.SDS_COLOURCHECKERS["ColorChecker N Ohta"].values()),
                list(colour.quality.datasets.SDS_TCS["CIE 2024"].values())]
        ill, cmf = sp.illuminant("D50"), sp.cmf()
        wp = colour.CCS_ILLUMINANTS["CIE 1931 2 Degree Standard Observer"]["D50"]
        cfg = katalog.settings("portra400")
        w = engine._layer_weights(cfg["daten"], cfg["licht"])
        for sds in sets:
            refl = np.array([sp.on_grid(s.wavelengths, s.values, outside="hold") for s in sds])
            xyz = (refl * ill) @ cmf / (ill @ cmf[:, 1])
            pp = colour.XYZ_to_RGB(xyz, "ProPhoto RGB", illuminant=wp, apply_cctf_encoding=False)
            true = np.log10(refl @ w.T)
            lh = engine.scene_to_log_h(pp.astype(np.float32), cfg, 0.0)
            d = (lh - lh.mean(0)) - (true - true.mean(0))
            self.assertLess(float(np.abs(d).mean(0).max()), 0.04)


if __name__ == "__main__":
    unittest.main()
