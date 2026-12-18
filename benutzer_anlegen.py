"""Legt einen Benutzer an oder ändert sein Passwort.
Aufruf: python benutzer_anlegen.py            (anlegen oder ändern)
        python benutzer_anlegen.py --loeschen (Benutzer entfernen)"""
import getpass
import hashlib
import sys
import tomllib
from pathlib import Path

datei = Path(__file__).parent / ".streamlit" / "secrets.toml"
daten = tomllib.loads(datei.read_text(encoding="utf-8")) if datei.exists() else {}
konten = daten.get("benutzer", {})

name = input("Benutzername: ").strip().lower()
if not name.replace(".", "").replace("_", "").isalnum():
    raise SystemExit("Abbruch: nur Buchstaben, Ziffern, Punkt und Unterstrich.")
if "--loeschen" in sys.argv:
    konten.pop(name, None)
else:
    pw = getpass.getpass("Passwort: ")
    if pw != getpass.getpass("Wiederholen: ") or len(pw) < 10:
        raise SystemExit("Abbruch: Passwörter ungleich oder kürzer als 10 Zeichen.")
    konten[name] = hashlib.sha256(f"{name}:{pw}".encode()).hexdigest()

datei.parent.mkdir(exist_ok=True)
zeilen = ["[benutzer]"] + [f'{k} = "{v}"' for k, v in sorted(konten.items())]
datei.write_text("\n".join(zeilen) + "\n", encoding="utf-8")
print(f"Gespeichert. Benutzer: {', '.join(sorted(konten)) or 'keine'}")
