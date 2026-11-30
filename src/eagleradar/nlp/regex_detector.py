import re

from eagleradar.nlp.gazetteer import GAZETTEER
from eagleradar.nlp.place_mention import (
    IntersectionRelation,
    PlaceMention,
    PlaceSource,
    PostSource,
)

# Nur eindeutige, explizite Straßensuffixe.
STREET_SUFFIXES = (
    "straße",
    "strasse",
    "str.",
    "chaussee",
    "damm",
    "allee",
    "ufer",
    "ring",
    "weg",
    "platz",
    "gasse",
)

STREET_STOPWORDS = {
    "am",
    "an",
    "auf",
    "bei",
    "im",
    "in",
    "der",
    "die",
    "das",
    "ecke",
    "kreuzung",
    "störung",
    "meldung",
    "richtung",
}

STREET_SUFFIX_PATTERN = (
    r"(?i:"
    + "|".join(re.escape(suffix) for suffix in sorted(STREET_SUFFIXES, key=len, reverse=True))
    + r")"
)

STREET_TOKEN = (
    r"(?!(?i:"
    + "|".join(re.escape(word) for word in sorted(STREET_STOPWORDS, key=len, reverse=True))
    + r")\b)"
    + r"[A-ZÄÖÜ][\wÄÖÜäöüß-]*"
)

# Maximal zwei Bestandteile vor einem eindeutigen Straßensuffix.
STREET_PATTERN = re.compile(
    r"(?<!\w)"
    + r"(?:"
    + STREET_TOKEN
    + r"\s+)?"
    + STREET_TOKEN
    + r"\s*"
    + STREET_SUFFIX_PATTERN
    + r"(?!\w)"
)

STATION_STOPWORDS = {
    "und",
    "oder",
    "am",
    "an",
    "in",
    "bei",
    "auf",
    "mit",
    "von",
    "zu",
    "der",
    "die",
    "das",
    "steht",
    "stehen",
    "geht",
    "gehts",
    "fährt",
    "ist",
    "sind",
    "richtung",
    "straße",
    "strasse",
    "weg",
    "platz",
    "bahnsteig",
    "treppenhaus",
}

STATION_TOKEN = (
    r"(?!(?i:"
    + "|".join(re.escape(word) for word in sorted(STATION_STOPWORDS, key=len, reverse=True))
    + r")\b)"
    + r"[A-ZÄÖÜ][\wÄÖÜäöüß-]*"
)

# Separater Name bleibt erhalten, damit bestehende Tests und Aufrufer
# PUBLIC_TRANSPORT_PATTERN weiterhin importieren können.
STATION_PREFIX_PATTERN = re.compile(
    r"(?i:\b(?:Bahnhof|Bhf\.?|Bf\.?))"
    + r"\s+"
    + STATION_TOKEN
    + r"(?:\s+"
    + STATION_TOKEN
    + r")?"
    + r"(?=$|[.,!?;:]|\s)"
)

PUBLIC_TRANSPORT_PATTERN = re.compile(
    r"(?i:\b(?:S\s*/\s*U|U-Bahn|S-Bahn|U-Bhf\.?|S-Bhf\.?|U|S))"
    + r"\s+"
    + STATION_TOKEN
    + r"(?:\s+"
    + STATION_TOKEN
    + r")?"
    + r"(?=$|[.,!?;:]|\s)"
)


def _gazetteer_pattern(name: str) -> re.Pattern:
    """Erstellt ein case-insensitives Muster mit flexiblen Leerzeichen."""
    escaped = re.escape(name.strip())
    escaped = re.sub(r"\\ ", r"\\s+", escaped)
    return re.compile(r"(?<!\w)" + escaped + r"(?!\w)", re.IGNORECASE)


def _gazetteer_type(entry_type: str) -> str | None:
    """Mappt Gazetteer-Typen auf unterstützte PlaceMention-Kategorien."""
    if entry_type in {"district", "district_part", "station"}:
        return entry_type
    return None


