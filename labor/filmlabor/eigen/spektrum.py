"""Spektrale Grundlagen: Wellenlängenraster, Lichtarten, Normbeobachter,
Densitometrie (Status M für Negative, Status A für Abzüge und Dias) und die
Belichtung der Filmschichten aus Szenenfarben (Spektren nach Otsu 2018)."""

from __future__ import annotations

from functools import lru_cache

import numpy as np

WL = np.arange(380.0, 781.0, 5.0)          # 81 Stützstellen


def on_grid(wavelengths, values, outside: float | str = 0.0) -> np.ndarray:
    """Werte auf das Raster WL bringen; außerhalb 0, konstant ('hold') oder linear fallend ('taper')."""
    w = np.asarray(wavelengths, float)
    v = np.asarray(values, float)
    order = np.argsort(w)
    w, v = w[order], v[order]
    out = np.interp(WL, w, v)
    if outside == "hold":
        return out
    if outside == "taper":                     # weich auslaufen lassen (Empfindlichkeit in log)
        lo, hi = WL < w[0], WL > w[-1]
        out[lo] = v[0] - (w[0] - WL[lo]) * 0.08
        out[hi] = v[-1] - (WL[hi] - w[-1]) * 0.08
        return out
    out[(WL < w[0]) | (WL > w[-1])] = outside
    return out


@lru_cache(maxsize=None)
def cmf() -> np.ndarray:
    import colour
    c = colour.MSDS_CMFS["CIE 1931 2 Degree Standard Observer"]
    return np.column_stack([on_grid(c.wavelengths, c.values[:, i]) for i in range(3)])


@lru_cache(maxsize=None)
def illuminant(name: str) -> np.ndarray:
    import colour
    sd = colour.SDS_ILLUMINANTS[name]
    v = on_grid(sd.wavelengths, sd.values, outside="hold")
    return v / v[np.argmin(np.abs(WL - 560))]


@lru_cache(maxsize=None)
def light_source(name: str) -> np.ndarray:
    """Gemessene Lichtquelle aus colour-science (z. B. „Kinoton 75P“, Xenon-Kinoprojektor)."""
    import colour
    sd = colour.SDS_LIGHT_SOURCES[name]
    v = on_grid(sd.wavelengths, sd.values, outside="hold")
    return v / v[np.argmin(np.abs(WL - 560))]


@lru_cache(maxsize=None)
def blackbody(kelvin: float) -> np.ndarray:
    import colour
    sd = colour.sd_blackbody(kelvin, colour.SpectralShape(380, 780, 5))
    v = on_grid(sd.wavelengths, sd.values)
    return v / v[np.argmin(np.abs(WL - 560))]


def _gauss(center: float, fwhm: float) -> np.ndarray:
    s = fwhm / 2.3548
    return np.exp(-0.5 * ((WL - center) / s) ** 2)


@lru_cache(maxsize=None)
def status(kind: str) -> np.ndarray:
    """Densitometer-Empfindlichkeit (3 × WL), Kanäle B, G, R, je Summe 1.
    Status M (Negative) und Status A (Abzüge, Dias) als Glockenkurven um die
    genormten Schwerpunkte (ISO 5-3)."""
    peaks = {"M": ((445, 32), (535, 38), (655, 32)), "A": ((440, 26), (545, 26), (610, 22))}[kind]
    r = np.array([_gauss(c, f) for c, f in peaks])
    return r / r.sum(axis=1, keepdims=True)


# ----- Spektren aus Szenenfarben ------------------------------------------------------
# Die Filmschichten sehen das Spektrum, die Kamera liefert nur drei Werte. Verglichen an
# gemessenen Spektren echter Gegenstände (ColorChecker, CIE-Testfarben, NIST-CQS) trifft
# das Verfahren nach Otsu, Yamamoto & Hachisuka (2018) die Belichtung der Filmschichten
# am besten: mittlerer Fehler je Schicht etwa 0,02 log H gegen 0,04–0,08 mit Jakob &
# Hanika (sRGB) und 0,04–0,12 mit Jakob & Hanika (Rec.2020). Daten: colour-science
# (BSD-Lizenz), 8 Farbbereiche mit Mittel und drei Grundformen, 380–730 nm.
UPSAMPLING = "otsu2018-tabelle-1"


