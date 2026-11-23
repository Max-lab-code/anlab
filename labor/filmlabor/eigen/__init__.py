"""Eigene Filmsimulation des Filmlabors (unabhängig von spektrafilm).

Grundlage sind ausschließlich die veröffentlichten Datenblätter von Kodak und
Fujifilm (Kennlinien, spektrale Empfindlichkeiten, Farbstoffdichten,
Körnigkeit), ausgelesen mit labor/werkzeuge/filmdaten.py, und allgemein
bekannte Physik und Farbmetrik (colour-science, BSD-Lizenz).

    spektrum.py   Wellenlängen, Lichtarten, Normbeobachter, Densitometrie
    material.py   Film und Fotopapier aus den Datenblattwerten
    engine.py     Belichtung → Negativ → Vergrößerung → Abzug, als 3D-Tabellen
    katalog.py    welcher Katalogfilm welche Daten und Einstellungen nutzt
"""
