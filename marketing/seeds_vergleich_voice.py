"""
Seed-Inhalte des Voice-Vergleichs: /vergleich/mandari-voice/ und /vergleich/mandari-voice-vs-<anbieter>/.

Sven 26.11.2026: „So wie wir einen Vergleich mit Somacos usw. haben, sollten wir bei unserem Produkt Voice auch
Vergleiche haben!“ Aufbau und Regeln wie beim RIS-Vergleich (marketing/seeds_vergleich.py):

* Vergleichende Werbung nach § 6 UWG: nur objektiv nachprüfbare, öffentlich belegte Aussagen, sachlicher Ton,
  keine Herabsetzung. Jede Angabe zu einem Anbieter trägt ein Quellenkürzel ([SM1], [VT2] …), die Quellen stehen
  mit Abrufdatum am Ende jeder Seite. Wo wir nichts gefunden haben, steht „keine öffentliche Angabe“, nie „fehlt“.
* Aussagen eines Anbieters über einen anderen gelten nicht als Beleg.
* Die Spalte mandari Voice beschreibt, was auf /voice/ steht (Pilotphase). Was Voice nicht bietet, steht offen da
  (Aufnahme nur im Browser, noch keine Referenzen).

Grundlage: interne Marktanalyse vom 23.11.2026 (.private/markt/voice_2026-11/), jede Zelle am ABRUF an den Quellen
geprüft. Ändert sich ein Stand, hier anpassen und mit `refresh_seeded_page mandari-voice --force` bzw.
`refresh_seeded_page mandari-voice-vs-<anbieter> --force` neu seeden.

Zellen: (Status, Zusatz). Status für Anbieter: yes, partial, unknown; für mandari Voice zusätzlich open.
"""

from __future__ import annotations

from marketing.seeds_vergleich_voice_daten import ABRUF, ANBIETER, QUELLEN, STAND

# ── Funktionen ───────────────────────────────────────────────────────────────
GRUPPEN = [
    ("Aufnahme und Übertragung", [
        ("upload", "Aufnahme hochladen (Audio oder Video)"),
        ("aufnahme", "Aufnahme im Browser oder per App"),
        ("stream", "Livestream mit Mediathek"),
        ("live_untertitel", "Live-Untertitel während der Sitzung"),
        ("sprachen", "Untertitel in weiteren Sprachen"),
        ("videokonferenz", "Teams, Zoom oder Webex"),
        ("souveraene_vk", "OpenTalk, Jitsi oder BigBlueButton"),
        ("konferenzanlage", "Anbindung der Konferenzanlage im Saal"),
    ]),
    ("Niederschrift", [
        ("top_gliederung", "Gliederung nach Tagesordnungspunkten"),
        ("protokollarten", "Ergebnis-, Verlaufs- und Wortprotokoll"),
        ("tagesordnung_ris", "Tagesordnung aus dem Ratsinformationssystem"),
        ("oparl", "OParl, unabhängig vom Hersteller des RIS"),
        ("sprecher", "Namen der Redner:innen im Protokoll"),
        ("leichte_sprache", "Leichte oder Einfache Sprache"),
        ("export", "Export als Word oder PDF"),
    ]),
    ("Datenschutz und Betrieb", [
        ("hosting", "Betrieb in Deutschland oder der EU"),
        ("on_premise", "Betrieb auf eigenen Servern"),
        ("eigener_ki_endpunkt", "Eigener KI-Endpunkt der Kommune"),
        ("modelle", "Eingesetzte KI-Modelle offen benannt"),
        ("quellcode", "Offener Quellcode"),
        ("loeschung", "Automatische Löschung der Aufnahmen"),
        ("nichtoeffentlich", "Nichtöffentliche Teile automatisch ausgenommen"),
    ]),
    ("Preise und Praxis", [
        ("preise", "Preise öffentlich"),
        ("kunden", "Im Einsatz bei Kommunen"),
    ]),
]

ANZAHL_FUNKTIONEN = sum(len(rows) for _, rows in GRUPPEN)


