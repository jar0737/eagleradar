"""Lagekarte mit einem Marker pro Beitrag (FA-02)."""

import folium
import pandas as pd
from branca.element import Element, MacroElement, Template
from folium.plugins import MarkerCluster
from streamlit_folium import st_folium

from eagleradar.ui.layout import FONTS_URL
from eagleradar.ui.popup import POPUP_WIDTH, popup_html
from eagleradar.ui.style import COLORS, EVENT_TYPES, FONT_BODY, UNTYPED_ICON

# Startansicht wie im Mockup: Steglitz-Zehlendorf, von Wannsee bis Steglitz
HOME = ((52.418, 13.17), (52.458, 13.34))
# Weiter als Berlin und Umland lässt sich die Karte nicht verschieben (wie im Mockup)
LIMITS = {"min_lat": 51.9, "max_lat": 53.1, "min_lon": 12.4, "max_lon": 14.4}
HEIGHT = 560
MARKER_SIZE = 30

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


def marker_html(event_type) -> str:
    event = _event(event_type)
    color = event["color"] if event else COLORS["muted"]
    ink = event["ink"] if event else "#ffffff"
    icon = event["icon"] if event else UNTYPED_ICON
    size = MARKER_SIZE
    return (
        f'<div style="width: {size}px; height: {size}px; box-sizing: border-box;'
        f" display: grid; place-items: center; border-radius: 50%; background: {color};"
        f" color: {ink}; border: 2px solid #ffffff;"
        ' box-shadow: 0 0 0 1px rgb(7 35 44 / .3), 0 2px 6px rgb(7 35 44 / .3)">'
        f'<svg viewBox="0 0 24 24" width="17" height="17" fill="currentColor"'
        f' aria-hidden="true">{icon}</svg></div>'
    )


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
        folium.Marker(
            [post["lat"], post["lon"]],
            icon=folium.DivIcon(
                html=marker_html(post["event_type"]),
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
