"""Ein Bild entwickeln: RAW der RX100 III -> Film -> Abzug (JPEG).

Ablauf wie im echten Labor:
1. RAW linear einlesen, Weißabgleich fest auf Tageslicht. Der Film sieht die
   Szene, wie sie ist. Ein Kunstlicht-Motiv auf Tageslichtfilm wird warm.
2. Belichtung des Negativs = die Belichtung der Kamera. Über- und
   Unterbelichtung stecken also im Negativ (EXPOSURE_CALIBRATION_EV setzt nur
   die Kamera-Rohwerte auf den Maßstab der Simulation).
3. Vergrößern auf Fotopapier: Das Labor gleicht die Dichte des Negativs aus,
   wie ein Minilab beim Abzug. Überbelichtung sieht deshalb gut aus,
   Unterbelichtung wird flau und körnig, wie bei echtem Negativfilm.
   Technisch: Das Bild wird um die Korrektur der Kamera zurückgerechnet und
   dieselbe Korrektur als Filmbelichtung gesetzt. Das Negativ bekommt so die
   echte Belichtung, und spektrafilm gleicht genau diese Korrektur beim
   Abzug aus.
"""

from __future__ import annotations

import io
from pathlib import Path

import numpy as np
from PIL import Image

from .films import FilmStock, stock_for
from . import marke

# Kamera-Rohwerte -> Szenenlicht im Maßstab von spektrafilm (Mittelgrau 0.184).
# Gemessen an 46 Aufnahmen der RX100 III (02.11.2026): Ein von der Kamera
# richtig belichtetes RAW liegt im Mittel 0,2 Blenden unter dem Mittelgrau
# von spektrafilm.
EXPOSURE_CALIBRATION_EV = 0.2
# Je Kamera (EXIF-Modell). Alpha 7C: noch nicht eingemessen, Wert der RX100 III.
# Alpha 7C am 03.11.2026 an 4 Tageslichtaufnahmen geprüft: richtig belichtete
# RAWs liegen wie bei der RX100 III (Messung +0,0 … +0,3) – gleicher Wert.
CALIBRATION_BY_MODEL = {"DSC-RX100M3": 0.2, "ILCE-7C": 0.2}
# Wenn die Korrektur unbekannt ist (Modus M): Abweichung messen.
METERING_OFFSET_EV = 0.2
MAX_DEVIATION_EV = 4.0
# Farbkorrektur des Labors beim Abzug (siehe load_raw)
LAB_COLOR_CORRECTION = 0.6
# Belichtung des Fotopapiers (kleiner = heller). Laborabzüge von Negativen
# wirken hell und luftig. 03.11.2026: 0,8 war ca. eine halbe Blende zu dunkel
# (Vergleich mit den Kamerabildern von RX100 III und Alpha 7C), 0,62 trifft
# die Helligkeit der Kamera und bleibt filmisch.
PRINT_EXPOSURE = 0.62
LUT_RESOLUTION = 33
# Nachtaufnahmen ohne Blitz heller abziehen, wie ein Minilab-Scanner dunkle
# Negative aufhellt. Unterhalb von NIGHT_EV (Lichtwert der Szene bei ISO 100)
# pro Blende dunkler NIGHT_LIFT_PER_EV heller, höchstens NIGHT_LIFT_MAX.
# Abgestimmt am Superia-Film vom 02.11.2026 (Straße nachts ≈ EV 4).
NIGHT_EV = 7.0
NIGHT_LIFT_PER_EV = 0.25
NIGHT_LIFT_MAX = 0.8

JPEG_QUALITY = 95


def load_raw(path: Path, max_size: int | None = None) -> np.ndarray:
    """RAW linear in ProPhoto RGB, Werte 0..1.

    Weißabgleich fest auf Tageslicht, wie ein Tageslichtfilm. (Der Weißabgleich
    der Kamera kommt vom Rezept und taugt nicht als Messung.) Die Farbkorrektur
    des Labors folgt in lab_color_balance().
    """
    import rawpy

    with rawpy.imread(str(path)) as raw:
        rgb = raw.postprocess(
            use_camera_wb=False,
            use_auto_wb=False,          # = Tageslicht-Multiplikatoren der Kamera
            output_color=rawpy.ColorSpace.ProPhoto,
            gamma=(1, 1),
            no_auto_bright=True,
            output_bps=16,
            half_size=max_size is not None and max_size <= 2700,
        )
    img = rgb.astype(np.float32) / 65535.0
    if max_size:
        img = _fit(img, max_size)
    return img


