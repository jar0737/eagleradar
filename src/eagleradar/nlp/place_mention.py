from typing import Literal

from pydantic import BaseModel, Field, model_validator

# Erlaubte Kategorien für erkannte Ortsangaben
PlaceType = Literal[
    "street",
    "station",
    "district",
    "landmark",
    "geographical_location",
]

# Mögliche Quellen, aus denen Ortsangaben stammen
PlaceSource = Literal[
    "video_description",
    "voice_to_text",
    "hasthag_names",
    "ocr",
]


class PlaceMention(BaseModel):
    """Einzelne erkannte Ortsangabe."""

    text: str  # Erkannter Text aus dem Beitrag
    normalized_name: str  # Vereinheitlichter Name der Ortsangabe
    type: PlaceType  # Kategorie des erkannten Ortes

    start: int = Field(ge=0)  # Startposition im Text
    end: int = Field(ge=0)  # Endposition im Text

    detected_by: list[str]  # Verwendete Erkennungsmethoden
    confidence: float = Field(ge=0.0, le=1.0)  # Konfidenzwert der Erkennung
    fuzzy_score: float | None = Field(
        default=None,
        ge=0.0,
        le=100.0,
    )  # Ähnlichkeitswert beim Fuzzy Matching

    source: PlaceSource  # Quelle der Ortsangabe

    @model_validator(mode="after")
    def validate_positions(self):
        # Prüft, ob das Textende hinter dem Textanfang liegt
        if self.end <= self.start:
            raise ValueError("end must be greater than start")
        return self


class IntersectionRelation(BaseModel):
    """Beziehung zwischen zwei Straßen an einer Kreuzung."""

    street1: str  # Name der ersten Straße
    street2: str  # Name der zweiten Straße

    street1_start: int = Field(ge=0)  # Startposition der ersten Straße
    street1_end: int = Field(ge=0)  # Endposition der ersten Straße

    street2_start: int = Field(ge=0)  # Startposition der zweiten Straße
    street2_end: int = Field(ge=0)  # Endposition der zweiten Straße

    connector: Literal["und", "/", "&"]  # Verbindung zwischen den Straßennamen

    start: int = Field(ge=0)  # Startposition der gesamten Kreuzungsangabe
    end: int = Field(ge=0)  # Endposition der gesamten Kreuzungsangabe

    detected_by: list[str] = Field(default_factory=lambda: ["regex"])
    confidence: float = Field(ge=0.0, le=1.0)  # Konfidenzwert der Erkennung

    @model_validator(mode="after")
    def validate_positions(self):
        # Prüft die Positionen der ersten Straße
        if self.street1_end <= self.street1_start:
            raise ValueError("street1_end must be greater than street1_start")

        # Prüft die Positionen der zweiten Straße
        if self.street2_end <= self.street2_start:
            raise ValueError("street2_end must be greater than street2_start")

        # Prüft die Position der gesamten Kreuzungsangabe
        if self.end <= self.start:
            raise ValueError("end must be greater than start")

        return self


class PlaceExtractionResult(BaseModel):
    """Gesamtergebnis der Orts- und Beziehungserkennung."""

    places: list[PlaceMention] = Field(default_factory=list)  # Erkannte Orte
    relations: list[IntersectionRelation] = Field(
        default_factory=list
    )  # Erkannte Kreuzungsbeziehungen
