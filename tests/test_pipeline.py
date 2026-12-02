"""Pipeline: Orte in allen Beiträgen finden, speichern und geocoden."""

import json

from eagleradar.geo.gazetteer import Place, load
from eagleradar.pipeline import find_places, run

DAMM = Place("Teltower Damm", "street", 52.43, 13.26, "osm", "Zehlendorf", "Steglitz-Zehlendorf")


def add_post(tx, post_id: str, text: str) -> int:
    return tx.execute(
        "INSERT INTO posts (source, source_post_id, text, created_at)"
        " VALUES ('test-pipeline', %s, %s, now()) RETURNING id",
        (post_id, text),
    ).fetchone()[0]


def mentions(tx, post: int) -> list[tuple]:
    return tx.execute(
        "SELECT mention_text, detected_by, geocode_status FROM place_mentions"
        " WHERE post_id = %s ORDER BY id",
        (post,),
    ).fetchall()


def test_finds_places_without_the_nlp_extra():
    names = [name for name, _, _ in find_places("Ampeln am Teltower Damm aus")]
    assert names == ["Teltower Damm"]
    assert find_places("") == []


def test_run_stores_and_geocodes_places(tx, tmp_path):
    load(tx, [DAMM])
    damm = add_post(tx, "p1", "Ampeln am Teltower Damm aus")
    quiet = add_post(tx, "p2", "Wie lange noch?")
    out = tmp_path / "predictions.jsonl"

    report = run(tx, predictions=out)

    assert mentions(tx, damm) == [("Teltower Damm", "regex", "found")]
    assert mentions(tx, quiet) == []
    assert report["posts"] >= 2
    assert report["found"] >= 1
    rows = {row["id"]: row for row in map(json.loads, out.read_text("utf-8").splitlines())}
    assert rows["p1"] == {"id": "p1", "place_mentions": ["Teltower Damm"], "event_type": None}
    assert rows["p2"]["place_mentions"] == []


def event_type(tx, post: int) -> str | None:
    return tx.execute("SELECT event_type FROM posts WHERE id = %s", (post,)).fetchone()[0]


def test_run_sets_the_event_type(tx, tmp_path):
    outage = add_post(tx, "p1", "Stromausfall am Teltower Damm")
    fire = add_post(tx, "p2", "Kabelbrand an der Brücke")
    out = tmp_path / "predictions.jsonl"

    run(tx, predictions=out)

    assert event_type(tx, outage) == "stromausfall"
    assert event_type(tx, fire) == "brand"
    rows = {row["id"]: row for row in map(json.loads, out.read_text("utf-8").splitlines())}
    assert rows["p1"]["event_type"] == "stromausfall"


def test_post_without_known_type_stays_untyped(tx):
    # "sonstiges" kennt die UI nicht, NULL zeigt sie als "Ohne Typ"
    post = add_post(tx, "p1", "Wie lange noch?")
    run(tx)
    assert event_type(tx, post) is None


def test_running_twice_adds_nothing_and_keeps_manual_places(tx):
    load(tx, [DAMM])
    post = add_post(tx, "p1", "Ampeln am Teltower Damm aus")
    tx.execute(
        "INSERT INTO place_mentions (post_id, mention_text, detected_by)"
        " VALUES (%s, 'Clayallee', 'manual')",
        (post,),
    )
    run(tx)
    run(tx)
    assert [name for name, _, _ in mentions(tx, post)] == ["Clayallee", "Teltower Damm"]


def test_station_keeps_its_prefix():
    # "S Wannsee" ist der Bahnhof, "Wannsee" allein der Ortsteil
    names = [name for name, _, _ in find_places("Strom weg, rund um S Wannsee alles dunkel.")]
    assert "S Wannsee" in names
    assert "Bhf Südkreuz" in [name for name, _, _ in find_places("Bhf Südkreuz: Züge fallen aus")]
    # ohne Präfix bleibt der Name der Ortserkennung, etwa für Spitznamen
    assert [name for name, _, _ in find_places("Am Kotti ist es dunkel")] == ["Kottbusser Tor"]


def test_post_about_a_station_lands_at_the_station(tx):
    locality = Place("Wannsee", "locality", 52.4197, 13.1345, "alkis", "Wannsee", "SZ")
    station = Place(
        "Wannsee",
        "station",
        52.4213,
        13.1799,
        "osm",
        "Wannsee",
        "SZ",
        ("s wannsee", "bahnhof wannsee"),
    )
    load(tx, [locality, station])
    post = add_post(tx, "p1", "S Wannsee: Anzeigetafeln und Aufzüge sind aus.")
    run(tx)
    point = tx.execute(
        "SELECT ST_Y(geom), ST_X(geom) FROM place_mentions WHERE post_id = %s AND geom IS NOT NULL",
        (post,),
    ).fetchone()
    assert point == (52.4213, 13.1799)
