"""Labor-Werkbank: ein Bild Schritt für Schritt durch die eigene Filmsimulation.

Wie in einem echten Labor wird jede Stufe sichtbar, und an jeder Stufe gibt es die
Regler, die man dort auch in der Hand hätte:

1. Motiv          – das Licht der Szene (RAW, mit dem Farbausgleich des Labors)
2. Belichtung     – das latente Bild in den drei Schichten (blau-, grün-, rotempfindlich)
3. Entwicklung    – die Farbstoffe, die jede Schicht gebildet hat (Gelb, Purpur, Blaugrün), mit Korn
4. Negativ        – das fertige Negativ auf dem Leuchttisch (mit oranger Maske)
5. Vergrößerer    – das Licht, das durch Negativ und Filterkopf auf das Papier fällt
6. Abzug          – das entwickelte Fotopapier unter Normlicht
7. Scan           – der Abzug, gescannt wie im Labor (Papierweiß, Schärfe)
Diafilme haben keinen Abzug: Nach der Entwicklung folgt das Dia auf dem Leuchttisch, dann der Scan.

Gerechnet wird mit genau den Funktionen der eigenen Simulation (eigen/engine.py), auf
WERKBANK_SIZE Pixel verkleinert, damit Regler schnell antworten. Die Zwischenbilder liegen
im Speicher (die letzten paar Läufe) und werden über /werkbank/bild ausgeliefert.
"""

from __future__ import annotations

import threading
import time
import uuid
from collections import OrderedDict
from functools import lru_cache

import numpy as np

from . import compare, develop
from .eigen import engine as eg, katalog, material, spektrum as sp

WERKBANK_SIZE = 1000
SIZES = (1000, 2000, 3000)                # wählbare Rechengröße (lange Seite): schnell … Detail zum Zoomen
_lock = threading.Lock()
_runs: "OrderedDict[str, dict]" = OrderedDict()
_source: tuple[str, np.ndarray, dict] | None = None

PAPER_NAMES = {
    "endura": "Kodak Endura Premier", "portra_endura": "Kodak Portra Endura", "supra_endura": "Kodak Supra Endura",
    "ultra_endura": "Kodak Ultra Endura", "crystal_archive2": "Fuji Crystal Archive Typ II",
    "kodak2383": "Kodak Vision 2383 (Kinopositiv)",
}

# Regler: Name → (Vorgabe, kleinster, größter Wert)
REGLER = {
    "aufnahme_ev": (0.0, -3.0, 3.0),      # mehr/weniger Licht bei der Aufnahme (Blenden)
    "ausgleich": (True, None, None),      # Labor gleicht eine Fehlbelichtung beim Abzug aus
    "entwicklung": (1.0, 0.7, 1.5),       # Entwicklung: Gradation des Films (Pull < 1 < Push)
    "farbtrennung": (1.0, 0.0, 2.5),      # Stärke der DIR-Kuppler
    "korn": (1.0, 0.0, 3.0),              # Korn (Faktor)
    "lichthof": (1.0, 0.0, 4.0),          # Lichthof um helle Lichter (Faktor)
    "filter_y": (0.0, -40.0, 40.0),       # Filterkopf: zusätzlich Gelb/Purpur/Blaugrün (CC-Einheiten)
    "filter_m": (0.0, -40.0, 40.0),
    "filter_c": (0.0, -40.0, 40.0),
    "abzug_ev": (0.0, -3.0, 3.0),         # Belichtungszeit des Abzugs: heller (+) / dunkler (−), Blenden
}


SF_PAPERS = {"endura": "kodak_endura_premier", "portra_endura": "kodak_portra_endura",
             "supra_endura": "kodak_supra_endura", "ultra_endura": "kodak_ultra_endura",
             "crystal_archive2": "fujifilm_crystal_archive_typeii", "kodak2383": "kodak_2383"}


def spektrafilm_ok() -> bool:
    try:
        import spektrafilm  # noqa: F401
        return True
    except ImportError:
        return False


def films() -> list[dict]:
    """Filme der Werkbank (eigene Simulation), mit Art und Papier; sf = auch mit spektrafilm."""
    from .catalog import all_films
    from .films import stock_for
    by_id = {f["id"]: f for f in all_films()}
    out = []
    for fid in katalog.supported():
        cfg = katalog.settings(fid)
        if cfg is None or fid not in by_id:
            continue
        kind = material.film(cfg["daten"]).kind
        st = stock_for(fid)
        out.append({"id": fid, "name": by_id[fid]["name"], "kind": kind, "papier": cfg.get("papier"),
                    "custom": bool(by_id[fid].get("custom")),
                    "sf": bool(st.film_profile) and not st.eigen_only})
    return out


def info() -> dict:
    return {"films": films(), "papers": [{"id": k, "name": v} for k, v in PAPER_NAMES.items()],
            "regler": {k: v[0] for k, v in REGLER.items()}, "spektrafilm": spektrafilm_ok()}


def _clean(regler: dict, film_id: str) -> dict:
    out = {}
    for k, (default, lo, hi) in REGLER.items():
        v = regler.get(k, default)
        if isinstance(default, bool):
            out[k] = bool(v)
        else:
            out[k] = float(np.clip(float(v), lo, hi))
    papier = regler.get("papier") or katalog.settings(film_id).get("papier")
    out["papier"] = papier if papier in PAPER_NAMES else katalog.settings(film_id).get("papier")
    return out


def _config(film_id: str, r: dict) -> dict:
    """Einstellungen der eigenen Simulation mit den Reglern der Werkbank."""
    cfg = dict(katalog.settings(film_id))
    if abs(r["entwicklung"] - 1.0) > 1e-6:
        base, gamma = material.split_key(cfg["daten"])
        k = round(r["entwicklung"] * 20) / 20                 # in 0,05er Schritten: wenige Tabellen
        cfg["daten"] = material.join_key(base, [g * k for g in gamma])
    cfg["dir"] = float(cfg.get("dir", 0.18)) * r["farbtrennung"]
    strength, radius = cfg["halation"]
    cfg["halation"] = (tuple(float(s) * r["lichthof"] for s in strength), radius)
    if r.get("papier"):
        cfg["papier"] = r["papier"]
    return cfg


