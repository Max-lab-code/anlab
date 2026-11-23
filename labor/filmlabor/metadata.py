"""Aufnahmedaten aus der RAW-Datei (Kamera, Datum, Blende, Zeit, ISO ...).

Seit die Kamera nur noch RAW speichert, kommen die EXIF-Daten der Abzüge
direkt aus dem RAW (exiv2), nicht mehr aus dem Kamera-JPEG.
"""

from __future__ import annotations

from fractions import Fraction
from pathlib import Path
from . import marke

CAMERA_NAMES = {
    "DSC-RX100M3": "RX100 III",
    "ILCE-7C": "Alpha 7C",
    "ILCE-7CM2": "Alpha 7C II",
    "ILCE-7CR": "Alpha 7CR",
}

RAW_EXTENSIONS = {".ARW", ".DNG", ".CR2", ".CR3", ".NEF", ".RAF", ".ORF", ".RW2", ".PEF", ".SRW"}


def is_raw(path: Path) -> bool:
    return path.suffix.upper() in RAW_EXTENSIONS and not path.name.startswith("._")


def _num(s: str) -> float | None:
    try:
        return float(Fraction(s.strip()))
    except (ValueError, ZeroDivisionError):
        return None


def read_exif(path: Path) -> dict:
    """Wichtigste Aufnahmedaten; fehlende Werte sind None."""
    out: dict = {}
    try:
        import exiv2
        img = exiv2.ImageFactory.open(str(path))
        img.readMetadata()
        ex = img.exifData()
    except Exception:  # noqa: BLE001 - unbekanntes Format: ohne Daten weiter
        return out

    def get(key):
        try:
            v = ex[key].toString().strip()
            return v or None
        except Exception:  # noqa: BLE001
            return None

    model = get("Exif.Image.Model")
    out["make"] = get("Exif.Image.Make")
    out["model"] = model
    out["camera"] = CAMERA_NAMES.get(model or "", model)
    out["date"] = get("Exif.Photo.DateTimeOriginal")          # "2026:11:02 18:24:52"
    out["fnumber"] = _num(get("Exif.Photo.FNumber") or "")
    exp = get("Exif.Photo.ExposureTime")
    out["exposure"] = exp
    out["exposure_s"] = _num(exp or "")
    iso = get("Exif.Photo.ISOSpeedRatings") or get("Exif.Photo.PhotographicSensitivity")
    out["iso"] = int(iso.split()[0]) if iso and iso.split()[0].isdigit() else None
    out["bias_ev"] = _num(get("Exif.Photo.ExposureBiasValue") or "")
    out["focal"] = _num(get("Exif.Photo.FocalLength") or "")
    out["focal35"] = _num(get("Exif.Photo.FocalLengthIn35mmFilm") or "")
    prog = get("Exif.Photo.ExposureProgram")
    out["program"] = int(prog) if prog and prog.isdigit() else None   # 1 = manuell
    flash = get("Exif.Photo.Flash")
    out["flash"] = bool(int(flash) & 1) if flash and flash.isdigit() else None
    out["lens"] = get("Exif.Photo.LensModel") or get("Exif.Sony2.LensID")
    return out


def display_shutter(meta: dict) -> str:
    s = meta.get("exposure_s")
    if not s:
        return ""
    if s >= 0.3:
        return f"{s:.1f}″".replace(".0″", "″")
    return f"1/{round(1 / s)}"


def summary(meta: dict) -> str:
    parts = []
    if meta.get("fnumber"):
        parts.append(f"f/{meta['fnumber']:.1f}".replace(".0", ""))
    if meta.get("exposure_s"):
        parts.append(display_shutter(meta))
    if meta.get("bias_ev"):
        parts.append(f"{meta['bias_ev']:+.1f} EV")
    if meta.get("focal35"):
        parts.append(f"{meta['focal35']:.0f} mm")
    if meta.get("flash"):
        parts.append("Blitz")
    return " · ".join(parts)


def jpeg_exif(meta: dict, engine: str = "spektrafilm") -> bytes:
    """EXIF-Block für den Abzug (Pillow)."""
    from PIL import Image
    from PIL.TiffImagePlugin import IFDRational

    def rat(v: float, limit: int):
        f = Fraction(v).limit_denominator(limit)
        return IFDRational(f.numerator, f.denominator)

    exif = Image.Exif()
    if meta.get("make"):
        exif[0x010F] = meta["make"]
    if meta.get("model"):
        exif[0x0110] = meta["model"]
    exif[0x0112] = 1
    exif[0x0131] = f"{marke.NAME} (spektrafilm by Andrea Volpato)" if engine == "spektrafilm" else marke.NAME
    if meta.get("date"):
        exif[0x0132] = meta["date"]
    sub = exif.get_ifd(0x8769)
    if meta.get("date"):
        sub[0x9003] = meta["date"]
        sub[0x9004] = meta["date"]
    if meta.get("fnumber"):
        sub[0x829D] = rat(meta["fnumber"], 100)
    if meta.get("exposure_s"):
        sub[0x829A] = rat(meta["exposure_s"], 16000)
    if meta.get("iso"):
        sub[0x8827] = int(meta["iso"])
    if meta.get("bias_ev") is not None:
        sub[0x9204] = rat(meta["bias_ev"], 10)
    if meta.get("focal"):
        sub[0x920A] = rat(meta["focal"], 100)
    if meta.get("focal35"):
        sub[0xA405] = int(meta["focal35"])
    if meta.get("lens"):
        sub[0xA434] = meta["lens"]
    return exif.tobytes()
