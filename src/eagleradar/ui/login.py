"""Login-Seite wie in Mockup v7: Radar im Hintergrund, Logo, Karte mit Anmelden und Registrieren.

Eigene schlanke Kopfzeile (zurück zur Startseite, Hell/Dunkel) statt der Menüleiste der App.
Die Rolle wählt man nur bei der Registrierung, beim Login nicht (FA-17).
Nach Erfolg steht die Person in st.session_state["user"]; app.py zeigt dann die Lagekarte.
"""

from functools import cache

import psycopg
import streamlit as st

from eagleradar import auth, db
from eagleradar.ui.layout import ASSETS, DARK_KEY, USER_KEY, VIEW_KEY, is_dark
from eagleradar.ui.style import COLORS, COLORS_DARK, FONT_BODY, FONT_DISPLAY, ROLES

MODE_KEY = "er_auth_mode"  # "login" oder "register"; die Startseite (FA-18) wählt den Reiter
ROLE_KEY = "er_reg_role"
MODES = {"login": "Anmelden", "register": "Registrieren"}
ROLE_CARDS = {
    "einsatz": (
        ":material/local_fire_department:",
        "Ich will schnell sehen, wo Hilfe gebraucht wird.",
    ),
    "analyse": (":material/bar_chart:", "Ich prüfe Meldungen und halte das Lagebild sauber."),
}
TAGLINE = "Hinweise aus Social Media, als Lagekarte für den Einsatz."

SCHEMA_HINT = (
    "Die Tabelle für Konten fehlt. Einmal ausführen: "
    "`docker exec -i eagleradar-db psql -U eagleradar -d eagleradar < db/schema.sql`"
)
DB_HINT = "Die Datenbank ist nicht erreichbar. Starten mit: `docker compose up -d`"


def go_auth(mode: str) -> None:
    """Login-Seite mit Reiter "login" oder "register" öffnen (Knöpfe der Startseite)."""
    st.session_state[VIEW_KEY] = "auth"
    st.session_state[MODE_KEY] = mode


def go_start() -> None:
    """Zurück zur Startseite."""
    st.session_state[VIEW_KEY] = "start"


@cache
def _logo() -> str:
    return (ASSETS / "logo.svg").read_text(encoding="utf-8").strip()


