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
# ink = Farbe des Symbols auf dem Marker, icon = SVG-Pfad (viewBox 0 0 24 24) wie im Mockup
EVENT_TYPES = {
    "stromausfall": {
        "label": "Stromausfall",
        "color": "#f5c524",
        "ink": "#141829",  # Gelb braucht dunkles Symbol
        "icon": '<path d="M13.5 2 4.5 13.6h5.9L9 22l10-12.6h-6.1z"/>',
    },
    "hilfepunkt": {
        "label": "Hilfepunkt",
        "color": "#2438c7",
        "ink": "#ffffff",
        "icon": '<path d="M9.6 3.5h4.8v6.1h6.1v4.8h-6.1v6.1H9.6v-6.1H3.5V9.6h6.1z"/>',
    },
    "verkehr": {
        "label": "Verkehr",
        "color": "#2c3a47",
        "ink": "#ffffff",
        "icon": (
            '<path fill-rule="evenodd" d="M3 13.6 4.7 9.3A2 2 0 0 1 6.5 8h7.6a2 2 0 0 1 1.5.7'
            "l2.9 3.4 1.9.4a1.6 1.6 0 0 1 1.3 1.6v2.2a.8.8 0 0 1-.8.8h-1.1a2.5 2.5 0 0 0-4.9 0"
            "H9.2a2.5 2.5 0 0 0-4.9 0h-.5a.8.8 0 0 1-.8-.8zm3.6-1.6h3.9V9.8H7.5zm5.5 0h3.6"
            'l-1.9-2.2H13z"/>'
            '<circle cx="6.8" cy="17.5" r="1.9"/><circle cx="17" cy="17.5" r="1.9"/>'
        ),
    },
    "brand": {
        "label": "Brand",
        "color": "#d8392c",
        "ink": "#ffffff",
        "icon": (
            '<path d="M12.6 1.5c.6 3.6 5.9 5.9 5.9 11.8a6.5 6.5 0 0 1-13 0c0-2.8 1.8-4.2 '
            '2.4-6.9 1.7.9 2.7 2.2 2.9 3.9 1.2-2.2 1.8-5.1 1.8-8.8z"/>'
        ),
    },
}
# Ohne Typ (FA-05 noch nicht gelaufen oder unbekannter Typ): grauer Marker mit Punkt
UNTYPED_ICON = '<circle cx="12" cy="12" r="4"/>'


# Medientyp bestimmt die Markerform, damit die Karte nicht nur über Farbe lesbar ist (FA-08)
MARKER_SHAPES = {
    "text": "circle",
    "bild": "diamond",
}
# Name der Meldungsart in Legende, Popup und Tooltip
MEDIA_LABELS = {
    "text": "Textmeldung",
    "bild": "Bildmeldung",
}


def event_color(event_type: str) -> str:
    """Markerfarbe für einen Ereignistyp; unbekannte Typen werden grau."""
    return EVENT_TYPES.get(event_type, {}).get("color", COLORS["muted"])