def _voice():
    """Spalte mandari Voice, aus den Angaben auf /voice/ (seeds_voice.py)."""
    from marketing import seeds_voice

    return {
        "upload": ("yes", "Aufnahme hochladen, auch nach der Sitzung"),
        "aufnahme": ("partial", "Aufnahme im Browser; eine eigene App gibt es nicht"),
        "stream": ("yes", "Voice Stream mit Mediathek, Kapitel je Tagesordnungspunkt (Voice Komplett)"),
        "live_untertitel": ("yes", "Voice Live für Saalanzeige, Live-Ticker und Stream (Voice Komplett)"),
        "sprachen": ("yes", "Übersetzung in die 24 Amtssprachen der EU (Voice Komplett)"),
        "videokonferenz": ("yes", "Voice Connect: Zoom, Microsoft Teams und Webex (Voice Komplett)"),
        "souveraene_vk": ("yes", "Voice Connect: OpenTalk, BigBlueButton und Jitsi (Voice Komplett)"),
        "konferenzanlage": ("yes", "Voice Bridge, etwa für Bosch DICENTIS, Televic, Shure oder Sennheiser"),
        "top_gliederung": ("yes", "Entwurf je Tagesordnungspunkt"),
        "protokollarten": ("yes", "Ergebnis-, Verlaufs- oder Wortprotokoll"),
        "tagesordnung_ris": ("yes", "Per OParl oder als Datei"),
        "oparl": ("yes", "OParl 1.0 und 1.1, für jedes Ratsinformationssystem"),
        "sprecher": ("yes", "Aus Mikrofon, Sitzplan, Rednerliste und Videokonferenz, ohne Stimmprofile"),
        "leichte_sprache": ("yes", "Niederschrift auf Wunsch zusätzlich in Leichter Sprache"),
        "export": ("yes", "Word, PDF und Untertitel; Übergabe an das Ratsinformationssystem"),
        "hosting": ("yes", "Rechenzentren in Deutschland, KI für öffentliche Teile in der EU"),
        "on_premise": ("yes", "Selbstbetrieb im eigenen Rechenzentrum"),
        "eigener_ki_endpunkt": ("yes", "KI-Endpunkt der Kommune anbindbar"),
        "modelle": ("yes", "Offene Sprachmodelle; jede Niederschrift nennt die Modelle"),
        "quellcode": ("open", "AGPL-3.0, der Code erscheint in Kürze"),
        "loeschung": ("yes", "Nach Genehmigung der Niederschrift, mit Löschnachweis"),
        "nichtoeffentlich": ("yes", "Einwohnerfragestunde und Personalsachen werden vor der KI ausgeschnitten"),
        "preise": ("yes", f"Voice Minutes ab {seeds_voice.MINUTES_AB} im Monat, Preisrechner auf der Website"),
        "kunden": ("open", "Pilotphase, Pilotkommunen gesucht"),
    }


def zelle(slug, key):
    return ANBIETER[slug]["cells"].get(key, ("unknown", ""))


# ── Bausteine (wie im RIS-Vergleich) ─────────────────────────────────────────


def _hdr(title, subline="", anchor=""):
    from marketing.management.commands.migrate_pages_to_streamfield import hdr

    return hdr(title=title, subline=subline, anchor_id=anchor)


def _cta(label, url, style="primary"):
    from marketing.management.commands.migrate_pages_to_streamfield import cta

    return cta(label, url, "", style)


def _cell(status, note=""):
    return {"status": status, "note": note}


def _aufzaehlung(namen):
    namen = list(namen)
    if len(namen) <= 1:
        return "".join(namen)
    return ", ".join(namen[:-1]) + " und " + namen[-1]


def hinweis(name):
    return ("disclaimer_box", {
        "icon": "scale", "color": "gray",
        "body": (
            "<p><strong>Hinweis zu diesem Vergleich:</strong> Alle Aussagen über "
            f"{name} beruhen auf öffentlich verfügbaren Informationen, also Websites, Datenblättern und "
            f"Fachpresse, abgerufen am {ABRUF}. Jede Angabe trägt ein Quellenkürzel, die Quellen stehen am Ende "
            "der Seite. Wo wir keine öffentliche Angabe gefunden haben, steht „keine öffentliche Angabe“. Das ist "
            "keine Aussage über das Produkt selbst. mandari Voice ist in der Pilotphase. Alle genannten Marken und "
            "Produktnamen sind Eigentum ihrer jeweiligen Inhaber. Fehler oder neuere Angaben bitte an "
            "<a href=\"mailto:hello@mandari.de\">hello@mandari.de</a>, wir korrigieren umgehend.</p>"
        ),
    })


