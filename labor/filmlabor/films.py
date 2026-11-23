"""Wie jeder Film im Labor entwickelt wird (abgeleitet aus catalog.py).

Farbfilme laufen durch spektrafilm (Andrea Volpato, physikalische Simulation
aus Kodak-/Fuji-Datenblättern): Negativ + Fotopapier, Diafilme direkt gescannt.
Schwarzweiß gibt es dort nicht; dafür hat das Labor eine eigene Entwicklung
(bw.py) mit Kennwerten je Film.
"""

from dataclasses import dataclass, field

from .catalog import FILMS


@dataclass(frozen=True)
class FilmStock:
    name: str
    # spektrafilm-Profile; None = eigene Schwarzweiß-Entwicklung
    film_profile: str | None
    print_profile: str | None
    iso: int
    # Abweichungen von den spektrafilm-Grundeinstellungen (Pfad -> Wert)
    tweaks: dict = field(default_factory=dict)
    note: str = ""
    positive: bool = False            # Diafilm: direkt gescannt, kein Abzug
    bw: dict | None = None            # Kennwerte der Schwarzweiß-Entwicklung
    eigen_only: bool = False          # eigener Film: nur mit der eigenen Simulation


STOCKS: dict[str, FilmStock] = {}
for _f in FILMS:
    _lab = _f["lab"]
    STOCKS[_f["id"]] = FilmStock(
        # Diafilme brauchen formal ein Papier, das beim Scannen des Dias aber nicht benutzt wird
        name=_f["name"], film_profile=_lab.get("film"),
        print_profile=_lab.get("print") or ("kodak_portra_endura" if _lab.get("film") else None), iso=_f["iso"],
        tweaks=dict(_lab.get("tweaks", {})), note=_f["tagline"], positive=bool(_lab.get("positive")),
        bw=_lab.get("bw"),
    )

DEFAULT_STOCK = "portra400"


def custom_stock(film_id: str) -> FilmStock | None:
    """Eigener Film (eigen/eigene_filme.py): entwickelt nur mit der eigenen Simulation."""
    from .eigen import eigene_filme
    d = eigene_filme.get(film_id)
    if d is None:
        return None
    base = STOCKS[eigene_filme.root_base(film_id)]
    return FilmStock(name=d["name"], film_profile=None, print_profile=None, iso=int(d.get("iso") or base.iso),
                     note=d.get("beschreibung", ""), positive=base.positive, eigen_only=True)


def all_stocks() -> dict[str, FilmStock]:
    from .eigen import eigene_filme
    out = dict(STOCKS)
    for fid in eigene_filme.all_films():
        out[fid] = custom_stock(fid)
    return out


def stock_for(film_id: str) -> FilmStock:
    if film_id in STOCKS:
        return STOCKS[film_id]
    return custom_stock(film_id) or STOCKS[DEFAULT_STOCK]
