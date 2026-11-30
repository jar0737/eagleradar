#!/usr/bin/env python3
"""
Export real posts for manual place-mention annotation and evaluate the extractor.

Usage:
    uv run python scripts/evaluate_place_extraction.py
        Loads posts from PostgreSQL, runs the extractor, and writes/updates
        data/real_data_evaluation.csv. Fill in the expected_places column
        manually, separating multiple place names with semicolons.

    uv run python scripts/evaluate_place_extraction.py --evaluate
        Evaluates the annotated CSV and writes data/real_data_errors.csv.

Expected database:
    A `posts` table with columns `id`, `source`, and `text`.
    Set DATABASE_URL in the environment (or in the project's .env file).
"""

from __future__ import annotations

import argparse
import csv
import os
import re
import sys
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

DATA_DIR = PROJECT_ROOT / "data"
EVALUATION_FILE = DATA_DIR / "real_data_evaluation.csv"
ERROR_FILE = DATA_DIR / "real_data_errors.csv"

EVALUATION_FIELDS = [
    "post_id",
    "source",
    "text",
    "predicted_places",
    "expected_places",
]


def normalize(value: str) -> str:
    """Normalize place names for case- and whitespace-insensitive comparison."""
    value = value.casefold().strip()
    value = re.sub(r"\s+", " ", value)
    value = re.sub(r"[.,;:!?]+$", "", value)
    return value


def split_places(value: str) -> set[str]:
    """Split semicolon-separated place names and normalize them."""
    if not value:
        return set()
    return {normalize(item) for item in value.split(";") if normalize(item)}


def source_to_post_source(source: str) -> str:
    """Map database source values to the PostSource values accepted by the model."""
    allowed = {"mastodon", "bluesky", "synthetic", "reddit"}
    value = (source or "").strip().casefold()
    return value if value in allowed else "synthetic"


def load_posts_from_database() -> list[dict[str, Any]]:
    """Load posts from PostgreSQL using DATABASE_URL."""
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        # Load .env when python-dotenv is installed.
        try:
            from dotenv import load_dotenv

            load_dotenv(PROJECT_ROOT / ".env")
        except ImportError:
            pass
        database_url = os.getenv("DATABASE_URL")

    if not database_url:
        raise RuntimeError("DATABASE_URL is not set. Add it to your .env file or environment.")

    try:
        import psycopg
    except ImportError as exc:
        raise RuntimeError(
            "psycopg is not installed. Install the project's database dependencies."
        ) from exc

    with psycopg.connect(database_url) as connection, connection.cursor() as cursor:
        cursor.execute(
            """
                SELECT id, source, text
                FROM posts
                WHERE text IS NOT NULL AND text <> ''
                ORDER BY id
                """
        )
        rows = cursor.fetchall()

    return [
        {"post_id": str(post_id), "source": source or "", "text": text or ""}
        for post_id, source, text in rows
    ]


def run_extraction(posts: list[dict[str, Any]]) -> list[dict[str, str]]:
    """Run the project's place extractor on each post."""
    from eagleradar.nlp.place_extractor import extract_places

    exported_rows: list[dict[str, str]] = []
    total = len(posts)

    for index, post in enumerate(posts, start=1):
        result = extract_places(
            post["text"],
            post_source=source_to_post_source(post["source"]),
            text_source="post_text",
        )
        predicted = sorted(
            {
                place.normalized_name.strip()
                for place in result.places
                if place.normalized_name and place.normalized_name.strip()
            }
        )

        exported_rows.append(
            {
                "post_id": post["post_id"],
                "source": post["source"],
                "text": post["text"],
                "predicted_places": "; ".join(predicted),
                "expected_places": "",
            }
        )
        print(f"\rProcessed {index}/{total} posts", end="", flush=True)

    if total:
        print()
    return exported_rows


def export_for_annotation() -> None:
    """Export predictions while preserving any annotations already entered."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    existing_annotations: dict[str, str] = {}
    if EVALUATION_FILE.exists():
        with EVALUATION_FILE.open("r", encoding="utf-8-sig", newline="") as file:
            for row in csv.DictReader(file):
                existing_annotations[str(row.get("post_id", ""))] = (
                    row.get("expected_places", "") or ""
                )

    posts = load_posts_from_database()
    rows = run_extraction(posts)

    for row in rows:
        row["expected_places"] = existing_annotations.get(row["post_id"], "")

    with EVALUATION_FILE.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=EVALUATION_FIELDS)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Exported {len(rows)} posts to: {EVALUATION_FILE}")
    print("Fill in 'expected_places' with the correct place names.")
    print("Separate multiple names with semicolons (;).")
    print("Then run this script with --evaluate.")


def evaluate() -> None:
    """Compare predicted and manually annotated place names."""
    if not EVALUATION_FILE.exists():
        raise FileNotFoundError(
            f"{EVALUATION_FILE} not found. Run the script without --evaluate first."
        )

    with EVALUATION_FILE.open("r", encoding="utf-8-sig", newline="") as file:
        rows = list(csv.DictReader(file))

    tp = fp = fn = 0
    error_rows: list[dict[str, str]] = []
    annotated_posts = 0

    for row in rows:
        predicted = split_places(row.get("predicted_places", ""))
        expected = split_places(row.get("expected_places", ""))

        # Ignore posts that have not yet been manually annotated.
        if not row.get("expected_places", "").strip():
            continue

        annotated_posts += 1
        post_tp = predicted & expected
        post_fp = predicted - expected
        post_fn = expected - predicted

        tp += len(post_tp)
        fp += len(post_fp)
        fn += len(post_fn)

        if post_fp or post_fn:
            error_rows.append(
                {
                    "post_id": row.get("post_id", ""),
                    "source": row.get("source", ""),
                    "text": row.get("text", ""),
                    "predicted_places": row.get("predicted_places", ""),
                    "expected_places": row.get("expected_places", ""),
                    "true_positives": "; ".join(sorted(post_tp)),
                    "false_positives": "; ".join(sorted(post_fp)),
                    "false_negatives": "; ".join(sorted(post_fn)),
                }
            )

    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    error_fields = [
        "post_id",
        "source",
        "text",
        "predicted_places",
        "expected_places",
        "true_positives",
        "false_positives",
        "false_negatives",
    ]
    with ERROR_FILE.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=error_fields)
        writer.writeheader()
        writer.writerows(error_rows)

    print(f"\nEvaluation based on {annotated_posts} annotated posts")
    print(f"TP:        {tp}")
    print(f"FP:        {fp}")
    print(f"FN:        {fn}")
    print(f"Precision: {precision:.2%}")
    print(f"Recall:    {recall:.2%}")
    print(f"F1-score:  {f1:.2%}")
    print(f"\nErrors written to: {ERROR_FILE}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--evaluate",
        action="store_true",
        help="Evaluate the manually annotated CSV instead of exporting posts.",
    )
    args = parser.parse_args()

    try:
        if args.evaluate:
            evaluate()
        else:
            export_for_annotation()
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()