def _fit(img: np.ndarray, max_size: int) -> np.ndarray:
    """Verkleinern (Lanczos je Farbkanal in 32-Bit-Fließkomma)."""
    h, w = img.shape[:2]
    scale = max_size / max(h, w)
    if scale >= 1:
        return img
    size = (max(1, round(w * scale)), max(1, round(h * scale)))
    chans = [np.asarray(Image.fromarray(np.ascontiguousarray(img[..., i]), "F").resize(size, Image.LANCZOS))
             for i in range(3)]
    return np.clip(np.stack(chans, axis=2), 0.0, None).astype(np.float32)


def _set(obj, path: str, value) -> None:
    parts = path.split(".")
    for p in parts[:-1]:
        obj = getattr(obj, p)
    setattr(obj, parts[-1], value)


def lab_color_balance(img: np.ndarray, amount: float | None = None) -> np.ndarray:
    """Farbkorrektur wie ein Minilab-Printer: Er misst die mittlere Farbe des
    Negativs und filtert einen Farbstich zum großen Teil heraus (Graue-Welt-
    Annahme). Kunstlicht bleibt etwas warm, wie bei echten Abzügen."""
    a = LAB_COLOR_CORRECTION if amount is None else amount
    if a <= 0:
        return img
    small = _fit(img, 600).reshape(-1, 3)
    lum = small.mean(axis=1)
    lo, hi = np.percentile(lum, [10, 97])
    sel = small[(lum > lo) & (lum < hi) & (small.max(axis=1) < 0.95)]
    if len(sel) < 100:
        return img
    logmean = np.log(np.maximum(sel, 1e-5)).mean(axis=0)
    gains = np.exp(a * (logmean[1] - logmean))
    gains = np.clip(gains, 0.4, 2.5).astype(np.float32)
    return img * gains


def measure_deviation(img: np.ndarray) -> float:
    """Wie weit ist das RAW über (+) bzw. unter (−) der richtigen Belichtung?"""
    from spektrafilm.utils.autoexposure import measure_autoexposure_ev
    small = _fit(img, 800)
    ev = measure_autoexposure_ev(small, color_space="ProPhoto RGB", apply_cctf_decoding=False)
    return float(np.clip(METERING_OFFSET_EV - ev, -MAX_DEVIATION_EV, MAX_DEVIATION_EV))


def night_lift_ev(meta: dict) -> float:
    """Wie viel heller abgezogen wird (0 bei Tag oder mit Blitz)."""
    import math
    n, t, iso = meta.get("fnumber"), meta.get("exposure_s"), meta.get("iso")
    if meta.get("flash") or not (n and t and iso):
        return 0.0
    scene_ev = math.log2(n * n / t) - math.log2(iso / 100.0) + (meta.get("bias_ev") or 0.0)
    return float(np.clip((NIGHT_EV - scene_ev) * NIGHT_LIFT_PER_EV, 0.0, NIGHT_LIFT_MAX))


def calibration_for(model: str | None) -> float:
    return CALIBRATION_BY_MODEL.get(model or "", EXPOSURE_CALIBRATION_EV)