def _css() -> str:
    mode = "dark" if is_dark() else "light"
    c = {**COLORS, **COLORS_DARK} if is_dark() else COLORS
    field_bg = "#f6f9f9" if mode == "light" else "#0a1d24"
    field_rule = "#c3d2d6" if mode == "light" else "#2b4c57"
    tile_bg = "#e4ecee" if mode == "light" else "#143039"
    card = f".st-key-{ROLE_KEY} [role='radiogroup'] > div"
    roles = "".join(
        f"{card}:nth-child({i}) {{ --rc: {ROLES[key]['accent'][mode]};"
        f" --rc-soft: {ROLES[key]['accent_soft'][mode]}; }}"
        for i, key in enumerate(auth.ROLE_KEYS, start=1)
    )
    return f"""<style>
/* Seite: ohne Menüleiste, Radar ruhig im Hintergrund */
[data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"] {{ min-height: 0; }}
[data-testid="stElementContainer"]:has(.er-auth-bg) {{ height: 0; margin: 0; }}
.er-auth-bg {{ position: fixed; inset: 0; z-index: 0; pointer-events: none; overflow: hidden;
  background: radial-gradient(circle at 50% 46%, transparent 0 160px, {c["rule"]} 161px 162px,
    transparent 163px 320px, {c["rule"]} 321px 322px, transparent 323px 500px,
    {c["rule"]} 501px 502px, transparent 503px); }}
.er-auth-bg::after {{ content: ""; position: absolute; left: 50%; top: 46%; width: 1000px;
  height: 1000px; translate: -50% -50%; border-radius: 50%;
  background: conic-gradient(from 0deg, transparent 0 300deg,
    color-mix(in oklab, {c["primary"]} 9%, transparent) 360deg);
  animation: er-sweep 10s linear infinite; }}
@keyframes er-sweep {{ to {{ rotate: 360deg; }} }}
@media (prefers-reduced-motion: reduce) {{ .er-auth-bg::after {{ animation: none; }} }}
.st-key-er_authtop, .st-key-er_auth_inner {{ position: relative; z-index: 1; }}

/* Kopfzeile: links zurück zur Startseite, rechts Hell/Dunkel */
.st-key-er_authtop {{ padding: 14px 12px 0; justify-content: space-between; align-items: center; }}
.st-key-er_authtop > div {{ width: auto !important; flex: none !important; }}
.st-key-er_back button {{ border: 0 !important; background: none !important; box-shadow: none;
  padding: 8px 12px 8px 6px; min-height: 0; border-radius: 8px; }}
.st-key-er_back button:hover {{ background: {c["surface"]} !important; }}
.st-key-er_back button p, .st-key-er_back button [data-testid="stIconMaterial"] {{
  color: {c["text"]} !important; font-weight: 600; font-size: 15px; }}
.st-key-er_authtop .st-key-er_theme {{ border-color: {c["rule"]}; background: {c["surface"]}; }}
.st-key-er_authtop .st-key-er_theme [data-testid="stWidgetLabel"] p {{
  color: {c["muted"]} !important; }}

/* Spalte in der Mitte: Logo, Slogan, Karte */
.st-key-er_auth_inner {{ width: min(460px, 100%) !important; margin: 4vh auto 40px; gap: 0; }}
.er-brand {{ display: flex; align-items: center; justify-content: center; gap: 12px;
  color: {c["primary"]}; --logo-knock: {c["background"]}; }}
.er-brand .logo__mark {{ width: 56px; height: 56px; }}
.er-brand span {{ font: 500 34px/1 '{FONT_DISPLAY}', sans-serif; letter-spacing: -.02em;
  color: {c["text"]}; }}
.er-brand b {{ font-weight: 700; }}
.stApp p.er-tagline {{ margin: 16px 0 28px; text-align: center; color: {c["muted"]};
  font-size: 16px; }}
.stApp p.er-foot-note {{ margin: 20px 0 0; text-align: center; color: {c["muted"]};
  font-size: 12.5px; }}

.st-key-er_auth {{ background: {c["surface"]}; border: 1px solid {c["rule"]}; border-radius: 18px;
  padding: 26px 28px 28px; gap: 16px;
  box-shadow: 0 1px 2px rgb(7 35 44 / .06), 0 14px 32px -12px rgb(7 35 44 / .28); }}
.st-key-er_auth, .st-key-er_auth p, .st-key-er_auth input {{
  font-family: '{FONT_BODY}', sans-serif; }}
.st-key-er_auth [data-testid="stWidgetLabel"] p {{ color: {c["text"]}; font-size: 14px;
  font-weight: 600; }}
.st-key-er_auth [data-testid="stCaptionContainer"] p {{ color: {c["muted"]}; }}
.st-key-er_auth [data-testid="InputInstructions"] {{ display: none; }}
.st-key-er_auth [data-testid="stForm"] {{ padding: 0; border: 0; }}
.st-key-er_auth [data-testid="stHorizontalBlock"] {{ gap: 14px; }}

/* Reiter Anmelden / Registrieren: Text mit Unterstrich, keine Kästen */
.st-key-{MODE_KEY} [role="radiogroup"] {{ gap: 0; border-bottom: 1px solid {c["rule"]}; }}
.st-key-{MODE_KEY} button[role="radio"] {{ flex: 1; height: 46px; border: 0 !important;
  border-radius: 0; background: none !important; box-shadow: none; }}
.st-key-{MODE_KEY} button[role="radio"] p {{ color: {c["muted"]}; font-size: 16px;
  font-weight: 600; }}
.st-key-{MODE_KEY} button[aria-checked="true"] {{
  box-shadow: inset 0 -2px 0 {c["primary"]} !important; }}
.st-key-{MODE_KEY} button[aria-checked="true"] p {{ color: {c["primary"]}; }}

/* Eingabefelder: gleicher Rahmen an allen Seiten, Abstand zum Text */
.st-key-er_auth [data-testid="stTextInputRootElement"],
.st-key-er_auth [data-testid="stSelectbox"] [role="group"] {{
  min-height: 46px; background: {field_bg}; border: 1px solid {field_rule}; border-radius: 10px;
  cursor: text; }}
/* Das eigentliche Eingabefeld füllt den ganzen Rahmen: Klick bis an den Rand wählt es aus */
.st-key-er_auth [data-testid="stTextInputRootElement"] > div {{ align-self: stretch;
  padding: 0; }}
.st-key-er_auth [data-testid="stTextInputRootElement"] {{ overflow: hidden; }}
.st-key-er_auth [data-testid="stTextInputRootElement"] input {{ height: 44px; border-radius: 0; }}
.st-key-er_auth [data-testid="stSelectbox"] [role="group"] {{ cursor: pointer; }}
.st-key-er_auth [data-testid="stTextInputRootElement"]:focus-within,
.st-key-er_auth [data-testid="stSelectbox"] [role="group"]:focus-within {{
  border-color: {c["primary"]}; box-shadow: 0 0 0 3px {c["ultra_soft"]}; }}
.st-key-er_auth input {{ padding: 0 14px; font-size: 15px; color: {c["text"]};
  -webkit-text-fill-color: {c["text"]}; background: transparent; }}
.st-key-er_auth [data-testid="stSelectbox"] [role="group"] * {{ color: {c["text"]};
  -webkit-text-fill-color: {c["text"]}; background: transparent; font-size: 15px; }}
.st-key-er_auth input::placeholder {{ color: {c["muted"]}; -webkit-text-fill-color: {c["muted"]}; }}
.st-key-er_auth [data-testid="stTextInputRootElement"] button {{ background: transparent; }}
.st-key-er_auth [data-testid="stTextInputRootElement"] button svg {{ fill: {c["muted"]}; }}

/* Knopf zum Absenden */
.st-key-er_auth button[kind^="primary"] {{ min-height: 48px; margin-top: 6px; border-radius: 10px;
  background: {c["primary"]}; border: 1px solid {c["primary"]}; }}
.st-key-er_auth button[kind^="primary"] p {{ color: {c["on_primary"]}; font-size: 16px;
  font-weight: 600; }}
.stApp p.er-hint {{ margin: 2px 0 0; text-align: center; color: {c["muted"]}; font-size: 13px;
  line-height: 1.7; }}
.er-hint code {{ padding: 1px 6px; border-radius: 4px; background: {tile_bg}; color: {c["text"]};
  font-size: 12.5px; }}
.st-key-er_auth [data-testid="stAlert"] p {{ font-size: 14px; }}

/* Rollen als Karten mit Symbol; Rahmen überall gleich dick, ausgewählt mit leichtem Verlauf */
.st-key-{ROLE_KEY} [data-testid="stWidgetLabel"] {{ margin-bottom: 4px; }}
.st-key-{ROLE_KEY} [role="radiogroup"] {{ display: grid; gap: 10px; width: 100%; }}
{card} {{ user-select: none; cursor: pointer; position: relative; min-height: 70px;
  padding: 14px 16px 14px 70px; margin: 0;
  display: flex; flex-direction: column; justify-content: center; gap: 2px;
  border: 2px solid {c["rule"]}; border-radius: 14px; background: {c["surface"]};
  transition: border-color .15s, background .15s; }}
{card}:hover {{ border-color: {field_rule}; }}
{card} label {{ position: static; margin: 0; padding: 0; cursor: pointer; }}
{card} label::after {{ content: ""; position: absolute; inset: 0; border-radius: 12px; }}
{card} label > div > div:first-child {{ display: none; }}
{card} label p {{ margin: 0; font-size: 16px; font-weight: 600; color: {c["text"]}; }}
{card} [role="img"] {{ position: absolute; left: 16px; top: 50%; translate: 0 -50%;
  width: 40px; height: 40px; border-radius: 11px; background: {tile_bg}; color: {c["muted"]};
  /* Streamlit setzt display und line-height direkt am Element, daher !important */
  display: flex !important; align-items: center; justify-content: center;
  font-size: 22px !important; line-height: 1 !important; text-align: center; }}
{card} [data-testid="stRadioCaption"] {{ margin: 0; padding: 0; pointer-events: none; }}
{card} [data-testid="stRadioCaption"] p {{ margin: 0; font-size: 13.5px; line-height: 1.4;
  color: {c["muted"]}; }}
{card}[data-selected="true"] {{ border-color: transparent;
  background: linear-gradient(135deg, var(--rc-soft), {c["surface"]} 85%) padding-box,
    linear-gradient(135deg, var(--rc), color-mix(in oklab, var(--rc) 35%, {c["surface"]}))
    border-box; }}
{card}[data-selected="true"] [role="img"] {{ background: var(--rc); color: #ffffff; }}
{roles}
</style>"""


