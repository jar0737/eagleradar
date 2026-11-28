from eagleradar.nlp.place_mention import IntersectionRelation, PlaceMention
from eagleradar.nlp.regex_detector import (
    PUBLIC_TRANSPORT_PATTERN,
    STATION_PREFIX_PATTERN,
    STREET_PATTERN,
    find_regex_places,
    find_regex_relations,
)

# Straßenerkennung


# Prüft, ob verschiedene Straßennamen erkannt werden
def test_detect_street_names():
    text = "Störung auf der Skalitzer Str. und in der Potsdamer Chaussee."

    results = [match.group() for match in STREET_PATTERN.finditer(text)]

    assert "Skalitzer Str." in results
    assert "Potsdamer Chaussee" in results


# Haltestellenerkennung


# Prüft die Erkennung von Haltestellen mit verschiedenen Präfixen
def test_detect_station_prefixes():
    text = "Störung am Bhf Südkreuz und Bahnhof Alexanderplatz."

    results = [match.group() for match in STATION_PREFIX_PATTERN.finditer(text)]

    assert "Bhf Südkreuz" in results
    assert "Bahnhof Alexanderplatz" in results


# Prüft die Erkennung von U-Bahn- und S-Bahn-Stationen
def test_detect_public_transport_stations():
    text = "Störung bei U-Bahn Alexanderplatz und S-Bahn Südkreuz."

    results = [match.group() for match in PUBLIC_TRANSPORT_PATTERN.finditer(text)]

    assert "U-Bahn Alexanderplatz" in results
    assert "S-Bahn Südkreuz" in results


# Umwandlung in PlaceMention-Objekte


# Prüft, ob die Regex-Erkennung PlaceMention-Objekte zurückgibt
def test_find_regex_places_returns_place_mentions():
    text = "Störung am Bhf Südkreuz und auf der Skalitzer Str."

    places = find_regex_places(text)

    assert len(places) >= 2
    assert all(isinstance(place, PlaceMention) for place in places)

    assert any(place.text == "Bhf Südkreuz" for place in places)
    assert any(place.text == "Skalitzer Str." for place in places)


# Prüft, ob Kreuzungen nicht als eigene Ortsangaben erstellt werden
def test_find_regex_places_does_not_create_intersection_place():
    text = "Störung an der Ecke Skalitzer Str. / Oranienstr."

    places = find_regex_places(text)

    assert all(place.type != "intersection" for place in places)
    assert any(place.text == "Skalitzer Str." for place in places)
    assert any(place.text == "Oranienstr." for place in places)


# Erkennung von Kreuzungsbeziehungen


# Prüft die Erkennung einer Kreuzung mit einem Schrägstrich
def test_detect_intersection_with_slash():
    text = "Störung an der Ecke Skalitzer Str. / Oranienstr."

    places = find_regex_places(text)
    relations = find_regex_relations(text, places)

    assert len(relations) == 1

    relation = relations[0]

    assert isinstance(relation, IntersectionRelation)
    assert relation.street1 == "Skalitzer Str."
    assert relation.street2 == "Oranienstr."
    assert relation.connector == "/"


# Prüft die Erkennung einer Kreuzung mit dem Wort "und"
def test_detect_intersection_with_und():
    text = "Kreuzung Müllerstraße und Seestraße"

    places = find_regex_places(text)
    relations = find_regex_relations(text, places)

    assert len(relations) == 1

    relation = relations[0]

    assert relation.street1 == "Müllerstraße"
    assert relation.street2 == "Seestraße"
    assert relation.connector == "und"


# Prüft, ob die Textpositionen der Straßen korrekt übernommen werden
def test_intersection_preserves_positions():
    text = "Störung an der Ecke Skalitzer Str. / Oranienstr."

    places = find_regex_places(text)
    relations = find_regex_relations(text, places)

    assert len(relations) == 1

    relation = relations[0]

    assert text[relation.street1_start : relation.street1_end] == "Skalitzer Str."
    assert text[relation.street2_start : relation.street2_end] == "Oranienstr."
    assert text[relation.start : relation.end] == ("Skalitzer Str. / Oranienstr.")


# Prüft, ob "und" ohne Kreuzungskontext keine Beziehung erzeugt
def test_no_intersection_without_context_and_und():
    text = "Ich kenne die Müllerstraße und die Seestraße."

    places = find_regex_places(text)
    relations = find_regex_relations(text, places)

    assert relations == []


# Prüft, ob ohne erkannte Straßen keine Kreuzungsbeziehung entsteht
def test_no_intersection_for_unrelated_sentence():
    text = "An der Ecke war eine schöne Situation."

    places = find_regex_places(text)
    relations = find_regex_relations(text, places)

    assert relations == []


# Leere Eingaben und Quellenangaben


# Prüft, ob bei leerem Text eine leere Liste zurückgegeben wird
def test_find_regex_places_empty_text():
    assert find_regex_places("") == []


# Prüft, ob die angegebene Quelle übernommen wird
def test_find_regex_places_source():
    places = find_regex_places(
        "Störung am Bhf Südkreuz.",
        source="voice_to_text",
    )

    assert places[0].source == "voice_to_text"


# Überprüfung der Textpositionen


# Prüft, ob die Position eines Treffers mit dem Originaltext übereinstimmt
def test_find_regex_places_preserves_all_positions():
    text = "Störung am Bhf Südkreuz."

    places = find_regex_places(text)

    station = next(place for place in places if place.text == "Bhf Südkreuz")

    assert text[station.start : station.end] == station.text


# Vermeidung falscher Treffer


# Prüft, ob normale Wörter fälschlicherweise als Straßennamen erkannt werden
def test_street_pattern_does_not_match_normal_words():
    text = "Heute ist das Wetter schön und die Situation entspannt."

    results = [match.group() for match in STREET_PATTERN.finditer(text)]

    assert results == []


# Prüft, ob normale Wörter fälschlicherweise als Haltestellen erkannt werden
def test_station_pattern_does_not_match_normal_words():
    text = "Heute bin ich am arbeiten und danach gehe ich nach Hause."

    results = [match.group() for match in STATION_PREFIX_PATTERN.finditer(text)]

    assert results == []


# Prüft, ob normale Wörter fälschlicherweise als ÖPNV-Stationen erkannt werden
def test_public_transport_pattern_does_not_match_normal_words():
    text = "Heute ist alles super und ich gehe später einkaufen."

    results = [match.group() for match in PUBLIC_TRANSPORT_PATTERN.finditer(text)]

    assert results == []
