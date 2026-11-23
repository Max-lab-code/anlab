"""Name und Ablageorte von Anlab (ersetzt labor/filmlabor/marke.py beim Export)."""

from pathlib import Path

NAME = "Anlab"
ORDNER = "Anlab"
SPRACHE = "en"
PORT = 8747                 # anders als das private Filmlabor (8737), beide können gleichzeitig laufen
AUSWAHL = "Selects"
EIGENE_FILME = "Custom films"
IMPORT_ZUERST = True
ABZUEGE = "Prints"
NEGATIVE = "Negatives"
ZUSCHNITT = "Cropped"
VORHER = "Prints_before"
KONTAKTABZUG = "Contact sheet.jpg"
BILD = "Frame"

BILDER = Path.home() / "Pictures" / ORDNER
CACHES = Path.home() / "Library" / "Caches" / ORDNER
SUPPORT = Path.home() / "Library" / "Application Support" / ORDNER
