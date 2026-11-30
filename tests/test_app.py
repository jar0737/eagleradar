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


def test_map_page_shows_all_posts(app):
    assert caption(app) == "84 von 84 Meldungen"
    assert len(app.dataframe[0].value) == 84


def test_source_filter_changes_the_list(app):
    app.checkbox(key="flt_src_reddit").uncheck().run()
    shown = int(caption(app).split()[0])
    assert 0 < shown < 84
    assert len(app.dataframe[0].value) == shown


def test_empty_database_explains_the_import(monkeypatch):
    app = run_app(monkeypatch, sample_posts().iloc[0:0])
    assert "import_posts" in app.info[0].value
