"""Lagekarte mit einem Marker pro Beitrag (FA-02), Markerform nach Meldungsart (FA-08)."""

from html import escape

import folium
import pandas as pd
from branca.element import Element, MacroElement, Template
from folium.plugins import MarkerCluster
from streamlit_folium import st_folium

from eagleradar.ui.layout import FONTS_URL
from eagleradar.ui.popup import POPUP_WIDTH, popup_html
from eagleradar.ui.style import (
    COLORS,
    COLORS_DARK,
    EVENT_TYPES,
    FONT_BODY,
    MARKER_SHAPES,
    MEDIA_LABELS,
    UNTYPED_ICON,
)

# Startansicht wie im Mockup: Steglitz-Zehlendorf, von Wannsee bis Steglitz
HOME = ((52.418, 13.17), (52.458, 13.34))
# Weiter als Berlin und Umland lässt sich die Karte nicht verschieben (wie im Mockup)
LIMITS = {"min_lat": 51.9, "max_lat": 53.1, "min_lon": 12.4, "max_lon": 14.4}
HEIGHT = 560
MARKER_SIZE = 30
# Kantenlänge der Raute: gedreht ist ihre Diagonale etwas größer als der Kreis, die Fläche gleich
DIAMOND_SIZE = 25

# OSM-Kacheln brauchen keinen Schlüssel (CARTO verlangt seit 2026 einen API-Key)
_TILES = "https://tile.openstreetmap.org/{z}/{x}/{y}.png"
_ATTRIBUTION = '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>-Mitwirkende'
# Gedämpfte Kacheln wie im Mockup, damit die Marker herausstechen. Nur die Kacheln werden
# umgefärbt, Marker und Häufungen behalten ihre Farben.
_TILE_FILTER = {
    False: "saturate(.3) contrast(.92) brightness(1.04)",
    True: "invert(1) hue-rotate(180deg) brightness(.85) contrast(.9) saturate(.4)",
}
_FONTS = f'<link rel="stylesheet" href="{FONTS_URL}">'

# Häufung wie im Mockup: Petrol-Kreis mit Anzahl, wächst mit der Zahl der Meldungen.
# Anders als im Mockup kein disableClusteringAtZoom: Meldungen am selben Punkt würden sich
# sonst verdecken, so fächern sie bei maximalem Zoom auf.
_CLUSTER_OPTIONS = {"showCoverageOnHover": False, "maxClusterRadius": 46, "spiderfyOnMaxZoom": True}
_CLUSTER_ICON = """function (cluster) {
    var n = cluster.getChildCount(), size = Math.min(56, 36 + n * 0.7);
    return L.divIcon({
        html: '<span>' + n + '</span>', className: 'er-cluster', iconSize: [size, size],
    });
}"""
_CLUSTER_CSS = """<style>
.er-cluster {{ display: grid !important; place-items: center; border-radius: 50%;
  background: color-mix(in oklab, {color} 26%, transparent); }}
.er-cluster span {{ display: grid; place-items: center; width: calc(100% - 8px);
  height: calc(100% - 8px); border-radius: 50%; background: {color}; color: {ink};
  font: 700 13px/1 '{font}', sans-serif; box-shadow: 0 1px 2px rgb(7 35 44 / .14); }}
</style>"""
_CLUSTER_COLORS = {False: ("#0f5f6e", "#ffffff"), True: ("#56bccb", "#061a1e")}


class _Controls(MacroElement):
    """Maßstab nur metrisch, Quellenangabe ohne Leaflet-Präfix wie im Mockup."""

    _template = Template(
        "{% macro script(this, kwargs) %}"
        "L.control.scale({imperial: false}).addTo({{ this._parent.get_name() }});"
        "{{ this._parent.get_name() }}.attributionControl.setPrefix(false);"
        "{% endmacro %}"
    )


def _event(event_type) -> dict | None:
    return EVENT_TYPES.get(event_type) if isinstance(event_type, str) else None


def marker_shape(media_type) -> str:
    """ "circle" für Text, "diamond" für Bild; fehlender oder unbekannter Typ zählt als Text."""
    return MARKER_SHAPES.get(media_type, "circle") if isinstance(media_type, str) else "circle"


