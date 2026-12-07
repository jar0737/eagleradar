"""Karte mit Markern (FA-02), Markerform und Legende (FA-08)."""

import json
import re
import time
from datetime import UTC, datetime

import pandas as pd

from eagleradar.ui.map import HOME, build_map, legend_html, marker_html, marker_shape
from eagleradar.ui.style import COLORS, EVENT_TYPES, MEDIA_LABELS

T0 = datetime(2026, 1, 3, 6, 52, tzinfo=UTC)  # 07:52 in Berlin


def posts(*rows: tuple[str | None, float, float]) -> pd.DataFrame:
    """rows: (Ereignistyp, lat, lon)."""
    return pd.DataFrame(
        {
            "id": range(1, len(rows) + 1),
            "source": "bluesky",
            "created_at": [T0] * len(rows),
            "event_type": pd.Series([t for t, _, _ in rows], dtype="object"),
            "text": "Ampeln am Teltower Damm aus",
            "author_pseudonym": "user_c7e6abc2d1",
            "place": "Teltower Damm",
            "lat": [lat for _, lat, _ in rows],
            "lon": [lon for _, _, lon in rows],
        }
    )


def render(frame: pd.DataFrame) -> str:
    return build_map(frame).get_root().render()


def test_starts_on_steglitz_zehlendorf():
    html = render(posts())
    assert "fitBounds" in html
    (south, west), (north, east) = HOME
    assert f"[{south}, {west}], [{north}, {east}]" in html


def test_one_marker_per_post_at_its_place():
    html = render(posts(("verkehr", 52.4296, 13.2614), ("brand", 52.4313, 13.3097)))
    assert html.count("L.marker(") == 2
    assert "[52.4296, 13.2614]" in html
    assert "[52.4313, 13.3097]" in html


def test_marker_has_type_color_icon_and_a_name_for_screen_readers():
    html = render(posts(("verkehr", 52.43, 13.26)))
    assert EVENT_TYPES["verkehr"]["color"] in html
    assert '"title": "Verkehr: Teltower Damm"' in html


def test_post_without_type_is_grey():
    assert COLORS["muted"] in marker_html(None)
    assert COLORS["muted"] in marker_html("sonstiges")  # Typ, den die UI nicht kennt


def test_dark_text_on_the_yellow_marker():
    assert EVENT_TYPES["stromausfall"]["ink"] in marker_html("stromausfall")


def test_text_is_a_circle_and_image_a_diamond():
    text = marker_html("brand", "text")
    image = marker_html("brand", "bild")
    assert 'data-shape="circle"' in text and "border-radius: 50%" in text
    assert 'data-shape="diamond"' in image and "rotate(45deg)" in image
    # Farbe und Symbol bleiben gleich, nur die Form wechselt
    assert EVENT_TYPES["brand"]["color"] in image
    assert EVENT_TYPES["brand"]["icon"] in image


def test_missing_or_unknown_media_type_counts_as_text():
    assert marker_shape(None) == marker_shape(float("nan")) == marker_shape("video") == "circle"
    assert marker_shape("bild") == "diamond"


def test_image_posts_get_the_diamond_on_the_map():
    frame = posts(("verkehr", 52.43, 13.26), ("verkehr", 52.44, 13.27))
    frame["media_type"] = ["text", "bild"]
    html = render(frame)
    # nur die Marker zählen, nicht die Legende
    shapes = re.findall(r'"html": "\\u003cdiv data-shape=\\"(\w+)', html)
    assert sorted(shapes) == ["circle", "diamond"]
    assert '"title": "Verkehr, Bildmeldung: Teltower Damm"' in html


def test_posts_without_media_column_still_render_as_circles():
    html = render(posts(("verkehr", 52.43, 13.26)))  # z. B. alte Daten ohne media_type
    assert re.findall(r'"html": "\\u003cdiv data-shape=\\"(\w+)', html) == ["circle"]


def test_legend_explains_types_and_shapes():
    legend = legend_html()
    for event in EVENT_TYPES.values():
        assert event["label"] in legend
    assert "Ohne Typ" in legend
    for label in MEDIA_LABELS.values():
        assert label in legend
    assert "rotate(45deg)" in legend and "border-radius: 50%" in legend


def test_legend_is_on_the_map_and_can_be_collapsed():
    html = render(posts())
    assert "position: 'bottomleft'" in html
    assert "er-legend" in html and "\\u003cdetails" in html
    assert "disableClickPropagation" in html  # Klick auf die Legende verschiebt die Karte nicht


def test_legend_follows_dark_mode():
    from eagleradar.ui.style import COLORS_DARK

    light = render(posts())
    dark = build_map(posts(), dark=True).get_root().render()
    assert f".er-legend {{ background: {COLORS['surface']}" in light
    assert f".er-legend {{ background: {COLORS_DARK['surface']}" in dark


def test_map_cannot_be_moved_far_from_berlin():
    html = re.sub(r"\s", "", render(posts()))
    assert '"maxBounds":[[51.9,12.4,],[53.1,14.4,],]' in html