def film_exposure_table(weights: np.ndarray, n: int = 256, smooth: float = 2.0):
    """Belichtung der drei Filmschichten je Helligkeit (log10, Bezug Y = 1) über der Farbart
    xy einer Szenenfarbe (Lichtart D65), als Tabelle n × n × 3 mit Achsen x, y.

    - Spektrum nach Otsu (2018) bei der mittleren Helligkeit des jeweiligen Farbbereichs,
      dann auf Y = 1 skaliert: Die Spektralform hängt nur von der Farbart ab, die
      Belichtung bleibt proportional zum Licht.
    - Außerhalb des Spektralzugs (ProPhoto reicht darüber hinaus) gilt der Wert des
      nächsten Punkts innerhalb.
    - Leicht geglättet (smooth Rasterpunkte), damit an den Grenzen der Farbbereiche
      keine Stufen in Verläufen entstehen."""
    import colour
    from colour.recovery.otsu2018 import DATASET_REFERENCE_OTSU2018 as D
    from scipy.ndimage import distance_transform_edt, gaussian_filter
    wl = D.shape.wavelengths
    cmfs = colour.MSDS_CMFS["CIE 1931 2 Degree Standard Observer"].copy().align(D.shape).values
    ill = colour.SDS_ILLUMINANTS["D65"].copy().align(D.shape).values
    k = 1.0 / (ill @ cmfs[:, 1])
    xyz_of = lambda s: (s * ill) @ cmfs * k                                   # noqa: E731
    minv = np.array([np.linalg.inv(np.column_stack([xyz_of(D.basis_functions[c, i]) for i in range(3)]))
                     for c in range(len(D.means))])
    mu = np.array([xyz_of(m) for m in D.means])
    w36 = np.array([np.interp(wl, WL, w) for w in weights])                 # Gewichte auf dem Otsu-Raster
    w36 *= (weights.sum(axis=1) / w36.sum(axis=1))[:, None]
    xs = np.linspace(0.0, 0.8, n)
    ys = np.linspace(0.0, 0.9, n)
    gx, gy = np.meshgrid(xs, ys, indexing="ij")
    # innerhalb des Spektralzugs?
    locus = colour.XYZ_to_xy(colour.MSDS_CMFS["CIE 1931 2 Degree Standard Observer"].values)
    inside = _inside_locus(gx, gy, locus)
    table = np.zeros((n, n, 3))
    sel = np.array([[D.select((x, y)) for y in ys] for x in xs])
    for c in range(len(D.means)):
        m = inside & (sel == c)
        if not m.any():
            continue
        yref = mu[c, 1]
        xx, yy = gx[m], gy[m]
        target = np.column_stack([xx / yy * yref, np.full(xx.shape, yref), (1 - xx - yy) / yy * yref])
        wts = (target - mu[c]) @ minv[c].T
        spec = np.clip(D.means[c][None, :] + wts @ D.basis_functions[c], 0.0, 1.0) / yref
        table[m] = np.log10(np.maximum(spec @ w36.T, 1e-9))
    # außerhalb: nächster Punkt innerhalb
    _, (ix, iy) = distance_transform_edt(~inside, return_indices=True)
    table = table[ix, iy]
    for c in range(3):
        table[..., c] = gaussian_filter(table[..., c], smooth, mode="nearest")
    # Neutral (Weißpunkt D65) belichtet alle Schichten gleich, wie die Gewichte festgelegt sind:
    # die kleine Abweichung des rekonstruierten Weiß (≈ 0,01 log H) herausnehmen
    wx, wy = colour.CCS_ILLUMINANTS["CIE 1931 2 Degree Standard Observer"]["D65"]
    tx, ty = (wx - xs[0]) / (xs[1] - xs[0]), (wy - ys[0]) / (ys[1] - ys[0])
    ix, iy = int(tx), int(ty)
    fx, fy = tx - ix, ty - iy
    white = ((table[ix, iy] * (1 - fy) + table[ix, iy + 1] * fy) * (1 - fx)
             + (table[ix + 1, iy] * (1 - fy) + table[ix + 1, iy + 1] * fy) * fx)
    return table - white[None, None, :], xs, ys


