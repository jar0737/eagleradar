"""Turn place names into coordinates with the local gazetteer (FA-06). Works offline.

Geocode all place mentions in the database that have no coordinates yet:
    uv run python -m eagleradar.geo.geocoder

Try a single name:
    uv run python -m eagleradar.geo.geocoder "Bhf Südkreuz"
"""

import re
import sys
from collections import Counter, defaultdict
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from itertools import product
from typing import TYPE_CHECKING

import psycopg

from eagleradar.geo.gazetteer import (
    Crossing,
    Place,
    distance_m,
    normalize,
    read_crossings_db,
    read_db,
)

if TYPE_CHECKING:  # nominatim imports this module
    from eagleradar.geo.nominatim import Nominatim

AREAS = ("locality", "district")  # most precise first
# Which place represents several that are at the same spot, e.g. a station and its street.
PRIORITY = {"landmark": 0, "station": 1, "street": 2}
# A station can be far from the middle of the street it is named after (up to 1.1 km in Berlin).
SAME_SPOT_M = 1500
MAX_INFLECTED_WORDS = 3  # limits the number of spellings tried for a long text
CROSSING = " / "  # mention text of a crossing, e.g. 'Teltower Damm / Berliner Straße'


@dataclass(frozen=True)
class Result:
    status: str  # 'found', 'ambiguous' or 'unknown'
    place: Place | None = None  # only for 'found'
    candidates: tuple[Place, ...] = ()  # only for 'ambiguous', one per possible place


class Geocoder:
    def __init__(self, places: Iterable[Place], crossings: Iterable[Crossing] = ()):
        self._index: dict[str, list[Place]] = defaultdict(list)
        for place in places:
            for key in {normalize(place.name), *place.variants}:
                self._index[key].append(place)
        self._crossings: dict[tuple[str, str], list[Crossing]] = defaultdict(list)
        for crossing in crossings:
            self._crossings[_pair(crossing.street_a, crossing.street_b)].append(crossing)

    def geocode(self, name: str, hints: Iterable[str] = ()) -> Result:
        """Find a place. `hints` are other place names from the same post.

        If a name fits several places and no hint decides, nothing is guessed: a wrong marker
        could send help to the wrong part of the city.
        """
        if CROSSING in name:
            first, second = name.split(CROSSING, 1)
            return self.geocode_crossing(first, second, hints)
        matches = self._lookup(name)
        if not matches:
            return Result("unknown")
        for kind in AREAS:  # 'Wannsee' alone means the locality, 'S Wannsee' the station
            areas = [p for p in matches if p.kind == kind]
            if areas:
                return Result("found", areas[0])
        matches = self._apply_hints(matches, hints)
        spots = _group(matches)
        if len(spots) == 1:
            return Result("found", _representative(spots[0]))
        return Result("ambiguous", candidates=tuple(_representative(spot) for spot in spots))

    def crossings(self, first: str, second: str) -> list[Crossing]:
        """Every spot where two streets, as written in a post, meet."""
        streets = [{p.name for p in self._lookup(n) if p.kind == "street"} for n in (first, second)]
        return [
            c for a in streets[0] for b in streets[1] for c in self._crossings.get(_pair(a, b), [])
        ]

    def geocode_crossing(self, first: str, second: str, hints: Iterable[str] = ()) -> Result:
        found = self.crossings(first, second)
        if not found:
            return Result("unknown")
        # Two streets can meet more than once: an Ortsteil from the post decides
        areas = [p for hint in hints for p in self._lookup(hint) if p.kind in AREAS]
        for kind in AREAS:
            kept = [
                c for c in found if getattr(c, kind) in {p.name for p in areas if p.kind == kind}
            ]
            if kept:
                found = kept
                break
        spots = tuple(_crossing_place(c) for c in found)
        return (
            Result("found", spots[0]) if len(spots) == 1 else Result("ambiguous", candidates=spots)
        )

    def _lookup(self, name: str) -> list[Place]:
        for key in _spellings(normalize(name)):
            if key in self._index:
                return self._index[key]
        return []

    def _apply_hints(self, matches: list[Place], hints: Iterable[str]) -> list[Place]:
        """Keep the matches in a locality (or else a district) that a hint names."""
        areas = [p for hint in hints for p in self._lookup(hint) if p.kind in AREAS]
        for kind in AREAS:
            names = {p.name for p in areas if p.kind == kind}
            kept = [p for p in matches if getattr(p, kind) in names]
            if kept:
                return kept
        return matches


def _pair(a: str, b: str) -> tuple[str, str]:
    return tuple(sorted((normalize(a), normalize(b))))


def _crossing_place(c: Crossing) -> Place:
    name = f"{c.street_a}{CROSSING}{c.street_b}"
    return Place(name, "intersection", c.lat, c.lon, "osm", c.locality, c.district)


