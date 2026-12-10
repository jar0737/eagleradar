"""The whole app, run with Streamlit's AppTest. Posts come from data/sample, not the database.

Login (FA-17): the database functions in eagleradar.auth are replaced, so no database is needed.
"""

import contextlib
from pathlib import Path

import pandas as pd
import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from eagleradar import auth
from eagleradar.ingest.import_posts import DATA_FILE, read_posts
from eagleradar.ui.data import POST_COLUMNS
from eagleradar.ui.layout import USER_KEY, VIEW_KEY

APP = Path(__file__).resolve().parents[1] / "src" / "eagleradar" / "app.py"


def sample_posts() -> pd.DataFrame:
    posts, _ = read_posts(DATA_FILE)
    frame = pd.DataFrame(posts).rename(columns={"id": "source_post_id"})
    frame["id"] = range(1, len(frame) + 1)
    frame["event_type"] = None
    frame["author_pseudonym"] = None
    # Jeder zweite Beitrag hat einen Ort, die anderen keinen
    frame["place_status"] = ["placed" if i % 2 == 0 else "no_mention" for i in range(len(frame))]
    placed = frame["place_status"] == "placed"
    frame["place"] = frame["text"].where(placed, None).str[:20]
    frame["lat"] = [52.43 + i / 1000 if ok else None for i, ok in enumerate(placed)]
    frame["lon"] = [13.26 + i / 1000 if ok else None for i, ok in enumerate(placed)]
    frame["created_at"] = pd.to_datetime(frame["created_at"], utc=True)
    return frame[POST_COLUMNS]


TOM = {"username": "einsatz", "name": "Tom Becker", "role": "einsatz", "org": "Feuerwehr"}
MIRA = {"username": "analyse", "name": "Mira Lehmann", "role": "analyse", "org": ""}


def run_app(
    monkeypatch, posts: pd.DataFrame, user: dict | None = TOM, view: str | None = None
) -> AppTest:
    monkeypatch.setattr("eagleradar.db.connect", lambda **kwargs: contextlib.nullcontext())
    monkeypatch.setattr("eagleradar.ui.data.load_posts", lambda conn: posts)
    monkeypatch.setattr("eagleradar.auth.ensure_demo_users", lambda conn: None)
    st.cache_data.clear()
    app = AppTest.from_file(str(APP), default_timeout=30)
    app.session_state[USER_KEY] = user
    if view:
        app.session_state[VIEW_KEY] = view
    app.run()
    assert not app.exception, app.exception
    return app


@pytest.fixture
def app(monkeypatch) -> AppTest:
    return run_app(monkeypatch, sample_posts())


def caption(app: AppTest) -> str:
    return next(c.value for c in app.caption if "Meldungen" in c.value)


def map_markers(app: AppTest) -> int:
    # st_folium ist eine eigene Komponente; AppTest kennt nur ihre Argumente
    (component,) = (e for e in app.get("component_instance"))
    return component.proto.json_args.count("L.marker(")


def test_map_page_shows_all_posts(app):
    assert caption(app) == "84 von 84 Meldungen: 42 auf der Karte, 42 ohne Ort"
    assert map_markers(app) == 42
    assert len(app.dataframe[0].value) == 42
    assert app.subheader[0].value == "Ohne Ort (42)"


def test_source_filter_changes_the_list(app):
    app.checkbox(key="flt_src_reddit").uncheck().run()
    shown = int(caption(app).split()[0])
    assert 0 < shown < 84
    # FA-12: Karte und Liste zusammen ergeben immer alle gezeigten Meldungen
    assert map_markers(app) + len(app.dataframe[0].value) == shown


def test_empty_database_explains_the_import(monkeypatch):
    app = run_app(monkeypatch, sample_posts().iloc[0:0])
    assert "import_posts" in app.info[0].value


# --- Login und Registrierung (FA-17) ---


