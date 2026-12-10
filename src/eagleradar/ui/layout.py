"""Seitenrahmen wie in Mockup v9: dunkle Menüleiste oben, dunkler Footer unten.

Rechts in der Leiste: Schalter Hell/Dunkel und Profil-Menü mit Name, Rolle und Ausloggen.
"""

from functools import cache
from pathlib import Path

import streamlit as st

from eagleradar.ui.style import (
    ACCENT_INK,
    COLORS,
    COLORS_DARK,
    FONT_BODY,
    FONT_DISPLAY,
    PAGES,
    ROLES,
)

APP_NAME = "EagleRadar"
ASSETS = Path(__file__).parent / "assets"
DARK_KEY = "er_dark"  # Zustand des Schalters in st.session_state
# angemeldete Person: {"username", "name", "role" ("einsatz"/"analyse"), "org"} oder None
USER_KEY = "user"
VIEW_KEY = "er_view"  # ohne Login: "start" (Startseite, FA-18) oder "auth" (Login-Seite, FA-17)

FONTS_URL = (
    "https://fonts.googleapis.com/css2?family=Radio+Canada+Big:wght@500;700"
    "&family=Radio+Canada:wght@400;500;600&display=swap"
)


def _css(c: dict[str, str]) -> str:
    """Alle Styles für Leiste, Footer und Seitenhintergrund mit der Farbpalette c."""
    return f"""
<style>
@import url('{FONTS_URL}');

/* Streamlit-eigene Kopfzeile und Ränder ausblenden, damit unsere Leiste ganz oben sitzt */
header[data-testid="stHeader"] {{ display: none; }}
.block-container, [data-testid="stMainBlockContainer"] {{ padding: 0 20px; max-width: 100%; }}
[data-testid="stElementContainer"]:has(style) {{ display: none; }}

/* Seitenhintergrund und Text (wechselt mit Hell/Dunkel) */
.stApp, [data-testid="stAppViewContainer"] {{
  background: {c["background"]}; color: {c["text"]}; font-family: '{FONT_BODY}', sans-serif;
}}
.stApp p, .stApp li, .stApp label {{ color: {c["text"]}; }}
/* Streamlit-Buttons und aufklappende Menüs passend zu Hell/Dunkel */
.stApp button[kind="secondary"] {{
  background: {c["surface"]}; color: {c["text"]}; border-color: {c["rule"]};
}}
.stApp button[kind="secondary"] p {{ color: {c["text"]}; }}
.stApp button[kind="primary"] p {{ color: {c["on_primary"]}; }}
[data-testid="stPopoverBody"] {{ background: {c["surface"]}; border-color: {c["rule"]}; }}
[data-testid="stPopoverBody"] p {{ color: {c["text"]}; }}
h1, h2, h3 {{ font-family: '{FONT_DISPLAY}', sans-serif; color: {c["text"]} !important; }}

/* Footer immer unten, auch wenn die Seite kurz ist */
[data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"] {{ min-height: 100vh; }}
[data-testid="stElementContainer"]:has(.er-foot) {{ margin-top: auto; padding-top: 32px; }}
[data-testid="stMarkdownContainer"]:has(> .er-nav, > .er-foot) {{ margin-bottom: 0; }}

/* Menüleiste: eine Zeile aus Logo + Menü (HTML) und rechts Schalter + Profil (Streamlit) */
.st-key-er_navbar {{
  background: {c["night"]}; min-height: 60px; margin: 0 -20px 16px; padding: 0 20px;
  width: calc(100% + 40px) !important; max-width: none !important;
  gap: 12px; align-items: center; flex-wrap: nowrap;
}}
.st-key-er_navbar > div {{ width: auto !important; flex: none !important; }}
.st-key-er_navbar > div:first-child {{ flex: 1 1 auto !important; min-width: 0; }}
.er-nav {{ display: flex; align-items: center; gap: 28px; min-height: 60px; }}
.er-nav a, .er-nav a:hover, .er-nav a:visited {{ text-decoration: none !important; }}
.er-logo {{
  display: inline-flex; align-items: center; gap: 10px; flex: none;
  color: {COLORS["night_ink"]} !important;
  --logo: {COLORS["night_ink"]}; --logo-knock: {c["night"]};
}}
.er-logo .logo__mark {{ width: 32px; height: 32px; color: var(--logo); }}
.er-logo__word {{ font: 500 18px/1 '{FONT_DISPLAY}', sans-serif; letter-spacing: -.015em; }}
.er-logo__word b {{ font-weight: 700; }}
.er-links {{ display: flex; gap: 2px; overflow-x: auto; }}
.er-links a {{
  display: inline-flex; align-items: center; gap: 8px; height: 40px; padding: 0 12px;
  border-radius: 8px; color: {COLORS["night_muted"]} !important; font-weight: 600;
  font-size: 14px; white-space: nowrap;
}}
.er-links a:hover {{ color: {COLORS["night_ink"]} !important; }}
.er-links a.active {{ background: {c["night_active"]}; color: {COLORS["night_ink"]} !important; }}
.er-links a svg {{ width: 17px; height: 17px; }}
.er-num {{
  min-width: 22px; padding: 0 6px; border-radius: 999px; background: {c["amber"]};
  color: {COLORS["amber_ink"]}; font-size: 12px; line-height: 20px; text-align: center;
}}

/* Schalter Hell/Dunkel: Pille mit Rand wie im Mockup, Bahn und Icon mittig */
.st-key-er_theme {{
  height: 36px !important; min-height: 36px; padding: 0 12px; box-sizing: border-box;
  border: 1px solid #37555f; border-radius: 999px;
  display: flex; flex-direction: row; align-items: center; justify-content: center;
}}
.st-key-er_theme [data-testid="stElementContainer"],
.st-key-er_theme [data-testid="stCheckbox"] {{ display: flex; align-items: center; height: 100%; }}
.st-key-er_theme label {{
  display: flex; align-items: center; gap: 8px; height: 100%; margin: 0; padding: 0;
  min-height: 0;
}}
.st-key-er_theme label > div:not([data-testid]) {{
  margin: 0; background-color: #37555f; align-self: center;
}}
.st-key-er_theme label:has(input:checked) > div:not([data-testid]) {{
  background-color: {c["primary"]};
}}
.st-key-er_theme [data-testid="stWidgetLabel"] {{
  display: flex; align-items: center; height: 18px; margin: 0; padding: 0; min-height: 0;
}}
.st-key-er_theme [data-testid="stWidgetLabel"] p {{
  display: flex; align-items: center; margin: 0; line-height: 1;
  color: {COLORS["night_muted"]} !important; font-size: 18px;
}}
.st-key-er_theme [data-testid="stWidgetLabel"] span[role="img"] {{
  display: block; line-height: 1; vertical-align: middle;
}}

/* Profil: runder Avatar mit Initialen, Menü klappt beim Klick auf */
.stApp .st-key-er_profile [data-testid="stPopoverButton"] {{
  width: 38px; height: 38px; min-height: 38px; padding: 0; border: 0; border-radius: 50%;
  display: flex; align-items: center; justify-content: center;
  background: var(--er-accent, {c["primary"]}); box-shadow: 0 0 0 2px {COLORS["night_rule"]};
}}
/* Inhalt des Avatars: nur die Initialen, exakt in der Mitte */
.st-key-er_profile [data-testid="stPopoverButton"] > div {{
  width: 100%; height: 100%; margin: 0; padding: 0; gap: 0;
  display: flex; align-items: center; justify-content: center;
}}
.st-key-er_profile [data-testid="stPopoverButton"] > div > div[aria-hidden="true"] {{
  display: none;
}}
.st-key-er_profile [data-testid="stPopoverButton"] [data-testid="stMarkdownContainer"] {{
  display: flex; align-items: center; justify-content: center;
}}
.stApp .st-key-er_profile [data-testid="stPopoverButton"] p {{
  margin: 0; line-height: 1; letter-spacing: .02em;
  color: var(--er-accent-ink, #ffffff) !important; font-weight: 700; font-size: 13px;
}}
/* Menüeinträge ohne Rahmen, linksbündig wie im Mockup */
[data-testid="stPopoverBody"]:has(.st-key-er_umenu) {{
  padding: 6px; min-width: 232px; border-radius: 12px;
}}
.st-key-er_umenu {{ gap: 0; }}
.st-key-er_umenu [data-testid="stElementContainer"] {{ margin: 0; }}
.st-key-er_umenu button {{
  justify-content: flex-start; border: 0 !important; background: none !important;
  min-height: 40px; height: 40px; padding: 0 10px; border-radius: 6px; box-shadow: none;
}}
.st-key-er_umenu button:hover {{ background: {c["background"]} !important; }}
.st-key-er_logout {{ border-top: 1px solid {c["rule"]}; margin-top: 4px; padding-top: 4px; }}
.st-key-er_umenu button p {{ font-size: 16px; font-weight: 500; }}
.st-key-er_umenu button [data-testid="stIconMaterial"] {{ color: {c["muted"]}; margin-right: 6px; }}
.st-key-er_umenu button > div {{ justify-content: flex-start; width: 100%; }}
.st-key-er_umenu [data-testid="stMarkdownContainer"] {{ margin-bottom: 0; }}
.er-umenu-head {{ display: grid; gap: 6px; padding: 10px 10px 8px; }}
.er-umenu-head b {{ color: {c["text"]}; }}
.er-rbadge {{
  justify-self: start; padding: 1px 8px; border-radius: 4px; font-size: 12px; font-weight: 600;
  background: var(--er-accent-soft, {c["ultra_soft"]}); color: var(--er-accent, {c["primary"]});
}}
.st-key-er_logout button p,
.st-key-er_logout button [data-testid="stIconMaterial"] {{ color: {c["mark"]} !important; }}

/* Keine Link-Symbole an Überschriften (Streamlit setzt sie sonst automatisch) */
[data-testid="stHeaderActionElements"] {{ display: none !important; }}

/* Footer */
.er-foot {{
  background: {c["night"]}; color: {COLORS["night_muted"]}; font-size: 13px;
  margin: 0 -20px; padding: 0 20px;
}}
.er-foot > div {{
  display: flex; flex-wrap: wrap; justify-content: space-between; gap: 8px 24px;
  padding: 22px 0 28px; border-top: 1px solid {COLORS["night_rule"]};
}}
</style>
"""


