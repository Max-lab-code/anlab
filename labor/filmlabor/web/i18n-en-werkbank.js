"use strict";
// Englische Texte der Labor-Werkbank (werkbank.js und werkbank.py), siehe i18n.js.
// Schlüssel = deutscher Text, wie er im Fenster steht; Erklärungen absatzweise (ein Absatz je Zeile).
// „#“ steht für eine Zahl.

(() => {
const T = (s) => I18N.t(s);
const SIGNED = "([+−±]?[\\d.,]+)";
I18N.add({
  // ----- Kopf, Laden, Bildwahl -----
  "Labor-Werkbank wird vorbereitet": "Preparing the lab workbench",
  "Filme und Papiere werden geladen …": "Loading films and papers …",
  "Die Werkbank konnte nicht geladen werden.": "The workbench could not be loaded.",
  "Bild wählen": "Choose a frame",
  "Das Bild konnte nicht entwickelt werden.": "The frame could not be developed.",
  "Die Werkbank konnte nicht rechnen.": "The workbench could not compute the frame.",
  "Das Labor entwickelt das Bild": "The lab is developing the frame",
  "Beim ersten Bild eines Films werden Tabellen vorbereitet; das kann bis zu einer Minute dauern. Danach geht jede Änderung in wenigen Sekunden.":
    "For the first frame of a film the lab prepares lookup tables; this can take up to a minute. After that, every change takes a few seconds.",
  "Nach der ersten Rechnung stehen hier die Station, ihre Messwerte und die Kurven des Films.":
    "After the first run, this shows the station, its readings and the film's curves.",
  "Die Werkbank rechnet eine verkleinerte Fassung; das fertige Bild im Filmarchiv ändert sich dadurch nicht.":
    "The workbench works on a smaller copy; the finished print in your archive does not change.",
  "Fahren Sie über das ⓘ für die Erklärung dieser Station.": "Hover over the ⓘ for an explanation of this station.",
  "Maus über das Diagramm: Werte ablesen": "Hover over the chart to read values",
  "Vergleich": "Compare",
  "Einpassen": "Fit",
  "dann spektrafilm": "then spektrafilm",
  "Bild nicht mehr vorhanden, bitte neu rechnen.": "Image no longer available, please run again.",
  "Diesen Film gibt es in der eigenen Simulation nicht.": "This film does not exist in the datasheet simulation.",
  "Diesen Film gibt es nur in der eigenen Simulation.": "This film only exists in the datasheet simulation.",
  "eigene Simulation": "datasheet simulation",
  "Eigene Simulation ✓ # s": "Datasheet simulation ✓ # s",

  "Zurück zum Labor (Esc)": "Back to the lab (Esc)",
  "Rechengröße": "Working size",
  "Zurück auf den Wert des Films (auch Doppelklick auf den Regler)": "Back to the film's value (or double-click the slider)",
  "von Andrea Volpato, CC BY-SA 4.0": "by Andrea Volpato, CC BY-SA 4.0",
  "Film aus dem Archiv": "Film from your archive",
  "Bild anklicken, um es in die Werkbank zu legen. Nur Bilder mit Negativ (RAW).": "Click a frame to put it on the workbench. Only frames with a negative (RAW).",
  "Zu diesem Film gibt es keine Negative (RAWs).": "This roll has no negatives (RAWs).",
  "Noch keine Filme": "No rolls yet",
  "Entwickle zuerst einen Film oder importiere RAWs.": "Develop a roll or import RAWs first.",

  // ----- Stationen -----
  "Aufnahme": "Capture",
  "Entwicklung": "Development",
  "Vergrößerer": "Enlarger",
  "Abzug": "Print",
  "Scan": "Scan",
  "Dia": "Slide",
  "Belichtung: das latente Bild": "Exposure: the latent image",
  "Entwicklung: die Farbstoffe": "Development: the dyes",
  "Negativ auf dem Leuchttisch": "Negative on the light table",
  "Dia auf dem Leuchttisch": "Slide on the light table",
  "Projektion auf dem Grundbrett": "Projection on the baseboard",
  "Abzug unter Normlicht": "Print under standard light",
  "Ein Dia wird nicht vergrößert: Es ist schon das fertige Bild und wird direkt gescannt.":
    "A slide is not enlarged: it already is the finished picture and is scanned directly.",

  // Erklärungen der Stationen (Hinweise)
  "Das Licht der Szene, wie es durchs Objektiv auf den Film fällt, noch ganz ohne Film. Gerechnet aus dem RAW Ihrer Kamera.":
    "The light of the scene as it falls through the lens onto the film, before any film is involved. Computed from your camera's RAW.",
  "Das Labor nimmt schon hier einen Teil eines Farbstichs heraus (Farbausgleich wie im Minilab). Helle Stellen sind abgeschnitten; der Film geht mit ihnen viel weicher um.":
    "The lab already removes part of any color cast here (color balancing as in a minilab). Bright areas are clipped; the film handles them much more gently.",
  "Im Film liegen drei Schichten mit Silberhalogenid-Kristallen übereinander: oben blauempfindlich, darunter ein Gelbfilter, dann grün- und rotempfindlich. Licht verändert die Kristalle, zu sehen ist noch nichts.":
    "The film has three layers of silver halide crystals on top of each other: blue-sensitive on top, then a yellow filter, then green- and red-sensitive. Light changes the crystals, but nothing is visible yet.",
  "Hell = viel Licht. Rote Dinge sind nur in der Rotschicht hell, blaue nur in der Blauschicht. So zerlegt der Film die Farben.":
    "Bright = lots of light. Red things are bright only in the red layer, blue things only in the blue layer. That is how the film separates colors.",
  "Licht, das an der Rückseite des Films zurückgeworfen wird, belichtet die Rotschicht ein zweites Mal: der Lichthof um helle Lampen.":
    "Light reflected from the back of the film exposes the red layer a second time: the halation around bright lamps.",
  "Der Farbentwickler macht aus belichteten Kristallen metallisches Silber. Der verbrauchte Entwickler verbindet sich mit Farbkupplern zu Farbstoff: Gelb in der Blauschicht, Purpur in der Grünschicht, Blaugrün in der Rotschicht.":
    "The color developer turns exposed crystals into metallic silver. The used-up developer combines with color couplers to form dye: yellow in the blue layer, magenta in the green layer, cyan in the red layer.",
  "DIR-Kuppler geben dabei Hemmstoffe ab, die die Nachbarschichten bremsen. Das trennt die Farben und betont Kanten.":
    "DIR couplers release inhibitors that hold back the neighboring layers. This separates the colors and emphasizes edges.",
  "Zum Schluss wird das Silber gebleicht und herausgelöst; es bleiben nur die Farbstoffwolken. Ihre Körnigkeit ist das Filmkorn.":
    "Finally the silver is bleached and washed out; only the dye clouds remain. Their graininess is the film grain.",
  "Das fertige Negativ: hell und dunkel vertauscht, jede Farbe in ihrer Gegenfarbe.":
    "The finished negative: light and dark reversed, every color in its complementary color.",
  "Die orange Grundfärbung ist die Farbmaske: farbige Kuppler, die die unerwünschten Nebenfarben der Farbstoffe ausgleichen. Ohne sie wären die Farben im Abzug schmutzig. Beim Abzug wird sie mit dem Filterkopf herausgefiltert.":
    "The orange base is the color mask: colored couplers that compensate for the unwanted side absorptions of the dyes. Without it the colors in the print would be muddy. When printing, the filter head filters it out.",
  "Diafilm wird umkehrentwickelt: Zuerst entsteht ein Schwarzweiß-Negativ, dann wird der Rest belichtet und farbig entwickelt. Wo viel Licht war, bleibt wenig Farbstoff. Das Dia ist direkt das fertige Bild, ohne Abzug.":
    "Slide film is reversal processed: first a black-and-white negative forms, then the rest is exposed and developed in color. Where there was a lot of light, little dye remains. The slide is the finished picture, no print needed.",
  "Eine Halogenlampe leuchtet durch den Filterkopf (Gelb, Purpur, Blaugrün) und das Negativ auf das Fotopapier.":
    "A halogen lamp shines through the filter head (yellow, magenta, cyan) and the negative onto the photo paper.",
  "Mit den Filtern stellt man die Farbe ein, mit der Belichtungszeit die Helligkeit. Faustregel: Hat der Abzug einen Farbstich, gibt man mehr Filter in genau dieser Farbe.":
    "The filters set the color, the exposure time sets the brightness. Rule of thumb: if the print has a color cast, add more filter of exactly that color.",
  "Das Bild zeigt, wie das projizierte Licht auf dem Grundbrett aussieht.":
    "The image shows what the projected light looks like on the baseboard.",
  "Das Fotopapier hat wieder drei Schichten und bildet aus dem Negativ ein Positiv. Es ist viel kontrastreicher als der Film: Das flache Negativ wird so zu einem kräftigen Bild.":
    "The photo paper again has three layers and turns the negative into a positive. It has much more contrast than the film: this turns the flat negative into a punchy picture.",
  "Angesehen unter Normlicht (D50) und bezogen auf ein perfekt weißes Blatt; das Papierweiß wirkt deshalb leicht grau.":
    "Viewed under standard light (D50) and relative to a perfectly white sheet; that is why the paper white looks slightly gray.",
  "Der Abzug wird gescannt wie im Labor: Papierweiß wird zum hellen Weiß der Datei, dazu Schärfung und Korn. Das ist das fertige Bild.":
    "The print is scanned as in a lab: paper white becomes the bright white of the file, plus sharpening and grain. This is the finished picture.",

  // Texte der Stationen vom Server (werkbank.py)
  "Das Licht der Szene, wie es durch das Objektiv auf den Film fällt (aus dem RAW, mit dem Farbausgleich des Labors). Noch ganz ohne Film: Helle Stellen sind hier einfach abgeschnitten.":
    "The light of the scene as it falls through the lens onto the film (from the RAW, with the lab's color balancing). No film yet: bright areas are simply clipped here.",
  "Das Licht der Szene, wie es durch das Objektiv auf den Film fällt (aus dem RAW, mit dem Farbausgleich des Labors). Gerechnet mit spektrafilm.":
    "The light of the scene as it falls through the lens onto the film (from the RAW, with the lab's color balancing). Computed with spektrafilm.",
  "Das latente Bild: In jeder der drei Schichten hat das Licht Silberkörner verändert, sichtbar ist noch nichts. Hell = viel Licht. Die Schichten sehen verschiedene Farben: die oberste Blau, die mittlere Grün, die unterste Rot. Rote Dinge sind deshalb nur in der Rotschicht hell. Auch der Lichthof entsteht hier: Licht, das an der Filmrückseite zurückgeworfen wird.":
    "The latent image: in each of the three layers light has changed silver grains, but nothing is visible yet. Bright = lots of light. The layers see different colors: the top one blue, the middle one green, the bottom one red. So red things are bright only in the red layer. Halation also forms here: light reflected from the back of the film.",
  "Das latente Bild in den drei Schichten (blau-, grün-, rotempfindlich), noch unsichtbar. Hell = viel Licht. Der Lichthof um helle Lichter kommt (wie im Labor) vom Labor-Code.":
    "The latent image in the three layers (blue-, green-, red-sensitive), still invisible. Bright = lots of light. The halation around bright lights comes (as in the lab) from the lab's own code.",
  "Der Farbentwickler bildet dort Farbstoff, wo Silber entsteht: in der Blauschicht Gelb, in der Grünschicht Purpur, in der Rotschicht Blaugrün. Ein Hemmstoff (DIR-Kuppler) bremst dabei die Nachbarschichten: Das trennt die Farben und betont Kanten.":
    "The color developer forms dye wherever silver forms: yellow in the blue layer, magenta in the green layer, cyan in the red layer. An inhibitor (DIR coupler) holds back the neighboring layers: this separates the colors and emphasizes edges.",
  "Der Farbentwickler bildet Gelb, Purpur und Blaugrün. spektrafilm rechnet dabei die DIR-Kuppler (Hemmung zwischen den Schichten). Das Korn kommt, wie im Labor, erst im Scan dazu (Station 7).":
    "The color developer forms yellow, magenta and cyan. spektrafilm computes the DIR couplers (inhibition between layers). As in the lab, grain is added only in the scan (station 7).",
  "Das Korn kommt von den einzelnen Farbstoffwolken.": "The grain comes from the individual dye clouds.",
  "Das Korn wird, wie im Labor, erst im Scan sichtbar gemacht (Station 7).": "As in the lab, grain only becomes visible in the scan (station 7).",
  "Umkehrentwicklung: Zuerst wird das Silberbild entwickelt, dann der Rest belichtet und farbig entwickelt. Wo viel Licht war, bleibt wenig Farbstoff: Das Dia ist gleich ein Positiv.":
    "Reversal processing: first the silver image is developed, then the rest is exposed and developed in color. Where there was a lot of light, little dye remains: the slide is a positive right away.",
  "Umkehrentwicklung: Wo viel Licht war, bleibt wenig Farbstoff.": "Reversal processing: where there was a lot of light, little dye remains.",
  "Das fertige Negativ auf dem Leuchttisch: hell und dunkel vertauscht, Farben in ihren Gegenfarben. Die orange Grundfärbung ist die Farbmaske: Sie gleicht die Nebenfarben der Farbstoffe aus und wird beim Abzug weggefiltert.":
    "The finished negative on the light table: light and dark reversed, colors in their complementary colors. The orange base is the color mask: it compensates for the dyes' side absorptions and is filtered out when printing.",
  "Das fertige Negativ auf dem Leuchttisch, mit oranger Maske (Farbstoffe und Grundfärbung aus dem spektrafilm-Profil).":
    "The finished negative on the light table, with orange mask (dyes and base from the spektrafilm profile).",
  "Das fertige Dia auf dem Leuchttisch: hell, wo viel Licht war, in natürlichen Farben.":
    "The finished slide on the light table: bright where there was a lot of light, in natural colors.",
  "Das fertige Dia auf dem Leuchttisch.": "The finished slide on the light table.",
  "Die Lampe (Halogen, 3200 K) leuchtet durch den Filterkopf und das Negativ auf das Fotopapier. So sieht das projizierte Bild auf dem Grundbrett aus. Mit den Filtern stellt man die Farbe ein (mehr Gelb = Abzug weniger gelb, mehr Purpur = weniger purpur), mit der Belichtungszeit die Helligkeit (länger = dunkler).":
    "The lamp (halogen, 3200 K) shines through the filter head and the negative onto the photo paper. This is what the projected image looks like on the baseboard. The filters set the color (more yellow = print less yellow, more magenta = less magenta), the exposure time sets the brightness (longer = darker).",
  "Die Lampe leuchtet durch Filterkopf und Negativ auf das Fotopapier. Gezeigt ist, wie viel Licht jede Schicht des Papiers bekommt (hell = viel Licht = später dunkel). Mehr Gelbfilter = Abzug weniger gelb, mehr Purpurfilter = weniger purpur.":
    "The lamp shines through the filter head and negative onto the photo paper. Shown is how much light each layer of the paper receives (bright = lots of light = dark later). More yellow filter = print less yellow, more magenta filter = less magenta.",
  "Das Fotopapier bildet aus dem Negativ wieder Gelb, Purpur und Blaugrün: ein Positiv. Hier unter Normlicht, bezogen auf ein perfekt weißes Blatt.":
    "The photo paper forms yellow, magenta and cyan again from the negative: a positive. Shown under standard light, relative to a perfectly white sheet.",
  "Das Fotopapier hat dieselben drei Schichten wie der Film und bildet wieder Gelb, Purpur und Blaugrün, diesmal aus dem Negativ: Aus dem Negativ wird ein Positiv. Hier unter Normlicht, bezogen auf ein perfekt weißes Blatt; Papierweiß ist deshalb leicht grau.":
    "The photo paper has the same three layers as the film and again forms yellow, magenta and cyan, this time from the negative: the negative becomes a positive. Shown under standard light, relative to a perfectly white sheet; that is why paper white is slightly gray.",
  "Der Abzug, gescannt wie im Labor: Papierweiß wird zum hellen Weiß des Scans, dazu eine leichte Schärfung. Das ist das fertige Bild.":
    "The print, scanned as in a lab: paper white becomes the bright white of the scan, plus light sharpening. This is the finished picture.",
  "Der Abzug, gescannt mit spektrafilm. Das ist das fertige Bild.": "The print, scanned with spektrafilm. This is the finished picture.",
  "Das Dia, gescannt: klarer Film = Weiß des Scans, leicht geschärft.": "The slide, scanned: clear film = white of the scan, lightly sharpened.",
  "Das Dia, gescannt mit spektrafilm.": "The slide, scanned with spektrafilm.",

  // ----- Kurven -----
  "Kurven": "Curves",
  "Film": "Film",
  "Papier": "Paper",
  "Gesamt": "Overall",
  "Empfindl.": "Sensitivity",
  "Farbstoffe": "Dyes",
  "Kennlinie des Films": "Characteristic curve of the film",
  "Kennlinie des Fotopapiers": "Characteristic curve of the paper",
  "Gesamtkurve": "Overall curve",
  "Spektrale Empfindlichkeit": "Spectral sensitivity",
  "Wie dicht jede Schicht bei welcher Belichtung wird (Dichte: 1 = ein Zehntel des Lichts kommt durch, 2 = ein Hundertstel).":
    "How dense each layer becomes at which exposure (density: 1 = one tenth of the light gets through, 2 = one hundredth).",
  "Links die Schatten, rechts die Lichter. Der flache Anfang heißt Fuß, der gerade Teil bestimmt den Kontrast (Gradation), oben folgt die Schulter.":
    "Shadows on the left, highlights on the right. The flat start is called the toe, the straight part sets the contrast (gradient), the shoulder follows at the top.",
  "Die Schichten liegen beim Negativ übereinander, weil die orange Maske sie verschieden dicht macht.":
    "In a negative the layers sit at different heights because the orange mask makes them differently dense.",
  "Regler „Entwicklung“ macht die Kurve steiler oder flacher, „Belichtung“ schiebt die Szene auf der Kurve nach links oder rechts.":
    "The “Development” slider makes the curve steeper or flatter, “Exposure” moves the scene left or right along the curve.",
  "Wie dunkel das Papier bei welcher Belichtung wird. Papier ist viel steiler als Film.":
    "How dark the paper becomes at which exposure. Paper is much steeper than film.",
  "Die Punkte zeigen, wo die Graustufen der Szene von −6 bis +4 Blenden landen: Dunkle Szenenteile machen das Negativ dünn, das Papier bekommt viel Licht und wird dunkel.":
    "The dots show where the scene's gray steps from −6 to +4 stops land: dark parts of the scene make the negative thin, so the paper gets a lot of light and turns dark.",
  "Längere Belichtungszeit schiebt alle Punkte nach rechts (dunkler), ein Farbfilter nur die Punkte einer Farbe. Landen Punkte im flachen Teil, gehen dort Details verloren. Hohle Punkte: Vorgabe.":
    "A longer exposure time moves all dots to the right (darker), a color filter only the dots of one color. Where dots land on a flat part, detail is lost. Hollow dots: default.",
  "Die ganze Kette in einer Kurve: Graustufe der Szene → Helligkeit im fertigen Scan, je Farbkanal.":
    "The whole chain in one curve: gray level of the scene → brightness in the finished scan, per color channel.",
  "Flach links = tiefe, ruhige Schatten; flach rechts = sanft auslaufende Lichter; steil in der Mitte = viel Kontrast. Laufen die drei Kanäle auseinander, hat das Bild dort einen Farbstich, z. B. kühle Schatten oder warme Lichter.":
    "Flat on the left = deep, calm shadows; flat on the right = gently rolling highlights; steep in the middle = lots of contrast. Where the three channels drift apart, the picture has a color cast, e.g. cool shadows or warm highlights.",
  "Für welches Licht jede Schicht empfindlich ist, über die Wellenlänge (Farbe des Lichts).":
    "Which light each layer is sensitive to, across the wavelength (color of the light).",
  "Wo sich die Kurven überlappen, sieht der Film eine Farbe in zwei Schichten; das bestimmt, wie rein er Farbtöne trennt. Kunstlichtfilme sind auf 3200 K abgestimmt, Tageslichtfilme auf etwa 5500 K.":
    "Where the curves overlap, the film sees a color in two layers; this decides how cleanly it separates hues. Tungsten films are balanced for 3200 K, daylight films for about 5500 K.",
  "Welches Licht die drei Farbstoffe schlucken: Gelb schluckt Blau, Purpur Grün, Blaugrün Rot.":
    "Which light the three dyes absorb: yellow absorbs blue, magenta green, cyan red.",
  "Kein Farbstoff ist perfekt: Purpur schluckt auch etwas Blau, Blaugrün etwas Grün und Blau. Beim Negativ gleicht die orange Maske das aus.":
    "No dye is perfect: magenta also absorbs some blue, cyan some green and blue. In a negative the orange mask compensates for this.",
  "Belichtung der Szene (Blenden, 0 = Mittelgrau)": "Scene exposure (stops, 0 = mid-gray)",
  "Belichtung der Szene (Blenden um Mittelgrau)": "Scene exposure (stops around mid-gray)",
  "Helligkeit im Scan": "Brightness in the scan",
  "Wellenlänge (nm)": "Wavelength (nm)",
  "Dichte": "Density",
  "Dichte (relativ)": "Density (relative)",
  "Dichte (Densitometer)": "Density (densitometer)",
  "Dichte des Abzugs": "Print density",
  "Farbstoffdichte (spektrafilm)": "Dye density (spektrafilm)",
  "Mittelgrau": "Mid-gray",
  "Vorgabe": "Default",
  "Rotkanal": "Red channel",
  "Grünkanal": "Green channel",
  "Blaukanal": "Blue channel",
  "Blauschicht": "Blue layer",
  "Grünschicht": "Green layer",
  "Rotschicht": "Red layer",
  "Blauempfindliche Schicht": "Blue-sensitive layer",
  "Grünempfindliche Schicht": "Green-sensitive layer",
  "Rotempfindliche Schicht": "Red-sensitive layer",
  "Blauempfindliche Papierschicht": "Blue-sensitive paper layer",
  "Grünempfindliche Papierschicht": "Green-sensitive paper layer",
  "Rotempfindliche Papierschicht": "Red-sensitive paper layer",
  "Gelb (aus der Blauschicht)": "Yellow (from the blue layer)",
  "Purpur (aus der Grünschicht)": "Magenta (from the green layer)",
  "Blaugrün (aus der Rotschicht)": "Cyan (from the red layer)",
  "Gelb": "Yellow",
  "Purpur": "Magenta",
  "Blaugrün": "Cyan",
  "Maske": "Mask",
  "Maske (Form)": "Mask (shape)",
  "Filterkopf": "Filter head",

  // ----- Messwerte der Station -----
  "Belichtung gegenüber dem Belichtungsmesser": "Exposure relative to the light meter",
  "Lichtart des Films": "Film balanced for",
  "Tageslicht": "Daylight",
  "Kunstlicht 3200 K": "Tungsten 3200 K",
  "Empfindlichkeit": "Sensitivity",
  "# × Gradation": "# × gradient",
  "Farbtrennung (DIR)": "Color separation (DIR)",
  "# × (Print Grain Index #)": "# × (Print Grain Index #)",
  "# × der Stärke des Films": "# × the film's strength",
  "Dichte Mittelgrau (Blau/Grün/Rot)": "Mid-gray density (blue/green/red)",
  "Dichte der Maske": "Mask density",
  "Filterkopf gesamt": "Filter head total",
  "davon Ihre Korrektur": "of which your correction",
  "# × der Normzeit": "# × the standard time",
  "Dichte Weiß #, tiefstes Schwarz #": "White density #, deepest black #",
  "Korn: aus": "Grain: off",
  "(ohne Ausgleich der Aufnahmebelichtung)": "(without compensating the exposure)",
  "(Push)": "(push)",
  "(Pull)": "(pull)",
  "Fuji Crystal Archive Typ II": "Fuji Crystal Archive Type II",
  "Kodak Vision 2383 (Kinopositiv)": "Kodak Vision 2383 (cinema print film)",

  // ----- Regler -----
  "Belichtungszeit": "Exposure time",
  "Lichthof": "Halation",
  "Farbtrennung": "Color separation",
  "Korn": "Grain",
  "Gelbfilter": "Yellow filter",
  "Purpurfilter": "Magenta filter",
  "Blaugrünfilter": "Cyan filter",
  "Fotopapier": "Photo paper",
  "Labor gleicht Fehlbelichtung aus": "Lab compensates for exposure errors",
  "weniger Licht": "less light",
  "mehr Licht": "more light",
  "keiner": "none",
  "stark": "strong",
  "Pull · weicher": "Pull · softer",
  "Push · härter": "Push · harder",
  "blass": "pale",
  "kräftig": "vivid",
  "aus": "off",
  "grob": "coarse",
  "gelber": "more yellow",
  "blauer": "more blue",
  "purpurner": "more magenta",
  "grüner": "greener",
  "blaugrüner": "more cyan",
  "röter": "redder",
  "dunkler": "darker",
  "heller": "lighter",
  "Normzeit": "Standard time",
  "+# Bl.": "+# stops",
  "−# Bl.": "−# stops",
  "±# Bl.": "±# stops",
  "+# Blenden": "+# stops",
  "−# Blenden": "−# stops",
  "±# Blenden": "±# stops",
  "# Blenden": "# stops",
  "Wie viel Licht der Film bei der Aufnahme bekommt, gegenüber dem Belichtungsmesser. +1 Blende = doppelt so viel Licht.":
    "How much light the film gets when you take the picture, relative to the light meter. +1 stop = twice as much light.",
  "Negativfilm verträgt Überbelichtung gut (dichteres Negativ, feineres Korn, Zeichnung in den Schatten), Unterbelichtung schlecht (dünnes Negativ, graue Schatten). Im Diagramm „Film“ wandert die Szene auf der Kennlinie.":
    "Negative film handles overexposure well (denser negative, finer grain, detail in the shadows) and underexposure badly (thin negative, gray shadows). In the “Film” chart the scene moves along the curve.",
  "Helles Licht geht durch den Film, wird an der Rückseite reflektiert und belichtet die Rotschicht ein zweites Mal: rote Säume um Lampen. Normale Filme haben dagegen eine Schutzschicht; CineStill nicht, daher sein typischer roter Schein.":
    "Bright light passes through the film, is reflected at the back and exposes the red layer a second time: red fringes around lamps. Normal films have an anti-halation layer against this; CineStill does not, hence its typical red glow.",
  "Entwicklungszeit. Länger entwickeln (Push) macht das Negativ dichter und kontrastreicher; üblich, wenn ein Film bewusst unterbelichtet wurde. Kürzer (Pull) macht es weicher.":
    "Development time. Developing longer (push) makes the negative denser and more contrasty; common when a film was deliberately underexposed. Shorter (pull) makes it softer.",
  "Im Diagramm „Film“ wird die Kennlinie steiler oder flacher.": "In the “Film” chart the curve gets steeper or flatter.",
  "Stärke der DIR-Kuppler (Development Inhibitor Release). Wo eine Schicht viel Farbstoff bildet, bremsen sie die anderen Schichten: Farben werden reiner und kräftiger, Kanten etwas betont. 0 = keine Hemmung, die Farben vermischen sich und werden blass.":
    "Strength of the DIR couplers (Development Inhibitor Release). Where one layer forms a lot of dye, they hold back the other layers: colors become purer and stronger, edges slightly emphasized. 0 = no inhibition, colors mix and turn pale.",
  "Körnigkeit. Der Farbstoff bildet sich in Wolken um einzelne Silberkörner; empfindliche Filme haben größere Körner. Sichtbar als feines, lebendiges Rauschen, am stärksten in den Mitteltönen. Gut zu sehen mit 2000 px und Zoom 100 %.":
    "Graininess. Dye forms in clouds around individual silver grains; faster films have larger grains. Visible as fine, lively noise, strongest in the midtones. Best seen at 2000 px and 100 % zoom.",
  "Gelbfilter im Filterkopf nimmt blaues Licht weg. Weniger Blau auf dem Papier bedeutet weniger Gelb im Abzug: Mehr Gelbfilter macht den Abzug blauer.":
    "The yellow filter in the filter head removes blue light. Less blue on the paper means less yellow in the print: more yellow filter makes the print bluer.",
  "CC = Farbkorrektur-Einheit, 10 CC entsprechen 0,1 Dichte. 5 CC sind ein deutlich sichtbarer Schritt.":
    "CC = color correction unit; 10 CC equal 0.1 density. 5 CC is a clearly visible step.",
  "Purpurfilter nimmt grünes Licht weg: weniger Purpur im Abzug, er wird grüner. Hat der Abzug einen Purpurstich, gibt man mehr Purpurfilter.":
    "The magenta filter removes green light: less magenta in the print, so it turns greener. If the print has a magenta cast, add more magenta filter.",
  "Blaugrünfilter nimmt rotes Licht weg: weniger Blaugrün, der Abzug wird röter. In echten Laboren wird er selten benutzt; man nimmt stattdessen weniger Gelb und Purpur.":
    "The cyan filter removes red light: less cyan, so the print turns redder. Real labs rarely use it; they use less yellow and magenta instead.",
  "Belichtungszeit des Abzugs, in Blenden. Kürzer belichten = weniger Licht aufs Papier = heller. Beim Negativ-Positiv-Verfahren ist das umgekehrt zur Aufnahme! +1 Blende heller = halbe Zeit.":
    "Exposure time of the print, in stops. Shorter exposure = less light on the paper = lighter. In negative-positive printing this is the opposite of taking the picture! +1 stop lighter = half the time.",
  "Fotopapier. Jedes hat eigene Kennlinie und Farbstoffe:": "Photo paper. Each has its own curve and dyes:",
  "• Portra Endura: weich, für Haut": "• Portra Endura: soft, for skin",
  "• Supra Endura: neutral, Minilab": "• Supra Endura: neutral, minilab",
  "• Ultra Endura: kräftige Farben": "• Ultra Endura: vivid colors",
  "• Endura Premier: Allrounder": "• Endura Premier: all-rounder",
  "• Fuji Crystal Archive: zu Fuji-Filmen": "• Fuji Crystal Archive: for Fuji films",
  "• Kodak 2383: Kinokopie für die Projektion, sehr kontrastreich": "• Kodak 2383: cinema print for projection, very contrasty",
  "Labore messen jedes Negativ und gleichen eine Fehlbelichtung bei der Abzugsbelichtung aus. Ausgeschaltet sieht man, wie das Negativ ohne diesen Ausgleich abgezogen aussehen würde.":
    "Labs measure every negative and compensate for exposure errors when printing. Switched off, you see how the negative would print without this compensation.",

  // ----- Bedienung (Hinweise) -----
  "Welche Simulation rechnet. Eigene: nach den Datenblättern der Hersteller, alles nachvollziehbar. spektrafilm: das Modell, mit dem das Labor sonst entwickelt (Farben von spektrafilm, Korn und Schärfe vom Labor). Vergleich: beide nebeneinander mit denselben Reglern.":
    "Which simulation computes the image. Datasheet: built from the manufacturers' data sheets, every step traceable. spektrafilm: the model the lab normally develops with (colors from spektrafilm, grain and sharpness from the lab). Compare: both side by side with the same sliders.",
  "Der Film, mit dem das Bild aufgenommen „wird“. Jeder Film hat eigene Kennlinien, Empfindlichkeiten und Farbstoffe aus seinem Datenblatt. Das RAW bleibt dasselbe.":
    "The film the picture is “taken” on. Each film has its own curves, sensitivities and dyes from its data sheet. The RAW stays the same.",
  "Rechengröße (lange Bildseite). 1000 px ist am schnellsten; größere Stufen bis zur vollen Auflösung zeigen beim Zoomen mehr Details wie Korn, dauern aber länger. Regler des Vergrößerers und des Papiers sind auch groß schnell.":
    "Working size (long side). 1000 px is fastest; larger sizes up to full resolution show more detail such as grain when zoomed, but take longer. Enlarger and paper sliders stay quick even at large sizes.",
  "Voll": "Full",
  "Alle Regler zurück auf die Werte des Films.": "Reset all sliders to the film's values.",
  "Rechte Spalte mit Station, Kurven und Reglern ein- oder ausblenden (Taste R).": "Show or hide the right column with station, curves and sliders (key R).",
  "Ein anderes Bild aus dem Filmarchiv in die Werkbank legen.": "Put another frame from your archive on the workbench.",
  "Mausrad zoomt an der Stelle der Maus, Ziehen verschiebt, Doppelklick wechselt zwischen ganzem Bild und 100 %. Der Zoom gilt für alle Bilder der Station zugleich.":
    "The scroll wheel zooms where the mouse is, dragging pans, double-click switches between the whole frame and 100 %. The zoom applies to all images of the station at once.",
  "Schieber: Ziehen bewegt die Trennlinie (links Eigene, rechts spektrafilm). Shift + Ziehen verschiebt den Ausschnitt.":
    "Slider: dragging moves the dividing line (left datasheet, right spektrafilm). Shift + drag pans the view.",
}, [
  [/^(.+) \(nur Eigene\)$/, (m, f) => `${T(f)} (datasheet only)`],
  [/^(.+) · zum Film$/, (m, p) => `${T(p)} · matches the film`],
  [/^(Eigene|spektrafilm): (.+)$/, (m, e, x) => `${e === "Eigene" ? "Datasheet" : e}: ${T(x)}`],
  [/^(Eigene|spektrafilm) · (.+)$/, (m, e, x) => `${e === "Eigene" ? "Datasheet" : e} · ${T(x)}`],
  [/^Belichtung des Papiers \(Blenden\) · (.+)$/, (m, p) => `Paper exposure (stops) · ${T(p)}`],
  [new RegExp(`^(Filterkopf(?: gesamt)?:? |davon Ihre Korrektur:? )?Gelb ${SIGNED} · Purpur ${SIGNED} · Blaugrün ${SIGNED}( \\(CC\\))?$`),
    (m, pre, y, mg, c, cc) => `${pre ? T(pre.trim().replace(/:$/, "")) + (pre.includes(":") ? ": " : " ") : ""}Yellow ${y} · Magenta ${mg} · Cyan ${c}${cc || ""}`],
  [/^(Belichtung gegenüber dem Belichtungsmesser|Belichtungszeit|Farbtrennung \(DIR\)|Korn|Lichthof|Lichtart des Films|Papier|Entwicklung|Film|Dichte Mittelgrau \(Blau\/Grün\/Rot\)|Dichte der Maske): (.+)$/,
    (m, k, v) => `${T(k)}: ${T(v)}`],
]);
})();
