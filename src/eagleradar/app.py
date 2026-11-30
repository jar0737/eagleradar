"""EagleRadar web app (Streamlit).

uv run streamlit run src/eagleradar/app.py
"""

import pandas as pd
import psycopg
import streamlit as st

from eagleradar.db import connect
from eagleradar.ui.data import load_posts
from eagleradar.ui.filters import (
    LOCAL,
    TYPE_LABELS,
    UNTYPED,
    apply_filters,
    current_filters,
    filter_bar,
    no_match,
    time_range,
)
from eagleradar.ui.layout import USER_KEY, footer, header, setup_page
from eagleradar.ui.unplaced import split_by_place, unplaced_list

# Bis der Login fertig ist: Demo-Personen wie im Mockup, eine pro Rolle
DEMO_USERS = {
    "einsatz": {"name": "Tom Becker", "role": "einsatz", "org": "Feuerwehr"},
    "analyse": {"name": "Mira Lehmann", "role": "analyse", "org": ""},
}
st.session_state.setdefault(USER_KEY, DEMO_USERS["einsatz"])


@st.cache_data(ttl=60, show_spinner=False)
def cached_posts() -> pd.DataFrame:
    with connect(connect_timeout=5) as conn:
        return load_posts(conn)


def post_list(shown: pd.DataFrame) -> None:
    """Die Meldungen mit Ort als Tabelle, bis die Karte (FA-02) sie zeigt."""
    st.dataframe(
        pd.DataFrame(
            {
                "Zeit": shown["created_at"].dt.tz_convert(LOCAL).dt.strftime("%d.%m. %H:%M"),
                "Typ": shown["event_type"].fillna(UNTYPED).map(TYPE_LABELS),
                "Quelle": shown["source"].str.capitalize(),
                "Text": shown["text"],
            }
        ),
        hide_index=True,
    )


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
        post_list(placed)  # FA-02 setzt hier die Karte ein, mit `placed` als Markern
    time_range(posts)
    if not shown.empty:
        unplaced_list(unplaced)


setup_page()
header(active="karte")

if st.session_state[USER_KEY] is None:
    st.subheader("Du bist abgemeldet")
    st.caption("Die Login-Seite folgt. Bis dahin mit einem Demo-Profil anmelden:")
    with st.container(horizontal=True):
        if st.button(":material/local_fire_department: Als Einsatzkraft", type="primary"):
            st.session_state[USER_KEY] = DEMO_USERS["einsatz"]
            st.rerun()
        if st.button(":material/bar_chart: Als Analyst:in"):
            st.session_state[USER_KEY] = DEMO_USERS["analyse"]
            st.rerun()
else:
    map_page()

footer()
