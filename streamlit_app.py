"""Zeugnisgenerator | Prototyp. Start: streamlit run streamlit_app.py"""
import base64
import hashlib
import hmac
import re
from datetime import date
from html import escape

import pandas as pd
import streamlit as st

from engine import (NOTEN, ROOT, Eingabe, als_text, als_word, baue_zeugnis, kunde_aus_webseite, lade_bibliothek,
                    projekt_satz, pruefe, satz)

LOGO = ROOT / "assets" / "logo.png"
st.set_page_config(page_title="Zeugnisgenerator", page_icon=str(LOGO) if LOGO.exists() else None,
                   layout="wide", initial_sidebar_state="collapsed")

NAVY, MID, LIGHT, SOFT, GREY = "#000055", "#6688BB", "#BBCCEE", "#E4E4F6", "#63686A"

# ---------------------------------------------------------------- Design (W&P Folienmaster)
st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Carlito:ital,wght@0,400;0,700;1,400&family=Sorts+Mill+Goudy&display=swap');
html, body, .stApp, .stMarkdown, button, input, textarea, select, label, p {{font-family: Calibri, Carlito, "Segoe UI", sans-serif !important;}}
.stApp {{background: #fff; color: {NAVY};}}
header[data-testid="stHeader"], #MainMenu, footer, [data-testid="stSidebarCollapsedControl"] {{display: none !important;}}
.block-container {{padding-top: 0 !important; padding-bottom: 3rem; max-width: 1280px;}}
[data-testid="stElementContainer"]:has(style) {{display: none;}}
:root {{--wp-pad: max(1rem, calc((100vw - 1280px) / 2 + 5rem));}}

/* Kopfband */
.wp-band {{background: {NAVY}; color: #fff; width: 100vw; margin-left: calc(50% - 50vw); padding: 26px var(--wp-pad) 14px;}}
.wp-brand {{font-family: "Goudy Old Style", "Sorts Mill Goudy", serif; font-size: 17px; color: #fff;}}
.wp-title {{color: #fff; margin: 2px 0 0; padding: 0; font-size: clamp(24px, 2.6vw, 32px); line-height: 1.1; font-weight: 700;}}
.wp-title span {{color: {LIGHT}; font-weight: 400;}}

/* Positionsleiste: schlanke Reiter */
.st-key-posbar {{background: {NAVY}; width: 100vw !important; max-width: 100vw; margin: -1rem 0 28px calc(50% - 50vw);
  padding: 2px var(--wp-pad) 0; gap: 0 2px !important; flex-wrap: wrap;}}
.st-key-posbar button {{background: transparent !important; color: {LIGHT} !important; border: 0 !important;
  border-bottom: 2px solid transparent !important; border-radius: 0 !important; min-height: 0 !important; padding: 8px 9px 9px !important;}}
.st-key-posbar button p {{font-size: 14px !important; font-weight: 400 !important; white-space: nowrap;}}
.st-key-posbar button:hover {{color: #fff !important; border-bottom-color: {MID} !important;}}
.st-key-posbar button[kind="primary"], .st-key-posbar [data-testid="stBaseButton-primary"] {{color: #fff !important; border-bottom-color: #fff !important;}}
.st-key-posbar button[kind="primary"] p, .st-key-posbar [data-testid="stBaseButton-primary"] p {{font-weight: 700 !important;}}

/* Abschnitte */
.wp-h {{font-size: 19px; font-weight: 700; color: {NAVY}; border-bottom: 1px solid {MID}; padding-bottom: 6px; margin: 18px 0 10px;}}
.wp-h em {{font-style: normal; font-weight: 400; color: {GREY}; font-size: 15px;}}
.wp-note {{font-size: 13px; color: {GREY}; margin: -4px 0 6px;}}
.krit-name {{font-weight: 700; color: {NAVY}; font-size: 16px;}}
.krit-text {{color: {GREY}; font-size: 14px !important; line-height: 1.45; margin: -4px 0 0; padding-bottom: 12px; border-bottom: 1px solid #D2D2D2;}}
label, [data-testid="stWidgetLabel"] p {{color: {GREY} !important; font-size: 14px !important;}}
[data-testid="stCheckbox"] label p {{color: {NAVY} !important; font-size: 15px !important;}}
[data-testid="stCheckbox"] label div, [data-testid="stCheckbox"] label p {{white-space: normal !important; overflow: visible !important; text-overflow: clip !important;}}
[data-baseweb="input"], [data-baseweb="input"] input, [data-baseweb="textarea"], [data-baseweb="textarea"] textarea, [data-baseweb="select"] > div {{background: #fff !important;}}
[data-testid$="RootElement"], [data-baseweb="base-input"], [data-baseweb="input"] > div, [data-baseweb="select"] > div, [data-testid="stDateInput"] input, [data-testid="stTextArea"] [data-baseweb="textarea"] {{background: #fff !important;}}
[data-baseweb="input"], [data-baseweb="textarea"], [data-baseweb="select"] > div {{border: 1px solid #D2D2D2 !important; border-radius: 4px !important;}}

/* Buttons und Notenwahl */
[data-testid="stBaseButton-primary"] {{background: {NAVY} !important; border-color: {NAVY} !important; color: #fff !important; font-weight: 700;}}
[data-testid="stBaseButton-secondary"] {{border-color: {MID} !important; color: {NAVY} !important;}}
[data-testid^="stBaseButton-segmented_control"] {{min-width: 44px; font-weight: 700; color: {NAVY} !important;}}
[class*="st-key-g_"] button {{min-width: 44px; font-weight: 700; background: #fff;}}
[class*="st-key-g_"] button[aria-checked="true"] {{background: {NAVY} !important; border-color: {NAVY} !important; color: #fff !important;}}
[class*="st-key-g_"] button[aria-checked="true"] * {{color: #fff !important;}}
input[type="checkbox"] {{accent-color: {NAVY};}}

/* Bewertungskarten */
[class*="st-key-card_"] {{border: 1px solid #D2D2D2 !important; border-radius: 4px; padding: 14px 18px 12px !important; background: #fff; gap: 6px !important;}}
[class*="st-key-card_"] .krit-text {{border-bottom: 0; padding-bottom: 0; margin: 0;}}
.legende {{display: flex; flex-wrap: wrap; gap: 6px 18px; font-size: 13.5px; color: {GREY}; margin: -2px 0 12px;}}
.legende b {{display: inline-block; width: 22px; height: 22px; line-height: 22px; text-align: center; background: {NAVY}; color: #fff; border-radius: 3px; margin-right: 6px; font-size: 12.5px;}}
.wp-step {{display: inline-block; width: 26px; height: 26px; line-height: 26px; text-align: center; border-radius: 50%; background: {NAVY}; color: #fff; font-size: 14px; margin-right: 10px; vertical-align: 2px;}}
.wp-sub {{font-size: 15px; font-weight: 700; color: {NAVY}; margin: 6px 0 4px;}}
.st-key-ergebnis {{background: {SOFT}; width: 100vw !important; max-width: 100vw; margin: 34px 0 0 calc(50% - 50vw); padding: 10px var(--wp-pad) 40px;}}
.st-key-ergebnis .paper {{box-shadow: none;}}

/* Kennzahlen und Prüfung */
.kpi {{display: flex; gap: 22px; flex-wrap: wrap;}}
.kpi div {{font-size: 13px; color: {GREY};}}
.kpi strong {{display: block; font-size: 30px; line-height: 1; color: {NAVY};}}
.checks {{list-style: none; padding: 0 !important; margin: 4px 0 12px !important; font-size: 14px;}}
.checks li {{margin-left: 0 !important; background: {SOFT}; padding: 7px 11px; margin-bottom: 4px; border-radius: 3px; color: {NAVY};}}
.checks li.w {{color: #8a4b00;}}

/* Vorschau */
.paper {{background: #fff; color: #111; border: 1px solid #D2D2D2; padding: 46px 54px; min-height: 900px;
  font: 13.5px/1.55 Calibri, Carlito, sans-serif;}}
.paper .logo {{text-align: right; margin-bottom: 26px;}} .paper .logo img {{width: 180px;}}
.paper h4 {{text-align: center; color: {NAVY}; font-size: 18px; margin: 0 0 18px; padding: 0;}}
.paper p {{text-align: justify; margin: 0 0 10px; color: #111 !important; font-size: 13.5px !important;}}
.paper ul {{margin: 0 0 10px; padding-left: 20px;}} .paper li {{margin-bottom: 2px; font-size: 13.5px;}}
.paper .sig {{display: grid; grid-template-columns: 1fr 1fr; gap: 28px; margin-top: 46px;}}
.paper .sig div {{border-top: 1px solid #444; padding-top: 4px;}}
</style>
""", unsafe_allow_html=True)


def kopf(untertitel: str):
    st.markdown(f"<div class='wp-band'><div class='wp-brand'>Dr. Wieselhuber &amp; Partner</div>"
                f"<div class='wp-title'>Zeugnisgenerator <span>| {escape(untertitel)}</span></div></div>", unsafe_allow_html=True)


def ueberschrift(text: str, zusatz: str = "", nr: int | None = None):
    z = f" <em>| {escape(zusatz)}</em>" if zusatz else ""
    n = f"<span class='wp-step'>{nr}</span>" if nr else ""
    st.markdown(f"<div class='wp-h'>{n}{escape(text)}{z}</div>", unsafe_allow_html=True)


# ---------------------------------------------------------------- Login
def pw_hash(benutzer: str, pw: str) -> str:
    return hashlib.sha256(f"{benutzer.strip().lower()}:{pw}".encode()).hexdigest()


def login_ok() -> bool:
    """Login über Benutzer und Passwort aus den Secrets, Abschnitt [benutzer]. Klartext oder Hash."""
    if st.session_state.get("benutzer"):
        return True
    konten = {str(k).strip().lower(): str(v).strip() for k, v in dict(st.secrets.get("benutzer", {})).items()}
    kopf("Anmeldung")
    _, mitte, _ = st.columns([1, 1.1, 1])
    with mitte:
        st.write("")
        if not konten:
            st.error("Keine Benutzer hinterlegt. Bitte in den Secrets den Abschnitt [benutzer] anlegen.")
            return False
        with st.form("login", border=False):
            name = st.text_input("Benutzername")
            pw = st.text_input("Passwort", type="password")
            if st.form_submit_button("Anmelden", type="primary", use_container_width=True):
                key = name.strip().lower()
                soll = konten.get(key, "")
                if re.fullmatch(r"[0-9a-f]{64}", soll):
                    ok = hmac.compare_digest(pw_hash(key, pw), soll)
                else:
                    ok = bool(soll) and hmac.compare_digest(pw.encode(), soll.encode())
                if ok:
                    st.session_state["benutzer"] = key
                    st.rerun()
                st.error("Benutzername oder Passwort falsch.")
    return False


if not login_ok():
    st.stop()

# ---------------------------------------------------------------- Bibliothek und Position
if "bib_upload" in st.session_state and st.session_state["bib_upload"] is not None:
    bib = lade_bibliothek(st.session_state["bib_upload"])
else:
    bib = lade_bibliothek()

pos_keys = list(bib.positionen["Schlüssel"])
pos_label = dict(zip(bib.positionen["Schlüssel"], bib.positionen["Bezeichnung"]))
if st.session_state.get("position") not in pos_keys:
    st.session_state["position"] = pos_keys[0]

kopf("Bausteine je Position zum fertigen Zeugnis")
with st.container(key="posbar", horizontal=True):
    for k in pos_keys:
        st.button(pos_label[k], key=f"pos_{k}", width="content",
                  type="primary" if st.session_state["position"] == k else "secondary",
                  on_click=lambda k=k: st.session_state.update(position=k))

pos = st.session_state["position"]
P = bib.position(pos)
kriterien = bib.kriterien_fuer(pos)
alle_noten = kriterien + ["gesamt", "sozial", "schluss"]

BEISPIEL = {"fach": 2, "auff": 1, "arb": 2, "eng": 1, "bel": 2, "erg": 2, "gesamt": 2, "sozial": 1, "schluss": 2}
for k in alle_noten:
    st.session_state.setdefault(f"g_{k}", BEISPIEL.get(k, 2))
NOTENSTUFEN = list(NOTEN)


def alle_setzen(v: int):
    for k in alle_noten:
        st.session_state[f"g_{k}"] = v


def karte(k: str):
    """Bewertungskarte: Kriterium, Notenwahl 1 bis 6, Formulierung darunter."""
    with st.container(key=f"card_{k}"):
        c1, c2 = st.columns([1, 1.15], vertical_alignment="center")
        c1.markdown(f"<div class='krit-name'>{escape(bib.name(k))}</div>", unsafe_allow_html=True)
        with c2:
            st.segmented_control(bib.name(k), NOTENSTUFEN, key=f"g_{k}", label_visibility="collapsed")
        return st.empty()


def raster(keys: list[str], spalten: int = 2) -> dict:
    platz = {}
    for i in range(0, len(keys), spalten):
        cols = st.columns(spalten, gap="medium")
        for col, k in zip(cols, keys[i:i + spalten]):
            with col:
                platz[k] = karte(k)
    return platz


fmt = "DD.MM.YYYY"

# ---------------------------------------------------------------- 1 Person und Aufgaben
links, rechts = st.columns(2, gap="large")
with links:
    ueberschrift("Stammdaten", "Beispieldaten vorbelegt", nr=1)
    a, b = st.columns(2)
    anrede = a.selectbox("Anrede", ["Herr", "Frau"])
    bereich = b.text_input("Bereich", P.get("Bereich Standard") or "Operations", key=f"bereich_{pos}")
    vorname = a.text_input("Vorname", "Jonas")
    nachname = b.text_input("Nachname", "Berger")
    geb = a.date_input("Geburtsdatum", date(2001, 5, 14), min_value=date(1940, 1, 1), format=fmt)
    a2, b2 = st.columns(2)
    von = a2.date_input("Eintritt", date(2026, 3, 1), min_value=date(1980, 1, 1), format=fmt)
    bis = b2.date_input("Austritt", date(2026, 8, 31), min_value=date(1980, 1, 1), format=fmt)
    unternehmen = st.text_area("Unternehmensbeschreibung", bib.einstellungen["Unternehmensbeschreibung"], height=110)
    st.markdown("<p class='wp-note'>Unternehmenstext ist ein Vorschlag und mit HR abzustimmen.</p>", unsafe_allow_html=True)

with rechts:
    ueberschrift("Aufgaben", f"Bausteine {P['Bezeichnung']}", nr=2)
    auf = bib.aufgaben_fuer(pos)
    gewaehlt = [r["Aufgabe"] for i, r in auf.iterrows()
                if st.checkbox(r["Aufgabe"], value=r["Vorausgewählt"] == "ja", key=f"a_{pos}_{i}")]
    extra = st.text_area("Weitere Aufgaben, eine pro Zeile", key=f"extra_{pos}", height=90)
    gewaehlt += [z.strip() for z in extra.splitlines() if z.strip()]

# ---------------------------------------------------------------- Projekteinsätze
ueberschrift("Projekteinsätze", "Kunden anonymisiert, Name erscheint nie im Zeugnis", nr=3)
st.session_state.setdefault("neue_kunden", [])
kunden = pd.concat([bib.kunden, pd.DataFrame(st.session_state["neue_kunden"])], ignore_index=True).fillna("")
EIGEN = "Eigenes Thema eingeben"
links, rechts = st.columns([1.6, 1], gap="large")
with links:
    auswahl = st.multiselect("Kunden auswählen", list(kunden["Kunde"]), key=f"kunden_{pos}",
                             placeholder="Kunden wählen, in deren Projekten die Person eingesetzt war")
    projekte = []
    for i, name in enumerate(auswahl):
        k = kunden[kunden["Kunde"] == name].iloc[0]
        with st.container(key=f"card_kunde_{i}"):
            c1, c2 = st.columns([1, 1.3], vertical_alignment="center")
            c1.markdown(f"<div class='krit-name'>{escape(name)}</div><div class='wp-note' style='margin:0'>"
                        f"{escape(k['Branche'])} | {escape(k['Produkte'])}</div>", unsafe_allow_html=True)
            thema = c2.selectbox("Projektthema", bib.themen + [EIGEN], key=f"thema_{name}", label_visibility="collapsed")
            if thema == EIGEN:
                thema = st.text_input("Eigenes Projektthema", key=f"thema_frei_{name}", placeholder="z. B. Aufbau eines Shopfloor Managements")
            beschreibung = st.text_input("Anonymisierte Beschreibung", k["Anonymisierte Beschreibung"], key=f"beschr_{name}")
            if thema and beschreibung:
                projekte.append(projekt_satz(thema, beschreibung))
                st.markdown(f"<p class='krit-text'>Im Zeugnis: {escape(projekte[-1])}</p>", unsafe_allow_html=True)
with rechts:
    with st.expander("Neuen Kunden aus Webseite anlegen", expanded=False):
        api_key = st.secrets.get("anthropic_api_key", "")
        nk_name = st.text_input("Kundenname (nur intern)", key="nk_name")
        nk_url = st.text_input("Webseite", key="nk_url", placeholder="www.beispiel.de")
        if st.button("Webseite auswerten", disabled=not nk_url, use_container_width=True):
            try:
                r = kunde_aus_webseite(nk_url, api_key, st.secrets.get("anthropic_model", "claude-sonnet-5-5"))
                st.session_state.update(nk_branche=r["branche"], nk_produkte=r["produkte"],
                                        nk_beschr=r["beschreibung"], nk_info=r["meta"] or r["titel"])
            except Exception as err:  # noqa: BLE001
                st.session_state["nk_info"] = f"Webseite nicht auswertbar: {err}"
        if st.session_state.get("nk_info"):
            st.caption(st.session_state["nk_info"])
        if not api_key:
            st.caption("Ohne KI-Schlüssel in den Secrets (anthropic_api_key) werden nur Titel und Kurztext der Seite "
                       "gelesen. Branche und Beschreibung dann selbst ergänzen.")
        nk_branche = st.text_input("Branche", key="nk_branche")
        nk_produkte = st.text_input("Produkte", key="nk_produkte")
        nk_beschr = st.text_input("Anonymisierte Beschreibung", key="nk_beschr",
                                  placeholder="einen international tätigen Hersteller von …")
        if st.button("Kunden übernehmen", type="primary", disabled=not (nk_name and nk_beschr), use_container_width=True):
            st.session_state["neue_kunden"].append({"Kunde": nk_name, "Branche": nk_branche, "Produkte": nk_produkte,
                                                    "Anonymisierte Beschreibung": nk_beschr, "Webseite": nk_url})
            for f in ("nk_name", "nk_url", "nk_branche", "nk_produkte", "nk_beschr", "nk_info"):
                st.session_state.pop(f, None)
            st.rerun()
        st.caption("Neue Kunden gelten für diese Sitzung. Dauerhaft im Reiter Kunden der Bibliothek pflegen.")

# ---------------------------------------------------------------- 2 Leistung, volle Breite
ueberschrift("Leistungsbeurteilung", nr=4)
l1, l2 = st.columns([3, 1.2], vertical_alignment="center")
l1.markdown("<div class='legende'>" + "".join(f"<span><b>{n}</b>{t}</span>" for n, t in NOTEN.items()) + "</div>",
            unsafe_allow_html=True)
with l2:
    with st.container(horizontal=True, horizontal_alignment="right", gap="small"):
        st.markdown("<span class='wp-note'>Alle auf</span>", unsafe_allow_html=True)
        for v in [1, 2, 3]:
            st.button(str(v), on_click=alle_setzen, args=(v,), key=f"alle_{v}", help=f"Alle Kriterien auf {v} {NOTEN[v]}")
platz = raster(kriterien)
zusatz = st.text_input("Individueller Zusatzsatz, optional", placeholder="z. B. konkreter Projekterfolg")

ueberschrift("Gesamturteil und Verhalten", nr=5)
platz.update(raster(["gesamt", "sozial"]))

# ---------------------------------------------------------------- 3 Abschluss
ueberschrift("Abschluss und Unterzeichnung", nr=6)
links, rechts = st.columns(2, gap="large")
with links:
    end_keys = list(bib.beendigung["Schlüssel"])
    end_label = dict(zip(bib.beendigung["Schlüssel"], bib.beendigung["Bezeichnung"]))
    standard_ende = P["Beendigung Standard"] if P["Beendigung Standard"] in end_keys else end_keys[0]
    beendigung = st.selectbox("Beendigungsgrund", end_keys, format_func=end_label.get,
                              index=end_keys.index(standard_ende), key=f"ende_{pos}")
    platz["schluss"] = karte("schluss")
    wieder = st.checkbox("Wiedereinstellungssatz ergänzen (nur bei Schlussformel 1 oder 2)", True)
with rechts:
    a3, b3 = st.columns(2)
    ort = a3.text_input("Ort", bib.einstellungen["Ort"])
    datum = b3.date_input("Zeugnisdatum", bis, min_value=date(1980, 1, 1), format=fmt)
    s1n = a3.text_input("Unterzeichner 1")
    s1f = b3.text_input("Funktion 1", bib.einstellungen["Funktion Unterzeichner 1"])
    s2n = a3.text_input("Unterzeichner 2")
    s2f = b3.text_input("Funktion 2", bib.einstellungen["Funktion Unterzeichner 2"])
    briefkopf = st.checkbox("Logo im Kopf einfügen (aus bei Druck auf Briefbogen)", True)

# ---------------------------------------------------------------- Zeugnis bauen
e = Eingabe(position=pos, anrede=anrede, vorname=vorname, nachname=nachname, geburtsdatum=geb,
            eintritt=von, austritt=bis, bereich=bereich, unternehmen=unternehmen, aufgaben=gewaehlt,
            projekte=projekte, kundennamen=list(auswahl) + [kunden.set_index("Kunde").loc[n, "Webseite"] for n in auswahl],
            zusatz=zusatz, noten={k: st.session_state.get(f"g_{k}") or 2 for k in alle_noten},
            beendigung=beendigung, wiedereinstellung=wieder, ort=ort, datum=datum,
            unterzeichner=[(s1n, s1f), (s2n, s2f)], briefkopf=briefkopf)
bloecke = baue_zeugnis(e, bib)
avg, hinweise = pruefe(e, bib)

for k, p in platz.items():
    text = satz(k, e, bib) or "Keine Formulierung im Zeugnis."
    p.markdown(f"<p class='krit-text'>{escape(text)}</p>", unsafe_allow_html=True)

# ---------------------------------------------------------------- 4 Ergebnis
with st.container(key="ergebnis"):
    ueberschrift("Ergebnis", "Prüfung, Vorschau und Download", nr=7)
    links, rechts = st.columns([1, 1.7], gap="large")
    with links:
        st.markdown(f"<div class='kpi'><div><strong>{avg:.1f}</strong>Ø Einzelnoten</div>".replace(".", ",", 1)
                    + f"<div><strong>{e.noten['gesamt']}</strong>Gesamturteil</div>"
                      f"<div><strong>{e.noten['schluss']}</strong>Schlussformel</div></div>", unsafe_allow_html=True)
        st.write("")
        items = [("w", h) for h in hinweise] or [("", "Konsistenzprüfung ohne Befund.")]
        st.markdown("<ul class='checks'>" + "".join(f"<li class='{c}'>{escape(t)}</li>" for c, t in items) + "</ul>",
                    unsafe_allow_html=True)
        datei = f"{P['Zeugnistitel']}_{nachname or 'Entwurf'}_{vorname}".strip("_") + ".docx"
        st.download_button("Word herunterladen", als_word(bloecke, briefkopf), datei, type="primary",
                           mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                           use_container_width=True)
        with st.expander("Text zum Kopieren"):
            st.code(als_text(bloecke), language=None, wrap_lines=True)
        st.markdown("<div class='wp-sub' style='margin-top:22px'>Textbibliothek</div>", unsafe_allow_html=True)
        st.file_uploader("Eigene bausteine.xlsx laden", type="xlsx", key="bib_upload", label_visibility="collapsed")
        c1, c2 = st.columns(2)
        with open(ROOT / "bausteine.xlsx", "rb") as f:
            c1.download_button("Bibliothek laden", f, "bausteine.xlsx", use_container_width=True)
        if c2.button(f"Abmelden ({st.session_state['benutzer']})", use_container_width=True):
            st.session_state.clear()
            st.rerun()

    with rechts:
        html = []
        if briefkopf and LOGO.exists():
            html.append(f"<div class='logo'><img src='data:image/png;base64,{base64.b64encode(LOGO.read_bytes()).decode()}'></div>")
        for b in bloecke:
            if b["typ"] == "titel":
                html.append(f"<h4>{escape(b['text'])}</h4>")
            elif b["typ"] == "liste":
                html.append("<ul>" + "".join(f"<li>{escape(i)}</li>" for i in b["items"]) + "</ul>")
            elif b["typ"] == "ortdatum":
                html.append(f"<p style='margin-top:22px'>{escape(b['text'])}</p>")
            elif b["typ"] == "unterschrift":
                html.append("<div class='sig'>" + "".join(
                    f"<div><b>{escape(n or 'Name Unterzeichner')}</b><br>{escape(f)}</div>" for n, f in b["personen"]) + "</div>")
            else:
                stil = " style='margin-bottom:3px'" if b.get("eng") else ""
                html.append(f"<p{stil}>{escape(b['text'])}</p>")
        st.markdown(f"<div class='paper'>{''.join(html)}</div>", unsafe_allow_html=True)
