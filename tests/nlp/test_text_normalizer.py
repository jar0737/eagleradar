from eagleradar.nlp.text_normalizer import normalize_text


# Prüft, ob mehrere Leerzeichen erhalten bleiben
def test_normalize_whitespace():
    text = "Bhf    Südkreuz"

    result = normalize_text(text)

    assert result == "Bhf    Südkreuz"
    assert len(result) == len(text)


# Prüft, ob Leerzeichen am Anfang und Ende erhalten bleiben
def test_normalize_leading_and_trailing_whitespace():
    text = "  Kotti  "

    result = normalize_text(text)

    assert result == "  Kotti  "
    assert len(result) == len(text)


# Prüft, ob bei leerem Text ein leerer String zurückgegeben wird
def test_normalize_empty_text():
    assert normalize_text("") == ""


# Prüft, ob None wie eine leere Eingabe behandelt wird
def test_normalize_none_like_empty_input():
    assert normalize_text(None) == ""


# Prüft, ob die Groß- und Kleinschreibung erhalten bleibt
def test_normalize_preserves_capitalization():
    text = "Bhf Südkreuz"

    result = normalize_text(text)

    assert result == "Bhf Südkreuz"


# Prüft, ob Umlaute unverändert bleiben
def test_normalize_preserves_umlauts():
    text = "Görlitzer Bahnhof"

    result = normalize_text(text)

    assert result == "Görlitzer Bahnhof"
