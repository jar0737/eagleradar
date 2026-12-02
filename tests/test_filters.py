"""Filter nach Zeitraum, Typ und Quelle (FA-07)."""

import time
from datetime import UTC, datetime, timedelta

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from eagleradar.ui.filters import (
    UNTYPED,
    Filters,
    apply_filters,
    option_counts,
    source_label,
    time_bounds,
)

T0 = datetime(2026, 1, 3, 6, 40, tzinfo=UTC)


def posts_frame(rows: list[tuple[int, str, str | None]]) -> pd.DataFrame:
    """rows: (Minuten nach T0, Quelle, Ereignistyp)."""
    return pd.DataFrame(
        {
            "id": range(1, len(rows) + 1),
            "created_at": pd.to_datetime([T0 + timedelta(minutes=m) for m, _, _ in rows], utc=True),
            "source": [s for _, s, _ in rows],
            "event_type": pd.Series([t for _, _, t in rows], dtype="object"),
        }
    )


POSTS = posts_frame(
    [
        (0, "bluesky", "stromausfall"),
        (30, "mastodon", "verkehr"),
        (60, "reddit", "stromausfall"),
        (90, "bluesky", "brand"),
        (120, "bluesky", None),  # noch nicht klassifiziert (FA-05)
    ]
)


def ids(frame: pd.DataFrame) -> list[int]:
    return frame["id"].tolist()


def test_no_filter_keeps_everything():
    assert ids(apply_filters(POSTS, Filters())) == [1, 2, 3, 4, 5]
    assert not Filters().active


def test_each_filter_alone():
    assert ids(apply_filters(POSTS, Filters(types=frozenset({"stromausfall"})))) == [1, 3]
    assert ids(apply_filters(POSTS, Filters(sources=frozenset({"bluesky"})))) == [1, 4, 5]
    window = Filters(start=T0 + timedelta(minutes=30), end=T0 + timedelta(minutes=90))
    assert ids(apply_filters(POSTS, window)) == [2, 3, 4]  # Grenzen gehören dazu


def test_filters_combine_with_and():
    both = Filters(types=frozenset({"stromausfall", "brand"}), sources=frozenset({"bluesky"}))
    assert ids(apply_filters(POSTS, both)) == [1, 4]
    assert both.active


def test_posts_without_type_have_their_own_option():
    assert ids(apply_filters(POSTS, Filters(types=frozenset({UNTYPED})))) == [5]


def test_empty_selection_shows_nothing():
    assert apply_filters(POSTS, Filters(sources=frozenset())).empty


def test_counts_leave_out_their_own_filter():
    """Wie im Mockup: die Zahl am Typ-Chip zeigt, wie viele Meldungen der Typ brächte."""
    only_bluesky_power = Filters(types=frozenset({"stromausfall"}), sources=frozenset({"bluesky"}))
    assert option_counts(POSTS, only_bluesky_power, "types") == {
        "stromausfall": 1,
        "brand": 1,
        UNTYPED: 1,
    }
    assert option_counts(POSTS, only_bluesky_power, "sources") == {"bluesky": 1, "reddit": 1}


def test_time_bounds_are_rounded_to_15_minutes():
    start, end = time_bounds(POSTS)
    assert start == datetime(2026, 1, 3, 6, 30, tzinfo=UTC)
    assert end == datetime(2026, 1, 3, 8, 45, tzinfo=UTC)


def test_source_label():
    every = ["bluesky", "mastodon", "reddit"]
    assert source_label(every, every) == "Quelle: alle"
    assert source_label([], every) == "Quelle: keine"
    assert source_label(["reddit", "bluesky"], every) == "Quelle: bluesky, reddit"


def test_fast_enough_for_many_posts():
    """NFA-02: ein Filter wirkt in unter 1 Sekunde."""
    many = pd.concat([POSTS] * 4000, ignore_index=True)  # 20.000 Meldungen
    filters = Filters(
        types=frozenset({"stromausfall", "verkehr"}),
        sources=frozenset({"bluesky", "reddit"}),
        start=T0 + timedelta(minutes=15),
        end=T0 + timedelta(minutes=100),
    )
    began = time.perf_counter()
    apply_filters(many, filters)
    option_counts(many, filters, "types")
    option_counts(many, filters, "sources")
    assert time.perf_counter() - began < 1.0