def _quellen_html(prefixe):
    zeilen = []
    for kuerzel, (titel, url) in QUELLEN.items():
        if any(kuerzel.startswith(p) for p in prefixe):
            domain = url.split("//", 1)[1].split("/", 1)[0].removeprefix("www.")
            zeilen.append(f"<li>[{kuerzel}] <a href=\"{url}\">{titel}</a> ({domain})</li>")
    return "<ul>" + "".join(zeilen) + "</ul>"


def quellen_block(prefixe, *, anchor="quellen"):
    return ("richtext_section", {
        "header": _hdr("Quellen", f"Abgerufen am {ABRUF}. Kundenzahlen und Leistungsmerkmale sind "
                                  "Eigenangaben der Anbieter.", anchor),
        "background": "white",
        "zweispaltig": True,
        "body": _quellen_html(prefixe) + (
            "<p>Die Spalte mandari Voice beschreibt den Funktionsumfang laut <a href=\"/voice/\">Produktseite</a>, "
            f"Stand {STAND}. mandari Voice ist in der Pilotphase.</p>"
        ),
    })


def vergleichstabelle(slug):
    v = ANBIETER[slug]
    voice = _voice()
    gruppen = [{
        "title": titel,
        "rows": [{"label": label, "mandari": _cell(*voice[key]), "competitor": _cell(*zelle(slug, key))}
                 for key, label in rows],
    } for titel, rows in GRUPPEN]
    return ("comparison_table", {
        "header": _hdr("Der Vergleich im Detail",
                       f"{ANZAHL_FUNKTIONEN} Funktionen in {len(GRUPPEN)} Bereichen, Stand {STAND}.", "tabelle"),
        "competitor_label": v["kurzname"],
        "aufklappbar": True,
        "groups": gruppen,
        "footnote": (
            f"<p><sup>1</sup> <strong>„Keine öffentliche Angabe“ (Stand {STAND}):</strong> In den genannten "
            "Quellen war zum Abrufzeitpunkt keine entsprechende Angabe auffindbar. Das ist keine Aussage über den "
            "tatsächlichen Funktionsumfang. Angaben in der Spalte mandari Voice sind Eigenangaben.</p>"
        ),
    })


def marktuebersicht():
    voice = _voice()
    spalten = [{"name": "mandari Voice", "url": ""}] + [
        {"name": v["spalte"], "url": f"/vergleich/{slug}/"} for slug, v in ANBIETER.items()
    ]
    gruppen = []
    for titel, rows in GRUPPEN:
        zeilen = []
        for key, label in rows:
            status, zusatz = voice[key]
            zellen = [_cell(status, zusatz if status == "open" else "")]
            zellen += [_cell(zelle(slug, key)[0]) for slug in ANBIETER]
            zeilen.append({"label": label, "cells": zellen})
        gruppen.append({"title": titel, "rows": zeilen})
    return ("market_matrix", {
        "header": _hdr("Alle Funktionen auf einen Blick",
                       f"{ANZAHL_FUNKTIONEN} Funktionen in {len(GRUPPEN)} Bereichen. Erläuterungen und Belege "
                       "stehen in den Einzelvergleichen, die Spaltenköpfe führen dorthin.", "uebersicht"),
        "columns": spalten,
        "groups": gruppen,
        "footnote": (
            "<p>„Ja“ und „Teilweise“ bei den Anbietern folgen deren öffentlichen Angaben; „k. A.“ heißt: keine "
            "öffentliche Angabe gefunden, nicht „fehlt“.</p>"
        ),
    })


def staerken(slug=None):
    """Funktionen, die mandari Voice bietet und die der Anbieter laut öffentlicher Angabe nicht vollständig nennt."""
    voice = _voice()
    anbieter = [slug] if slug else list(ANBIETER)
    return [(key, label) for _, rows in GRUPPEN for key, label in rows
            if voice[key][0] == "yes" and all(zelle(s, key)[0] != "yes" for s in anbieter)]


def _angabe(slug, key):
    status, zusatz = zelle(slug, key)
    if status == "partial":
        return f"Teilweise: {zusatz}" if zusatz else "Teilweise"
    return "keine öffentliche Angabe"


