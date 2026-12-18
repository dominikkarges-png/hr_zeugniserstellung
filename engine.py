"""Logik des Zeugnisgenerators: Bausteine laden, Text zusammensetzen, Word erzeugen."""
from __future__ import annotations

import io
import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import pandas as pd
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).parent
NOTEN = {1: "sehr gut", 2: "gut", 3: "befriedigend", 4: "ausreichend", 5: "mangelhaft", 6: "ungenügend"}


# ---------------------------------------------------------------- Bibliothek
@dataclass
class Bibliothek:
    positionen: pd.DataFrame
    aufgaben: pd.DataFrame
    kriterien: pd.DataFrame
    beendigung: pd.DataFrame
    einstellungen: dict
    kunden: pd.DataFrame = field(default_factory=pd.DataFrame)
    themen: list = field(default_factory=list)

    def position(self, key: str) -> dict:
        return self.positionen.set_index("Schlüssel").loc[key].to_dict()

    def kriterien_fuer(self, key: str) -> list[str]:
        return [k.strip() for k in str(self.position(key)["Kriterien"]).split(",") if k.strip()]

    def aufgaben_fuer(self, key: str) -> pd.DataFrame:
        return self.aufgaben[self.aufgaben["Position"] == key].reset_index(drop=True)

    def name(self, kriterium: str) -> str:
        return self.kriterien.loc[self.kriterien["Kriterium"] == kriterium, "Bezeichnung"].iloc[0]

    def text(self, kriterium: str, note: int, variante: str = "Standard") -> str:
        df = self.kriterien
        hit = df[(df["Kriterium"] == kriterium) & (df["Note"] == note) & (df["Variante"] == variante)]
        if hit.empty:
            hit = df[(df["Kriterium"] == kriterium) & (df["Note"] == note) & (df["Variante"] == "Standard")]
        return "" if hit.empty else str(hit["Text"].iloc[0])


def lade_bibliothek(quelle=None) -> Bibliothek:
    """Liest bausteine.xlsx (Pfad oder hochgeladene Datei)."""
    quelle = quelle or ROOT / "bausteine.xlsx"
    xl = pd.read_excel(quelle, sheet_name=None, dtype=str)
    krit = xl["Kriterien"].copy()
    krit["Note"] = krit["Note"].astype(int)
    krit["Text"] = krit["Text"].fillna("")
    einst = dict(zip(xl["Einstellungen"]["Parameter"], xl["Einstellungen"]["Wert"].fillna("")))
    kunden = xl.get("Kunden", pd.DataFrame(columns=["Kunde", "Branche", "Produkte", "Anonymisierte Beschreibung", "Webseite"]))
    themen = list(xl["Projektthemen"]["Projektthema"].dropna()) if "Projektthemen" in xl else []
    einst.setdefault("Einleitung Projekte", "Dabei war {er} unter anderem in folgenden Projekten eingesetzt:")
    return Bibliothek(xl["Positionen"].fillna(""), xl["Aufgaben"].fillna(""), krit,
                      xl["Beendigung"].fillna(""), einst, kunden.fillna(""), themen)


# ---------------------------------------------------------------- Eingaben
@dataclass
class Eingabe:
    position: str = "praktikant"
    anrede: str = "Herr"
    vorname: str = ""
    nachname: str = ""
    geburtsdatum: date | None = None
    eintritt: date | None = None
    austritt: date | None = None
    bereich: str = "Operations"
    unternehmen: str = ""
    aufgaben: list[str] = field(default_factory=list)
    projekte: list[str] = field(default_factory=list)
    kundennamen: list[str] = field(default_factory=list)
    zusatz: str = ""
    noten: dict[str, int] = field(default_factory=dict)
    beendigung: str = "praktikum"
    wiedereinstellung: bool = True
    ort: str = "München"
    datum: date | None = None
    unterzeichner: list[tuple[str, str]] = field(default_factory=list)
    briefkopf: bool = True


def _dt(d: date | None) -> str:
    return d.strftime("%d.%m.%Y") if d else "TT.MM.JJJJ"