def _load(roll_id: str, number: int, size: int = WERKBANK_SIZE) -> tuple[np.ndarray, dict, float]:
    """RAW des Bildes (verkleinert), Aufnahmedaten, Wunsch heller/dunkler des Films."""
    global _source
    from .metadata import read_exif
    raw, adjust = compare._source(roll_id, number)
    key = f"{raw}|{raw.stat().st_mtime}|{size}"
    if _source is None or _source[0] != key:
        img = develop.load_raw(raw, max_size=size)
        _source = (key, img, read_exif(raw))
    return _source[1], _source[2], adjust


# ----- Bilder der Stufen ------------------------------------------------------------------

def _jpeg(lin: np.ndarray, encoded: bool = False) -> bytes:
    img = lin if encoded else sp.srgb_encode(np.clip(lin, 0.0, 1.0))
    return develop.jpeg_bytes(np.asarray(img, np.float32), quality=88)


def _gray(v: np.ndarray) -> bytes:
    return develop.jpeg_bytes(np.repeat(np.clip(v, 0, 1)[..., None], 3, axis=2).astype(np.float32), quality=88)


@lru_cache(maxsize=None)
def _single_dye_table(daten: str, layer: int) -> np.ndarray:
    """Farbe eines einzelnen Farbstoffs im Durchlicht (D50), je Menge 0 … A_MAX (256 × 3, linear)."""
    f = material.film(daten)
    a = np.linspace(0.0, eg.A_MAX, 256)
    view, cmf = sp.illuminant("D50"), sp.cmf()
    spec = 10.0 ** -(a[:, None] * f.dyes[layer][None, :])
    xyz = (spec * view) @ cmf / (view @ cmf[:, 1])
    return np.clip(xyz @ sp.xyz_d50_to_srgb().T, 0, 1)


def _lookup1(table: np.ndarray, v: np.ndarray) -> np.ndarray:
    idx = np.clip(v / eg.A_MAX * 255.0, 0, 255)
    i0 = np.floor(idx).astype(int)
    i1 = np.minimum(i0 + 1, 255)
    t = (idx - i0)[..., None]
    return table[i0] * (1 - t) + table[i1] * t


@lru_cache(maxsize=8)
def _negative_light_table(daten: str, light: str) -> np.ndarray:
    """Farbe des ganzen Negativs im Durchlicht (Leuchttisch D50 bzw. Lampe des Vergrößerers),
    Tabelle 33³ über die Farbstoffmengen, linear sRGB, das Licht selbst = Weiß."""
    f = material.film(daten)
    n = 33
    g = np.linspace(0.0, eg.A_MAX, n)
    grid = np.stack(np.meshgrid(g, g, g, indexing="ij"), axis=-1).reshape(-1, 3)
    lamp = sp.blackbody(eg.ENLARGER_K) if light == "lampe" else sp.illuminant("D50")
    cmf = sp.cmf()
    white = lamp @ cmf / (lamp @ cmf[:, 1])
    spec = 10.0 ** -f.spectral_from_amounts(grid)
    xyz = (spec * lamp) @ cmf / (lamp @ cmf[:, 1])
    m = sp.xyz_d50_to_srgb() @ sp.adapt_to_d50(white)
    m = m / (m @ white)[:, None]
    rgb = np.maximum(xyz @ m.T, 1e-6)
    return np.log10(rgb).reshape(n, n, n, 3).astype(np.float32)


def _lookup3(table: np.ndarray, am: np.ndarray) -> np.ndarray:
    """Trilinear in der 33³-Tabelle (log), Ergebnis linear."""
    from scipy.ndimage import map_coordinates
    n = table.shape[0]
    c = np.clip(am / eg.A_MAX * (n - 1), 0, n - 1)
    flat = c.reshape(-1, 3).T
    out = np.stack([map_coordinates(table[..., k], flat, order=1, mode="nearest") for k in range(3)], axis=-1)
    return (10.0 ** out).reshape(am.shape)


# ----- Lauf -------------------------------------------------------------------------------

