"""Filter nach Zeitraum, Ereignistyp und Quelle (FA-07), wie im Mockup v9.

Oben die Filterleiste: Typ-Chips mit Anzahl, Quellen im Popover, "Filter zurücksetzen".
Unter der Karte der Zeitraum als Schieberegler in 15-Minuten-Schritten.

    filter_bar(posts)                                   # Leiste über der Karte
    time_range(posts)                                   # Regler unter der Karte
    shown = apply_filters(posts, current_filters(posts))

`posts` ist ein DataFrame mit mindestens `created_at` (mit Zeitzone), `source` und
`event_type` (None = noch nicht klassifiziert). Alle Filter wirken zusammen (UND).
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Literal
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st

from eagleradar.ui.style import EVENT_TYPES

UNTYPED = "ohne_typ"  # Beiträge, die FA-05 (noch) keinem Typ zuordnet
TYPE_OPTIONS = [*EVENT_TYPES, UNTYPED]
TYPE_LABELS = {key: event["label"] for key, event in EVENT_TYPES.items()} | {UNTYPED: "Ohne Typ"}
STEP = timedelta(minutes=15)
LOCAL = ZoneInfo("Europe/Berlin")  # der Regler zeigt Berliner Zeit

# Schlüssel in st.session_state
TYPES_KEY = "flt_types"
SOURCE_PREFIX = "flt_src_"
TIME_KEY = "flt_time"
RESET_KEY = "flt_reset"

Facet = Literal["types", "sources"]


@dataclass(frozen=True)
class Filters:
    """None = keine Einschränkung; eine leere Menge = nichts passt."""

    types: frozenset[str] | None = None
    sources: frozenset[str] | None = None
    start: datetime | None = None
    end: datetime | None = None

    @property
    def active(self) -> bool:
        return self != Filters()


def _type_keys(posts: pd.DataFrame) -> pd.Series:
    return posts["event_type"].fillna(UNTYPED)


def apply_filters(posts: pd.DataFrame, filters: Filters, skip: Facet | None = None) -> pd.DataFrame:
    """Die Beiträge, die zu allen Filtern passen. `skip` lässt einen Filter weg (für Zahlen)."""
    keep = pd.Series(True, index=posts.index)
    if filters.types is not None and skip != "types":
        keep &= _type_keys(posts).isin(filters.types)
    if filters.sources is not None and skip != "sources":
        keep &= posts["source"].isin(filters.sources)
    if filters.start is not None:
        keep &= posts["created_at"] >= filters.start
    if filters.end is not None:
        keep &= posts["created_at"] <= filters.end
    return posts[keep]


def option_counts(posts: pd.DataFrame, filters: Filters, facet: Facet) -> dict[str, int]:
    """Anzahl je Typ oder Quelle unter den übrigen Filtern: so viele brächte diese Auswahl."""
    shown = apply_filters(posts, filters, skip=facet)
    values = _type_keys(shown) if facet == "types" else shown["source"]
    return {key: int(n) for key, n in values.value_counts().items()}


def sources(posts: pd.DataFrame) -> list[str]:
    return sorted(posts["source"].dropna().unique())


def time_bounds(posts: pd.DataFrame) -> tuple[datetime, datetime]:
    """Frühester und spätester Beitrag, auf 15 Minuten ab- und aufgerundet."""
    return (
        posts["created_at"].min().floor(STEP).to_pydatetime(),
        posts["created_at"].max().ceil(STEP).to_pydatetime(),
    )


def source_label(selected: list[str], every: list[str]) -> str:
    """Beschriftung des Quellen-Knopfs wie im Mockup."""
    if set(selected) >= set(every):
        return "Quelle: alle"
    return "Quelle: " + (", ".join(sorted(selected)) or "keine")


def _local(moment: datetime) -> datetime:
    """Für den Regler: Berliner Zeit ohne Zeitzone."""
    return moment.astimezone(LOCAL).replace(tzinfo=None)


def _slider_bounds(posts: pd.DataFrame) -> tuple[datetime, datetime]:
    start, end = time_bounds(posts)
    return _local(start), _local(end)


def current_filters(posts: pd.DataFrame) -> Filters:
    """Die Filter, wie sie gerade in der Leiste und am Regler eingestellt sind."""
    state = st.session_state
    types = state.get(TYPES_KEY)
    chosen_types = None if types is None or set(types) >= set(TYPE_OPTIONS) else frozenset(types)

    every = sources(posts)
    picked = [s for s in every if state.get(SOURCE_PREFIX + s, True)]
    chosen_sources = None if len(picked) == len(every) else frozenset(picked)

    start = end = None
    if TIME_KEY in state and len(posts):
        low, high = _slider_bounds(posts)
        chosen_start, chosen_end = state[TIME_KEY]
        if chosen_start > low:
            start = chosen_start.replace(tzinfo=LOCAL)
        if chosen_end < high:
            end = chosen_end.replace(tzinfo=LOCAL)
    return Filters(chosen_types, chosen_sources, start, end)


def reset_filters(every_source: list[str], bounds: tuple[datetime, datetime]) -> None:
    """Alle Typen und Quellen wieder an, voller Zeitraum."""
    st.session_state[TYPES_KEY] = list(TYPE_OPTIONS)
    for source in every_source:
        st.session_state[SOURCE_PREFIX + source] = True
    st.session_state[TIME_KEY] = bounds


def filter_bar(posts: pd.DataFrame) -> Filters:
    """Typ-Chips, Quellen-Popover und "Filter zurücksetzen" in einer Zeile."""
    every = sources(posts)
    st.session_state.setdefault(TYPES_KEY, list(TYPE_OPTIONS))
    for source in every:
        st.session_state.setdefault(SOURCE_PREFIX + source, True)
    filters = current_filters(posts)
    type_counts = option_counts(posts, filters, "types")
    source_counts = option_counts(posts, filters, "sources")

    with st.container(horizontal=True, vertical_alignment="center"):
        st.pills(
            "Ereignistyp",
            TYPE_OPTIONS,
            selection_mode="multi",
            format_func=lambda key: f"{TYPE_LABELS[key]} {type_counts.get(key, 0)}",
            key=TYPES_KEY,
            label_visibility="collapsed",
        )
        picked = [s for s in every if st.session_state[SOURCE_PREFIX + s]]
        with st.popover(source_label(picked, every)):
            for source in every:
                st.checkbox(
                    f"{source.capitalize()} ({source_counts.get(source, 0)})",
                    key=SOURCE_PREFIX + source,
                )
        st.button(
            "Filter zurücksetzen",
            key=RESET_KEY,
            on_click=reset_filters,
            args=(every, _slider_bounds(posts)),
            disabled=not filters.active,
            type="tertiary",
        )
    return filters


def no_match(posts: pd.DataFrame) -> None:
    """Hinweis, wenn keine Meldung zu den Filtern passt, mit Knopf zum Zurücksetzen."""
    with st.container(border=True):
        st.markdown("**Keine Meldung passt zu diesen Filtern.**")
        st.caption("Erweitere den Zeitraum oder nimm einen Typ wieder dazu.")
        st.button(
            "Filter zurücksetzen",
            key=RESET_KEY + "_empty",
            on_click=reset_filters,
            args=(sources(posts), _slider_bounds(posts)),
        )


def time_range(posts: pd.DataFrame) -> None:
    """Schieberegler für den Zeitraum, vom frühesten bis zum spätesten Beitrag."""
    if posts.empty:
        return
    low, high = _slider_bounds(posts)
    chosen = st.session_state.get(TIME_KEY)
    if chosen is None or chosen[0] < low or chosen[1] > high:  # neue Daten: voller Zeitraum
        st.session_state[TIME_KEY] = (low, high)
    st.slider(
        "Zeitraum",
        min_value=low,
        max_value=high,
        step=STEP,
        format="DD.MM. HH:mm",
        key=TIME_KEY,
    )
