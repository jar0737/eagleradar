"""Beiträge ohne Ort als Liste unter der Karte (FA-12), damit keine Meldung verloren geht."""

import pandas as pd
import streamlit as st

from eagleradar.ui.filters import LOCAL

PLACED = "placed"

# Gründe aus der View posts_without_place (db/schema.sql)
REASONS = {
    "no_mention": "Kein Ort erkannt",  # im Text kann trotzdem einer stehen, den FA-04 übersieht
    "ambiguous": "Ort mehrdeutig",
    "unknown": "Ort unbekannt",
    "pending": "Noch nicht verarbeitet",
}


def split_by_place(posts: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(auf der Karte, ohne Ort). Zusammen immer alle Beiträge."""
    on_map = posts["place_status"] == PLACED
    return posts[on_map], posts[~on_map]


def unplaced_table(unplaced: pd.DataFrame) -> pd.DataFrame:
    rows = unplaced.sort_values("created_at", ascending=False)
    return pd.DataFrame(
        {
            "Zeit": rows["created_at"].dt.tz_convert(LOCAL).dt.strftime("%d.%m. %H:%M"),
            "Quelle": rows["source"].str.capitalize(),
            "Grund": rows["place_status"].map(REASONS),
            "Text": rows["text"],
        }
    )


def unplaced_list(unplaced: pd.DataFrame) -> None:
    st.subheader(f"Ohne Ort ({len(unplaced)})")
    if unplaced.empty:
        st.caption("Alle Meldungen haben einen Ort auf der Karte.")
        return
    st.dataframe(unplaced_table(unplaced), hide_index=True)
