"""Startseite für alle, die nicht angemeldet sind (FA-18), wie die Landing Page in Mockup v7.

Aufbau: Kopfzeile (Logo, Abschnitte, Hell/Dunkel, Anmelden, Registrieren), Hero mit Radar,
"In drei Schritten zum Lagebild", "Für wen", Aufruf zum Registrieren, Footer.
Die Knöpfe öffnen die Login-Seite (ui/login.py) mit dem passenden Reiter.
"""

from functools import cache

import streamlit as st

from eagleradar.ui.layout import ASSETS, DARK_KEY, footer, is_dark
from eagleradar.ui.login import go_auth
from eagleradar.ui.style import (
    COLORS,
    COLORS_DARK,
    EVENT_TYPES,
    FONT_BODY,
    FONT_DISPLAY,
    ROLES,
)

STEPS = [
    (
        "Beiträge sammeln",
        "Öffentliche Beiträge aus sozialen Netzwerken werden abgerufen. Nutzernamen werden "
        "sofort pseudonymisiert.",
    ),
    (
        "Ort und Art erkennen",
        "Die KI findet Ortsangaben im Text und ordnet das Ereignis ein: Stromausfall, "
        "Hilfepunkt, Verkehr oder Brand.",
    ),
    (
        "Auf der Karte koordinieren",
        "Meldungen erscheinen als Marker. Häufungen zeigen, wo viele Menschen dasselbe melden.",
    ),
]
ROLE_INFO = {
    "einsatz": (
        "Einsatzkräfte",
        "Feuerwehr, THW, Katastrophenschutz, Rettungsdienst.",
        ["Lagekarte mit Häufungen", "Details zu jeder Meldung", "Filter nach Zeit, Typ und Quelle"],
    ),
    "analyse": (
        "Analyst:innen im Lagezentrum",
        "Prüfen, was die KI erkannt hat, und halten das Lagebild sauber.",
        [
            "Alles, was Einsatzkräfte sehen",
            "Meldungen ohne Ort prüfen",
            "Datenquellen und Statistik",
        ],
    ),
}
ROLE_ICONS = {
    "einsatz": EVENT_TYPES["brand"]["icon"],
    "analyse": '<path d="M4.5 20v-9h3.6v9zm5.7 0V4h3.6v16zm5.7 0v-6h3.6v6z"/>',
}
# Marker im Radar: Typ, Lage in Prozent, Zahl der Meldungen (Häufung)
HERO_MARKERS = [
    ("hilfepunkt", 44, 40, 5),
    ("verkehr", 61, 62, 7),
    ("stromausfall", 28, 58, None),
    ("brand", 70, 33, None),
]


@cache
def _logo() -> str:
    return (ASSETS / "logo.svg").read_text(encoding="utf-8").strip()


def _icon(paths: str) -> str:
    return f'<svg viewBox="0 0 24 24" aria-hidden="true">{paths}</svg>'


