"""Eigene Filmsimulation: Belichtung → Negativ → Vergrößerung → Abzug → Scan.

Ablauf je Bild (Vorgehen wie spektrafilm, eigener Code, Werte aus Datenblättern):
0. Farbausgleich des Labors im Szenenlicht (develop.lab_color_balance, wie im
   spektrafilm-Weg).
1. Halation im Szenenlicht (Licht, das an der Filmrückseite zurückgestreut wird).
2. Belichtung je Pixel: Spektrum aus der Farbe nach Otsu et al. (2018), an gemessenen
   Spektren echter Gegenstände gelernt (colour-science, BSD), spektrale Empfindlichkeit
   der Schichten unter der Lichtart des Films → log. Belichtung.
3. Entwicklung je Pixel: DIR-Kuppler (Farbtrennung, Kanteneffekt, räumlich) und die
   entmischten Kennlinien je Schicht → Farbstoffmenge je Schicht des Negativs/Dias.
4. Korn: Schwankung der Farbstoffmenge je Schicht, Stärke nach Print Grain Index bzw.
   RMS-Wert des Datenblatts.
5. Abzug: Vergrößerer-Tabelle (Farbstoffe des Negativs spektral, Halogenlicht mit
   fester Filterung, Empfindlichkeit des Papiers → log. Papierbelichtung), Belichtung
   über das geometrische Mittel eines Mittelgrau-Negativs, Papierkurve je Pixel
   exakt, Ansichts-Tabelle (Farbstoffe des Papiers bei Normlicht D50 → XYZ).
   Dias werden direkt durchleuchtet (Ansichts-Tabelle des Dias).
6. Scan: Papierweiß bzw. klarer Film auf SCAN_PAPER_WHITE, leichtes Streulicht, sRGB.

Die Tabellen (glatte Teile, logarithmisch) werden je Film einmal gerechnet und
zwischengespeichert; render_patches() rechnet dieselbe Kette ganz ohne Tabellen.
"""

from __future__ import annotations

import hashlib
import json
from functools import lru_cache
from pathlib import Path

import numpy as np

from . import katalog, material, spektrum as sp
from .. import marke

N = 49                                    # Stützpunkte je Achse der Tabellen
A_MAX = 5.0                               # Eingang Vergrößerer- und Dia-Tabelle: Farbstoffmenge 0 … 5
PAPER_A_MAX = 3.6                         # Eingang Papier-Ansichtstabelle: Farbstoffmenge 0 … 3,6
CACHE = marke.CACHES / "eigen"
FORMAT = 24                               # erhöhen, wenn sich die Rechnung ändert
LOG2 = np.log10(2.0)

GRAY = 0.18
NEG_GRAY_ABOVE_SPEED = 1.2               # Mittelgrau so viel log H über dem Empfindlichkeitspunkt (siehe _gray_log_h)
SLIDE_GRAY_DENSITY = 0.8                 # Mittelgrau im Dia (Grün); seit FORMAT 13 an spektrafilm (Graukeil) eingestellt
# Abzug, nach dem Vorgehen eines Vergrößerers mit Farbmischkopf:
# - feste Filterung je Film (Grau bei Normalbelichtung neutral), keine Filterung je Bild
# - Belichtungszeit über das geometrische Mittel der drei Papierbelichtungen eines
#   Mittelgrau-Negativs (mit der Belichtungskorrektur der Aufnahme)
# - Abzugsbelichtung 1 = Mittelgrau wird ein Grau mit PRINT_GRAY_OF_WHITE des Weiß des
#   Materials (Papierweiß bzw. klarer Kinofilm). Bei Portra Endura sind das 18,4 % Reflexion,
#   das übliche Mittelgrau. Seit FORMAT 22 für alle Abzüge relativ zum Weiß: Der klarere
#   Kinofilm 2383 wurde sonst eine Drittelblende dunkler als ein Papierabzug.
#   Das Labor belichtet kürzer (develop.PRINT_EXPOSURE)
# - Papierkurve, wie sie im Datenblatt steht; Ansicht relativ zu einem perfekt weißen
#   Papier (Papierweiß ist also etwas dunkler als 1)
PRINT_GRAY_OF_WHITE = 0.23
ENLARGER_K = 3200.0                       # Halogenlampe des Vergrößerers
# Streulicht beim Ansehen bzw. Scannen (Anteil des Weiß). Steht in keinem Datenblatt. Seit
# FORMAT 22 nur noch ein kleiner Rest: spektrafilm rechnet im Labor ohne, und mehr hellte das
# Schwarz sichtbar auf (Portra 400: L* 6,6 statt 5,2; Dias: L* 2,3 statt 0,3).
VIEW_FLARE = 0.0003
SLIDE_FLARE = 0.0003
# Helligkeit des Papierweiß im Scan (linear). Steht in keinem Datenblatt (Einstellung des
# Scanners); auf Wunsch des Besitzers wie bei spektrafilm in der Labor-Einstellung
# (Papierweiß dort sRGB 217–219 bei allen Filmen).
SCAN_PAPER_WHITE = 0.70
KINO_PROJECTOR = "Kinoton 75P"            # Kinopositiv: Licht des Projektors (Xenon), siehe _view_light


# ----- Belichtung -----------------------------------------------------------------

def _scene_illuminant(cfg) -> np.ndarray:
    return sp.blackbody(3200.0) if cfg["licht"] == "3200K" else sp.illuminant("D55")


@lru_cache(maxsize=None)
def _layer_weights(daten: str, licht: str) -> np.ndarray:
    """Wirksame Empfindlichkeit je Schicht (3 × WL): spektrale Empfindlichkeit mal
    Lichtart, so normiert, dass ein Weiß unter der Lichtart, für die der Film
    gebaut ist, alle Schichten gleich belichtet."""
    f = material.film(daten)
    illum = sp.blackbody(3200.0) if licht == "3200K" else sp.illuminant("D55")
    w = f.sens * illum[None, :]
    return w / w.sum(axis=1, keepdims=True)


