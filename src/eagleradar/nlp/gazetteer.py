"""
Statischer Berlin-Gazetteer für EagleRadar.

Enthält:
- alle 12 Berliner Bezirke
- alle 96 Berliner Ortsteile mit Bezirkszuordnung
- Berliner S- und U-Bahn-Stationen (inkl. derzeit gesperrter U6-Stationen)

Die Stationsnamen werden ohne S-/U-Bahn-Präfix gespeichert.
"""

import re
import unicodedata
from dataclasses import dataclass

from rapidfuzz import fuzz, process


@dataclass
class GazetteerEntry:
    """Ein geografischer Name mit Aliasen, Typ und optionalem Bezirk."""

    official_name: str
    aliases: list[str]
    type: str
    district: str | None = None


# Bezirke und ihre offiziellen Ortsteile.
DISTRICTS: dict[str, list[str]] = {
    "Mitte": [
        "Mitte",
        "Moabit",
        "Hansaviertel",
        "Tiergarten",
        "Wedding",
        "Gesundbrunnen",
    ],
    "Friedrichshain-Kreuzberg": ["Friedrichshain", "Kreuzberg"],
    "Pankow": [
        "Prenzlauer Berg",
        "Weißensee",
        "Blankenburg",
        "Heinersdorf",
        "Karow",
        "Stadtrandsiedlung Malchow",
        "Pankow",
        "Blankenfelde",
        "Buch",
        "Französisch Buchholz",
        "Niederschönhausen",
        "Rosenthal",
        "Wilhelmsruh",
    ],
    "Charlottenburg-Wilmersdorf": [
        "Charlottenburg",
        "Wilmersdorf",
        "Schmargendorf",
        "Grunewald",
        "Westend",
        "Charlottenburg-Nord",
        "Halensee",
    ],
    "Spandau": [
        "Spandau",
        "Haselhorst",
        "Siemensstadt",
        "Staaken",
        "Gatow",
        "Kladow",
        "Hakenfelde",
        "Falkenhagener Feld",
        "Wilhelmstadt",
    ],
    "Steglitz-Zehlendorf": [
        "Steglitz",
        "Lichterfelde",
        "Dahlem",
        "Lankwitz",
        "Zehlendorf",
        "Nikolassee",
        "Wannsee",
    ],
    "Tempelhof-Schöneberg": [
        "Schöneberg",
        "Friedenau",
        "Tempelhof",
        "Mariendorf",
        "Marienfelde",
        "Lichtenrade",
    ],
    "Neukölln": ["Neukölln", "Britz", "Buckow", "Rudow", "Gropiusstadt"],
    "Treptow-Köpenick": [
        "Alt-Treptow",
        "Plänterwald",
        "Baumschulenweg",
        "Johannisthal",
        "Niederschöneweide",
        "Altglienicke",
        "Adlershof",
        "Bohnsdorf",
        "Oberschöneweide",
        "Köpenick",
        "Friedrichshagen",
        "Rahnsdorf",
        "Grünau",
        "Müggelheim",
        "Schmöckwitz",
    ],
    "Marzahn-Hellersdorf": [
        "Marzahn",
        "Biesdorf",
        "Kaulsdorf",
        "Mahlsdorf",
        "Hellersdorf",
    ],
    "Lichtenberg": [
        "Friedrichsfelde",
        "Karlshorst",
        "Lichtenberg",
        "Falkenberg",
        "Malchow",
        "Wartenberg",
        "Neu-Hohenschönhausen",
        "Alt-Hohenschönhausen",
        "Fennpfuhl",
        "Rummelsburg",
    ],
    "Reinickendorf": [
        "Reinickendorf",
        "Tegel",
        "Konradshöhe",
        "Heiligensee",
        "Frohnau",
        "Hermsdorf",
        "Waidmannslust",
        "Lübars",
        "Wittenau",
        "Märkisches Viertel",
        "Borsigwalde",
    ],
}