def _css() -> str:
    mode = "dark" if is_dark() else "light"
    c = {**COLORS, **COLORS_DARK} if is_dark() else COLORS
    surface_2 = "#f6f9f9" if mode == "light" else "#0a1d24"
    rule_2 = "#c3d2d6" if mode == "light" else "#2b4c57"
    roles = "".join(
        f".er-lrole[data-r='{key}'] {{ --rc: {r['accent'][mode]};"
        f" --rc-soft: {r['accent_soft'][mode]}; }}"
        for key, r in ROLES.items()
    )
    return f"""<style>
[data-testid="stMainBlockContainer"] {{ scroll-behavior: smooth; }}
.st-key-er_landing {{ gap: 0; }}
.st-key-er_landing p, .st-key-er_landing li {{ font-family: '{FONT_BODY}', sans-serif; }}

/* Kopfzeile: hell, klebt oben, Trennlinie nur als Linie darunter */
.st-key-er_lnav {{ position: sticky; top: 0; z-index: 30; margin: 0 -20px; min-height: 64px;
  padding: 10px clamp(16px, 4vw, 48px); align-items: center; gap: 10px;
  background: color-mix(in oklab, {c["surface"]} 90%, transparent); backdrop-filter: blur(10px);
  border-bottom: 1px solid {c["rule"]}; }}
.st-key-er_lnav > div {{ width: auto !important; flex: none !important; }}
.st-key-er_lnav > div:first-child {{ flex: 1 !important; }}
.er-lbrand {{ display: flex; align-items: center; gap: 28px; }}
.er-lbrand .er-lmark {{ display: inline-flex; align-items: center; gap: 10px;
  color: {c["primary"]} !important;
  text-decoration: none !important; --logo-knock: {c["surface"]}; }}
.er-lbrand .logo__mark {{ width: 36px; height: 36px; }}
.er-lbrand .er-lmark span {{ font: 500 22px/1 '{FONT_DISPLAY}', sans-serif; color: {c["text"]};
  letter-spacing: -.01em; }}
.er-lbrand .er-lmark b {{ font-weight: 700; }}
.er-lbrand nav {{ display: flex; gap: 4px; }}
.er-lbrand nav a {{ padding: 8px 12px; border-radius: 8px; color: {c["muted"]} !important;
  font-weight: 600; font-size: 14px; text-decoration: none !important; }}
.er-lbrand nav a:hover {{ color: {c["text"]} !important; background: {surface_2}; }}
.st-key-er_lnav .st-key-er_theme {{ border-color: {c["rule"]}; background: {c["surface"]}; }}
.st-key-er_lnav .st-key-er_theme [data-testid="stWidgetLabel"] p {{
  color: {c["muted"]} !important; }}

/* Knöpfe wie im Mockup: Akzent gefüllt, sonst weiß mit Rahmen */
.st-key-er_landing button {{ border-radius: 10px; min-height: 38px; padding: 0 16px;
  box-shadow: none; }}
.st-key-er_landing button p {{ font-weight: 600; font-size: 14px; }}
.st-key-er_landing button[kind="primary"] {{ background: {c["primary"]};
  border: 1px solid {c["primary"]}; }}
.st-key-er_landing button[kind="primary"] p {{ color: {c["on_primary"]}; }}
.st-key-er_landing button[kind="secondary"] {{ background: {c["surface"]};
  border: 1px solid {rule_2}; }}
.st-key-er_landing button[kind="secondary"] p {{ color: {c["text"]}; }}
.st-key-er_landing button[kind="secondary"]:hover {{ border-color: {c["text"]}; }}
.st-key-er_hero_btns button, .st-key-er_cta_btns button {{ min-height: 48px; padding: 0 22px; }}
.st-key-er_hero_btns button p, .st-key-er_cta_btns button p {{ font-size: 15px; }}

/* Abschnitte: gleiche Breite, Abstand nach oben und unten */
.st-key-er_hero, .st-key-er_sections, .st-key-er_cta {{ width: min(1180px, 100%) !important;
  margin: 0 auto; }}
.st-key-er_hero {{ padding: clamp(40px, 7vw, 96px) 0 clamp(32px, 5vw, 72px); }}
.er-eyebrow {{ display: inline-flex; align-items: center; gap: 8px; margin-bottom: 16px;
  padding: 5px 12px 5px 10px; border-radius: 999px; background: {c["ultra_soft"]};
  color: {c["primary"]}; font-weight: 600; font-size: 13px; }}
.er-live {{ position: relative; width: 8px; height: 8px; border-radius: 50%;
  background: {c["ok"]}; }}
.er-live::after {{ content: ""; position: absolute; inset: -4px; border-radius: 50%;
  border: 2px solid {c["ok"]}; opacity: 0; animation: er-ping 2s ease-out infinite; }}
@keyframes er-ping {{ 0% {{ opacity: .8; scale: .6; }} 100% {{ opacity: 0; scale: 1.6; }} }}
.st-key-er_hero h1 {{ margin: 0; padding: 0; color: {c["text"]};
  font: 700 clamp(36px, 5.2vw, 60px)/1.04 '{FONT_DISPLAY}', sans-serif; letter-spacing: -.03em;
  text-wrap: balance; }}
.stApp p.er-lead {{ margin: 20px 0 10px; max-width: 52ch; font-size: 17px; line-height: 1.55;
  color: {c["muted"]}; }}

/* Radar im Hero */
.er-hv-wrap {{ display: grid; place-items: center; }}
.er-hv {{ position: relative; width: min(460px, 100%); aspect-ratio: 1; border-radius: 50%;
  background: radial-gradient(circle, {c["surface"]} 0 58%, {surface_2} 100%);
  border: 1px solid {c["rule"]}; box-shadow: 0 14px 40px -18px rgb(7 35 44 / .35); }}
.er-hv__rings {{ position: absolute; inset: 0; border-radius: 50%;
  background: radial-gradient(circle, transparent 0 21%, {c["rule"]} 21.2% 21.6%,
    transparent 21.8% 42%, {c["rule"]} 42.2% 42.6%, transparent 42.8%); }}
.er-hv__rings::before, .er-hv__rings::after {{ content: ""; position: absolute;
  background: {c["rule"]}; }}
.er-hv__rings::before {{ left: 50%; top: 4%; bottom: 4%; width: 1px; }}
.er-hv__rings::after {{ top: 50%; left: 4%; right: 4%; height: 1px; }}
.er-hv__sweep {{ position: absolute; inset: 0; border-radius: 50%;
  background: conic-gradient(from 0deg, transparent 0 300deg,
    color-mix(in oklab, {c["primary"]} 26%, transparent) 360deg);
  animation: er-sweep 6s linear infinite; }}
@keyframes er-sweep {{ to {{ rotate: 360deg; }} }}
@media (prefers-reduced-motion: reduce) {{ .er-hv__sweep, .er-live::after {{ animation: none; }} }}
.er-hv__mk {{ position: absolute; display: grid; place-items: center; width: 40px; height: 40px;
  translate: -50% -50%; border: 2.5px solid #ffffff; border-radius: 50%;
  box-shadow: 0 2px 8px rgb(0 0 0 / .3); }}
.er-hv__mk svg {{ width: 56%; height: 56%; fill: currentColor; }}
.er-hv__mk b {{ position: absolute; top: -9px; right: -11px; min-width: 22px; height: 22px;
  display: grid; place-items: center; padding: 0 5px; border-radius: 999px; font-size: 12px;
  background: {c["text"]}; color: {c["surface"]}; border: 2px solid #ffffff; }}
.er-hv__card {{ position: absolute; left: 50%; bottom: 9%; translate: -50% 0; display: flex;
  align-items: center; gap: 12px; width: max-content; max-width: 92%; padding: 10px 16px 10px 10px;
  border: 1px solid {c["rule"]}; border-radius: 12px; background: {c["surface"]};
  box-shadow: 0 8px 24px -10px rgb(7 35 44 / .35); }}
.er-hv__card .er-gl {{ display: grid; place-items: center; width: 34px; height: 34px;
  border-radius: 50%; flex: none; }}
.er-hv__card .er-gl svg {{ width: 58%; height: 58%; fill: currentColor; }}
.er-hv__card b {{ display: block; color: {c["text"]}; font-size: 14px; }}
.er-hv__card small {{ display: block; color: {c["muted"]}; font-size: 12.5px; }}

/* Abschnitte "So funktioniert's" und "Für wen" */
.er-lsec {{ padding: clamp(32px, 5vw, 64px) 0; border-top: 1px solid {c["rule"]};
  scroll-margin-top: 80px; }}
.er-lsec h2 {{ margin: 0 0 24px; padding: 0; color: {c["text"]};
  font: 700 clamp(24px, 3vw, 34px)/1.1 '{FONT_DISPLAY}', sans-serif; letter-spacing: -.02em; }}
.er-steps, .er-lroles {{ display: grid; gap: 16px; margin: 0; padding: 0; list-style: none; }}
.er-steps {{ grid-template-columns: repeat(3, 1fr); }}
.er-lroles {{ grid-template-columns: 1fr 1fr; }}
.er-steps li, .er-lrole {{ display: grid; gap: 10px; align-content: start; margin: 0;
  padding: 24px; border: 1px solid {c["rule"]}; border-radius: 16px; background: {c["surface"]}; }}
.er-steps__n {{ display: grid; place-items: center; width: 34px; height: 34px; border-radius: 50%;
  background: {c["primary"]}; color: {c["on_primary"]}; font-weight: 700; }}
.er-steps b, .er-lrole h3 {{ color: {c["text"]}; font-size: 17px; }}
.er-lrole h3 {{ margin: 0; padding: 0; font: 700 20px/1.2 '{FONT_DISPLAY}', sans-serif; }}
.stApp .er-steps p, .stApp .er-lrole p {{ margin: 0; color: {c["muted"]}; line-height: 1.5; }}
.er-lrole__ico {{ display: grid; place-items: center; width: 44px; height: 44px;
  border-radius: 12px; background: var(--rc); color: #ffffff; }}
.er-lrole__ico svg {{ width: 24px; height: 24px; fill: currentColor; }}
.er-lrole ul {{ display: grid; gap: 8px; margin: 4px 0 0; padding: 0; list-style: none; }}
.stApp .er-lrole li {{ display: flex; gap: 10px; margin: 0; padding: 0; color: {c["text"]}; }}
.er-lrole li::before {{ content: "✓"; color: var(--rc); font-weight: 700; }}
{roles}

/* Aufruf zum Registrieren: Karte, Rahmen überall gleich */
.st-key-er_cta {{ margin-bottom: 56px; padding: clamp(24px, 4vw, 40px); align-items: center;
  justify-content: space-between; gap: 20px 32px; flex-wrap: wrap;
  border: 1px solid {c["rule"]}; border-radius: 20px; background: {c["surface"]}; }}
.st-key-er_cta > div {{ width: auto !important; flex: 0 1 auto !important; }}
.er-cta h2 {{ margin: 0 0 6px; padding: 0; color: {c["text"]};
  font: 700 clamp(24px, 3vw, 34px)/1.1 '{FONT_DISPLAY}', sans-serif; letter-spacing: -.02em; }}
.stApp .er-cta p {{ margin: 0; color: {c["muted"]}; }}

@media (max-width: 900px) {{
  .er-lbrand nav {{ display: none; }}
  .er-steps, .er-lroles {{ grid-template-columns: 1fr; }}
  .st-key-er_hero [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]) {{
    flex-direction: column-reverse; }}
  .er-hv {{ width: min(320px, 100%); }}
}}
@media (max-width: 560px) {{
  .er-lbrand .er-lmark span {{ display: none; }}
  .st-key-er_lnav {{ flex-wrap: nowrap; gap: 6px; padding: 10px 14px; }}
  .st-key-er_lnav button {{ padding: 0 10px; min-height: 34px; }}
  .st-key-er_lnav button p {{ font-size: 13px; }}
  .er-hv__card {{ bottom: 5%; padding: 8px 12px 8px 8px; }}
  .er-hv__card small {{ display: none; }}
}}
</style>"""