def _gray_log_h(f: material.Material, shift: float = 0.0) -> float:
    """log. Belichtung eines richtig belichteten Mittelgraus auf der Achse des Datenblatts.

    Negativ: nach der Empfindlichkeitsnorm (ISO 5800) liegt der Empfindlichkeitspunkt bei
    Dichte 0,1 über dem Schleier, ein 18-%-Grau rund 1,3 log H darüber. Wir nehmen
    NEG_GRAY_ABOVE_SPEED: Das trifft Kodaks „Log H Ref“ der Fotofilme (+⅓ Blende, damit
    die Schatten zeichnen) und funktioniert auch auf den anders geteilten Achsen der Fuji-
    und Kinofilm-Datenblätter. shift: Abweichung der Kamera-ISO von der Datenblatt-
    Empfindlichkeit in log H (z. B. ein eigener Film, der geschoben belichtet wird).
    Dia: Grün hat die Mittelgrau-Dichte SLIDE_GRAY_DENSITY. Immer an der Datenblattkurve
    (ohne Tonwert-Abstimmung), damit die Abstimmung die Belichtung nicht verschiebt."""
    g = f.reference_curves[1]
    if f.kind == "dia":
        x, y = g.x, g.y
        return float(np.interp(-SLIDE_GRAY_DENSITY, -y, x)) + shift
    return float(g.inverse(g.dmin + 0.10)) + NEG_GRAY_ABOVE_SPEED + shift


def iso_shift(cfg: dict) -> float:
    """Belichtung relativ zur Datenblatt-Empfindlichkeit (log H): Kamera-ISO höher = dünneres Negativ."""
    iso = cfg.get("iso")
    ds = cfg.get("datenblatt_iso", iso)
    return float(np.log10(ds / iso)) if iso and ds else 0.0


def scene_to_log_h(rgb_pp: np.ndarray, cfg: dict, exposure_ev: float) -> np.ndarray:
    """Szenenlicht (ProPhoto, linear, … × 3) → log. Belichtung je Schicht (… × 3).

    Je Pixel (numba): Farbe → XYZ (D65), Helligkeit Y und Farbart xy; aus der Farbtafel
    der Schicht-Belichtung je Helligkeit (spektrum.film_exposure_table, Spektren nach
    Otsu et al. 2018) bilinear die Belichtung jeder Schicht, mal Y. So ist die Belichtung
    streng proportional zum Licht. Bezug: Mittelgrau."""
    global _scene_kernel
    if _scene_kernel is None:
        _scene_kernel = _make_scene_kernel()
    f = material.film(cfg["daten"])
    table, x0, dx, y0, dy = _exposure_table(cfg["daten"], cfg["licht"])
    offset = np.float32(_gray_log_h(f, iso_shift(cfg)) + exposure_ev * LOG2 - np.log10(GRAY))
    x = np.ascontiguousarray(rgb_pp, dtype=np.float32)
    out = _scene_kernel(x.reshape(-1, 3), sp.prophoto_to_xyz_d65(), table, x0, dx, y0, dy, offset)
    return out.reshape(x.shape)


_scene_kernel = None


@lru_cache(maxsize=None)
def _exposure_table(daten: str, licht: str):
    f32 = np.float32
    t, xs, ys = sp.film_exposure_table(_layer_weights(daten, licht))
    return t.astype(f32), f32(xs[0]), f32(xs[1] - xs[0]), f32(ys[0]), f32(ys[1] - ys[0])


def _make_scene_kernel():
    from numba import njit, prange

    @njit(parallel=True, fastmath=True, cache=True)
    def kernel(rgb_in, m, table, x0, dx, y0, dy, offset):
        n = rgb_in.shape[0]
        nx, ny = table.shape[0], table.shape[1]
        out = np.empty((n, 3), dtype=np.float32)
        for p in prange(n):
            X = m[0, 0] * rgb_in[p, 0] + m[0, 1] * rgb_in[p, 1] + m[0, 2] * rgb_in[p, 2]
            Y = m[1, 0] * rgb_in[p, 0] + m[1, 1] * rgb_in[p, 1] + m[1, 2] * rgb_in[p, 2]
            Z = m[2, 0] * rgb_in[p, 0] + m[2, 1] * rgb_in[p, 1] + m[2, 2] * rgb_in[p, 2]
            s = X + Y + Z
            if Y <= 1e-12 or s <= 1e-12:
                for c in range(3):
                    out[p, c] = np.float32(-12.0) + offset
                continue
            tx = (X / s - x0) / dx
            ty = (Y / s - y0) / dy
            tx = min(max(tx, 0.0), nx - 1.001)
            ty = min(max(ty, 0.0), ny - 1.001)
            ix = int(tx)
            iy = int(ty)
            fx = tx - ix
            fy = ty - iy
            ly = np.log10(Y) + offset
            for c in range(3):
                v = ((table[ix, iy, c] * (1 - fy) + table[ix, iy + 1, c] * fy) * (1 - fx)
                     + (table[ix + 1, iy, c] * (1 - fy) + table[ix + 1, iy + 1, c] * fy) * fx)
                out[p, c] = v + ly
        return out

    return kernel


# ----- Entwicklung: DIR-Kuppler -------------------------------------------------------
# Wo eine Schicht Farbstoff bildet, setzen DIR-Kuppler einen Hemmstoff frei. Er bremst
# die Entwicklung in den anderen Schichten (Farbtrennung, „Interimage“) und in der
# eigenen. Der Hemmstoff wandert ein Stück durch die Schichten, deshalb wirkt er auch
# auf die Nachbarschaft: Kanteneffekt, mehr lokaler Kontrast und Schärfe.
# Vorgehen wie spektrafilm (eigener Code, eigene Werte):
# - Hemmung als Abzug von der log. Belichtung: Empfänger i verliert Σ_j M[j, i]·S_j,
#   S_j = entwickeltes Silber der Spender-Schicht j (Negativ: Farbstoffmenge über Dmin;
#   Dia: Erstentwicklung, also Höchstmenge minus Farbstoffmenge).
# - Das Datenblatt zeigt die Kennlinien nach der Hemmung. Die Kennlinien „vor der
#   Hemmung“ werden daraus so zurückgerechnet, dass eine graue Belichtungsreihe genau
#   die Datenblattkurven ergibt. Farbiges Licht hemmt dann anders als Grau: daraus
#   entstehen Farbtrennung und die filmtypischen Farbverschiebungen.
# - Räumlich: die Hemmung wird über DIR_RADIUS_UM verteilt (Gauß). Gleichmäßige Flächen
#   bleiben unverändert, an Kanten entsteht der Kanteneffekt.
# Die Matrix nennen die Datenblätter nicht: DIR_SHAPE (Verteilung zwischen den
# Schichten) und die Stärke je Film (katalog.py „dir“) sind an der Ausgabe von
# spektrafilm eingestellt (Ausnahme, siehe docs/EIGENE_SIMULATION.md, „Eingestellte Werte“), DIR_SELF und der Radius sind Annahmen.
# Zeilen = Spender, Spalten = Empfänger, Reihenfolge B, G, R; Diagonale 0.
DIR_SHAPE_NEG = np.array([[0.000, 1.970, 0.661],
                          [1.236, 0.000, 0.337],
                          [0.706, 1.090, 0.000]])