def run(roll_id: str, number: int, film_id: str, regler: dict, engine: str = "eigen", size: int = WERKBANK_SIZE) -> dict:
    """Ein Bild mit einem Film durch alle Stufen. Ergebnis: Stufen mit Text, Werten und Bild-URLs.
    engine: "eigen" (eigene Simulation) oder "spektrafilm"."""
    from .fast import add_halation, sharpen

    if engine == "spektrafilm":
        return run_spektrafilm(roll_id, number, film_id, regler, size)
    if katalog.settings(film_id) is None:
        raise ValueError("Diesen Film gibt es in der eigenen Simulation nicht.")
    r = _clean(regler, film_id)
    t0 = time.time()
    with _lock:
        img, meta, adjust = _load(roll_id, number, min(SIZES, key=lambda v: abs(v - int(size))))
        cfg = _config(film_id, r)
        neg = material.film(cfg["daten"])
        slide = neg.kind == "dia"
        img = develop.lab_color_balance(img.copy())
        deviation = float(meta["bias_ev"]) if meta.get("program") != 1 and meta.get("bias_ev") is not None \
            else develop.measure_deviation_eigen(img)
        cal = develop.calibration_for(meta.get("model"))
        if not slide:
            deviation -= develop.night_lift_ev(meta) + adjust
        dev = 0.0 if slide else round(deviation * 3) / 3
        film_ev = cal + dev
        a = r["aufnahme_ev"]
        x = img * np.float32(2.0 ** (a - dev))
        if slide:
            x = x * np.float32(2.0 ** adjust)
        h, w = x.shape[:2]
        stufen, bilder = [], {}

        def stufe(key, titel, text, werte, imgs):
            for i, (label, data) in enumerate(imgs):
                bilder[f"{key}{i}"] = data
            stufen.append({"key": key, "titel": titel, "text": text, "werte": werte,
                           "bilder": [{"label": label, "k": f"{key}{i}"} for i, (label, _) in enumerate(imgs)]})

        # 1. Motiv
        scene = np.asarray(x * np.float32(2.0 ** film_ev), np.float32) @ sp.prophoto_to_srgb().T.astype(np.float32)
        stufe("motiv", "Motiv", "Das Licht der Szene, wie es durch das Objektiv auf den Film fällt (aus dem RAW, mit dem "
              "Farbausgleich des Labors). Noch ganz ohne Film: Helle Stellen sind hier einfach abgeschnitten.",
              [f"Belichtung gegenüber dem Belichtungsmesser: {a:+.1f} Blenden".replace(".", ","),
               f"Lichtart des Films: {'Kunstlicht 3200 K' if cfg['licht'] == '3200K' else 'Tageslicht'}"],
              [("Szene", _jpeg(scene))])

        # Halation und Belichtung je Schicht
        strength, radius = cfg["halation"]
        xh = add_halation(x * np.float32(2.0 ** film_ev), strength, radius) * np.float32(2.0 ** -film_ev)
        log_h = eg.scene_to_log_h(xh, cfg, film_ev)
        g = eg._gray_log_h(neg, eg.iso_shift(cfg)) + film_ev * eg.LOG2
        lat = [(_gray((log_h[..., i] - g + 2.4) / 3.6)) for i in range(3)]
        stufe("belichtung", "Belichtung", "Das latente Bild: In jeder der drei Schichten hat das Licht Silberkörner "
              "verändert, sichtbar ist noch nichts. Hell = viel Licht. Die Schichten sehen verschiedene Farben: "
              "die oberste Blau, die mittlere Grün, die unterste Rot. Rote Dinge sind deshalb nur in der Rotschicht hell. "
              "Auch der Lichthof entsteht hier: Licht, das an der Filmrückseite zurückgeworfen wird.",
              [f"Lichthof: {r['lichthof']:.1f} × der Stärke des Films".replace(".", ",")],
              [("Blauempfindliche Schicht", lat[0]), ("Grünempfindliche Schicht", lat[1]),
               ("Rotempfindliche Schicht", lat[2])])

        # 2. Entwicklung: Farbstoffe je Schicht, Korn
        am = eg.develop_layers(log_h, cfg, eg.DIR_RADIUS_UM / (36000.0 / w))
        grain = r["korn"] * eg.grain_amount(cfg, deviation)
        if r["korn"] > 0 and eg.GRAIN_MODELL == "negativ":
            am = eg.add_grain(am, cfg, seed=7, amount=grain)

        def scan_grain(img_out):
            """Korn auf dem fertigen Abzug (eg.GRAIN_MODELL == "abzug"), wie im Labor."""
            if r["korn"] > 0 and eg.GRAIN_MODELL == "abzug":
                from .fast import add_grain as print_grain
                return print_grain(img_out, int(cfg["iso"]), amount=grain, seed=7)
            return img_out
        am = np.maximum(am + eg.tone_offset(cfg), 0.0)
        names = ("Gelb (aus der Blauschicht)", "Purpur (aus der Grünschicht)", "Blaugrün (aus der Rotschicht)")
        dyes = [(names[i], _jpeg(_lookup1(_single_dye_table(cfg["daten"], i), am[..., i]))) for i in range(3)]
        if slide:
            text = ("Umkehrentwicklung: Zuerst wird das Silberbild entwickelt, dann der Rest belichtet und farbig "
                    "entwickelt. Wo viel Licht war, bleibt wenig Farbstoff: Das Dia ist gleich ein Positiv.")
        else:
            text = ("Der Farbentwickler bildet dort Farbstoff, wo Silber entsteht: in der Blauschicht Gelb, in der "
                    "Grünschicht Purpur, in der Rotschicht Blaugrün. Ein Hemmstoff (DIR-Kuppler) bremst dabei die "
                    "Nachbarschichten: Das trennt die Farben und betont Kanten."
                    + (" Das Korn kommt von den einzelnen Farbstoffwolken." if eg.GRAIN_MODELL == "negativ" else
                       " Das Korn wird, wie im Labor, erst im Scan sichtbar gemacht (Station 7)."))
        stufe("entwicklung", "Entwicklung", text,
              [f"Entwicklung: {r['entwicklung']:.2f} × Gradation{' (Push)' if r['entwicklung'] > 1.02 else ' (Pull)' if r['entwicklung'] < 0.98 else ''}".replace(".", ","),
               f"Farbtrennung (DIR): {r['farbtrennung']:.1f} ×".replace(".", ","),
               f"Korn: {r['korn']:.1f} × (Print Grain Index {cfg['korn']})".replace(".", ",")],
              dyes)

        # 3. Negativ bzw. Dia auf dem Leuchttisch
        box = _lookup3(_negative_light_table(cfg["daten"], "leuchttisch"), am)
        if slide:
            m, _, flare = eg.scan_params(cfg)
            log_xyz = eg.apply(am, eg.lut_view(cfg["daten"]), 0.0, eg.A_MAX, False)
            box_img = eg.finish(log_xyz, m, 1.0, flare)
            stufe("negativ", "Dia", "Das fertige Dia auf dem Leuchttisch: hell, wo viel Licht war, in natürlichen Farben.",
                  [], [("Dia auf dem Leuchttisch", _jpeg(box_img, encoded=True))])
        else:
            base = float(_lookup3(_negative_light_table(cfg["daten"], "leuchttisch"), np.zeros((1, 3)))[0].mean())
            gray = neg.status_from_amounts(eg._gray_amounts(neg, eg.iso_shift(cfg)))[0]
            stufe("negativ", "Negativ", "Das fertige Negativ auf dem Leuchttisch: hell und dunkel vertauscht, Farben in "
                  "ihren Gegenfarben. Die orange Grundfärbung ist die Farbmaske: Sie gleicht die Nebenfarben der "
                  "Farbstoffe aus und wird beim Abzug weggefiltert.",
                  [f"Dichte Mittelgrau (Blau/Grün/Rot): {gray[0]:.2f} / {gray[1]:.2f} / {gray[2]:.2f}".replace(".", ","),
                   f"Dichte der Maske: {neg.dmin_status[0]:.2f} / {neg.dmin_status[1]:.2f} / {neg.dmin_status[2]:.2f}".replace(".", ",")],
                  [("Negativ auf dem Leuchttisch", _jpeg(np.clip(box * (0.92 / base), 0, 1)))])

        if slide:
            m, scale, flare = eg.scan_params(cfg)
            out = scan_grain(sharpen(eg.finish(log_xyz, m, scale, flare).astype(np.float32), eg.SCAN_SHARPEN))
            stufe("scan", "Scan", "Das Dia, gescannt: klarer Film = Weiß des Scans, leicht geschärft.", [],
                  [("Scan", develop.jpeg_bytes(out, quality=90))])
        else:
            # 4. Vergrößerer
            filters, _ = eg._filter_pack(cfg["daten"], cfg["licht"], round(eg.iso_shift(cfg), 4), cfg["papier"])
            user = np.array([r["filter_y"], r["filter_m"], r["filter_c"]]) / 100.0     # Dichte je Kanal B, G, R
            total = filters - user
            cc = np.round((total.max() - total) * 100).astype(int)
            print_ev = film_ev + (a if r["ausgleich"] else 0.0)
            offset = eg.paper_offset(cfg, print_ev, develop.PRINT_EXPOSURE, -r["abzug_ev"] * eg.LOG2)
            proj = _lookup3(_negative_light_table(cfg["daten"], "lampe"), am)
            # Filterkopf als Faktor je Farbe (genähert: Gelb nimmt Blau, Purpur Grün, Blaugrün Rot)
            proj = proj * (10.0 ** (total - total.max()))[::-1][None, None, :]
            pmax = float(np.percentile(proj.mean(axis=2), 99.5))
            stufe("vergroesserer", "Vergrößerer", "Die Lampe (Halogen, 3200 K) leuchtet durch den Filterkopf und das "
                  "Negativ auf das Fotopapier. So sieht das projizierte Bild auf dem Grundbrett aus. Mit den Filtern "
                  "stellt man die Farbe ein (mehr Gelb = Abzug weniger gelb, mehr Purpur = weniger purpur), mit der "
                  "Belichtungszeit die Helligkeit (länger = dunkler).",
                  [f"Filterkopf gesamt: Gelb {cc[0]} · Purpur {cc[1]} · Blaugrün {cc[2]} (CC)",
                   f"davon Ihre Korrektur: Gelb {r['filter_y']:+.0f} · Purpur {r['filter_m']:+.0f} · Blaugrün {r['filter_c']:+.0f}",
                   f"Belichtungszeit: {2.0 ** -r['abzug_ev']:.2f} × der Normzeit".replace(".", ",")
                   + ("" if r["ausgleich"] else " (ohne Ausgleich der Aufnahmebelichtung)")],
                  [("Projektion auf dem Grundbrett", _jpeg(np.clip(proj / max(pmax, 1e-6) * 0.9, 0, 1)))])

            # 5. Abzug
            log_e = eg.apply(am, eg.lut_enlarger(cfg), 0.0, eg.A_MAX, False) + np.float32(offset)
            log_e = log_e - np.float32(user)[None, None, :]
            pa = eg.paper_layers(log_e, cfg["papier"])
            log_xyz = eg.apply(pa, eg.lut_view(cfg["papier"]), 0.0, eg.PAPER_A_MAX, False)
            m, scale, flare = eg.scan_params(cfg)
            pap = material.paper(cfg["papier"])
            stufe("abzug", "Abzug", "Das Fotopapier hat dieselben drei Schichten wie der Film und bildet wieder "
                  "Gelb, Purpur und Blaugrün, diesmal aus dem Negativ: Aus dem Negativ wird ein Positiv. Hier unter "
                  "Normlicht, bezogen auf ein perfekt weißes Blatt; Papierweiß ist deshalb leicht grau.",
                  [f"Papier: {PAPER_NAMES.get(cfg['papier'], cfg['papier'])}",
                   f"Papier: Dichte Weiß {pap.dmin_status.mean():.2f}, tiefstes Schwarz {np.mean([c.dmax for c in pap.curves]):.2f}".replace(".", ",")],
                  [("Abzug unter Normlicht", _jpeg(eg.finish(log_xyz, m, 1.0, flare), encoded=True))])

            # 6. Scan
            out = scan_grain(sharpen(eg.finish(log_xyz, m, scale, flare).astype(np.float32), eg.SCAN_SHARPEN))
            stufe("scan", "Scan", "Der Abzug, gescannt wie im Labor: Papierweiß wird zum hellen Weiß des Scans, "
                  "dazu eine leichte Schärfung. Das ist das fertige Bild.", [],
                  [("Scan", develop.jpeg_bytes(out, quality=90))])

        kurven = _kurven_eigen(film_id, r, cal, dev)
        run_id = uuid.uuid4().hex[:12]
        _runs[run_id] = bilder
        while len(_runs) > 6:
            _runs.popitem(last=False)
    for s in stufen:
        for b in s["bilder"]:
            b["url"] = f"/werkbank/bild?id={run_id}&k={b['k']}"
    return {"ok": True, "id": run_id, "stufen": stufen, "regler": r, "dia": slide, "engine": "eigen",
            "sekunden": round(time.time() - t0, 1), "size": [w, h], "kurven": kurven}