def _shape_css(shape: str, color: str, size: int) -> str:
    """Form ohne Symbol: Kreis oder auf die Spitze gestellte, leicht abgerundete Raute."""
    if shape == "diamond":
        side = round(DIAMOND_SIZE * size / MARKER_SIZE)
        form = f"width: {side}px; height: {side}px; border-radius: 5px; transform: rotate(45deg);"
    else:
        form = f"width: {size}px; height: {size}px; border-radius: 50%;"
    return (
        f"grid-area: 1 / 1; box-sizing: border-box; {form} background: {color};"
        " border: 2px solid #ffffff;"
        " box-shadow: 0 0 0 1px rgb(7 35 44 / .3), 0 2px 6px rgb(7 35 44 / .3)"
    )


def marker_html(event_type, media_type="text", size: int = MARKER_SIZE) -> str:
    """Farbe und Symbol nach Ereignistyp, Form nach Meldungsart (FA-08)."""
    event = _event(event_type)
    color = event["color"] if event else COLORS["muted"]
    ink = event["ink"] if event else "#ffffff"
    icon = event["icon"] if event else UNTYPED_ICON
    shape = marker_shape(media_type)
    glyph = round(17 * size / MARKER_SIZE)
    # Form und Symbol liegen in derselben Rasterzelle: die Raute dreht sich, das Symbol nicht
    return (
        f'<div data-shape="{shape}" style="width: {size}px; height: {size}px;'
        f' display: grid; place-items: center; color: {ink}">'
        f'<div style="{_shape_css(shape, color, size)}"></div>'
        f'<svg viewBox="0 0 24 24" width="{glyph}" height="{glyph}" fill="currentColor"'
        f' aria-hidden="true" style="grid-area: 1 / 1; position: relative">{icon}</svg></div>'
    )


def _legend_row(symbol: str, label: str) -> str:
    return f'<li><span class="er-legend__sym">{symbol}</span>{escape(label)}</li>'


def legend_html() -> str:
    """Legende unten links: Ereignistypen (Farbe + Symbol) und Meldungsarten (Form)."""
    types = "".join(
        _legend_row(marker_html(key, size=20), event["label"]) for key, event in EVENT_TYPES.items()
    )
    types += _legend_row(marker_html(None, size=20), "Ohne Typ")
    neutral = COLORS["muted"]
    media = "".join(
        _legend_row(
            f'<span style="display: grid; place-items: center; width: 20px; height: 20px">'
            f'<span style="{_shape_css(marker_shape(key), neutral, 20)}"></span></span>',
            label,
        )
        for key, label in MEDIA_LABELS.items()
    )
    return (
        '<details class="er-legend" open><summary>Legende</summary>'
        f'<p class="er-legend__head">Ereignistyp</p><ul>{types}</ul>'
        f'<p class="er-legend__head">Meldungsart</p><ul>{media}</ul>'
        '<p class="er-legend__note">Zahl im Kreis: mehrere Meldungen in der Nähe</p>'
        "</details>"
    )


_LEGEND_CSS = """<style>
.er-legend {{ background: {surface}; color: {text}; border: 1px solid {rule};
  border-radius: 10px; box-shadow: 0 2px 8px rgb(7 35 44 / .18);
  font: 12.5px/1.3 '{font}', sans-serif; min-width: 160px; }}
.er-legend summary {{ cursor: pointer; padding: 7px 12px; font-weight: 600;
  list-style-position: inside; }}
.er-legend[open] summary {{ border-bottom: 1px solid {rule}; }}
.er-legend ul {{ list-style: none; margin: 0; padding: 2px 12px 6px; }}
.er-legend li {{ display: flex; align-items: center; gap: 8px; padding: 1px 0; }}
.er-legend__sym {{ display: inline-grid; place-items: center; width: 22px; height: 22px; }}
.er-legend__head {{ margin: 0; padding: 6px 12px 0; color: {muted}; font-size: 11px;
  font-weight: 600; letter-spacing: .04em; text-transform: uppercase; }}
.er-legend__note {{ margin: 0; padding: 4px 12px 10px; color: {muted}; font-size: 12px;
  border-top: 1px solid {rule}; padding-top: 8px; }}
</style>"""