DIR_SHAPE_DIA = np.array([[0.000, 1.101, 1.324],
                          [0.012, 0.000, 0.719],
                          [0.074, 2.769, 0.000]])
DIR_SELF = 0.2          # Hemmung in der eigenen Schicht (wirkt nur räumlich: Kanteneffekt; Annahme)
DIR_RADIUS_UM = 15.0    # Wanderweite des Hemmstoffs (Annahme, Größenordnung der Schichtdicke)
SCAN_SHARPEN = 0.35     # Schärfung des Labor-Scans, wie im spektrafilm-Weg des Labors (fast.sharpen); seit FORMAT 24


def dir_matrix(cfg: dict) -> np.ndarray:
    """DIR-Matrix (Spender × Empfänger, B, G, R) eines Films. Eigene Filme können mit
    „dir_matrix“ (3 × 3) eine eigene Verteilung angeben, sonst DIR_SHAPE × Stärke „dir“."""
    if cfg.get("dir_matrix") is not None:
        m = np.asarray(cfg["dir_matrix"], float)
    else:
        kind = material.film(cfg["daten"]).kind
        shape = DIR_SHAPE_DIA if kind == "dia" else DIR_SHAPE_NEG
        m = float(cfg.get("dir", 0.0)) * shape + DIR_SELF * np.eye(3)
    # Die Hemmung darf in einer grauen Reihe nie stärker wachsen als die Belichtung selbst
    # (sonst würde mehr Licht weniger Dichte geben). Steile Diafilme: Matrix begrenzen.
    slope = _max_inhibition_slope(cfg["daten"], tuple(np.round(m, 6).ravel()))
    return m * min(1.0, DIR_MAX_SLOPE / slope) if slope > 0 else m


DIR_MAX_SLOPE = 0.8     # höchstens 80 % des Belichtungszuwachses dürfen gehemmt werden


@lru_cache(maxsize=None)
def _max_inhibition_slope(name: str, matrix: tuple) -> float:
    f = material.film(name)
    m = np.array(matrix, float).reshape(3, 3)
    s = _silver(f, f.layer_amounts) @ m
    return float(np.max(np.diff(s, axis=0) / np.diff(f.layer_x)[:, None]))


def _silver(f: material.Material, amounts: np.ndarray) -> np.ndarray:
    """Entwickeltes Silber je Schicht, das den Hemmstoff freisetzt."""
    if f.kind == "dia":
        return f.layer_amounts.max(axis=0) - amounts
    return amounts - f.layer_amounts.min(axis=0)


@lru_cache(maxsize=None)
def _layer_tables(name: str, matrix: tuple):
    """Tabellen auf gleichmäßigem Raster für die schnelle Rechnung je Pixel:
    Farbstoffmenge je Schicht (Datenblatt, nach der Hemmung) für den ersten Durchgang,
    Kennlinien vor der Hemmung (zurückgerechnet), Neutralausgleich (Dia)."""
    f = material.film(name)
    x = f.layer_x
    c = f.layer_amounts
    m = np.array(matrix, float).reshape(3, 3)
    # graue Belichtungsreihe: Hemmung je Empfänger, wirksame Belichtung u = x − Hemmung
    u = x[:, None] - _silver(f, c) @ m
    pre = np.empty_like(c)
    for i in range(3):
        ui = np.maximum.accumulate(u[:, i])                  # wirksame Belichtung steigt mit der Belichtung
        ui = ui + np.arange(len(ui)) * 1e-9
        pre[:, i] = np.interp(x, ui, c[:, i])
    extra, ainv = _neutral_extra(name, x) if f.kind == "dia" else (np.zeros((3, len(x))), np.eye(3))
    f32 = np.float32
    return f32(x[0]), f32(x[1] - x[0]), c.T.astype(f32), pre.T.astype(f32), extra.astype(f32), ainv.astype(f32)