# ----- Kurven für die Diagramme der Werkbank ------------------------------------------------
# Was hinter einem Film steckt, als Zahlen für die Oberfläche (web/werkbank.js zeichnet sie):
#   film:     Kennlinie des Negativs/Dias – Dichte je Schicht über der Belichtung der Szene
#   papier:   Kennlinie des Fotopapiers und wo die Graustufen der Szene darauf landen
#   gesamt:   Graukeil der Szene → fertiger Scan (sRGB je Kanal)
#   empf:     spektrale Empfindlichkeit der drei Schichten
#   farbe:    Farbstoffe des Films (spektrale Dichte)
# Jeweils "jetzt" (mit den Reglern) und "vorgabe" (Regler auf den Werten des Films).

K_STOPS = np.round(np.arange(-8.0, 6.01, 0.25), 2)
K_POINTS = (-6, -4, -2, 0, 2, 4)


def _ramp(a: float, dev: float) -> np.ndarray:
    return ((0.184 * 2.0 ** K_STOPS)[:, None].repeat(3, axis=1) * 2.0 ** (a - dev)).astype(np.float32)


def _r4(v) -> list:
    return np.round(np.nan_to_num(np.asarray(v, float)), 4).tolist()


def _chain_eigen(cfg: dict, r: dict, cal: float, dev: float, slide: bool) -> dict:
    """Graukeil durch die eigene Simulation (Grau: DIR-Kuppler ändern die Kennlinie nicht)."""
    a = r["aufnahme_ev"]
    film_ev = cal + dev
    neg = material.film(cfg["daten"])
    lh = eg.scene_to_log_h(_ramp(a, dev), cfg, film_ev)
    am = np.maximum(neg.dye_amounts(lh) + eg.tone_offset(cfg), 0.0)
    out = {"film": neg.status_from_amounts(am)}
    m, scale, flare = eg.scan_params(cfg)
    if slide:
        out["rgb"] = eg.finish(eg.view_log(neg, am), m, scale, flare)
        return out
    user = np.array([r["filter_y"], r["filter_m"], r["filter_c"]]) / 100.0
    print_ev = film_ev + (a if r["ausgleich"] else 0.0)
    le = eg.enlarger_log_e(neg, am, cfg) + eg.paper_offset(cfg, print_ev, develop.PRINT_EXPOSURE,
                                                          -r["abzug_ev"] * eg.LOG2) - user
    pap = material.paper(cfg["papier"])
    pa = eg.paper_amounts(pap, le, cfg["papier"])
    out.update(le=le, papier=pap.status_from_amounts(pa), rgb=eg.finish(eg.view_log(pap, pa), m, scale, flare))
    return out