def _angabe_alle(key):
    teilweise = [ANBIETER[s]["spalte"] for s in ANBIETER if zelle(s, key)[0] == "partial"]
    if not teilweise:
        return "keine öffentliche Angabe"
    return f"Teilweise bei {_aufzaehlung(teilweise)}, sonst keine öffentliche Angabe"


def staerken_block(slug=None, *, anchor="staerken"):
    from marketing import seeds_muster as m

    voice = _voice()
    funktionen = staerken(slug)[:12]
    if not funktionen:
        return []
    if slug:
        name = ANBIETER[slug]["kurzname"]
        sub = (f"Was mandari Voice bietet und wozu wir bei {name} keine oder nur eine eingeschränkte öffentliche "
               f"Angabe gefunden haben. Stand {STAND}.")
        spalte = f"Bei {ANBIETER[slug]['spalte']}"
        zeilen = [m.zeile(label, voice[key][1], zusatz=_angabe(slug, key)) for key, label in funktionen]
        beleg = "Alle Funktionen mit Beleg stehen in der Tabelle darunter."
    else:
        anzahl = len(ANBIETER)
        sub = (f"Was mandari Voice bietet und wozu wir bei keinem der {anzahl} Anbieter eine vollständige "
               f"öffentliche Angabe gefunden haben. Stand {STAND}.")
        spalte = "Bei den anderen Anbietern"
        zeilen = [m.zeile(label, voice[key][1], zusatz=_angabe_alle(key)) for key, label in funktionen]
        beleg = "Erläuterungen und Belege stehen in den Einzelvergleichen."
    return [m.register(
        "Was mandari Voice auszeichnet", [m.gruppe("", *zeilen)],
        spalten=["Funktion", "Bei mandari Voice", spalte], kopfart="ueber", subline=sub, anchor=anchor,
        note=f"<p>„Keine öffentliche Angabe“ heißt: in den genannten Quellen nicht gefunden, nicht „fehlt“. {beleg}</p>",
    )]


# ── Seiten ───────────────────────────────────────────────────────────────────


def anbieterseite(slug):
    """Blockliste einer mandari-voice-vs-X-Seite."""
    from marketing import seeds_muster as m

    v = ANBIETER[slug]
    name = v["kurzname"]
    return [
        ("hero", {
            "badge_text": "", "badge_icon": "", "badge_color": "primary",
            "title": "mandari Voice vs.", "title_highlight": name,
            "subline": f"{ANZAHL_FUNKTIONEN} Funktionen nebeneinander, Stand {STAND}, jede Angabe zu {name} mit Quelle.",
            "ctas": [_cta("Erstgespräch vereinbaren", "/kontakt/?subject=mandari-Voice#termin"),
                     _cta("Alle Voice-Vergleiche", "/vergleich/mandari-voice/", "secondary")],
            "background_color": "primary",
        }),
        hinweis(name),
        *staerken_block(slug),
        m.vergleich(
            f"mandari Voice und {name} im Überblick",
            [("mandari Voice", "mandari, Münster"), (v["spalte"], v["firma"])],
            [
                ("Produkt", ["Übertragung, Live-Untertitel und Niederschrift für Gremiensitzungen, neben jedem "
                             "Ratsinformationssystem.", v["produkt"]]),
                ("Praxis", ["In der Pilotphase, Pilotkommunen gesucht.", v["kunden"]]),
                ("Mehr erfahren", ['<a href="/voice/">mandari Voice ansehen</a>',
                                   f'<a href="{v["website"]}">Website des Anbieters</a>']),
            ],
            subline="Die Eckdaten beider Angebote.",
            anchor="ueberblick",
        ),
        vergleichstabelle(slug),
        quellen_block([v["praefix"]]),
        m.einladung(
            "Probieren Sie es mit Ihren eigenen Sitzungen.",
            "Drei Monate Voice Minutes für Ihre Gremien, danach entscheiden Sie. Im Erstgespräch klären wir, welche "
            "Technik im Saal steht und wann es losgehen kann.",
            "Erstgespräch vereinbaren", "/kontakt/?subject=mandari-Voice#termin",
            link_label="mandari Voice ansehen", link_url="/voice/",
            wege=[("E-Mail", "hello@mandari.de", ""), ("Korrekturen", "umgehend, per E-Mail", ""),
                  ("Alle Voice-Vergleiche", "Übersicht", "/vergleich/mandari-voice/"),
                  ("Ratsinformationssysteme", "RIS-Vergleich", "/vergleich/")],
        ),
    ]