def fuelle(text: str, e: Eingabe, bib: Bibliothek) -> str:
    w = e.anrede == "Frau"
    pos = bib.position(e.position)
    m = {
        "er": "sie" if w else "er", "Er": "Sie" if w else "Er",
        "sein": "ihr" if w else "sein", "Sein": "Ihr" if w else "Sein",
        "ihm": "ihr" if w else "ihm", "ihn": "sie" if w else "ihn", "Ihn": "Sie" if w else "Ihn",
        "N": f"{e.anrede} {e.nachname or 'Nachname'}",
        "Voll": f"{e.anrede} {' '.join(x for x in [e.vorname, e.nachname] if x) or 'Vorname Nachname'}",
        "geb": _dt(e.geburtsdatum), "von": _dt(e.eintritt), "bis": _dt(e.austritt),
        "bereich": e.bereich or "Bereich",
        "bez": pos["Bezeichnung Frau" if w else "Bezeichnung Herr"],
    }
    return re.sub(r"\{(\w+)\}", lambda x: m.get(x.group(1), x.group(0)), text)


# ---------------------------------------------------------------- Zeugnis
def satz(k: str, e: Eingabe, bib: Bibliothek) -> str:
    """Formulierung je Kriterium und Note. Positionsvariante (Studium, Leitung) mit Rückfall auf Standard."""
    variante = str(bib.position(e.position).get("Variante") or "Standard")
    return fuelle(bib.text(k, e.noten.get(k, 2), variante), e, bib)


def baue_zeugnis(e: Eingabe, bib: Bibliothek) -> list[dict]:
    """Dokumentmodell als Liste von Blöcken: titel, absatz, liste, ortdatum, unterschrift."""
    pos = bib.position(e.position)
    t = lambda k: satz(k, e, bib)

    b = [{"typ": "titel", "text": pos["Zeugnistitel"]},
         {"typ": "absatz", "text": fuelle(pos["Einleitung"], e, bib)}]
    if e.unternehmen.strip():
        b.append({"typ": "absatz", "text": e.unternehmen.strip()})
    if e.aufgaben:
        b.append({"typ": "absatz", "text": fuelle(bib.einstellungen["Einleitung Aufgaben"], e, bib), "eng": True})
        b.append({"typ": "liste", "items": e.aufgaben})
    if e.projekte:
        b.append({"typ": "absatz", "text": fuelle(bib.einstellungen["Einleitung Projekte"], e, bib), "eng": True})
        b.append({"typ": "liste", "items": e.projekte})
    leistung = [t(k) for k in bib.kriterien_fuer(e.position)]
    if e.zusatz.strip():
        leistung.append(e.zusatz.strip())
    b.append({"typ": "absatz", "text": " ".join(leistung)})
    b.append({"typ": "absatz", "text": t("gesamt")})
    b.append({"typ": "absatz", "text": t("sozial")})
    ende = bib.beendigung.set_index("Schlüssel").loc[e.beendigung, "Text"]
    schluss = f"{fuelle(ende, e, bib)} {t('schluss')}".strip()
    if e.wiedereinstellung and e.noten.get("schluss", 2) <= 2:
        schluss += " " + fuelle(bib.einstellungen["Wiedereinstellungssatz"], e, bib)
    b.append({"typ": "absatz", "text": schluss})
    b.append({"typ": "ortdatum", "text": f"{e.ort or 'Ort'}, {_dt(e.datum)}"})
    b.append({"typ": "unterschrift", "personen": e.unterzeichner})
    return b