def _kurven_eigen(film_id: str, r: dict, cal: float, dev: float) -> dict:
    cfg = _config(film_id, r)
    neg = material.film(cfg["daten"])
    slide = neg.kind == "dia"
    rd = _clean({}, film_id)
    now, ref = _chain_eigen(cfg, r, cal, dev, slide), _chain_eigen(_config(film_id, rd), rd, cal, dev, slide)
    k = {"stops": _r4(K_STOPS)}
    # Film: Kanäle B, G, R (Densitometer Status M bzw. A beim Dia)
    k["film"] = {"jetzt": _r4(now["film"].T), "vorgabe": _r4(ref["film"].T),
                 "y": "Dichte (Densitometer)", "x": "Belichtung der Szene (Blenden um Mittelgrau)"}
    k["gesamt"] = {"jetzt": _r4(now["rgb"].T[::-1] * 255), "vorgabe": _r4(ref["rgb"].T[::-1] * 255)}
    if not slide:
        pap = material.paper(cfg["papier"])
        zero = float(ref["le"][list(K_STOPS).index(0.0)].mean())
        x = np.linspace(pap.layer_x.min(), pap.layer_x.max(), 120)
        curve = eg._corrected_densities(pap, np.repeat(x[:, None], 3, axis=1), cfg["papier"])
        idx = [list(K_STOPS).index(float(s)) for s in K_POINTS]
        k["papier"] = {"x": _r4((x - zero) / eg.LOG2), "kurve": _r4(curve.T),
                       "punkte": {"stops": list(K_POINTS),
                                  "jetzt": {"x": _r4(((now["le"][idx] - zero) / eg.LOG2).T), "y": _r4(now["papier"][idx].T)},
                                  "vorgabe": {"x": _r4(((ref["le"][idx] - zero) / eg.LOG2).T), "y": _r4(ref["papier"][idx].T)}},
                       "name": PAPER_NAMES.get(cfg["papier"], cfg["papier"])}
    k["empf"] = {"wl": _r4(sp.WL), "y": _r4(neg.sens / neg.sens.max(axis=1, keepdims=True))}
    k["farbe"] = {"wl": _r4(sp.WL), "y": _r4(neg.dyes / neg.dyes.max(axis=1, keepdims=True)),
                  "maske": _r4(neg.dmin_spec) if neg.kind == "negativ" else None}
    return k


_SF_DEFAULT: dict = {}


def _sf_chain(pipe, ramp: np.ndarray, slide: bool) -> dict:
    x = ramp[None, :, :]
    le = pipe.process(x, collect="log_e_film")
    cmy = pipe.process(le, inject="log_e_film", collect="cmy_film")
    out = {"film": cmy[0][:, ::-1]}                                # → B, G, R
    if slide:
        out["rgb"] = np.clip(pipe.process(cmy, inject="cmy_film", collect="rgb_out")[0], 0, 1)
        return out
    lp = pipe.process(cmy, inject="cmy_film", collect="log_e_print")
    cp = pipe.process(lp, inject="log_e_print", collect="cmy_print")
    out.update(le=lp[0][:, ::-1], papier=cp[0][:, ::-1],
               rgb=np.clip(pipe.process(cp, inject="cmy_print", collect="rgb_out")[0], 0, 1))
    return out


