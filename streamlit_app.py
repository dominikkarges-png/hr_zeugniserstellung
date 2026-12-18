"""Zeugnisgenerator | Prototyp. Start: streamlit run streamlit_app.py"""
import base64
import hashlib
import hmac
import re
from datetime import date
from html import escape

import streamlit as st

from engine import NOTEN, ROOT, Eingabe, als_text, als_word, baue_zeugnis, fuelle, lade_bibliothek, pruefe

LOGO = ROOT / "assets" / "logo.png"
st.set_page_config(page_title="Zeugnisgenerator", page_icon=str(LOGO) if LOGO.exists() else None, layout="wide")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Carlito:wght@400;700&display=swap');
html, body, [class*="css"], .stMarkdown, .stTextInput, .stSelectbox {font-family: Calibri, Carlito, sans-serif;}
.block-container {padding-top: 1.6rem; max-width: 1400px;}
h1, h2, h3 {color: #000055;}
h3 {border-bottom: 1px solid #6688BB; padding-bottom: 4px; font-size: 1.15rem !important;}
.krit-text {color: #63686A; font-size: 0.86rem; margin: -6px 0 10px 0;}
.paper {background: #fff; color: #111; border: 1px solid #D2D2D2; padding: 44px 52px;
        font: 13.5px/1.55 Calibri, Carlito, sans-serif;}
.paper .logo {text-align: right; margin-bottom: 26px;}
.paper .logo img {width: 190px;}
.paper h4 {text-align: center; color: #000055; font-size: 18px; margin: 0 0 18px;}
.paper p {text-align: justify; margin: 0 0 10px;}
.paper ul {margin: 0 0 10px; padding-left: 20px;}
.paper .sig {display: grid; grid-template-columns: 1fr 1fr; gap: 28px; margin-top: 46px;}
.paper .sig div {border-top: 1px solid #444; padding-top: 4px;}
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------- Login
def pw_hash(benutzer: str, pw: str) -> str:
    return hashlib.sha256(f"{benutzer.strip().lower()}:{pw}".encode()).hexdigest()


def login_ok() -> bool:
    """Login über Benutzer und Passwort aus den Secrets, Abschnitt [benutzer]. Klartext oder Hash."""
    if st.session_state.get("benutzer"):
        return True
    konten = {str(k).strip().lower(): str(v).strip() for k, v in dict(st.secrets.get("benutzer", {})).items()}
    _, mitte, _ = st.columns([1, 1.2, 1])
    with mitte:
        if LOGO.exists():
            st.image(str(LOGO))
        st.subheader("Zeugnisgenerator")
        if not konten:
            st.error("Keine Benutzer hinterlegt. Bitte python benutzer_anlegen.py ausführen.")
            return False
        with st.form("login"):
            name = st.text_input("Benutzername")
            pw = st.text_input("Passwort", type="password")
            if st.form_submit_button("Anmelden", type="primary", use_container_width=True):
                key = name.strip().lower()
                soll = konten.get(key, "")
                if re.fullmatch(r"[0-9a-f]{64}", soll):  # Hash aus benutzer_anlegen.py
                    ok = hmac.compare_digest(pw_hash(key, pw), soll)
                else:  # Passwort im Klartext in den Streamlit Secrets
                    ok = bool(soll) and hmac.compare_digest(pw.encode(), soll.encode())
                if ok:
                    st.session_state["benutzer"] = key
                    st.rerun()
                st.error("Benutzername oder Passwort falsch.")
    return False


if not login_ok():
    st.stop()

# ---------------------------------------------------------------- Bibliothek
with st.sidebar:
    if LOGO.exists():
        st.image(str(LOGO))
    st.markdown("**Textbibliothek**")
    upload = st.file_uploader("Eigene bausteine.xlsx laden", type="xlsx",
                              help="Formulierungen, Aufgaben und Positionen werden in Excel gepflegt.")
    with open(ROOT / "bausteine.xlsx", "rb") as f:
        st.download_button("Aktuelle Bibliothek herunterladen", f, "bausteine.xlsx", use_container_width=True)
    st.caption("Prototyp mit Beispieldaten. Texte sind mit HR abzustimmen.")
    st.caption(f"Angemeldet als {st.session_state['benutzer']}")
    if st.button("Abmelden", use_container_width=True):
        st.session_state.clear()
        st.rerun()

bib = lade_bibliothek(upload) if upload else lade_bibliothek()

# ---------------------------------------------------------------- Kopf und Position
st.title("Zeugnisgenerator")
st.caption("Position wählen, Bausteine auswählen, Noten vergeben, Zeugnis als Word herunterladen.")

pos_keys = list(bib.positionen["Schlüssel"])
pos_label = dict(zip(bib.positionen["Schlüssel"], bib.positionen["Bezeichnung"]))
pos = st.segmented_control("Position", pos_keys, format_func=pos_label.get, default=pos_keys[0],
                           key="position", label_visibility="collapsed") or pos_keys[0]
P = bib.position(pos)
kriterien = bib.kriterien_fuer(pos)
alle_noten = kriterien + ["gesamt", "sozial", "schluss"]

BEISPIEL = {"g_fach": 2, "g_auff": 1, "g_arb": 2, "g_eng": 1, "g_bel": 2, "g_kunde": 2,
            "g_fuehr": 2, "g_erg": 2, "g_gesamt": 2, "g_sozial": 1, "g_schluss": 2}
for k, v in BEISPIEL.items():
    st.session_state.setdefault(k, v)


def alle_setzen(v: int):
    for k in alle_noten:
        st.session_state[f"g_{k}"] = v


def note(k: str, variante: str = "Standard"):
    c1, c2 = st.columns([3, 2], vertical_alignment="center")
    c1.markdown(f"**{bib.name(k)}**")
    with c2:
        st.segmented_control(bib.name(k), [1, 2, 3, 4, 5], key=f"g_{k}", label_visibility="collapsed",
                             help=" | ".join(f"{n} {t}" for n, t in NOTEN.items()))


links, rechts = st.columns([1, 1.05], gap="large")

# ---------------------------------------------------------------- Formular
with links:
    st.subheader("Stammdaten")
    a, b = st.columns(2)
    anrede = a.selectbox("Anrede", ["Herr", "Frau"])
    bereich = b.text_input("Bereich", "Operations")
    vorname = a.text_input("Vorname", "Jonas")
    nachname = b.text_input("Nachname", "Berger")
    fmt = "DD.MM.YYYY"
    geb = a.date_input("Geburtsdatum", date(2001, 5, 14), min_value=date(1950, 1, 1), format=fmt)
    a2, b2 = st.columns(2)
    von = a2.date_input("Eintritt", date(2026, 3, 1), format=fmt)
    bis = b2.date_input("Austritt", date(2026, 8, 31), format=fmt)
    unternehmen = st.text_area("Unternehmensbeschreibung", bib.einstellungen["Unternehmensbeschreibung"], height=100)

    st.subheader(f"Aufgaben | Bausteine {P['Bezeichnung']}")
    auf = bib.aufgaben_fuer(pos)
    gewaehlt = [r["Aufgabe"] for i, r in auf.iterrows()
                if st.checkbox(r["Aufgabe"], value=r["Vorausgewählt"] == "ja", key=f"a_{pos}_{i}")]
    extra = st.text_area("Weitere Aufgaben, eine pro Zeile", key=f"extra_{pos}")
    gewaehlt += [z.strip() for z in extra.splitlines() if z.strip()]

    st.subheader("Leistungsbeurteilung")
    q = st.columns(4)
    q[0].caption("Alle setzen auf")
    for i, v in enumerate([1, 2, 3]):
        q[i + 1].button(f"{v} {NOTEN[v]}", on_click=alle_setzen, args=(v,), use_container_width=True)
    texte_platz = {}
    for k in kriterien:
        note(k)
        texte_platz[k] = st.empty()
    zusatz = st.text_area("Individueller Zusatzsatz, optional", placeholder="z. B. konkreter Projekterfolg")

    st.subheader("Gesamturteil und Verhalten")
    for k in ["gesamt", "sozial"]:
        note(k)
        texte_platz[k] = st.empty()

    st.subheader("Abschluss")
    end_keys = list(bib.beendigung["Schlüssel"])
    end_label = dict(zip(bib.beendigung["Schlüssel"], bib.beendigung["Bezeichnung"]))
    beendigung = st.selectbox("Beendigungsgrund", end_keys, format_func=end_label.get,
                              index=end_keys.index(P["Beendigung Standard"]), key=f"ende_{pos}")
    note("schluss")
    texte_platz["schluss"] = st.empty()
    wieder = st.checkbox("Wiedereinstellungssatz ergänzen (nur bei Schlussformel 1 oder 2)", True)
    a3, b3 = st.columns(2)
    ort = a3.text_input("Ort", bib.einstellungen["Ort"])
    datum = b3.date_input("Zeugnisdatum", bis, format=fmt)
    s1n = a3.text_input("Unterzeichner 1")
    s1f = b3.text_input("Funktion 1", bib.einstellungen["Funktion Unterzeichner 1"])
    s2n = a3.text_input("Unterzeichner 2")
    s2f = b3.text_input("Funktion 2", bib.einstellungen["Funktion Unterzeichner 2"])
    briefkopf = st.checkbox("Logo im Kopf einfügen (aus bei Druck auf Briefbogen)", True)

# ---------------------------------------------------------------- Zeugnis bauen
e = Eingabe(position=pos, anrede=anrede, vorname=vorname, nachname=nachname, geburtsdatum=geb,
            eintritt=von, austritt=bis, bereich=bereich, unternehmen=unternehmen, aufgaben=gewaehlt,
            zusatz=zusatz, noten={k: st.session_state.get(f"g_{k}") or 2 for k in alle_noten},
            beendigung=beendigung, wiedereinstellung=wieder, ort=ort, datum=datum,
            unterzeichner=[(s1n, s1f), (s2n, s2f)], briefkopf=briefkopf)
bloecke = baue_zeugnis(e, bib)
avg, hinweise = pruefe(e, bib)

variante = "Studium" if str(P["Kenntnisse aus Studium"]).lower() == "ja" else "Standard"
for k, platz in texte_platz.items():
    platz.markdown(f"<p class='krit-text'>{escape(fuelle(bib.text(k, e.noten[k], variante if k == 'fach' else 'Standard'), e, bib))}</p>",
                   unsafe_allow_html=True)

# ---------------------------------------------------------------- Vorschau
with rechts:
    m = st.columns([1, 1, 1, 1.6], vertical_alignment="bottom")
    m[0].metric("Ø Einzelnoten", f"{avg:.1f}".replace(".", ","))
    m[1].metric("Gesamturteil", e.noten["gesamt"])
    m[2].metric("Schlussformel", e.noten["schluss"])
    datei = f"{P['Zeugnistitel']}_{nachname or 'Entwurf'}_{vorname}".strip("_") + ".docx"
    m[3].download_button("Word herunterladen", als_word(bloecke, briefkopf), datei, type="primary",
                         mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                         use_container_width=True)

    if hinweise:
        for h in hinweise:
            st.warning(h)
    else:
        st.success("Konsistenzprüfung ohne Befund.")

    html = []
    if briefkopf and LOGO.exists():
        logo_b64 = base64.b64encode(LOGO.read_bytes()).decode()
        html.append(f"<div class='logo'><img src='data:image/png;base64,{logo_b64}'></div>")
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
