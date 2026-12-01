"""Liste der Beiträge ohne Ort (FA-12)."""

from datetime import UTC, datetime

import pandas as pd

from eagleradar.ui.data import load_posts
from eagleradar.ui.unplaced import REASONS, split_by_place, unplaced_table

POSTS = pd.DataFrame(
    {
        "id": [1, 2, 3, 4, 5],
        "source": ["bluesky", "mastodon", "reddit", "bluesky", "reddit"],
        "created_at": pd.to_datetime(
            [datetime(2026, 1, 3, h, 0, tzinfo=UTC) for h in (6, 7, 8, 9, 10)]
        ),
        "text": ["a", "b", "c", "d", "e"],
        "place_status": ["placed", "no_mention", "placed", "ambiguous", "unknown"],
    }
)


def test_every_post_is_on_the_map_or_in_the_list():
    placed, unplaced = split_by_place(POSTS)
    assert placed["id"].tolist() == [1, 3]
    assert unplaced["id"].tolist() == [2, 4, 5]
    assert len(placed) + len(unplaced) == len(POSTS)


def test_table_shows_text_time_source_and_reason_newest_first():
    _, unplaced = split_by_place(POSTS)
    table = unplaced_table(unplaced)
    assert list(table.columns) == ["Zeit", "Quelle", "Grund", "Text"]
    assert table["Text"].tolist() == ["e", "d", "b"]
    assert table["Zeit"].tolist()[0] == "03.01. 11:00"  # Berliner Zeit
    assert table["Quelle"].tolist()[0] == "Reddit"
    assert table["Grund"].tolist() == [
        REASONS["unknown"],
        REASONS["ambiguous"],
        REASONS["no_mention"],
    ]


def test_every_reason_from_the_database_view_has_a_label():
    assert set(REASONS) == {"no_mention", "ambiguous", "unknown", "pending"}


def test_load_posts_knows_the_place_status(tx):
    ids = {}
    for key in ("found", "ambiguous", "none"):
        ids[key] = tx.execute(
            "INSERT INTO posts (source, source_post_id, text, created_at, author_pseudonym)"
            " VALUES ('test-unplaced', %s, 'x', now(), 'user_abcdef12') RETURNING id",
            (key,),
        ).fetchone()[0]
    tx.execute(
        "INSERT INTO place_mentions (post_id, mention_text, detected_by, geocode_status, geom)"
        " VALUES (%s, 'Teltower Damm', 'regex', 'found',"
        "         ST_SetSRID(ST_MakePoint(13.26, 52.43), 4326)),"
        "        (%s, 'Hauptstraße', 'regex', 'ambiguous', NULL)",
        (ids["found"], ids["ambiguous"]),
    )
    posts = load_posts(tx).set_index("id")
    assert posts.loc[ids["found"], "place_status"] == "placed"
    assert posts.loc[ids["ambiguous"], "place_status"] == "ambiguous"
    assert posts.loc[ids["none"], "place_status"] == "no_mention"
    assert posts.loc[ids["none"], "author_pseudonym"] == "user_abcdef12"