def _kurven_sf(st, paper: str, pipe, ref_pipe, ramp: np.ndarray, ref_ramp: np.ndarray, slide: bool) -> dict:
    now, ref = _sf_chain(pipe, ramp, slide), _sf_chain(ref_pipe, ref_ramp, slide)
    k = {"stops": _r4(K_STOPS)}
    k["film"] = {"jetzt": _r4(now["film"].T), "vorgabe": _r4(ref["film"].T),
                 "y": "Farbstoffdichte (spektrafilm)", "x": "Belichtung der Szene (Blenden um Mittelgrau)"}
    k["gesamt"] = {"jetzt": _r4(now["rgb"].T * 255), "vorgabe": _r4(ref["rgb"].T * 255)}
    if not slide:
        prof = _sf_profile(paper)
        zero = float(ref["le"][list(K_STOPS).index(0.0)].mean())
        lx = np.asarray(prof.data.log_exposure, float)
        dc = np.asarray(prof.data.density_curves, float)[:, ::-1].copy()
        for c in range(3):                                         # Lücken im Profil mit den Nachbarwerten füllen
            ok = np.isfinite(dc[:, c])
            dc[~ok, c] = np.interp(lx[~ok], lx[ok], dc[ok, c])
        idx = [list(K_STOPS).index(float(s)) for s in K_POINTS]
        k["papier"] = {"x": _r4((lx - zero) / eg.LOG2), "kurve": _r4(dc.T),
                       "punkte": {"stops": list(K_POINTS),
                                  "jetzt": {"x": _r4(((now["le"][idx] - zero) / eg.LOG2).T), "y": _r4(now["papier"][idx].T)},
                                  "vorgabe": {"x": _r4(((ref["le"][idx] - zero) / eg.LOG2).T), "y": _r4(ref["papier"][idx].T)}},
                       "name": PAPER_NAMES.get({v: k for k, v in SF_PAPERS.items()}.get(paper, ""), paper)}
    fp = _sf_profile(st.film_profile)
    sens = 10.0 ** np.nan_to_num(np.asarray(fp.data.log_sensitivity, float), nan=-10.0)
    dyes = np.nan_to_num(np.asarray(fp.data.channel_density, float))
    k["empf"] = {"wl": _r4(sp.WL), "y": _r4((sens / sens.max(axis=0, keepdims=True))[:, ::-1].T)}
    k["farbe"] = {"wl": _r4(sp.WL), "y": _r4((dyes / dyes.max(axis=0, keepdims=True))[:, ::-1].T),
                  "maske": None if slide else _r4(np.nan_to_num(np.asarray(fp.data.base_density, float)))}
    return k


# ----- spektrafilm ------------------------------------------------------------------------
# spektrafilm (GPL) wird hier nur aufgerufen, wie im Labor sonst auch; die Zwischenstufen kommen
# aus seinen eigenen Messpunkten (Taps): Belichtung des Films, Farbstoffdichten des Negativs,
# Belichtung des Papiers, Farbstoffdichten des Abzugs, Scan. Kanäle dort: Rot, Grün, Blau.

SF_DMAX = 6.0


@lru_cache(maxsize=16)
def _sf_dye_table(profile_name: str, which: str, channel: int) -> np.ndarray:
    """Ein einzelner Farbstoff eines spektrafilm-Profils im Durchlicht (D50), 256 × 3 linear sRGB."""
    prof = _sf_profile(profile_name)
    d = np.linspace(0.0, SF_DMAX, 256)
    cd = np.nan_to_num(np.asarray(prof.data.channel_density, float))[:, channel]
    view, cmf = sp.illuminant("D50"), sp.cmf()
    spec = 10.0 ** -(d[:, None] * cd[None, :])
    xyz = (spec * view) @ cmf / (view @ cmf[:, 1])
    return np.clip(xyz @ sp.xyz_d50_to_srgb().T, 0, 1)


@lru_cache(maxsize=8)
def _sf_full_table(profile_name: str) -> np.ndarray:
    """Ganzes Material (Farbstoffe + Grundfärbung) im Licht D50, 33³ über die Dichten (log, sRGB)."""
    prof = _sf_profile(profile_name)
    n = 33
    g = np.linspace(0.0, SF_DMAX, n)
    grid = np.stack(np.meshgrid(g, g, g, indexing="ij"), axis=-1).reshape(-1, 3)
    cd = np.nan_to_num(np.asarray(prof.data.channel_density, float))
    base = np.nan_to_num(np.asarray(prof.data.base_density, float))
    view, cmf = sp.illuminant("D50"), sp.cmf()
    spec = 10.0 ** -(grid @ cd.T + base[None, :])
    xyz = (spec * view) @ cmf / (view @ cmf[:, 1])
    rgb = np.maximum(xyz @ sp.xyz_d50_to_srgb().T, 1e-6)
    return np.log10(rgb).reshape(n, n, n, 3).astype(np.float32)


@lru_cache(maxsize=16)
def _sf_profile(name: str):
    from spektrafilm.profiles.io import load_profile
    return load_profile(name)


def _sf_lookup3(table: np.ndarray, d: np.ndarray) -> np.ndarray:
    from scipy.ndimage import map_coordinates
    n = table.shape[0]
    c = np.clip(np.nan_to_num(d) / SF_DMAX * (n - 1), 0, n - 1)
    flat = c.reshape(-1, 3).T
    out = np.stack([map_coordinates(table[..., k], flat, order=1, mode="nearest") for k in range(3)], axis=-1)
    return (10.0 ** out).reshape(d.shape)


def _sf_lookup1(table: np.ndarray, v: np.ndarray) -> np.ndarray:
    idx = np.clip(np.nan_to_num(v) / SF_DMAX * 255.0, 0, 255)
    i0 = np.floor(idx).astype(int)
    i1 = np.minimum(i0 + 1, 255)
    t = (idx - i0)[..., None]
    return table[i0] * (1 - t) + table[i1] * t


