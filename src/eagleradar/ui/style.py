"""Design-Werte aus Mockup v9: an einer Stelle, damit alle Seiten gleich aussehen."""

COLORS = {
    "primary": "#2438c7",  # Ultra-Blau: Buttons, Links, aktive Elemente
    "on_primary": "#ffffff",  # Text auf Primärfarbe
    "background": "#eef3f4",
    "surface": "#ffffff",  # Karten, Seitenleiste
    "text": "#0b2129",
    "muted": "#546970",  # Nebentexte
    "amber": "#f08a1c",  # Zähler, Hinweise
    "amber_ink": "#1d1206",  # Text auf Amber
    "mark": "#c62f22",  # Hervorhebung, Fehler
    "ok": "#1a7d4d",
    # Dunkle Leisten (Header, Footer)
    "night": "#07232c",
    "night_ink": "#f1f8f9",  # Text auf dunkler Leiste
    "night_muted": "#a6c1c8",  # inaktive Links, Footer-Text
    "night_active": "#1b4552",  # Hintergrund des aktiven Menüpunkts
    "night_rule": "rgba(255, 255, 255, 0.16)",  # Trennlinie im Footer
    "rule": "#d3dfe2",  # Rahmen, Trennlinien
    "ultra_soft": "#e3e8fb",  # Hintergrund der Rollen-Marke
}

# Dunkles Design (Mockup v9, [data-theme="dark"]): nur die Werte, die sich ändern
COLORS_DARK = {
    "primary": "#86abff",
    "on_primary": "#06161b",
    "background": "#08191f",
    "surface": "#0e242c",
    "text": "#ecf4f5",
    "muted": "#92a9af",
    "amber": "#ff9d38",
    "mark": "#ff7364",
    "ok": "#45cc8a",
    "night": "#05161c",
    "night_active": "#0e2c36",
    "rule": "#1f3d47",
    "ultra_soft": "#16294d",
}

FONT_DISPLAY = "Radio Canada Big"  # Logo, Überschriften
FONT_BODY = "Radio Canada"  # Fließtext, Menü

# Seiten im Menü (Reihenfolge wie im Mockup): Schlüssel, Name, Pfad
PAGES = [
    ("karte", "Lagekarte", "/"),
    ("pruefen", "Zu prüfen", "/pruefen"),
    ("quellen", "Datenquellen", "/quellen"),
    ("statistik", "Statistik", "/statistik"),
    ("info", "So funktioniert’s", "/info"),
]

# Rollen wie im Mockup: welche Seiten sie sehen und welche Akzentfarbe (Avatar, Rollen-Marke)
ROLES = {
    "einsatz": {
        "label": "Einsatzkraft",
        "pages": ["karte", "info"],
        "accent": {"light": "#2438c7", "dark": "#86abff"},  # Ultra-Blau
        "accent_soft": {"light": "#e6ebfb", "dark": "#16294d"},
    },
    "analyse": {
        "label": "Analyst:in",
        "pages": ["karte", "pruefen", "quellen", "statistik", "info"],
        "accent": {"light": "#0f5f6e", "dark": "#56bccb"},  # Petrol
        "accent_soft": {"light": "#dcedef", "dark": "#0f363f"},
    },
}
ACCENT_INK = {"light": "#ffffff", "dark": "#06161b"}  # Text auf der Akzentfarbe

# Ereignistypen: Anzeigename und Markerfarbe (FA-05, FA-08)
EVENT_TYPES = {
    "stromausfall": {"label": "Stromausfall", "color": "#f5c524"},
    "hilfepunkt": {"label": "Hilfepunkt", "color": "#2438c7"},
    "verkehr": {"label": "Verkehr", "color": "#2c3a47"},
    "brand": {"label": "Brand", "color": "#d8392c"},
}

# Medientyp bestimmt die Markerform, damit die Karte nicht nur über Farbe lesbar ist (FA-08)
MARKER_SHAPES = {
    "text": "circle",
    "bild": "diamond",
}


def event_color(event_type: str) -> str:
    """Markerfarbe für einen Ereignistyp; unbekannte Typen werden grau."""
    return EVENT_TYPES.get(event_type, {}).get("color", COLORS["muted"])
