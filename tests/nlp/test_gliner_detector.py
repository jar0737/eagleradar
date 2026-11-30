from unittest.mock import patch

from eagleradar.nlp.gliner_detector import find_gliner_places


# Prüft, ob GLiNER erkannte Orte als PlaceMention zurückgibt
def test_find_gliner_places_returns_place_mentions():
    text = "Ich gehe zum Alexanderplatz."

    # Simuliert einen Treffer des GLiNER-Modells
    fake_entities = [
        {
            "text": "Alexanderplatz",
            "label": "landmark",
            "start": 13,
            "end": 27,
            "score": 0.94,
        }
    ]

    # Ersetzt das echte Modell durch ein simuliertes Modell
    with patch("eagleradar.nlp.gliner_detector.load_model") as mock_load:
        mock_load.return_value.predict_entities.return_value = fake_entities

        results = find_gliner_places(text)

    # Prüft die erkannten Ortsdaten
    assert len(results) == 1
    assert results[0].text == "Alexanderplatz"
    assert results[0].normalized_name == "Alexanderplatz"
    assert results[0].type == "landmark"
    assert results[0].detected_by == ["gliner"]
    assert results[0].confidence == 0.94


# Prüft, ob bei leerem Text eine leere Liste zurückgegeben wird
def test_find_gliner_places_empty_text():
    assert find_gliner_places("") == []


# Prüft, ob die Position des erkannten Ortes im Text korrekt übernommen wird
def test_find_gliner_places_preserves_positions():
    text = "Treffen am Alexanderplatz."

    # Simuliert einen GLiNER-Treffer
    fake_entities = [
        {
            "text": "Alexanderplatz",
            "label": "landmark",
            "start": 11,
            "end": 25,
            "score": 0.94,
        }
    ]

    # Verwendet ein simuliertes Modell statt des echten GLiNER-Modells
    with patch("eagleradar.nlp.gliner_detector.load_model") as mock_load:
        mock_load.return_value.predict_entities.return_value = fake_entities

        results = find_gliner_places(text)

    # Vergleicht die gespeicherten Positionen mit dem ursprünglichen Text
    assert text[results[0].start : results[0].end] == "Alexanderplatz"


# Prüft, ob die angegebene Quelle übernommen wird
def test_find_gliner_places_uses_source():
    text = "Ich gehe zum Alexanderplatz."

    # Simuliert einen GLiNER-Treffer
    fake_entities = [
        {
            "text": "Alexanderplatz",
            "label": "landmark",
            "start": 13,
            "end": 27,
            "score": 0.94,
        }
    ]

    # Ersetzt das Modell, damit kein echtes Modell geladen werden muss
    with patch("eagleradar.nlp.gliner_detector.load_model") as mock_load:
        mock_load.return_value.predict_entities.return_value = fake_entities

        results = find_gliner_places(text, text_source="ocr")

    # Prüft, ob "ocr" als Quelle gespeichert wurde
    assert results[0].text_source == "ocr"