def _sf_pipeline(st, r: dict, paper: str, cal: float, dev: float, slide: bool):
    """spektrafilm wie im Labor-Weg (fast.py): nur Farben je Bildpunkt, mit den Reglern der Werkbank."""
    from spektrafilm import init_params
    from spektrafilm.runtime.params_builder import digest_params
    from spektrafilm.runtime.pipeline import SimulationPipeline
    a = r["aufnahme_ev"]
    comp = a if (r["ausgleich"] and not slide) else 0.0
    p = init_params(st.film_profile, paper)
    p.camera.auto_exposure = False
    p.camera.film_format_mm = 35.0
    p.camera.exposure_compensation_ev = cal + dev + comp
    p.enlarger.print_exposure_compensation = True
    p.enlarger.print_exposure = develop.PRINT_EXPOSURE * 2.0 ** -r["abzug_ev"]
    p.settings.use_enlarger_lut = True
    p.settings.use_scanner_lut = True
    p.settings.lut_resolution = develop.LUT_RESOLUTION
    for path, value in st.tweaks.items():
        develop._set(p, path, value)
    if slide:
        p.io.scan_film = True
    fr = p.film_render
    fr.density_curve_gamma = float(fr.density_curve_gamma) * r["entwicklung"]
    fr.dir_couplers.amount = float(fr.dir_couplers.amount) * r["farbtrennung"]
    # Wie der spektrafilm-Weg des Labors (fast.py, „Standard“): spektrafilm rechnet nur die Farben
    # je Bildpunkt; Lichthof, Korn und Schärfung kommen vom Labor. Die Vollsimulation von
    # spektrafilm streut das Licht zusätzlich im Film; das machte die Vorschau sichtbar weicher
    # als die Abzüge, die der Besitzer von spektrafilm kennt.
    p.debug.deactivate_spatial_effects = True
    p.debug.deactivate_stochastic_effects = True
    fr.halation.boost_ev = 0.0
    p.scanner.unsharp_mask = (0.0, 0.0)
    p.enlarger.y_filter_shift = r["filter_y"] - r["filter_c"]     # Blaugrün = weniger Gelb und Purpur
    p.enlarger.m_filter_shift = r["filter_m"] - r["filter_c"]
    return SimulationPipeline(digest_params(p))


