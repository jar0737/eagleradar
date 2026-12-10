"""Nominatim fallback (FA-13), with a fake session: the tests never use the network."""

import pytest
import requests

from eagleradar.geo import nominatim
from eagleradar.geo.gazetteer import Place
from eagleradar.geo.geocoder import Geocoder, geocode_mentions
from eagleradar.geo.nominatim import Nominatim, from_env, pick

SZ = "Steglitz-Zehlendorf"
PLACES = [
    Place("Teltower Damm", "street", 52.421, 13.264, "osm", "Zehlendorf", SZ),
    Place("Hauptstraße", "street", 52.484, 13.352, "osm", "Schöneberg", "Tempelhof-Schöneberg"),
    Place("Hauptstraße", "street", 52.530, 13.140, "osm", "Staaken", "Spandau", part=1),
]

ZOO = {"name": "Zoologischer Garten Berlin", "lat": "52.508", "lon": "13.337", "place_rank": 30}


class FakeResponse:
    def __init__(self, hits):
        self._hits = hits

    def raise_for_status(self):
        pass

    def json(self):
        return self._hits


class FakeSession:
    """Answers every request with `hits`, or raises `error`."""

    def __init__(self, hits=(), error=None):
        self.headers = {}
        self.calls = []
        self._hits, self._error = list(hits), error

    def get(self, url, params, timeout):
        self.calls.append(params["q"])
        if self._error:
            raise self._error
        return FakeResponse(self._hits)


@pytest.fixture(autouse=True)
def no_waiting(monkeypatch):
    monkeypatch.setattr(nominatim.time, "sleep", lambda s: None)


def test_hit_named_like_the_mention_is_taken():
    assert pick("Zoologischer Garten", [ZOO]) == (52.508, 13.337)


def test_hit_with_another_name_is_not_taken():
    assert pick("Zoo Palast", [ZOO]) is None


def test_hits_far_apart_are_not_guessed():
    other = {**ZOO, "lat": "52.430", "lon": "13.200"}
    assert pick("Zoologischer Garten", [ZOO, other]) is None


def test_berlin_itself_is_no_marker():
    berlin = {"name": "Berlin", "lat": "52.5", "lon": "13.4", "place_rank": 8}
    assert pick("Berlin", [berlin]) is None


def test_at_most_one_request_per_second(monkeypatch):
    clock, waits = [100.0], []
    monkeypatch.setattr(nominatim.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(nominatim.time, "sleep", waits.append)
    client = Nominatim(session=FakeSession([ZOO]))
    client.find("Zoologischer Garten")
    clock[0] += 0.3
    client.find("Zoologischer Garten")
    assert waits == [pytest.approx(0.7)]


def test_user_agent_is_sent():
    session = FakeSession()
    Nominatim("eagleradar-test", session=session)
    assert session.headers["User-Agent"] == "eagleradar-test"


@pytest.mark.parametrize(("value", "on"), [(None, True), ("1", True), ("0", False)])
def test_on_by_default(monkeypatch, value, on):
    monkeypatch.setattr(nominatim, "load_dotenv", lambda: None)
    if value is None:
        monkeypatch.delenv("GEOCODER_ONLINE", raising=False)
    else:
        monkeypatch.setenv("GEOCODER_ONLINE", value)
    assert (from_env() is not None) == on


# With the database


def add_mentions(tx, *texts):
    # Only this test's mentions, so nothing else in the dev database is geocoded (rolled back)
    tx.execute("DELETE FROM place_mentions")
    post_id = tx.execute(
        "INSERT INTO posts (source, source_post_id, text, created_at)"
        " VALUES ('test', 'fa13', 'x', now()) RETURNING id"
    ).fetchone()[0]
    for text in texts:
        tx.execute(
            "INSERT INTO place_mentions (post_id, mention_text, detected_by)"
            " VALUES (%s, %s, 'regex')",
            (post_id, text),
        )
    tx.execute("DELETE FROM geocode_cache WHERE query = 'zoologischer garten'")
    return post_id


def stored(tx, post_id):
    return tx.execute(
        "SELECT mention_text, geocode_status, geocoded_by, ST_Y(geom) FROM place_mentions"
        " WHERE post_id = %s ORDER BY id",
        (post_id,),
    ).fetchall()


def test_unknown_name_is_found_online(tx):
    post_id = add_mentions(tx, "Teltower Damm", "Zoologischer Garten", "Hauptstraße")
    session = FakeSession([ZOO])
    counts = geocode_mentions(tx, Geocoder(PLACES), Nominatim(session=session))
    # Only the unknown name is sent; the ambiguous 'Hauptstraße' is not.
    assert session.calls == ["Zoologischer Garten"]
    assert stored(tx, post_id) == [
        ("Teltower Damm", "found", "gazetteer", pytest.approx(52.421)),
        ("Zoologischer Garten", "found", "nominatim", pytest.approx(52.508)),
        ("Hauptstraße", "ambiguous", None, None),
    ]
    assert counts["nominatim"] == 1


def test_each_name_is_asked_once(tx):
    add_mentions(tx, "Zoologischer Garten")
    session = FakeSession([])
    client = Nominatim(session=session)
    assert client.lookup(tx, "Zoologischer Garten") is None
    assert client.lookup(tx, "zoologischer  garten") is None  # cached "nothing found"
    assert session.calls == ["Zoologischer Garten"]


def test_without_internet_the_post_stays_without_place(tx):
    post_id = add_mentions(tx, "Zoologischer Garten", "Zoo Palast")
    session = FakeSession(error=requests.ConnectionError("offline"))
    client = Nominatim(session=session)
    geocode_mentions(tx, Geocoder(PLACES), client)
    assert client.error
    assert len(session.calls) == 1  # no more waiting for the network after the first error
    assert [row[1] for row in stored(tx, post_id)] == ["unknown", "unknown"]
    # A failure is not cached: the next run asks again.
    cached = tx.execute("SELECT 1 FROM geocode_cache WHERE query = 'zoologischer garten'")
    assert cached.fetchone() is None


def test_without_online_geocoder_nothing_is_sent(tx):
    post_id = add_mentions(tx, "Zoologischer Garten")
    geocode_mentions(tx, Geocoder(PLACES))
    assert stored(tx, post_id) == [("Zoologischer Garten", "unknown", None, None)]


def test_crossings_are_not_sent(tx):
    session = FakeSession([ZOO])
    assert Nominatim(session=session).lookup(tx, "Clayallee / Berliner Straße") is None
    assert session.calls == []


def test_placeholder_user_agent_is_replaced(monkeypatch):
    monkeypatch.setattr(nominatim, "load_dotenv", lambda: None)
    monkeypatch.setenv("GEOCODER_ONLINE", "1")
    monkeypatch.setenv("GEOCODER_USER_AGENT", "eagleradar (contact: you@example.org)")
    client = from_env()
    assert client._session.headers["User-Agent"] == nominatim.DEFAULT_USER_AGENT
