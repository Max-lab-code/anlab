"""Film und Fotopapier aus den Datenblattwerten (eigen/daten/*.json).

Ein Material hat drei lichtempfindliche Schichten (Blau, Grün, Rot) mit
- Kennlinie: Dichte über log. Belichtung, je Schicht (Status M bzw. A)
- spektraler Empfindlichkeit: welche Wellenlängen die Schicht belichten
- Farbstoff: Gelb, Purpur bzw. Blaugrün, mit seiner spektralen Dichte
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

import numpy as np

from . import spektrum as sp

DATA = Path(__file__).parent / "daten"
# Abstimmung der Tonwerte je Film an spektrafilm (Entscheidung des Besitzers, 04.11.2026):
# kleine Korrektur der Farbstoffmenge je Schicht über log H, auf die Datenblattkurve gelegt.
# Erzeugt mit labor/werkzeuge/abstimmung.py graukeil; siehe docs/EIGENE_SIMULATION.md.
ABSTIMMUNG = Path(__file__).parent / "abstimmung"
_override: dict = {}
FITTED_SHIFTS: dict = {}                # gewählte Verschiebung der Kodak-Farbstoffe je Film (nm), zur Information                    # nur für das Abstimmungswerkzeug: Datenname → Korrektur
LAYERS = ("B", "G", "R")              # Schicht → Farbstoff: B→Gelb, G→Purpur, R→Blaugrün
DYES = ("Y", "M", "C")
REFERENCE_DYES = "vision3_500t"         # Kodak-Farbstoffsatz, wenn ein Datenblatt nur die Neutralkurve zeigt
AMOUNT_SMOOTH = 0.02                    # Glättung der entmischten Schichtkurven (log H)


# Schlüssel eines Materials: Name der Datendatei, für eigene Filme mit Abwandlung der
# Gradation je Schicht, z. B. „portra400|g=1.15,1.15,1.21“. Alle Zwischenspeicher laufen
# über diesen Schlüssel, so brauchen eigene Filme keine Sonderfälle.

def split_key(key: str) -> tuple[str, tuple[float, float, float]]:
    base, _, rest = key.partition("|")
    gamma = (1.0, 1.0, 1.0)
    if rest.startswith("g="):
        gamma = tuple(float(v) for v in rest[2:].split(","))
    return base, gamma


def join_key(base: str, gamma) -> str:
    gamma = tuple(round(float(g), 4) for g in gamma)
    return base if gamma == (1.0, 1.0, 1.0) else f"{base}|g={','.join(str(g) for g in gamma)}"


def data_path(key: str) -> Path:
    return DATA / f"{split_key(key)[0]}.json"


@lru_cache(maxsize=None)
def raw(name: str) -> dict:
    return json.loads(data_path(name).read_text("utf-8"))


def correction_path(key: str) -> Path:
    return ABSTIMMUNG / f"{split_key(key)[0]}.json"


def correction(key: str) -> dict | None:
    """Tonwert-Korrektur eines Films: {"x": [log H], "menge": [[ΔY, ΔM, ΔC], …]} oder None."""
    base = split_key(key)[0]
    if base in _override:
        return _override[base]
    p = correction_path(key)
    return json.loads(p.read_text("utf-8")) if p.exists() else None


class Curve:
    """Kennlinie D(logH) mit sinnvoller Fortsetzung über den gemessenen Bereich hinaus."""

    def __init__(self, points, extend_high: str = "linear"):
        p = np.asarray(points, float)
        p = p[np.argsort(p[:, 0])]
        self.x, self.y = p[:, 0], p[:, 1]
        self.extend_high = extend_high
        n = max(3, len(self.x) // 8)
        self.slope_hi = float(np.polyfit(self.x[-n:], self.y[-n:], 1)[0])

    def __call__(self, x):
        x = np.asarray(x, float)
        y = np.interp(x, self.x, self.y)
        hi = x > self.x[-1]
        if self.extend_high == "linear" and hi.any():
            # Schulter: über das Datenblatt hinaus allmählich flacher werdend
            dx = x[hi] - self.x[-1]
            y[hi] = self.y[-1] + self.slope_hi * 1.2 * np.tanh(dx / 1.2)
        return y

    def inverse(self, d):
        """logH für Dichte d (nur steigende Kurven)."""
        y = np.maximum.accumulate(self.y)
        return np.interp(d, y + np.arange(len(y)) * 1e-9, self.x)

    @property
    def dmin(self) -> float:
        return float(self.y.min())

    @property
    def dmax(self) -> float:
        return float(self.y.max())


def _shape_dye(base: np.ndarray, shift: float, width: float) -> np.ndarray:
    """Farbstoffkurve um shift nm verschieben und um ihr Maximum auf width-fache Breite dehnen."""
    peak = sp.WL[int(np.argmax(base))]
    return np.interp(peak + (sp.WL - peak - shift) / width, sp.WL, base)


def _dye_spectra(data: dict, name: str = "") -> tuple[np.ndarray, np.ndarray]:
    """Spektrale Dichte der drei Farbstoffe (3 × WL, Y, M, C) und der Minimaldichte (WL)."""
    dye = data.get("dye", {})
    if all(k in dye for k in DYES):
        dyes = np.array([sp.on_grid(*np.array(dye[k]).T, outside="hold") for k in DYES])
        dyes = np.clip(dyes, 0, None)
    else:
        # nur Neutral und Minimaldichte im Datenblatt: Kodak-Farbstoffe so skalieren,
        # dass ihre Summe die Neutralkurve ergibt (nicht-negative kleinste Quadrate)
        from scipy.optimize import nnls
        ref = raw(REFERENCE_DYES)["dye"]
        base = np.array([sp.on_grid(*np.array(ref[k]).T, outside="hold") for k in DYES])
        neutral = sp.on_grid(*np.array(dye["neutral"]).T, outside="hold")
        dmin = sp.on_grid(*np.array(dye["dmin"]).T, outside="hold") if "dmin" in dye else np.zeros_like(neutral)
        m = (sp.WL >= 400) & (sp.WL <= 700)
        tuned = (correction(name) or {}).get("farbstoffe") if name else None
        if tuned:
            # Einzelfarbstoffe stehen in keinem Datenblatt: Lage und Breite an spektrafilm eingestellt
            # (werkzeuge/abstimmung.py farbstoffe, Ausnahme des Besitzers)
            shaped = np.array([_shape_dye(b, s_, w_) for b, s_, w_ in
                               zip(base, tuned["verschiebung_nm"], tuned["breite"])])
            return shaped / shaped.max(axis=1, keepdims=True), \
                (sp.on_grid(*np.array(dye["dmin"]).T, outside="hold") if "dmin" in dye else None)
        # Farbstoffe dürfen sich etwas verschieben (anderer Kuppler): ±10 nm probieren
        best = None
        for sy in (-10, -5, 0, 5, 10):
            for sm in (-10, -5, 0, 5, 10):
                for sc in (-15, -10, -5, 0, 5, 10):
                    shifted = np.array([np.interp(sp.WL - s, sp.WL, b) for b, s in zip(base, (sy, sm, sc))])
                    coef, res = nnls(shifted[:, m].T, (neutral - dmin)[m])
                    if best is None or res < best[0]:
                        best = (res, shifted, coef, (sy, sm, sc))
        dyes = best[1] / best[1].max(axis=1, keepdims=True)
        if name:
            FITTED_SHIFTS[split_key(name)[0]] = best[3]
    dmin = sp.on_grid(*np.array(dye["dmin"]).T, outside="hold") if "dmin" in dye else None
    return dyes, dmin


def _unmix_paper_dyes(dyes: np.ndarray) -> np.ndarray:
    """Farbstoffkurven von Fotopapier bereinigen. Die Datenblattkurven werden an
    Farbfeldern gemessen, die neben dem gewünschten Farbstoff auch etwas von den
    beiden anderen enthalten (die Schichten sind nicht ganz getrennt belichtbar).
    Eigenes Verfahren: von jeder Kurve so viel der beiden anderen abziehen, wie im
    Hauptband des anderen Farbstoffs (±15 nm um sein Maximum) möglich ist, ohne
    dass die Kurve dort negativ wird. Das ist die größtmögliche Bereinigung; echte
    Farbstoffe behalten trotzdem ihre Nebenabsorption außerhalb dieser Bänder."""
    wl = sp.WL
    vis = (wl >= 420) & (wl <= 700)
    peaks = [wl[vis][np.argmax(d[vis])] for d in dyes]
    out = dyes.copy()
    for _ in range(3):
        for i in range(3):
            for j in range(3):
                if i == j:
                    continue
                band = np.abs(wl - peaks[j]) <= 15
                a = float(np.min(out[i, band] / np.maximum(out[j, band], 1e-6)))
                if a > 0:
                    out[i] = out[i] - a * out[j]
    return np.clip(out, 0.0, None)


def _masked(dyes: np.ndarray, status: np.ndarray) -> np.ndarray:
    """Farbmaske der Farbnegative: Die farbigen Kuppler (orange Grundfärbung)
    werden dort verbraucht, wo Farbstoff entsteht, und gleichen so dessen
    Nebenabsorptionen aus. Purpur schluckt etwas Blau, Blaugrün etwas Grün und
    Blau; die Maske nimmt genau so viel wieder weg. Wirksame Farbstoffkurven:
    Nebenabsorption in den fremden Kanälen = 0 (bezogen auf Status M)."""
    y, m, c = dyes
    a = status @ dyes.T                  # Kanal (B, G, R) × Farbstoff (Y, M, C)
    m_eff = m - a[0, 1] / a[0, 0] * y
    a2 = status @ np.array([y, m_eff, c]).T
    c_eff = c - a2[1, 2] / a2[1, 1] * m_eff
    a3 = status @ np.array([y, m_eff, c_eff]).T
    c_eff = c_eff - a3[0, 2] / a3[0, 0] * y
    return np.array([y, m_eff, c_eff])


class Material:
    @property
    def is_print(self) -> bool:
        """Abzugsmaterial: Fotopapier (Aufsicht) oder Kinopositiv (Durchsicht, Kodak 2383)."""
        return self.kind in ("papier", "kinopositiv")

    @property
    def transparent(self) -> bool:
        """Durchsicht: Bezug ist der klare Film (Dia, Kinopositiv), nicht ein weißes Papier."""
        return self.kind in ("dia", "kinopositiv")

    def __init__(self, name: str, status_kind: str):
        d = raw(name)
        self.name = name
        self.kind = d["art"]
        extend = "hold" if self.kind in ("papier", "kinopositiv", "dia") else "linear"
        # Empfindlichkeit: 10^logS, außerhalb des Diagramms weich auslaufend; je Schicht auf Summe 1
        sens = np.array([10.0 ** sp.on_grid(*np.array(d["sens"][k]).T, outside="taper") for k in LAYERS])
        self.sens = sens / sens.sum(axis=1, keepdims=True)
        self.dyes, dmin_spec = _dye_spectra(d, name)
        self.status = sp.status(status_kind)
        if self.is_print:
            self.dyes = _unmix_paper_dyes(self.dyes)
        if self.kind == "negativ":
            self.dyes = _masked(self.dyes, self.status)
        # Dichte der Farbstoffe in den drei Densitometer-Kanälen (Kanal × Farbstoff)
        self.A = self.status @ self.dyes.T
        # Kennlinien: Datenblatt (reference_curves, z. B. für den Empfindlichkeitspunkt) und
        # die gerechneten (curves), gegebenenfalls mit Tonwert-Abstimmung
        self.reference_curves = [Curve(d["char"][k], extend) for k in LAYERS]
        self.curves = self.reference_curves
        corr = correction(name) if self.kind == "negativ" else None
        if corr and "x" in corr:
            self.curves = self._corrected(corr, extend)
        gamma = split_key(name)[1]
        if gamma != (1.0, 1.0, 1.0):
            pivot = self._pivot()                 # am Datenblatt, für beide Kurvensätze gleich
            self.reference_curves = self._steeper(self.reference_curves, gamma, pivot, extend)
            self.curves = self._steeper(self.curves, gamma, pivot, extend)
        self.dmin_status = np.array([c.dmin for c in self.curves])
        if dmin_spec is None:                     # flach in Höhe der Kennlinien-Minimaldichte
            dmin_spec = np.full(len(sp.WL), float(self.dmin_status.mean()))
        self.dmin_spec = dmin_spec
        # Spektrale Minimaldichte so anpassen, dass sie im Densitometer die Kennlinien-Dmin ergibt
        self.dmin_spec = self.dmin_spec + (self.dmin_status - self.status @ self.dmin_spec) @ np.linalg.pinv(self.A).T @ self.dyes
        self._unmix()

    def _corrected(self, corr: dict, extend) -> list:
        """Datenblattkurven plus Tonwert-Abstimmung. Die Korrektur ist als Farbstoffmenge je
        Schicht gegeben und wirkt im Densitometer über die Farbstoffdichten (A). Außerhalb der
        Stützstellen bleibt sie gleich; die Kurven steigen weiterhin."""
        kx = np.asarray(corr["x"], float)
        dm = np.asarray(corr["menge"], float)                  # Stützstellen × Farbstoff
        ds = dm @ self.A.T                                     # → Densitometer-Kanal
        lo = min(min(c.x.min() for c in self.reference_curves), kx.min())
        hi = max(max(c.x.max() for c in self.reference_curves), kx.max())
        xs = np.linspace(lo, hi, 600)
        out = []
        for i, c in enumerate(self.reference_curves):
            y = np.maximum(c(xs) + np.interp(xs, kx, ds[:, i]), c.dmin)    # Filmgrundlage bleibt
            out.append(Curve(np.column_stack([xs, np.maximum.accumulate(y)]), extend))
        return out

    def _pivot(self) -> float:
        """Drehpunkt für geänderte Gradation: Mittelgrau, Negativ 0,75 über Schleier, Dia
        Dichte 1,0 (je in der Grünschicht der Datenblattkurve)."""
        g = self.reference_curves[1]
        if self.kind == "dia":
            return float(np.interp(-1.0, -np.minimum.accumulate(g.y), g.x))
        return float(g.inverse(g.dmin + 0.75))

    def _steeper(self, curves, gamma, pivot, extend) -> list:
        """Gradation je Schicht um den Faktor gamma ändern (eigene Filme) um den Drehpunkt."""
        out = []
        for c, k in zip(curves, gamma):
            out.append(Curve(np.column_stack([pivot + (c.x - pivot) / k, c.y]), extend))
        return out

    def _unmix(self):
        """Kennlinien je Schicht „entmischen“. Das Datenblatt zeigt Densitometer-Dichten
        einer neutralen Belichtungsreihe. In jedem Kanal stecken dabei auch die
        Nebenabsorptionen der anderen Farbstoffe (z. B. misst der Grünkanal etwas
        vom Blaugrün mit). Je Belichtungsstufe die 3×3-Umkehr rechnen: So viel
        Farbstoff bildet jede Schicht bei ihrer eigenen Belichtung. Neutrale
        Belichtungen ergeben damit genau die Datenblattkurven; bei farbigem Licht
        bildet jede Schicht nur ihren eigenen Farbstoff (wie im echten Film)."""
        lo = min(c.x.min() for c in self.curves) - 3.0
        hi = max(c.x.max() for c in self.curves) + 3.0
        x = np.linspace(lo, hi, 1200)
        status = np.column_stack([c(x) for c in self.curves])
        amounts = np.linalg.solve(self.A, (status - self.dmin_status).T).T
        # Ausgelesene Kurven haben kleine Zacken, die Umkehr verstärkt sie: leicht glätten
        # (σ = 0,02 log H, weit unter jeder sichtbaren Kennlinienform)
        from scipy.ndimage import gaussian_filter1d
        amounts = gaussian_filter1d(amounts, AMOUNT_SMOOTH / (x[1] - x[0]), axis=0, mode="nearest")
        amounts = np.maximum(amounts, 0.0)
        # jede Schicht bildet mit mehr Licht mehr (Dia: weniger) Farbstoff, nie umgekehrt
        acc = np.minimum.accumulate if self.kind == "dia" else np.maximum.accumulate
        self.layer_x, self.layer_amounts = x, acc(amounts, axis=0)
        # Entwicklungsstand 0 … 1 für die DIR-Kuppler: wie viel Silber schon entwickelt ist
        # (gemittelt über die Schichten, damit Grau in allen Schichten gleich zählt).
        # Beim Dia entsteht das hemmende Silberbild in der Erstentwicklung, also dort,
        # wo später wenig Farbstoff bleibt.
        span = self.layer_amounts.max(axis=0) - self.layer_amounts.min(axis=0)
        level = ((self.layer_amounts - self.layer_amounts.min(axis=0)) / np.maximum(span, 1e-6)).mean(axis=1)
        self.dir_level = 1.0 - level if self.kind == "dia" else level

    def dye_amounts(self, log_h: np.ndarray) -> np.ndarray:
        """Farbstoffmenge je Schicht (N × 3, Y, M, C) zur log. Belichtung der Schicht (N × 3)."""
        return np.column_stack([np.interp(log_h[:, i], self.layer_x, self.layer_amounts[:, i]) for i in range(3)])

    def densities(self, log_h: np.ndarray) -> np.ndarray:
        """Densitometer-Dichten (N × 3, Kanal B, G, R) zur log. Belichtung je Schicht (N × 3).
        Jeder Kanal misst alle drei Farbstoffe (Haupt- und Nebenabsorption)."""
        return self.dmin_status[None, :] + self.dye_amounts(log_h) @ self.A.T

    def status_from_amounts(self, amounts: np.ndarray) -> np.ndarray:
        """Farbstoffmengen (N × 3) → Densitometer-Dichten (N × 3)."""
        return self.dmin_status[None, :] + np.asarray(amounts) @ self.A.T

    def amounts_from_status(self, dens: np.ndarray) -> np.ndarray:
        """Densitometer-Dichten (N × 3) → Farbstoffmengen (N × 3), nicht negativ."""
        return np.maximum(np.linalg.solve(self.A, (np.asarray(dens) - self.dmin_status).T).T, 0.0)

    def spectral_from_amounts(self, amounts: np.ndarray) -> np.ndarray:
        """Farbstoffmengen (N × 3) → spektrale Dichte (N × WL). Glatt, ohne Umkehr."""
        return np.maximum(self.dmin_spec[None, :] + np.asarray(amounts) @ self.dyes, 0.0)

    def spectral_density(self, dens: np.ndarray) -> np.ndarray:
        """Spektrale Dichte (N × WL) zu Densitometer-Dichten (N × 3): Farbstoffmengen
        so, dass das Densitometer genau diese Dichten misst."""
        amounts = np.linalg.solve(self.A, (dens - self.dmin_status).T).T
        amounts = np.maximum(amounts, 0.0)
        return np.maximum(self.dmin_spec[None, :] + amounts @ self.dyes, 0.0)


@lru_cache(maxsize=None)
def film(name: str) -> Material:
    return Material(name, "M" if raw(name)["art"] == "negativ" else "A")


@lru_cache(maxsize=None)
def paper(name: str = "endura") -> Material:
    return Material(name, "A")
