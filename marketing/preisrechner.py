"""
Daten für den Preisrechner auf /preise/ (Baustein ``preisrechner``, templates/marketing/blocks/preisrechner.html,
static/js/preisrechner.js).

Der Rechner fragt, wer mandari nutzt (Verwaltung, Fraktion, Bürger:in). Verwaltungen geben die Einwohnerzahl an und
wählen mit Ja/Nein: mandari Session (Ratsinformationssystem), mandari Voice (Paket Minutes oder Komplett, Säle mit
Voice Bridge) und als Zusatz Work für alle Fraktionen (Fraktions-Flat). Angezeigt wird der Preis im Monat, im Jahr,
einmalig und im ersten Jahr zusammen. Die Zahlen kommen aus einer Quelle: mandari Voice aus
``marketing/seeds_voice.py``, mandari Session, Fraktions-Flat und mandari Work von hier.

Session und Fraktions-Flat: Vorschlag vom 25.11.2026 nach dem Wettbewerbsranking (intern
geschaeft/preisuebersicht/WETTBEWERB_RANKING_2026-10.md); vor der Veröffentlichung von Sven freizugeben.

Alle Preise brutto inklusive 19 % MwSt. Ohne JavaScript bleibt die Preistabelle unter dem Rechner sichtbar.
"""

from __future__ import annotations

from marketing import seeds_voice as voice

#: mandari Work: ein Preis je Fraktion oder Gruppe (brutto)
WORK_MONAT = 39.90
WORK_JAHR = 399
WORK_DOMAIN = 5

#: mandari Session je Klasse (gleiche Klassen wie Voice): Monatspreis bei Jahresvertrag, Einrichtung; in XL und XXL
#: ist die Einrichtung ein Ab-Preis (Übernahme aus dem bisherigen System nach Umfang).
SESSION = {
    "XS": (249, 1_990),
    "S": (490, 4_900),
    "M": (790, 9_900),
    "L": (1_490, 19_900),
    "XL": (2_990, 34_900),
    "XXL": (3_990, 49_000),
}
SESSION_EINRICHTUNG_AB = {"XL", "XXL"}

#: Work für alle Fraktionen und Gruppen der Kommune (Fraktions-Flat) je Klasse: mit mandari Session, ohne
FLAT = {
    "XS": (149, 179),
    "S": (190, 229),
    "M": (290, 349),
    "L": (490, 590),
    "XL": (590, 690),
    "XXL": (590, 690),
}

ANKER = "rechner"
URL = f"/preise/#{ANKER}"


def adresse(**auswahl) -> str:
    """Adresse des Rechners mit Vorauswahl, z. B. ``adresse(fuer="verwaltung", voice="minutes")``."""
    abfrage = "&".join(f"{schluessel}={wert}" for schluessel, wert in auswahl.items())
    return f"/preise/?{abfrage}#{ANKER}" if abfrage else URL


def daten() -> dict:
    """Alles, was static/js/preisrechner.js braucht (als JSON in die Seite geschrieben)."""
    from marketing.management.commands.migrate_pages_to_streamfield import WORK_AUFRUF, WORK_AUFRUF_URL

    return {
        "mwst": voice.MWST,
        "klassen": [
            {"kuerzel": kuerzel, "bis": bis, "einwohner": text, "minutes": minutes, "minutes_einrichtung": e_minutes,
             "komplett": komplett, "komplett_einrichtung": e_komplett,
             "einrichtung_ab": kuerzel in voice.EINRICHTUNG_AB,
             "session": SESSION[kuerzel][0], "session_einrichtung": SESSION[kuerzel][1],
             "session_einrichtung_ab": kuerzel in SESSION_EINRICHTUNG_AB,
             "flat_mit_session": FLAT[kuerzel][0], "flat_ohne_session": FLAT[kuerzel][1]}
            for kuerzel, bis, text, minutes, e_minutes, komplett, e_komplett in voice.VOICE_KLASSEN
        ],
        "bridge": voice.BRIDGE,
        "nachlass_session": voice.NACHLASS_SESSION_PROZENT,
        "probephase": voice.PROBEPHASE,
        "work": {"monat": WORK_MONAT, "jahr": WORK_JAHR, "domain": WORK_DOMAIN, "aufruf": WORK_AUFRUF},
        "links": {
            "voice": voice.KONTAKT,
            "probephase": voice.PROBEPHASE_URL,
            "session": "/kontakt/?subject=Session-Angebot#termin",
            "work": WORK_AUFRUF_URL,
            "insight": "/insight/",
        },
    }


def tabelle() -> list[dict]:
    """Preise je Klasse für die Tabelle unter dem Rechner (auch ohne JavaScript lesbar)."""
    zeilen = []
    for kuerzel, einwohner, minutes, e_minutes, komplett, e_komplett in voice.KLASSEN:
        session, e_session = SESSION[kuerzel]
        zeilen.append({
            "klasse": kuerzel, "einwohner": einwohner,
            "session": voice.euro(session), "session_einrichtung": voice.euro(
                e_session, ab=kuerzel in SESSION_EINRICHTUNG_AB),
            "minutes": minutes, "minutes_einrichtung": e_minutes,
            "komplett": komplett, "komplett_einrichtung": e_komplett,
            "flat": voice.euro(FLAT[kuerzel][0]), "flat_ohne": voice.euro(FLAT[kuerzel][1]),
        })
    return zeilen
