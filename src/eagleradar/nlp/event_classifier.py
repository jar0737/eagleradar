import re

# Definition alle möglichen Ereignistypen
EVENT_TYPES = [
    "stromausfall",
    "hilfepunkt",
    "verkehrbrand",
    "sonstiges",
]

STROMAUSFALL_KEYWORDS = [
    "stromausfall",
    "keinen strom",
    "kein strom",
    "ohne strom",
    "strom weg",
    "blackout",
]

# Erkennt zusätzliche Formulierungen für Stromausfälle.
STROMAUSFALL_PATTERNS = [
    r"\bstromausf(?:all|älle|ällen)\b",
    r"\bstrom[-\s]?attacke\b",
    r"\b(?:bahnhof|bahnsteig)\b.{0,50}\b(?:dunkel|kein\s+licht)\b",
    r"\bkühlschrank\b.{0,30}\btaut\s+ab\b",
]

HILFEPUNKT_KEYWORDS = [
    "hilfepunkt",
    "notrufannahmepunkt",
]

# Zusätzliche Muster für Hilfsangebote.
HILFEPUNKT_PATTERNS = [
    r"\bhilfsangebot(?:e|en)?\b",
    r"\bbetroffen\w*\b.{0,100}\baufwärmen\b",
    r"\banlaufstellen?\b.{0,80}\bbetroffen\w*\b",
    r"\baufzug\s+steckt\s+fest\b",
    r"\bim\s+aufzug\s+eingeschlossen\b",
    r"\b(?:infopunkt|suppenküche)\b",
    r"\bthw\b.{0,60}\bverteilt\b.{0,30}\bdecken\b",
    r"\b(?:oma|opa|senior(?:in|en)?)\b.{0,80}\b(?:braucht|benötigt)\s+hilfe\b",
    r"\b(?:wohnung|zimmer)\b.{0,80}\b(?:eiskalt|ungeheizt)\b.{0,80}\b(?:wissen\s+nicht\s+weiter|brauchen\s+hilfe)\b",
]

VERKEHR_KEYWORDS = ["stau", "verkehrsunfall", "strassensperrung", "verkehrsstörung"]

# Erkennt weitere Formulierungen für Verkehrsstörungen.
VERKEHR_PATTERNS = [
    r"\b(?:s-bahn|u-bahn)\b.{0,50}\bstörung\b",
    r"\b(?:straße|strasse)\s+(?:(?:ist|wurde|wird)\s+)?gesperrt\b",
    r"\b(?:wurde|wird|ist)\s+die\s+(?:straße|strasse)\s+gesperrt\b",
    r"\bampel(?:n)?\s+(?:ist\s+|sind\s+)?aus\b",
    r"\bampel(?:n)?\b.{0,30}\bblink(?:t|en)\b.{0,20}\bgelb\b",
    r"\bauffahrunfall\b",
    r"\b[\w-]+strasse\s+(?:(?:ist|wurde|wird)\s+)?gesperrt\b",
]

BRAND_PATTERNS = [
    r"\bbrand\b",
    r"\bkabelbrand\b",
    r"\bbrennt\b",
    r"\bfeuer\b",
    r"\brauchentwicklung\b",
    r"\b(?:dichter|starker)\s+rauch\b",
    r"\brauch\b",
    r"\bbrandanschlag\b",
    r"\bbrennen\b",
    r"\b(?:keller|wohnungs|haus|wald|fahrzeug)brand\b",
]


def classify_event(text: str) -> str:
    # Größ- zu Kleinschreibung
    text = text.casefold()

    # Entfernt verneinte Strom-Aussagen.
    text = re.sub(
        r"\bkein(?:e|en)?\s+stromausfall\b",
        "",
        text,
    )

    # Entfernt verneinte Strom-Aussagen (nicht)
    text = re.sub(
        r"\bnicht\s+um\s+den\s+stromausfall\b",
        "",
        text,
    )

    # Entfernt verneinte Brand-Aussagen.
    text = re.sub(
        r"\bkein(?:e|en|em|er|es)?\s+brand\b",
        "",
        text,
    )

    # Entfernt die Formulierung "brennt nicht".
    text = re.sub(
        r"\b(?:brennt|brennen)\s+nicht\b",
        "",
        text,
    )

    # Entfernt verneinte Stau-Aussagen.
    text = re.sub(
        r"\bkein(?:e|en)?\s+stau\b",
        "",
        text,
    )

    # Entfernt verneinte Straßensperrungen.
    text = re.sub(
        r"\bkein(?:e|en)?\s+strassensperrung\b",
        "",
        text,
    )

    # Prüft auf Hilfepunkte
    for keyword in HILFEPUNKT_KEYWORDS:
        if keyword in text:
            return "hilfepunkt"

    # Erkennt zusätzliche Hilfepunkt-Formulierungen.
    for pattern in HILFEPUNKT_PATTERNS:
        if re.search(pattern, text):
            return "hilfepunkt"

    # Erkennt Zugausfälle, auch wenn ein Stromausfall
    # als Ursache genannt wird.
    if re.search(
        r"\b(?:zug|züge|s-bahn|u-bahn)\b.{0,60}"
        r"\b(?:fällt|fallen)\b"
        r"(?:(?!\bnicht\b).){0,80}\baus\b",
        text,
    ):
        return "verkehr"

    # Prüft auf Stromausfälle
    for keyword in STROMAUSFALL_KEYWORDS:
        if keyword in text:
            return "stromausfall"

    # Prüft zusätzliche Stromausfall-Muster.
    for pattern in STROMAUSFALL_PATTERNS:
        if re.search(pattern, text):
            return "stromausfall"

    if re.search(
        r"\bwieder am netz\b.{0,80}\baber\s+(?:leider\s+)?nicht\b",
        text,
    ):
        return "stromausfall"

    # Prüft auf Verkehrsstörung
    for keyword in VERKEHR_KEYWORDS:
        if keyword == "stau":
            if re.search(r"\bstaus?\b", text):
                return "verkehr"
        elif keyword in text:
            return "verkehr"

    # Prüft zusätzliche Verkehrsmuster.
    for pattern in VERKEHR_PATTERNS:
        if re.search(pattern, text):
            return "verkehr"

    # Prüft auf Brand
    for pattern in BRAND_PATTERNS:
        if re.search(pattern, text):
            return "brand"

    # Erkennt Fragen zur Wiederherstellung des Stroms.
    if re.search(
        r"\b(?:ob|wann)\b.{0,80}\bwieder\s+strom\s+(?:hat|haben|gibt)\b",
        text,
    ):
        return "stromausfall"

    return "sonstiges"