# Berliner S- und U-Bahn-Stationen.
# Stationsnamen sind kanonisch ohne Verkehrsarten-Präfixe (S, U, S+U).
# Die Liste enthält nur Stationen im Berliner Stadtgebiet. Stationen im
# Brandenburger Umland sind bewusst nicht enthalten.
#
# Die U6-Stationen Alt-Tegel bis Scharnweberstraße sind derzeit wegen
# Bauarbeiten gesperrt, bleiben aber als reale Stationen im Gazetteer.
STATIONS = [
    # S-Bahn
    GazetteerEntry("Adlershof", [], "station"),
    GazetteerEntry("Ahrensfelde", [], "station"),
    GazetteerEntry("Alt-Reinickendorf", [], "station"),
    GazetteerEntry("Altglienicke", [], "station"),
    GazetteerEntry("Anhalter Bahnhof", [], "station"),
    GazetteerEntry("Attilastraße", [], "station"),
    GazetteerEntry("Baumschulenweg", [], "station"),
    GazetteerEntry("Bellevue", [], "station"),
    GazetteerEntry("Betriebsbahnhof Rummelsburg", [], "station"),
    GazetteerEntry("Beusselstraße", [], "station"),
    GazetteerEntry("Biesdorf", [], "station"),
    GazetteerEntry("Blankenburg", [], "station"),
    GazetteerEntry("Bornholmer Straße", [], "station"),
    GazetteerEntry("Botanischer Garten", [], "station"),
    GazetteerEntry("Buch", [], "station"),
    GazetteerEntry("Buckower Chaussee", [], "station"),
    GazetteerEntry("Charlottenburg", [], "station"),
    GazetteerEntry("Eichborndamm", [], "station"),
    GazetteerEntry("Feuerbachstraße", [], "station"),
    GazetteerEntry("Friedenau", [], "station"),
    GazetteerEntry("Friedrichsfelde Ost", [], "station"),
    GazetteerEntry("Friedrichshagen", [], "station"),
    GazetteerEntry("Frohnau", [], "station"),
    GazetteerEntry("Gehrenseestraße", [], "station"),
    GazetteerEntry("Greifswalder Straße", [], "station"),
    GazetteerEntry("Grünau", [], "station"),
    GazetteerEntry("Grünbergallee", [], "station"),
    GazetteerEntry("Grunewald", [], "station"),
    GazetteerEntry("Hackescher Markt", [], "station"),
    GazetteerEntry("Halensee", [], "station"),
    GazetteerEntry("Heerstraße", [], "station"),
    GazetteerEntry("Heiligensee", [], "station"),
    GazetteerEntry("Hermsdorf", [], "station"),
    GazetteerEntry("Hirschgarten", [], "station"),
    GazetteerEntry("Hohenschönhausen", [], "station"),
    GazetteerEntry("Hohenzollerndamm", [], "station"),
    GazetteerEntry("Humboldthain", [], "station"),
    GazetteerEntry("Johannisthal", [], "station"),
    GazetteerEntry("Julius-Leber-Brücke", [], "station"),
    GazetteerEntry("Karlshorst", [], "station"),
    GazetteerEntry("Karow", [], "station"),
    GazetteerEntry("Kaulsdorf", [], "station"),
    GazetteerEntry("Köllnische Heide", [], "station"),
    GazetteerEntry("Köpenick", [], "station"),
    GazetteerEntry("Landsberger Allee", [], "station"),
    GazetteerEntry("Lankwitz", [], "station"),
    GazetteerEntry("Lichtenrade", [], "station"),
    GazetteerEntry("Lichterfelde Ost", [], "station"),
    GazetteerEntry("Lichterfelde Süd", [], "station"),
    GazetteerEntry("Lichterfelde West", [], "station"),
    GazetteerEntry("Mahlsdorf", [], "station"),
    GazetteerEntry("Marienfelde", [], "station"),
    GazetteerEntry("Marzahn", [], "station"),
    GazetteerEntry("Mehrower Allee", [], "station"),
    GazetteerEntry("Messe Nord / ZOB", ["Messe Nord", "ZOB"], "station"),
    GazetteerEntry("Messe Süd (Eichkamp)", ["Messe Süd"], "station"),
    GazetteerEntry("Mexikoplatz", [], "station"),
    GazetteerEntry("Nikolassee", [], "station"),
    GazetteerEntry("Nöldnerplatz", [], "station"),
    GazetteerEntry("Nordbahnhof", [], "station"),
    GazetteerEntry("Oberspree", [], "station"),
    GazetteerEntry("Olympiastadion", [], "station"),
    GazetteerEntry("Oranienburger Straße", [], "station"),
    GazetteerEntry("Osdorfer Straße", [], "station"),
    GazetteerEntry("Ostbahnhof", [], "station"),
    GazetteerEntry("Ostkreuz", [], "station"),
    GazetteerEntry("Pankow-Heinersdorf", [], "station"),
    GazetteerEntry("Pichelsberg", [], "station"),
    GazetteerEntry("Plänterwald", [], "station"),
    GazetteerEntry("Poelchaustraße", [], "station"),
    GazetteerEntry("Prenzlauer Allee", [], "station"),
    GazetteerEntry("Priesterweg", [], "station"),
    GazetteerEntry("Rahnsdorf", [], "station"),
    GazetteerEntry("Raoul-Wallenberg-Straße", [], "station"),
    GazetteerEntry("Rummelsburg", [], "station"),
    GazetteerEntry("Savignyplatz", [], "station"),
    GazetteerEntry("Schichauweg", [], "station"),
    GazetteerEntry("Schlachtensee", [], "station"),
    GazetteerEntry("Schöneberg", [], "station"),
    GazetteerEntry("Schöneweide", [], "station"),
    GazetteerEntry("Schulzendorf", [], "station"),
    GazetteerEntry("Schönholz", [], "station"),
    GazetteerEntry("Sonnenallee", [], "station"),
    GazetteerEntry("Spandau", [], "station"),
    GazetteerEntry("Spindlersfeld", [], "station"),
    GazetteerEntry("Springpfuhl", [], "station"),
    GazetteerEntry("Storkower Straße", [], "station"),
    GazetteerEntry("Stresow", [], "station"),
    GazetteerEntry("Südende", [], "station"),
    GazetteerEntry("Südkreuz", [], "station"),
    GazetteerEntry("Sundgauer Straße", [], "station"),
    GazetteerEntry("Tegel", [], "station"),
    GazetteerEntry("Tiergarten", [], "station"),
    GazetteerEntry("Treptower Park", [], "station"),
    GazetteerEntry("Waidmannslust", [], "station"),
    GazetteerEntry("Wannsee", [], "station"),
    GazetteerEntry("Wartenberg", [], "station"),
    GazetteerEntry("Westend", [], "station"),
    GazetteerEntry("Westkreuz", [], "station"),
    GazetteerEntry("Wilhelmshagen", [], "station"),
    GazetteerEntry("Wilhelmsruh", [], "station"),
    GazetteerEntry("Wollankstraße", [], "station"),
    GazetteerEntry("Wuhlheide", [], "station"),
    GazetteerEntry("Zehlendorf", [], "station"),
    # U-Bahn (einschließlich U-Bahn-Stationen, die auch S-Bahn-Umstiege sind)
    GazetteerEntry("Warschauer Straße", [], "station"),
    GazetteerEntry("Schlesisches Tor", ["schlesi"], "station"),
    GazetteerEntry("Görlitzer Bahnhof", ["görli"], "station"),
    GazetteerEntry("Kottbusser Tor", ["kotti"], "station"),
    GazetteerEntry("Prinzenstraße", [], "station"),
    GazetteerEntry("Hallesches Tor", [], "station"),
    GazetteerEntry("Möckernbrücke", [], "station"),
    GazetteerEntry("Gleisdreieck", [], "station"),
    GazetteerEntry("Kurfürstenstraße", [], "station"),
    GazetteerEntry("Nollendorfplatz", ["nolle", "noll", "nolli"], "station"),
    GazetteerEntry("Wittenbergplatz", [], "station"),
    GazetteerEntry("Augsburger Straße", [], "station"),
    GazetteerEntry("Spichernstraße", [], "station"),
    GazetteerEntry("Hohenzollernplatz", [], "station"),
    GazetteerEntry("Fehrbelliner Platz", [], "station"),
    GazetteerEntry("Heidelberger Platz", [], "station"),
    GazetteerEntry("Rüdesheimer Platz", [], "station"),
    GazetteerEntry("Breitenbachplatz", [], "station"),
    GazetteerEntry("Podbielskiallee", [], "station"),
    GazetteerEntry("Dahlem-Dorf", [], "station"),
    GazetteerEntry("Freie Universität (Thielplatz)", ["Thielplatz"], "station"),
    GazetteerEntry("Oskar-Helene-Heim", [], "station"),
    GazetteerEntry("Onkel Toms Hütte", [], "station"),
    GazetteerEntry("Krumme Lanke", [], "station"),
    GazetteerEntry("Pankow", [], "station"),
    GazetteerEntry("Vinetastraße", [], "station"),
    GazetteerEntry("Schönhauser Allee", [], "station"),
    GazetteerEntry("Eberswalder Straße", [], "station"),
    GazetteerEntry("Senefelderplatz", [], "station"),
    GazetteerEntry("Rosa-Luxemburg-Platz", [], "station"),
    GazetteerEntry("Alexanderplatz", ["alex"], "station"),
    GazetteerEntry("Klosterstraße", [], "station"),
    GazetteerEntry("Märkisches Museum", [], "station"),
    GazetteerEntry("Spittelmarkt", [], "station"),
    GazetteerEntry("Hausvogteiplatz", [], "station"),
    GazetteerEntry("Stadtmitte", [], "station"),
    GazetteerEntry("Anton-Wilhelm-Amo-Straße", ["Mohrenstraße"], "station"),
    GazetteerEntry("Potsdamer Platz", [], "station"),
    GazetteerEntry("Mendelssohn-Bartholdy-Park", [], "station"),
    GazetteerEntry("Bülowstraße", [], "station"),
    GazetteerEntry("Kurfürstendamm", [], "station"),
    GazetteerEntry("Uhlandstraße", [], "station"),
    GazetteerEntry("Ernst-Reuter-Platz", [], "station"),
    GazetteerEntry("Deutsche Oper", [], "station"),
    GazetteerEntry("Bismarckstraße", [], "station"),
    GazetteerEntry("Sophie-Charlotte-Platz", [], "station"),
    GazetteerEntry("Kaiserdamm", [], "station"),
    GazetteerEntry("Theodor-Heuss-Platz", [], "station"),
    GazetteerEntry("Neu-Westend", [], "station"),
    GazetteerEntry("Olympia-Stadion", ["Olympiastadion U-Bahn"], "station"),
    GazetteerEntry("Ruhleben", [], "station"),
    GazetteerEntry("Viktoria-Luise-Platz", [], "station"),
    GazetteerEntry("Bayerischer Platz", [], "station"),
    GazetteerEntry("Rathaus Schöneberg", [], "station"),
    GazetteerEntry("Innsbrucker Platz", [], "station"),
    GazetteerEntry("Louis-Lewin-Straße", [], "station"),
    GazetteerEntry("Hellersdorf", [], "station"),
    GazetteerEntry("Cottbusser Platz", [], "station"),
    GazetteerEntry("Kienberg (Gärten der Welt)", ["Kienberg"], "station"),
    GazetteerEntry("Kaulsdorf-Nord", [], "station"),
    GazetteerEntry("Wuhletal", [], "station"),
    GazetteerEntry("Elsterwerdaer Platz", [], "station"),
    GazetteerEntry("Biesdorf-Süd", [], "station"),
    GazetteerEntry("Tierpark", [], "station"),
    GazetteerEntry("Friedrichsfelde", [], "station"),
    GazetteerEntry("Magdalenenstraße", [], "station"),
    GazetteerEntry("Frankfurter Allee", [], "station"),
    GazetteerEntry("Samariterstraße", [], "station"),
    GazetteerEntry("Frankfurter Tor", [], "station"),
    GazetteerEntry("Weberwiese", [], "station"),
    GazetteerEntry("Strausberger Platz", [], "station"),
    GazetteerEntry("Schillingstraße", [], "station"),
    GazetteerEntry("Rotes Rathaus", [], "station"),
    GazetteerEntry("Museumsinsel", [], "station"),
    GazetteerEntry("Unter den Linden", [], "station"),
    GazetteerEntry("Bundestag", [], "station"),
    GazetteerEntry("Hauptbahnhof", [], "station"),
    GazetteerEntry("Alt-Tegel", [], "station"),
    GazetteerEntry("Borsigwerke", [], "station"),
    GazetteerEntry("Holzhauser Straße", [], "station"),
    GazetteerEntry("Otisstraße", [], "station"),
    GazetteerEntry("Scharnweberstraße", [], "station"),
    GazetteerEntry("Kurt-Schumacher-Platz", [], "station"),
    GazetteerEntry("Afrikanische Straße", [], "station"),
    GazetteerEntry("Rehberge", [], "station"),
    GazetteerEntry("Seestraße", [], "station"),
    GazetteerEntry("Leopoldplatz", [], "station"),
    GazetteerEntry("Reinickendorfer Straße", [], "station"),
    GazetteerEntry("Schwartzkopffstraße", [], "station"),
    GazetteerEntry("Naturkundemuseum", [], "station"),
    GazetteerEntry("Oranienburger Tor", [], "station"),
    GazetteerEntry(
        "Kochstraße (Checkpoint Charlie)", ["Kochstraße", "Checkpoint Charlie"], "station"
    ),
    GazetteerEntry("Mehringdamm", [], "station"),
    GazetteerEntry("Platz der Luftbrücke", [], "station"),
    GazetteerEntry("Paradestraße", [], "station"),
    GazetteerEntry("Tempelhof", [], "station"),
    GazetteerEntry("Alt-Tempelhof", [], "station"),
    GazetteerEntry("Kaiserin-Augusta-Straße", [], "station"),
    GazetteerEntry("Ullsteinstraße", [], "station"),
    GazetteerEntry("Westphalweg", [], "station"),
    GazetteerEntry("Alt-Mariendorf", [], "station"),
    GazetteerEntry("Rathaus Spandau", [], "station"),
    GazetteerEntry("Altstadt Spandau", [], "station"),
    GazetteerEntry("Zitadelle", [], "station"),
    GazetteerEntry("Haselhorst", [], "station"),
    GazetteerEntry("Paulsternstraße", [], "station"),
    GazetteerEntry("Rohrdamm", [], "station"),
    GazetteerEntry("Siemensdamm", [], "station"),
    GazetteerEntry("Halemweg", [], "station"),
    GazetteerEntry("Jakob-Kaiser-Platz", [], "station"),
    GazetteerEntry("Jungfernheide", [], "station"),
    GazetteerEntry("Mierendorffplatz", [], "station"),
    GazetteerEntry("Richard-Wagner-Platz", [], "station"),
    GazetteerEntry("Wilmersdorfer Straße", [], "station"),
    GazetteerEntry("Adenauerplatz", [], "station"),
    GazetteerEntry("Konstanzer Straße", [], "station"),
    GazetteerEntry("Blissestraße", [], "station"),
    GazetteerEntry("Berliner Straße", [], "station"),
    GazetteerEntry("Eisenacher Straße", [], "station"),
    GazetteerEntry("Kleistpark", [], "station"),
    GazetteerEntry("Yorckstraße", [], "station"),
    GazetteerEntry("Yorckstraße (Großgörschenstraße)", ["Großgörschenstraße"], "station"),
    GazetteerEntry("Gneisenaustraße", [], "station"),
    GazetteerEntry("Südstern", [], "station"),
    GazetteerEntry("Hermannplatz", [], "station"),
    GazetteerEntry("Rathaus Neukölln", [], "station"),
    GazetteerEntry("Karl-Marx-Straße", [], "station"),
    GazetteerEntry("Neukölln", [], "station"),
    GazetteerEntry("Grenzallee", [], "station"),
    GazetteerEntry("Blaschkoallee", [], "station"),
    GazetteerEntry("Parchimer Allee", [], "station"),
    GazetteerEntry("Britz-Süd", [], "station"),
    GazetteerEntry("Johannisthaler Chaussee", [], "station"),
    GazetteerEntry("Lipschitzallee", [], "station"),
    GazetteerEntry("Wutzkyallee", [], "station"),
    GazetteerEntry("Zwickauer Damm", [], "station"),
    GazetteerEntry("Wittenau", [], "station"),
    GazetteerEntry("Rathaus Reinickendorf", [], "station"),
    GazetteerEntry("Karl-Bonhoeffer-Nervenklinik", [], "station"),
    GazetteerEntry("Lindauer Allee", [], "station"),
    GazetteerEntry("Paracelsus-Bad", [], "station"),
    GazetteerEntry("Residenzstraße", [], "station"),
    GazetteerEntry("Franz-Neumann-Platz", [], "station"),
    GazetteerEntry("Osloer Straße", [], "station"),
    GazetteerEntry("Pankstraße", [], "station"),
    GazetteerEntry("Voltastraße", [], "station"),
    GazetteerEntry("Bernauer Straße", [], "station"),
    GazetteerEntry("Rosenthaler Platz", [], "station"),
    GazetteerEntry("Weinmeisterstraße", [], "station"),
    GazetteerEntry("Jannowitzbrücke", [], "station"),
    GazetteerEntry("Heinrich-Heine-Straße", [], "station"),
    GazetteerEntry("Moritzplatz", [], "station"),
    GazetteerEntry("Schönleinstraße", [], "station"),
    GazetteerEntry("Boddinstraße", [], "station"),
    GazetteerEntry("Leinestraße", [], "station"),
    GazetteerEntry("Hermannstraße", [], "station"),
    GazetteerEntry("Nauener Platz", [], "station"),
    GazetteerEntry("Amrumer Straße", [], "station"),
    GazetteerEntry("Westhafen", [], "station"),
    GazetteerEntry("Birkenstraße", [], "station"),
    GazetteerEntry("Turmstraße", [], "station"),
    GazetteerEntry("Hansaplatz", [], "station"),
    GazetteerEntry("Güntzelstraße", [], "station"),
    GazetteerEntry("Friedrich-Wilhelm-Platz", [], "station"),
    GazetteerEntry("Walther-Schreiber-Platz", [], "station"),
    GazetteerEntry("Schloßstraße", [], "station"),
    GazetteerEntry("Rathaus Steglitz", [], "station"),
]