def _nav() -> None:
    with st.container(key="er_lnav", horizontal=True, vertical_alignment="center"):
        st.markdown(
            '<div class="er-lbrand">'
            '<a class="er-lmark" href="#start" target="_self" aria-label="EagleRadar, nach oben">'
            f"{_logo()}<span><b>Eagle</b>Radar</span></a>"
            '<nav aria-label="Abschnitte">'
            '<a href="#funktionen" target="_self">So funktioniert’s</a>'
            '<a href="#fuer-wen" target="_self">Für wen</a></nav></div>',
            unsafe_allow_html=True,
        )
        with st.container(key="er_theme", width="content"):
            icon = ":material/dark_mode:" if is_dark() else ":material/light_mode:"
            st.toggle(icon, key=DARK_KEY)
        st.button("Anmelden", key="er_nav_login", on_click=go_auth, args=("login",))
        st.button(
            "Registrieren",
            type="primary",
            key="er_nav_register",
            on_click=go_auth,
            args=("register",),
        )


def _hero_visual() -> str:
    markers = "".join(
        f'<span class="er-hv__mk" style="left:{x}%;top:{y}%;'
        f'background:{EVENT_TYPES[key]["color"]};color:{EVENT_TYPES[key]["ink"]}">'
        f"{_icon(EVENT_TYPES[key]['icon'])}{f'<b>{n}</b>' if n else ''}</span>"
        for key, x, y, n in HERO_MARKERS
    )
    hilfe = EVENT_TYPES["hilfepunkt"]
    card = (
        '<div class="er-hv__card">'
        f'<span class="er-gl" style="background:{hilfe["color"]};color:{hilfe["ink"]}">'
        f"{_icon(hilfe['icon'])}</span>"
        "<div><b>Aufzug steht, Menschen sitzen fest</b>"
        "<small>U Onkel Toms Hütte · 5 Meldungen · vor 8 Min</small></div></div>"
    )
    return (
        '<div class="er-hv-wrap" aria-hidden="true"><div class="er-hv">'
        f'<div class="er-hv__rings"></div><div class="er-hv__sweep"></div>{markers}{card}'
        "</div></div>"
    )


