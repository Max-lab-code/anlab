"""Filmkatalog: alle Filme, die das Labor entwickeln kann.

Ein Eintrag beschreibt einen Film dreifach:
- für dich: Beschreibung, Eigenschaften, wofür er sich eignet (Oberfläche)
- für die Kamera: das Rezept (Creative Style usw.) für Sucherbild und JPEG,
  geschrieben nach FILMCAM/REZEPTE.TXT
- für das Labor: welches spektrafilm-Profil und Papier (oder die
  Schwarzweiß-Entwicklung)

Die Beschreibungen fassen bekanntes Verhalten der Filme zusammen. Wie nah die
Simulation dem einzelnen Film kommt, hängt vom spektrafilm-Profil ab.
"""

from __future__ import annotations

COLOR, SLIDE, CINE, BW = "Farbnegativ", "Diafilm", "Kinofilm", "Schwarzweiß"

# Zwecke (für Filter und Kennzeichnung)
PURPOSES = ["Porträt", "Hochzeit & Feier", "Reise", "Landschaft", "Natur", "Street", "Alltag",
            "Innenräume", "Nacht", "Sonne & Strand", "Kunstlicht", "Architektur"]


def cam(style, contrast=0, saturation=0, sharpness=0, wb="auto", ev=0.0, temp=None):
    c = {"creativeStyle": style, "contrast": contrast, "saturation": saturation, "sharpness": sharpness,
         "whiteBalance": wb, "exposureCompensation": ev}
    if temp:
        c["colorTemperature"] = temp
    return c


