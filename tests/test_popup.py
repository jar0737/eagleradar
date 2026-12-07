"""Inhalt des Marker-Popups (FA-03)."""

from datetime import UTC, datetime

import folium
import pandas as pd

from eagleradar.ingest.import_posts import pseudonymize
from eagleradar.ui.popup import POPUP_WIDTH, format_time, popup_html, short_pseudonym
from eagleradar.ui.style import COLORS, EVENT_TYPES

PSEUDONYM = pseudonymize("jemand", "test-salt")  # wie beim Import: user_<64 Hex-Zeichen>

POST = {
    "source": "bluesky",
    "created_at": datetime(2026, 1, 3, 6, 52, tzinfo=UTC),
    "event_type": "verkehr",
    "text": "Ampeln am Teltower Damm aus, Kreuzung Berliner Straße total chaotisch.",
    "author_pseudonym": PSEUDONYM,
}


def test_shows_source_time_type_and_text():
    html = popup_html(POST)
    assert "Bluesky" in html
    assert "03.01.2026, 07:52 Uhr" in html  # Berliner Zeit, mit Datum
    assert "Verkehr" in html
    assert EVENT_TYPES["verkehr"]["color"] in html
    assert "Teltower Damm aus" in html


def test_time_is_berlin_time_in_summer_too():
    assert format_time(datetime(2026, 7, 1, 10, 0, tzinfo=UTC)) == "01.07.2026, 12:00 Uhr"
    assert format_time(pd.Timestamp("2026-01-03T06:52:00Z")) == "03.01.2026, 07:52 Uhr"


def test_author_only_as_short_pseudonym():
    html = popup_html(POST)
    assert short_pseudonym(PSEUDONYM) == "Nutzer_" + PSEUDONYM[5:9]
    assert f"als {short_pseudonym(PSEUDONYM)} (pseudonymisiert)" in html
    assert PSEUDONYM not in html  # nicht der ganze Hash


def test_a_name_in_the_database_is_never_shown():
    # NFA-03: auch ein Klarname in der Spalte wird nicht angezeigt
    html = popup_html({**POST, "author_pseudonym": "Max Mustermann"})
    assert "Mustermann" not in html
    assert "Nutzer_" in html
    assert short_pseudonym("Max Mustermann") == short_pseudonym("Max Mustermann")


def test_post_without_author_or_type():
    html = popup_html({**POST, "author_pseudonym": None, "event_type": None})
    assert "ohne Autor" in html
    assert f"background: {COLORS['muted']}" in html
    assert "</svg></span>Ohne Typ</b>" in html


def test_text_cannot_inject_html():
    html = popup_html({**POST, "text": "<script>alert(1)</script> & <b>fett</b>"})
    assert "<script>" not in html
    assert "&lt;script&gt;" in html
    assert "&amp;" in html


def test_place_is_shown_when_known():
    assert "Teltower Damm, Zehlendorf" in popup_html(
        POST, place="Teltower Damm", locality="Zehlendorf"
    )
    assert "Ort:" not in popup_html(POST)


def test_long_text_is_shortened():
    html = popup_html({**POST, "text": "Strom weg. " * 100})
    assert "…" in html
    assert html.count("Strom weg.") < 60


def test_works_with_a_dataframe_row():
    row = pd.DataFrame([POST]).iloc[0]
    assert "03.01.2026, 07:52 Uhr" in popup_html(row)


def test_renders_on_a_folium_map():
    # so hängt FA-02 das Popup an einen Marker
    m = folium.Map(location=[52.43, 13.26], zoom_start=13)
    folium.Marker(
        [52.4296, 13.2614], popup=folium.Popup(popup_html(POST), max_width=POPUP_WIDTH)
    ).add_to(m)
    page = m.get_root().render()
    assert short_pseudonym(PSEUDONYM) in page
    assert "07:52 Uhr" in page


def test_image_post_says_so():
    assert "Bildmeldung" in popup_html({**POST, "media_type": "bild"})
    assert "Bildmeldung" not in popup_html({**POST, "media_type": "text"})
    assert "Bildmeldung" not in popup_html(POST)  # ohne Medientyp: wie Text