def pruefe(e: Eingabe, bib: Bibliothek) -> tuple[float, list[str]]:
    """Konsistenzprüfung. Gibt Notenschnitt und Hinweise zurück."""
    krit = bib.kriterien_fuer(e.position)
    avg = sum(e.noten[k] for k in krit) / len(krit)
    g, s, v = e.noten["gesamt"], e.noten["schluss"], e.noten["sozial"]
    h = []
    if abs(g - avg) >= 0.75:
        h.append(f"Gesamturteil ({g}) weicht deutlich vom Schnitt der Einzelnoten ({avg:.1f}) ab.".replace(".", ",", 1))
    if s > g:
        h.append("Schlussformel schwächer als Gesamturteil. Wird als verdeckte Abwertung gelesen.")
    if s < g - 1:
        h.append("Schlussformel deutlich besser als Gesamturteil. Wirkt inkonsistent.")
    if v > g + 1:
        h.append("Verhaltensnote deutlich schwächer als Leistung. Bewusst so gewollt?")
    fehlt = [n for n, x in [("Vorname", e.vorname), ("Nachname", e.nachname), ("Geburtsdatum", e.geburtsdatum),
                            ("Eintritt", e.eintritt), ("Austritt", e.austritt),
                            ("Unterzeichner", e.unterzeichner and e.unterzeichner[0][0])] if not x]
    if fehlt:
        h.append("Fehlende Angaben: " + ", ".join(fehlt))
    if not e.aufgaben:
        h.append("Keine Aufgaben ausgewählt.")
    treffer = anonymitaet(e, bib)
    if treffer:
        h.append("Anonymität verletzt: " + ", ".join(treffer) + " steht im Zeugnistext.")
    return avg, h


GENERISCH = {"gmbh", "group", "gruppe", "holding", "werke", "werk", "international", "deutschland", "germany",
             "beispielkunde", "kunde", "und", "the", "co.", "kg", "se", "ag", "www", "com", "https", "http"}


def anonymitaet(e: Eingabe, bib: Bibliothek) -> list[str]:
    """Prüft, ob ein Kundenname oder Teile davon im fertigen Zeugnistext auftauchen."""
    text = als_text(baue_zeugnis(e, bib)).lower()
    treffer = []
    for name in e.kundennamen:
        for teil in re.split(r"[\s.,/&+()-]+", str(name).lower()):
            if len(teil) >= 4 and teil not in GENERISCH and re.search(rf"\b{re.escape(teil)}\b", text):
                treffer.append(f"„{teil}“")
    return sorted(set(treffer))


def projekt_satz(thema: str, beschreibung: str) -> str:
    return f"{thema.strip()} für {beschreibung.strip()}".strip()


def kunde_aus_webseite(url: str, api_key: str = "", model: str = "claude-sonnet-5-5") -> dict:
    """Liest die Webseite eines Kunden und schlägt Branche, Produkte und eine anonymisierte Beschreibung vor.
    Ohne API-Schlüssel nur Titel und Kurzbeschreibung der Seite, die Felder füllt man dann selbst."""
    import html as h
    import json

    import requests

    url = url.strip()
    if not url.startswith("http"):
        url = "https://" + url
    r = requests.get(url, timeout=12, headers={"User-Agent": "Mozilla/5.0 (Zeugnisgenerator)"})
    r.raise_for_status()
    seite = r.text
    titel = re.search(r"<title[^>]*>(.*?)</title>", seite, re.S | re.I)
    meta = re.search(r"<meta[^>]+(?:name|property)=[\"'](?:og:)?description[\"'][^>]+content=[\"']([^\"']+)", seite, re.I)
    text = re.sub(r"<(script|style|noscript)[^>]*>.*?</\1>", " ", seite, flags=re.S | re.I)
    text = h.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text)))[:6000]
    out = {"titel": h.unescape(titel.group(1).strip()) if titel else "",
           "meta": h.unescape(meta.group(1).strip()) if meta else "",
           "branche": "", "produkte": "", "beschreibung": ""}
    if api_key:
        prompt = ("Hier ist der Text der Webseite eines Unternehmens. Antworte ausschließlich mit JSON mit den Feldern "
                  "branche (2 bis 4 Wörter), produkte (höchstens 8 Wörter) und beschreibung. beschreibung ist eine "
                  "anonymisierte Beschreibung des Unternehmens für ein Arbeitszeugnis, im Akkusativ, so dass sie nach "
                  "dem Wort 'für' steht, zum Beispiel 'ein international tätiges Familienunternehmen des Maschinenbaus'. "
                  "Nenne niemals Firmennamen, Marken, Produktnamen, Orte oder Personen.\n\n"
                  f"Titel: {out['titel']}\nBeschreibung: {out['meta']}\nText: {text}")
        resp = requests.post("https://api.anthropic.com/v1/messages", timeout=60,
                             headers={"x-api-key": api_key, "anthropic-version": "2023-06-01",
                                      "content-type": "application/json"},
                             json={"model": model, "max_tokens": 400,
                                   "messages": [{"role": "user", "content": prompt}]})
        resp.raise_for_status()
        antwort = resp.json()["content"][0]["text"]
        daten = json.loads(re.search(r"\{.*\}", antwort, re.S).group(0))
        out.update({k: str(daten.get(k, "")).strip() for k in ("branche", "produkte", "beschreibung")})
    return out


