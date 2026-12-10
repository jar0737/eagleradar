"""EagleRadar web app (Streamlit).

uv run streamlit run src/eagleradar/app.py
"""

import pandas as pd
import psycopg
import streamlit as st

from eagleradar.db import connect
from eagleradar.ui.data import load_posts
from eagleradar.ui.filters import (
    apply_filters,
    current_filters,
    filter_bar,
    no_match,
    time_range,
)
from eagleradar.ui.layout import USER_KEY, VIEW_KEY, footer, header, is_dark, setup_page
from eagleradar.ui.login import login_page
from eagleradar.ui.map import show_map
from eagleradar.ui.start import start_page
from eagleradar.ui.unplaced import split_by_place, unplaced_list

st.session_state.setdefault(USER_KEY, None)  # niemand angemeldet: Login-Seite (FA-17)


@st.cache_data(ttl=60, show_spinner=False)
def cached_posts() -> pd.DataFrame:
    with connect(connect_timeout=5) as conn:
        return load_posts(conn)


def map_page() -> None:
    try:
        posts = cached_posts()
    except psycopg.Error:
        st.error("Die Datenbank ist nicht erreichbar. Starten mit: `docker compose up -d`")
        return
    if posts.empty:
        st.info(
            "Noch keine Meldungen. Beispieldaten laden mit: "
            "`uv run python -m eagleradar.ingest.import_posts`"
        )
        return

    filter_bar(posts)
    shown = apply_filters(posts, current_filters(posts))
    placed, unplaced = split_by_place(shown)
    if shown.empty:
        no_match(posts)
    else:
        st.caption(
            f"{len(shown)} von {len(posts)} Meldungen: "
            f"{len(placed)} auf der Karte, {len(unplaced)} ohne Ort"
        )
    show_map(placed, dark=is_dark())  # bleibt stehen, auch wenn kein Marker passt
    time_range(posts)
    if not shown.empty:
        unplaced_list(unplaced)


setup_page()

if st.session_state[USER_KEY] is None:
    # ohne Login: erst die Startseite (FA-18), von dort zur Login-Seite (FA-17)
    if st.session_state.get(VIEW_KEY) == "auth":
        login_page()  # eigene Kopfzeile wie im Mockup, ohne Menüleiste und Footer
    else:
        start_page()
else:
    header(active="karte")
    map_page()
    footer()
