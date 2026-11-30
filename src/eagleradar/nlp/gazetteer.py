from dataclasses import dataclass

from rapidfuzz import fuzz, process


# Speichert einen Ort mit seinem offiziellen Namen, möglichen Aliasnamen und Typ.
@dataclass
class GazetteerEntry:
    official_name: str
    aliases: list[str]
    type: str


# Enthält die bekannten Orte und ihre alternativen Bezeichnungen. Erweiterbar
GAZETTEER = [
    GazetteerEntry(official_name="Kottbusser Tor", aliases=["kotti"], type="station"),
    GazetteerEntry(official_name="Görlitzer Bahnhof", aliases=["görli"], type="station"),
    GazetteerEntry(
        official_name="Zoologischer Garten", aliases=["zoo", "zoologischer garten"], type="station"
    ),
    GazetteerEntry(official_name="Alexanderplatz", aliases=["alex"], type="station"),
    GazetteerEntry(
        official_name="Nollendorfplatz", aliases=["Nolle", "Noll", "Nolli"], type="station"
    ),
    GazetteerEntry(official_name="Schlesisches Tor", aliases=["schlesi"], type="station"),
]


def find_gazetteer_match(name: str) -> GazetteerEntry | None:
    # Normalisiert den Suchbegriff für einen einheitlichen Vergleich.
    search_name = normalize(name)

    # Prüft zuerst die offiziellen Namen und anschließend die Aliasnamen.
    for entry in GAZETTEER:
        if normalize(entry.official_name) == search_name:
            return entry

        for alias in entry.aliases:
            if normalize(alias) == search_name:
                return entry

    return None


def normalize(name: str) -> str:
    # Entfernt Leerzeichen am Anfang und Ende und vereinheitlicht Groß- und Kleinschreibung.
    return name.strip().casefold()


def find_fuzzy_match(name: str, threshold: float = 85) -> tuple[GazetteerEntry, float] | None:
    # Normalisiert den Suchbegriff.
    search_name = normalize(name)

    if not search_name:
        return None

    # Sammelt alle offiziellen Namen und Aliasnamen als Suchmöglichkeiten.
    choices = {}

    for entry in GAZETTEER:
        choices[entry.official_name] = entry

        for alias in entry.aliases:
            choices[alias] = entry

    # Sucht den ähnlichsten Namen und berücksichtigt den festgelegten Mindestwert.
    match = process.extractOne(
        search_name,
        list(choices.keys()),
        scorer=fuzz.ratio,
        score_cutoff=threshold,
    )

    if match is None:
        return None

    # Übernimmt den gefundenen Namen und seinen Ähnlichkeitswert.
    matched_name, score, _ = match

    return choices[matched_name], score
