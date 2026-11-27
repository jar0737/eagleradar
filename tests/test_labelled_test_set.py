import json
from pathlib import Path


def test_labelled_test_set_is_valid():
    path = Path("tests/fixtures/labelled_test_set.jsonl")
    rows = [json.loads(line) for line in path.read_text().splitlines()]

    assert len(rows) == 12

    for row in rows:
        assert {"id", "text", "timestamp", "source", "expected"} <= row.keys()
        assert {"place_mentions", "event_type", "cluster_id"} <= row["expected"].keys()
        assert row["expected"]["place_mentions"]