FILMS: list[dict] = [
    # ----- Farbnegativ -------------------------------------------------------------
    {
        "id": "portra160", "name": "Kodak Portra 160", "shortName": "Portra 160", "manufacturer": "Kodak",
        "iso": 160, "kind": COLOR, "accentColor": "#E0A042", "can": ["#f2b33d", "#2a2522", "#2a2522"],
        "tagline": "Feinstes Portra-Korn, sanfte Hauttöne, viel Licht nötig.",
        "description": "Der ruhigste der Portra-Familie: sehr feines Korn, weiche Kontraste und besonders natürliche Hauttöne. "
                       "Er braucht gutes Licht, belohnt dafür mit seidigen, hellen Bildern, die nie schreien. "
                       "Klassiker für Porträt- und Hochzeitsfotografen bei Tageslicht.",
        "traits": {"Farben": "natürlich, zurückhaltend warm", "Kontrast": "niedrig", "Korn": "sehr fein",
                   "Spielraum": "sehr groß nach oben, wenig nach unten"},
        "best": ["Porträt", "Hochzeit & Feier", "Sonne & Strand", "Alltag"],
        "avoid": ["Nacht", "Innenräume ohne Blitz"],
        "tip": "Lieber eine Blende überbelichten (+0,7 bis +1): Hauttöne werden noch schöner.",
        "lab": {"film": "kodak_portra_160", "print": "kodak_portra_endura"},
        "camera": cam("portrait", -1, -1, -1, "daylight", 0.7),
    },
    {
        "id": "portra400", "name": "Kodak Portra 400", "shortName": "Portra 400", "manufacturer": "Kodak",
        "iso": 400, "kind": COLOR, "accentColor": "#E0A042", "can": ["#f2b33d", "#2a2522", "#2a2522"],
        "tagline": "Der Allrounder: warme Hauttöne, riesiger Spielraum.",
        "description": "Der beliebteste Farbfilm überhaupt. Warme, schmeichelnde Hauttöne, gedeckte Sättigung und ein enormer "
                       "Belichtungsspielraum: Überbelichtung um zwei, drei Blenden steckt er weg und wird dabei nur schöner. "
                       "Funktioniert von Sonne bis Dämmerung.",
        "traits": {"Farben": "warm, pastellig", "Kontrast": "mittel-niedrig", "Korn": "fein",
                   "Spielraum": "riesig nach oben"},
        "best": ["Porträt", "Hochzeit & Feier", "Reise", "Alltag", "Street"],
        "avoid": [],
        "tip": "Im Zweifel überbelichten. Bei Gegenlicht auf die Schatten messen.",
        "lab": {"film": "kodak_portra_400", "print": "kodak_portra_endura"},
        "camera": cam("portrait", -1, -1, -1, "cloudy-daylight", 0.7),
    },
    {
        "id": "portra800", "name": "Kodak Portra 800", "shortName": "Portra 800", "manufacturer": "Kodak",
        "iso": 800, "kind": COLOR, "accentColor": "#E0A042", "can": ["#f2b33d", "#2a2522", "#2a2522"],
        "tagline": "Portra für wenig Licht: Dämmerung, Innenräume, Konzerte.",
        "description": "Der lichtstarke Portra. Etwas mehr Korn und Sättigung als 160/400, aber dieselben schönen Hauttöne. "
                       "Ideal, wenn das Licht knapp wird: abends draußen, in Räumen, auf Feiern ohne Blitz.",
        "traits": {"Farben": "warm, etwas kräftiger", "Kontrast": "mittel", "Korn": "sichtbar, aber fein",
                   "Spielraum": "groß"},
        "best": ["Innenräume", "Hochzeit & Feier", "Nacht", "Street"],
        "avoid": ["Sonne & Strand (zu empfindlich bei Offenblende)"],
        "tip": "Gut für Kunstlicht und Dämmerung. Lieber knapp überbelichten als unter.",
        "lab": {"film": "kodak_portra_800", "print": "kodak_portra_endura"},
        "camera": cam("portrait", 0, 0, -1, "auto", 0.3),
    },
    {
        "id": "ektar100", "name": "Kodak Ektar 100", "shortName": "Ektar 100", "manufacturer": "Kodak",
        "iso": 100, "kind": COLOR, "accentColor": "#C8442E", "can": ["#d8452f", "#f4e7d0", "#f4e7d0"],
        "tagline": "Feinstes Korn, knallige Farben – der Landschaftsfilm.",
        "description": "Der feinkörnigste Farbnegativfilm der Welt. Kräftige, satte Farben mit hohem Kontrast, "
                       "vor allem Rot und Blau leuchten. Für Landschaft, Reise und Architektur bei gutem Licht. "
                       "Hauttöne können ins Rötliche kippen.",
        "traits": {"Farben": "sehr kräftig, klar", "Kontrast": "hoch", "Korn": "extrem fein",
                   "Spielraum": "kleiner, eher wie Dia"},
        "best": ["Landschaft", "Reise", "Architektur", "Natur", "Sonne & Strand"],
        "avoid": ["Porträt (Hauttöne rötlich)", "Nacht"],
        "tip": "Genau belichten. Überbelichtung verzeiht er weniger als Portra.",
        "lab": {"film": "kodak_ektar_100", "print": "kodak_ultra_endura"},
        "camera": cam("vivid", 1, 2, 1, "daylight", 0.0),
    },
    {
        "id": "gold200", "name": "Kodak Gold 200", "shortName": "Gold 200", "manufacturer": "Kodak",
        "iso": 200, "kind": COLOR, "accentColor": "#E8B923", "can": ["#f4c21c", "#c8272d", "#2a1a10"],
        "tagline": "Sonniges Gelb, Nostalgie pur – der Urlaubsfilm.",
        "description": "Der Consumer-Klassiker aus unzähligen Familienalben. Warm, golden, mit leicht gelblichem Grundton "
                       "und angenehmer Sättigung. Bei Sonne unschlagbar sommerlich, bei trübem Wetter eher flau.",
        "traits": {"Farben": "warm, gelblich, nostalgisch", "Kontrast": "mittel", "Korn": "sichtbar",
                   "Spielraum": "gut"},
        "best": ["Sonne & Strand", "Reise", "Alltag", "Street"],
        "avoid": ["Innenräume ohne Blitz", "Nacht"],
        "tip": "Braucht Sonne. Leicht überbelichten macht die Farben noch wärmer.",
        "lab": {"film": "kodak_gold_200", "print": "kodak_supra_endura", "tweaks": {"enlarger.y_filter_shift": -8.0}},
        "camera": cam("standard", 0, 1, 0, "color-temp", 0.3, temp=6300),
    },
    {
        "id": "ultramax400", "name": "Kodak UltraMax 400", "shortName": "UltraMax 400", "manufacturer": "Kodak",
        "iso": 400, "kind": COLOR, "accentColor": "#3D5DB0", "can": ["#2c4fa8", "#f2c21e", "#ffffff"],
        "tagline": "Der günstige Alleskönner mit kräftigen Farben.",
        "description": "Kodaks robuster Allround-Film: kräftiger und kontrastreicher als Portra, etwas gröberes Korn, "
                       "sehr verzeihend. Für alles, was spontan passiert – Ausflüge, Partys, Straße.",
        "traits": {"Farben": "kräftig, leicht warm", "Kontrast": "mittel-hoch", "Korn": "sichtbar",
                   "Spielraum": "groß"},
        "best": ["Alltag", "Street", "Reise", "Hochzeit & Feier"],
        "avoid": [],
        "tip": "Unkompliziert. Funktioniert auch bei wechselndem Licht.",
        "lab": {"film": "kodak_ultramax_400", "print": "kodak_supra_endura"},
        "camera": cam("standard", 1, 1, 0, "auto", 0.3),
    },
    {
        "id": "fujic200", "name": "Fujifilm C200", "shortName": "C200", "manufacturer": "Fujifilm",
        "iso": 200, "kind": COLOR, "accentColor": "#2E8B57", "can": ["#1f8a4c", "#ffffff", "#ffffff"],
        "tagline": "Kühl, frisch, grünlich – Fuji im Alltag.",
        "description": "Der klassische Fujicolor-200-Look: kühlere Farben, frische Grün- und Blautöne, "
                       "leicht grünliche Schatten. Ein schöner Gegenpol zu den warmen Kodak-Filmen.",
        "traits": {"Farben": "kühl, frisch, grünlich", "Kontrast": "mittel", "Korn": "sichtbar",
                   "Spielraum": "gut"},
        "best": ["Natur", "Alltag", "Street", "Reise"],
        "avoid": ["Kunstlicht (wird grünlich)"],
        "tip": "Bei Sonne und im Grünen am schönsten.",
        "lab": {"film": "fujifilm_c200", "print": "fujifilm_crystal_archive_typeii"},
        "camera": cam("landscape", 0, 0, 0, "daylight", 0.3),
    },
    {
        "id": "superia400", "name": "Fujicolor Superia X-TRA 400", "shortName": "Superia 400", "manufacturer": "Fujifilm",
        "iso": 400, "kind": COLOR, "accentColor": "#3C9A4A", "can": ["#2f9a45", "#e9373b", "#ffffff"],
        "tagline": "Satte Grüns, kühle Schatten – stark bei Nacht.",
        "description": "Fujis vielseitiger 400er: kräftige Grün- und Blautöne, kühle, leicht türkise Schatten und "
                       "ein unverwechselbarer Look bei Kunstlicht und in der Nacht. Viel Charakter.",
        "traits": {"Farben": "kräftig, kühl-grün", "Kontrast": "mittel-hoch", "Korn": "sichtbar",
                   "Spielraum": "groß"},
        "best": ["Nacht", "Street", "Natur", "Reise"],
        "avoid": ["Porträt bei Kunstlicht (Haut wird grünlich)"],
        "tip": "Bei Nacht mit Leuchtreklame entfaltet er seinen Charme.",
        "lab": {"film": "fujifilm_xtra_400", "print": "fujifilm_crystal_archive_typeii"},
        "camera": cam("landscape", 1, 1, 0, "daylight", 0.3),
    },
    {
        "id": "pro400h", "name": "Fujifilm Pro 400H", "shortName": "Pro 400H", "manufacturer": "Fujifilm",
        "iso": 400, "kind": COLOR, "accentColor": "#7FA7C9", "can": ["#e8eef3", "#6f97bd", "#22313f"],
        "tagline": "Luftige Pastelltöne – Liebling der Hochzeitsfotografen.",
        "description": "Inzwischen eingestellt und gerade deshalb legendär: zarte Pastellfarben, kühles, frisches Grün, "
                       "helle, luftige Bilder bei Überbelichtung. Der Look vieler Fine-Art-Hochzeiten.",
        "traits": {"Farben": "pastell, kühl", "Kontrast": "niedrig", "Korn": "fein",
                   "Spielraum": "sehr groß nach oben"},
        "best": ["Hochzeit & Feier", "Porträt", "Natur", "Sonne & Strand"],
        "avoid": ["Nacht"],
        "tip": "Großzügig überbelichten (+1 bis +2) für den typischen hellen Look.",
        "lab": {"film": "fujifilm_pro_400h", "print": "fujifilm_crystal_archive_typeii"},
        "camera": cam("light", -1, -1, -1, "daylight", 1.0),
    },
    # ----- Diafilm ------------------------------------------------------------------
    {
        "id": "ektachrome100", "name": "Kodak Ektachrome E100", "shortName": "Ektachrome", "manufacturer": "Kodak",
        "iso": 100, "kind": SLIDE, "accentColor": "#2F6FB5", "can": ["#1f5fae", "#f4c21c", "#ffffff"],
        "tagline": "Klares Dia, neutrale Farben, sauberes Blau.",
        "description": "Der moderne Kodak-Diafilm: neutrale, klare Farben mit feinem Korn und einem schönen, sauberen Blau. "
                       "Wie jedes Dia gnadenlos bei der Belichtung: Was du belichtest, siehst du – das Labor gleicht nichts aus.",
        "traits": {"Farben": "klar, neutral bis kühl", "Kontrast": "hoch", "Korn": "sehr fein",
                   "Spielraum": "klein (±⅓ Blende)"},
        "best": ["Landschaft", "Reise", "Architektur", "Sonne & Strand"],
        "avoid": ["Nacht", "starke Kontraste"],
        "tip": "Auf die Lichter belichten, nicht auf die Schatten. Lieber etwas knapper.",
        "lab": {"film": "kodak_ektachrome_100", "positive": True},
        "camera": cam("clear", 1, 1, 1, "daylight", -0.3),
    },
    {
        "id": "kodachrome64", "name": "Kodak Kodachrome 64", "shortName": "Kodachrome", "manufacturer": "Kodak",
        "iso": 64, "kind": SLIDE, "accentColor": "#D9A21B", "can": ["#f4c21c", "#c8272d", "#1a1a1a"],
        "tagline": "Die Legende: tiefe Rottöne, warmes Licht, Geschichte.",
        "description": "Der Film von National Geographic und unzähligen Reisebildern des 20. Jahrhunderts. Tiefe, warme Rottöne, "
                       "dichte Schatten, unverwechselbar. Real seit 2010 nicht mehr entwickelbar – hier lebt er weiter.",
        "traits": {"Farben": "warm, tiefe Rottöne", "Kontrast": "hoch", "Korn": "fein",
                   "Spielraum": "klein"},
        "best": ["Reise", "Street", "Sonne & Strand", "Architektur"],
        "avoid": ["Nacht", "Innenräume"],
        "tip": "Braucht viel Licht. Schatten werden tief und satt – bewusst einsetzen.",
        "lab": {"film": "kodak_kodachrome_64", "positive": True},
        "camera": cam("deep", 1, 1, 0, "daylight", -0.3),
    },
    {
        "id": "provia100", "name": "Fujichrome Provia 100F", "shortName": "Provia 100F", "manufacturer": "Fujifilm",
        "iso": 100, "kind": SLIDE, "accentColor": "#2F8F6B", "can": ["#22806a", "#ffffff", "#ffffff"],
        "tagline": "Das neutrale Profi-Dia – präzise und ausgewogen.",
        "description": "Fujis Referenz-Diafilm: neutrale, natürliche Farben, extrem feines Korn, moderater Kontrast. "
                       "Weniger knallig als Velvia, dafür vielseitiger – auch für Menschen geeignet.",
        "traits": {"Farben": "neutral, natürlich", "Kontrast": "mittel-hoch", "Korn": "extrem fein",
                   "Spielraum": "klein"},
        "best": ["Landschaft", "Reise", "Architektur", "Porträt"],
        "avoid": ["Nacht"],
        "tip": "Genau messen, Lichter schützen.",
        "lab": {"film": "fujifilm_provia_100f", "positive": True},
        "camera": cam("standard", 1, 0, 1, "daylight", -0.3),
    },
    {
        "id": "velvia100", "name": "Fujichrome Velvia 100", "shortName": "Velvia 100", "manufacturer": "Fujifilm",
        "iso": 100, "kind": SLIDE, "accentColor": "#7A3FA0", "can": ["#6b2f91", "#e9373b", "#ffffff"],
        "tagline": "Maximale Farbe – der Landschafts-Hammer.",
        "description": "Der Film, der Landschaftsfotografie geprägt hat: extrem gesättigte Farben, leuchtende Grüns, "
                       "tiefblauer Himmel, harter Kontrast. Für Porträts ungeeignet, für Sonnenuntergänge spektakulär.",
        "traits": {"Farben": "extrem gesättigt", "Kontrast": "sehr hoch", "Korn": "extrem fein",
                   "Spielraum": "sehr klein"},
        "best": ["Landschaft", "Natur", "Sonne & Strand"],
        "avoid": ["Porträt", "Street", "Nacht"],
        "tip": "Im weichen Licht (Morgen, Abend, bewölkt) am schönsten. Mittags zu hart.",
        "lab": {"film": "fujifilm_velvia_100", "positive": True},
        "camera": cam("vivid", 2, 3, 1, "daylight", -0.3),
    },
    # ----- Kinofilm -------------------------------------------------------------------
    {
        "id": "cinestill800t", "name": "CineStill 800T", "shortName": "CineStill 800T", "manufacturer": "CineStill",
        "iso": 800, "kind": CINE, "accentColor": "#B23A48", "can": ["#1a1a1a", "#d2263a", "#ffffff"],
        "tagline": "Kunstlicht-Kinofilm mit roten Lichthöfen – die Nacht.",
        "description": "Kodak-Kinofilm ohne Lichthofschutz, für Fotokameras konfektioniert. Auf Kunstlicht abgestimmt, "
                       "daher bei Nacht neutral und bei Tageslicht kühl-blau. Markenzeichen: rote Halos um jede Lichtquelle.",
        "traits": {"Farben": "kühl, cineastisch", "Kontrast": "mittel", "Korn": "sichtbar",
                   "Spielraum": "groß"},
        "best": ["Nacht", "Kunstlicht", "Street", "Innenräume"],
        "avoid": ["Sonne & Strand (wird blau)"],
        "tip": "Leuchtreklame, Straßenlaternen, Bars – je mehr Lichter, desto schöner die Halos.",
        "lab": {"film": "kodak_vision3_500t", "print": "kodak_portra_endura",
                "tweaks": {"film_render.halation.halation_strength": (0.30, 0.07, 0.0),
                           "film_render.halation.halation_first_sigma_um": (90.0, 90.0, 90.0)}},
        "camera": cam("standard", -1, 1, -1, "color-temp", 0.3, temp=3200),
    },
    {
        "id": "cinestill50d", "name": "CineStill 50D", "shortName": "CineStill 50D", "manufacturer": "CineStill",
        "iso": 50, "kind": CINE, "accentColor": "#E4B04A", "can": ["#f1efe8", "#e4a52f", "#1a1a1a"],
        "tagline": "Tageslicht-Kinofilm: feinstes Korn, sanfte Farben.",
        "description": "Kodak Vision3 50D ohne Lichthofschutz: extrem feines Korn, weiche, cineastische Farben und "
                       "ein großer Dynamikumfang. Sanfte rötliche Säume an hellen Kanten. Braucht viel Licht.",
        "traits": {"Farben": "sanft, natürlich, leicht warm", "Kontrast": "niedrig", "Korn": "extrem fein",
                   "Spielraum": "sehr groß"},
        "best": ["Sonne & Strand", "Landschaft", "Porträt", "Reise"],
        "avoid": ["Nacht", "Innenräume"],
        "tip": "Bei Sonne ideal. Zieht beim Scan wunderbar weiche Hauttöne.",
        "lab": {"film": "kodak_vision3_50d", "print": "kodak_portra_endura",
                "tweaks": {"film_render.halation.halation_strength": (0.22, 0.05, 0.0),
                           "film_render.halation.halation_first_sigma_um": (80.0, 80.0, 80.0)}},
        "camera": cam("portrait", -1, 0, -1, "daylight", 0.3),
    },
    {
        "id": "vision250d", "name": "Kodak Vision3 250D", "shortName": "Vision3 250D", "manufacturer": "Kodak",
        "iso": 250, "kind": CINE, "accentColor": "#C9822B", "can": ["#e8e3d8", "#c27a24", "#1a1a1a"],
        "tagline": "Echter Kino-Look bei Tageslicht – auf Kinopositiv kopiert.",
        "description": "Der Kodak-Kinofilm für Tageslicht, hier kopiert auf Kodak-2383-Kinopositiv: der Look großer "
                       "Kinoproduktionen mit satten Schwarztönen, warmen Hauttönen und gedämpften Grüns.",
        "traits": {"Farben": "cineastisch, warm-teal", "Kontrast": "mittel-hoch", "Korn": "fein",
                   "Spielraum": "sehr groß"},
        "best": ["Street", "Reise", "Porträt", "Alltag"],
        "avoid": [],
        "tip": "Gegenlicht und tiefe Sonne wirken wie ein Filmstill.",
        "lab": {"film": "kodak_vision3_250d", "print": "kodak_2383"},
        "camera": cam("deep", 0, 0, -1, "daylight", 0.0),
    },
    {
        "id": "vision200t", "name": "Kodak Vision3 200T", "shortName": "Vision3 200T", "manufacturer": "Kodak",
        "iso": 200, "kind": CINE, "accentColor": "#3F6FA8", "can": ["#e8e3d8", "#3364a0", "#1a1a1a"],
        "tagline": "Kunstlicht-Kino mit feinerem Korn als 800T.",
        "description": "Der Kodak-Kinofilm für Kunstlicht mit weniger Korn als der 500T, kopiert auf Kinopositiv. "
                       "Abends und in Innenräumen neutral und filmisch, bei Tageslicht deutlich blau.",
        "traits": {"Farben": "cineastisch, kühl bei Tag", "Kontrast": "mittel-hoch", "Korn": "fein",
                   "Spielraum": "sehr groß"},
        "best": ["Innenräume", "Kunstlicht", "Nacht", "Street"],
        "avoid": ["Sonne & Strand"],
        "tip": "Bei Lampenlicht drinnen ideal, mit Stativ oder ruhiger Hand.",
        "lab": {"film": "kodak_vision3_200t", "print": "kodak_2383"},
        "camera": cam("standard", 0, 0, -1, "color-temp", 0.0, temp=3200),
    },
    # ----- Schwarzweiß ------------------------------------------------------------------
    {
        "id": "hp5plus400", "name": "Ilford HP5 Plus 400", "shortName": "HP5 Plus", "manufacturer": "Ilford",
        "iso": 400, "kind": BW, "accentColor": "#8A8A8A", "can": ["#1a1a1a", "#ffffff", "#ffffff"],
        "tagline": "Der klassische Reportage-Schwarzweißfilm.",
        "description": "Weiche Tonwerte, schönes, gleichmäßiges Korn und riesiger Spielraum. HP5 verzeiht fast alles "
                       "und funktioniert vom Sonnenlicht bis in die Kneipe. Der Schwarzweißfilm für jeden Tag.",
        "traits": {"Tonwerte": "weich, viele Grautöne", "Kontrast": "mittel", "Korn": "sichtbar, gleichmäßig",
                   "Spielraum": "riesig"},
        "best": ["Street", "Porträt", "Alltag", "Innenräume", "Reise"],
        "avoid": [],
        "tip": "Schatten mit Zeichnung belichten. Gegenlicht und harte Schatten wirken grafisch.",
        "lab": {"bw": {"sensitivity": (0.30, 0.50, 0.20), "contrast": 1.05, "grain": 0.045, "grain_px": 0.9}},
        "camera": cam("mono", 0, 0, 1, "daylight", 0.0),
    },
    {
        "id": "trix400", "name": "Kodak Tri-X 400", "shortName": "Tri-X", "manufacturer": "Kodak",
        "iso": 400, "kind": BW, "accentColor": "#E8B923", "can": ["#f4c21c", "#1a1a1a", "#1a1a1a"],
        "tagline": "Kontrast, Biss und Korn – die Ikone der Straßenfotografie.",
        "description": "Der Film von Garry Winogrand und unzähligen Fotojournalisten: kräftiger Kontrast, tiefe Schwärzen, "
                       "markantes Korn. Bilder mit Biss und Haltung.",
        "traits": {"Tonwerte": "kräftig, tiefe Schwärzen", "Kontrast": "hoch", "Korn": "markant",
                   "Spielraum": "groß"},
        "best": ["Street", "Porträt", "Architektur", "Nacht"],
        "avoid": [],
        "tip": "Lebt von Licht und Schatten. Harte Mittagssonne wird hier zur Stärke.",
        "lab": {"bw": {"sensitivity": (0.28, 0.50, 0.22), "contrast": 1.3, "grain": 0.055, "grain_px": 1.0}},
        "camera": cam("mono", 2, 0, 1, "daylight", 0.0),
    },
    {
        "id": "fp4plus125", "name": "Ilford FP4 Plus 125", "shortName": "FP4 Plus", "manufacturer": "Ilford",
        "iso": 125, "kind": BW, "accentColor": "#5C7FA6", "can": ["#e9eef2", "#3d6a9a", "#1a1a1a"],
        "tagline": "Feinkörnig und fein abgestuft – für Ruhe und Details.",
        "description": "Klassischer Mittelempfindlicher: feines Korn, sehr feine Tonwertabstufung und klassischer Kontrast. "
                       "Für Landschaft, Architektur und Porträts, bei denen Details zählen.",
        "traits": {"Tonwerte": "fein abgestuft", "Kontrast": "mittel", "Korn": "fein",
                   "Spielraum": "groß"},
        "best": ["Landschaft", "Architektur", "Porträt", "Natur"],
        "avoid": ["Nacht"],
        "tip": "Bei gutem Licht und mit Stativ zeigt er, was er kann.",
        "lab": {"bw": {"sensitivity": (0.30, 0.50, 0.20), "contrast": 1.1, "grain": 0.028, "grain_px": 0.7}},
        "camera": cam("mono", 0, 0, 1, "daylight", 0.0),
    },
    {
        "id": "panf50", "name": "Ilford Pan F Plus 50", "shortName": "Pan F Plus", "manufacturer": "Ilford",
        "iso": 50, "kind": BW, "accentColor": "#B0466B", "can": ["#f1ece8", "#a63d63", "#1a1a1a"],
        "tagline": "Fast kornlos und brillant – Schwarzweiß für Sonnentage.",
        "description": "Extrem feinkörnig, brillanter Kontrast, sehr scharf. Pan F braucht viel Licht und eine ruhige Hand, "
                       "liefert dafür Bilder, die fast wie Mittelformat wirken.",
        "traits": {"Tonwerte": "brillant", "Kontrast": "hoch", "Korn": "kaum sichtbar",
                   "Spielraum": "klein"},
        "best": ["Landschaft", "Architektur", "Sonne & Strand", "Porträt"],
        "avoid": ["Nacht", "Innenräume", "Street (zu langsam)"],
        "tip": "Nur bei Sonne. Die RX100 kann minimal ISO 80, daher eine Spur heller.",
        "lab": {"bw": {"sensitivity": (0.32, 0.50, 0.18), "contrast": 1.25, "grain": 0.012, "grain_px": 0.6}},
        "camera": cam("mono", 1, 0, 2, "daylight", -0.3),
    },
    {
        "id": "delta3200", "name": "Ilford Delta 3200", "shortName": "Delta 3200", "manufacturer": "Ilford",
        "iso": 3200, "kind": BW, "accentColor": "#C8442E", "can": ["#1a1a1a", "#d8452f", "#ffffff"],
        "tagline": "Für die Dunkelheit – grob, rau, atmosphärisch.",
        "description": "Der empfindlichste Schwarzweißfilm von Ilford: für Konzerte, Bars und Nachtstraßen. Grobes, "
                       "sichtbares Korn und weiche Kontraste – rau, aber voller Stimmung.",
        "traits": {"Tonwerte": "weich", "Kontrast": "niedrig-mittel", "Korn": "grob",
                   "Spielraum": "groß"},
        "best": ["Nacht", "Innenräume", "Street", "Kunstlicht"],
        "avoid": ["Sonne & Strand", "Landschaft"],
        "tip": "Wo andere Filme aufgeben. Das Korn gehört zum Look.",
        "lab": {"bw": {"sensitivity": (0.30, 0.48, 0.22), "contrast": 0.95, "grain": 0.085, "grain_px": 1.4}},
        "camera": cam("mono", 0, 0, 0, "auto", 0.0),
    },
    # ----- Sonstiges -------------------------------------------------------------------
    {
        "id": "testfilm3", "name": "Testfilm (3 Bilder)", "shortName": "Testfilm", "manufacturer": "Test",
        "iso": 100, "kind": "Test", "accentColor": "#4A90D9", "can": ["#3b78c4", "#ffffff", "#ffffff"], "exposures": 3,
        "tagline": "Kurzer Film zum Ausprobieren.",
        "description": "Ein Film mit nur 3 Bildern, um Kamera und Labor schnell zu testen. Entwickelt wie Portra 400.",
        "traits": {}, "best": [], "avoid": [], "tip": "",
        "lab": {"film": "kodak_portra_400", "print": "kodak_portra_endura"},
        "camera": cam("standard", 0, 0, 0, "auto", 0.0),
    },
]

