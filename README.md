# Zeugnisgenerator (Prototyp)

Start lokal:

    pip install -r requirements.txt
    streamlit run streamlit_app.py

Login (Benutzername und Passwort)
- Konten in .streamlit/secrets.toml, Abschnitt [benutzer]; gespeichert wird nur ein Hash, kein Klartext.
- Demo-Konten: dka und hr, Passwort jeweils Zeugnis-Demo-2026. Vor Weitergabe ändern.
- Benutzer anlegen oder Passwort ändern: python benutzer_anlegen.py
- Benutzer löschen: python benutzer_anlegen.py --loeschen
- Beim Hosting auf Streamlit Cloud den Inhalt von secrets.toml unter App settings > Secrets einfügen.

Projekteinsätze und Kunden
- Kunden im Reiter "Kunden" der bausteine.xlsx pflegen. Der Kundenname dient nur der Auswahl, im Zeugnis steht die anonymisierte Beschreibung.
- Die Anonymitätsprüfung warnt, wenn ein Kundenname oder Teile davon im Zeugnistext stehen.
- Optional: Webseite eines neuen Kunden auswerten lassen. Dafür in den Secrets eintragen:
      anthropic_api_key = "..."
  Ohne Schlüssel liest die App nur Titel und Kurztext der Webseite.

Aufbau
- streamlit_app.py: Oberfläche (Position, Stammdaten, Aufgaben, Noten, Vorschau, Word-Download)
- engine.py: Logik (Bibliothek laden, Platzhalter füllen, Konsistenzprüfung, Word-Export)
- bausteine.xlsx: Textbibliothek. Positionen, Aufgaben, Formulierungen je Kriterium und Note,
  Beendigungsgründe, Einstellungen. Neue Position = neue Zeile in "Positionen" plus Aufgaben.
  Platzhalter siehe Reiter "Platzhalter".
- assets/logo.png: Logo für Kopfzeile und Vorschau

Nächste Ausbaustufe: HR-Wordvorlage (.dotx) als Basis in als_word(vorlage=...), Zwischenzeugnis.