def _seed_demo_users() -> str | None:
    """Demo-Konten einmal pro Sitzung anlegen. Gibt einen Hinweis zurück, wenn das nicht geht."""
    if st.session_state.get("er_demo_ok"):
        return None
    try:
        with db.connect(connect_timeout=5) as conn:
            auth.ensure_demo_users(conn)
    except psycopg.errors.UndefinedTable:
        return SCHEMA_HINT
    except psycopg.Error:
        return DB_HINT
    st.session_state["er_demo_ok"] = True
    return None


def _sign_in(user: dict) -> None:
    st.session_state[USER_KEY] = user
    st.rerun()


def _top_bar() -> None:
    with st.container(key="er_authtop", horizontal=True, vertical_alignment="center"):
        st.button("Startseite", icon=":material/chevron_left:", key="er_back", on_click=go_start)
        with st.container(key="er_theme", width="content"):
            icon = ":material/dark_mode:" if is_dark() else ":material/light_mode:"
            st.toggle(icon, key=DARK_KEY)


def _login_form(msg) -> None:
    with st.form("er_login", border=False):
        username = st.text_input(
            "Benutzername",
            key="er_login_user",
            placeholder="mein_benutzername",
            autocomplete="username",
        )
        password = st.text_input(
            "Passwort",
            type="password",
            key="er_login_pass",
            placeholder="••••••••",
            autocomplete="current-password",
        )
        sent = st.form_submit_button(
            "Anmelden", type="primary", width="stretch", key="er_login_submit"
        )
    st.markdown(
        '<p class="er-hint">Demo: <code>einsatz</code> für Einsatzkraft, <code>analyse</code>'
        f" für Analyst:in, Passwort <code>{auth.DEMO_PASSWORD}</code></p>",
        unsafe_allow_html=True,
    )
    if not sent:
        return
    if not username.strip() or not password:
        msg.error("Bitte Benutzername und Passwort eingeben.")
        return
    try:
        with db.connect(connect_timeout=5) as conn:
            user = auth.authenticate(conn, username, password)
    except psycopg.errors.UndefinedTable:
        msg.error(SCHEMA_HINT)
        return
    except psycopg.Error:
        msg.error(DB_HINT)
        return
    if user is None:
        msg.error("Benutzername oder Passwort ist falsch.")
        return
    _sign_in(user)