def simulate_color(img: np.ndarray, stock: FilmStock, deviation_ev: float = 0.0, preview: bool = False,
                   cal_ev: float = EXPOSURE_CALIBRATION_EV) -> np.ndarray:
    """deviation_ev: wie weit die Aufnahme absichtlich über/unter belichtet ist."""
    from spektrafilm import init_params, simulate

    params = init_params(stock.film_profile, stock.print_profile)
    params.camera.auto_exposure = False
    params.enlarger.print_exposure_compensation = True
    params.enlarger.print_exposure = PRINT_EXPOSURE
    params.camera.exposure_compensation_ev = cal_ev + deviation_ev
    img = img * np.float32(2.0 ** -deviation_ev)
    params.camera.film_format_mm = 35.0
    # Vergrößerung und Scan über vorberechnete 3D-Tabellen statt spektral pro
    # Pixel: braucht einen Bruchteil von Zeit und Speicher (bei 20 MP sonst
    # über 30 GB), Ergebnis praktisch gleich.
    params.settings.use_enlarger_lut = True
    params.settings.use_scanner_lut = True
    params.settings.lut_resolution = LUT_RESOLUTION
    for path, value in stock.tweaks.items():
        _set(params, path, value)
    if stock.positive:
        params.io.scan_film = True
    if preview:
        # Vorschau: ohne Korn und Halation, deutlich schneller
        params.film_render.grain.active = False
        params.film_render.halation.active = False
    out = simulate(img, params)
    return np.clip(out, 0.0, 1.0)


def measure_deviation_eigen(img: np.ndarray) -> float:
    """Wie measure_deviation, aber ohne spektrafilm: mittenbetonter Mittelwert der
    Helligkeit (logarithmisch), die hellsten Spitzlichter ausgenommen."""
    small = _fit(img, 800)
    y = small @ np.array([0.2880, 0.7119, 0.0001], dtype=np.float32)      # ProPhoto → Y
    h, w = y.shape
    yy, xx = np.mgrid[0:h, 0:w]
    weight = np.exp(-(((xx - w / 2) / (0.45 * w)) ** 2 + ((yy - h / 2) / (0.45 * h)) ** 2))
    keep = y < np.percentile(y, 99)
    logy = np.log2(np.maximum(y, 1e-6))
    ev = float(np.sum(logy * weight * keep) / np.sum(weight * keep)) - np.log2(0.18)
    return float(np.clip(ev + METERING_OFFSET_EV, -MAX_DEVIATION_EV, MAX_DEVIATION_EV))


def develop_array(img: np.ndarray, film_id: str, deviation_ev: float | None = None, preview: bool = False,
                  method: str = "fast", cal_ev: float = EXPOSURE_CALIBRATION_EV, lift_ev: float = 0.0,
                  adjust_ev: float = 0.0, engine: str = "spektrafilm") -> np.ndarray:
    """lift_ev: Nachtaufhellung (automatisch), adjust_ev: Wunsch „heller/dunkler“ für den ganzen Film."""
    """deviation_ev: Korrektur laut Bildprotokoll; None = aus dem Bild messen.
    method: "fast" = spektrafilm-Farbtabelle + eigenes Korn/Halation (ca. 5 s
    bei 20 MP), "full" = komplette spektrafilm-Simulation (ca. 85 s)."""
    stock = stock_for(film_id)
    if (engine == "eigen" and stock.film_profile is not None) or stock.eigen_only:
        # Eigene Simulation (Datenblätter), mit derselben Vorbereitung wie der spektrafilm-Weg:
        # Farbausgleich des Labors im Szenenlicht, gleiche Abzugsbelichtung
        from .eigen import engine as eigen_engine
        img = lab_color_balance(img)
        if deviation_ev is None:
            deviation_ev = measure_deviation_eigen(img)
        if stock.positive:
            return eigen_engine.develop(img * np.float32(2.0 ** adjust_ev), film_id, cal_ev, 0.0, preview=preview)
        return eigen_engine.develop(img, film_id, cal_ev, deviation_ev - lift_ev - adjust_ev, preview=preview,
                                    print_exposure=PRINT_EXPOSURE)
    if stock.film_profile is None:
        from .bw import develop_bw
        # Die SW-Entwicklung gleicht die Bildhelligkeit schon selbst aus (80 %);
        # eine zusätzliche Nachtaufhellung macht dunkle Szenen grau und flau.
        return develop_bw(img, stock, extra_ev=cal_ev, preview=preview, lift_ev=adjust_ev)
    img = lab_color_balance(img)
    if deviation_ev is None:
        deviation_ev = measure_deviation(img)
    # Aufhellen = das Labor behandelt das Negativ, als wäre es dünner, und belichtet
    # das Papier kürzer. Das Negativ selbst bleibt, wie es belichtet wurde.
    if stock.positive:
        # Dia: kein Abzug, den das Labor heller machen könnte – heller heißt hier
        # mehr Licht auf das Dia (wie beim Scannen nachbelichten).
        img = img * np.float32(2.0 ** adjust_ev)
    else:
        deviation_ev -= lift_ev + adjust_ev
    if method == "fast":
        from .fast import develop_fast
        return develop_fast(img, stock, cal_ev, deviation_ev, PRINT_EXPOSURE, preview=preview)
    return simulate_color(img, stock, deviation_ev=deviation_ev, preview=preview, cal_ev=cal_ev)