def als_text(bloecke: list[dict]) -> str:
    out = []
    for b in bloecke:
        if b["typ"] == "liste":
            out.append("\n".join(f"• {i}" for i in b["items"]))
        elif b["typ"] == "unterschrift":
            out.append("\n".join(f"{n}, {f}" for n, f in b["personen"]))
        else:
            out.append(b["text"])
    return "\n\n".join(out)


# ---------------------------------------------------------------- Word
def _rand_aus(tabelle):
    tblPr = tabelle._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for kante in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{kante}")
        el.set(qn("w:val"), "nil")
        borders.append(el)
    tblPr.append(borders)


def als_word(bloecke: list[dict], briefkopf: bool = True, vorlage: Path | None = None) -> bytes:
    """Erzeugt die .docx. Später: vorlage = HR-Vorlage mit Briefkopf."""
    doc = Document(vorlage) if vorlage else Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    sec.left_margin = sec.right_margin = Cm(2.5)
    sec.top_margin, sec.bottom_margin = Cm(2.0 if briefkopf else 4.5), Cm(2.0)

    st = doc.styles["Normal"]
    st.font.name, st.font.size = "Calibri", Pt(11)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
    st.paragraph_format.space_after = Pt(8)
    st.paragraph_format.line_spacing = 1.15

    logo = ROOT / "assets" / "logo.png"
    if briefkopf and logo.exists():
        p = sec.header.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        p.add_run().add_picture(str(logo), width=Cm(5.5))

    for b in bloecke:
        if b["typ"] == "titel":
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before, p.paragraph_format.space_after = Pt(12), Pt(18)
            r = p.add_run(b["text"])
            r.bold, r.font.size, r.font.color.rgb = True, Pt(16), RGBColor(0x00, 0x00, 0x55)
        elif b["typ"] == "absatz":
            p = doc.add_paragraph(b["text"])
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            if b.get("eng"):
                p.paragraph_format.space_after = Pt(3)
        elif b["typ"] == "liste":
            for i, item in enumerate(b["items"]):
                p = doc.add_paragraph(f"•\t{item}")
                pf = p.paragraph_format
                pf.left_indent, pf.first_line_indent = Cm(0.63), Cm(-0.63)
                pf.tab_stops.add_tab_stop(Cm(0.63))
                pf.space_after = Pt(8 if i == len(b["items"]) - 1 else 2)
        elif b["typ"] == "ortdatum":
            p = doc.add_paragraph(b["text"])
            p.paragraph_format.space_before, p.paragraph_format.space_after = Pt(12), Pt(42)
        elif b["typ"] == "unterschrift" and b["personen"]:
            tab = doc.add_table(rows=2, cols=len(b["personen"]))
            tab.alignment = WD_TABLE_ALIGNMENT.LEFT
            _rand_aus(tab)
            for i, (name, funktion) in enumerate(b["personen"]):
                tab.cell(0, i).paragraphs[0].add_run("_" * 30)
                c = tab.cell(1, i).paragraphs[0]
                c.add_run(name or "Name Unterzeichner").bold = True
                c.add_run().add_break()
                c.add_run(funktion)

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()