class _Legend(MacroElement):
    """Legende als Leaflet-Steuerelement: klappt auf und zu, Klicks gehen nicht an die Karte."""

    _template = Template(
        "{% macro script(this, kwargs) %}"
        "(function () {"
        " var legend = L.control({position: 'bottomleft'});"
        " legend.onAdd = function () {"
        "  var box = L.DomUtil.create('div', 'er-legend-box');"
        "  box.innerHTML = {{ this.html|tojson }};"
        "  L.DomEvent.disableClickPropagation(box); L.DomEvent.disableScrollPropagation(box);"
        "  return box;"
        " };"
        " legend.addTo({{ this._parent.get_name() }});"
        "})();"
        "{% endmacro %}"
    )

    def __init__(self) -> None:
        super().__init__()
        self._name = "Legend"
        self.html = legend_html()


def base_map(dark: bool = False) -> folium.Map:
    """Karte ohne Marker: Kacheln, Startansicht, Bedienelemente."""
    m = folium.Map(
        tiles=_TILES, attr=_ATTRIBUTION, min_zoom=9, max_zoom=19, max_bounds=True, **LIMITS
    )
    m.fit_bounds([list(HOME[0]), list(HOME[1])])
    m.add_child(_Controls())
    header = m.get_root().header
    header.add_child(Element(_FONTS))
    header.add_child(
        Element(f"<style>.leaflet-tile-pane {{ filter: {_TILE_FILTER[dark]}; }}</style>")
    )
    color, ink = _CLUSTER_COLORS[dark]
    header.add_child(Element(_CLUSTER_CSS.format(color=color, ink=ink, font=FONT_BODY)))
    palette = {**COLORS, **COLORS_DARK} if dark else COLORS
    header.add_child(
        Element(
            _LEGEND_CSS.format(
                surface=palette["surface"],
                text=palette["text"],
                rule=palette["rule"],
                muted=palette["muted"],
                font=FONT_BODY,
            )
        )
    )
    m.add_child(_Legend())
    # Leere Häufung, damit das Plugin schon mit der Grundkarte geladen wird
    MarkerCluster().add_to(m)
    return m


def marker_layer(placed: pd.DataFrame) -> folium.FeatureGroup:
    """Ein Marker pro Beitrag; placed: Beiträge mit lat/lon, wie aus load_posts()."""
    # st_folium tauscht beim Filtern genau diese FeatureGroup aus, deshalb liegt die
    # Häufung darin und nicht direkt auf der Karte
    layer = folium.FeatureGroup(name="Meldungen")
    cluster = MarkerCluster(options=_CLUSTER_OPTIONS, icon_create_function=_CLUSTER_ICON)
    cluster.add_to(layer)
    half = MARKER_SIZE // 2
    for post in placed.to_dict("records"):
        event = _event(post["event_type"])
        label = event["label"] if event else "Ohne Typ"
        media = post.get("media_type")
        if marker_shape(media) == "diamond":
            label = f"{label}, {MEDIA_LABELS['bild']}"
        folium.Marker(
            [post["lat"], post["lon"]],
            icon=folium.DivIcon(
                html=marker_html(post["event_type"], media),
                icon_size=(MARKER_SIZE, MARKER_SIZE),
                icon_anchor=(half, half),
                popup_anchor=(0, -half),
                class_name="er-marker",  # ohne eigene Klasse malt Leaflet ein weißes Quadrat
            ),
            popup=folium.Popup(popup_html(post, place=post["place"]), max_width=POPUP_WIDTH),
            # Leaflet setzt den Titel als Text, nicht als HTML: nicht escapen
            title=f"{label}: {post['place']}" if post["place"] else label,
            alt=label,
            keyboard=True,
        ).add_to(cluster)
    return layer


def build_map(placed: pd.DataFrame, dark: bool = False) -> folium.Map:
    """Ganze Karte mit Markern, z. B. für Tests oder einen HTML-Export."""
    m = base_map(dark)
    marker_layer(placed).add_to(m)
    return m


def show_map(placed: pd.DataFrame, dark: bool = False) -> None:
    # Nur die Marker werden getauscht, so bleibt der Ausschnitt beim Filtern stehen.
    # returned_objects=[]: Verschieben und Zoomen lösen keinen Neustart der Seite aus
    st_folium(
        base_map(dark),
        feature_group_to_add=marker_layer(placed),
        height=HEIGHT,
        use_container_width=True,
        returned_objects=[],
        key="lagekarte",
    )
