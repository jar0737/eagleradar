from eagleradar.nlp.place_mention import (
    PlaceMention,
    PlaceSource,
    PostSource,
)

# Name des vortrainierten GLiNER-Modells
MODEL_NAME = "VAGOsolutions/SauerkrautLM-GLiNER"

# Ortskategorien, nach denen GLiNER im Text suchen soll
LABELS = [
    "street",
    "station",
    "district",
    "landmark",
    "geographical location",
]

# Ordnet die GLiNER-Kategorien unseren eigenen PlaceMention-Typen zu
LABEL_MAPPING = {
    "street": "street",
    "station": "station",
    "district": "district",
    "landmark": "landmark",
    "geographical location": "geographical_location",
}

# Speichert das geladene Modell, damit es nicht mehrfach geladen werden muss
_model = None


def load_model():
    global _model

    # Lädt das Modell nur beim ersten Aufruf
    if _model is None:
        # Import erst hier, damit Tests ohne GLiNER-Installation möglich sind
        from gliner import GLiNER

        _model = GLiNER.from_pretrained(MODEL_NAME)

    return _model


def find_gliner_places(
    text: str,
    post_source: PostSource = "synthetic",
    text_source: PlaceSource = "post_text",
    threshold: float = 0.3,
) -> list[PlaceMention]:
    """Erkennt Ortsangaben mit dem GLiNER-Modell."""

    # Bei leerem Text ist keine Erkennung notwendig
    if not text or not text.strip():
        return []

    # Lädt das Modell und sucht nach den definierten Ortskategorien
    model = load_model()

    entities = model.predict_entities(
        text,
        LABELS,
        threshold=threshold,
    )

    places = []

    # Verarbeitet alle vom Modell erkannten Entitäten
    for entity in entities:
        label = entity["label"]

        # GLiNER-Label auf unseren PlaceMention-Typ abbilden
        place_type = LABEL_MAPPING.get(label)

        # Überspringt Kategorien, für die es keine Zuordnung gibt
        if place_type is None:
            continue

        # Übernimmt die Position der erkannten Entität im Originaltext
        start = entity["start"]
        end = entity["end"]

        # Erstellt aus der Erkennung ein PlaceMention-Objekt
        places.append(
            PlaceMention(
                text=text[start:end],
                normalized_name=text[start:end],
                type=place_type,
                start=start,
                end=end,
                detected_by=["gliner"],
                confidence=float(entity["score"]),
                post_source=post_source,
                text_source=text_source,
            )
        )

    return places