def uebersichtsseite():
    """Blockliste von /vergleich/mandari-voice/."""
    from marketing import seeds_muster as m

    namen = _aufzaehlung(v["spalte"] for v in ANBIETER.values())
    return [
        ("hero", {
            "badge_text": "", "badge_icon": "", "badge_color": "primary",
            "title": "mandari Voice im Vergleich", "title_highlight": "",
            "subline": (f"{ANZAHL_FUNKTIONEN} Funktionen bei mandari Voice, {namen}: Stand {STAND}, jede Angabe "
                        "mit Quelle."),
            "ctas": [_cta("Erstgespräch vereinbaren", "/kontakt/?subject=mandari-Voice#termin"),
                     _cta("Alle Funktionen im Vergleich", "#uebersicht", "secondary")],
            "background_color": "primary",
        }),
        hinweis("die verglichenen Anbieter"),
        *staerken_block(),
        marktuebersicht(),
        m.begriffe(
            "Die Einzelvergleiche",
            [m.begriff(f"mandari Voice vs. {v['spalte']}", v["produkt"], marke=v["firma"],
                       link_label="Zum Einzelvergleich", link_url=f"/vergleich/{slug}/")
             for slug, v in ANBIETER.items()],
            subline="Jede Funktion mit Erläuterung und Quelle, Anbieter für Anbieter.",
            anchor="anbieter",
        ),
        m.randspalte(
            "Wie wir vergleichen",
            (
                f"<p>Wir vergleichen {ANZAHL_FUNKTIONEN} Funktionen in {len(GRUPPEN)} Bereichen: Aufnahme und "
                "Übertragung, Niederschrift, Datenschutz und Betrieb sowie Preise und Praxis. Die Auswahl folgt "
                "dem, was Kommunen bei Aufzeichnung, Livestream und KI-Protokoll fragen, und dem, was die Anbieter "
                "selbst als Leistung nennen.</p>"
                "<p>Grundlage sind ausschließlich öffentliche Quellen: Websites, Datenblätter, Pressemitteilungen "
                f"und Fachpresse, abgerufen am {ABRUF}. Aussagen eines Anbieters über einen anderen zählen nicht. "
                "Wo wir nichts gefunden haben, schreiben wir „keine öffentliche Angabe“. „Teilweise“ heißt: Der "
                "Anbieter nennt einen Teil der Funktion oder sie nur eingeschränkt.</p>"
                "<p>mandari Voice ist in der Pilotphase. Die anderen Anbieter sind seit Längerem am Markt und "
                "nennen Kommunen, Landtage oder den Bundestag als Kunden. Das steht in der Tabelle genauso offen wie "
                "unsere Funktionen.</p>"
            ),
            [
                m.rand_fakten("", ("Stand", STAND), ("Abgerufen", ABRUF),
                              ("Funktionen", f"{ANZAHL_FUNKTIONEN} in {len(GRUPPEN)} Bereichen"),
                              ("Quellen", f"{len(QUELLEN)} öffentliche Belege")),
                m.rand_text("<p>Fehler oder neuere Angaben? Schreiben Sie an "
                            "<a href=\"mailto:hello@mandari.de\">hello@mandari.de</a>, wir korrigieren umgehend.</p>"),
            ],
            anchor="methodik",
        ),
        quellen_block([v["praefix"] for v in ANBIETER.values()]),
        m.einladung(
            "Probieren Sie es mit Ihren eigenen Sitzungen.",
            "Drei Monate Voice Minutes für Ihre Gremien, danach entscheiden Sie. Im Erstgespräch klären wir, welche "
            "Technik im Saal steht und wann es losgehen kann.",
            "Erstgespräch vereinbaren", "/kontakt/?subject=mandari-Voice#termin",
            link_label="mandari Voice ansehen", link_url="/voice/",
            wege=[("E-Mail", "hello@mandari.de", ""), ("Gespräch", "per Video, am Telefon oder in Münster", ""),
                  ("Preise", "Preis berechnen", "/preise/?fuer=verwaltung&voice=minutes#rechner"),
                  ("Ratsinformationssysteme", "RIS-Vergleich", "/vergleich/")],
        ),
    ]