@pytest.fixture
def signed_out(monkeypatch) -> AppTest:
    accounts = {"einsatz": ("demo1234", TOM)}

    def authenticate(conn, username, password):
        found = accounts.get(auth.normalize_username(username))
        return found[1] if found and found[0] == password else None

    def register(conn, username, name, password, repeat, role, org=None):
        auth.validate_registration(username, name, password, repeat, role, org)
        if auth.normalize_username(username) in accounts:
            raise auth.AuthError("Diesen Benutzernamen gibt es schon.")
        return {"username": username, "name": name, "role": role, "org": org or ""}

    monkeypatch.setattr("eagleradar.auth.authenticate", authenticate)
    monkeypatch.setattr("eagleradar.auth.register", register)
    return run_app(monkeypatch, sample_posts(), user=None, view="auth")


def nav_links(app: AppTest) -> str:
    return next(m.value for m in app.markdown if 'class="er-nav"' in m.value)


def test_signed_out_sees_the_login_page_without_menu(signed_out):
    assert signed_out.text_input(key="er_login_user")
    assert signed_out.text_input(key="er_login_pass")
    assert not signed_out.get("component_instance")  # keine Karte ohne Login
    assert not any('class="er-nav"' in m.value for m in signed_out.markdown)  # keine Menüleiste
    page = " ".join(m.value for m in signed_out.markdown)
    assert "Startseite" in page and "Hinweise aus Social Media" in page


def test_login_then_logout_ends_on_start_page(signed_out):
    signed_out.text_input(key="er_login_user").input("einsatz")
    signed_out.text_input(key="er_login_pass").input("demo1234")
    signed_out.button(key="er_login_submit").click().run()
    signed_out.button(key="er_logout").click().run()
    assert "Sehen, wo Hilfe gebraucht wird." in page_text(signed_out)


def test_login_shows_the_map(signed_out):
    signed_out.text_input(key="er_login_user").input("Einsatz")
    signed_out.text_input(key="er_login_pass").input("demo1234")
    signed_out.button(key="er_login_submit").click().run()
    assert signed_out.session_state[USER_KEY] == TOM
    assert caption(signed_out).startswith("84 von 84")


def test_wrong_password_is_explained(signed_out):
    signed_out.text_input(key="er_login_user").input("einsatz")
    signed_out.text_input(key="er_login_pass").input("falsch")
    signed_out.button(key="er_login_submit").click().run()
    assert signed_out.session_state[USER_KEY] is None
    assert "falsch" in signed_out.error[0].value


def test_empty_login_asks_for_input(signed_out):
    signed_out.button(key="er_login_submit").click().run()
    assert "Bitte Benutzername und Passwort" in signed_out.error[0].value


def open_register(app: AppTest, role: str) -> AppTest:
    app.button_group(key="er_auth_mode").set_value("register").run()
    app.radio(key="er_reg_role").set_value(role).run()
    return app


def fill_register(app: AppTest, first: str, last: str, username: str) -> None:
    app.text_input(key="er_reg_first").input(first)
    app.text_input(key="er_reg_last").input(last)
    app.text_input(key="er_reg_user").input(username)
    app.text_input(key="er_reg_pass").input("sicher-123")
    app.text_input(key="er_reg_repeat").input("sicher-123")


def submit_register(app: AppTest) -> None:
    app.button(key="er_reg_submit").click().run()


def test_register_shows_einsatzkraft_first(signed_out):
    signed_out.button_group(key="er_auth_mode").set_value("register").run()
    assert signed_out.radio(key="er_reg_role").value == "einsatz"  # wie im Mockup vorausgewählt
    assert signed_out.selectbox(key="er_reg_org")


def test_register_as_analyst_signs_in(signed_out):
    app = open_register(signed_out, "analyse")
    assert not app.selectbox  # Organisation nur für Einsatzkräfte
    fill_register(app, "Neu", "Nutzerin", "neu.nutzerin")
    submit_register(app)
    assert app.session_state[USER_KEY]["name"] == "Neu Nutzerin"
    assert app.session_state[USER_KEY]["role"] == "analyse"
    assert "Zu prüfen" in nav_links(app)  # Analyst:innen sehen mehr Menüpunkte


