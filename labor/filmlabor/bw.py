"""Schwarzweiß-Entwicklung (Ilford HP5 Plus 400) - spektrafilm hat keinen SW-Film.

Modell in Blendenstufen relativ zu Mittelgrau:
- Panchromatische Empfindlichkeit: etwas blauempfindlicher und grünärmer als
  das Auge (Himmel wird heller, Laub etwas dunkler, wie bei HP5).
- Negativ-Kennlinie mit Durchhang: Ab ca. 3 Blenden unter Mittelgrau zeichnet
  der Film kaum noch (unterbelichtete Schatten saufen ab). Nach oben hat HP5
  sehr viel Spielraum.
- Abzug: Das Labor gleicht die Dichte des Negativs weitgehend aus (80 %), dann
  folgt die S-Kurve eines Gradation-2-Papiers.
- Korn: am stärksten in den Mitteltönen, feiner bei Überbelichtung.
"""

from __future__ import annotations

import numpy as np

# Empfindlichkeit in ProPhoto-RGB (linear), Summe 1
SENSITIVITY = np.array([0.30, 0.50, 0.20], dtype=np.float32)
MID_GREY = 0.184
TOE_EV = -3.2          # hier beginnt der Durchhang des Negativs
TOE_SOFTNESS = 0.8
PRINT_COMPENSATION = 0.8
PAPER_CONTRAST = 1.05
PAPER_BLACK = 0.025
PAPER_WHITE = 0.955
GRAIN_AMOUNT = 0.045   # HP5 bei 400: deutlich sichtbar, aber nicht grob
GRAIN_SIGMA_PX = 0.9   # bei 5472 px Bildbreite (≈ 6,6 µm pro Pixel auf 36 mm)


def _softplus(x):
    return np.logaddexp(0.0, x)


def develop_bw(img: np.ndarray, stock, extra_ev: float = 0.0, preview: bool = False, seed: int | None = None,
               lift_ev: float = 0.0) -> np.ndarray:
    bw = getattr(stock, "bw", None) or {}
    sens = np.array(bw.get("sensitivity", SENSITIVITY), dtype=np.float32)
    sens /= sens.sum()
    contrast = bw.get("contrast", PAPER_CONTRAST)
    lum = np.tensordot(np.maximum(img, 0.0), sens, axes=([2], [0]))
    x = np.log2(np.maximum(lum, 1e-6) / MID_GREY) + extra_ev

    # Negativ mit Durchhang
    neg = TOE_SOFTNESS * _softplus((x - TOE_EV) / TOE_SOFTNESS) + TOE_EV

    # Labor: Dichteausgleich anhand der mittenbetonten Bildhelligkeit
    h, w = neg.shape
    centre = neg[h // 5: 4 * h // 5, w // 5: 4 * w // 5]
    shift = float(np.median(centre))
    p = neg - PRINT_COMPENSATION * shift + lift_ev

    # Papier (Gradation 2)
    y = 1.0 / (1.0 + np.exp(-contrast * (p + 0.35)))

    if not preview:
        y = _add_grain(y, x - shift, w, seed, bw.get("grain", GRAIN_AMOUNT), bw.get("grain_px", GRAIN_SIGMA_PX))

    out = PAPER_BLACK + (PAPER_WHITE - PAPER_BLACK) * np.clip(y, 0.0, 1.0)
    return np.repeat(out[..., None], 3, axis=2).astype(np.float32)


def _add_grain(y: np.ndarray, rel_ev: np.ndarray, width: int, seed: int | None,
               grain_amount: float = GRAIN_AMOUNT, grain_px: float = GRAIN_SIGMA_PX) -> np.ndarray:
    from scipy.ndimage import gaussian_filter

    rng = np.random.default_rng(seed)
    sigma = grain_px * width / 5472.0
    noise = rng.standard_normal(y.shape).astype(np.float32)
    if sigma > 0.3:
        noise = gaussian_filter(noise, sigma)
        noise /= max(float(noise.std()), 1e-6)
    # Mitteltöne körniger; Überbelichtung (dichteres Negativ) feiner, Unterbelichtung gröber
    midtone = 4.0 * y * (1.0 - y)
    exposure = np.clip(1.0 - 0.12 * rel_ev, 0.6, 1.6)
    # Bei kleinerer Ausgabe mitteln sich mehr Körner pro Pixel: schwächer
    amount = grain_amount * min(1.0, width / 5472.0)
    return y + amount * midtone * exposure * noise