def _filter_page():
    """Kleine Seite mit der Filterleiste, für AppTest."""
    from datetime import UTC, datetime, timedelta

    import pandas as pd
    import streamlit as st

    from eagleradar.ui.filters import (
        apply_filters,
        current_filters,
        filter_bar,
        no_match,
        time_range,
    )

    t0 = datetime(2026, 1, 3, 6, 40, tzinfo=UTC)
    posts = pd.DataFrame(
        {
            "id": [1, 2, 3, 4],
            "created_at": pd.to_datetime([t0 + timedelta(minutes=m) for m in (0, 30, 60, 90)]),
            "source": ["bluesky", "mastodon", "reddit", "bluesky"],
            "event_type": ["stromausfall", "verkehr", "stromausfall", "brand"],
        }
    )
    filter_bar(posts)
    shown = apply_filters(posts, current_filters(posts))
    if shown.empty:
        no_match(posts)
    time_range(posts)
    st.text(f"treffer={len(shown)}")


def hits(app: AppTest) -> int:
    return int(app.text[0].value.split("=")[1])


@pytest.fixture
def page() -> AppTest:
    app = AppTest.from_function(_filter_page).run()
    assert not app.exception
    return app


def test_page_starts_with_everything(page):
    assert hits(page) == 4
    assert page.button(key="flt_reset").disabled  # nichts zurückzusetzen


def test_page_type_source_and_time_filters(page):
    page.button_group(key="flt_types").set_value(["stromausfall"]).run()
    assert hits(page) == 2
    page.checkbox(key="flt_src_reddit").uncheck().run()
    assert hits(page) == 1  # UND: Stromausfall und nicht Reddit
    start, end = page.slider(key="flt_time").value
    page.slider(key="flt_time").set_range(start + timedelta(minutes=30), end).run()
    assert hits(page) == 0


def test_page_reset_brings_everything_back(page):
    page.button_group(key="flt_types").set_value(["brand"]).run()
    page.checkbox(key="flt_src_bluesky").uncheck().run()
    assert hits(page) == 0
    page.button(key="flt_reset").click().run()
    assert hits(page) == 4
    assert page.checkbox(key="flt_src_bluesky").value is True


def test_page_empty_result_offers_reset(page):
    page.button_group(key="flt_types").set_value([]).run()
    assert hits(page) == 0
    page.button(key="flt_reset_empty").click().run()
    assert hits(page) == 4


def test_untyped_post_stays_none_next_to_typed_ones(tx):
    # sobald die Pipeline Typen setzt, machte pandas aus NULL ein NaN
    from eagleradar.ui.data import load_posts

    tx.execute(
        "INSERT INTO posts (source, source_post_id, text, created_at, event_type) VALUES"
        " ('test-mixed', 'm1', 'Brand', now(), 'brand'),"
        " ('test-mixed', 'm2', 'Wie lange noch?', now(), NULL)"
    )
    posts = load_posts(tx)
    types = posts[posts["source"] == "test-mixed"].sort_values("id")["event_type"].tolist()
    assert types == ["brand", None]


def test_load_posts_from_database(tx):
    from eagleradar.ui.data import load_posts

    tx.execute(
        "INSERT INTO posts (source, source_post_id, text, created_at, media_type)"
        " VALUES ('test-filter', 'f1', 'Ampel aus', '2026-01-03 07:52+01', 'bild')"
    )
    posts = load_posts(tx)
    row = posts[posts["source"] == "test-filter"].iloc[0]
    assert row["created_at"] == datetime(2026, 1, 3, 6, 52, tzinfo=UTC)
    assert row["event_type"] is None
    assert row["media_type"] == "bild"
    assert ids(apply_filters(posts, Filters(sources=frozenset({"test-filter"})))) == [row["id"]]