def find_regex_places(
    text: str,
    post_source: PostSource = "synthetic",
    text_source: PlaceSource = "post_text",
    *,
    source: PlaceSource | None = None,
) -> list[PlaceMention]:
    """
    Erkennung bewusst begrenzt auf:
    - exakte Gazetteer-Namen und Aliase,
    - explizite ÖPNV-/Bahnhof-Präfixe,
    - eindeutige Straßennamen mit bekanntem Suffix.

    Allgemeine Orts-, Gebäude- und Kreuzungsbegriffe werden nicht per
    Regex erkannt. `source` bleibt als rückwärtskompatibler Alias erhalten.
    """
    if source is not None:
        text_source = source

    if not text or not text.strip():
        return []

    places: list[PlaceMention] = []

    def add_place(
        start: int,
        end: int,
        place_type: str,
        normalized_name: str | None = None,
        confidence: float = 0.9,
    ) -> None:
        mention_text = text[start:end]
        canonical_name = normalized_name or mention_text.strip()
        places.append(
            PlaceMention(
                text=mention_text,
                normalized_name=canonical_name,
                type=place_type,
                start=start,
                end=end,
                detected_by=["regex"],
                confidence=confidence,
                post_source=post_source,
                text_source=text_source,
            )
        )

    # Exakte Namen und Aliase aus dem Gazetteer.
    entries = sorted(
        GAZETTEER,
        key=lambda entry: len(entry.official_name),
        reverse=True,
    )
    seen_patterns: set[tuple[str, str]] = set()

    for entry in entries:
        place_type = _gazetteer_type(entry.type)
        if place_type is None:
            continue

        for candidate in [entry.official_name, *entry.aliases]:
            key = (candidate.casefold(), place_type)
            if key in seen_patterns:
                continue
            seen_patterns.add(key)

            pattern = _gazetteer_pattern(candidate)
            for match in pattern.finditer(text):
                is_official = candidate.casefold() == entry.official_name.casefold()
                add_place(
                    match.start(),
                    match.end(),
                    place_type,
                    normalized_name=entry.official_name,
                    confidence=0.98 if is_official else 0.95,
                )

    # Nur explizite Stationspräfixe.
    for pattern in (STATION_PREFIX_PATTERN, PUBLIC_TRANSPORT_PATTERN):
        for match in pattern.finditer(text):
            add_place(
                match.start(),
                match.end(),
                "station",
                confidence=0.88,
            )

    # Nur eindeutige Straßennamen.
    for match in STREET_PATTERN.finditer(text):
        add_place(
            match.start(),
            match.end(),
            "street",
            confidence=0.88,
        )

    # Überlappungen auflösen: längere Gazetteer-Treffer bevorzugen.
    priority = {"district_part": 0, "district": 1, "station": 2, "street": 3}
    places.sort(
        key=lambda place: (
            place.start,
            -(place.end - place.start),
            priority.get(place.type, 9),
        )
    )

    filtered_places: list[PlaceMention] = []
    for place in places:
        overlapping = [
            existing
            for existing in filtered_places
            if place.start < existing.end and existing.start < place.end
        ]

        if not overlapping:
            filtered_places.append(place)
            continue

        contains_all = all(
            place.start <= existing.start and place.end >= existing.end for existing in overlapping
        )
        if contains_all and place.type in {"district", "district_part", "station"}:
            filtered_places = [
                existing for existing in filtered_places if existing not in overlapping
            ]
            filtered_places.append(place)

    return sorted(filtered_places, key=lambda place: (place.start, place.end))


def find_regex_relations(
    text: str,
    places: list[PlaceMention],
) -> list[IntersectionRelation]:
    """Erkennt Kreuzungsbeziehungen zwischen zwei Straßen."""

    if not text or not places:
        return []

    # Stationen mit eindeutigem Straßensuffix dürfen im
    # Kreuzungskontext ebenfalls als Straßenkandidaten gelten.
    streets = sorted(
        [
            place
            for place in places
            if place.type == "street"
            or (place.type == "station" and STREET_PATTERN.fullmatch(place.text) is not None)
        ],
        key=lambda place: (place.start, place.end),
    )

    relations: list[IntersectionRelation] = []

    for first, second in zip(streets, streets[1:], strict=False):
        if first.end > second.start:
            continue

        between = text[first.end : second.start]

        connector_match = re.fullmatch(
            r"\s*(?P<connector>und|/|&)\s*",
            between,
            re.IGNORECASE,
        )

        if connector_match is None:
            continue

        context_before = text[max(0, first.start - 40) : first.start]

        has_intersection_context = re.search(
            r"\b(?:Ecke|Kreuzung|an\s+der)\s*$",
            context_before,
            re.IGNORECASE,
        )

        if has_intersection_context is None:
            continue

        relations.append(
            IntersectionRelation(
                street1=first.text,
                street2=second.text,
                street1_start=first.start,
                street1_end=first.end,
                street2_start=second.start,
                street2_end=second.end,
                connector=connector_match.group("connector").casefold(),
                start=first.start,
                end=second.end,
                detected_by=["regex"],
                confidence=0.88,
                post_source=first.post_source,
                text_source=first.text_source,
            )
        )

    return relations