def test_title_is_plain_text():
    # Leaflet setzt den Titel als Text; HTML-Escaping würde "&amp;" anzeigen
    frame = posts(("verkehr", 52.43, 13.26))
    frame["place"] = "Ecke Kurfürstendamm & Uhlandstraße"
    (raw,) = re.findall(r'"title": ("[^"]*")', render(frame))
    assert json.loads(raw) == "Verkehr: Ecke Kurfürstendamm & Uhlandstraße"


def test_posts_at_the_same_spot_stay_reachable():
    html = render(posts(("verkehr", 52.4296, 13.2614), ("verkehr", 52.4296, 13.2614)))
    assert "markerClusterGroup" in html
    assert '"spiderfyOnMaxZoom": true' in html
    assert "disableClusteringAtZoom" not in html


def test_marker_opens_the_popup():
    html = render(posts(("verkehr", 52.43, 13.26)))
    assert "bindPopup" in html
    assert "07:52 Uhr" in html
    assert "Nutzer_c7e6" in html


def test_tiles_need_no_api_key_and_are_credited():
    html = render(posts())
    assert "tile.openstreetmap.org" in html
    assert r"OpenStreetMap\u003c/a\u003e-Mitwirkende" in html  # als JSON escaped
    assert "imperial: false" in html


def test_tiles_are_muted_and_dark_in_dark_mode():
    assert ".leaflet-tile-pane { filter: saturate(.3)" in render(posts())
    dark = build_map(posts(), dark=True).get_root().render()
    assert ".leaflet-tile-pane { filter: invert(1)" in dark


def test_fast_enough_for_the_sample():
    # NFA-02: Karte in unter 3 Sekunden; das Bauen darf davon nur einen Bruchteil brauchen
    many = posts(*[("verkehr", 52.40 + i / 10_000, 13.20 + i / 10_000) for i in range(500)])
    began = time.perf_counter()
    render(many)
    assert time.perf_counter() - began < 1.0


def test_load_posts_gives_one_point_per_post(tx):
    from eagleradar.ui.data import load_posts

    post = tx.execute(
        "INSERT INTO posts (source, source_post_id, text, created_at)"
        " VALUES ('test-map', 'm1', 'Kreuzung Teltower Damm / Berliner Straße', now()) RETURNING id"
    ).fetchone()[0]
    tx.execute(
        "INSERT INTO place_mentions (post_id, mention_text, detected_by, confidence,"
        " geocode_status, geocoded_by, geom) VALUES"
        " (%(p)s, 'Teltower Damm', 'regex', 0.9, 'found', 'gazetteer',"
        "  ST_SetSRID(ST_MakePoint(13.264, 52.421), 4326)),"
        " (%(p)s, 'Teltower Damm / Berliner Straße', 'crossing', 0.9, 'found', 'intersection',"
        "  ST_SetSRID(ST_MakePoint(13.26052, 52.435), 4326)),"
        " (%(p)s, 'Hauptstraße', 'regex', 0.9, 'ambiguous', NULL, NULL)",
        {"p": post},
    )
    row = load_posts(tx).set_index("id").loc[post]
    assert row["place_status"] == "placed"
    assert (row["place"], row["lat"], row["lon"]) == (
        "Teltower Damm / Berliner Straße",
        52.435,
        13.26052,
    )


def test_best_point_is_the_most_precise_place(tx):
    from eagleradar.geo.gazetteer import Place, load
    from eagleradar.ui.data import load_posts

    load(
        tx,
        [
            Place("Zehlendorf", "locality", 52.43, 13.25, "alkis", "Zehlendorf", "SZ"),
            Place("Teltower Damm", "street", 52.421, 13.264, "osm", "Zehlendorf", "SZ"),
            Place("Südkreuz", "station", 52.4763, 13.3654, "osm", "Schöneberg", "TS"),
            Place("Wannsee", "locality", 52.4197, 13.1345, "alkis", "Wannsee", "SZ"),
        ],
    )

    def post(key: str, mentions: list[tuple[str, float, float, float]]) -> int:
        post_id = tx.execute(
            "INSERT INTO posts (source, source_post_id, text, created_at)"
            " VALUES ('test-map', %s, 'x', now()) RETURNING id",
            (key,),
        ).fetchone()[0]
        for text, confidence, lat, lon in mentions:
            tx.execute(
                "INSERT INTO place_mentions (post_id, mention_text, detected_by, confidence,"
                " geocode_status, geocoded_by, geom) VALUES (%s, %s, 'regex', %s, 'found',"
                " 'gazetteer', ST_SetSRID(ST_MakePoint(%s, %s), 4326))",
                (post_id, text, confidence, lon, lat),
            )
        return post_id

    # Das Ortsteil hat die höhere Konfidenz, die Straße ist trotzdem genauer
    street = post(
        "s1", [("Teltower Damm", 0.88, 52.421, 13.264), ("Zehlendorf", 0.98, 52.43, 13.25)]
    )
    # "Bhf Südkreuz: Züge Richtung Wannsee": der zuerst genannte Ort zählt
    first = post(
        "s2", [("Bhf Südkreuz", 0.88, 52.4763, 13.3654), ("Wannsee", 0.98, 52.4197, 13.1345)]
    )
    posts = load_posts(tx).set_index("id")
    assert posts.loc[street, "place"] == "Teltower Damm"
    assert posts.loc[first, "place"] == "Bhf Südkreuz"
