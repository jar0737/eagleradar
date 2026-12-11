from functools import lru_cache

from transformers import pipeline

MODEL_NAME = "MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7"

EVENT_LABELS = {
    "einen Stromausfall oder die Wiederherstellung der Stromversorgung": "stromausfall",
    "einen Hilfebedarf oder ein Hilfsangebot": "hilfepunkt",
    "eine Störung im Straßenverkehr oder öffentlichen Nahverkehr, zum Beispiel Unfälle, Staus, "
    "Straßensperrungen oder ausfallende Busse und Bahnen": "verkehr",
    "einen Brand oder ein Feuer": "brand",
    "eine normale Alltagssituation ohne Störung, Notfall oder Hilfebedarf oder ein anderes Thema "
    "ohne relevantes Ereignis": "sonstiges",
}


@lru_cache(maxsize=1)
def load_model():
    return pipeline(
        "zero-shot-classification",
        model=MODEL_NAME,
        device=-1,
    )


def classify_event_hf(text: str) -> str:
    if not text.strip():
        return "sonstiges"

    result = load_model()(
        text,
        candidate_labels=list(EVENT_LABELS.keys()),
        hypothesis_template="Dieser Beitrag beschreibt {}.",
        multi_label=False,
    )

    best_label = result["labels"][0]

    return EVENT_LABELS[best_label]
