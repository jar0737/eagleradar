"""Design-Werte: jede Farbe ist ein gültiger Hex-Wert, jeder Ereignistyp hat Name und Farbe."""

import re

from eagleradar.ui.style import COLORS, EVENT_TYPES, MARKER_SHAPES, PAGES, event_color

HEX = re.compile(r"^#[0-9a-fA-F]{6}$")


def test_colors_are_hex_or_rgba():
    for name, value in COLORS.items():
        assert HEX.match(value) or value.startswith("rgba("), name


def test_event_types_have_label_and_color():
    for key, event in EVENT_TYPES.items():
        assert event["label"], key
        assert HEX.match(event["color"]), key


def test_unknown_event_type_falls_back_to_muted():
    assert event_color("gibt-es-nicht") == COLORS["muted"]


def test_text_and_image_have_different_shapes():
    assert MARKER_SHAPES["text"] != MARKER_SHAPES["bild"]


def test_every_page_has_an_icon():
    from eagleradar.ui.layout import ASSETS

    assert (ASSETS / "logo.svg").exists()
    for key, _label, _path in PAGES:
        assert (ASSETS / f"icon_{key}.svg").exists(), key


def test_initials():
    from eagleradar.ui.layout import initials

    assert initials("Georgii Smotrikovskii") == "GS"
    assert initials("Zena") == "Z"
    assert initials("") == "?"


def test_roles_show_known_pages():
    from eagleradar.ui.style import ROLES

    keys = {key for key, _label, _path in PAGES}
    assert ROLES["einsatz"]["pages"] == ["karte", "info"]
    for role in ROLES.values():
        assert set(role["pages"]) <= keys


def test_role_badge():
    from eagleradar.ui.layout import role_badge

    assert role_badge({"role": "einsatz", "org": "Feuerwehr"}) == "Einsatzkraft, Feuerwehr"
    assert role_badge({"role": "analyse", "org": ""}) == "Analyst:in"