def to_8bit(img: np.ndarray) -> Image.Image:
    return Image.fromarray(np.clip(np.round(img * 255.0), 0, 255).astype(np.uint8), "RGB")


def camera_exif(jpg_path: Path | None) -> bytes | None:
    """EXIF des Kamera-JPEGs übernehmen (Datum, Blende, Zeit ...), Drehung auf normal."""
    if jpg_path is None or not jpg_path.exists():
        return None
    try:
        with Image.open(jpg_path) as im:
            exif = im.getexif()
            exif[0x0112] = 1  # Orientation: das RAW ist schon gedreht
            exif[0x0131] = f"{marke.NAME} (spektrafilm by Andrea Volpato)"
            return exif.tobytes()
    except Exception:
        return None


def save_jpeg(img: np.ndarray, out_path: Path, exif: bytes | None = None) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    im = to_8bit(img)
    kwargs = {"quality": JPEG_QUALITY, "subsampling": 0, "optimize": True}
    if exif:
        kwargs["exif"] = exif
    im.save(out_path, "JPEG", **kwargs)


def develop_file(raw_path: Path, film_id: str, out_path: Path, method: str = "fast",
                 max_size: int | None = None, preview_dir: Path | None = None, print_adjust_ev: float = 0.0,
                 engine: str = "spektrafilm", korrektur_ev: float | None | str = "exif") -> dict:
    """RAW entwickeln und als JPEG speichern. Gibt die Aufnahmedaten zurück.

    Belichtung: Bei Automatik (A/S/P) gilt die eingestellte Korrektur aus dem
    EXIF als gewollte Abweichung, die das Labor ausgleicht. Bei manueller
    Belichtung wird die Abweichung aus dem Bild gemessen.
    korrektur_ev: "exif" (so wie eben), eine Zahl (Angabe der Aufnahme-App,
    z. B. iPhone-Filmkamera) oder None (immer aus dem Bild messen).
    """
    from .metadata import read_exif, jpeg_exif

    meta = read_exif(raw_path)
    deviation = None
    if korrektur_ev != "exif":
        deviation = None if korrektur_ev is None else float(korrektur_ev)
    elif meta.get("program") != 1 and meta.get("bias_ev") is not None:
        deviation = float(meta["bias_ev"])
    img = load_raw(raw_path, max_size=max_size)
    result = develop_array(img, film_id, deviation_ev=deviation, method=method,
                           cal_ev=calibration_for(meta.get("model")),
                           lift_ev=night_lift_ev(meta), adjust_ev=print_adjust_ev, engine=engine)
    save_jpeg(result, out_path, jpeg_exif(meta, engine))
    if preview_dir is not None:
        save_previews(result, preview_dir, out_path.stem)
    return meta


PREVIEW_SIZES = {"klein": 480, "gross": 2400}


def save_previews(img: np.ndarray, preview_dir: Path, stem: str) -> None:
    """Vorschaubilder für die Bibliothek (schnelles Blättern im Browser)."""
    preview_dir.mkdir(parents=True, exist_ok=True)
    im = to_8bit(img)
    for name, size in PREVIEW_SIZES.items():
        p = im.copy()
        p.thumbnail((size, size), Image.LANCZOS)
        p.save(preview_dir / f"{stem}_{name}.jpg", "JPEG", quality=86)


def jpeg_bytes(img: np.ndarray, quality: int = 88) -> bytes:
    buf = io.BytesIO()
    to_8bit(img).save(buf, "JPEG", quality=quality)
    return buf.getvalue()