def run_spektrafilm(roll_id: str, number: int, film_id: str, regler: dict, size: int = WERKBANK_SIZE) -> dict:
    """Wie run(), aber mit spektrafilm (volle Simulation mit Korn, Lichthof, DIR-Kupplern)."""
    from spektrafilm import init_params
    from spektrafilm.runtime.params_builder import digest_params
    from spektrafilm.runtime.pipeline import SimulationPipeline
    from .films import stock_for

    st = stock_for(film_id)
    if not st.film_profile or st.eigen_only:
        raise ValueError("Diesen Film gibt es nur in der eigenen Simulation.")
    r = _clean(regler, film_id)
    t0 = time.time()
    with _lock:
        img, meta, adjust = _load(roll_id, number, min(SIZES, key=lambda v: abs(v - int(size))))
        img = develop.lab_color_balance(img.copy())
        slide = bool(st.positive)
        deviation = float(meta["bias_ev"]) if meta.get("program") != 1 and meta.get("bias_ev") is not None \
            else develop.measure_deviation(img)
        cal = develop.calibration_for(meta.get("model"))
        if not slide:
            deviation -= develop.night_lift_ev(meta) + adjust
        dev = 0.0 if slide else deviation
        a = r["aufnahme_ev"]
        comp = a if (r["ausgleich"] and not slide) else 0.0          # den Teil gleicht das Labor aus
        paper = SF_PAPERS.get(r["papier"], st.print_profile)
        pipe = _sf_pipeline(st, r, paper, cal, dev, slide)
        rd = _clean({}, film_id)
        ref_key = (film_id, rd["papier"], round(cal, 3), round(dev, 3), slide)
        if ref_key not in _SF_DEFAULT:
            _SF_DEFAULT.clear()
            _SF_DEFAULT[ref_key] = _sf_pipeline(st, rd, SF_PAPERS.get(rd["papier"], st.print_profile), cal, dev, slide)
        ref_pipe = _SF_DEFAULT[ref_key]
        p = None
        x = (img * np.float32(2.0 ** (a - comp - dev))).astype(np.float32)
        h, w = x.shape[:2]
        gray = np.full((16, 16, 3), 0.184 * 2.0 ** (-comp - dev), np.float32)   # Mittelgrau, normal belichtet
        from .fast import add_grain as print_grain, add_halation, sharpen
        # Lichthof wie im Labor (fast.develop_fast), im Licht auf dem Film
        strength = st.tweaks.get("film_render.halation.halation_strength", (0.05, 0.015, 0.0))
        sigma = st.tweaks.get("film_render.halation.halation_first_sigma_um", (65.0,))[0]
        fe = cal + dev + comp
        x = add_halation(x * np.float32(2.0 ** fe), tuple(float(v) * r["lichthof"] for v in strength), sigma) \
            * np.float32(2.0 ** -fe)
        grain_amount = r["korn"] * float(np.clip(2.0 ** (-0.35 * deviation), 0.6, 2.0))

        def finish_scan(out):
            out = sharpen(np.clip(out, 0, 1).astype(np.float32))
            return print_grain(out, int(st.iso), amount=grain_amount, seed=7) if r["korn"] > 0 else out
        stufen, bilder = [], {}

        def stufe(key, titel, text, werte, imgs):
            for i, (label, data) in enumerate(imgs):
                bilder[f"{key}{i}"] = data
            stufen.append({"key": key, "titel": titel, "text": text, "werte": werte,
                           "bilder": [{"label": label, "k": f"{key}{i}"} for i, (label, _) in enumerate(imgs)]})

        scene = np.asarray(x * np.float32(2.0 ** (cal + dev + comp)), np.float32) @ sp.prophoto_to_srgb().T.astype(np.float32)
        stufe("motiv", "Motiv", "Das Licht der Szene, wie es durch das Objektiv auf den Film fällt (aus dem RAW, mit dem "
              "Farbausgleich des Labors). Gerechnet mit spektrafilm.",
              [f"Belichtung gegenüber dem Belichtungsmesser: {a:+.1f} Blenden".replace(".", ","),
               f"Film: {st.film_profile}"], [("Szene", _jpeg(scene))])

        log_e = pipe.process(x, collect="log_e_film")
        g = pipe.process(gray, collect="log_e_film")[8, 8]
        order = (2, 1, 0)                                            # spektrafilm: R, G, B → hier B, G, R
        lat = [_gray((log_e[..., c] - g[c] + 2.4) / 3.6) for c in order]
        stufe("belichtung", "Belichtung", "Das latente Bild in den drei Schichten (blau-, grün-, rotempfindlich), "
              "noch unsichtbar. Hell = viel Licht. Der Lichthof um helle Lichter kommt (wie im Labor) vom Labor-Code.",
              [f"Lichthof: {r['lichthof']:.1f} ×".replace(".", ",")],
              [("Blauempfindliche Schicht", lat[0]), ("Grünempfindliche Schicht", lat[1]),
               ("Rotempfindliche Schicht", lat[2])])

        cmy = pipe.process(log_e, inject="log_e_film", collect="cmy_film")
        names = {2: "Gelb (aus der Blauschicht)", 1: "Purpur (aus der Grünschicht)", 0: "Blaugrün (aus der Rotschicht)"}
        dyes = [(names[c], _jpeg(_sf_lookup1(_sf_dye_table(st.film_profile, "film", c), cmy[..., c]))) for c in order]
        stufe("entwicklung", "Entwicklung",
              "Umkehrentwicklung: Wo viel Licht war, bleibt wenig Farbstoff." if slide else
              "Der Farbentwickler bildet Gelb, Purpur und Blaugrün. spektrafilm rechnet dabei die DIR-Kuppler "
              "(Hemmung zwischen den Schichten). Das Korn kommt, wie im Labor, erst im Scan dazu (Station 7).",
              [f"Entwicklung: {r['entwicklung']:.2f} × Gradation".replace(".", ","),
               f"Farbtrennung (DIR): {r['farbtrennung']:.1f} ×".replace(".", ","),
               "Korn: aus" if r["korn"] == 0 else f"Korn: {r['korn']:.1f} ×".replace(".", ",")],
              dyes)

        film_table = _sf_full_table(st.film_profile)
        box = _sf_lookup3(film_table, cmy)
        base = float(_sf_lookup3(film_table, np.zeros((1, 3)))[0].mean())
        if slide:
            stufe("negativ", "Dia", "Das fertige Dia auf dem Leuchttisch.", [],
                  [("Dia auf dem Leuchttisch", _jpeg(np.clip(box / max(base, 1e-6), 0, 1)))])
            out = finish_scan(pipe.process(cmy, inject="cmy_film", collect="rgb_out"))
            stufe("scan", "Scan", "Das Dia, gescannt mit spektrafilm.", [],
                  [("Scan", develop.jpeg_bytes(np.clip(out, 0, 1).astype(np.float32), quality=90))])
        else:
            stufe("negativ", "Negativ", "Das fertige Negativ auf dem Leuchttisch, mit oranger Maske "
                  "(Farbstoffe und Grundfärbung aus dem spektrafilm-Profil).", [],
                  [("Negativ auf dem Leuchttisch", _jpeg(np.clip(box * (0.92 / base), 0, 1)))])
            le = pipe.process(cmy, inject="cmy_film", collect="log_e_print")
            cmy_g = pipe.process(pipe.process(gray, collect="log_e_film"), inject="log_e_film", collect="cmy_film")
            gp = pipe.process(cmy_g, inject="cmy_film", collect="log_e_print")[8, 8]
            pe = [_gray(0.5 + (le[..., c] - gp[c]) / 2.4) for c in order]
            en = pipe.enlarger
            stufe("vergroesserer", "Vergrößerer", "Die Lampe leuchtet durch Filterkopf und Negativ auf das Fotopapier. "
                  "Gezeigt ist, wie viel Licht jede Schicht des Papiers bekommt (hell = viel Licht = später dunkel). "
                  "Mehr Gelbfilter = Abzug weniger gelb, mehr Purpurfilter = weniger purpur.",
                  [f"Filterkopf: Gelb {en.y_filter_neutral + en.y_filter_shift:.0f} · Purpur {en.m_filter_neutral + en.m_filter_shift:.0f} · Blaugrün {en.c_filter_neutral:.0f} (CC)",
                   f"davon Ihre Korrektur: Gelb {r['filter_y']:+.0f} · Purpur {r['filter_m']:+.0f} · Blaugrün {r['filter_c']:+.0f}",
                   f"Belichtungszeit: {2.0 ** -r['abzug_ev']:.2f} × der Normzeit".replace(".", ",")],
                  [("Blauempfindliche Papierschicht", pe[0]), ("Grünempfindliche Papierschicht", pe[1]),
                   ("Rotempfindliche Papierschicht", pe[2])])
            cmy_p = pipe.process(le, inject="log_e_print", collect="cmy_print")
            print_view = _sf_lookup3(_sf_full_table(paper), cmy_p)
            stufe("abzug", "Abzug", "Das Fotopapier bildet aus dem Negativ wieder Gelb, Purpur und Blaugrün: ein "
                  "Positiv. Hier unter Normlicht, bezogen auf ein perfekt weißes Blatt.",
                  [f"Papier: {PAPER_NAMES.get(r['papier'], paper)}"],
                  [("Abzug unter Normlicht", _jpeg(print_view))])
            out = finish_scan(pipe.process(cmy_p, inject="cmy_print", collect="rgb_out"))
            stufe("scan", "Scan", "Der Abzug, gescannt mit spektrafilm. Das ist das fertige Bild.", [],
                  [("Scan", develop.jpeg_bytes(np.clip(out, 0, 1).astype(np.float32), quality=90))])

        kurven = _kurven_sf(st, paper, pipe, ref_pipe, _ramp(a - comp, dev), _ramp(0.0, dev), slide)
        run_id = uuid.uuid4().hex[:12]
        _runs[run_id] = bilder
        while len(_runs) > 6:
            _runs.popitem(last=False)
    for s_ in stufen:
        for b in s_["bilder"]:
            b["url"] = f"/werkbank/bild?id={run_id}&k={b['k']}"
    return {"ok": True, "id": run_id, "stufen": stufen, "regler": r, "dia": slide, "engine": "spektrafilm",
            "sekunden": round(time.time() - t0, 1), "size": [w, h], "kurven": kurven}


def image(run_id: str, key: str) -> bytes:
    data = _runs.get(run_id, {}).get(key)
    if data is None:
        raise FileNotFoundError("Bild nicht mehr vorhanden, bitte neu rechnen.")
    return data
