import re

from eagleradar.nlp.place_mention import IntersectionRelation, PlaceMention

# Mögliche Endungen von Straßennamen
STREET_SUFFIXES = [
    "straße",
    "strasse",
    "str.",
    "str",
    "chaussee",
    "weg",
    "platz",
    "ufer",
    "ring",
    "gasse",
    "damm",
    "allee",
    "pfad",
    "steig",
    "promenade",
    "bogen",
    "zeile",
    "korso",
]

# Erstellt ein Regex-Muster aus allen Straßennamen-Endungen
STREET_SUFFIX_PATTERN = (
    r"(?:" + "|".join(re.escape(s) for s in sorted(STREET_SUFFIXES, key=len, reverse=True)) + r")"
)

# Beispiele:
# Friedrichstraße
# Leipziger Straße
STREET_NAME_PATTERN = (
    r"(?:"
    r"[A-ZÄÖÜ][\wäöüß-]*" + STREET_SUFFIX_PATTERN + r"|"
    r"[A-ZÄÖÜ][\wäöüß-]*\s+" + STREET_SUFFIX_PATTERN + r")"
)

# Erkennt Straßennamen unabhängig von Groß- und Kleinschreibung
STREET_PATTERN = re.compile(
    r"(?<!\w)" + STREET_NAME_PATTERN + r"(?!\w)",
    re.IGNORECASE,
)


# Erkennt einzelne Bestandteile von Haltestellennamen
# Häufige Wörter werden ausgeschlossen, damit sie nicht als Name erkannt werden
STATION_NAME_TOKEN = (
    r"(?!(?i:und|oder|am|an|in|bei|auf|mit|von|zu|der|die|das|"
    r"steht|stehen|geht|gehts|fährt|ist|sind|richtung)\b)"
    r"[A-ZÄÖÜ][\wÄÖÜäöüß-]*"
)

# Erkennt Haltestellennamen mit den Präfixen Bahnhof, Bhf oder Bf
STATION_PREFIX_PATTERN = re.compile(
    r"(?i:\b(?:Bahnhof|Bhf\.?|Bf\.?))"
    r"\s+" + STATION_NAME_TOKEN + r"(?:\s+" + STATION_NAME_TOKEN + r"){0,2}"
    r"(?=$|[.,!?;:]|\s)"
)

# Erkennt Haltestellennamen mit den Präfixen U-Bahn, S-Bahn, U-Bhf oder S-Bhf
PUBLIC_TRANSPORT_PATTERN = re.compile(
    r"(?i:\b(?:U-Bahn|S-Bahn|U-Bhf\.?|S-Bhf\.?))"
    r"\s+" + STATION_NAME_TOKEN + r"(?:\s+" + STATION_NAME_TOKEN + r"){0,2}"
    r"(?=$|[.,!?;:]|\s)"
)

# Erkennt mögliche Verbindungen zwischen zwei Straßennamen
CONNECTOR_PATTERN = re.compile(
    r"^\s*(?P<connector>und|/|&)\s*$",
    re.IGNORECASE,
)


def find_regex_places(text: str, source: str = "video_description") -> list[PlaceMention]:
    """Erkennt Straßen- und Haltestellennamen mit Regex."""

    # Leere Texte direkt überspringen
    if not text or not text.strip():
        return []

    places = []

    # Erstellt einen PlaceMention-Eintrag für einen gefundenen Ort
    def add_place(start, end, place_type):
        mention_text = text[start:end]

        places.append(
            PlaceMention(
                text=mention_text,
                normalized_name=mention_text,
                type=place_type,
                start=start,
                end=end,
                detected_by=["regex"],
                confidence=0.9,
                source=source,
            )
        )

    # Sucht nach Straßennamen
    for match in STREET_PATTERN.finditer(text):
        add_place(match.start(), match.end(), "street")

    # Sucht nach Haltestellen mit Bahnhof-Präfix
    for match in STATION_PREFIX_PATTERN.finditer(text):
        add_place(match.start(), match.end(), "station")

    # Sucht nach Haltestellen mit ÖPNV-Präfix
    for match in PUBLIC_TRANSPORT_PATTERN.finditer(text):
        add_place(match.start(), match.end(), "station")

    # Doppelte Treffer anhand ihrer Textposition entfernen
    unique_places = {}

    for place in places:
        key = (place.start, place.end)

        if key not in unique_places:
            unique_places[key] = place

    # Gibt die Treffer nach ihrer Position im Text sortiert zurück
    return sorted(
        unique_places.values(),
        key=lambda place: (place.start, place.end),
    )


def find_regex_relations(text: str, places: list[PlaceMention]) -> list[IntersectionRelation]:
    """Erkennt Beziehungen zwischen zwei Straßen an Kreuzungen."""

    # Ohne Text oder erkannte Orte gibt es keine Beziehungen
    if not text or not places:
        return []

    # Wählt nur Straßen aus und sortiert sie nach ihrer Textposition
    streets = sorted(
        [place for place in places if place.type == "street"],
        key=lambda place: (place.start, place.end),
    )

    relations = []

    # Untersucht jeweils zwei aufeinanderfolgende Straßen
    for first, second in zip(streets, streets[1:], strict=False):
        # Überspringt sich überschneidende Treffer
        if first.end > second.start:
            continue

        # Text zwischen den beiden Straßennamen
        between = text[first.end : second.start]
        connector_match = CONNECTOR_PATTERN.fullmatch(between)

        # Ohne passenden Verbindungsausdruck wird keine Beziehung erstellt
        if connector_match is None:
            continue

        # Prüft den Text vor dem ersten Straßennamen auf Kreuzungshinweise
        context_before = text[max(0, first.start - 25) : first.start]

        has_intersection_context = re.search(
            r"\b(?:Ecke|Kreuzung|an\s+der)\s*$",
            context_before,
            re.IGNORECASE,
        )

        connector = connector_match.group("connector").casefold()

        # "und" allein ist kein ausreichender Hinweis auf eine Kreuzung
        # "/" und "&" gelten als explizite Verknüpfung
        if not has_intersection_context and connector == "und":
            continue

        # Erstellt eine Beziehung zwischen den beiden Straßen
        relations.append(
            IntersectionRelation(
                street1=first.normalized_name,
                street2=second.normalized_name,
                street1_start=first.start,
                street1_end=first.end,
                street2_start=second.start,
                street2_end=second.end,
                connector=connector,
                start=first.start,
                end=second.end,
                detected_by=["regex"],
                confidence=(0.9 if has_intersection_context else 0.8),
            )
        )

    return relations
