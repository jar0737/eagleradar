"""Pipeline: Orte in allen Beiträgen finden, speichern und geocoden.

uv run python -m eagleradar.pipeline
uv run python -m eagleradar.pipeline --predictions predictions.jsonl
"""

import argparse
import importlib.util
import json
import re
from collections import Counter
from itertools import combinations
from pathlib import Path

import psycopg

from eagleradar.db import connect
from eagleradar.geo.gazetteer import normalize, read_crossings_db, read_db
from eagleradar.geo.geocoder import CROSSING, Geocoder, geocode_mentions
from eagleradar.geo.nominatim import from_env
from eagleradar.nlp.place_extractor import extract_places, match_gazetteer, merge_places
from eagleradar.nlp.regex_detector import find_regex_places

HAS_GLINER = importlib.util.find_spec("gliner") is not None
STATION_WORDS = {"s", "u", "bahnhof"}  # nach normalize(): "S+U", "S-Bahnhof", "Bhf" gehören dazu
# "Kreuzung Teltower Damm", "Ecke Drakestraße", "Clayallee / Berliner Straße", "X und Y"
CROSSING_WORDS = re.compile(r"kreuzung|ecke|/|&|\bund\b", re.IGNORECASE)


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


def find_crossings(text: str, names: list[str], geocoder: Geocoder) -> list[str]:
    """Two streets from the post that really meet, if the text speaks of a crossing."""
    if not CROSSING_WORDS.search(text):
        return []
    pairs = combinations(dict.fromkeys(names), 2)
    return [f"{a}{CROSSING}{b}" for a, b in pairs if geocoder.crossings(a, b)]


def run(conn: psycopg.Connection, predictions: Path | None = None, online=None) -> Counter:
    """Alle Beiträge durchgehen. Der Aufrufer committet.

    `online`: Nominatim für Orte, die die Ortsliste nicht kennt (FA-13), None = nur offline.
    """
    posts = conn.execute("SELECT id, source_post_id, text FROM posts ORDER BY id").fetchall()
    report = Counter(posts=len(posts))
    rows = []
    geocoder = Geocoder(read_db(conn), read_crossings_db(conn))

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
            crossings = find_crossings(text, [p[0] for p in places], geocoder)
            cur.executemany(
                "INSERT INTO place_mentions (post_id, mention_text, detected_by, confidence)"
                " VALUES (%s, %s, 'crossing', 0.9)",
                [(post_id, crossing) for crossing in crossings],
            )
            report["with_place"] += bool(places)
            report["crossings"] += len(crossings)
            # FA-05: hier kommt der Ereignistyp dazu
            rows.append(
                {"id": source_post_id, "place_mentions": [p[0] for p in places], "event_type": None}
            )

    report.update(geocode_mentions(conn, geocoder, online))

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
            online = from_env()
            report = run(conn, args.predictions, online)
    except psycopg.OperationalError as exc:
        raise SystemExit(f"Datenbank nicht erreichbar (docker compose up -d): {exc}") from exc

    print(
        f"{report['posts']} Beiträge, {report['with_place']} mit Ortsangabe. "
        f"Geocoding: {report['found']} verortet ({report['nominatim']} über Nominatim), "
        f"{report['ambiguous']} mehrdeutig, {report['unknown']} unbekannt. "
        f"Kreuzungen: {report['crossings']}."
    )
    if online is None:
        print("Nominatim aus (GEOCODER_ONLINE=0).")
    elif online.error:
        print(f"Nominatim nicht nutzbar, offline weitergemacht: {online.error}")
    if not HAS_GLINER:
        print("Ohne GLiNER, nur Regex (uv sync --extra nlp).")


if __name__ == "__main__":
    main()
