"""Schnelle Entwicklung: spektrafilm als 3D-Farbtabelle (LUT) + eigenes Korn und Halation.

Die Vollsimulation braucht pro Bild 25 s (6 MP) bis 85 s (20 MP). Fast die
ganze Zeit geht in Korn und Scan. Die Farbe selbst ist eine feste Funktion
von Pixel zu Pixel. Deshalb:

1. Pro Film und Belichtungsabweichung einmal ein Gitter von 49³ Farben durch
   spektrafilm schicken, ohne Korn und ohne räumliche Effekte. Das ist die LUT,
   sie wird auf der Platte zwischengespeichert.
2. Halation (rotes Leuchten um helle Lichter) im Szenenlicht vor der LUT,
   wie im Film: Licht dringt durch die Emulsion und wird von der Rückseite
   zurückgestreut.
3. LUT auf das Bild anwenden (trilinear).
4. Korn als Dichteschwankung, am stärksten in den Mitteltönen, Größe und
   Stärke je nach Film (ISO). Dazu eine leichte Kantenschärfe wie beim Scan.

Die Farben sind damit die von spektrafilm. Korn und Halation sind eigene
Modelle, eingestellt nach dem Vorbild der Vollsimulation.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np

from .films import FilmStock
from . import marke

LUT_SIZE = 49
# Eingang der LUT: Szenenlicht logarithmisch von 2^-14 bis 2^4 (18 Blenden)
LOG_MIN, LOG_MAX = -14.0, 4.0
CACHE = marke.CACHES / "luts"
LUT_FORMAT = 1


def _encode(lin: np.ndarray) -> np.ndarray:
    return (np.log2(np.maximum(lin, 2.0 ** LOG_MIN)) - LOG_MIN) / (LOG_MAX - LOG_MIN)


def _decode(x: np.ndarray) -> np.ndarray:
    return 2.0 ** (x * (LOG_MAX - LOG_MIN) + LOG_MIN)


def _params(stock: FilmStock, exposure_ev: float, print_exposure: float):
    from spektrafilm import init_params
    from .develop import _set, LUT_RESOLUTION

    p = init_params(stock.film_profile, stock.print_profile)
    p.camera.auto_exposure = False
    p.camera.exposure_compensation_ev = exposure_ev
    p.camera.film_format_mm = 35.0
    p.enlarger.print_exposure_compensation = True
    p.enlarger.print_exposure = print_exposure
    p.settings.use_enlarger_lut = True
    p.settings.use_scanner_lut = True
    p.settings.lut_resolution = LUT_RESOLUTION
    for path, value in stock.tweaks.items():
        if not path.startswith("film_render.halation"):
            _set(p, path, value)
    if stock.positive:
        p.io.scan_film = True       # Diafilm: das Dia selbst wird gescannt
    p.debug.deactivate_spatial_effects = True
    p.debug.deactivate_stochastic_effects = True
    p.film_render.halation.boost_ev = 0.0
    p.scanner.unsharp_mask = (0.0, 0.0)
    return p


_STAND = None


def spektrafilm_stand() -> str:
    """Welcher Stand von spektrafilm installiert ist (Git-Commit, sonst Version). Gehört in
    den Schlüssel der zwischengespeicherten Tabellen: Nach einem anderen Stand werden sie
    neu gerechnet, statt alte Farben weiterzuverwenden."""
    global _STAND
    if _STAND is None:
        import importlib.metadata
        import importlib.util
        stand = "unbekannt"
        try:
            stand = importlib.metadata.version("spektrafilm")
            spec = importlib.util.find_spec("spektrafilm")
            for root in Path(spec.origin).resolve().parents:
                head = root / ".git" / "HEAD"
                if head.exists():
                    ref = head.read_text().strip()
                    if ref.startswith("ref:"):
                        name = ref.split(" ", 1)[1]
                        f = root / ".git" / name
                        if f.exists():
                            ref = f.read_text().strip()
                        else:
                            packed = root / ".git" / "packed-refs"
                            lines = packed.read_text().splitlines() if packed.exists() else []
                            ref = next((l.split()[0] for l in lines if l.endswith(name)), name)
                    stand = f"{stand}+{ref[:12]}"
                    break
        except Exception:  # noqa: BLE001 - Stand ist nur für den Cache-Schlüssel
            pass
        _STAND = stand
    return _STAND


def build_lut(stock: FilmStock, exposure_ev: float, print_exposure: float) -> np.ndarray:
    """LUT (N, N, N, 3) für Belichtung exposure_ev; Eingang = _encode(Szenenlicht)."""
    key = json.dumps([LUT_FORMAT, LUT_SIZE, stock.film_profile, stock.print_profile, stock.positive,
                      sorted((k, str(v)) for k, v in stock.tweaks.items()),
                      round(exposure_ev, 3), round(print_exposure, 3), spektrafilm_stand()])
    f = CACHE / (hashlib.sha1(key.encode()).hexdigest()[:20] + ".npy")
    if f.exists():
        return np.load(f)
    from spektrafilm import simulate

    n = LUT_SIZE
    g = np.linspace(0.0, 1.0, n, dtype=np.float64)
    r, gg, b = np.meshgrid(g, g, g, indexing="ij")
    grid = np.stack([r, gg, b], axis=-1).reshape(n * n, n, 3)
    out = simulate(_decode(grid).astype(np.float32), _params(stock, exposure_ev, print_exposure))
    lut = np.clip(out, 0.0, 1.0).reshape(n, n, n, 3).astype(np.float32)
    CACHE.mkdir(parents=True, exist_ok=True)
    np.save(f, lut)
    return lut


def apply_lut(img_lin: np.ndarray, lut: np.ndarray) -> np.ndarray:
    """Trilinear, parallel über alle Kerne (numba)."""
    return _apply_lut_nb(np.ascontiguousarray(img_lin, dtype=np.float32), np.ascontiguousarray(lut, dtype=np.float32),
                         np.float32(LOG_MIN), np.float32(LOG_MAX))


def _make_lut_kernel():
    from numba import njit, prange

    @njit(parallel=True, fastmath=True, cache=True)
    def kernel(img, lut, lo, hi):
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
                    if v < tiny:
                        v = tiny
                    t = (np.log2(v) - lo) * scale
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


def _apply_lut_nb(img, lut, lo, hi):
    global _kernel
    if _kernel is None:
        _kernel = _make_lut_kernel()
    return _kernel(img, lut, lo, hi)


# ----- räumliche Effekte ---------------------------------------------------------

def _px_um(width: int) -> float:
    """Pixelgröße auf dem 36-mm-Negativ in µm."""
    return 36000.0 / width


_POOL = None


def _pool():
    """Threads für die Unschärfe je Farbkanal: scipy gibt dabei die Python-Sperre frei, die drei
    Kanäle laufen also wirklich gleichzeitig (etwa dreimal schneller, Ergebnis bitgleich)."""
    global _POOL
    if _POOL is None:
        from concurrent.futures import ThreadPoolExecutor
        _POOL = ThreadPoolExecutor(max_workers=3, thread_name_prefix="unschaerfe")
    return _POOL


def blur_channels(img: np.ndarray, sigma: float) -> np.ndarray:
    """Wie gaussian_filter(img, (sigma, sigma, 0)), die Kanäle parallel."""
    from scipy.ndimage import gaussian_filter
    out = np.empty_like(img)
    list(_pool().map(lambda c: gaussian_filter(img[..., c], sigma, output=out[..., c]), range(img.shape[2])))
    return out


def _resize(ch: np.ndarray, size: tuple[int, int]) -> np.ndarray:
    from PIL import Image
    return np.asarray(Image.fromarray(np.ascontiguousarray(ch, dtype=np.float32), "F").resize(size, Image.BILINEAR))


def add_halation(img_lin: np.ndarray, strength=(0.05, 0.015, 0.0), sigma_um: float = 65.0) -> np.ndarray:
    """Licht, das an der Filmrückseite zurückgestreut wird: weiche, vor allem
    rote Säume um sehr helle Stellen (wie die Halation in spektrafilm).
    Gerechnet auf einem verkleinerten Bild: Der Saum ist ohnehin weich."""
    from scipy.ndimage import gaussian_filter

    if max(strength) <= 0:
        return img_lin
    h, w, _ = img_lin.shape
    sigma = sigma_um / _px_um(w)
    k = max(1, int(sigma / 3))
    small_size = (max(1, w // k), max(1, h // k))
    out = img_lin.copy()

    def saum(c):
        src = _resize(img_lin[..., c], small_size) if k > 1 else img_lin[..., c]
        blur = gaussian_filter(src, sigma / k) + 0.5 * gaussian_filter(src, 2.5 * sigma / k)
        return c, (_resize(blur, (w, h)) if k > 1 else blur)
    for c, blur in _pool().map(saum, [c for c in range(3) if strength[c] > 0]):   # Kanäle parallel
        # Energie bleibt erhalten (wie halation_renormalize in spektrafilm)
        out[..., c] = (out[..., c] + strength[c] * blur / 1.5) / (1.0 + strength[c])
    return out


def add_grain(img: np.ndarray, iso: int, amount: float = 1.0, seed: int | None = None) -> np.ndarray:
    """Filmkorn auf dem fertigen Abzug (0..1, sRGB-kodiert).

    Stärke nach Empfindlichkeit (ISO 100 fein, 800 deutlich), in den
    Mitteltönen am stärksten, überwiegend Helligkeit mit etwas Farbe
    (Farbstoffwolken der drei Schichten)."""
    from scipy.ndimage import gaussian_filter

    h, w, _ = img.shape
    px = _px_um(w)
    # Kornwolken: ISO 100 ≈ 4 µm, 400 ≈ 9 µm, 800 ≈ 11,5 µm (abgeglichen mit spektrafilm)
    grain_um = 4.0 + 2.5 * np.log2(max(iso, 50) / 100.0)
    sigma = max(grain_um / px / 2.0, 0.35)
    strength = amount * 0.020 * (max(iso, 50) / 400.0) ** 0.45
    strength *= min(1.0, (5472.0 / w) ** -0.5 if w < 5472 else 1.0)  # kleiner Scan: Körner mitteln sich
    rng = np.random.default_rng(seed)
    lum = rng.standard_normal((h, w), dtype=np.float32)
    lum = gaussian_filter(lum, sigma)
    lum /= max(float(lum.std()), 1e-6)
    out = img.copy()
    y = img.mean(axis=2)
    mid = (4.0 * y * (1.0 - y))[..., None] ** 0.8
    chroma = rng.standard_normal((h, w, 3), dtype=np.float32)
    chroma = blur_channels(chroma, sigma)
    chroma /= max(float(chroma.std()), 1e-6)
    # Farbnegativ: jede Schicht hat eigene Farbstoffwolken, daher deutlicher Farbanteil
    out += strength * mid * (0.75 * lum[..., None] + 0.6 * chroma)
    return np.clip(out, 0.0, 1.0)


def sharpen(img: np.ndarray, amount: float = 0.35, radius_px: float = 1.2) -> np.ndarray:
    """Leichte Kantenschärfe wie beim Labor-Scan (und den Entwickler-Kanteneffekten)."""
    blur = blur_channels(img, radius_px)
    return np.clip(img + amount * (img - blur), 0.0, 1.0)


def develop_fast(img_lin: np.ndarray, stock: FilmStock, exposure_ev: float, deviation_ev: float,
                 print_exposure: float, preview: bool = False) -> np.ndarray:
    """img_lin: Szenenlicht (ProPhoto, linear, mit Labor-Farbausgleich)."""
    # wie simulate_color: Bild um die Abweichung zurückrechnen, Abweichung als Filmbelichtung
    dev = round(deviation_ev * 3) / 3        # Drittelstufen: wenige LUTs im Speicher
    lut = build_lut(stock, exposure_ev + dev, print_exposure)
    x = img_lin * np.float32(2.0 ** -dev)
    if not preview:
        strength = stock.tweaks.get("film_render.halation.halation_strength", (0.05, 0.015, 0.0))
        sigma = stock.tweaks.get("film_render.halation.halation_first_sigma_um", (65.0,))[0]
        # Halation wirkt im Licht auf dem Film, also mit der echten Belichtung
        x = add_halation(x * np.float32(2.0 ** (exposure_ev + dev)), strength, sigma) * np.float32(2.0 ** -(exposure_ev + dev))
    out = apply_lut(x, lut)
    if not preview:
        out = sharpen(out)
        # Unterbelichtung: dünneres Negativ, mehr Korn; Überbelichtung: feiner
        out = add_grain(out, stock.iso, amount=float(np.clip(2.0 ** (-0.35 * deviation_ev), 0.6, 2.0)))
    return out