def _register_form(msg) -> None:
    # Ohne st.form: so erscheint das Feld Organisation sofort, wenn man die Rolle wechselt
    first_col, last_col = st.columns(2)
    first = first_col.text_input(
        "Vorname", key="er_reg_first", placeholder="Vorname", autocomplete="given-name"
    )
    last = last_col.text_input(
        "Nachname", key="er_reg_last", placeholder="Nachname", autocomplete="family-name"
    )
    username = st.text_input(
        "Benutzername", key="er_reg_user", placeholder="mein_benutzername", autocomplete="username"
    )
    pass_col, repeat_col = st.columns(2)
    password = pass_col.text_input(
        "Passwort",
        type="password",
        key="er_reg_pass",
        placeholder=f"mind. {auth.MIN_PASSWORD} Zeichen",
        autocomplete="new-password",
    )
    repeat = repeat_col.text_input(
        "Bestätigen",
        type="password",
        key="er_reg_repeat",
        placeholder="••••••••",
        autocomplete="new-password",
    )
    role = st.radio(
        "Ich nutze EagleRadar als:",
        auth.ROLE_KEYS,
        format_func=lambda key: f"{ROLE_CARDS[key][0]} {ROLES[key]['label']}",
        captions=[ROLE_CARDS[key][1] for key in auth.ROLE_KEYS],
        key=ROLE_KEY,
    )
    org = None
    if role == "einsatz":
        org = st.selectbox(
            "Organisation",
            auth.ORGANISATIONS,
            index=None,
            placeholder="Bitte wählen",
            key="er_reg_org",
        )
    if not st.button("Konto erstellen", type="primary", width="stretch", key="er_reg_submit"):
        return
    if not first.strip() or not last.strip():
        msg.error("Bitte gib Vor- und Nachnamen ein.")
        return
    name = f"{first.strip()} {last.strip()}"
    try:
        auth.validate_registration(username, name, password, repeat, role, org)
        with db.connect(connect_timeout=5) as conn:
            user = auth.register(conn, username, name, password, repeat, role, org)
    except auth.AuthError as exc:
        msg.error(str(exc))
        return
    except psycopg.errors.UndefinedTable:
        msg.error(SCHEMA_HINT)
        return
    except psycopg.Error:
        msg.error(DB_HINT)
        return
    _sign_in(user)


def login_page() -> None:
    """Ganze Seite: Kopfzeile, Logo mit Slogan, Karte mit Reitern Anmelden / Registrieren."""
    st.markdown(_css(), unsafe_allow_html=True)
    st.markdown('<div class="er-auth-bg" aria-hidden="true"></div>', unsafe_allow_html=True)
    _top_bar()
    with st.container(key="er_auth_inner"):
        st.markdown(
            f'<div class="er-brand">{_logo()}<span><b>Eagle</b>Radar</span></div>'
            f'<p class="er-tagline">{TAGLINE}</p>',
            unsafe_allow_html=True,
        )
        with st.container(key="er_auth"):
            st.session_state.setdefault(MODE_KEY, "login")
            mode = st.segmented_control(
                "Zugang",
                list(MODES),
                format_func=MODES.get,
                required=True,
                key=MODE_KEY,
                label_visibility="collapsed",
                width="stretch",
            )
            msg = st.empty()  # Fehlermeldungen direkt unter den Reitern, wie im Mockup
            problem = _seed_demo_users()
            if problem:
                msg.warning(problem)
            if mode == "register":
                _register_form(msg)
            else:
                _login_form(msg)
        st.markdown(
            '<p class="er-foot-note">Nur öffentliche Beiträge · '
            "Nutzernamen werden pseudonymisiert</p>",
            unsafe_allow_html=True,
        )
