"""The whole app, run with Streamlit's AppTest. Posts come from data/sample, not the database."""

import contextlib
from pathlib import Path

import pandas as pd
import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from eagleradar.ingest.import_posts import DATA_FILE, read_posts
from eagleradar.ui.data import POST_COLUMNS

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


def run_app(monkeypatch, posts: pd.DataFrame) -> AppTest:
    monkeypatch.setattr("eagleradar.db.connect", lambda **kwargs: contextlib.nullcontext())
    monkeypatch.setattr("eagleradar.ui.data.load_posts", lambda conn: posts)
    st.cache_data.clear()
    app = AppTest.from_file(str(APP), default_timeout=30).run()
    assert not app.exception, app.exception
    return app


@pytest.fixture
def app(monkeypatch) -> AppTest:
    return run_app(monkeypatch, sample_posts())


def caption(app: AppTest) -> str:
    return next(c.value for c in app.caption if "Meldungen" in c.value)


def map_markers(app: AppTest) -> int:
    # st_folium ist eine eigene Komponente; AppTest kennt nur ihre Argumente
    (component,) = [e for e in app.get("component_instance")]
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