def _spellings(norm: str) -> Iterator[str]:
    """The name itself first, then forms it may have inside a German sentence."""
    yield norm
    short = re.sub(r" \d+ ?[a-z]?$", "", norm)  # house number: 'clayallee 12a'
    if short != norm:
        yield short
    words = short.split()
    # 'in der Argentinischen Allee', 'am Schlesischen Tor', 'an der Krummen Lanke'
    forms = [
        [word, word[:-2] + "e", word[:-2] + "es", word[:-2] + "er"]
        if len(word) > 4 and word.endswith("en")
        else [word]
        for word in words
    ]
    if sum(len(f) > 1 for f in forms) <= MAX_INFLECTED_WORDS:
        for combination in list(product(*forms))[1:]:
            yield " ".join(combination)
    # 'des Teltower Damms', 'des Alexanderplatzes'
    if short.endswith("es"):
        yield short[:-2]
    if short.endswith("s"):
        yield short[:-1]


def _same_spot(a: Place, b: Place) -> bool:
    if a.kind == b.kind == "street" and a.name == b.name:
        return a.part == b.part
    return distance_m((a.lat, a.lon), (b.lat, b.lon)) <= SAME_SPOT_M


def _group(places: list[Place]) -> list[list[Place]]:
    """Group matches that mean the same spot."""
    groups: list[list[Place]] = []
    for place in places:
        near = [g for g in groups if any(_same_spot(place, other) for other in g)]
        groups = [g for g in groups if g not in near] + [[place, *(p for g in near for p in g)]]
    return groups


def _representative(places: list[Place]) -> Place:
    # Of a street with several sections, the longest one.
    return min(places, key=lambda p: (PRIORITY[p.kind], -p.length_m))


def geocode_mentions(
    conn: psycopg.Connection, geocoder: Geocoder | None = None, online: "Nominatim | None" = None
) -> Counter:
    """Geocode all mentions without coordinates and store the result. The caller commits.

    `online` (nominatim.Nominatim) is asked for names the gazetteer does not know; ambiguous
    ones are not sent, it would only guess. Coordinates that exist already (set by hand, ...)
    are never changed. Running it again after an update of the gazetteer retries the ambiguous
    and unknown names.
    """
    geocoder = geocoder or Geocoder(read_db(conn), read_crossings_db(conn))
    rows = conn.execute(
        "SELECT m.id, m.mention_text,"
        " ARRAY(SELECT o.mention_text FROM place_mentions o"
        "       WHERE o.post_id = m.post_id AND o.id <> m.id)"
        " FROM place_mentions m WHERE m.geom IS NULL ORDER BY m.id"
    ).fetchall()
    counts: Counter = Counter()
    with conn.cursor() as cur:
        for mention_id, text, others in rows:
            result = geocoder.geocode(text, hints=others)
            status, point = result.status, None
            if result.place:
                point = result.place.lat, result.place.lon
                by = "intersection" if result.place.kind == "intersection" else "gazetteer"
            elif status == "unknown" and online:
                by = "nominatim"
                point = online.lookup(conn, text)
                if point:
                    status = "found"
                    counts["nominatim"] += 1  # also counted in 'found'
            counts[status] += 1
            if point:
                lat, lon = point
                cur.execute(
                    "UPDATE place_mentions SET geocode_status = 'found', geocoded_by = %s,"
                    " geom = ST_SetSRID(ST_MakePoint(%s, %s), 4326) WHERE id = %s",
                    (by, lon, lat, mention_id),
                )
            else:
                cur.execute(
                    "UPDATE place_mentions SET geocode_status = %s WHERE id = %s",
                    (status, mention_id),
                )
    return counts


def _print_result(result: Result) -> None:
    print(result.status)
    for p in (result.place,) if result.place else result.candidates:
        print(f"  {p.name} ({p.kind}), {p.locality or p.district}: {p.lat:.5f}, {p.lon:.5f}")


def main() -> None:
    from eagleradar.db import connect
    from eagleradar.geo.nominatim import from_env

    try:
        with connect(connect_timeout=5) as conn:
            if conn.execute("SELECT count(*) FROM places").fetchone()[0] == 0:
                raise SystemExit("No places loaded: uv run python -m eagleradar.geo.gazetteer")
            if len(sys.argv) > 1:
                _print_result(Geocoder(read_db(conn)).geocode(sys.argv[1], hints=sys.argv[2:]))
            else:
                counts = geocode_mentions(conn, online=from_env())
                print(", ".join(f"{n} {status}" for status, n in counts.items()) or "nothing to do")
    except (psycopg.errors.UndefinedTable, psycopg.errors.UndefinedColumn):
        raise SystemExit("The database schema is outdated. Run db/schema.sql first.") from None
    except psycopg.OperationalError as exc:
        raise SystemExit(f"Cannot reach the database (docker compose up -d): {exc}") from exc


if __name__ == "__main__":
    main()
