"""Pipeline: Orte und Ereignistyp in allen Beiträgen finden, speichern und geocoden.

uv run python -m eagleradar.pipeline
uv run python -m eagleradar.pipeline --predictions predictions.jsonl
"""

import argparse
import importlib.util
import json
from collections import Counter
from pathlib import Path

import psycopg

from eagleradar.db import connect
from eagleradar.geo.gazetteer import normalize
from eagleradar.geo.geocoder import geocode_mentions
from eagleradar.nlp.event_classifier import classify_event
from eagleradar.nlp.place_extractor import extract_places, match_gazetteer, merge_places
from eagleradar.nlp.regex_detector import find_regex_places

HAS_GLINER = importlib.util.find_spec("gliner") is not None
STATION_WORDS = {"s", "u", "bahnhof"}  # nach normalize(): "S+U", "S-Bahnhof", "Bhf" gehören dazu


def _name(place) -> str:
    # Die Ortserkennung macht aus "S Wannsee" nur "Wannsee", das wäre der Ortsteil.
    # Mit Präfix geben wir den Text weiter, wie er im Beitrag steht.
    if normalize(place.text).split(" ")[0] in STATION_WORDS:
        return place.text
    return place.normalized_name


def find_places(text: str) -> list[tuple[str, str, float]]:
    """(Name, Erkennungsmethode, Konfidenz) je gefundenem Ort."""
    if HAS_GLINER:
        places = extract_places(text).places
    else:  # ohne das Extra "nlp" nur Regex
        places = match_gazetteer(merge_places(find_regex_places(text)))
    return [(_name(p), "+".join(p.detected_by), p.confidence) for p in places]


def event_type(text: str) -> str | None:
    """FA-05. "sonstiges" kennt die UI nicht, None zeigt sie als "Ohne Typ"."""
    event = classify_event(text)
    return None if event == "sonstiges" else event


def run(conn: psycopg.Connection, predictions: Path | None = None) -> Counter:
    """Alle Beiträge durchgehen. Der Aufrufer committet."""
    posts = conn.execute("SELECT id, source_post_id, text FROM posts ORDER BY id").fetchall()
    report = Counter(posts=len(posts))
    rows = []

    with conn.cursor() as cur:
        for post_id, source_post_id, text in posts:
            places = find_places(text)
            # Unsere alten Treffer ersetzen; von Hand gesetzte Orte und OCR bleiben
            cur.execute(
                "DELETE FROM place_mentions WHERE post_id = %s"
                " AND image_id IS NULL AND detected_by <> 'manual'",
                (post_id,),
            )
            cur.executemany(
                "INSERT INTO place_mentions (post_id, mention_text, detected_by, confidence)"
                " VALUES (%s, %s, %s, %s)",
                [(post_id, *place) for place in places],
            )
            report["with_place"] += bool(places)
            event = event_type(text)
            cur.execute("UPDATE posts SET event_type = %s WHERE id = %s", (event, post_id))
            names = [p[0] for p in places]
            rows.append({"id": source_post_id, "place_mentions": names, "event_type": event})

    report.update(geocode_mentions(conn))

    if predictions:
        lines = (json.dumps(row, ensure_ascii=False) for row in rows)
        predictions.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Orte finden und geocoden.")
    parser.add_argument("--predictions", type=Path, help="Ergebnisse für scripts/evaluate.py")
    args = parser.parse_args()

    try:
        with connect(connect_timeout=5) as conn:
            if conn.execute("SELECT count(*) FROM places").fetchone()[0] == 0:
                raise SystemExit("Keine Orte geladen: uv run python -m eagleradar.geo.gazetteer")
            report = run(conn, args.predictions)
    except psycopg.OperationalError as exc:
        raise SystemExit(f"Datenbank nicht erreichbar (docker compose up -d): {exc}") from exc

    print(
        f"{report['posts']} Beiträge, {report['with_place']} mit Ortsangabe. "
        f"Geocoding: {report['found']} verortet, {report['ambiguous']} mehrdeutig, "
        f"{report['unknown']} unbekannt."
    )
    if not HAS_GLINER:
        print("Ohne GLiNER, nur Regex (uv sync --extra nlp).")


if __name__ == "__main__":
    main()
