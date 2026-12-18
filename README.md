# Zeugnisgenerator (Prototyp)

Start lokal:

    pip install -r requirements.txt
    streamlit run app.py

Login (Benutzername und Passwort)
- Konten in .streamlit/secrets.toml, Abschnitt [benutzer]; gespeichert wird nur ein Hash, kein Klartext.
- Demo-Konten: dka und hr, Passwort jeweils Zeugnis-Demo-2026. Vor Weitergabe ändern.
- Benutzer anlegen oder Passwort ändern: python benutzer_anlegen.py
- Benutzer löschen: python benutzer_anlegen.py --loeschen
- Beim Hosting auf Streamlit Cloud den Inhalt von secrets.toml unter App settings > Secrets einfügen.

Aufbau
- app.py: Oberfläche (Position, Stammdaten, Aufgaben, Noten, Vorschau, Word-Download)
- engine.py: Logik (Bibliothek laden, Platzhalter füllen, Konsistenzprüfung, Word-Export)
- bausteine.xlsx: Textbibliothek. Positionen, Aufgaben, Formulierungen je Kriterium und Note,
  Beendigungsgründe, Einstellungen. Neue Position = neue Zeile in "Positionen" plus Aufgaben.
  Platzhalter siehe Reiter "Platzhalter".
- assets/logo.png: Logo für Kopfzeile und Vorschau

Nächste Ausbaustufe: HR-Wordvorlage (.dotx) als Basis in als_word(vorlage=...), Zwischenzeugnis.
