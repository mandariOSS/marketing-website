"""
Daten für den Preisrechner auf /preise/ (Baustein ``preisrechner``, templates/marketing/blocks/preisrechner.html,
static/js/preisrechner.js).

Der Rechner fragt, wer mandari nutzt (Verwaltung, Fraktion, Bürger:in), bei Verwaltungen die Einwohnerzahl und die
Produkte, und zeigt den Preis im Monat, im Jahr und einmalig. Die Zahlen kommen aus einer Quelle: mandari Voice aus
``marketing/seeds_voice.py``, mandari Work von hier (dieselben Werte stehen in der Übersicht „Alle Produkte“).
mandari Session hat noch keine öffentliche Preisliste; der Rechner nennt sie mit „Angebot nach Einwohnerzahl“ und
zieht den Nachlass für mandari Voice ab.

Alle Preise brutto inklusive 19 % MwSt. Ohne JavaScript bleibt die Tabelle der Voice-Preise sichtbar.
"""

from __future__ import annotations

from marketing import seeds_voice as voice

#: mandari Work: ein Preis je Fraktion oder Gruppe (brutto)
WORK_MONAT = 39.90
WORK_JAHR = 399
WORK_DOMAIN = 5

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
             "einrichtung_ab": kuerzel in voice.EINRICHTUNG_AB}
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
    """Voice-Preise je Klasse für die Tabelle unter dem Rechner (auch ohne JavaScript lesbar)."""
    return [
        {"klasse": kuerzel, "einwohner": einwohner, "minutes": minutes, "minutes_einrichtung": e_minutes,
         "komplett": komplett, "komplett_einrichtung": e_komplett}
        for kuerzel, einwohner, minutes, e_minutes, komplett, e_komplett in voice.KLASSEN
    ]