# Lichtsituationen: wie gut passt der Film? 2 = ideal, 1 = geht gut, 0 = eher nicht.
# Abgeleitet aus Empfindlichkeit, Kontrast, Belichtungsspielraum und Farbabstimmung
# (Tageslicht/Kunstlicht) der Filme.
LIGHTS = ["Sonnig", "Bewölkt", "Neblig & diesig", "Gegenlicht", "Goldene Stunde",
          "Dämmerung", "Nacht", "Innen & Kunstlicht", "Schnee & Strand"]
_LIGHT = {
    #               Sonne Wolken Nebel Gegenl. Gold. Dämm. Nacht Innen Schnee
    "portra160":     (2, 2, 1, 2, 2, 0, 0, 0, 2),
    "portra400":     (2, 2, 2, 2, 2, 1, 0, 1, 2),
    "portra800":     (1, 2, 2, 2, 2, 2, 1, 2, 1),
    "ektar100":      (2, 1, 0, 1, 2, 0, 0, 0, 2),
    "gold200":       (2, 1, 0, 1, 2, 0, 0, 0, 2),
    "ultramax400":   (2, 2, 1, 1, 2, 1, 0, 1, 2),
    "fujic200":      (2, 1, 0, 1, 1, 0, 0, 0, 1),
    "superia400":    (2, 2, 1, 1, 1, 2, 2, 1, 1),
    "pro400h":       (2, 2, 2, 2, 1, 1, 0, 0, 2),
    "ektachrome100": (2, 1, 0, 0, 1, 0, 0, 0, 1),
    "kodachrome64":  (2, 0, 0, 1, 2, 0, 0, 0, 1),
    "provia100":     (2, 1, 1, 0, 2, 0, 0, 0, 1),
    "velvia100":     (1, 2, 2, 0, 2, 1, 0, 0, 0),
    "cinestill800t": (0, 1, 1, 1, 1, 2, 2, 2, 0),
    "cinestill50d":  (2, 1, 1, 2, 2, 0, 0, 0, 2),
    "vision250d":    (2, 2, 1, 2, 2, 1, 0, 0, 2),
    "vision200t":    (0, 1, 1, 1, 1, 2, 2, 2, 0),
    "hp5plus400":    (2, 2, 2, 2, 2, 2, 1, 2, 2),
    "trix400":       (2, 1, 1, 2, 2, 1, 1, 1, 2),
    "fp4plus125":    (2, 2, 1, 1, 2, 0, 0, 0, 2),
    "panf50":        (2, 1, 0, 1, 1, 0, 0, 0, 2),
    "delta3200":     (0, 1, 1, 1, 1, 2, 2, 2, 0),
}
for _f in FILMS:
    _f["light"] = dict(zip(LIGHTS, _LIGHT.get(_f["id"], (0,) * len(LIGHTS))))

