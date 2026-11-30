import argparse
import json
from pathlib import Path


def normalize(value):
    return str(value).strip().casefold()


def load_jsonl(path):
    return [
        json.loads(line)
        for line in Path(path).read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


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


def clustering_metrics(expected_rows, predicted_rows):
    true_positive = 0
    false_positive = 0
    false_negative = 0

    for i in range(len(expected_rows)):
        for j in range(i + 1, len(expected_rows)):
            expected_same = (
                expected_rows[i]["expected"]["cluster_id"]
                == expected_rows[j]["expected"]["cluster_id"]
            )

            predicted_same = predicted_rows[i].get("cluster_id") == predicted_rows[j].get(
                "cluster_id"
            )

            if expected_same and predicted_same:
                true_positive += 1
            elif not expected_same and predicted_same:
                false_positive += 1
            elif expected_same and not predicted_same:
                false_negative += 1

    precision = (
        true_positive / (true_positive + false_positive) if true_positive + false_positive else 0.0
    )

    recall = (
        true_positive / (true_positive + false_negative) if true_positive + false_negative else 0.0
    )

    return precision, recall


def main():
    parser = argparse.ArgumentParser(description="Evaluate EagleRadar predictions.")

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

    cluster_precision, cluster_recall = clustering_metrics(expected_rows, predicted_rows)

    print(f"Posts evaluated: {len(expected_rows)}")
    print(f"Location precision: {precision:.2%}")
    print(f"Location recall: {recall:.2%}")
    print(f"Event type accuracy: {accuracy:.2%}")
    print(f"Cluster precision: {cluster_precision:.2%}")
    print(f"Cluster recall: {cluster_recall:.2%}")


if __name__ == "__main__":
    main()
