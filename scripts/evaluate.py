import argparse
import json
from pathlib import Path


def normalize(value):
    return str(value).strip().casefold()


def location_metrics(expected_rows, predicted_rows):
    true_positive = 0
    false_positive = 0
    false_negative = 0

    for expected, predicted in zip(expected_rows, predicted_rows, strict=False):
        expected_places = {normalize(place) for place in expected["expected"]["place_mentions"]}

        predicted_places = {normalize(place) for place in predicted.get("place_mentions", [])}

        true_positive += len(expected_places & predicted_places)
        false_positive += len(predicted_places - expected_places)
        false_negative += len(expected_places - predicted_places)

    precision = (
        true_positive / (true_positive + false_positive) if true_positive + false_positive else 0.0
    )

    recall = (
        true_positive / (true_positive + false_negative) if true_positive + false_negative else 0.0
    )

    return precision, recall


def event_accuracy(expected_rows, predicted_rows):
    correct = sum(
        normalize(expected["expected"]["event_type"]) == normalize(predicted.get("event_type", ""))
        for expected, predicted in zip(expected_rows, predicted_rows, strict=False)
    )

    return correct / len(expected_rows) if expected_rows else 0.0


def load_jsonl(path):
    return [
        json.loads(line)
        for line in Path(path).read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def main():
    parser = argparse.ArgumentParser(
        description="Evaluate EagleRadar predictions against labelled data."
    )

    parser.add_argument(
        "--predictions",
        required=True,
        help="Path to predictions JSONL file.",
    )

    args = parser.parse_args()

    expected_rows = load_jsonl("tests/fixtures/labelled_test_set.jsonl")

    predicted_rows = load_jsonl(args.predictions)

    expected_ids = [row["id"] for row in expected_rows]
    predicted_ids = [row["id"] for row in predicted_rows]

    if expected_ids != predicted_ids:
        raise SystemExit(
            "Error: prediction IDs must match the labelled test set " "in the same order."
        )

    precision, recall = location_metrics(expected_rows, predicted_rows)

    accuracy = event_accuracy(expected_rows, predicted_rows)

    print(f"Posts evaluated: {len(expected_rows)}")
    print(f"Location precision: {precision:.2%}")
    print(f"Location recall:    {recall:.2%}")
    print(f"Event type accuracy: {accuracy:.2%}")


if __name__ == "__main__":
    main()