@cache
def _svg(name: str) -> str:
    """SVG aus ui/assets lesen (Logo und Menü-Icons aus dem Mockup)."""
    return (ASSETS / f"{name}.svg").read_text(encoding="utf-8").strip()


def is_dark() -> bool:
    """True, wenn der Schalter auf Dunkel steht."""
    return bool(st.session_state.get(DARK_KEY, False))


def setup_page(title: str = APP_NAME) -> None:
    """Muss als erster Streamlit-Aufruf jeder Seite stehen."""
    st.set_page_config(page_title=title, page_icon="🦅", layout="wide")
    colors = {**COLORS, **COLORS_DARK} if is_dark() else COLORS
    st.markdown(_css(colors), unsafe_allow_html=True)


def initials(name: str) -> str:
    """Initialen für den Avatar, z. B. "Georgii Smotrikovskii" -> "GS"."""
    return "".join(p[0] for p in name.split()[:2]).upper() or "?"


def role_badge(user: dict) -> str:
    """Text der Rollen-Marke, z. B. "Einsatzkraft, Feuerwehr" oder "Analyst:in"."""
    label = ROLES[user["role"]]["label"]
    return f"{label}, {user['org']}" if user.get("org") else label


def _role_css(role: str) -> str:
    """Akzentfarben der Rolle als CSS-Variablen (Avatar und Rollen-Marke)."""
    mode = "dark" if is_dark() else "light"
    r = ROLES[role]
    return (
        f"<style>:root {{ --er-accent: {r['accent'][mode]};"
        f" --er-accent-soft: {r['accent_soft'][mode]}; --er-accent-ink: {ACCENT_INK[mode]}; }}"
        "</style>"
    )