def test_register_as_einsatzkraft_needs_organisation(signed_out):
    app = open_register(signed_out, "einsatz")
    fill_register(app, "Tom", "B", "tom.b")
    submit_register(app)
    assert "Organisation" in app.error[0].value
    app.selectbox(key="er_reg_org").set_value("THW")
    submit_register(app)
    assert app.session_state[USER_KEY]["org"] == "THW"
    assert "Zu prüfen" not in nav_links(app)


def test_register_needs_first_and_last_name(signed_out):
    app = open_register(signed_out, "analyse")
    fill_register(app, "Nur", "  ", "nur.vorname")
    submit_register(app)
    assert "Vor- und Nachnamen" in app.error[0].value


def test_taken_username_is_explained(signed_out):
    app = open_register(signed_out, "analyse")
    fill_register(app, "Noch", "ein Tom", "einsatz")
    submit_register(app)
    assert "gibt es schon" in app.error[0].value
    assert app.session_state[USER_KEY] is None


def test_menu_depends_on_role(monkeypatch):
    einsatz = nav_links(run_app(monkeypatch, sample_posts(), user=TOM))
    analyse = nav_links(run_app(monkeypatch, sample_posts(), user=MIRA))
    assert "Lagekarte" in einsatz and "Zu prüfen" not in einsatz
    assert "Zu prüfen" in analyse and "Statistik" in analyse


def test_logout_goes_back_to_start_page(app):
    app.button(key="er_logout").click().run()
    assert app.session_state[USER_KEY] is None
    assert "Sehen, wo Hilfe gebraucht wird." in page_text(app)


# --- Startseite (FA-18) ---


def page_text(app: AppTest) -> str:
    return " ".join(m.value for m in app.markdown)


@pytest.fixture
def start(monkeypatch) -> AppTest:
    return run_app(monkeypatch, sample_posts(), user=None)


def test_signed_out_sees_the_start_page_first(start):
    text = page_text(start)
    assert "Sehen, wo Hilfe gebraucht wird." in text
    assert "In drei Schritten zum Lagebild" in text and "Für wen" in text
    assert "Einsatzkräfte" in text and "Analyst:innen" in text
    assert not start.text_input  # noch keine Login-Felder
    assert not start.get("component_instance")  # keine Karte
    assert start.toggle(key="er_dark")  # Hell/Dunkel in der Kopfzeile


@pytest.mark.parametrize(
    ("button", "tab"),
    [
        ("er_nav_login", "login"),
        ("er_nav_register", "register"),
        ("er_hero_register", "register"),
        ("er_hero_login", "login"),
        ("er_cta_register", "register"),
        ("er_cta_login", "login"),
    ],
)
def test_buttons_open_the_login_page_with_the_right_tab(start, button, tab):
    start.button(key=button).click().run()
    assert start.button_group(key="er_auth_mode").value == tab
    if tab == "register":
        assert start.text_input(key="er_reg_first")
    else:
        assert start.text_input(key="er_login_user")


def test_headings_have_no_link_symbol(start):
    from eagleradar.ui.layout import _css
    from eagleradar.ui.style import COLORS

    assert '[data-testid="stHeaderActionElements"] { display: none !important; }' in _css(COLORS)


def test_back_to_start_page(start):
    start.button(key="er_nav_login").click().run()
    start.button(key="er_back").click().run()
    assert "Sehen, wo Hilfe gebraucht wird." in page_text(start)
    start.button(key="er_cta_register").click().run()  # zweites Mal: Reiter stimmt wieder
    assert start.button_group(key="er_auth_mode").value == "register"


def test_signed_in_skips_the_start_page(monkeypatch):
    app = run_app(monkeypatch, sample_posts(), user=MIRA)
    assert "Sehen, wo Hilfe gebraucht wird." not in page_text(app)
    assert caption(app).startswith("84 von 84")
