"""Welche Datenblattwerte und Einstellungen jeder Katalogfilm in der eigenen
Simulation nutzt.

- daten:      Datei in eigen/daten (aus dem Hersteller-Datenblatt)
- licht:      Lichtart, auf die der Film abgestimmt ist (Tageslicht oder 3200 K)
- dir:        Stärke der DIR-Kuppler (Hemmung zwischen den Schichten, siehe engine.py),
              Faktor auf die gemeinsame Verteilung DIR_SHAPE_NEG/DIA. Die Datenblätter
              nennen sie nicht. Auf Wunsch des Besitzers (04.11.2026) mit
              werkzeuge/abstimmung.py so eingestellt, dass die Farbtafeln denen von
              spektrafilm in der Labor-Einstellung möglichst nahe kommen (bei −2, 0 und
              +2 Blenden). Neue Filme ohne Abstimmung: 0,18.
- datenblatt_iso: Empfindlichkeit laut Datenblatt, wenn die Kamera anders belichtet
              (dünneres Negativ). Nicht bei CineStill 800T: Das ist Vision3 500T, aber im
              C-41-Prozess entwickelt statt ECN-2; das wirkt wie eine Schiebeentwicklung,
              deshalb gibt CineStill ISO 800 an (seit FORMAT 22 so gerechnet; mit der
              Verschiebung um ⅔ Blende wurde das Schwarz grau, L* 14 statt 5)
- korn:       Print Grain Index (Kodak, 4×6-Abzug vom Kleinbild) bzw. aus dem
              RMS-Wert (Fuji) geschätzt; 25 = an der Sichtbarkeitsgrenze
- halation:   Stärke des roten Lichthofs (Rot, Grün, Blau), Radius in µm
- papier:     Fotopapier für den Abzug, wie im spektrafilm-Weg des Labors (catalog.py, „print“):
              Portra und CineStill auf Portra Endura, Ektar auf Ultra Endura, Gold und
              UltraMax auf Supra Endura, Fuji auf Crystal Archive Typ II (Kennlinie
              ersatzweise von Supra Endura), Vision3 250D/200T auf Kinopositiv Kodak 2383.
- ton:        Grundton des Abzugs (warm, grün) in Dichte – wie ein Labor bestimmte
              Filme bewusst abzieht. Wie im spektrafilm-Weg nur bei Gold (wärmer);
              die früheren Töne (Portra warm, Fuji grün) sind seit FORMAT 13 entfallen
"""

from __future__ import annotations

KODAK_HALATION = ((0.05, 0.015, 0.0), 65.0)       # mit Lichthofschutzschicht; wie der spektrafilm-Weg des Labors (FORMAT 24)
REMJET_FREI = ((0.30, 0.07, 0.0), 75.0)          # CineStill: Schutzschicht entfernt

FILME: dict[str, dict] = {
    # Farbnegativ, Kodak (Print Grain Index aus dem Datenblatt)
    "portra160": dict(daten="portra160", papier="portra_endura", dir=0.183, korn=28),
    "portra400": dict(daten="portra400", papier="portra_endura", dir=0.183, korn=37),
    "portra800": dict(daten="portra800", papier="portra_endura", dir=0.184, korn=48),
    "ektar100": dict(daten="ektar100", papier="ultra_endura", dir=0.136, korn=22),
    "gold200": dict(daten="gold200", papier="supra_endura", dir=0.173, korn=44, ton=(0.06, 0.0)),
    "ultramax400": dict(daten="ultramax400", papier="supra_endura", dir=0.178, korn=50),       # PGI nicht angegeben: geschätzt
    # Farbnegativ, Fuji (RMS 4 → geschätzter PGI)
    "fujic200": dict(daten="fujic200", papier="crystal_archive2", dir=0.150, korn=42),
    "superia400": dict(daten="superia400", papier="crystal_archive2", dir=0.153, korn=45),
    "pro400h": dict(daten="pro400h", papier="crystal_archive2", dir=0.161, korn=38),
    # Kinofilm (Vision3, ECN-2) und CineStill (Vision3 ohne Lichthofschutz)
    "vision250d": dict(daten="vision3_250d", papier="kodak2383", dir=0.074, korn=36),
    "vision200t": dict(daten="vision3_200t", papier="kodak2383", licht="3200K", dir=0.089, korn=35),
    "cinestill800t": dict(daten="vision3_500t", papier="portra_endura", licht="3200K", dir=0.165, korn=46, halation=REMJET_FREI),
    "cinestill50d": dict(daten="vision3_50d", papier="portra_endura", dir=0.130, korn=24, halation=REMJET_FREI),
    # Diafilm (direkt betrachtet, kein Abzug)
    "ektachrome100": dict(daten="ektachrome100", dir=0.018, korn=24),
    "kodachrome64": dict(daten="kodachrome64", dir=0.023, korn=26),
    "provia100": dict(daten="provia100f", dir=0.030, korn=24),
    "velvia100": dict(daten="velvia100", dir=0.020, korn=24),
}


def settings(film_id: str) -> dict | None:
    """Einstellungen der eigenen Simulation für einen Katalogfilm oder einen eigenen Film."""
    s = FILME.get(film_id)
    if s is None:
        from . import eigene_filme
        return eigene_filme.settings(film_id, settings)
    from ..catalog import BY_ID
    out = dict(licht="D55", papier="endura", dir=0.18, korn=37, halation=KODAK_HALATION, iso=BY_ID[film_id]["iso"])
    out.update(s)
    # Lichthof wie im spektrafilm-Weg des Labors (catalog.py, „tweaks“), z. B. CineStill ohne Schutzschicht
    tw = BY_ID[film_id].get("lab", {}).get("tweaks", {})
    if "film_render.halation.halation_strength" in tw:
        out["halation"] = (tuple(tw["film_render.halation.halation_strength"]),
                           float(tw.get("film_render.halation.halation_first_sigma_um", (65.0,))[0]))
    out.setdefault("datenblatt_iso", out["iso"])     # eigene Filme mit anderer ISO belichten anders
    return out


def supported() -> list[str]:
    """Alle Filme, die die eigene Simulation entwickeln kann (Katalog und eigene Filme)."""
    from . import eigene_filme
    return list(FILME) + list(eigene_filme.all_films())
