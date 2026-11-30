import re

from eagleradar.nlp.gazetteer import (
    find_fuzzy_match,
    find_gazetteer_match,
)
from eagleradar.nlp.gliner_detector import find_gliner_places
from eagleradar.nlp.place_mention import (
    PlaceExtractionResult,
    PlaceMention,
    PlaceSource,
    PostSource,
)
from eagleradar.nlp.regex_detector import (
    find_regex_places,
    find_regex_relations,
)

# Nur am Anfang einer expliziten Stationsnennung entfernen.
# Der Originaltext und seine Positionen bleiben unverändert.
STATION_PREFIX_RE = re.compile(
    r"^\s*(?:(?:S\s*/\s*U|S\s*\+\s*U|U-Bahn|S-Bahn|U-Bhf\.?|S-Bhf\.?|"
    r"Bahnhof|Bhf\.?|Bf\.?|U|S)\s+)",
    re.IGNORECASE,
)

# Vorsichtige Präfixliste. Ein Präfix wird nur entfernt, wenn der
# verbleibende Ausdruck tatsächlich im Gazetteer gefunden wird.
LEADING_PREPOSITION_RE = re.compile(
    r"^\s*(?:am|an\s+der|an\s+dem|in\s+der|im|in|beim|zum|zur)\s+",
    re.IGNORECASE,
)

# Bei überlappenden Treffern soll eine explizit erkannte Station
# gegenüber einem gleichnamigen Ortsteil bevorzugt werden.
TYPE_PRIORITY = {
    "station": 0,
    "landmark": 1,
    "street": 2,
    "district_part": 3,
    "district": 4,
    "geographical_location": 5,
}


def find_places_basic(
    text: str,
    post_source: PostSource = "synthetic",
    text_source: PlaceSource = "post_text",
) -> list[PlaceMention]:
    """Führt die grundlegende Ortsnamenerkennung durch."""
    if not text or not text.strip():
        return []

    regex_places = find_regex_places(
        text,
        post_source=post_source,
        text_source=text_source,
    )

    gliner_places = find_gliner_places(
        text,
        post_source=post_source,
        text_source=text_source,
    )

    return merge_places(regex_places + gliner_places)


def _gazetteer_candidates(place: PlaceMention) -> list[str]:
    """
    Liefert mögliche Suchformen für den Gazetteer-Abgleich.

    Bei Stationen wird zusätzlich der Stationsname ohne Präfix geprüft.
    Präpositionen werden nur als alternative Suchform angeboten.
    """
    candidates = [place.text.strip()]

    if place.type == "station":
        without_station_prefix = STATION_PREFIX_RE.sub(
            "",
            place.text,
            count=1,
        ).strip()
        if without_station_prefix and without_station_prefix not in candidates:
            candidates.append(without_station_prefix)

    # Nur eine alternative Suchform erzeugen; nicht den Originaltext ändern.
    for candidate in list(candidates):
        without_preposition = LEADING_PREPOSITION_RE.sub(
            "",
            candidate,
            count=1,
        ).strip()
        if (
            without_preposition
            and without_preposition.casefold() != candidate.casefold()
            and without_preposition not in candidates
        ):
            candidates.append(without_preposition)

    return candidates


def match_gazetteer(places: list[PlaceMention]) -> list[PlaceMention]:
    """Gleicht erkannte Ortsangaben mit dem Gazetteer ab."""
    matched_places: list[PlaceMention] = []

    for place in places:
        exact_match = None

        for candidate in _gazetteer_candidates(place):
            exact_match = find_gazetteer_match(candidate)
            if exact_match is not None:
                break

        if exact_match is not None:
            place.normalized_name = exact_match.official_name

            # Eine explizit erkannte Station bleibt eine Station,
            # auch wenn der Gazetteer-Namenseintrag ein Ortsteil ist.
            if place.type != "station":
                place.type = exact_match.type

            if "gazetteer" not in place.detected_by:
                place.detected_by.append("gazetteer")

            matched_places.append(place)
            continue

        # Fuzzy Matching nur auf der Originalform und auf einer
        # vorsichtig abgeleiteten Form durchführen.
        fuzzy_result = None
        for candidate in _gazetteer_candidates(place):
            fuzzy_result = find_fuzzy_match(candidate)
            if fuzzy_result is not None:
                break

        if fuzzy_result is not None:
            entry, score = fuzzy_result
            place.normalized_name = entry.official_name

            if place.type != "station":
                place.type = entry.type

            place.fuzzy_score = score

            if "rapidfuzz" not in place.detected_by:
                place.detected_by.append("rapidfuzz")

        matched_places.append(place)

    return matched_places


