"""Zeugnisgenerator | Prototyp. Start: streamlit run streamlit_app.py"""
import base64
import hashlib
import hmac
import re
from datetime import date
from html import escape

import streamlit as st

from engine import NOTEN, ROOT, Eingabe, als_text, als_word, baue_zeugnis, lade_bibliothek, pruefe, satz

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
.wp-band {{background: {NAVY}; color: #fff; width: 100vw; margin-left: calc(50% - 50vw); padding: 30px var(--wp-pad) 20px;}}
.wp-brand {{font-family: "Goudy Old Style", "Sorts Mill Goudy", serif; font-size: 20px; color: #fff;}}
.wp-title {{color: #fff; margin: 2px 0 0; padding: 0; font-size: clamp(28px, 3.6vw, 40px); line-height: 1.05; font-weight: 700;}}
.wp-title span {{color: {LIGHT}; font-weight: 400;}}

/* Positionsleiste */
.st-key-posbar {{background: {NAVY}; width: 100vw !important; max-width: 100vw; margin: -1rem 0 26px calc(50% - 50vw); padding: 0 var(--wp-pad); gap: 2px;}}
.st-key-posbar button * {{white-space: normal !important; overflow: visible !important; text-overflow: clip !important;}}
.st-key-posbar [data-testid="stHorizontalBlock"] {{gap: 2px !important;}}
.st-key-posbar button {{background: #1a1a6e !important; color: {LIGHT} !important; border: 0 !important;
  border-radius: 0 !important; min-height: 58px; height: 100%; justify-content: flex-start; text-align: left; padding: 8px 14px;}}
.st-key-posbar button p {{font-size: 16px !important; font-weight: 700; line-height: 1.2; text-align: center;}}
.st-key-posbar button:hover {{background: #24247e !important; color: #fff !important;}}
.st-key-posbar button[kind="primary"], .st-key-posbar [data-testid="stBaseButton-primary"] {{background: #fff !important; color: {NAVY} !important;}}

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
[data-testid="stBaseButton-primary"], .stDownloadButton button {{background: {NAVY} !important; border-color: {NAVY} !important; color: #fff !important; font-weight: 700;}}
[data-testid="stBaseButton-secondary"] {{border-color: {MID} !important; color: {NAVY} !important;}}
[data-testid^="stBaseButton-segmented_control"] {{min-width: 44px; font-weight: 700; color: {NAVY} !important;}}
[class*="st-key-g_"] button {{min-width: 44px; font-weight: 700; background: #fff;}}
[class*="st-key-g_"] button[aria-checked="true"] {{background: {NAVY} !important; border-color: {NAVY} !important; color: #fff !important;}}
[class*="st-key-g_"] button[aria-checked="true"] * {{color: #fff !important;}}
input[type="checkbox"] {{accent-color: {NAVY};}}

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


def ueberschrift(text: str, zusatz: str = ""):
    z = f" <em>| {escape(zusatz)}</em>" if zusatz else ""
    st.markdown(f"<div class='wp-h'>{escape(text)}{z}</div>", unsafe_allow_html=True)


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

kopf("Bausteine je Position, Noten je Kriterium, fertiges Dokument")
with st.container(key="posbar"):
    je_zeile = 5
    for start in range(0, len(pos_keys), je_zeile):
        cols = st.columns(je_zeile, gap="small")
        for col, k in zip(cols, pos_keys[start:start + je_zeile]):
            col.button(pos_label[k], key=f"pos_{k}", use_container_width=True,
                       type="primary" if st.session_state["position"] == k else "secondary",
                       on_click=lambda k=k: st.session_state.update(position=k))

pos = st.session_state["position"]
P = bib.position(pos)
kriterien = bib.kriterien_fuer(pos)
alle_noten = kriterien + ["gesamt", "sozial", "schluss"]

BEISPIEL = {"fach": 2, "auff": 1, "arb": 2, "eng": 1, "bel": 2, "erg": 2, "gesamt": 2, "sozial": 1, "schluss": 2}
for k in alle_noten:
    st.session_state.setdefault(f"g_{k}", BEISPIEL.get(k, 2))


def alle_setzen(v: int):
    for k in alle_noten:
        st.session_state[f"g_{k}"] = v


def note(k: str):
    c1, c2 = st.columns([1.3, 1], vertical_alignment="center")
    c1.markdown(f"<div class='krit-name'>{escape(bib.name(k))}</div>", unsafe_allow_html=True)
    with c2:
        st.segmented_control(bib.name(k), [1, 2, 3, 4, 5], key=f"g_{k}", label_visibility="collapsed",
                             help=" | ".join(f"{n} {t}" for n, t in NOTEN.items()))
    return st.empty()


links, rechts = st.columns([1, 1.05], gap="large")

# ---------------------------------------------------------------- Formular
with links:
    ueberschrift("Stammdaten", "Beispieldaten vorbelegt")
    a, b = st.columns(2)
    anrede = a.selectbox("Anrede", ["Herr", "Frau"])
    bereich = b.text_input("Bereich", P.get("Bereich Standard") or "Operations", key=f"bereich_{pos}")
    vorname = a.text_input("Vorname", "Jonas")
    nachname = b.text_input("Nachname", "Berger")
    fmt = "DD.MM.YYYY"
    geb = a.date_input("Geburtsdatum", date(2001, 5, 14), min_value=date(1940, 1, 1), format=fmt)
    a2, b2 = st.columns(2)
    von = a2.date_input("Eintritt", date(2026, 3, 1), min_value=date(1980, 1, 1), format=fmt)
    bis = b2.date_input("Austritt", date(2026, 8, 31), min_value=date(1980, 1, 1), format=fmt)
    unternehmen = st.text_area("Unternehmensbeschreibung", bib.einstellungen["Unternehmensbeschreibung"], height=100)
    st.markdown("<p class='wp-note'>Unternehmenstext ist ein Vorschlag und mit HR abzustimmen.</p>", unsafe_allow_html=True)

    ueberschrift("Aufgaben", f"Bausteine {P['Bezeichnung']}")
    auf = bib.aufgaben_fuer(pos)
    gewaehlt = [r["Aufgabe"] for i, r in auf.iterrows()
                if st.checkbox(r["Aufgabe"], value=r["Vorausgewählt"] == "ja", key=f"a_{pos}_{i}")]
    extra = st.text_area("Weitere Aufgaben, eine pro Zeile", key=f"extra_{pos}")
    gewaehlt += [z.strip() for z in extra.splitlines() if z.strip()]

    ueberschrift("Leistungsbeurteilung", "1 sehr gut bis 5 mangelhaft")
    q = st.columns([1.1, 1, 1, 1], vertical_alignment="center")
    q[0].markdown("<p class='wp-note' style='margin:0'>Alle setzen auf</p>", unsafe_allow_html=True)
    for i, v in enumerate([1, 2, 3]):
        q[i + 1].button(f"{v} {NOTEN[v]}", on_click=alle_setzen, args=(v,), use_container_width=True, key=f"alle_{v}")
    platz = {k: note(k) for k in kriterien}
    zusatz = st.text_area("Individueller Zusatzsatz, optional", placeholder="z. B. konkreter Projekterfolg")

    ueberschrift("Gesamturteil und Verhalten")
    platz.update({k: note(k) for k in ["gesamt", "sozial"]})

    ueberschrift("Abschluss")
    end_keys = list(bib.beendigung["Schlüssel"])
    end_label = dict(zip(bib.beendigung["Schlüssel"], bib.beendigung["Bezeichnung"]))
    standard_ende = P["Beendigung Standard"] if P["Beendigung Standard"] in end_keys else end_keys[0]
    beendigung = st.selectbox("Beendigungsgrund", end_keys, format_func=end_label.get,
                              index=end_keys.index(standard_ende), key=f"ende_{pos}")
    platz["schluss"] = note("schluss")
    wieder = st.checkbox("Wiedereinstellungssatz ergänzen (nur bei Schlussformel 1 oder 2)", True)
    a3, b3 = st.columns(2)
    ort = a3.text_input("Ort", bib.einstellungen["Ort"])
    datum = b3.date_input("Zeugnisdatum", bis, min_value=date(1980, 1, 1), format=fmt)
    s1n = a3.text_input("Unterzeichner 1")
    s1f = b3.text_input("Funktion 1", bib.einstellungen["Funktion Unterzeichner 1"])
    s2n = a3.text_input("Unterzeichner 2")
    s2f = b3.text_input("Funktion 2", bib.einstellungen["Funktion Unterzeichner 2"])
    briefkopf = st.checkbox("Logo im Kopf einfügen (aus bei Druck auf Briefbogen)", True)

    ueberschrift("Textbibliothek und Konto")
    st.file_uploader("Eigene bausteine.xlsx laden", type="xlsx", key="bib_upload",
                     help="Formulierungen, Aufgaben und Positionen werden in Excel gepflegt.")
    c1, c2 = st.columns(2)
    with open(ROOT / "bausteine.xlsx", "rb") as f:
        c1.download_button("Bibliothek herunterladen", f, "bausteine.xlsx", use_container_width=True)
    if c2.button(f"Abmelden ({st.session_state['benutzer']})", use_container_width=True):
        st.session_state.clear()
        st.rerun()

# ---------------------------------------------------------------- Zeugnis bauen
e = Eingabe(position=pos, anrede=anrede, vorname=vorname, nachname=nachname, geburtsdatum=geb,
            eintritt=von, austritt=bis, bereich=bereich, unternehmen=unternehmen, aufgaben=gewaehlt,
            zusatz=zusatz, noten={k: st.session_state.get(f"g_{k}") or 2 for k in alle_noten},
            beendigung=beendigung, wiedereinstellung=wieder, ort=ort, datum=datum,
            unterzeichner=[(s1n, s1f), (s2n, s2f)], briefkopf=briefkopf)
bloecke = baue_zeugnis(e, bib)
avg, hinweise = pruefe(e, bib)

for k, p in platz.items():
    p.markdown(f"<p class='krit-text'>{escape(satz(k, e, bib))}</p>", unsafe_allow_html=True)

# ---------------------------------------------------------------- Vorschau
with rechts:
    k1, k2 = st.columns([1.5, 1], vertical_alignment="bottom")
    k1.markdown(f"<div class='kpi'><div><strong>{avg:.1f}</strong>Ø Einzelnoten</div>".replace(".", ",", 1)
                + f"<div><strong>{e.noten['gesamt']}</strong>Gesamturteil</div>"
                  f"<div><strong>{e.noten['schluss']}</strong>Schlussformel</div></div>", unsafe_allow_html=True)
    datei = f"{P['Zeugnistitel']}_{nachname or 'Entwurf'}_{vorname}".strip("_") + ".docx"
    k2.download_button("Word herunterladen", als_word(bloecke, briefkopf), datei, type="primary",
                       mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                       use_container_width=True)

    items = [("w", h) for h in hinweise] or [("", "Konsistenzprüfung ohne Befund.")]
    st.markdown("<ul class='checks'>" + "".join(f"<li class='{c}'>{escape(t)}</li>" for c, t in items) + "</ul>",
                unsafe_allow_html=True)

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

    with st.expander("Text zum Kopieren"):
        st.code(als_text(bloecke), language=None, wrap_lines=True)
