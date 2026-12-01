import pytest

from eagleradar.nlp.event_classifier import classify_event


# Prüft, ob Stromausfall erkannt wird
def test_detect_stromausfall():
    text = "Stromausfall in Zehlendorf!"
    result = classify_event(text)
    assert result == "stromausfall"


# Prüft einen Beitrag ohne Ereignis.
def test_no_event():
    text = "Heute ist schönes Wetter."
    result = classify_event(text)
    assert result == "sonstiges"


# Prüft die Formulierung "keinen Strom".
def test_detect_keinen_strom():
    text = "Wir haben seit gestern keinen Strom."
    result = classify_event(text)
    assert result == "stromausfall"


# Prüft die Formulierung "Strom weg".
def test_detect_strom_weg():
    text = "Seit 8 Uhr ist der Strom weg."
    result = classify_event(text)
    assert result == "stromausfall"


# Prüft die Formulierung "ohne Strom".
def test_detect_ohne_strom():
    text = "In Wannsee sind alle ohne Strom."
    result = classify_event(text)
    assert result == "stromausfall"


# Prüft die Erkennung eines Hilfepunkts.
def test_detect_hilfepunkt():
    text = "Am Rathaus Wannsee gibt es einen Hilfepunkt."
    result = classify_event(text)
    assert result == "hilfepunkt"


# Prüft die Erkennung von Notrufannahmepunkten.
def test_detect_notrufannahmepunkte():
    text = "Die Feuerwehr richtet Notrufannahmepunkte ein."
    result = classify_event(text)
    assert result == "hilfepunkt"


# Prüft die Erkennung einer Anlaufstelle.
def test_detect_anlaufstelle():
    text = "Eine Anlaufstelle für Betroffene wurde eröffnet."
    result = classify_event(text)
    assert result == "hilfepunkt"


# Prüft die Erkennung eines Staus.
def test_detect_stau():
    text = "Auf der B1 gibt es einen großen Stau."
    result = classify_event(text)
    assert result == "verkehr"


# Prüft die Erkennung eines Verkehrsunfalls.
def test_detect_verkehrsunfall():
    text = "Wegen eines Verkehrsunfalls kommt es zu Verzögerungen."
    result = classify_event(text)
    assert result == "verkehr"


# Prüft die Erkennung einer Straßensperrung.
def test_detect_strassensperrung():
    text = "In Zehlendorf gibt es eine Straßensperrung."
    result = classify_event(text)
    assert result == "verkehr"


# Prüft die Erkennung eines brennenden Gebäudes.
def test_detect_brennt():
    text = "In Zehlendorf brennt ein Gebäude."
    result = classify_event(text)
    assert result == "brand"


# Prüft die Erkennung eines Kabelbrands.
def test_detect_kabelbrand():
    text = "Ein Kabelbrand wurde gemeldet."
    result = classify_event(text)
    assert result == "brand"


# Prüft die Erkennung von Rauchentwicklung.
def test_detect_rauchentwicklung():
    text = "Starke Rauchentwicklung in Lichterfelde."
    result = classify_event(text)
    assert result == "brand"


# Prüft, dass Brandenburg kein Brandereignis ist.
def test_no_false_brand_brandenburg():
    text = "Ich wohne in Brandenburg."
    result = classify_event(text)
    assert result == "sonstiges"


# Prüft, dass Feuerwehr allein keinen Brand bedeutet.
def test_no_false_brand_feuerwehr():
    text = "Die Feuerwehr ist vor Ort."
    result = classify_event(text)
    assert result == "sonstiges"


# Prüft die Priorität bei mehreren Ereignistypen.
def test_stromausfall_und_kabelbrand():
    text = "Wegen eines Kabelbrands gibt es einen Stromausfall."
    result = classify_event(text)
    assert result == "stromausfall"


# Prüft, ob eine Verneinung berücksichtigt wird.
def test_kein_stromausfall():
    text = "Es gab keinen Stromausfall in Zehlendorf."
    result = classify_event(text)
    assert result == "sonstiges"


# Prüft einen Brand bei verneintem Stromausfall.
def test_brand_ohne_stromausfall():
    text = "Kein Stromausfall, aber ein Kabelbrand in Zehlendorf."
    result = classify_event(text)
    assert result == "brand"


def test_strom_wiederhergestellt():
    text = "Lichterfelde ist wieder am Netz."
    result = classify_event(text)
    assert result == "sonstiges"


