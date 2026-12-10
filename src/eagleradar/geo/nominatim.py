"""Online fallback for names the gazetteer does not know (FA-13): Nominatim (OpenStreetMap).

On by default, GEOCODER_ONLINE=0 turns it off. Without internet, or when the service fails,
the run goes on offline (NFA-07). Every answer is kept in geocode_cache, so a name is sent
only once, and at most one request per second is sent (Nominatim usage policy).
"""

import os
import time

import psycopg
import requests
from dotenv import load_dotenv

from eagleradar.geo.gazetteer import distance_m, normalize
from eagleradar.geo.geocoder import CROSSING, SAME_SPOT_M

URL = "https://nominatim.openstreetmap.org/search"
BERLIN = "13.088,52.675,13.761,52.338"  # viewbox: west, north, east, south
DEFAULT_USER_AGENT = "eagleradar/0.1 (student project, https://github.com/jar0737/eagleradar)"
MIN_INTERVAL_S = 1.0
TIMEOUT_S = (5, 20)  # connect (fails fast without internet), read (broad queries are slow)
# Coarser results (Berlin itself, the state) are no useful marker. Ortsteile have 18-20.
MIN_PLACE_RANK = 18


class Nominatim:
    def __init__(self, user_agent: str = DEFAULT_USER_AGENT, session=None):
        self._session = session or requests.Session()
        self._session.headers["User-Agent"] = user_agent
        self._last_request = -MIN_INTERVAL_S
        self.error: str | None = None  # after the first failure the run waits for nothing

    def lookup(self, conn: psycopg.Connection, name: str) -> tuple[float, float] | None:
        """(lat, lon) of a name in Berlin, or None. Uses and fills geocode_cache."""
        if CROSSING in name:  # 'A / B': Nominatim does not know crossings
            return None
        key = normalize(name)
        cached = conn.execute(
            "SELECT ST_Y(geom), ST_X(geom) FROM geocode_cache WHERE query = %s", (key,)
        ).fetchone()
        if cached:
            return cached if cached[0] is not None else None
        if self.error:
            return None
        try:
            point = self.find(name)
        except requests.RequestException as exc:
            self.error = str(exc)
            return None  # not cached: next run asks again
        lat, lon = point or (None, None)
        conn.execute(
            "INSERT INTO geocode_cache (query, geom, provider) VALUES"
            " (%s, ST_SetSRID(ST_MakePoint(%s::float8, %s::float8), 4326), 'nominatim')"
            " ON CONFLICT (query) DO UPDATE SET geom = EXCLUDED.geom, fetched_at = now()",
            (key, lon, lat),
        )
        return point

    def find(self, name: str) -> tuple[float, float] | None:
        """Ask Nominatim. Raises requests.RequestException when it cannot answer."""
        wait = self._last_request + MIN_INTERVAL_S - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        try:
            response = self._session.get(
                URL,
                params={
                    "q": name,
                    "format": "jsonv2",
                    "viewbox": BERLIN,
                    "bounded": 1,
                    "countrycodes": "de",
                    "accept-language": "de",
                    "limit": 5,
                },
                timeout=TIMEOUT_S,
            )
        finally:
            self._last_request = time.monotonic()
        response.raise_for_status()
        return pick(name, response.json())


def pick(name: str, hits: list[dict]) -> tuple[float, float] | None:
    """The point the hits agree on, or None.

    Nominatim always has a best guess. We take it only if the result is really named like the
    mention and all such results are at one spot: a wrong marker is worse than none.
    """
    key = f" {normalize(name)} "
    points = [
        (float(hit["lat"]), float(hit["lon"]))
        for hit in hits
        if hit.get("place_rank", 30) >= MIN_PLACE_RANK
        and key in f" {normalize(hit.get('name') or '')} "
    ]
    if not points or any(distance_m(points[0], p) > SAME_SPOT_M for p in points):
        return None
    return points[0]


def from_env() -> Nominatim | None:
    """The online geocoder, unless GEOCODER_ONLINE=0."""
    load_dotenv()
    if os.getenv("GEOCODER_ONLINE", "1") == "0":
        return None
    user_agent = os.getenv("GEOCODER_USER_AGENT", "")
    if not user_agent or "example.org" in user_agent:  # placeholder from an old .env.example
        user_agent = DEFAULT_USER_AGENT  # Nominatim blocks it with 403
    return Nominatim(user_agent)
