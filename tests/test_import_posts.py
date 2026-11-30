"""Import of posts from JSONL (FA-01).

The database tests are skipped when no database is running, as in test_db.py, and roll back
everything they write.
"""

import json
import os
from pathlib import Path

import psycopg
import pytest

from eagleradar.db import connect
from eagleradar.ingest.import_posts import (
    DATA_FILE,
    Skipped,
    import_posts,
    parse_post,
    pseudonymize,
    read_posts,
    run,
)

ROOT = Path(__file__).resolve().parents[1]
TEST_SET = ROOT / "tests" / "fixtures" / "labelled_test_set.jsonl"
REQUIRE_DB = os.getenv("EAGLERADAR_REQUIRE_DB") == "1"

GOOD = {
    "id": "p1",
    "text": "Stromausfall am Teltower Damm",
    "timestamp": "2026-01-03T08:15:00+01:00",
    "source": "test-import",
    "author": "jemand",
}


def line(**changes) -> str:
    post = {**GOOD, **changes}
    return json.dumps({k: v for k, v in post.items() if v is not ...})


def write(tmp_path: Path, *lines: str) -> Path:
    path = tmp_path / "posts.jsonl"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def test_valid_post_is_parsed():
    post = parse_post(line(image_paths=["data/raw/img/1.jpg"]))
    assert post["id"] == "p1"
    assert post["created_at"].utcoffset().total_seconds() == 3600
    assert post["media_type"] == "bild"  # has an image
    assert parse_post(line(id=7))["id"] == "7"
    assert parse_post(line(timestamp="2026-01-03T07:15:00Z"))["created_at"].hour == 7


@pytest.mark.parametrize(
    ("text", "reason"),
    [
        ('{"id": "x", "text": ', "invalid JSON"),
        ("[1, 2]", "not a JSON object"),
        (line(text=...), "missing text"),
        (line(source=""), "missing source"),
        (line(id=..., timestamp=...), "missing id, timestamp"),
        (line(timestamp="gestern"), "invalid timestamp"),
        (line(timestamp="2026-01-03T08:15:00"), "no time zone"),
        (line(media_type="video"), "media_type 'video'"),
        (line(image_paths="a.jpg"), "image_paths is not a list"),
    ],
)
def test_broken_post_names_the_reason(text, reason):
    with pytest.raises(ValueError, match=reason):
        parse_post(text)


def test_broken_lines_are_skipped_and_reported(tmp_path):
    path = write(tmp_path, line(id="a"), '{"id": "b", "text": ', "", line(id="c", timestamp="x"))
    posts, skipped = read_posts(path)
    assert [p["id"] for p in posts] == ["a"]
    assert [s.line for s in skipped] == [2, 4]  # the empty line 3 is ignored
    assert skipped[0].reason.startswith("invalid JSON")


def test_pseudonym_is_stable_and_hides_the_author():
    one = pseudonymize("max.mustermann", "salt-1")
    assert one == pseudonymize("max.mustermann", "salt-1")
    assert one != pseudonymize("max.mustermann", "salt-2")
    assert "mustermann" not in one


def test_sample_file_loads_without_errors():
    posts, skipped = read_posts(DATA_FILE)
    assert skipped == []
    assert len(posts) >= 30
    assert {p["media_type"] for p in posts} == {"text", "bild"}


def test_sample_file_holds_the_labelled_posts():
    """data/sample/posts.jsonl = the test set without its labels, so the pipeline can be
    evaluated on what was imported."""
    labelled = [json.loads(row) for row in TEST_SET.read_text(encoding="utf-8").splitlines()]
    posts, _ = read_posts(DATA_FILE)
    assert [(p["id"], p["text"]) for p in posts] == [(r["id"], r["text"]) for r in labelled]


@pytest.fixture(scope="module")
def conn():
    try:
        conn = connect(connect_timeout=5)
    except psycopg.OperationalError as exc:
        if REQUIRE_DB:
            pytest.fail(f"database required (EAGLERADAR_REQUIRE_DB=1) but not reachable: {exc}")
        pytest.skip("database not running (docker compose up -d)")
    yield conn
    conn.close()


@pytest.fixture
def tx(conn):
    yield conn
    conn.rollback()


def test_import_stores_posts_once(tx, tmp_path):
    path = write(
        tmp_path,
        line(id="a"),
        "kaputt",
        line(id="b", author=..., image_paths=["data/raw/img/b.jpg"]),
    )
    report = run(tx, path, "test-salt")
    assert (report.read, report.imported, report.existing) == (3, 2, 0)
    assert report.skipped == [Skipped(2, report.skipped[0].reason)]

    rows = tx.execute(
        "SELECT source_post_id, author_pseudonym, media_type, text FROM posts"
        " WHERE source = 'test-import' ORDER BY source_post_id"
    ).fetchall()
    assert rows[0] == ("a", pseudonymize("jemand", "test-salt"), "text", GOOD["text"])
    assert rows[1][1:3] == (None, "bild")
    images = tx.execute(
        "SELECT i.path FROM post_images i JOIN posts p ON p.id = i.post_id"
        " WHERE p.source = 'test-import'"
    ).fetchall()
    assert images == [("data/raw/img/b.jpg",)]

    again = run(tx, path, "test-salt")
    assert (again.imported, again.existing) == (0, 2)


def test_sample_file_imports(tx):
    posts, _ = read_posts(DATA_FILE)
    imported, existing = import_posts(tx, posts, "test-salt")
    assert imported + existing == len(posts)