def _hero() -> None:
    with st.container(key="er_hero"):
        text, visual = st.columns([1.05, 1], gap="large", vertical_alignment="center")
        with text:
            st.markdown(
                '<span id="start"></span>'
                '<p class="er-eyebrow"><span class="er-live"></span>Lagebild aus Social Media</p>'
                "<h1>Sehen, wo Hilfe gebraucht wird.</h1>"
                '<p class="er-lead">EagleRadar liest öffentliche Beiträge, erkennt Ort und Art '
                "des Ereignisses und zeigt sie Einsatzkräften als Lagekarte. Gleiche Meldungen "
                "werden gebündelt, damit Häufungen sofort auffallen.</p>",
                unsafe_allow_html=True,
            )
            with st.container(key="er_hero_btns", horizontal=True):
                st.button(
                    "Konto erstellen",
                    type="primary",
                    key="er_hero_register",
                    on_click=go_auth,
                    args=("register",),
                )
                st.button("Anmelden", key="er_hero_login", on_click=go_auth, args=("login",))
        with visual:
            st.markdown(_hero_visual(), unsafe_allow_html=True)


def _sections() -> str:
    steps = "".join(
        f'<li><span class="er-steps__n">{i}</span><b>{title}</b><p>{text}</p></li>'
        for i, (title, text) in enumerate(STEPS, start=1)
    )
    roles = "".join(
        f'<div class="er-lrole" data-r="{key}">'
        f'<span class="er-lrole__ico">{_icon(ROLE_ICONS[key])}</span>'
        f"<h3>{title}</h3><p>{text}</p>"
        f"<ul>{''.join(f'<li>{item}</li>' for item in items)}</ul></div>"
        for key, (title, text, items) in ROLE_INFO.items()
    )
    return (
        '<section class="er-lsec" id="funktionen"><h2>In drei Schritten zum Lagebild</h2>'
        f'<ol class="er-steps">{steps}</ol></section>'
        '<section class="er-lsec" id="fuer-wen"><h2>Für wen</h2>'
        f'<div class="er-lroles">{roles}</div></section>'
    )


def _call_to_action() -> None:
    with st.container(key="er_cta", horizontal=True):
        st.markdown(
            '<div class="er-cta"><h2>Bereit fürs Lagebild?</h2>'
            "<p>Konto anlegen, Rolle wählen, loslegen. Das dauert keine Minute.</p></div>",
            unsafe_allow_html=True,
        )
        with st.container(key="er_cta_btns", horizontal=True, width="content"):
            st.button(
                "Jetzt registrieren",
                type="primary",
                key="er_cta_register",
                on_click=go_auth,
                args=("register",),
            )
            st.button(
                "Ich habe schon ein Konto",
                key="er_cta_login",
                on_click=go_auth,
                args=("login",),
            )


def start_page() -> None:
    """Ganze Startseite; Footer wie auf den anderen Seiten."""
    st.markdown(_css(), unsafe_allow_html=True)
    with st.container(key="er_landing"):
        _nav()
        _hero()
        with st.container(key="er_sections"):
            st.markdown(_sections(), unsafe_allow_html=True)
        _call_to_action()
    footer()