def _neutral_extra(name: str, x: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Neutralabgleich als Tabelle je Densitometer-Kanal (3 × len(x)) und die Umrechnung
    Dichte → Farbstoffmenge (A⁻¹). Ausgewertet wird je Kanal bei dessen eigener Belichtung."""
    mat = material.paper(name) if material.raw(name)["art"] in ("papier", "kinopositiv") else material.film(name)
    levels, delta = _neutral_correction(name)
    status = np.zeros((3, len(x)))
    for i in (0, 2):
        status[i] = np.interp(x, levels, delta[:, i])
    return status, np.linalg.inv(mat.A)


def _make_layer_kernels():
    from numba import njit, prange

    @njit(inline="always")
    def look(table, x0, dx, v):
        t = (v - x0) / dx
        n = table.shape[0]
        if t <= 0.0:
            return table[0]
        if t >= n - 1:
            return table[n - 1]
        i = int(t)
        fr = t - i
        return table[i] * (1.0 - fr) + table[i + 1] * fr

    @njit(parallel=True, fastmath=True, cache=True)
    def amounts(log_h, x0, dx, tables):
        out = np.empty_like(log_h)
        for p in prange(log_h.shape[0]):
            for c in range(3):
                out[p, c] = look(tables[c], x0, dx, log_h[p, c])
        return out

    @njit(parallel=True, fastmath=True, cache=True)
    def inhibition(log_h, x0, dx, tables, base, sign, m):
        """Hemmstoff je Empfänger: Silber der Spender (Kennlinie ohne Hemmung) mal Matrix."""
        n = log_h.shape[0]
        out = np.empty_like(log_h)
        for p in prange(n):
            s0 = sign * (look(tables[0], x0, dx, log_h[p, 0]) - base[0])
            s1 = sign * (look(tables[1], x0, dx, log_h[p, 1]) - base[1])
            s2 = sign * (look(tables[2], x0, dx, log_h[p, 2]) - base[2])
            for c in range(3):
                out[p, c] = s0 * m[0, c] + s1 * m[1, c] + s2 * m[2, c]
        return out

    @njit(parallel=True, fastmath=True, cache=True)
    def layers(log_eff, log_h, x0, dx, pre, extra, ainv):
        """Farbstoffmenge je Schicht: Kennlinie bei der wirksamen Belichtung, dazu der
        Neutralabgleich (je Kanal bei dessen Belichtung, in Mengen umgerechnet); nie negativ."""
        out = np.empty_like(log_h)
        for p in prange(log_h.shape[0]):
            ex = np.empty(3, dtype=np.float32)
            for k in range(3):
                ex[k] = look(extra[k], x0, dx, log_h[p, k])
            for c in range(3):
                v = look(pre[c], x0, dx, log_eff[p, c]) + ainv[c, 0] * ex[0] + ainv[c, 1] * ex[1] + ainv[c, 2] * ex[2]
                out[p, c] = v if v > 0.0 else 0.0
        return out

    return amounts, layers, inhibition


_layer_kernels = None


def develop_layers(log_h: np.ndarray, cfg: dict, sigma_px: float | None = None) -> np.ndarray:
    """log. Belichtung je Schicht (… × 3) → Farbstoffmenge je Schicht (… × 3, Y, M, C).
    sigma_px: Wanderweite des Hemmstoffs in Pixeln (nur für ganze Bilder, H × W × 3);
    None = ohne Nachbarschaft (Tabellen, Vorschau, Farbfelder)."""
    global _layer_kernels
    if _layer_kernels is None:
        _layer_kernels = _make_layer_kernels()
    _, layers_k, inhibition_k = _layer_kernels
    f = material.film(cfg["daten"])
    m = dir_matrix(cfg)
    x0, dx, c, pre, extra, ainv = _layer_tables(cfg["daten"], tuple(np.round(m, 6).ravel()))
    shape = log_h.shape
    flat = np.ascontiguousarray(log_h, dtype=np.float32).reshape(-1, 3)
    # 1. Durchgang: entwickeltes Silber ohne Hemmung (Datenblattkurven), daraus der Hemmstoff.
    # Silber: Negativ Menge über Dmin, Dia Höchstmenge minus Menge (wie _silver)
    if f.kind == "dia":
        base, sign = f.layer_amounts.max(axis=0), np.float32(-1.0)
    else:
        base, sign = f.layer_amounts.min(axis=0), np.float32(1.0)
    inhib = inhibition_k(flat, x0, dx, c, base.astype(np.float32), sign, m.astype(np.float32))
    if sigma_px and log_h.ndim == 3:
        from scipy.ndimage import gaussian_filter
        field = inhib.reshape(shape)
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(3) as ex:        # Schichten parallel (scipy gibt die Python-Sperre frei)
            list(ex.map(lambda i: gaussian_filter(field[..., i], sigma_px, output=field[..., i]), range(3)))
        inhib = field.reshape(-1, 3)
    # 2. Durchgang: Kennlinie vor der Hemmung bei der gehemmten Belichtung
    return layers_k(flat - inhib, flat, x0, dx, pre, extra, ainv).reshape(shape)


def scene_to_density(rgb_pp: np.ndarray, cfg: dict, exposure_ev: float) -> np.ndarray:
    """Szenenlicht (ProPhoto, linear, N × 3) → Densitometer-Dichten (N × 3), ohne Nachbarschaft."""
    f = material.film(cfg["daten"])
    return f.status_from_amounts(develop_layers(scene_to_log_h(rgb_pp, cfg, exposure_ev), cfg))


# ----- Abzug ------------------------------------------------------------------------

def _paper_exposure(neg: material.Material, amounts: np.ndarray, papier: str) -> np.ndarray:
    """Farbstoffmengen des Negativs (N × 3) → Belichtung der drei Papierschichten (N × 3)."""
    pap = material.paper(papier)
    light = sp.blackbody(ENLARGER_K)
    t = 10.0 ** -neg.spectral_from_amounts(amounts)
    return (t * light[None, :]) @ pap.sens.T


def _gray_amounts(neg: material.Material, shift: float, exposure_ev: float = 0.0) -> np.ndarray:
    """Farbstoffmengen eines Mittelgrau-Negativs (1 × 3) bei der Belichtungskorrektur exposure_ev."""
    return neg.dye_amounts(np.full((1, 3), _gray_log_h(neg, shift) + exposure_ev * LOG2))


@lru_cache(maxsize=None)
def _filter_pack(daten: str, licht: str, shift: float, papier: str) -> tuple[np.ndarray, float]:
    """Filterung des Vergrößerers je Film (wie ein Farbmischkopf: in jedem Kanal ein
    fester Faktor, geometrisches Mittel 1) und Lage des Mittelgraus auf der
    Papierkurve. Bestimmt bei Normalbelichtung: Mittelgrau wird neutral und hat
    PRINT_GRAY_OF_WHITE der Helligkeit des Papierweiß."""
    from scipy.optimize import least_squares
    neg = material.film(daten)
    pap = material.paper(papier)
    log_e = np.log10(_paper_exposure(neg, _gray_amounts(neg, shift), papier)[0])
    # Ziel im Farbmaß XYZ (immer positiv, glatt): neutrales Grau, relativ zum Weiß des Materials
    ref = PRINT_GRAY_OF_WHITE * float(_view(pap, np.zeros((1, 3)))[0, 1])
    goal = np.log10(ref * np.linalg.solve(_rgb_matrix(papier), np.ones(3)))

    def resid(x):
        return np.log10(np.maximum(_xyz(pap, paper_amounts(pap, x[None, :], papier))[0], 1e-12)) - goal

    start = np.array([c.inverse(-np.log10(ref)) for c in pap.curves])
    target = least_squares(resid, start, diff_step=1e-4, xtol=1e-10, ftol=1e-10).x
    filters = target - log_e
    filters -= filters.mean()
    return filters, float(target.mean())


def enlarger_log_e(neg: material.Material, amounts: np.ndarray, cfg: dict) -> np.ndarray:
    """Farbstoffmengen des Negativs (N × 3) → log. Belichtung des Papiers je Schicht, mit
    der Filterung, aber ohne Belichtungszeit (fester Zuschlag je Bild, siehe paper_offset)."""
    filters, _ = _filter_pack(cfg["daten"], cfg["licht"], round(iso_shift(cfg), 4), cfg["papier"])
    return np.log10(np.maximum(_paper_exposure(neg, amounts, cfg["papier"]), 1e-12)) + filters[None, :]


def paper_offset(cfg: dict, exposure_ev: float, print_exposure: float, print_shift: float = 0.0) -> float:
    """Belichtungszeit des Abzugs als Zuschlag in log E: geometrisches Mittel eines
    Mittelgrau-Negativs (mit der Belichtungskorrektur der Aufnahme) auf die Lage des
    Mittelgraus der Papierkurve, dazu Abzugsbelichtung des Labors und Wunsch heller/dunkler."""
    neg = material.film(cfg["daten"])
    _, anchor = _filter_pack(cfg["daten"], cfg["licht"], round(iso_shift(cfg), 4), cfg["papier"])
    norm = float(np.mean(enlarger_log_e(neg, _gray_amounts(neg, iso_shift(cfg), exposure_ev), cfg)[0]))
    return -norm + anchor + float(np.log10(print_exposure)) + print_shift


def paper_log_exposure(neg: material.Material, amounts: np.ndarray, cfg: dict, exposure_ev: float,
                       print_exposure: float, print_shift: float = 0.0) -> np.ndarray:
    """Farbstoffmengen des Negativs (N × 3) → log. Belichtung des Papiers je Schicht."""
    return enlarger_log_e(neg, amounts, cfg) + paper_offset(cfg, exposure_ev, print_exposure, print_shift)


def _view_light(mat: material.Material) -> np.ndarray:
    """Licht, unter dem das Material angesehen wird: Abzug und Dia bei Normlicht D50, das
    Kinopositiv im Kino mit einem Xenon-Projektor (gemessenes Spektrum Kinoton 75P aus
    colour-science, etwa 6300 K)."""
    return sp.light_source(KINO_PROJECTOR) if mat.kind == "kinopositiv" else sp.illuminant("D50")


def _xyz(mat: material.Material, amounts: np.ndarray) -> np.ndarray:
    """Farbstoffmengen eines Abzugs oder Dias (N × 3) → XYZ unter dem Ansichtslicht (Y des Lichts = 1)."""
    view = _view_light(mat)
    cmf = sp.cmf()
    spec = 10.0 ** -mat.spectral_from_amounts(amounts)
    return (spec * view[None, :]) @ cmf / (view @ cmf[:, 1])


@lru_cache(maxsize=None)
def _rgb_matrix(name: str) -> np.ndarray:
    """XYZ → lineares sRGB, so geweißt, dass der Bezug des Materials neutral 1 ergibt.
    Abzug (Papier und Kinopositiv): das Licht selbst, also perfektes Weiß; Mittelgrau
    liegt so bei beiden Abzugsarten gleich hoch. Dia (selbst gescannt): der klare Film."""
    mat = material.paper(name) if material.raw(name)["art"] in ("papier", "kinopositiv") else material.film(name)
    view = _view_light(mat)
    cmf = sp.cmf()
    light = view @ cmf / (view @ cmf[:, 1])
    if mat.kind == "dia":
        white = ((10.0 ** -mat.dmin_spec) * view) @ cmf / (view @ cmf[:, 1])
    else:
        white = light
    # Das Auge stellt sich auf das Ansichtslicht ein (Kino: Xenon), dann wie bei D50 weiter
    m = sp.xyz_d50_to_srgb() @ sp.adapt_to_d50(light)
    return m / (m @ white)[:, None]


def _view(mat: material.Material, amounts: np.ndarray) -> np.ndarray:
    """Farbstoffmengen eines Abzugs oder Dias (N × 3) → lineares sRGB (siehe _rgb_matrix)."""
    return _xyz(mat, amounts) @ _rgb_matrix(mat.name).T


@lru_cache(maxsize=None)
def _neutral_correction(name: str):
    """Fotopapier und Diafilm sind so gebaut, dass eine gleiche Belichtung aller
    Schichten neutrales Grau ergibt. Unsere Densitometer-Kurven sind genähert;
    deshalb je Belichtungsstufe die Blau- und Rotdichte so nachführen, dass das
    Grau bei Normlicht neutral wird. Ergebnis: Korrektur δ(logH) je Schicht."""
    mat = material.paper(name) if material.raw(name)["art"] in ("papier", "kinopositiv") else material.film(name)
    g = mat.curves[1]
    levels = np.linspace(g.x.min() - 0.3, g.x.max() + 0.3, 80)
    d = mat.densities(np.repeat(levels[:, None], 3, axis=1))
    target = d.copy()
    for _ in range(40):
        rgb = np.maximum(_view(mat, mat.amounts_from_status(target)), 1e-6)
        # Rot zu hell → mehr Blaugrün (Rotschicht), Blau zu hell → mehr Gelb (Blauschicht)
        target[:, 2] += 0.8 * (np.log10(rgb[:, 0]) - np.log10(rgb[:, 1]))
        target[:, 0] += 0.8 * (np.log10(rgb[:, 2]) - np.log10(rgb[:, 1]))
        target = np.maximum(target, 0.0)
    return levels, target - d


def _corrected_densities(mat: material.Material, log_h: np.ndarray, name: str) -> np.ndarray:
    """Densitometer-Dichten mit Neutralabgleich (Papier, Dia) zur log. Belichtung je Schicht."""
    levels, delta = _neutral_correction(name)
    d = mat.densities(log_h)
    for i in (0, 2):
        d[:, i] += np.interp(log_h[:, i], levels, delta[:, i])
    return d


def paper_amounts(mat: material.Material, log_e: np.ndarray, name: str) -> np.ndarray:
    """Farbstoffmengen mit Neutralabgleich (Papier, Dia) zur log. Belichtung je Schicht."""
    levels, delta = _neutral_correction(name)
    status = np.zeros_like(np.asarray(log_e, float))
    for i in (0, 2):
        status[:, i] = np.interp(log_e[:, i], levels, delta[:, i])
    return np.maximum(mat.dye_amounts(log_e) + np.linalg.solve(mat.A, status.T).T, 0.0)


def view_log(mat: material.Material, amounts: np.ndarray) -> np.ndarray:
    """Farbstoffmengen eines Abzugs oder Dias → log10 XYZ. Glatt in den Mengen (Logarithmus
    einer Summe von Exponentialfunktionen) und immer positiv: gut über Tabellen zu rechnen.
    Erst danach wird nach sRGB umgerechnet und begrenzt (satte Farben außerhalb von sRGB)."""
    return np.log10(np.maximum(_xyz(mat, amounts), 1e-12))


def scan_params(cfg: dict) -> tuple[np.ndarray, float, float]:
    """XYZ → sRGB des Materials, Faktor für das Weiß im Scan (Papierweiß bzw. klarer Film auf
    SCAN_PAPER_WHITE) und Streulicht."""
    neg = material.film(cfg["daten"])
    if neg.kind == "dia":
        return _rgb_matrix(cfg["daten"]), SCAN_PAPER_WHITE, SLIDE_FLARE
    pap = material.paper(cfg["papier"])
    white = float(_view(pap, np.zeros((1, 3)))[0, 1])
    return _rgb_matrix(cfg["papier"]), SCAN_PAPER_WHITE / white, VIEW_FLARE


def finish(log_xyz: np.ndarray, matrix: np.ndarray, scale: float, flare: float) -> np.ndarray:
    """log10 XYZ → lineares sRGB → Scan (Weiß, Streulicht) → sRGB kodiert."""
    if log_xyz.size > 30000:                              # ganze Bilder: gleiche Rechnung als Rechenkern
        global _finish_kernel
        if _finish_kernel is None:
            _finish_kernel = _make_finish_kernel()
        flat = np.ascontiguousarray(log_xyz, dtype=np.float32).reshape(-1, 3)
        m = (matrix * scale).astype(np.float32)
        return _finish_kernel(flat, m, np.float32(flare)).reshape(log_xyz.shape)
    rgb = (10.0 ** log_xyz) @ (matrix.T * scale).astype(log_xyz.dtype)
    rgb = (rgb + flare) / (1.0 + flare)
    return sp.srgb_encode(np.maximum(rgb, 0.0))


_finish_kernel = None


def _make_finish_kernel():
    from numba import njit, prange

    @njit(parallel=True, fastmath=True, cache=True)
    def kernel(lx, m, flare):
        n = lx.shape[0]
        out = np.empty((n, 3), dtype=np.float32)
        for p in prange(n):
            X = 10.0 ** lx[p, 0]
            Y = 10.0 ** lx[p, 1]
            Z = 10.0 ** lx[p, 2]
            for c in range(3):
                v = (m[c, 0] * X + m[c, 1] * Y + m[c, 2] * Z + flare) / (1.0 + flare)
                if v <= 0.0:
                    out[p, c] = 0.0
                elif v >= 1.0:
                    out[p, c] = 1.0
                elif v <= 0.0031308:
                    out[p, c] = 12.92 * v
                else:
                    out[p, c] = 1.055 * v ** (1.0 / 2.4) - 0.055
        return out

    return kernel


def output_from_amounts(amounts: np.ndarray, cfg: dict, exposure_ev: float, print_exposure: float,
                        print_shift: float = 0.0) -> np.ndarray:
    """Farbstoffmengen des Negativs bzw. Dias (N × 3) → Abzug bzw. Dia, sRGB 0 … 1 (kodiert).
    Genaue Rechnung ohne Tabellen. print_shift in log E (positiv = dunkler)."""
    neg = material.film(cfg["daten"])
    if neg.kind == "dia":
        log_xyz = view_log(neg, amounts)
    else:
        pap = material.paper(cfg["papier"])
        log_e = paper_log_exposure(neg, amounts, cfg, exposure_ev, print_exposure, print_shift)
        log_xyz = view_log(pap, paper_amounts(pap, log_e, cfg["papier"]))
    return finish(log_xyz, *scan_params(cfg))


def stand() -> list:
    """Alles, wovon das Ergebnis der eigenen Simulation abhängt (außer den Filmdaten):
    für Cache-Schlüssel außerhalb dieses Moduls (z. B. „Filme vergleichen“)."""
    return [FORMAT, PRINT_GRAY_OF_WHITE, ENLARGER_K, VIEW_FLARE, SLIDE_FLARE, SCAN_PAPER_WHITE, NEG_GRAY_ABOVE_SPEED, SLIDE_GRAY_DENSITY,
            DIR_SHAPE_NEG.tolist(), DIR_SHAPE_DIA.tolist(), DIR_SELF, DIR_RADIUS_UM, DIR_MAX_SLOPE, SCAN_SHARPEN,
            GRAIN_AT_PORTRA400, GRAIN_UM_AT_PORTRA400, GRAIN_LAYER_CORRELATION, GRAIN_MODELL, material.AMOUNT_SMOOTH, sp.UPSAMPLING,
            N, A_MAX, PAPER_A_MAX, KINO_PROJECTOR]


# ----- Tabellen ------------------------------------------------------------------------

def _grid(lo: float, hi: float) -> np.ndarray:
    g = np.linspace(lo, hi, N)
    r, gg, b = np.meshgrid(g, g, g, indexing="ij")
    return np.stack([r, gg, b], axis=-1).reshape(-1, 3)


def _key(*parts) -> str:
    """Schlüssel einer zwischengespeicherten Tabelle: alle Einstellungen (stand()) und die Teile."""
    return hashlib.sha1(json.dumps([stand(), *parts], sort_keys=True, default=str).encode()).hexdigest()[:20]


def _cached(name: str, builder) -> np.ndarray:
    f = CACHE / (name + ".npy")
    if f.exists():
        return np.load(f)
    lut = builder().astype(np.float32)
    CACHE.mkdir(parents=True, exist_ok=True)
    np.save(f, lut)
    return lut


def _stamp(*names: str) -> list:
    """Stand der Datendateien (und der Tonwert-Abstimmung) für die Schlüssel der Tabellen."""
    out = []
    for n in names:
        out.append(material.data_path(n).stat().st_mtime)
        c = material.correction(n)
        out.append(hashlib.sha1(json.dumps(c, sort_keys=True).encode()).hexdigest()[:12] if c else None)
    return out


def lut_enlarger(cfg: dict) -> np.ndarray:
    """Vergrößerer-Tabelle (N³ × 3): Farbstoffmengen des Negativs → log. Papierbelichtung je
    Schicht mit Filterung, ohne Belichtungszeit. Glatt (Logarithmus einer Summe), daher
    genau; die steile Papierkurve wird erst danach je Pixel exakt gerechnet."""
    neg = material.film(cfg["daten"])
    key = _key("vergroesserer", cfg, _stamp(cfg["daten"], cfg["papier"]), ENLARGER_K, PRINT_GRAY_OF_WHITE)
    return _cached(key, lambda: enlarger_log_e(neg, _grid(0.0, A_MAX), cfg).reshape(N, N, N, 3))


def lut_view(name: str) -> np.ndarray:
    """Ansichts-Tabelle (N³ × 3): Farbstoffmengen des Abzugs (0 … PAPER_A_MAX) bzw. des
    Dias (0 … A_MAX) → log10 XYZ. Glatt, unabhängig von Film und Belichtung."""
    mat = material.paper(name) if material.raw(name)["art"] in ("papier", "kinopositiv") else material.film(name)
    hi = A_MAX if mat.kind == "dia" else PAPER_A_MAX
    key = _key("ansicht-xyz", name, _stamp(name), hi)
    return _cached(key, lambda: view_log(mat, _grid(0.0, hi)).reshape(N, N, N, 3))


@lru_cache(maxsize=None)
def _paper_tables(name: str):
    """Papierkurven (mit Neutralabgleich) als Tabellen für die genaue Rechnung je Pixel."""
    pap = material.paper(name)
    x = pap.layer_x
    f32 = np.float32
    extra, ainv = _neutral_extra(name, x)
    return f32(x[0]), f32(x[1] - x[0]), pap.layer_amounts.T.astype(f32), extra.astype(f32), ainv.astype(f32)


def paper_layers(log_e: np.ndarray, name: str) -> np.ndarray:
    """log. Papierbelichtung (… × 3) → Farbstoffmengen des Abzugs, je Pixel exakt."""
    global _layer_kernels
    if _layer_kernels is None:
        _layer_kernels = _make_layer_kernels()
    _, layers_k, _ = _layer_kernels
    x0, dx, c, extra, ainv = _paper_tables(name)
    flat = np.ascontiguousarray(log_e, dtype=np.float32).reshape(-1, 3)
    return layers_k(flat, flat, x0, dx, c, extra, ainv).reshape(log_e.shape)


# ----- Anwenden ------------------------------------------------------------------------

def _make_kernel():
    from numba import njit, prange

    @njit(parallel=True, fastmath=True, cache=True)
    def kernel(img, lut, lo, hi, log2_input):
        h, w, _ = img.shape
        n = lut.shape[0]
        out = np.empty((h, w, 3), dtype=np.float32)
        scale = (n - 1) / (hi - lo)
        tiny = np.float32(2.0) ** lo
        for y in prange(h):
            for x in range(w):
                idx = np.empty(3, dtype=np.int64)
                fr = np.empty(3, dtype=np.float32)
                for c in range(3):
                    v = img[y, x, c]
                    if log2_input:
                        if v < tiny:
                            v = tiny
                        v = np.log2(v)
                    t = (v - lo) * scale
                    if t < 0:
                        t = 0.0
                    if t > n - 1 - 1e-4:
                        t = n - 1 - 1e-4
                    i = int(t)
                    idx[c] = i
                    fr[c] = t - i
                r0, g0, b0 = idx[0], idx[1], idx[2]
                fr_, fg, fb = fr[0], fr[1], fr[2]
                for c in range(3):
                    c00 = lut[r0, g0, b0, c] * (1 - fb) + lut[r0, g0, b0 + 1, c] * fb
                    c01 = lut[r0, g0 + 1, b0, c] * (1 - fb) + lut[r0, g0 + 1, b0 + 1, c] * fb
                    c10 = lut[r0 + 1, g0, b0, c] * (1 - fb) + lut[r0 + 1, g0, b0 + 1, c] * fb
                    c11 = lut[r0 + 1, g0 + 1, b0, c] * (1 - fb) + lut[r0 + 1, g0 + 1, b0 + 1, c] * fb
                    c0 = c00 * (1 - fg) + c01 * fg
                    c1 = c10 * (1 - fg) + c11 * fg
                    out[y, x, c] = c0 * (1 - fr_) + c1 * fr_
        return out

    return kernel


_kernel = None


def apply(img: np.ndarray, lut: np.ndarray, lo: float, hi: float, log2_input: bool) -> np.ndarray:
    global _kernel
    if _kernel is None:
        _kernel = _make_kernel()
    return _kernel(np.ascontiguousarray(img, dtype=np.float32), np.ascontiguousarray(lut, dtype=np.float32),
                   np.float32(lo), np.float32(hi), log2_input)


# ----- Korn und Grundton -------------------------------------------------------

GRAIN_AT_PORTRA400 = 0.035      # Schwankung der Farbstoffmenge je Pixel bei 6,6 µm (20 MP Kleinbild), Portra 400;
#                                  an der Vollsimulation von spektrafilm eingestellt (Helligkeits- und Farbkorn)
GRAIN_UM_AT_PORTRA400 = 7.0      # Größe der Kornwolken
GRAIN_LAYER_CORRELATION = 0.0   # gemeinsamer Anteil der drei Schichten: 0 = jede Schicht eigene Wolken (wie im Film)
# Wo das Korn gerechnet wird. "abzug" (seit FORMAT 24): dasselbe Korn wie im spektrafilm-Weg des
# Labors (fast.add_grain, eigener Code: Helligkeits- und Farbkorn auf dem fertigen Abzug, in den
# Mitteltönen am stärksten). Der Besitzer fand es am Superia-Bild deutlich schöner als das Korn je
# Schicht im Negativ ("negativ", add_grain unten), das physikalisch näher am Film ist.
GRAIN_MODELL = "abzug"


def grain_amount(cfg: dict, deviation_ev: float) -> float:
    """Kornstärke: Unterbelichtung (dünneres Negativ) mehr, Überbelichtung weniger; eigene Filme
    mit anderem Print Grain Index skalieren (4 Punkte PGI ≈ ein sichtbarer Schritt)."""
    return float(np.clip(2.0 ** (-0.35 * deviation_ev), 0.6, 2.0)) * float(cfg.get("korn_faktor", 1.0))


def add_grain(amounts: np.ndarray, cfg: dict, seed: int | None = None, amount: float = 1.0) -> np.ndarray:
    """Korn als Schwankung der Farbstoffmenge je Schicht: eigene Wolken je Schicht, stärker
    bei mehr Farbstoff. Stärke nach Print Grain Index (4 Punkte ≈ ein sichtbarer Schritt)."""
    from scipy.ndimage import gaussian_filter

    h, w, _ = amounts.shape
    px_um = 36000.0 / w
    rel = 2.0 ** ((cfg["korn"] - 37) / 18.0)
    size_um = GRAIN_UM_AT_PORTRA400 * rel ** 0.5
    sigma_px = max(size_um / px_um / 2.0, 0.35)
    # Selwyn: Schwankung ∝ 1/Pixelkante (Fläche^½); kleinere Bilder mitteln mehr Körner
    strength = amount * GRAIN_AT_PORTRA400 * rel * min(1.0, 6.58 / px_um)
    rng = np.random.default_rng(seed)
    own, shared = np.float32(np.sqrt(1.0 - GRAIN_LAYER_CORRELATION)), np.float32(np.sqrt(GRAIN_LAYER_CORRELATION))
    if shared > 0:
        common = gaussian_filter(rng.standard_normal((h, w), dtype=np.float32), sigma_px)
        common /= max(float(common.std()), 1e-6)
    out = amounts.copy()
    for i in range(3):
        n = gaussian_filter(rng.standard_normal((h, w), dtype=np.float32), sigma_px)
        n /= max(float(n.std()), 1e-6)
        if shared > 0:
            n = own * n + shared * common        # je Schicht eigene Wolken, ein Teil gemeinsam (Schichten liegen übereinander)
        out[..., i] += strength * np.sqrt(np.maximum(amounts[..., i], 0.0) + 0.15) * n
    return out


def tone_offset(cfg: dict) -> np.ndarray:
    """Grundton (warm, grün) als Verschiebung der Farbstoffmengen Y, M, C (vorgegeben als
    Dichte je Kanal B, G, R).
    Negativ: wärmer = weniger Blau-, etwas mehr Rotdichte im Negativ (mehr Gelb und
    weniger Blaugrün im Abzug); grüner = mehr Grünschicht-Dichte. Dia umgekehrt."""
    warm, green = cfg.get("ton", (0.0, 0.0))
    f = material.film(cfg["daten"])
    off = np.array([-warm, green, 0.5 * warm])
    if f.kind == "dia":
        off = -off
    return np.linalg.solve(f.A, off).astype(np.float32)      # als Farbstoffmengen


def render_patches(rgb_pp: np.ndarray, film_id: str, exposure_ev: float, deviation_ev: float = 0.0,
                   print_exposure: float = 1.0, print_shift: float = 0.0) -> np.ndarray:
    """Farbfelder (N × 3, ProPhoto linear) → Abzug bzw. Dia (sRGB kodiert), ohne Korn,
    Halation und Nachbarschaft. Dieselbe Farbrechnung wie develop(), aber exakt statt
    über die Tabellen: für Prüfstand und Tests."""
    cfg = katalog.settings(film_id)
    if cfg is None:
        raise ValueError(f"Film {film_id} ist in der eigenen Simulation noch nicht vorhanden.")
    dev = round(deviation_ev * 3) / 3
    film_ev = exposure_ev + dev
    x = np.asarray(rgb_pp, float) * 2.0 ** -dev
    am = develop_layers(scene_to_log_h(x, cfg, film_ev), cfg) + tone_offset(cfg)
    return output_from_amounts(am, cfg, film_ev, print_exposure, -print_shift * LOG2)


def develop(img_pp: np.ndarray, film_id: str, exposure_ev: float, deviation_ev: float, print_shift: float = 0.0,
            preview: bool = False, print_exposure: float = 1.0, seed: int | None = None) -> np.ndarray:
    """img_pp: Szenenlicht (ProPhoto, linear, mit Labor-Farbausgleich wie im spektrafilm-Weg).
    exposure_ev: Einmessung der Kamera; deviation_ev: bewusste Abweichung, die das Labor
    beim Abzug ausgleicht; print_exposure: Abzugsbelichtung des Labors (kleiner = heller);
    print_shift: Wunsch heller (+) / dunkler (−) in Blenden."""
    from ..fast import add_halation, sharpen

    cfg = katalog.settings(film_id)
    if cfg is None:
        raise ValueError(f"Film {film_id} ist in der eigenen Simulation noch nicht vorhanden.")
    dev = round(deviation_ev * 3) / 3
    film_ev = exposure_ev + dev
    x = img_pp * np.float32(2.0 ** -dev)
    if not preview:
        strength, radius = cfg["halation"]
        x = add_halation(x * np.float32(2.0 ** film_ev), strength, radius) * np.float32(2.0 ** -film_ev)
    log_h = scene_to_log_h(x, cfg, film_ev)
    am = develop_layers(log_h, cfg, None if preview else DIR_RADIUS_UM / (36000.0 / x.shape[1]))
    if not preview and GRAIN_MODELL == "negativ":
        am = add_grain(am, cfg, seed=seed, amount=grain_amount(cfg, deviation_ev))
    am = am + tone_offset(cfg)
    out = print_and_scan(am, cfg, film_ev, print_exposure, print_shift)
    if not preview:
        out = sharpen(out, SCAN_SHARPEN)
        if GRAIN_MODELL == "abzug":
            from ..fast import add_grain as print_grain
            out = print_grain(out, int(cfg["iso"]), amount=grain_amount(cfg, deviation_ev), seed=seed)
    return out


def print_and_scan(dens: np.ndarray, cfg: dict, film_ev: float, print_exposure: float, print_shift: float) -> np.ndarray:
    """Farbstoffmengen des Negativs bzw. Dias (H × W × 3) → fertiger Scan (sRGB kodiert).
    Abzug: Vergrößerer-Tabelle, Papierkurve je Pixel exakt, Ansichts-Tabelle.
    Heller abziehen = kürzer belichten = weniger Licht aufs Papier."""
    if material.film(cfg["daten"]).kind == "dia":
        log_xyz = apply(dens, lut_view(cfg["daten"]), 0.0, A_MAX, False)
    else:
        offset = paper_offset(cfg, film_ev, print_exposure, -print_shift * LOG2)
        log_e = apply(dens, lut_enlarger(cfg), 0.0, A_MAX, False) + np.float32(offset)
        pa = paper_layers(log_e, cfg["papier"])
        log_xyz = apply(pa, lut_view(cfg["papier"]), 0.0, PAPER_A_MAX, False)
    return finish(log_xyz, *scan_params(cfg)).astype(np.float32)