BY_ID = {f["id"]: f for f in FILMS}
KINDS = [COLOR, SLIDE, CINE, BW]


def all_films() -> list[dict]:
    """Eingebaute Filme plus eigene Filme (eigen/eigene_filme.py, jedes Mal frisch gelesen)."""
    from .eigen import eigene_filme
    return FILMS + eigene_filme.catalog_entries(BY_ID)


def find(film_id: str) -> dict | None:
    if film_id in BY_ID:
        return BY_ID[film_id]
    return next((f for f in all_films() if f["id"] == film_id), None)


def camera_recipe(f: dict) -> dict:
    """Rezept im Format von FILMCAM/REZEPTE.TXT (siehe docs/RECIPES.md)."""
    return {
        "id": f["id"], "name": f["name"], "shortName": f["shortName"], "manufacturer": f["manufacturer"],
        "iso": f["iso"], "exposures": f.get("exposures", 36), "accentColor": f["accentColor"],
        "description": f["tagline"], "rationale": f.get("tip") or f["tagline"], "camera": f["camera"],
    }


def public(f: dict) -> dict:
    """Für die Oberfläche (ohne Laborinterna)."""
    lab = f["lab"]
    if lab.get("eigen"):
        base = BY_ID.get(lab.get("basis")) or find(lab.get("basis")) or {}
        how = f"Eigener Film auf Basis von {base.get('name', lab.get('basis'))}, entwickelt mit der eigenen Simulation."
    elif "bw" in lab:
        how = "Eigene Schwarzweiß-Entwicklung mit der Kennlinie und dem Korn dieses Films."
    elif lab.get("positive"):
        how = f"spektrafilm-Profil des Diafilms, direkt gescannt (kein Abzug, kein Belichtungsausgleich)."
    else:
        paper = {"kodak_portra_endura": "Kodak Portra Endura", "kodak_ultra_endura": "Kodak Ultra Endura",
                 "kodak_supra_endura": "Kodak Supra Endura", "fujifilm_crystal_archive_typeii": "Fuji Crystal Archive",
                 "kodak_2383": "Kodak 2383 Kinopositiv"}.get(lab.get("print"), lab.get("print"))
        how = f"spektrafilm-Profil des Negativs, vergrößert auf {paper}."
    keys = ("id", "name", "shortName", "manufacturer", "iso", "kind", "accentColor", "can", "tagline",
            "description", "traits", "best", "avoid", "tip", "light")
    d = {k: f.get(k) for k in keys}
    d["exposures"] = f.get("exposures", 36)
    d["lab"] = how
    d["custom"] = bool(f.get("custom"))
    return d