def normalize(name: str) -> str:
    """Vereinheitlicht Unicode, Groß-/Kleinschreibung und Leerzeichen."""
    name = unicodedata.normalize("NFKC", name)
    name = name.casefold().strip()
    return re.sub(r"\s+", " ", name)


def _build_gazetteer() -> list[GazetteerEntry]:
    entries: list[GazetteerEntry] = []

    for district_name, district_parts in DISTRICTS.items():
        entries.append(
            GazetteerEntry(
                official_name=district_name,
                aliases=[],
                type="district",
            )
        )

        for part_name in district_parts:
            entries.append(
                GazetteerEntry(
                    official_name=part_name,
                    aliases=[],
                    type="district_part",
                    district=district_name,
                )
            )

    entries.extend(STATIONS)
    return entries


GAZETTEER = _build_gazetteer()


def find_gazetteer_match(name: str) -> GazetteerEntry | None:
    """Sucht einen exakten Treffer in offiziellen Namen und Aliasnamen."""
    search_name = normalize(name)

    if not search_name:
        return None

    for entry in GAZETTEER:
        if normalize(entry.official_name) == search_name:
            return entry

        for alias in entry.aliases:
            if normalize(alias) == search_name:
                return entry

    return None


def find_fuzzy_match(
    name: str,
    threshold: float | None = None,
) -> tuple[GazetteerEntry, float] | None:
    """Sucht einen ähnlichen Gazetteer-Namen mit Mindestähnlichkeit."""
    search_name = normalize(name)

    if not search_name:
        return None

    if threshold is None:
        threshold = 96 if len(search_name) <= 5 else 90

    choices: dict[str, GazetteerEntry] = {}

    for entry in GAZETTEER:
        choices[normalize(entry.official_name)] = entry

        for alias in entry.aliases:
            choices[normalize(alias)] = entry

    match = process.extractOne(
        search_name,
        list(choices.keys()),
        scorer=fuzz.ratio,
        score_cutoff=threshold,
    )

    if match is None:
        return None

    matched_name, score, _ = match
    return choices[matched_name], float(score)
