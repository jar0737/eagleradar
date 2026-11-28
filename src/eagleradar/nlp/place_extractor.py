from eagleradar.nlp.gazetteer import find_fuzzy_match, find_gazetteer_match
from eagleradar.nlp.gliner_detector import find_gliner_places
from eagleradar.nlp.place_mention import PlaceExtractionResult, PlaceMention
from eagleradar.nlp.regex_detector import find_regex_places, find_regex_relations


def find_places_basic(text: str, source: str = "video_description") -> list[PlaceMention]:
    """Führt die grundlegende Ortsnamenerkennung durch."""

    # Bei leerem Text werden keine Orte gesucht.
    if not text or not text.strip():
        return []

    # Erkennt Orte mit Regex und GLiNER.
    regex_places = find_regex_places(text, source)
    gliner_places = find_gliner_places(text, source)

    # Kombiniert die Ergebnisse beider Detektoren.
    candidates = regex_places + gliner_places

    return merge_places(candidates)


def match_gazetteer(places: list[PlaceMention]) -> list[PlaceMention]:
    """Gleicht erkannte Ortsangaben mit dem Gazetteer ab."""

    matched_places = []

    for place in places:
        # Sucht zuerst nach einer exakten Übereinstimmung.
        exact_match = find_gazetteer_match(place.text)

        if exact_match:
            # Übernimmt den offiziellen Namen und den Ortstyp.
            place.normalized_name = exact_match.official_name
            place.type = exact_match.type

            # Dokumentiert, dass der Gazetteer den Ort bestätigt hat.
            if "gazetteer" not in place.detected_by:
                place.detected_by.append("gazetteer")

            matched_places.append(place)
            continue

        # Falls kein exakter Treffer existiert, wird unscharf gesucht.
        fuzzy_match = find_fuzzy_match(place.text)

        if fuzzy_match:
            entry, score = fuzzy_match

            # Übernimmt den passenden Namen, Typ und Ähnlichkeitswert.
            place.normalized_name = entry.official_name
            place.type = entry.type
            place.fuzzy_score = score

            # Speichert RapidFuzz als verwendete Erkennungsmethode.
            if "rapidfuzz" not in place.detected_by:
                place.detected_by.append("rapidfuzz")

        matched_places.append(place)

    return matched_places


def merge_places(places: list[PlaceMention]) -> list[PlaceMention]:
    """Führt überlappende Treffer desselben Ortes zusammen."""

    merged = []

    # Sortiert die Treffer anhand ihrer Position im Text.
    for place in sorted(
        places,
        key=lambda p: (p.start, p.end),
    ):
        matching_place = None

        # Prüft, ob derselbe Ort bereits von einem anderen Detektor erkannt wurde.
        for existing in merged:
            same_name = existing.normalized_name.casefold() == place.normalized_name.casefold()

            overlaps = existing.start < place.end and place.start < existing.end

            if same_name and overlaps:
                matching_place = existing
                break

        # Wenn kein passender Treffer existiert, wird der Ort neu hinzugefügt.
        if matching_place is None:
            merged.append(place)
            continue

        existing = matching_place

        # Führt die verwendeten Erkennungsmethoden zusammen.
        for detector in place.detected_by:
            if detector not in existing.detected_by:
                existing.detected_by.append(detector)

        # Übernimmt den höheren Confidence-Wert und dessen Ortstyp.
        if place.confidence > existing.confidence:
            existing.confidence = place.confidence
            existing.type = place.type

        # Vereinigt die Textpositionen beider Treffer.
        existing.start = min(existing.start, place.start)
        existing.end = max(existing.end, place.end)

        # Übernimmt den höchsten vorhandenen Fuzzy Score.
        if place.fuzzy_score is not None and (
            existing.fuzzy_score is None or place.fuzzy_score > existing.fuzzy_score
        ):
            existing.fuzzy_score = place.fuzzy_score

        # Behält den längeren Text als Repräsentation des Treffers.
        if len(place.text) > len(existing.text):
            existing.text = place.text

    # Gibt alle zusammengeführten Treffer nach Textposition sortiert zurück.
    return sorted(
        merged,
        key=lambda p: (p.start, p.end),
    )


def find_places_basic_with_gazetteer(text, source: str = "video_description") -> list[PlaceMention]:
    """Erkennung inklusive Gazetteer-Abgleich."""

    # Führt zunächst die grundlegende Erkennung durch.
    places = find_places_basic(text, source)

    # Ergänzt die offiziellen Ortsnamen mithilfe des Gazetteers.
    return match_gazetteer(places)


def extract_places(text: str, source: str = "video_description") -> PlaceExtractionResult:
    """Extrahiert Ortsangaben und Kreuzungsbeziehungen."""

    # Bei leerem Text wird ein leeres Ergebnis zurückgegeben.
    if not text or not text.strip():
        return PlaceExtractionResult()

    # Erkennt und normalisiert alle Ortsangaben.
    places = find_places_basic_with_gazetteer(text, source)

    # Erkennt Beziehungen zwischen Straßen, beispielsweise Kreuzungen.
    relations = find_regex_relations(text, places)

    # Gibt Orte und ihre Beziehungen gemeinsam zurück.
    return PlaceExtractionResult(
        places=places,
        relations=relations,
    )