def _logout() -> None:
    st.session_state[USER_KEY] = None
    st.session_state[VIEW_KEY] = "start"  # wie im Mockup: nach dem Abmelden zur Startseite


def header(active: str = "karte", counts: dict[str, int] | None = None) -> None:
    """Menüleiste wie im Mockup.

    active: Schlüssel der aktuellen Seite aus style.PAGES, z. B. "karte".
    counts: Zahl im orangen Kreis neben einem Menüpunkt, z. B. {"pruefen": 10}.
    Die angemeldete Person steht in st.session_state["user"]. Ihre Rolle bestimmt die Menüpunkte
    (Einsatzkraft: Lagekarte und So funktioniert's) und die Akzentfarbe. Ohne Person: nur Logo.
    """
    counts = counts or {}
    user = st.session_state.get(USER_KEY)
    visible = ROLES[user["role"]]["pages"] if user else []
    links = []
    for key, label, path in PAGES:
        if key not in visible:
            continue
        css = ' class="active"' if key == active else ""
        num = f'<span class="er-num">{counts[key]}</span>' if counts.get(key) else ""
        icon = _svg("icon_" + key)
        links.append(f'<a href="{path}" target="_self"{css}>{icon}<span>{label}</span>{num}</a>')

    with st.container(key="er_navbar", horizontal=True):
        st.markdown(
            f'<div class="er-nav">'
            f'<a class="er-logo" href="/" target="_self">{_svg("logo")}'
            f'<span class="er-logo__word"><b>Eagle</b>Radar</span></a>'
            f'<nav class="er-links">{"".join(links)}</nav></div>',
            unsafe_allow_html=True,
        )
        with st.container(key="er_theme", width="content"):
            icon = ":material/dark_mode:" if is_dark() else ":material/light_mode:"
            st.toggle(icon, key=DARK_KEY)

        if user:
            st.markdown(_role_css(user["role"]), unsafe_allow_html=True)
            with (
                st.container(key="er_profile", width="content"),
                st.popover(initials(user["name"])),
                st.container(key="er_umenu"),
            ):
                st.markdown(
                    f'<div class="er-umenu-head"><b>{user["name"]}</b>'
                    f'<span class="er-rbadge">{role_badge(user)}</span></div>',
                    unsafe_allow_html=True,
                )
                # Profilseite ist ein eigenes Thema, kommt später
                if st.button(":material/person: Mein Profil", width="stretch"):
                    st.toast("Die Profilseite folgt.")
                st.button(
                    ":material/logout: Ausloggen",
                    key="er_logout",
                    on_click=_logout,
                    width="stretch",
                )


def footer() -> None:
    """Dunkler Footer wie auf der Startseite des Mockups."""
    st.markdown(
        '<footer class="er-foot"><div>'
        "<span>EagleRadar, Demonstrator im Wirtschaftsinformatik-Projekt, "
        "Universität Potsdam</span>"
        "<span>Straßen: © OpenStreetMap-Mitwirkende (ODbL)</span>"
        "<span>Nur öffentliche Beiträge, Nutzernamen pseudonymisiert</span>"
        "</div></footer>",
        unsafe_allow_html=True,
    )
