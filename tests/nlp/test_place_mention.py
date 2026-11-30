import pytest
from pydantic import ValidationError

from eagleradar.nlp.place_mention import PlaceMention


# Prüft, ob ein PlaceMention mit gültigen Daten erstellt werden kann
def test_place_mention_creation():
    place = PlaceMention(
        text="Skalitzer Str.",
        normalized_name="Skalitzer Straße",
        type="street",
        start=20,
        end=34,
        detected_by=["regex"],
        confidence=0.95,
        post_source="synthetic",
        text_source="video_description",
    )

    # Prüft, ob die übergebenen Werte korrekt gespeichert wurden
    assert place.text == "Skalitzer Str."
    assert place.normalized_name == "Skalitzer Straße"
    assert place.type == "street"
    assert place.post_source == "synthetic"
    assert place.text_source == "video_description"


# Prüft, ob ein ungültiger Konfidenzwert abgelehnt wird
def test_invalid_confidence():
    with pytest.raises(ValidationError):
        PlaceMention(
            text="Kreuzberg",
            normalized_name="Kreuzberg",
            type="district",
            start=0,
            end=9,
            detected_by=["regex"],
            confidence=1.5,
            post_source="synthetic",
            text_source="voice_to_text",
        )


# Prüft, ob ungültige Textpositionen abgelehnt werden
def test_invalid_positions():
    with pytest.raises(ValidationError):
        PlaceMention(
            text="Kreuzberg",
            normalized_name="Kreuzberg",
            type="district",
            start=10,
            end=5,
            detected_by=["regex"],
            confidence=0.9,
            post_source="synthetic",
            text_source="hasthag_names",
        )


# Prüft, ob eine nicht erlaubte Textquelle abgelehnt wird
def test_invalid_source():
    with pytest.raises(ValidationError):
        PlaceMention(
            text="Kreuzberg",
            normalized_name="Kreuzberg",
            type="district",
            start=0,
            end=9,
            detected_by=["regex"],
            confidence=0.9,
            post_source="synthetic",
            text_source="unknown",
        )