def _same_place_identity(first: PlaceMention, second: PlaceMention) -> bool:
    """Prüft, ob zwei überlappende Treffer denselben normalisierten Ort meinen."""
    return first.normalized_name.strip().casefold() == second.normalized_name.strip().casefold()


def _merge_pair(existing: PlaceMention, incoming: PlaceMention) -> None:
    """Führt Metadaten zweier Treffer desselben Orts zusammen."""
    for detector in incoming.detected_by:
        if detector not in existing.detected_by:
            existing.detected_by.append(detector)

    # Bei gleichem geografischem Namen hat eine explizite Stationserkennung
    # Vorrang vor einem allgemeineren Ortsteil-Treffer.
    existing_priority = TYPE_PRIORITY.get(existing.type, 99)
    incoming_priority = TYPE_PRIORITY.get(incoming.type, 99)

    if incoming_priority < existing_priority or incoming.confidence > existing.confidence:
        existing.type = incoming.type

    existing.confidence = max(existing.confidence, incoming.confidence)
    existing.start = min(existing.start, incoming.start)
    existing.end = max(existing.end, incoming.end)

    if incoming.fuzzy_score is not None and (
        existing.fuzzy_score is None or incoming.fuzzy_score > existing.fuzzy_score
    ):
        existing.fuzzy_score = incoming.fuzzy_score

    # Den längeren Originalausschnitt behalten, damit ein explizites
    # Präfix wie "S Wannsee" nicht auf "Wannsee" verkürzt wird.
    if len(incoming.text) > len(existing.text):
        existing.text = incoming.text


def merge_places(places: list[PlaceMention]) -> list[PlaceMention]:
    """
    Führt überlappende Treffer desselben normalisierten Orts zusammen.

    Nicht überlappende Wiederholungen im Text bleiben als eigene Erwähnungen
    erhalten. So gehen ihre Textpositionen nicht verloren.
    """
    merged: list[PlaceMention] = []

    for place in sorted(places, key=lambda p: (p.start, p.end)):
        matching_place = None

        for existing in merged:
            overlaps = existing.start < place.end and place.start < existing.end
            if overlaps and _same_place_identity(existing, place):
                matching_place = existing
                break

        if matching_place is None:
            merged.append(place)
        else:
            _merge_pair(matching_place, place)

    return sorted(merged, key=lambda p: (p.start, p.end))


def find_places_basic_with_gazetteer(
    text: str,
    post_source: PostSource = "synthetic",
    text_source: PlaceSource = "post_text",
) -> list[PlaceMention]:
    """Führt Erkennung, Gazetteer-Abgleich und anschließendes Merging durch."""
    places = find_places_basic(
        text,
        post_source=post_source,
        text_source=text_source,
    )

    # Erst normalisieren, dann zusammenführen: Dadurch können z. B.
    # "S Wannsee" und "Wannsee" als derselbe Name erkannt werden.
    places = match_gazetteer(places)
    return merge_places(places)


def extract_places(
    text: str,
    post_source: PostSource = "synthetic",
    text_source: PlaceSource = "post_text",
) -> PlaceExtractionResult:
    """Extrahiert Ortsangaben und Kreuzungsbeziehungen."""
    if not text or not text.strip():
        return PlaceExtractionResult()

    places = find_places_basic_with_gazetteer(
        text,
        post_source=post_source,
        text_source=text_source,
    )

    relations = find_regex_relations(text, places)

    return PlaceExtractionResult(
        places=places,
        relations=relations,
    )
