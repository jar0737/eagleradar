"""Measure pipeline predictions against the labelled test set (see docs/evaluation.md).

    uv run python scripts/evaluate.py --predictions predictions.jsonl
    uv run python scripts/evaluate.py --predictions predictions.jsonl --check

--check exits with code 1 if a target from the issues is missed (FA-04, FA-05: 80 %).

predictions.jsonl has one JSON object per post, in any order. Missing posts count as
"nothing found"; missing keys too:
    {"id": "test01", "place_mentions": ["Teltower Damm"], "event_type": "stromausfall",
     "cluster_id": "c1", "duplicate_of": null}
"""

import argparse
import json
from pathlib import Path

from eagleradar.geo.gazetteer import normalize
from eagleradar.ui.style import EVENT_TYPES

TEST_SET = Path(__file__).resolve().parents[1] / "tests" / "fixtures" / "labelled_test_set.jsonl"

# Acceptance criteria from the GitHub issues: metric -> minimum value
TARGETS = {
    "place_recognition": 0.8,  # FA-04
    "event_accuracy": 0.8,  # FA-05
}


def load_jsonl(path: Path) -> list[dict]:
    return [
        json.loads(line)
        for line in Path(path).read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def _ratio(part: int, whole: int) -> float:
    return part / whole if whole else 0.0


def _expected_names(expected: dict) -> dict[str, str]:
    """Normalized names that count as a hit -> the mention they stand for.

    The NLP may return the name as written ("Krummen Lanke") or as in the gazetteer
    ("Krumme Lanke"); both are right.
    """
    names = {normalize(m): normalize(m) for m in expected["place_mentions"]}
    location = expected.get("location")
    if location and location["found_in"] == "text":
        # setdefault: "Wannsee" may be a mention of its own next to "S Wannsee"
        names.setdefault(normalize(location["place"]), normalize(location["mention"]))
    return names


def place_metrics(expected_rows: list[dict], predicted: dict[str, dict]) -> dict[str, float]:
    """FA-04: posts placed correctly, posts without a place left empty, and per-mention P/R."""
    recognized = with_place = 0
    empty_ok = without_place = 0
    true_positive = false_positive = false_negative = 0

    for row in expected_rows:
        expected = row["expected"]
        found = {normalize(name) for name in predicted.get(row["id"], {}).get("place_mentions", [])}
        names = _expected_names(expected)
        hits = {names[name] for name in found if name in names}

        location = expected.get("location")
        if location and location["found_in"] == "text":
            with_place += 1
            recognized += normalize(location["mention"]) in hits
        if not expected["place_mentions"]:
            without_place += 1
            empty_ok += not found

        mentions = {normalize(m) for m in expected["place_mentions"]}
        true_positive += len(hits)
        false_positive += len([name for name in found if name not in names])
        false_negative += len(mentions - hits)

    return {
        "place_recognition": _ratio(recognized, with_place),
        "no_place_left_empty": _ratio(empty_ok, without_place),
        "mention_precision": _ratio(true_positive, true_positive + false_positive),
        "mention_recall": _ratio(true_positive, true_positive + false_negative),
    }


def event_metrics(expected_rows: list[dict], predicted: dict[str, dict]) -> dict[str, float]:
    """FA-05: share of correct types, and share of posts with exactly one known type."""
    correct = valid = 0
    for row in expected_rows:
        event_type = predicted.get(row["id"], {}).get("event_type")
        valid += isinstance(event_type, str) and event_type in EVENT_TYPES
        correct += event_type == row["expected"]["event_type"]
    return {
        "event_accuracy": _ratio(correct, len(expected_rows)),
        "event_type_valid": _ratio(valid, len(expected_rows)),
    }


def duplicate_metrics(expected_rows: list[dict], predicted: dict[str, dict]) -> dict[str, float]:
    """FA-10: reposts linked to the right original."""
    correct = flagged = 0
    expected_duplicates = sum(1 for row in expected_rows if row["expected"]["duplicate_of"])
    for row in expected_rows:
        original = predicted.get(row["id"], {}).get("duplicate_of")
        if original:
            flagged += 1
            correct += original == row["expected"]["duplicate_of"]
    return {
        "duplicate_precision": _ratio(correct, flagged),
        "duplicate_recall": _ratio(correct, expected_duplicates),
    }


def cluster_metrics(expected_rows: list[dict], predicted: dict[str, dict]) -> dict[str, float]:
    """FA-11: pairs of posts that belong to the same incident."""
    true_positive = false_positive = false_negative = 0
    clusters = [
        (row["expected"]["cluster_id"], predicted.get(row["id"], {}).get("cluster_id"))
        for row in expected_rows
    ]
    for i, (expected_i, predicted_i) in enumerate(clusters):
        for expected_j, predicted_j in clusters[i + 1 :]:
            expected_same = expected_i == expected_j
            predicted_same = predicted_i is not None and predicted_i == predicted_j
            true_positive += expected_same and predicted_same
            false_positive += predicted_same and not expected_same
            false_negative += expected_same and not predicted_same
    return {
        "cluster_precision": _ratio(true_positive, true_positive + false_positive),
        "cluster_recall": _ratio(true_positive, true_positive + false_negative),
    }


def evaluate(expected_rows: list[dict], predicted_rows: list[dict]) -> dict[str, float]:
    known = {row["id"] for row in expected_rows}
    unknown = [row["id"] for row in predicted_rows if row["id"] not in known]
    if unknown:
        raise ValueError(f"Predictions for posts that are not in the test set: {unknown}")
    predicted = {row["id"]: row for row in predicted_rows}
    return (
        place_metrics(expected_rows, predicted)
        | event_metrics(expected_rows, predicted)
        | duplicate_metrics(expected_rows, predicted)
        | cluster_metrics(expected_rows, predicted)
    )


def missed_targets(metrics: dict[str, float]) -> list[str]:
    return [name for name, minimum in TARGETS.items() if metrics[name] < minimum]


LABELS = {
    "place_recognition": "FA-04 posts with a place in the text, placed correctly",
    "no_place_left_empty": "FA-04 posts without a place, left without one",
    "mention_precision": "FA-04 place mentions: precision",
    "mention_recall": "FA-04 place mentions: recall",
    "event_accuracy": "FA-05 event type correct",
    "event_type_valid": "FA-05 exactly one known event type",
    "duplicate_precision": "FA-10 reposts: precision",
    "duplicate_recall": "FA-10 reposts: recall",
    "cluster_precision": "FA-11 groups: precision",
    "cluster_recall": "FA-11 groups: recall",
}


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate EagleRadar predictions.")
    parser.add_argument("--predictions", required=True, help="Path to predictions JSONL file.")
    parser.add_argument("--test-set", default=TEST_SET, help="Labelled test set (JSONL).")
    parser.add_argument("--check", action="store_true", help="Exit 1 if a target is missed.")
    args = parser.parse_args()

    expected_rows = load_jsonl(args.test_set)
    try:
        metrics = evaluate(expected_rows, load_jsonl(args.predictions))
    except ValueError as exc:
        raise SystemExit(f"Error: {exc}") from None

    print(f"Posts evaluated: {len(expected_rows)}")
    for name, value in metrics.items():
        target = f"  (target {TARGETS[name]:.0%})" if name in TARGETS else ""
        print(f"{LABELS[name]:<55} {value:7.1%}{target}")

    missed = missed_targets(metrics)
    if args.check and missed:
        raise SystemExit(f"Target missed: {', '.join(missed)}")


if __name__ == "__main__":
    main()
