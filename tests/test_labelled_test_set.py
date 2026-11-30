"""The labelled test set is valid, and scripts/evaluate.py measures what the issues ask for."""

import importlib.util
import json
from pathlib import Path

import pytest

from eagleradar.geo.gazetteer import read_csv
from eagleradar.ui.style import EVENT_TYPES

ROOT = Path(__file__).resolve().parents[1]
TEST_SET = ROOT / "tests" / "fixtures" / "labelled_test_set.jsonl"

spec = importlib.util.spec_from_file_location("evaluate", ROOT / "scripts" / "evaluate.py")
evaluate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(evaluate)

ROWS = [json.loads(line) for line in TEST_SET.read_text(encoding="utf-8").splitlines()]
BY_ID = {row["id"]: row for row in ROWS}


def test_enough_posts_with_unique_ids():
    assert len(ROWS) >= 30  # FA-01
    assert len(BY_ID) == len(ROWS)


@pytest.mark.parametrize("row", ROWS, ids=lambda row: row["id"])
def test_row_is_valid(row):
    assert {"id", "text", "timestamp", "source", "media_type", "expected"} <= row.keys()
    assert row["media_type"] in ("text", "bild")
    expected = row["expected"]
    assert {"place_mentions", "location", "event_type", "cluster_id", "duplicate_of"} <= (
        expected.keys()
    )
    assert expected["event_type"] in EVENT_TYPES  # FA-05: one list of types

    for mention in expected["place_mentions"]:
        assert mention in row["text"], f"{mention!r} is not written in the text"

    location = expected["location"]
    if location:
        assert location["found_in"] in ("text", "image")
        if location["found_in"] == "text":
            assert location["mention"] in expected["place_mentions"]
        else:
            assert location["mention"] == expected["image_text"]

    original = expected["duplicate_of"]
    if original:
        assert original in BY_ID
        assert BY_ID[original]["expected"]["cluster_id"] == expected["cluster_id"]


def test_locations_are_in_the_gazetteer():
    places = {(p.name, p.locality) for p in read_csv()}
    names = {name for name, _ in places}
    for row in ROWS:
        location = row["expected"]["location"]
        if location:
            assert location["place"] in names, row["id"]
            assert (location["place"], location["locality"]) in places or (
                (location["place"], None) in places and location["place"] == location["locality"]
            ), row["id"]


def test_covers_the_cases_the_issues_name():
    expected = [row["expected"] for row in ROWS]
    mentions = [m for e in expected for m in e["place_mentions"]]
    assert any("Bhf" in m for m in mentions)  # FA-04: abbreviations
    assert any("Str." in m for m in mentions)
    assert sum(not e["place_mentions"] and not e["location"] for e in expected) >= 3  # "ohne Ort"
    assert {e["event_type"] for e in expected} == set(EVENT_TYPES)
    assert sum(1 for e in expected if e["duplicate_of"]) >= 3  # FA-10
    assert sum(1 for e in expected if e.get("image_text")) >= 5  # FA-09


def _perfect_predictions():
    return [
        {
            "id": row["id"],
            "place_mentions": row["expected"]["place_mentions"],
            "event_type": row["expected"]["event_type"],
            "cluster_id": row["expected"]["cluster_id"],
            "duplicate_of": row["expected"]["duplicate_of"],
        }
        for row in ROWS
    ]


def test_labels_as_predictions_score_100_percent():
    metrics = evaluate.evaluate(ROWS, _perfect_predictions())
    assert all(value == 1.0 for value in metrics.values()), metrics
    assert evaluate.missed_targets(metrics) == []


def test_no_predictions_miss_the_targets():
    metrics = evaluate.evaluate(ROWS, [])
    assert metrics["place_recognition"] == 0.0
    assert metrics["no_place_left_empty"] == 1.0
    assert evaluate.missed_targets(metrics) == ["place_recognition", "event_accuracy"]


def test_gazetteer_name_and_abbreviation_count_as_hits():
    row = {
        "id": "x",
        "expected": {
            "place_mentions": ["Krummen Lanke", "S Sundgauer Str."],
            "location": {
                "mention": "Krummen Lanke",
                "place": "Krumme Lanke",
                "locality": "Zehlendorf",
                "found_in": "text",
            },
            "event_type": "hilfepunkt",
            "cluster_id": "c",
            "duplicate_of": None,
        },
    }
    predicted = [{"id": "x", "place_mentions": ["Krumme Lanke", "S Sundgauer Straße", "Mitte"]}]
    metrics = evaluate.evaluate([row], predicted)
    assert metrics["place_recognition"] == 1.0
    assert metrics["mention_recall"] == 1.0
    assert metrics["mention_precision"] == pytest.approx(2 / 3)


def test_unknown_ids_are_rejected():
    with pytest.raises(ValueError, match="nope"):
        evaluate.evaluate(ROWS, [{"id": "nope"}])