# Testet mehrere Beiträge mit ihren erwarteten Ereignistypen.
@pytest.mark.parametrize(
    "text, expected",
    [
        ("Ein Kabelbrand an der Brücke über den Teltow Kanal.", "brand"),
        ("S Bahnhof Nikolassee #Stromausfall #Berlin", "stromausfall"),
        ("#Stromausfall: 10 Notrufannahmepunkte sind eingerichtet", "hilfepunkt"),
        ("Der Stromausfall soll bis Donnerstag anhalten.", "stromausfall"),
        ("Lichterfelde wieder am Netz, aber leider nicht Zehlendorf/Wannsee.", "stromausfall"),
    ],
)
def test_fa05_dataset_examples(text, expected):
    result = classify_event(text)

    assert result == expected


# Prüft, dass "Staubsauger" kein Verkehrsereignis ist.
def test_stau_in_staubsauger():
    text = "Mein Staubsauger ist kaputt."
    result = classify_event(text)
    assert result == "sonstiges"


# Prüft, dass ein verneinter Brand nicht erkannt wird.
def test_verneinter_brand():
    text = "Es gab keinen Brand in Zehlendorf."
    result = classify_event(text)
    assert result == "sonstiges"


# Prüft eine verneinte Brandaussage.
def test_brennt_nicht():
    text = "Das Gebäude brennt nicht."
    result = classify_event(text)
    assert result == "sonstiges"


# Prüft einen verneinten Stau.
def test_kein_stau():
    text = "Es gibt keinen Stau auf der B1."
    result = classify_event(text)
    assert result == "sonstiges"


# nicht als Stromausfall klassifiziert wird.
def test_stromausfall_nicht_das_thema():
    text = "In dem Artikel gehts nicht um den Stromausfall in Berlin."
    result = classify_event(text)
    assert result == "sonstiges"


# Prüft schwierigere Formulierungen für FA-05.
@pytest.mark.parametrize(
    "text, expected",
    [
        (
            "Die S-Bahn fährt wegen einer Störung nicht.",
            "verkehr",
        ),
        (
            "In Zehlendorf wurde die Straße gesperrt.",
            "verkehr",
        ),
        (
            "Aus dem Keller steigt dichter Rauch auf.",
            "brand",
        ),
        (
            "Ein Kabelbrand wurde am Bahnhof gemeldet.",
            "brand",
        ),
        (
            "Heute gibt es keine Straßensperrung.",
            "sonstiges",
        ),
        (
            "Die Feuerwehr macht heute eine Übung.",
            "sonstiges",
        ),
    ],
)
def test_fa05_robustheit(text, expected):
    result = classify_event(text)

    assert result == expected


# Prüft Hilfsangebote bei einem Stromausfall.
def test_hilfepunkt_hilfsangebote():
    text = "Weitere Infos zum Stromausfall in Steglitz-Zehlendorf und Hilfsangebote."
    result = classify_event(text)
    assert result == "hilfepunkt"


# Prüft Aufwärmmöglichkeiten für Betroffene.
def test_hilfepunkt_aufwaermen():
    text = "Die vom Stromausfall Betroffenen sollen sich im Bürgerhaus aufwärmen können."
    result = classify_event(text)
    assert result == "hilfepunkt"


# Prüft, dass eine metaphorische Anlaufstelle
# nicht als Hilfepunkt erkannt wird.
def test_anlaufstelle_false_positive():
    text = "Anlaufstellen für Dauerempörte und der Anschlag von Berlin"
    result = classify_event(text)
    assert result == "sonstiges"


# Prüft, dass eine echte Anlaufstelle
# weiterhin richtig erkannt wird.
def test_anlaufstelle_betroffene():
    text = "Eine Anlaufstelle für Betroffene wurde eröffnet."
    result = classify_event(text)
    assert result == "hilfepunkt"


# Prüft die Erkennung eines Brandanschlags.
def test_detect_brandanschlag():
    text = "Die Polizei untersucht einen Brandanschlag in Berlin."
    result = classify_event(text)
    assert result == "brand"


# Prüft den konkreten Fehler aus unserem Datensatz.
def test_brandanschlag_dataset():
    text = "Die Vulkangruppe gesteht – Warum sie hinter dem Brandanschlag stehen.mp4"
    result = classify_event(text)
    assert result == "brand"


# Prüft die Erkennung von Stromausfällen im Plural.
def test_stromausfaelle_plural():
    text = "Kurzzeitige Stromausfälle wären möglich gewesen."
    result = classify_event(text)
    assert result == "stromausfall"


# Prüft die Erkennung einer Strom-Attacke.
def test_strom_attacke():
    text = "Berlin im Dunkeln: Regierung hilft nach Strom-Attacke!"
    result = classify_event(text)
    assert result == "stromausfall"
