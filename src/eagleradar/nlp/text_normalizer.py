def normalize_text(text: str) -> str:
    # Gibt einen leeren String zurück, wenn kein Text vorhanden ist
    if not text:
        return ""

    # Ersetzt alle Arten von Leerzeichen durch normale Leerzeichen
    return "".join(" " if char.isspace() else char for char in text)
