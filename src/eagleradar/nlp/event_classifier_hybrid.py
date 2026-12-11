import re

from eagleradar.nlp.event_classifier import classify_event
from eagleradar.nlp.event_classifier_hf import classify_event_hf


def has_multiple_power_failures(text: str) -> bool:
    text = text.casefold()

    patterns = [
        r"\b(?:router|modem)\b.{0,40}\b(?:aus|offline|tot)\b",
        r"\b(?:herd|kühlschrank|backofen)\b.{0,40}\b(?:reagiert nicht|funktioniert nicht|aus)\b",
        r"\bbrennt\s+kein(?:e|en)?\b.{0,40}\b(?:lampe|lampen|licht|leuchte|leuchten)\b",
    ]

    matches = sum(bool(re.search(pattern, text)) for pattern in patterns)

    return matches >= 2


def classify_event_hybrid(text: str) -> str:
    if not text.strip():
        return "sonstiges"

    normalized_text = text.casefold()

    # Mehrere Hinweise auf fehlende Stromversorgung
    if has_multiple_power_failures(text):
        return "stromausfall"

    # Schritt 1: Vorhandene Regex-Erkennung
    regex_result = classify_event(text)
    normalized_text = text.casefold()

    # "Eine Lampe brennt nicht" ist kein Brandereignis.
    lighting_pattern = (
        r"\bbrennt\s+kein(?:e|en)?\b" r".{0,40}\b(?:lampe|lampen|licht|leuchte|leuchten)\b"
    )

    if regex_result == "brand" and re.search(lighting_pattern, normalized_text):
        regex_result = "sonstiges"

    if regex_result != "sonstiges":
        return regex_result

    normalized_text = text.casefold()

    # Hilfsangebote: Versorgung mit Essen, Getränken oder Schlafplätzen
    help_pattern = (
        r"\b(?:feldbetten|mahlzeiten|decken|tee|essen)\b"
        r"(?:(?!\bnicht\b).){0,140}"
        r"\b(?:bereitgestellt|ausgegeben|verteilt)\b"
    )

    if re.search(help_pattern, normalized_text):
        return "hilfepunkt"

    # Stromausfall: Mehrere elektrische Geräte funktionieren nicht mehr
    outage_pattern = r"\balle\s+elektrisch\w*\s+geräte\b" r".{0,80}\b(?:ausgegangen|ausgefallen)\b"

    if re.search(outage_pattern, normalized_text):
        return "stromausfall"

    # NEU: Zusätzliche Verkehrsmuster
    traffic_patterns = [
        r"\b(?:s\d+|s-bahn|u-bahn|zug|züge)\b.{0,100}\bfährt\b.{0,90}\bnicht(?:\s+mehr)?\b",
        r"\bbus(?:linie)?\s*\d*\b.{0,120}\b(?:haltestell\w*\s+aus|wendestelle)\b",
        r"\b(?:lichtzeichenanlage|ampel)\b.{0,60}\b(?:funktioniert\s+nicht|defekt|ausgefallen)\b",
        r"\b(?:fahrbahn|strasse)\b.{0,80}\b(?:spiegelglatt|vereist|glatt)\b",
        r"\bzusammenstoss\b.{0,80}\b(?:autos?|fahrzeuge?)\b",
    ]

    if any(re.search(pattern, normalized_text) for pattern in traffic_patterns):
        return "verkehr"

    # Schritt 2: Eindeutige Stromtarif-Werbung
    advertising_pattern = (
        r"\b(?:stromanbieter|stromtarif|tarif)\b"
        r".{0,60}\b(?:wechseln|vergleichen|abschliessen)\b"
    )

    if re.search(advertising_pattern, normalized_text):
        return "sonstiges"

    # Erkennt eindeutige Alltagssituationen ohne Ereignis.
    neutral_patterns = [
        r"\brabatt\b",
        r"\btag\s+der\s+offenen\s+tür\b",
        r"\bempfehlung\s+für\b.{0,60}\belektriker\b",
        r"\bwochenmarkt\b.{0,80}\bgeöffnet\b",
        r"\bsieht\b.{0,80}\bschön\s+aus\b",
    ]

    if any(re.search(pattern, normalized_text) for pattern in neutral_patterns):
        return "sonstiges"

    # Schritt 3: Hugging Face als Ergänzung
    return classify_event_hf(text)