def _inside_locus(gx: np.ndarray, gy: np.ndarray, locus: np.ndarray) -> np.ndarray:
    """Punkte innerhalb des Spektralzugs (Polygon aus Spektralfarben und Purpurlinie)."""
    poly = locus[np.isfinite(locus).all(axis=1)]
    x, y = gx.ravel(), gy.ravel()
    inside = np.zeros(x.shape, bool)
    j = len(poly) - 1
    for i in range(len(poly)):
        xi, yi = poly[i]
        xj, yj = poly[j]
        cross = ((yi > y) != (yj > y)) & (x < (xj - xi) * (y - yi) / np.where(yj - yi == 0, 1e-12, yj - yi) + xi)
        inside ^= cross
        j = i
    return inside.reshape(gx.shape)


@lru_cache(maxsize=None)
def prophoto_to_xyz_d65() -> np.ndarray:
    """ProPhoto (Weiß D50) → XYZ mit Weiß D65 (Bradford): Otsu ist für D65 gerechnet."""
    import colour
    m = colour.RGB_COLOURSPACES["ProPhoto RGB"].matrix_RGB_to_XYZ
    a = colour.adaptation.matrix_chromatic_adaptation_VonKries(
        colour.xy_to_XYZ(colour.CCS_ILLUMINANTS["CIE 1931 2 Degree Standard Observer"]["D50"]),
        colour.xy_to_XYZ(colour.CCS_ILLUMINANTS["CIE 1931 2 Degree Standard Observer"]["D65"]), "Bradford")
    return (a @ m).astype(np.float32)


@lru_cache(maxsize=None)
def prophoto_to_srgb() -> np.ndarray:
    import colour
    return colour.matrix_RGB_to_RGB(colour.RGB_COLOURSPACES["ProPhoto RGB"], colour.RGB_COLOURSPACES["sRGB"],
                                    chromatic_adaptation_transform="Bradford").astype(np.float32)


@lru_cache(maxsize=None)
def xyz_d50_to_srgb() -> np.ndarray:
    import colour
    m = colour.adaptation.matrix_chromatic_adaptation_VonKries(
        colour.xy_to_XYZ(colour.CCS_ILLUMINANTS["CIE 1931 2 Degree Standard Observer"]["D50"]),
        colour.xy_to_XYZ(colour.CCS_ILLUMINANTS["CIE 1931 2 Degree Standard Observer"]["D65"]), "Bradford")
    return colour.RGB_COLOURSPACES["sRGB"].matrix_XYZ_to_RGB @ m


def adapt_to_d50(white_xyz: np.ndarray) -> np.ndarray:
    """Farbanpassung (Bradford) von einem anderen Weiß auf D50: Das Auge stellt sich auf das
    Licht ein, unter dem es schaut (z. B. die Leinwand im Kino)."""
    import colour
    d50 = colour.xy_to_XYZ(colour.CCS_ILLUMINANTS["CIE 1931 2 Degree Standard Observer"]["D50"])
    return colour.adaptation.matrix_chromatic_adaptation_VonKries(np.asarray(white_xyz, float), d50, "Bradford")


def srgb_encode(lin: np.ndarray) -> np.ndarray:
    lin = np.clip(lin, 0.0, 1.0)
    return np.where(lin <= 0.0031308, 12.92 * lin, 1.055 * np.power(lin, 1 / 2.4) - 0.055)
