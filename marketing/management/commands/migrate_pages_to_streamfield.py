"""
Management Command: Migriert alle Marketing- und Legal-Pages auf das StreamField-System.

Übernimmt die Inhalte aus den hardcoded HTML-Templates und übersetzt sie in
strukturierte StreamField-Blöcke, die im Wagtail-Admin pflegbar sind.

Idempotent: kann mehrfach laufen, überschreibt aber bestehende body-Inhalte
nur mit --force.

Usage:
    python manage.py migrate_pages_to_streamfield                  # alle Pages
    python manage.py migrate_pages_to_streamfield --pages preise produkt
    python manage.py migrate_pages_to_streamfield --force          # überschreibt
"""

from __future__ import annotations

from django.core.management.base import BaseCommand
from wagtail.blocks import StreamValue


# ════════════════════════════════════════════════════════════════════════
#  HILFSFUNKTIONEN — wiederverwendbare Block-Strukturen
# ════════════════════════════════════════════════════════════════════════


# Ein Weg zu mandari Work auf allen Seiten (mandariOSS/mandari#1481): Beschriftung und Ziel stehen nur hier.
# Solange die Buchung im Kundenportal nicht freigeschaltet ist, führt der Aufruf zum Kontaktformular (Thema
# „Fraktion“ ist vorgewählt). Sobald sie offen ist: "mandari Work buchen" und
# "https://kunden.mandari.de/kunden/buchen" eintragen, dann /fraktionen/ und /preise/ neu seeden.
WORK_AUFRUF = "mandari Work anfragen"
WORK_AUFRUF_URL = "/kontakt/?subject=mandari-Work#nachricht"
# Ausprobieren: die öffentliche Demo. Eine Testphase gibt es nur nach Absprache (höchstens 14 Tage).
DEMO_URL = "https://demo.mandari.de/"


def cta(label, url, icon="", style="primary"):
    return {"label": label, "url": url, "icon": icon, "style": style}


def trust_item(icon, bold, normal=""):
    return {"icon": icon, "label_bold": bold, "label_normal": normal}


def card(*, color, icon, title, subtitle="", description="", bullets=None,
         cta_label="", cta_url="", cta_icon="", badge="", status_badges=None):
    return {
        "color": color, "icon": icon, "badge": badge,
        "status_badges": status_badges or [],
        "title": title,
        "subtitle": subtitle, "description": description,
        "bullets": bullets or [],
        "cta_label": cta_label, "cta_url": cta_url, "cta_icon": cta_icon,
    }


def sbadge(text, icon="", color="auto"):
    """Status-Badge for use inside a Mandari-Card's status_badges list."""
    return {"text": text, "icon": icon, "color": color}


def bullet(text, icon="check"):
    return {"icon": icon, "text": text}


def hdr(*, badge_text="", badge_icon="", badge_color="primary",
        title, subline="", align="left", anchor_id=""):
    return {
        "badge_text": badge_text, "badge_icon": badge_icon,
        "badge_color": badge_color, "title": title, "subline": subline,
        "align": align, "anchor_id": anchor_id,
    }


def step(number, color, icon, title, description, duration="", meta_text=""):
    return {
        "number": number, "color": color, "icon": icon, "title": title,
        "description": description, "duration": duration, "meta_text": meta_text,
    }


def stat(value, label, color="primary"):
    return {"value": value, "label": label, "color": color}


def cell(status="yes", note=""):
    """Zelle der Feature-Matrix: yes | partial | planned | no | info."""
    return {"status": status, "note": note}


def frow(label, *cells, description=""):
    return {"label": label, "description": description, "cells": list(cells)}


def fgroup(title, *rows):
    return {"title": title, "rows": list(rows)}


def srow(title, *, text, label="", status="", link_label="", link_url="", anchor_id=""):
    """Zeile im Block split_rows: Titel links (Etikett, Status), Text und ein Textlink rechts."""
    return {
        "title": title, "label": label, "status": status, "text": text,
        "link_label": link_label, "link_url": link_url, "anchor_id": anchor_id,
    }


# ════════════════════════════════════════════════════════════════════════
#  VERGLEICHSSEITEN — mandari vs. etablierte RIS-Anbieter
#
#  Daten, Quellen und Aufbau stehen in marketing/seeds_vergleich.py (Funktionsanalyse
#  vom 2. Oktober 2026, § 6 UWG: objektiv, nachprüfbar, jede Angabe mit Quelle).
# ════════════════════════════════════════════════════════════════════════


# ════════════════════════════════════════════════════════════════════════
#  PAGE-DEFINITIONEN — pro Slug eine Liste von (block_type, value)-Tupeln
# ════════════════════════════════════════════════════════════════════════


def get_marketing_definitions() -> dict:
    """Marketing-Pages (MarketingPage Model) → body StreamField."""
    from marketing import seeds_vergleich  # Vergleichsseiten und Lücken auf /roadmap/
    from marketing import seeds_muster as m  # Abschnittsmuster (Musterkatalog)
    from marketing import seeds_ris  # Sachseite /ratsinformationssystem/
    from marketing import seeds_buergerinformationssystem, seeds_oparl, seeds_sitzungsmanagement  # Sachseiten (#939)
    from marketing import preisrechner, seeds_voice  # Preisrechner, Produktseite /voice/ und Preise von Voice
    from marketing import seeds_vergleich_voice  # /vergleich/mandari-voice/ und Einzelvergleiche von Voice
    from marketing.seeds_unternehmen import get_company_page_definitions

    return {
        # ════════════════════════════════════════════════════════════
        # /transparenz/ — Quartals-Bericht
        # ════════════════════════════════════════════════════════════
        "transparenz": [
            ("hero", {
                "badge_text": "", "badge_icon": "", "badge_color": "primary",
                "title": "Transparenzbericht", "title_highlight": "2026",
                "subline": "Behördenanfragen, Sicherheitsvorfälle und die Reichweite des Bürgerportals: Was Sie über unseren Betrieb wissen sollten, legen wir offen.",
                "subline_secondary": "Berichtszeitraum 1. Januar bis 31. Dezember 2026. Veröffentlicht am 26. April 2026, zuletzt aktualisiert am 18. November 2026, nächste Aktualisierung im Januar 2027.",
                "ctas": [], "background_color": "primary",
            }),
            # Muster 6a: die eine Aussage der Seite, direkt unter dem Kopf
            m.zusage(
                "Bis zum 18. November 2026 wurden wir nicht verpflichtet, Auskünfte unter Geheimhaltung zu erteilen.",
                grundlage="Warrant Canary: keine Geheimhalteanordnung, etwa nach § 95 GWB oder § 100b StPO.",
                bedingungen_titel="So lesen Sie diese Erklärung",
                bedingungen=["Wir erneuern sie vierteljährlich, die nächste Fassung folgt im Januar 2027.",
                             "Verschwindet sie oder veraltet sie, interpretieren Sie das entsprechend."],
                anchor="warrant-canary",
            ),
            # Muster 9b: zwei Nullen mit einer Tabelle statt sieben gleicher Kacheln
            m.nullen(
                "Anfragen und Vorfälle 2026",
                [("Behördenanfragen", "0"), ("Sicherheitsvorfälle", "0")],
                [
                    ("Behördenanfragen", [
                        ("Strafverfolgung", "Auskunftsersuchen und Beschlagnahmen von Polizei und Staatsanwaltschaft", "0"),
                        ("Geheimdienste", "Anfragen von Nachrichtendiensten", "0"),
                        ("Zivilrechtlich", "Auskunfts- und Herausgabeverlangen Dritter", "0"),
                        ("Datenherausgaben", "tatsächlich herausgegebene Datensätze", "0"),
                    ]),
                    ("Sicherheitsvorfälle", [
                        ("Datenschutzvorfälle", "Verletzungen des Schutzes personenbezogener Daten", "0"),
                        ("DSGVO-Meldungen", "Meldungen an die Aufsichtsbehörde nach Art. 33 DSGVO", "0"),
                        ("Gemeldete CVEs", "veröffentlichte Schwachstellen mit CVE-Kennung", "0"),
                    ]),
                ],
                text="Stand 18. November 2026, Berichtszeitraum seit 1. Januar 2026. Wir aktualisieren vierteljährlich; "
                     "jede Zahl über null erläutern wir an dieser Stelle.",
                spalten=("Art", "Was dazu zählt", "2026"), anchor="anfragen",
            ),
            # Muster 9a. Die Zahlen setzt der Filter „kennzahlen“ beim Rendern ein (marketing/kennzahlen.py), dieselben
            # wie auf /presse/ und /buergerinformationssystem/.
            m.zahlensatz(
                "Reichweite des Bürgerportals",
                "Das Bürgerportal macht <b>[vorgaenge]</b> Vorgänge und Vorlagen und <b>[sitzungen]</b> Sitzungen aus "
                "<b>[kommunen]</b> Kommunen und Körperschaften frei durchsuchbar.",
                rand="<p><strong>So zählen wir:</strong> den Bestand im Bürgerportal, Stand [kennzahlen-stand], nicht "
                     "Besuche. Ohne Tracking und ohne individuelle Profile.</p>"
                     "<p><a href=\"/quellen/\">Quellennachweise</a></p>",
                anchor="reichweite",
            ),
            m.einladung(
                "Fehlt Ihnen eine Zahl?",
                "Sagen Sie uns, welche Angabe Sie hier sehen möchten. Wir nehmen sie auf.",
                "Vorschlag einreichen", "/kontakt/?subject=Transparenz",
                wege=[("E-Mail", "hello@mandari.de", ""), ("Für die IT", "Trust Center", "/trust/"),
                      ("Sicherheit", "Sicherheitslücke melden", "/sicherheit/disclosure/"),
                      ("Was neu ist", "Releases", "/releases/")],
            ),
        ],

        # ════════════════════════════════════════════════════════════
        # /preise/ — Insight + Work + Session + Voice (Preise von Voice in marketing/seeds_voice.py)
        # ════════════════════════════════════════════════════════════
        "preise": [
            ("hero", {
                "badge_text": "", "badge_icon": "", "badge_color": "primary",
                "title": "Faire Preise für", "title_highlight": "faire Demokratie.",
                "subline": "Das Bürgerportal ist kostenlos, mandari Work hat feste Preise nach Größe der Fraktion, "
                            "mandari Session und mandari Voice haben feste Preise nach Einwohnerzahl. Ohne "
                            "versteckte Kosten, ohne Anbieterbindung.",
                "subline_secondary": "",
                "ctas": [cta("Preis berechnen", f"#{preisrechner.ANKER}", "", "primary"),
                         cta("Erstgespräch vereinbaren", "/kontakt/#termin", "calendar", "secondary")],
                "background_color": "primary",
            }),
            # Muster 3: alle Produkte in einer Liste (Reihenfolge wie überall), je Zeile Zielgruppe und Preis;
            # kurz vor dem Rechner, damit die Seite nie zweimal dasselbe Muster hintereinander zeigt
            m.register(
                "Alle Produkte auf einen Blick",
                [m.gruppe(
                    "",
                    m.zeile("mandari Session", "Der Sitzungsdienst Ihrer Verwaltung in einem System, von der "
                            "Tagesordnung bis zur Niederschrift. Bürgerportal und Übernahme aus dem bisherigen "
                            "System inklusive.", url="/kommunen/", ort="für Verwaltungen",
                            stand=f"ab {seeds_voice.euro(preisrechner.SESSION['XS'][0])} im Monat", status="zahl"),
                    m.zeile("mandari Work", "Sitzungen im Team vorbereiten, Anträge führen, im ganzen Bestand "
                            "recherchieren. Unbegrenzt viele Mitglieder, 25 Gäste inklusive.", url="/fraktionen/",
                            ort="für Fraktionen und Gruppen",
                            stand=preisrechner.work_ab(), status="zahl"),
                    m.zeile("mandari Insight", "Ratsinformationen durchsuchen und verstehen: ohne Anmeldung, ohne "
                            "Tracking, ohne Limit.", url="/produkte/#insight", ort="für Bürger:innen",
                            stand="kostenlos", status="zahl"),
                    seeds_voice.uebersicht_zeile(),
                )],
                spalten=["Produkt", "Was es leistet", "Preis inkl. MwSt."],
                subline="Jedes Produkt einzeln buchbar. Wer mandari Session und mandari Voice zusammen nutzt, "
                        f"zahlt für die laufenden Kosten von Voice {seeds_voice.NACHLASS_SESSION} weniger.",
                anchor="produkte",
            ),
            # Preisrechner: wer nutzt mandari, Einwohnerzahl, Produkte → Preis im Monat, im Jahr und einmalig
            # (marketing/preisrechner.py). Ersetzt die vier Preiskarten (Sven 25.11.2026: „alles andere als einfach“).
            ("preisrechner", {
                "header": m.kopf("Was kostet mandari für Sie?",
                                 "Drei Angaben, dann steht Ihr Preis da. Alle Preise inklusive 19 % MwSt.",
                                 preisrechner.ANKER),
                "note": "<p>Monatspreise bei Jahresvertrag, der Jahrespreis entspricht zehn Monatspreisen. "
                        "Landkreise zählen eine Klasse unter ihrer Einwohnerzahl, ab 500.000 Einwohner:innen erstellen "
                        "wir ein Angebot. Immer dabei: unbegrenzt viele Nutzer:innen, Betrieb in Deutschland, "
                        f"Sicherung, Updates und Support; bei mandari Voice alle Gremiensitzungen ({seeds_voice.GREMIEN}).</p>",
            }),
            # Muster 3 als Preisliste
            m.register(
                "Zusatzleistungen",
                [
                    m.gruppe("mandari Work",
                             m.zeile("Eigene Domain", "Ihr Arbeitsportal unter eigener Adresse, z. B. mandari.fraktion.de, "
                                     "die Einrichtung übernehmen wir.", ort="monatlich kündbar",
                                     stand=f"{seeds_voice.euro(preisrechner.WORK_DOMAIN)} im Monat", status="zahl"),
                             m.zeile("Schulung digital", "Online-Schulung für Ihre Fraktion, Termin nach Absprache.",
                                     stand="ab 250 €", status="zahl"),
                             m.zeile("Schulung vor Ort", "Präsenz-Schulung bei Ihnen, inklusive Vor- und Nachbereitung.",
                                     stand="ab 500 €", status="zahl"),
                             m.zeile("Einrichtungsassistent", "Wir richten mandari Work komplett für Sie ein: Struktur, "
                                     "Mitglieder, Vorlagen.", stand="ab 99 €", status="zahl")),
                    seeds_voice.zusatz_gruppe(),
                ],
                spalten=["Leistung", "Was enthalten ist", "Preis inkl. MwSt."],
                subline="Was zu mandari Work und mandari Voice dazukommen kann. Alle Preise inklusive 19 % MwSt.",
                anchor="addons",
            ),
            ("feature_matrix", {
                "header": hdr(title="Wer macht was?", align="center",
                              subline="Drei Wege, mandari zu betreiben. Die Software ist in allen Fällen dieselbe und steht unter AGPL-3.0, der Unterschied liegt in Verantwortung und Aufwand.",
                              anchor_id="betriebsmodelle"),
                "columns": ["Selbstbetrieb", "Betrieb durch mandari", "Selbstbetrieb mit Betreuungsvertrag"],
                "show_legend": False,
                "groups": [
                    fgroup("Verantwortung",
                        frow("Server, Betriebssystem, Netzwerk", cell("info", "Kommune"), cell("info", "mandari, Rechenzentrum in Deutschland"), cell("info", "Kommune oder ihr Rechenzentrum")),
                        frow("Installation und Updates", cell("info", "Kommune"), cell("info", "mandari, automatisch"), cell("info", "Kommune, von mandari begleitet")),
                        frow("Sicherungen", cell("info", "Kommune"), cell("info", "mandari, täglich, 30 Tage"), cell("info", "Kommune")),
                        frow("Monitoring und Störungsbehebung", cell("info", "Kommune"), cell("info", "mandari, Statusseite öffentlich"), cell("info", "Kommune, Unterstützung laut Vertrag")),
                        frow("Sicherheitsupdates", cell("info", "Kommune, Hinweise über GitHub"), cell("info", "mandari"), cell("info", "Kommune, Advisories von mandari")),
                        frow("Datenschutzrolle", cell("info", "Kommune ist allein verantwortlich"), cell("info", "mandari ist Auftragsverarbeiter mit AVV"), cell("info", "Kommune ist allein verantwortlich")),
                        frow("Daten", cell("info", "bleiben vollständig bei der Kommune"), cell("info", "Betrieb in Deutschland, Sicherungen in der EU, Export jederzeit"), cell("info", "bleiben vollständig bei der Kommune")),
                    ),
                    fgroup("Leistung und Kosten",
                        frow("Support", cell("info", "Community über GitHub"), cell("info", "inklusive"), cell("info", "Betreuungsvertrag mit Reaktionszeiten")),
                        frow("Kosten", cell("info", "0 € Software, eigene Infrastruktur"), cell("info", "Monatspreis, Einrichtung einmalig"), cell("info", "Jahresvertrag nach Einwohnerzahl, Installation einmalig")),
                        frow("Für wen", cell("info", "IT-affine Kommunen, Rechenzentren, Community"), cell("info", "Kommunen ohne eigenen Betrieb, Fraktionen"), cell("info", "Kommunen mit Vorgaben zum Selbstbetrieb")),
                    ),
                ],
                "footnote": "<p>Betriebsdokumentation für den Selbstbetrieb: <a href=\"https://docs.mandari.de/betrieb/\">docs.mandari.de/betrieb</a>. Unterlagen für Beschaffung und Prüfung: <a href=\"/vergabe/\">Vergabe und Unterlagen</a>.</p>",
            }),
            # Muster 5b: wofür der Beitrag steht (Geschäftsmodell nach den Grundsatzentscheidungen, #1481)
            m.begriffe(
                "Wofür Ihr Beitrag sorgt",
                [
                    m.begriff("Unabhängig, und so bleibt es",
                              "mandari finanziert sich aus Betrieb, Betreuung und Einführung. Über Lizenz, Datenschutz "
                              "und Kurs entscheidet niemand von außen."),
                    m.begriff("Verlässlicher Betrieb",
                              "Ihr Beitrag trägt, was Software verlässlich macht: Sicherheitsprüfungen, Barrierefreiheit, "
                              "Sicherungen und einen Support, der antwortet."),
                    m.begriff("Nachlass für Bildung und Gemeinwohl",
                              "Schulen, Hochschulen, Forschung und gemeinnützige Initiativen erhalten vergünstigte "
                              "Konditionen auf Anfrage. Für Fraktionen und Parteien gelten die öffentlichen Preise, für "
                              "alle gleich."),
                ],
                subline="Der Code ist frei. Bezahlt wird, was Software verlässlich macht.",
                anchor="kalkulation",
            ),
            ("accordion_faq", {
                "header": hdr(title="Was Sie sonst noch wissen sollten",
                              subline="Steht Ihre Frage nicht dabei? Schreiben Sie uns."),
                "anchor_id": "faq", "background": "gray",
                "rand": [
                    m.rand_fakten("Direkt fragen", ("E-Mail", "hello@mandari.de"),
                                  ("Antwort", "in der Regel innerhalb eines Werktags")),
                    m.rand_links("Zum Nachlesen", ("AGB", "/agb/"), ("Kündigung und Widerruf", "/kuendigung/")),
                ],
                "items": [
                    {"question": "Warum ist das Bürgerportal kostenlos?",
                     "answer": "<p>Der Zugang zu kommunalpolitischen Informationen gehört allen. Das Bürgerportal finanziert sich über mandari Work und mandari Session, so bleibt es für Bürger:innen dauerhaft kostenlos.</p>"},
                    {"question": "Wie viele Personen können mit mandari Work arbeiten?",
                     "answer": "<p><strong>Alle Mitglieder Ihrer Organisation, ohne Obergrenze.</strong> Mitarbeitende und sachkundige Bürger:innen sind ohne Aufpreis dabei. Ab Version 1.0 richtet sich der Preis nach der Zahl der gewählten Mandatsträger:innen Ihrer Fraktion: bis 9, 10 bis 24 oder ab 25. Bis dahin zahlt jede Fraktion den Beta-Preis.</p><p>Dazu kommen <strong>25 Gäste inklusive</strong>. Gäste sind Personen außerhalb Ihrer Organisation, etwa aus einer Koalitionsfraktion oder Fachleute für ein Thema. Sie sehen nur, was Sie für sie freigeben. Brauchen Sie mehr, sprechen Sie uns an.</p>"},
                    {"question": "Können wir mandari Work vorab ausprobieren?",
                     "answer": "<p>Ja. In der <a href=\"https://demo.mandari.de/\">Demo</a> arbeiten Sie sofort mit den Daten einer erfundenen Stadt, mit einem Klick und ohne Registrierung. Möchten Sie mandari Work mit Ihrer eigenen Fraktion kennenlernen, vereinbaren wir auf Wunsch eine Testphase von bis zu 14 Tagen.</p>"},
                    {"question": "Sind die Preise inkl. MwSt.?",
                     "answer": "<p>Ja, alle hier genannten Preise verstehen sich inkl. 19 % deutscher Mehrwertsteuer. Für Angebotsvergleiche in Vergabeverfahren weisen wir den Nettopreis zusätzlich aus, zum Beispiel 49,90 € brutto entsprechen 41,93 € netto.</p>"},
                    {"question": "Wie verdient mandari Geld?",
                     "answer": "<p>Mit dem Betrieb in unseren Rechenzentren, mit Betreuungsverträgen für Kommunen, die mandari selbst betreiben, und mit Einführung und Schulung. Der Code bleibt in jedem Fall frei.</p>"},
                    {"question": "Was kostet mandari, wenn wir es selbst betreiben?",
                     "answer": "<p>Die Software kostet nichts, sie steht unter AGPL-3.0. Den Code finden Sie auf GitHub, die Anleitung für den Betrieb mit Docker Compose in der Dokumentation. Für Verwaltungen, die verbindliche Reaktionszeiten, begleitete Updates und Sicherheitshinweise brauchen, bieten wir Betreuungsverträge mit jährlicher Laufzeit an; die Konditionen richten sich nach der Einwohnerzahl.</p>"},
                    {"question": "Gibt es Nachlass für Schulen, Hochschulen oder gemeinnützige Initiativen?",
                     "answer": "<p>Ja. Schulen, Hochschulen, Forschung und gemeinnützige Initiativen erhalten vergünstigte Konditionen, bis hin zur kostenfreien Nutzung für die Lehre. Für Fraktionen und Parteien gelten die öffentlichen Preise, für alle gleich. Schicken Sie uns kurz Ihr Anliegen mit Nachweis.</p>"},
                    {"question": "Was passiert mit meinen Daten bei Kündigung?",
                     "answer": "<p>Sie bekommen vor der Kündigung einen vollständigen Export Ihrer Daten als JSON oder CSV, wahlweise auch im OParl-Format.</p><p>Nach Vertragsende halten wir die Daten 30 Tage als Sicherung vor, danach werden sie unwiderruflich gelöscht. Auf Wunsch sofort.</p>"},
                    {"question": "Was kostet mandari Session und wann ist es verfügbar?",
                     "answer": "<p>mandari Session richtet sich an Verwaltungen und wird je Kommune kalkuliert. Der Pilotbetrieb mit ersten Kommunen beginnt 2027; Pilotkommunen erhalten Sonderkonditionen. Sprechen Sie uns früh an.</p>"},
                ],
            }),
            m.einladung(
                "Probieren Sie es aus.",
                "In der Demo arbeiten Sie mit mandari Work und mandari Session in einer erfundenen Stadt: ein Klick, "
                "keine Registrierung. Eine Testphase mit Ihrer eigenen Fraktion vereinbaren wir auf Wunsch.",
                "Demo öffnen", DEMO_URL,
                link_label=WORK_AUFRUF, link_url=WORK_AUFRUF_URL,
                wege=[("E-Mail", "hello@mandari.de", ""), ("Gespräch", "per Video, am Telefon oder in Münster", ""),
                      ("Selbst betreiben", "Quellcode auf GitHub", "https://github.com/mandariOSS/mandari"),
                      ("Für Vergabestellen", "Unterlagen für die Vergabeakte", "/vergabe/")],
            ),
        ],

        # ════════════════════════════════════════════════════════════
        # /produkte/ — Plattform-Übersicht (ersetzt mit /fraktionen/
        # das frühere /produkt/; Text aus mandari.dev/produkte, gekürzt)
        # ════════════════════════════════════════════════════════════
        "produkte": [
            ("hero", {
                "title": "Eine Plattform, die mit Ihrer Verwaltung wächst.",
                "subline": "Wir starten im Herzen der kommunalen Demokratie: im Rat. Von dort wächst mandari Werkzeug für Werkzeug – auf einem gemeinsamen, offenen Fundament.",
                "ctas": [cta("Erstgespräch vereinbaren", "/kontakt/#termin"),
                         cta("Preise ansehen", "/preise/", style="outline")],
            }),
            # Muster 7: echte Bildschirme, angeschnitten, im Wechsel rechts und links
            m.produktbilder(
                "Heute im Einsatz",
                [
                    m.produktbild("session", "mandari Session",
                                  "Sitzungsdienst ohne Medienbrüche. Das Ratsinformationssystem führt Ihren Sitzungsdienst "
                                  "von der Tagesordnung bis zur freigegebenen Niederschrift – als Dienst aus deutschen "
                                  "Rechenzentren oder im eigenen Haus.",
                                  fakten=[("Für", "Verwaltungen"), ("Stand", "Pilotphase")],
                                  link_label="mandari Session ansehen", link_url="/kommunen/", anchor="session"),
                    m.produktbild("work", "mandari Work",
                                  "Politik machen statt PDFs sortieren. Sitzungen im Team vorbereiten, Anträge mit Fristen "
                                  "und Freigaben führen, Positionen abstimmen – in einem Werkzeug, das die Ratsdaten "
                                  "schon kennt.",
                                  fakten=[("Für", "Fraktionen und Mandatsträger:innen"), ("Stand", "Offene Beta")],
                                  link_label="mandari Work ansehen", link_url="/fraktionen/", anchor="work"),
                    m.produktbild("insight", "mandari Insight",
                                  "Kommunalpolitik, die man findet und versteht. Sitzungen, Vorlagen und Beschlüsse einer "
                                  "Kommune an einem Ort – im Volltext durchsuchbar, auf der Karte verortet, ohne Anmeldung "
                                  "und kostenlos.",
                                  fakten=[("Für", "Bürger:innen"), ("Stand", "Im Einsatz")],
                                  link_label="Bürgerportal öffnen", link_url="/insight/", anchor="insight"),
                    # Bildschirm folgt (baender.PRODUKTE["voice"]); bis dahin stehen die Eckdaten in der Kennfläche
                    m.produktbild("voice", "mandari Voice",
                                  "Nach der Sitzung liegt der Entwurf bereit: mandari Voice macht aus der Aufnahme eine "
                                  "Niederschrift mit Namen und überträgt die Sitzung auf Wunsch live mit Untertiteln.",
                                  fakten=[("Für", "Verwaltungen und ihre Gremien"), ("Stand", "Pilotphase"),
                                          ("Bausteine", "Minutes, Stream, Live, Connect, Bridge"),
                                          ("Läuft", "neben jedem Ratsinformationssystem oder ganz ohne")],
                                  link_label="mandari Voice ansehen", link_url="/voice/", anchor="voice"),
                ],
                subline="Session für die Verwaltung, Work für die Fraktionen, Insight für die Öffentlichkeit und Voice "
                        "für die Sitzung selbst. Einzeln stark, zusammen ein System.",
                anchor="heute",
                # Weitere Werkzeuge kündigen wir nicht auf den Produktseiten an; was geplant ist, steht in der Roadmap.
                # Textlinks zu den Sachseiten (#939)
                note="<p>Mehr zum <a href=\"/sitzungsmanagement/\">Sitzungsmanagement mit mandari Session</a> "
                     "und zum <a href=\"/buergerinformationssystem/\">Bürgerinformationssystem mandari Insight</a>. "
                     "Was wir als Nächstes bauen, steht mit Zeitraum und Verbindlichkeit in der "
                     "<a href=\"/roadmap/\">Roadmap</a>.</p>",
            ),
            # Muster 5b: Plattform-Eigenschaften als Begriffe
            m.begriffe(
                "Ein Fundament für alles",
                [
                    m.begriff("Ein Datenbestand",
                              "Sitzungen, Vorlagen, Beschlüsse und Dokumente liegen einmal vor. Session, Work und "
                              "Insight arbeiten auf demselben Stand – ohne Export, ohne Abgleich. mandari Voice läuft "
                              "eigenständig und holt sich, was es braucht, über OParl."),
                    m.begriff("Offene Standards",
                              "Öffentliche Ratsdaten stehen über OParl 1.1 bereit; Beschlüsse, Berichte und Sitzungsgeld "
                              "exportieren Sie als CSV und JSON.",
                              link_label="Zur Schnittstelle", link_url="https://docs.mandari.de/insight/oparl-api/"),
                    m.begriff("Sicherheit, die man prüfen kann",
                              "Betrieb in ISO-27001-zertifizierten Rechenzentren in Deutschland, offener Code, Stückliste "
                              "je Release und geregelte Meldewege für Schwachstellen.",
                              link_label="Trust Center", link_url="/trust/"),
                    m.begriff("Ihr Betrieb, Ihre Wahl",
                              "Als Dienst von uns betrieben – oder per Docker Compose im eigenen Rechenzentrum, mit "
                              "Betreuungsvertrag.",
                              link_label="Betriebsmodelle vergleichen", link_url="/preise/#betriebsmodelle"),
                ],
                subline="Was heute für die Ratsarbeit gilt, gilt für jedes künftige Produkt.",
                anchor="fundament",
            ),
            ("feature_matrix", {
                "header": hdr(title="Welches Modul kann was?", anchor_id="funktionen",
                              subline="Alle Funktionen von Session, Work und Insight, Stand Januar 2027 (mandari 0.16). Geplantes steht mit Zeitraum aus der Roadmap dabei, offene Punkte als „in Prüfung“."),
                "columns": ["Insight (Bürgerportal)", "Work (Fraktionen)", "Session (Verwaltung)"],
                "show_legend": True,
                # eingeklappt: die Seite bleibt kurz, Vergabe- und Themenseiten verweisen weiter auf #funktionen
                "aufklappbar": True,
                "groups": [
                    fgroup("Sitzungsdienst",
                        frow("Sitzungsplanung und Tagesordnung", cell("yes", "Anzeige"), cell("partial", "Vorbereitung und Notizen"), cell("yes")),
                        frow("Einladungen digital und als Druck", cell("no"), cell("partial", "Fraktionssitzungen"), cell("yes")),
                        frow("Sitzungsmappe als Gesamt-PDF", cell("no"), cell("no"), cell("yes", "mit Inhaltsverzeichnis und Lesezeichen")),
                        frow("Personalisiertes Wasserzeichen", cell("no"), cell("no"), cell("review")),
                        frow("Protokoll mit Genehmigungsworkflow", cell("no"), cell("yes", "Fraktionssitzungen"), cell("yes")),
                        frow("Anwesenheit und Rückmeldungen", cell("no"), cell("yes"), cell("yes")),
                        frow("Abstimmungsergebnisse, auch namentlich", cell("yes", "Anzeige"), cell("yes", "interne Abstimmungen"), cell("yes")),
                        frow("Umlaufbeschlüsse", cell("no"), cell("no"), cell("partial", "Rücklauf erfassen; Stimmabgabe online in Prüfung")),
                        frow("Beschlusskontrolle und Umsetzungsstand", cell("yes", "Beschlüsse verfolgen, Abo"), cell("yes", "Beschlüsse der Kommune"), cell("yes", "Beschlussregister")),
                        frow("Fristen-Erinnerungen (Ladung, Vorlagen, Wiedervorlage)", cell("no"), cell("no"), cell("yes")),
                        frow("Raum- und Ressourcenplanung", cell("no"), cell("no"), cell("planned", "2027")),
                        frow("Bekanntmachung und Amtsblatt", cell("no"), cell("no"), cell("review")),
                        frow("Sitzungsgeld und Aufwandsentschädigung", cell("no"), cell("no"), cell("yes", "nach Regeln der Hauptsatzung, Vier-Augen-Prinzip, SEPA oder SAP S/4HANA")),
                        frow("Mitteilung an das Finanzamt (Mitteilungsverordnung)", cell("no"), cell("no"), cell("review")),
                        frow("Endgeräte der Ratsmitglieder verwalten", cell("no"), cell("no"), cell("yes", "Bestand und Zuschüsse")),
                    ),
                    fgroup("Sitzung live",
                        frow("Hybride Sitzungen mit Live-Cockpit", cell("no"), cell("no"), cell("yes", "Teilnahmeart, Beschlussfähigkeit, Störungen")),
                        frow("Stimmabgabe am eigenen Gerät", cell("no"), cell("no"), cell("planned", "2027")),
                        frow("Rednerliste und Saalanzeige", cell("no"), cell("no"), cell("planned", "2027")),
                        frow("Livestream mit Sprungmarken je Tagesordnungspunkt", cell("planned", "2027"), cell("no"), cell("partial", "Stream-Adresse je Sitzung; Sprungmarken 2027")),
                        frow("Konferenz- und Abstimmungsanlagen im Saal", cell("no"), cell("no"), cell("review")),
                        frow("KI-Entwurf der Niederschrift", cell("no"), cell("review", "Fraktionssitzungen in Prüfung"), cell("planned", "2027")),
                    ),
                    fgroup("Vorlagen und Anträge",
                        frow("Vorlagen und Drucksachen mit Beratungsfolge", cell("yes", "Anzeige"), cell("yes", "Anzeige und Kommentare"), cell("yes")),
                        frow("Mitzeichnung mit Vier-Augen-Prinzip und Vertretung", cell("no"), cell("no"), cell("yes")),
                        frow("Parallele Stationen und Eskalation", cell("no"), cell("no"), cell("planned", "2027")),
                        frow("Freigabe unterwegs in mobiler Ansicht", cell("no"), cell("no"), cell("yes", "Smartphone und Tablet")),
                        frow("Fassungen mit Vergleich", cell("no"), cell("yes", "Versionshistorie"), cell("yes")),
                        frow("Vorlagentext auf der Hausvorlage", cell("no"), cell("no"), cell("yes", "mit Briefkopf und Pflichtabschnitten")),
                        frow("Import aus Word", cell("no"), cell("yes", "Word und PDF"), cell("yes", "in den Vorlageneditor")),
                        frow("Eigene Word-Vorlagen für Einladung, Niederschrift und Beschlussauszug", cell("no"), cell("no"), cell("yes")),
                        frow("Elektronische Signatur", cell("no"), cell("no"), cell("planned", "2027")),
                        frow("Anträge schreiben mit Versionen und Vorlagen", cell("no"), cell("yes"), cell("partial", "Antragseingang")),
                        frow("Digitale Einreichung Fraktion an Verwaltung", cell("no"), cell("yes"), cell("yes", "mit Federführung, Frist und Antwort")),
                        frow("Gemeinsames Schreiben in Echtzeit", cell("no"), cell("yes"), cell("planned", "nach 1.0")),
                        frow("KI-Schreibhilfe", cell("no"), cell("yes", "Antragsassistent"), cell("review")),
                    ),
                    fgroup("Für Ratsmitglieder",
                        frow("Alle Unterlagen, auch nichtöffentliche, im eigenen Bereich", cell("no"), cell("partial", "Unterlagen der Fraktion"), cell("planned", "2027; heute mit der Ladung per E-Mail")),
                        frow("Notizen an Tagesordnungspunkten und Vorlagen", cell("no"), cell("yes", "privat oder geteilt"), cell("no")),
                        frow("Dokumente mit anderen Organisationen teilen", cell("no"), cell("yes", "Personen, Koalitionen, Partei"), cell("no")),
                        frow("Kalender-Abgleich in beide Richtungen (CalDAV)", cell("no"), cell("yes"), cell("no")),
                        frow("App mit Unterlagen offline", cell("planned", "Bürger-App 2027"), cell("partial", "installierbare Web-App; offline 2027"), cell("planned", "2027")),
                    ),
                    fgroup("Öffentlichkeit und Daten",
                        frow("Bürgerportal ohne Anmeldung", cell("yes"), cell("no"), cell("yes", "Veröffentlichung per Schalter")),
                        frow("Volltextsuche inklusive Texterkennung", cell("yes"), cell("yes"), cell("yes")),
                        frow("Schwärzung für die Veröffentlichung", cell("planned", "2027"), cell("no"), cell("planned", "2027")),
                        frow("Einbindung in die Website der Kommune", cell("partial", "Kalender-Feed, OParl; Bausteine in Prüfung"), cell("no"), cell("info", "über das Bürgerportal")),
                        frow("OParl-1.1-Schnittstelle", cell("yes", "Aggregations-API; Änderungsfeed in der Installation einschaltbar"), cell("no"), cell("yes", "je Kommune")),
                        frow("Datenkatalog nach DCAT-AP.de", cell("partial", "Katalog vorhanden, in der Installation einschaltbar; Anbindung an Datenportale folgt"), cell("no"), cell("partial", "je Kommune, in der Installation einschaltbar; Anbindung an Datenportale folgt")),
                        frow("Öffentliche Fraktions-API für die eigene Webseite", cell("no"), cell("yes"), cell("no")),
                        frow("Ratsfragen an Mandatsträger:innen", cell("info", "pausiert bis zum Neuaufbau"), cell("no"), cell("no")),
                        frow("Einwohnerfragestunde und Eingaben", cell("partial", "nächste Fragestunden; Eingaben 2027"), cell("no"), cell("planned", "2027")),
                        frow("KI-Zusammenfassungen", cell("partial", "für ausgewählte Quellen"), cell("yes", "Recherche"), cell("planned", "Sitzungsassistent")),
                        frow("Vorlagen in einfacher Sprache", cell("yes", "KI-Kurzfassung, als KI-erstellt gekennzeichnet"), cell("no"), cell("no")),
                    ),
                    fgroup("Betrieb und Sicherheit",
                        frow("Rollen und Rechte", cell("no", "ohne Anmeldung"), cell("yes", "über 50 Berechtigungen"), cell("yes", "64 Einzelrechte, auch je Amt oder Gremium")),
                        frow("Vertrauliches nur für benannte Personen und Gremien", cell("no"), cell("no"), cell("yes")),
                        frow("Mandantentrennung, Verschlüsselung je Mandant", cell("no"), cell("yes"), cell("yes")),
                        frow("Ende-zu-Ende-Verschlüsselung von Kommentaren und Diskussion", cell("no"), cell("yes", "je Organisation einschaltbar"), cell("no")),
                        frow("Zwei-Faktor-Authentifizierung", cell("no"), cell("yes"), cell("yes")),
                        frow("Revisionssicheres Audit-Log", cell("no"), cell("partial", "Änderungshistorie"), cell("yes", "inklusive Lesezugriffe")),
                        frow("Single Sign-on (SAML, OpenID Connect)", cell("no"), cell("planned", "2027"), cell("yes", "je Mandant, Rollen aus Gruppen")),
                        frow("Übergabe an DMS und E-Akte", cell("no"), cell("no"), cell("yes", "CMIS, xdomea, WebDAV")),
                        frow("Aufbewahrungsfristen und Löschlauf", cell("no"), cell("info", "Löschung bei Vertragsende"), cell("yes", "je Mandant konfigurierbar")),
                        frow("Datenexport (OParl, CSV, JSON)", cell("yes"), cell("yes", "Gesamtexport der Organisation"), cell("yes", "Gesamtexport des Mandanten")),
                        frow("Selbstbetrieb mit Docker Compose", cell("yes"), cell("yes"), cell("yes")),
                        frow("Barrierefreiheit nach BITV 2.0", cell("planned", "Prüfung 2026/27"), cell("planned", "Prüfung 2026/27"), cell("planned", "Selbstbewertung mit Prüfbericht Q4/2026")),
                        frow("Externer Penetrationstest", cell("planned", "2027"), cell("planned", "2027"), cell("planned", "2027")),
                    ),
                ],
                "footnote": "<p>Übertragung, Live-Untertitel und den Entwurf der Niederschrift aus der Aufnahme leistet <a href=\"/voice/\">mandari Voice</a>, verbunden mit Session oder neben jedem anderen Ratsinformationssystem.</p><p>Geplante Funktionen mit Zeitraum finden Sie in der <a href=\"/roadmap/\">Roadmap</a> und als Issues auf <a href=\"https://github.com/mandariOSS/mandari/issues\">GitHub</a>. Wie sich das zu etablierten Ratsinformationssystemen verhält, zeigt der <a href=\"/vergleich/\">RIS-Vergleich</a>. Details zu jeder Funktion in der <a href=\"https://docs.mandari.de/\">Dokumentation</a>.</p>",
            }),
            # Muster 3: Schnittstellen mit Stand statt sechs Kärtchen
            m.register(
                "Was sich anbinden lässt",
                [
                    m.gruppe("Heute verfügbar",
                             m.zeile("OParl 1.1", "Lesend und offen: Aggregations-API über alle Kommunen in Insight, eigene "
                                     "Schnittstelle je Kommune in Session. Das Bürgerportal liest OParl-fähige "
                                     "Ratsinformationssysteme ein.",
                                     url="https://docs.mandari.de/insight/oparl-api/", ort="API-Dokumentation",
                                     stand="Verfügbar", status="da"),
                             m.zeile("Fraktions-API und Kalender", "Öffentliche Sitzungstermine der Fraktion per JSON auf "
                                     "der eigenen Webseite, OpenAPI-Schema, Kalender-Feeds für Sitzungstermine und in Work "
                                     "der Abgleich mit dem Kalenderprogramm per CalDAV.",
                                     url="https://docs.mandari.de/work/fraktions-api/", ort="Anleitung",
                                     stand="Verfügbar", status="da"),
                             m.zeile("Single Sign-on", "Anmeldung in Session über den Identitätsdienst der Verwaltung: SAML "
                                     "2.0 oder OpenID Connect, etwa Entra ID, Keycloak oder ADFS, mit Rollen aus Gruppen.",
                                     url="https://github.com/mandariOSS/mandari/issues/95", ort="Issue #95",
                                     stand="Verfügbar", status="da"),
                             m.zeile("DMS und E-Akte", "Vorgangs-, Sitzungs- und Gremienakten mit Aktenzeichen aus Ihrem "
                                     "Aktenplan; mit dem Abschluss gehen sie per CMIS 1.1, xdomea 4.0 oder WebDAV an Ihr DMS.",
                                     url="https://github.com/mandariOSS/mandari/issues/154", ort="Issue #154",
                                     stand="Verfügbar", status="da"),
                             m.zeile("Finanzverfahren", "Genehmigte Sitzungsgelder und Entschädigungen bucht Session als "
                                     "Kreditorenbeleg in SAP S/4HANA, ohne doppelte Buchung; daneben bleibt die SEPA-Datei.",
                                     url="https://github.com/mandariOSS/mandari/issues/593", ort="Issue #593",
                                     stand="Verfügbar", status="da")),
                    m.gruppe("Geplant für 2027",
                             m.zeile("Livestream und Video", "Einbindung von Sitzungs-Livestreams und Aufzeichnungen mit "
                                     "Sprungmarken je Tagesordnungspunkt im Bürgerportal. Die Adresse des Streams lässt sich "
                                     "schon heute je Sitzung hinterlegen.",
                                     url="https://github.com/mandariOSS/mandari/issues/146", ort="Issue #146",
                                     stand="Geplant 2027", status="offen"),
                             m.zeile("Open-Data-Portale", "Ratsdaten automatisch als Open-Data-Katalog nach DCAT-AP.de, "
                                     "harvestbar durch Landesportale und GovData.",
                                     url="https://github.com/mandariOSS/mandari/issues/112", ort="Epic #112",
                                     stand="Geplant 2027", status="offen")),
                ],
                spalten=["Schnittstelle", "Was sie leistet", "Stand"],
                subline="Die ersten Fragen jeder IT-Leitung: was heute läuft, was geplant ist und was wir als Projekt umsetzen.",
                anchor="integrationen",
                bestand="{da} von {gesamt} sind heute verfügbar, {offen} sind für 2027 geplant.",
                note="<p>Was OParl ist und was die Schnittstelle liefert, erklärt die Seite "
                     "<a href=\"/oparl-schnittstelle/\">OParl-Schnittstelle</a>.</p>",
            ),
            m.einladung(
                "Sehen Sie mandari in Aktion.",
                "Wir zeigen Ihnen die Plattform an Ihren eigenen Fragen: 30 Minuten, per Video, am Telefon oder "
                "persönlich in Münster.",
                "Erstgespräch vereinbaren", "/kontakt/#termin",
                link_label="Bürgerportal ausprobieren", link_url="/insight/",
                wege=[("E-Mail", "hello@mandari.de", ""), ("Preise", "Was mandari kostet", "/preise/"),
                      ("Für die IT", "Trust Center", "/trust/"), ("Im Vergleich", "RIS-Vergleich", "/vergleich/")],
            ),
        ],

        # ════════════════════════════════════════════════════════════
        # /fraktionen/ — mandari Work (vorher Teil von /produkt/)
        # ════════════════════════════════════════════════════════════
        "fraktionen": [
            ("hero", {
                "title": "Politik machen statt PDFs sortieren.",
                # Suchbegriff „Fraktionssoftware“ im Lead (#939); die Überschrift bleibt
                "subline": "mandari Work ist die Fraktionssoftware für Ihre Ratsarbeit: Sitzungen vorbereiten, Anträge schreiben, Positionen abstimmen – in einem Werkzeug, das die Ratsdaten Ihrer Kommune schon kennt.",
                "ctas": [cta(WORK_AUFRUF, WORK_AUFRUF_URL),
                         cta("Alle Funktionen im Überblick", "/produkte/#funktionen", style="outline")],
            }),
            # Muster 11b: eine Sitzungswoche entlang der Zeit, je Tag ein echter Bildschirm aus der Demo
            m.tagesfolge(
                "Eine Sitzungswoche mit mandari Work.",
                [
                    m.tag("Mittwoch", "Die Ladung ist da", "Die Tagesordnung liegt schon in Work.",
                          "Work übernimmt Tagesordnung und Vorlagen automatisch aus dem Ratsinformationssystem Ihrer "
                          "Kommune. Die Startseite zeigt, welche Sitzungen anstehen und wie weit die Vorbereitung "
                          "ist.", "work-start"),
                    m.tag("Bis Montag", "Alle bereiten sich vor", "Jeder Punkt bekommt eine Position.",
                          "Links die Vorlage, rechts Begründung, Notizen und die Diskussion Ihrer Fraktion. Die "
                          "Position legen Sie mit einem Klick fest: Zustimmung, Ablehnung, Enthaltung oder noch "
                          "offen.", "work-vorbereitung"),
                    m.tag("Montag", "Die Fraktion tagt", "Die Fraktionssitzung übernimmt die Punkte aus dem Rat.",
                          "Work lädt zur Fraktionssitzung ein und übernimmt die Punkte der Ratssitzung auf die "
                          "Tagesordnung. Anwesenheit, Abstimmungen und Protokoll entstehen in der Sitzung.",
                          "work-fraktionssitzung"),
                    m.tag("Mittwoch", "Ratssitzung", "Im Rat liegt alles bereit.",
                          "Die Zusammenfassung zeigt, wie Ihre Fraktion zu jedem Punkt steht, mit Begründung und den "
                          "geplanten Redebeiträgen.", "work-zusammenfassung"),
                ],
                produkt="work",
                subline="Von der Ladung bis zur Abstimmung im Rat: So bereitet sich eine Fraktion vor.",
                anchor="funktionen", link_label="Demo öffnen", link_url=DEMO_URL,
            ),
            # Muster 3: was außerhalb der Sitzungswoche dazugehört, als Register statt sechs Textblöcken
            m.register(
                "Anträge, Aufgaben und Recherche gehören dazu.",
                [m.gruppe("",
                    m.zeile("Anträge und Anfragen", "Sie schreiben gemeinsam und in Echtzeit, mit Versionen und "
                            "Vorlagen. Der Ablauf führt vom Entwurf über Abstimmung und Freigabe bis zur Einreichung, "
                            "die Frist steht daneben.", ort="mit Fristen und Freigaben"),
                    m.zeile("Aufgaben", "Wer bis wann was erledigt, hält die Fraktion direkt am Tagesordnungspunkt "
                            "fest."),
                    m.zeile("Teilen mit Partnern", "Dokumente und Ordner teilen Sie mit Koalitionspartnern, einzelnen "
                            "Personen anderer Organisationen oder Ihrer ganzen Partei, zum Lesen, Kommentieren oder "
                            "Bearbeiten.", ort="über Organisationsgrenzen"),
                    m.zeile("Termine", "Kalender mit Terminumfragen, auch für Gäste ohne Konto. Ihre Termine gleichen "
                            "sich in beide Richtungen mit iPhone, Thunderbird und anderen Kalenderprogrammen ab.",
                            ort="per CalDAV"),
                    m.zeile("Recherche", "Volltextsuche über alle öffentlichen Ratsdokumente Ihrer Kommune, auch in "
                            "gescannten PDFs, dazu KI-Recherche mit Fundstellen als Fußnoten.", ort="im ganzen Bestand"),
                    m.zeile("Termine auf Ihrer Website", "Öffentliche Sitzungstermine der Fraktion per Schnittstelle "
                            "und Kalender-Feed, für Ihre Website und die Kalender Ihrer Mitglieder.",
                            zusatz="<a href=\"https://docs.mandari.de/work/fraktions-api/\">Anleitung zur "
                                   "Fraktions-API</a>"),
                    m.zeile("Vertraulichkeit", "Jede Organisation arbeitet in einem eigenen, verschlüsselten Bereich, "
                            "mit Rollen, Rechten und Zwei-Faktor-Anmeldung. Kommentare und Diskussionen verschlüsseln "
                            "Sie auf Wunsch Ende-zu-Ende. Ihre Daten exportieren Sie jederzeit vollständig.", zusatz="<a href=\"/trust/\">Sicherheit im Trust Center</a>"),
                )],
                spalten=["Funktion", "Was sie leistet", "Mehr dazu"],
                subline="Was Ihre Fraktion außerhalb der Sitzungswoche braucht.",
                anchor="mehr",
            ),
            # Muster 8: zwei Wege nach denselben Kriterien
            m.vergleich(
                "Funktioniert mit dem RIS Ihrer Kommune",
                [("Mit mandari Session", "Volle Integration"),
                 ("Mit einem anderen RIS", "Über die OParl-Schnittstelle")],
                [
                    ("Ihre Kommune", ["nutzt mandari Session",
                                      "nutzt ALLRIS, regisafe, SessionNet oder ein anderes System mit OParl-Schnittstelle "
                                      "– und muss nichts wechseln"]),
                    ("Ratsdaten", ["derselbe Datenbestand wie die Verwaltung, Änderungen kommen sofort an",
                                   "öffentliche Ratsdaten, automatisch übernommen"]),
                    ("Anträge", ["reichen Sie direkt digital bei der Verwaltung ein",
                                 "schreiben Sie in Work und reichen sie per E-Mail bei der Verwaltung ein, mit PDF und Anhängen"]),
                    ("Nichtöffentliche Vorlagen", ["stehen berechtigten Mitgliedern automatisch bereit",
                                                   "nein, nur öffentliche Ratsdaten"]),
                ],
                subline="Ob Ihre Kommune mandari Session nutzt oder ein anderes Ratsinformationssystem: mandari Work arbeitet mit beiden.",
                anchor="ris",
            ),
            m.einladung(
                "Starten Sie mit Ihrer Fraktion.",
                f"Ab dem 1. Januar 2027 {preisrechner.work_ab()} inklusive Mehrwertsteuer, nach Größe der Fraktion"
                + (f", bis dahin {seeds_voice.euro(preisrechner.WORK_BISHER[0])} für jede Fraktion"
                   if preisrechner.work_bisher() else "")
                + ". Alle Mitglieder, Mitarbeitende und sachkundige Bürger:innen sind eingeschlossen, dazu 25 Gäste.",
                WORK_AUFRUF, WORK_AUFRUF_URL,
                link_label="Preise und Zusatzleistungen ansehen", link_url="/preise/",
                wege=[("E-Mail", "hello@mandari.de", ""), ("Gespräch", "per Video, am Telefon oder in Münster", ""),
                      ("Ausprobieren", "Demo öffnen", DEMO_URL),
                      ("Alle Funktionen", "Funktionsübersicht", "/produkte/#funktionen")],
            ),
        ],

        # ════════════════════════════════════════════════════════════
        # /mitmachen/ (Du-Form)
        # ════════════════════════════════════════════════════════════
        "mitmachen": [
            ("hero", {
                "badge_text": "", "badge_icon": "", "badge_color": "primary",
                "title": "mandari ist offen.", "title_highlight": "Bau mit.",
                "subline": "Du musst kein Profi sein und brauchst kein Geld. Eine Stunde reicht, manchmal sogar fünf Minuten.",
                "subline_secondary": "",
                "ctas": [cta("Auf GitHub ansehen", "https://github.com/mandariOSS", "github", "primary"),
                         cta("Good first issues", "https://github.com/mandariOSS/mandari/labels/good%20first%20issue", "sparkles", "secondary")],
                "background_color": "primary",
            }),
            # Muster 3b Wegweiser: Beitrag, was du tust, erster Schritt
            m.register(
                "Such dir aus, was zu dir passt",
                [m.gruppe("",
                    m.zeile("Code beitragen", "Pull Requests jeder Größe sind willkommen, vom Tippfehler bis zum neuen "
                            "OParl-Adapter. Klon das Repo, starte es mit docker compose up und such dir ein Issue mit dem "
                            "Label „good first issue“.", ort="Django, HTMX, PostgreSQL",
                            zusatz="<a href=\"https://github.com/mandariOSS/mandari/labels/good%20first%20issue\">Erstes Issue finden</a>"),
                    m.zeile("Testen und Fehler melden", "Du klickst dich durch mandari, findest etwas Komisches und "
                            "schreibst zwei Sätze auf. Fertig. Ein Screenshot hilft, die Vorlage für Fehlerberichte "
                            "führt dich durch.", ort="Der niederschwelligste Beitrag",
                            zusatz="<a href=\"https://github.com/mandariOSS/mandari/issues/new?template=bug_report.md\">Fehler melden</a>"),
                    m.zeile("Übersetzen", "mandari soll europaweit zugänglich werden. Deutsch ist vollständig, Englisch "
                            "in Arbeit. Wenn du Französisch, Niederländisch, Polnisch oder eine andere EU-Sprache als "
                            "Muttersprache sprichst, brauchen wir dich.", ort="Aktuell nur Deutsch, EU-Sprachen folgen",
                            zusatz="<a href=\"/kontakt/?subject=Übersetzung-Sprache\">Sprache anbieten</a>"),
                    m.zeile("Doku schreiben", "Wenn du mandari verstanden hast, schreib es auf: Die nächste Person spart "
                            "Stunden. Besonders gefragt: Anleitungen zum Selbstbetrieb, OParl-Adapter für eure Kommune und "
                            "Beispiele für die API.", ort="Markdown reicht, kein Setup nötig",
                            zusatz="<a href=\"https://github.com/mandariOSS/mandari/tree/main/docs\">Doku-Verzeichnis öffnen</a>"),
                    m.zeile("Design beitragen", "Du hast ein Auge für Oberflächen, die Bürger:innen verstehen? Wir suchen "
                            "Skizzen für komplexe Abläufe, in Figma, Penpot oder als markierter Screenshot. Auch eine "
                            "grobe Idee hilft.", ort="UI-Skizzen, Karten-Konzepte, Symbole",
                            zusatz="<a href=\"/kontakt/?subject=Design-Beitrag\">Konzept zeigen</a>"),
                    m.zeile("Verbreiten", "mandari braucht Reichweite. Halte einen Kurzvortrag in deinem OK Lab, schreib "
                            "über deine Erfahrungen oder empfiehl uns deiner Bürgermeisterin.",
                            ort="Vortrag, Blog, Empfehlung",
                            zusatz="<a href=\"/kontakt/?subject=mandari-verbreiten\">Materialien anfragen</a>"),
                )],
                spalten=["Beitrag", "Was du tust", "Erster Schritt"],
                subline="Du bist willkommen, auch mit einem Tippfehler. Wir kommentieren neue Issues und Pull Requests "
                        "zeitnah und persönlich und begleiten dich bei deinem ersten Beitrag.",
                anchor="wege",
            ),
            # Muster 2: kurze Folge ohne Fristen, das Ergebnis am Ende
            m.schrittfolge(
                "Drei Schritte vom „Hallo“ zum gemergten Beitrag",
                [("Hallo sagen", "Im Discussion-Thread auf GitHub oder per E-Mail: wer du bist und woran du Interesse hast.",
                  "Wir antworten zeitnah."),
                 ("Issue wählen", "Aus den offenen Issues oder ein neues. Wir kommentieren mit Kontext.",
                  "Mentoring inklusive."),
                 ("Beitrag einreichen", "Pull Request, Übersetzung, Doku-Patch oder Markdown im Issue: alles passt. "
                  "Die CI läuft, wir reviewen.", "")],
                subline="Für Code-Beiträge bitten wir um eine kurze Beitragsvereinbarung. Alles andere geht ohne Formalitäten.",
                ergebnis={"titel": "Gemergt.", "text": "Dein Beitrag steht in den Release-Notes.",
                          "link_label": "Offene Issues ansehen",
                          "link_url": "https://github.com/mandariOSS/mandari/labels/good%20first%20issue"},
                anchor="ablauf",
            ),
            m.einladung(
                "Schreib einfach Hallo.",
                "Egal ob du eine Stunde oder einen Nachmittag hast, ob Profi oder Anfänger:in: Wir freuen "
                "uns auf deine Nachricht.",
                "Auf GitHub starten", "https://github.com/mandariOSS",
                link_label="Nachricht schreiben", link_url="/kontakt/?subject=Hallo-aus-der-Community#nachricht",
                wege=[("E-Mail", "hello@mandari.de", ""), ("Repository", "mandariOSS/mandari", "https://github.com/mandariOSS/mandari"),
                      ("Regeln", "CONTRIBUTING", "https://github.com/mandariOSS/mandari/blob/main/CONTRIBUTING.md"),
                      ("Sicherheitslücke", "vertraulich melden", "/sicherheit/disclosure/")],
            ),
        ],

        # ════════════════════════════════════════════════════════════
        # /trust/ — Trust Center
        # ════════════════════════════════════════════════════════════
        "trust": [
            ("hero", {
                "badge_text": "", "badge_icon": "", "badge_color": "primary",
                "title": "Trust Center", "title_highlight": "",
                "subline": "Was Datenschutz, IT und Vergabestelle vor einer Entscheidung wissen wollen, finden sie "
                           "hier: unsere Verträge und Dienstleister, wie wir mandari betreiben und was wir nachweisen "
                           "können.",
                "subline_secondary": "",
                "ctas": [cta("Muster-AVV ansehen", "/avv/", "file-signature", "primary"),
                         cta("Nachricht schreiben", "/kontakt/?subject=Trust-Center-Frage#nachricht", "message-square",
                             "outline")],
                "background_color": "primary",
            }),
            # Muster 5b: die Zusagen auf einen Blick (Neufassung 25.11.2026: Muster statt Dokumentseite)
            m.begriffe(
                "Auf einen Blick",
                [
                    m.begriff("Betrieb in Deutschland",
                              "Alle Systeme laufen bei der Hetzner Online GmbH in Rechenzentren in Deutschland, ohne "
                              "CDN mit Drittland-Transfer. Die Sicherungen liegen verschlüsselt in Deutschland und "
                              "Finnland (EU)."),
                    m.begriff("Verschlüsselung",
                              "Jede Verbindung läuft über TLS. Gespeicherte Inhalte, Titel und Dateien verschlüsseln wir "
                              "mit AES-256-GCM, mit einem eigenen Schlüssel für jede Organisation. Kommentare und "
                              "Diskussionen verschlüsselt Ihre Organisation auf Wunsch Ende-zu-Ende im Browser."),
                    m.begriff("Löschen, das auch in Sicherungen wirkt",
                              "Persönliche Angaben verschlüsseln wir mit einem Schlüssel je Person, der getrennt in "
                              "einem eigenen Schlüsseltresor liegt. Löschen wir eine Person, vernichten wir ihren "
                              "Schlüssel. Nach spätestens sieben Tagen sind ihre Daten dann auch in allen Sicherungen "
                              "seit dem 13. Dezember 2026 unlesbar, ältere Sicherungen löschen wir nach 30 Tagen."),
                    m.begriff("Vertrag nach Art. 28 DSGVO",
                              "Mit jeder Kommune und jeder buchenden Organisation schließen wir einen "
                              "Auftragsverarbeitungsvertrag. Den Mustertext können Sie vorher lesen.",
                              link_label="Muster-AVV lesen", link_url="/avv/"),
                    m.begriff("KI nur mit Freigabe",
                              "KI-Funktionen nutzen nur Anbieter, die wir ausdrücklich freigegeben haben. Gibt es keine "
                              "Freigabe, bleibt die Funktion aus. Die Texterkennung läuft auf unseren eigenen "
                              "Systemen."),
                    m.begriff("Nach dem Vertragsende",
                              "Auf Anfrage exportieren wir Ihre Daten innerhalb von 30 Tagen. Danach löschen wir sie "
                              "unwiderruflich und vernichten den Schlüssel Ihrer Organisation."),
                    m.begriff("Selbst nachprüfen",
                              "Der Code ist öffentlich und steht unter AGPL-3.0. Zu jeder Version gibt es eine "
                              "Stückliste, und Sicherheitslücken melden Sie über einen festen Weg.",
                              link_label="Sicherheitslücke melden", link_url="/sicherheit/disclosure/"),
                ],
                subline="Das Wichtigste vorab. Die Einzelheiten folgen weiter unten und stehen im Muster-AVV.",
                anchor="ueberblick",
            ),
            # Muster 3: Unterauftragsverarbeiter nach Zweck, Sitz rechts
            m.register(
                "Unterauftragsverarbeiter",
                [
                    m.gruppe("Betrieb",
                             m.zeile("Hetzner Online GmbH", "Betrieb aller Systeme in Rechenzentren in Deutschland, "
                                     "Dokumentablage im Objektspeicher in Falkenstein, verschlüsselte Sicherungen auf "
                                     "Storage Boxen in Falkenstein und Helsinki (Finnland, EU).",
                                     ort="Gunzenhausen", stand="Deutschland")),
                    m.gruppe("KI-Funktionen",
                             m.zeile("Hetzner Online GmbH", "Hetzner Inference API: KI-Funktionen in mandari Work, "
                                     "KI-Recherche im Bürgerportal und Ortsangaben aus öffentlichen Vorlagen für die "
                                     "Karte. In mandari Work nur auf Aufruf der Nutzer:innen und je Organisation "
                                     "abschaltbar. Sprachmodelle GLM 5.3, GLM 5.3 Flash und Kolibri 1 in eigenen "
                                     "Rechenzentren von Hetzner, Verarbeitung nur in der EU. Anfragen und Antworten "
                                     "werden nicht gespeichert und nicht zum Training genutzt; Metadaten ohne Inhalt "
                                     "(etwa IP-Adresse, Modell und Zahl der Token) bleiben 90 Tage.", ort="Gunzenhausen",
                                     stand="Deutschland"),
                             m.zeile("Anthropic, PBC", "Zusammenfassungen und Kostenangaben öffentlicher "
                                     "Ratsdokumente im Bürgerportal und Prüfung ihrer Ortsangaben über die Claude "
                                     "API. Übermittelt werden nur Texte "
                                     "öffentlicher Dokumente der Kommunen, keine Angaben über Besucher:innen und keine "
                                     "Daten aus mandari Work oder Session. Verarbeitung weltweit, auch in den USA.",
                                     ort="San Francisco", stand="USA")),
                    m.gruppe("Zahlung und Rechnung",
                             m.zeile("Qonto SA", "Geschäftskonto. Um Zahlungen den Rechnungen zuzuordnen, ruft das "
                                     "Kundenportal die Zahlungseingänge ab (Name und IBAN der zahlenden Stelle, "
                                     "Betrag, Datum, Verwendungszweck).", ort="Paris", stand="Frankreich (EU)"),
                             m.zeile("Haufe-Lexware GmbH & Co. KG", "Rechnungsstellung und Buchhaltung (lexware office).",
                                     ort="Freiburg", stand="Deutschland")),
                ],
                spalten=["Dienstleister", "Wofür", "Sitz"],
                kopfart="ueber",
                subline="Das sind alle Dienstleister, die für uns Daten verarbeiten. Tracker oder Analysedienste "
                        "setzen wir nicht ein. Planen wir eine Änderung, sagen wir es Ihnen vorher, und Sie können "
                        "widersprechen.",
                anchor="subprocessors",
                note="<p>Mit allen Unterauftragsverarbeitern bestehen Verträge nach Art. 28 DSGVO. Widerspruchsrecht "
                     "und Benachrichtigung regelt der <a href=\"/avv/\">AVV in Ziffer 7</a>. Einen weiteren "
                     "KI-Anbieter nutzen wir erst, wenn wir ihn freigegeben haben.</p>",
            ),
            # Muster 5a: Betrieb und Sicherung im Text, Eckdaten in der Randspalte
            m.randspalte(
                "Betrieb und Sicherung",
                "<p>mandari läuft auf Servern der Hetzner Online GmbH. Hetzner ist nach ISO/IEC 27001:2022 "
                "zertifiziert, Dedicated Server, Storage Box und Object Storage sind nach BSI C5:2020 (Typ 2) "
                "testiert. Das gilt für die Dienste von Hetzner, nicht für unseren eigenen Betrieb. PostgreSQL, Valkey "
                "und Elasticsearch betreiben wir selbst.</p>"
                "<p>Alle Datenbanken sichern wir täglich. Jede Sicherung bleibt 30 Tage erhalten, verschlüsselt und "
                "getrennt vom laufenden System, und ob die Wiederherstellung klappt, testen wir regelmäßig. Betreiben "
                "wir für Ihre Verwaltung eine eigene Instanz, sichern wir auf Wunsch nur in Deutschland.</p>"
                "<p>Endet der Vertrag, exportieren wir Ihre Daten auf Anfrage innerhalb von 30 Tagen. Danach löschen "
                "wir sie unwiderruflich, zusammen mit dem Schlüssel Ihrer Organisation. Fristen und Löschläufe stehen "
                "im <a href=\"https://docs.mandari.de/datenschutz/loeschkonzept/\">Löschkonzept</a>.</p>"
                "<p>Ob gerade alles läuft, sehen Sie auf der Statusseite. Wartungen kündigen wir vorher an, Vorfälle "
                "stehen im <a href=\"/transparenz/\">Transparenzbericht</a>. Eine Service-Level-Vereinbarung mit "
                "zugesagter Verfügbarkeit kommt mit Version 1.0, bis dahin gelten die <a href=\"/agb/\">AGB</a>.</p>",
                [
                    m.rand_fakten("Eckdaten", ("Rechenzentren", "Deutschland"),
                                  ("Sicherung", "täglich, 30 Tage aufbewahrt"),
                                  ("Orte der Sicherung", "Falkenstein und Helsinki (EU)"),
                                  ("Verschlüsselung", "TLS, AES-256-GCM je Organisation und je Person")),
                    m.rand_links("Mehr dazu", ("Statusseite", "https://status.mandari.de/"),
                                 ("Betriebsdokumentation", "https://docs.mandari.de/betrieb/")),
                ],
                subline="Wo mandari läuft, wie wir sichern und was nach dem Vertragsende mit Ihren Daten geschieht.",
                anchor="backup",
            ),
            # Muster 3 mit Stand: Unterlagen zum Nachlesen und Nachweise, was vorliegt und was kommt
            m.register(
                "Unterlagen und Nachweise",
                [
                    m.gruppe("Unterlagen für Ihre Prüfung",
                             m.zeile("Muster-AVV", "Auftragsverarbeitung nach Art. 28 DSGVO mit Anlagen.",
                                     url="/avv/", status="da"),
                             m.zeile("Technische und organisatorische Maßnahmen", "Anlage zum AVV.",
                                     url="https://docs.mandari.de/datenschutz/tom/", status="da"),
                             m.zeile("Löschkonzept", "Aufbewahrungsfristen und Löschläufe je Mandant.",
                                     url="https://docs.mandari.de/datenschutz/loeschkonzept/", status="da"),
                             m.zeile("Vergabeunterlagen", "Leistungsbeschreibung, Eigenerklärungen, Funktionsübersicht.",
                                     url="/vergabe/", status="da"),
                             m.zeile("Release- und Support-Politik", "Versionen, Supportzeiträume, Fristen für "
                                     "Sicherheitskorrekturen.",
                                     url="https://docs.mandari.de/entwicklung/release-politik/", status="da")),
                    m.gruppe("Sicherheit, die Sie selbst prüfen",
                             m.zeile("Offener Quellcode", "Die Anwendung steht unter AGPL-3.0 und ist öffentlich "
                                     "einsehbar.", url="https://github.com/mandariOSS/mandari", status="da"),
                             m.zeile("Stückliste je Version (SBOM)", "Maschinenlesbar nach CycloneDX bei jedem Release; "
                                     "Abhängigkeiten sind festgeschrieben, jeder Build wird gegen bekannte "
                                     "Schwachstellen geprüft.", url="https://github.com/mandariOSS/mandari/releases",
                                     status="da"),
                             m.zeile("Meldeweg für Sicherheitslücken", "Nach RFC 9116, mit festen Fristen.",
                                     url="/sicherheit/disclosure/", status="da"),
                             m.zeile("Lizenzinventar nach REUSE", "Jede Datei trägt eine maschinenlesbare Lizenz- und "
                                     "Urheberangabe, automatisch geprüft.", status="da")),
                    m.gruppe("Prüfungen, die folgen",
                             m.zeile("Barrierefreiheit nach BITV 2.0", "mandari Session, Erklärung mit Prüfbericht.",
                                     stand="Q4/2026", status="offen"),
                             m.zeile("Externer Penetrationstest", "Mit veröffentlichter Zusammenfassung.",
                                     stand="2027", status="offen"),
                             m.zeile("Selbstbewertung nach BSI IT-Grundschutz", "Basis-Absicherung; ISO 27001 je nach "
                                     "Auftragsvolumen.", stand="in Prüfung", status="offen")),
                ],
                spalten=["Unterlage oder Nachweis", "Inhalt", "Stand"],
                kopfart="ueber",
                subline="Was es heute schon gibt und was noch kommt. Ein eigenes Zertifikat für unseren Betrieb "
                        "haben wir noch nicht.",
                anchor="audits",
                note="<p>Wie weit wir sind, steht im öffentlichen <a "
                     "href=\"https://github.com/mandariOSS/mandari/issues/97\">Fahrplan Sicherheitsnachweise</a>.</p>",
            ),
            m.einladung(
                "Noch eine Frage offen?",
                "Fehlt Ihnen etwas, schreiben Sie uns. Meist antworten wir innerhalb eines Werktags.",
                "Nachricht schreiben", "/kontakt/?subject=Trust-Center-Frage#nachricht",
                link_label="Erstgespräch vereinbaren", link_url="/kontakt/#termin",
                wege=[("E-Mail", "hello@mandari.de", ""), ("Datenschutz", "datenschutz@mandari.de", ""),
                      ("Sicherheitslücke", "security@mandari.de", ""), ("Status", "status.mandari.de", "https://status.mandari.de/")],
            ),
        ],

        # ════════════════════════════════════════════════════════════
        # /abuse/ — Missbrauch melden
        # ════════════════════════════════════════════════════════════
        "abuse": [
            ("hero", {
                "badge_text": "", "badge_icon": "", "badge_color": "rose",
                "title": "Missbrauch melden", "title_highlight": "",
                "subline": "Spam, rechtswidrige Inhalte, Datenschutzverletzungen, Urheberrechtsverstöße oder Belästigung: Wir bestätigen den Eingang innerhalb von 5 Werktagen.",
                "subline_secondary": "",
                "ctas": [cta("Missbrauch melden", "mailto:abuse@mandari.de?subject=Missbrauch-Meldung", "mail", "primary"),
                         cta("Kontaktformular", "/kontakt/?subject=Missbrauch-Meldung#nachricht", "message-square", "secondary")],
                "background_color": "primary",
            }),
            # Muster 3b Wegweiser: Anliegen, was wir brauchen, Adresse
            m.register(
                "Was möchten Sie melden?",
                [m.gruppe("",
                    m.zeile("Spam und unerwünschte Mails", "Die vollständige Mail mit Header, wann sie ankam und die "
                            "Absenderadresse.", ort="Sie bekommen Mails von @mandari.de, die Sie nicht erwartet haben",
                            zusatz="<a href=\"mailto:abuse@mandari.de?subject=Spam-Meldung\">abuse@mandari.de</a>"),
                    m.zeile("Rechtswidriger Inhalt", "Die Adresse des Inhalts, eine Beschreibung des Verstoßes und, wenn "
                            "möglich, einen Screenshot.", ort="Strafbar, hetzerisch oder jugendgefährdend, auf Insight oder Work",
                            zusatz="<a href=\"mailto:abuse@mandari.de?subject=Illegaler-Content\">abuse@mandari.de</a>"),
                    m.zeile("Datenschutzverletzung", "Welche Daten betroffen sind, wo sie erschienen sind und einen "
                            "Identitätsnachweis.", ort="Auskunft, Löschung oder Beschwerde nach DSGVO",
                            zusatz="<a href=\"mailto:datenschutz@mandari.de?subject=DSGVO-Anfrage\">datenschutz@mandari.de</a>"),
                    m.zeile("Urheberrecht", "Welches Werk betroffen ist, die Adresse der Verletzung und warum Sie "
                            "berechtigt sind.", ort="Ihre Bilder, Texte oder Ihr Code ohne Erlaubnis auf mandari",
                            zusatz="<a href=\"mailto:abuse@mandari.de?subject=Urheberrecht\">abuse@mandari.de</a>"),
                    m.zeile("Belästigung und Drohungen", "<strong>Bei Gefahr zuerst die Polizei: 110.</strong> Dann "
                            "Screenshot und Adresse sichern und uns schreiben. Wir sperren das Konto und dokumentieren den "
                            "Vorfall für die Polizei.", ort="Hasskommentare, Mobbing, Stalking",
                            zusatz="<a href=\"mailto:abuse@mandari.de?subject=Belästigung\">abuse@mandari.de</a>"),
                    m.zeile("Behördenanfragen", "Gerichtlichen Beschluss, Aktenzeichen und Behörde sowie die konkrete "
                            "Datenangabe. Wir prüfen rechtlich und geben nur das Mindeste heraus.",
                            ort="Auskunftsersuchen und Beschlagnahmen",
                            zusatz="<a href=\"mailto:legal@mandari.de?subject=Behoerden-Anfrage\">legal@mandari.de</a>"),
                )],
                spalten=["Anliegen", "Was wir dafür brauchen", "Adresse"],
                kopfart="ueber",
                subline="Die Meldestelle ist für Bürger:innen, Behörden und Rechteinhaber da. Sicherheitslücken melden "
                        "Sie bitte über unser Meldeverfahren für Sicherheitslücken.",
                anchor="notfall",
            ),
            # Muster 1a: Fristen des Digital Services Act auf einer Achse
            m.zeitskala(
                "Was nach Ihrer Meldung passiert",
                subline="Wir behandeln jede Meldung vertraulich und persönlich, dokumentieren sie und halten die "
                        "Fristen des Digital Services Act ein.",
                anchor="ablauf",
                tage=21, zweite="Entscheidung",
                marken=[
                    m.marke(0, "Tag 0", "Ihre Meldung geht ein"),
                    m.marke(7, "5 Werktage", "Eingangsbestätigung mit Vorgangsnummer"),
                    m.marke(14, "14 Tage", "Prüfung, in der Regel abgeschlossen"),
                    m.marke(0, "je nach Fall", "Maßnahme", strecke="2", offen=True),
                    m.marke(1, "Abschluss", "Ihre Rückmeldung", strecke="2"),
                ],
                fenster="Bei Ablehnung erhalten Sie eine Begründung und einen Hinweis auf Rechtsbehelfe (DSA Art. 17).",
                skala=[m.skalenpunkt(0, "Tag 0"), m.skalenpunkt(7, "1 Woche"), m.skalenpunkt(14, "2 Wochen"),
                       m.skalenpunkt(21, "3 Wochen"), m.skalenpunkt(0, "Entscheidung", "2")],
                schritte=[
                    m.schritt("höchstens 5 Werktage", "Eingangsbestätigung",
                              "Sie erhalten eine Bestätigung mit Vorgangsnummer."),
                    m.schritt("in der Regel höchstens 14 Tage", "Prüfung",
                              "Wir prüfen die Meldung sachlich und rechtlich. Bei Unklarheiten fragen wir nach."),
                    m.schritt("je nach Fall", "Maßnahme",
                              "Bei berechtigter Meldung: Sperrung, Löschung, Korrektur oder Verweis an die zuständige Stelle."),
                    m.schritt("nach Abschluss", "Rückmeldung",
                              "Sie erfahren, was passiert ist. Bei Ablehnung: Begründung und Hinweis auf Rechtsbehelfe "
                              "(DSA Art. 17)."),
                ],
            ),
        ],

        # ════════════════════════════════════════════════════════════
        # /barrierefreiheit/
        # ════════════════════════════════════════════════════════════
        "barrierefreiheit": [
            ("hero", {
                "badge_text": "", "badge_icon": "", "badge_color": "primary",
                "title": "Erklärung zur", "title_highlight": "Barrierefreiheit",
                "subline": "mandari ist bemüht, seine Website und alle Anwendungen barrierefrei zugänglich zu machen, nach den Maßgaben des BGG und der BITV 2.0.",
                "subline_secondary": "",
                "ctas": [], "background_color": "primary",
            }),
            # Muster 3: Stand je Bereich in einer Tabelle
            m.register(
                "Was funktioniert, und wo wir noch arbeiten",
                [
                    m.gruppe("Konform",
                             m.zeile("Tastatur-Navigation", stand="konform", status="da"),
                             m.zeile("Skip-Link", "WCAG 2.4.1", stand="konform", status="da"),
                             m.zeile("ARIA-Landmarks", stand="konform", status="da"),
                             m.zeile("Kontrast", "mindestens 4,5:1", stand="konform", status="da"),
                             m.zeile("Dunkelmodus", stand="konform", status="da"),
                             m.zeile("Touch-Ziele", "mindestens 44 × 44 px", stand="konform", status="da"),
                             m.zeile("Responsive Darstellung", "Bürgerportal und Work, bis 320 px Breite", stand="konform", status="da")),
                    m.gruppe("Teilweise konform",
                             m.zeile("Responsive Darstellung im Sitzungsdienst", "am Smartphone und Tablet vollständig nutzbar ab "
                                     "360 px Breite; die Prüfung bei 320 px steht noch aus", stand="teilweise", status="offen"),
                             m.zeile("Karten-Layer", "Screenreader-Unterstützung im Aufbau", stand="teilweise", status="offen"),
                             m.zeile("Komplexe Filter", "Tastatur-Verbesserungen", stand="teilweise", status="offen"),
                             m.zeile("Symbole", "bessere ARIA-Beschriftungen nötig", stand="teilweise", status="offen"),
                             m.zeile("PDF-Dokumente", "teilweise nicht maschinenlesbar", stand="teilweise", status="offen"),
                             m.zeile("Leichte Sprache und Gebärdensprache", "in Prüfung", stand="teilweise", status="offen")),
                    m.gruppe("Ausnahmen, die wir nicht beeinflussen können",
                             m.zeile("OParl-Quelldokumente der Kommunen", stand="Ausnahme"),
                             m.zeile("Eingebettete Inhalte Dritter", "Kartenkacheln von OpenStreetMap", stand="Ausnahme"),
                             m.zeile("Archiv-Sitzungsprotokolle vor 2020", "gescannte PDFs", stand="Ausnahme")),
                ],
                spalten=["Bereich", "Anmerkung", "Stand"],
                subline="Diese Erklärung gilt für mandari.de und alle Subdomains, Stand 8. Oktober 2026. Bei der letzten "
                        "Prüfung im April 2026 nach WCAG 2.1 AA und EN 301 549 war mandari teilweise konform mit der BITV 2.0.",
                anchor="stand",
            ),
            # Muster 5a: Weg mit Fristen in der Randspalte, Kontakt im Text
            m.randspalte(
                "Feedback und Durchsetzungsverfahren",
                "<p><strong>An uns direkt.</strong> Schreiben Sie uns, was nicht funktioniert hat: an "
                "<a href=\"mailto:barrierefreiheit@mandari.de\">barrierefreiheit@mandari.de</a> oder über das "
                "<a href=\"/kontakt/?subject=Barrierefreiheit\">Kontaktformular</a> mit dem Betreff „Barrierefreiheit“. "
                "Wir antworten in der Regel innerhalb von 5 Werktagen. Telefon und Gebärdensprache auf Anfrage.</p>"
                "<p><strong>Schlichtung.</strong> Wenn wir uns nicht einigen, können Sie sich an die Schlichtungsstelle "
                "nach § 16 BGG wenden – kostenlos und formfrei: Schlichtungsstelle nach dem "
                "Behindertengleichstellungsgesetz, Mauerstraße 53, 10117 Berlin, Telefon 030 18 527-2805, "
                "<a href=\"mailto:info@schlichtungsstelle-bgg.de\">info@schlichtungsstelle-bgg.de</a>.</p>",
                [
                    m.rand_ablauf("So geht es weiter", ("Ihre Meldung", "per E-Mail oder Formular"),
                                  ("5 Werktage", "unsere Antwort, in der Regel"),
                                  ("Keine Einigung", "Schlichtungsstelle nach § 16 BGG")),
                    m.rand_links("Direkt", ("Barriere melden", "/kontakt/?subject=Barrierefreiheit"),
                                 ("Zur Schlichtungsstelle", "https://www.schlichtungsstelle-bgg.de")),
                ],
                subline="Wenn Ihnen Barrieren auffallen, melden Sie sich. Wir antworten zeitnah und beheben sie so "
                        "schnell wie möglich.",
                anchor="feedback",
            ),
        ],

        # ════════════════════════════════════════════════════════════
        # /migration/
        # ════════════════════════════════════════════════════════════
        "migration": [
            ("hero", {
                "badge_text": "", "badge_icon": "", "badge_color": "primary",
                "title": "Von ALLRIS, regisafe oder Somacos", "title_highlight": "zu mandari wechseln.",
                "subline": "Vier klare Schritte, eine belastbare Aufwandsschätzung und Parallelbetrieb, bis der "
                            "Wechsel sitzt: in 7 bis 14 Wochen vom ersten Termin bis zur Umstellung.",
                "subline_secondary": "",
                "ctas": [cta("Erstgespräch vereinbaren", "/kontakt/?subject=Migration-Beratung#termin", "calendar", "primary"),
                         cta("Was kommt mit?", "#scope", "list-checks", "secondary")],
                "background_color": "primary",
            }),
            # Muster 1b: Dauern aufeinanderfolgender Schritte, frühestens und spätestens
            m.dauerbalken(
                "So läuft der Wechsel zu mandari",
                [
                    m.dauer("Bestandsaufnahme", "1–2 Wochen",
                            "Wir sehen uns Ihr bisheriges System an: OParl-Schnittstelle, Datenmenge, Sonderfelder.", von=1, bis=2),
                    m.dauer("Zuordnung und Test", "2–4 Wochen",
                            "Wir ordnen Ihre Daten den Feldern in mandari zu und importieren in eine Testumgebung.", von=2, bis=4),
                    m.dauer("Schulung und Parallelbetrieb", "4–8 Wochen",
                            "Ihr Team wird geschult, beide Systeme laufen parallel.", von=4, bis=8),
                    m.dauer("Umstellung", "an einem festen Tag",
                            "Fester Termin für den Wechsel; das bisherige System bleibt danach lesbar.", meilenstein=True),
                ],
                subline="Für IT-Leitungen, Hauptämter und Fraktionsgeschäftsführungen: realistische Zeiten, klare "
                        "Verantwortlichkeiten und kein Wechsel über Nacht.",
                anchor="ablauf",
            ),
            # Muster 8: Datenart × Weg der Übernahme
            m.vergleich(
                "Was mitkommt und was wir einzeln prüfen",
                [("Über den OParl-Standard", "strukturiert und verlustfrei übernommen"),
                 ("In der Bestandsaufnahme", "gemeinsam vor der Umstellung geklärt")],
                [
                    ("Sitzungen, Tagesordnungen und TOPs", ["kommt mit", "–"]),
                    ("Vorlagen, Drucksachen und Beratungsfolgen", ["kommt mit", "–"]),
                    ("Gremien, Personen und Mitgliedschaften", ["kommt mit", "–"]),
                    ("Dokumente und PDFs", ["kommt mit, inklusive Volltext-Indexierung", "–"]),
                    ("Wahlperioden und Orte", ["kommt mit", "–"]),
                    ("Anbieterspezifische Sonderfelder und Vermerke", ["–", "prüfen wir einzeln"]),
                    ("Historische Daten ohne OParl-Export", ["–", "prüfen wir einzeln"]),
                    ("Interne, nichtöffentliche Vorlagen und Protokolle", ["–", "prüfen wir einzeln"]),
                    ("Sitzungsgeld-Konfiguration und Abrechnungshistorie", ["–", "prüfen wir einzeln"]),
                ],
                subline="Der OParl-Standard trägt das meiste. Den Rest klären wir mit Ihnen in der Bestandsaufnahme.",
                anchor="scope",
            ),
            m.einladung(
                "Bereit für ein Erstgespräch?",
                "Pilotkommunen erhalten Sonderkonditionen für den Wechsel. In 30 Minuten klären wir, welches System, "
                "welche Datenmenge und welcher Zeitplan zu Ihrer Verwaltung passen.",
                "Erstgespräch vereinbaren", "/kontakt/?subject=Migration-Beratung#termin",
                link_label="Preise ansehen", link_url="/preise/",
                wege=[("E-Mail", "hello@mandari.de", ""), ("Gespräch", "per Video, am Telefon oder in Münster", ""),
                      ("Im Vergleich", "RIS-Vergleich", "/vergleich/"), ("Für Vergabestellen", "Unterlagen", "/vergabe/")],
            ),
        ],

        # ════════════════════════════════════════════════════════════
        # /ratsinformationssystem/ — Sachseite zum Begriff (SEO, #914);
        # Inhalt in marketing/seeds_ris.py, ohne Preise
        # ════════════════════════════════════════════════════════════
        "ratsinformationssystem": seeds_ris.seite(),

        # ════════════════════════════════════════════════════════════
        # Sachseiten zu weiteren Suchbegriffen (SEO-Kaufbegriffe, #939);
        # Inhalte in eigenen Modulen, ohne Preise
        # ════════════════════════════════════════════════════════════
        "sitzungsmanagement": seeds_sitzungsmanagement.seite(),
        "buergerinformationssystem": seeds_buergerinformationssystem.seite(),
        "oparl-schnittstelle": seeds_oparl.seite(),

        # ════════════════════════════════════════════════════════════
        # /voice/ — mandari Voice, eigenständiges Produkt (Übertragung,
        # Untertitel, Niederschrift); Inhalt in marketing/seeds_voice.py
        # ════════════════════════════════════════════════════════════
        "voice": seeds_voice.seite(),

        # ════════════════════════════════════════════════════════════
        # /kommunen/ — Für Kommunen & Verwaltungen (Zielgruppen-Seite)
        # ════════════════════════════════════════════════════════════
        "kommunen": [
            ("hero", {
                "badge_text": "", "badge_icon": "", "badge_color": "primary",
                # Suchbegriff Sitzungsdienst zuerst (#939); den Begriff Ratsinformationssystem trägt
                # /ratsinformationssystem/. Lange Wörter (ab 16 Zeichen) bekämen neben dem Bild von mandari Session
                # sieben Spalten (blocks.langes_wort, hero.html).
                "title": "Sitzungsdienst ohne Medienbrüche.", "title_highlight": "",
                "subline": "mandari Session führt Ihren Sitzungsdienst von der Tagesordnung bis zur freigegebenen Niederschrift und veröffentlicht im Bürgerportal, sobald Sie es in den Einstellungen freigeben – auf deutschen Servern und als Open Source.",
                "subline_secondary": "",
                "ctas": [cta("Erstgespräch vereinbaren", "/kontakt/?subject=Kommune-anbinden#termin", "calendar", "primary"),
                         cta("Wechsel vom bisherigen RIS", "/migration/", "move-right", "secondary")],
                "background_color": "primary",
            }),
            # Muster 11c: der Sitzungsdienst als Kette, jeder Schritt mit dem, was daraus entsteht
            m.kette(
                "Einmal erfasst, bis zur Niederschrift verwendet.",
                [
                    m.kettenschritt("Vorlage", "Sachverhalt, Beschlussvorschlag und finanzielle Auswirkungen auf den "
                                    "Seiten Ihrer Hausvorlage schreiben, mitzeichnen und die Beratungsfolge durch die "
                                    "Gremien festlegen.",
                                    "Drucksache mit Nummer und Beratungsfolge", ort="Fachamt und Sitzungsdienst"),
                    m.kettenschritt("Tagesordnung", "Vorlagen und Anträge auf die Sitzung setzen, den öffentlichen vom "
                                    "nichtöffentlichen Teil trennen und die Reihenfolge ändern.",
                                    "Tagesordnung als PDF, Sitzungsmappe mit allen Unterlagen"),
                    m.kettenschritt("Ladung", "Der Empfängerkreis ergibt sich aus der Besetzung des Gremiums. Session "
                                    "zeigt, bis wann die Ladung versandt sein muss, und versendet sie per E-Mail oder "
                                    "als Serienbrief.",
                                    "E-Mail mit Tagesordnung, Kalendertermin und Empfangsbestätigung, Serienbrief für "
                                    "den Postweg", ort="mit der Frist des Gremiums"),
                    m.kettenschritt("Sitzung", "Im Cockpit Tagesordnungspunkte aufrufen, Anwesenheit festhalten und "
                                    "Abstimmungen erfassen.", "Beschlüsse mit Abstimmungsergebnis, Anwesenheitsliste"),
                    m.kettenschritt("Niederschrift", "Niederschrift schreiben und freigeben. Die Beschlusskontrolle "
                                    "zeigt Zuständigkeit, Frist und Stand der Umsetzung.",
                                    "Niederschrift, Beschlussauszüge als PDF"),
                    m.kettenschritt("Veröffentlichung und Abrechnung", "Sitzungen, Vorlagen und Beschlüsse erscheinen "
                                    "im <a href=\"/insight/\">Bürgerportal</a> und über die "
                                    "<a href=\"/oparl-schnittstelle/\">OParl-Schnittstelle</a>. Sitzungsgeld und "
                                    "Entschädigung rechnen Sie aus der Anwesenheit ab, die Akten gehen an Ihr DMS.",
                                    "Bürgerportal, OParl 1.1, SEPA-Datei oder SAP S/4HANA, E-Akte",
                                    ort="nach Ihrer Freigabe"),
                ],
                produkt="session", bild="session-sitzung",
                spalten=["Schritt", "In mandari Session", "Daraus entsteht"],
                subline="Jeder Schritt Ihres Sitzungsdienstes baut auf dem vorigen auf. Was einmal eingegeben ist, "
                        "tippt niemand ein zweites Mal ab.",
                anchor="bausteine", link_label="Angebot anfragen", link_url="/kontakt/?subject=Session-Angebot",
                note="<p>Ein <a href=\"/ratsinformationssystem/\">Ratsinformationssystem</a> deckt die ganze digitale "
                     "Gremienarbeit ab: das <a href=\"/sitzungsmanagement/\">Sitzungsmanagement</a> der Verwaltung, "
                     "das Gremieninformationssystem für Ratsmitglieder und das "
                     "<a href=\"/buergerinformationssystem/\">Bürgerinformationssystem</a> für die Öffentlichkeit. "
                     "mandari bringt diese Seiten auf einer Plattform zusammen.</p>"
                     "<p>Ihre Sitzungen übertragen, live untertiteln und den Entwurf der Niederschrift aus der Aufnahme "
                     "schreiben lassen: Das leistet <a href=\"/voice/\">mandari Voice</a>, verbunden mit Session oder "
                     "neben Ihrem bisherigen Ratsinformationssystem.</p>",
            ),
            # Muster 5a: zwei Grundsatzentscheidungen, rechts die Eckdaten für die Prüfung
            m.randspalte(
                "Betrieb, den Ihre IT und Ihr Datenschutz mittragen",
                "<p><strong>Deutsches Hosting, DSGVO-konform.</strong> Alle Systeme laufen in deutschen Rechenzentren, "
                "ohne US-Cloud-Anbieter; Hosting und Sicherungen kommen ohne Übermittlung in Drittländer aus. Für Ihre "
                "Prüfung liegen der Mustervertrag zur Auftragsverarbeitung und die vollständige Liste der "
                "Unterauftragsverarbeiter mit ihren Verarbeitungsorten offen; gesichert wird täglich und verschlüsselt in "
                "Falkenstein (Deutschland) und Helsinki (Finnland, EU), mit eigener Instanz auf Wunsch ausschließlich "
                "in Deutschland.</p>"
                "<p><strong>Open Source heißt: keine Anbieterbindung.</strong> Der Quellcode steht unter AGPL-3.0, Ihre "
                "IT kann ihn prüfen. Öffentliches geben Sie über OParl heraus, Beschlüsse, Berichte und Sitzungsgeld "
                "als CSV und JSON, und Sie entscheiden selbst, ob Sie mandari betreiben oder betreiben lassen, "
                "unabhängig vom Anbieter und seinen Preisen.</p>",
                [
                    m.rand_fakten("Für Ihre Prüfung",
                                  ("Verschlüsselung", "Inhalte und Dateien je Kommune, persönliche Angaben je Person "
                                                      "(AES-256-GCM)"),
                                  ("Anmeldung", "Single Sign-on per SAML 2.0 oder OpenID Connect"),
                                  ("Sicherung", "täglich, 30 Tage aufbewahrt"),
                                  ("Datenexport", "OParl, CSV, JSON"), ("Lizenz", "AGPL-3.0")),
                    m.rand_links("Unterlagen", ("Trust Center", "/trust/"), ("Muster-AVV", "/avv/"),
                                 ("Open Source bei mandari", "/open-source/")),
                ],
                subline="Zwei Grundsatzentscheidungen, die Beschaffung und Prüfung einfacher machen.",
                anchor="betrieb",
            ),
            # Muster 8: zwei Wege der Anbindung
            m.vergleich(
                "Zwei Wege zur Anbindung",
                [("Mit OParl-Schnittstelle", "Der schnelle Weg"), ("Ohne OParl-Schnittstelle", "Der begleitete Weg")],
                [
                    ("Ihr RIS", ["spricht bereits OParl, etwa ALLRIS, SessionNet von Somacos oder SD.NET RIM",
                                 "spricht noch kein OParl"]),
                    ("Ablauf", ["OParl-Endpunkt übermitteln, Test-Synchronisation, dann Produktivbetrieb",
                                "Vorbedingungen gemeinsam klären, Gespräche mit dem Anbieter koordinieren, Adapter "
                                "entwickeln – gegebenenfalls mit Förderung"]),
                    ("Dauer", ["typisch 1–2 Wochen", "nach gemeinsamer Klärung"]),
                    ("Erster Schritt", ["<a href=\"/kontakt/?subject=OParl-Anbindung\">Anbindung starten</a>",
                                        "<a href=\"/kontakt/?subject=Custom-Adapter\">Beratung anfragen</a>"]),
                ],
                subline="Entscheidend ist, ob Ihr bestehendes RIS bereits eine OParl-Schnittstelle hat.",
                anchor="anbindung",
            ),
            m.einladung(
                "Pilotkommunen gestalten mit.",
                "Sonderkonditionen, kurze Wege in die Entwicklung und die Übernahme Ihrer Gremien und Personen. Im "
                "Erstgespräch klären wir Anbindbarkeit, Zeitplan und Konditionen.",
                "Erstgespräch vereinbaren", "/kontakt/?subject=Pilot-Kommune#termin",
                link_label="So läuft der Wechsel", link_url="/migration/",
                wege=[("E-Mail", "hello@mandari.de", ""), ("Gespräch", "per Video, am Telefon oder in Münster", ""),
                      ("Für Vergabestellen", "Unterlagen für die Vergabeakte", "/vergabe/"),
                      ("Im Vergleich", "RIS-Vergleich", "/vergleich/")],
            ),
        ],

        # ════════════════════════════════════════════════════════════
        # Unternehmensseiten: /unternehmen/, /karriere/, /presse/, /partner/,
        # /open-source/ — Inhalte in marketing/seeds_unternehmen.py
        # (/ueber-uns/ ist in /unternehmen/ aufgegangen, siehe setup_initial_pages)
        # ════════════════════════════════════════════════════════════
        **get_company_page_definitions(),

        # ════════════════════════════════════════════════════════════
        # /vergabe/ — Unterlagen für Beschaffung und Prüfung (B2G, Sie-Form)
        # ════════════════════════════════════════════════════════════
        "vergabe": [
            ("hero", {
                "badge_text": "", "badge_icon": "", "badge_color": "primary",
                "title": "Unterlagen für", "title_highlight": "Beschaffung und Prüfung",
                "subline": "Alles, was Sie für Markterkundung, Vergabe und Datenschutzprüfung brauchen, an einem Ort und ohne Anfrageformular.",
                "ctas": [cta("Muster-AVV", "/avv/", "file-signature", "primary"),
                         cta("Trust Center", "/trust/", "shield-check", "secondary")],
                "background_color": "primary",
            }),
            # Muster 3: eine Tabelle mit Stand statt 9 + 6 Kärtchen; Single Sign-on steht in der Roadmap
            m.register(
                "Unterlagen für Ihre Vergabeakte",
                [
                    m.gruppe("Datenschutz und Vertrag",
                             m.zeile("Muster-Auftragsverarbeitungsvertrag", "AVV nach Art. 28 DSGVO für Work und Session; "
                                     "unterschriftsreif mit Ihrem Organisationsnamen auf Anfrage", url="/avv/", status="da"),
                             m.zeile("Technische und organisatorische Maßnahmen", "Anlage zum AVV nach Art. 32 DSGVO: "
                                     "Vertraulichkeit, Integrität, Verfügbarkeit, Löschung",
                                     url="https://docs.mandari.de/datenschutz/tom/", ort="auf docs.mandari.de", status="da"),
                             m.zeile("Löschkonzept und Aufbewahrungsfristen", "Fristen je Mandant, auditierter Löschlauf, "
                                     "Betroffenenauskunft, Vernichtung des Schlüssels nach Vertragsende",
                                     url="https://docs.mandari.de/datenschutz/loeschkonzept/", ort="auf docs.mandari.de",
                                     status="da"),
                             m.zeile("Unterauftragsverarbeiter und Infrastruktur", "Unterauftragsverarbeiter mit Standort und Zweck, "
                                     "Infrastruktur, Sicherung und Wiederherstellung", url="/trust/#subprocessors",
                                     ort="im Trust Center", status="da"),
                             m.zeile("Eigenerklärungen und Referenzblatt", "Ausschlussgründe und Eignung; Referenzen "
                                     "getrennt nach angebundenen Datenquellen und Kunden",
                                     url="https://github.com/mandariOSS/mandari/issues/101", ort="Fortschritt im Issue",
                                     status="offen")),
                    m.gruppe("Leistung und Preis",
                             m.zeile("Funktionsübersicht je Modul", "Grundlage Ihrer Leistungsbeschreibung, verfügbare und "
                                     "geplante Funktionen gekennzeichnet", url="/produkte/#funktionen", status="da"),
                             m.zeile("Leistungsbeschreibung je Modul", "Kriterienliste als DOCX und PDF, übernahmefähig in "
                                     "Ihre Vergabeunterlagen", url="https://github.com/mandariOSS/mandari/issues/94",
                                     ort="Fortschritt im Issue", status="offen"),
                             m.zeile("Preisblatt brutto und netto", "alle laufenden, einmaligen und optionalen Positionen, "
                                     "inklusive Session-Staffel und Betreuungsverträgen für den Selbstbetrieb",
                                     url="https://github.com/mandariOSS/mandari/issues/100", ort="Fortschritt im Issue",
                                     status="offen"),
                             m.zeile("Service-Level-Vereinbarung", "Verfügbarkeit, Wartungsfenster, Störungsklassen, "
                                     "Reaktions- und Wiederherstellungszeiten, Gutschriften",
                                     url="https://github.com/mandariOSS/mandari/issues/93", ort="Fortschritt im Issue",
                                     status="offen")),
                    m.gruppe("Sicherheit, Betrieb und Zugänglichkeit",
                             m.zeile("Software-Stückliste (SBOM)", "Komponenten mit Versionen und Lizenzen für Ihre Lizenz- "
                                     "und Schwachstellenprüfung", url="https://docs.mandari.de/entwicklung/sbom/",
                                     ort="auf docs.mandari.de", status="da"),
                             m.zeile("Responsible Disclosure und security.txt", "Meldeweg für Sicherheitslücken nach RFC 9116 "
                                     "mit Reaktionsfristen", url="/sicherheit/disclosure/", status="da"),
                             m.zeile("Betriebsdokumentation, auch für den Selbstbetrieb", "Installation, Konfiguration, Updates, "
                                     "Sicherungen, Monitoring, Quellenanbindung", url="https://docs.mandari.de/betrieb/",
                                     ort="auf docs.mandari.de", status="da"),
                             m.zeile("Erklärung zur Barrierefreiheit", "Konformitätsstand und Feedbackweg; Prüfung nach "
                                     "BITV 2.0 für Session geplant für Q4/2026", url="/barrierefreiheit/", status="da"),
                             m.zeile("Externe Sicherheitsnachweise", "Penetrationstest mit veröffentlichter Zusammenfassung, "
                                     "IT-Grundschutz-Selbstbewertung", url="/trust/#audits", ort="Fahrplan im Trust Center",
                                     stand="Fahrplan", status="offen")),
                ],
                spalten=["Dokument", "Wofür Sie es brauchen", "Stand"],
                subline="Öffentlich, versioniert und ohne Registrierung. Was in Arbeit ist, steht mit seinem Stand in "
                        "derselben Liste.",
                bestand="{da} von {gesamt} liegen vor, {offen} sind in Arbeit.",
                stand="Stand 4. Oktober 2026",
                note="<p>Brauchen Sie ein Dokument früher, liefern wir eine Arbeitsfassung: "
                     "<a href=\"/kontakt/?subject=Vergabe#nachricht\">Nachricht schreiben</a></p>",
                anchor="unterlagen",
            ),
            # Muster 5a: Stichworte im Text, rechts der Ausstieg als kleiner Ablauf
            m.randspalte(
                "Vertragsgrundlagen und Ausstieg",
                "<p><strong>Software.</strong> mandari steht vollständig unter der AGPL-3.0. Die Nutzung der Software "
                "ist lizenzkostenfrei, der Quellcode ist öffentlich. Das ist zugleich Ihre Absicherung gegen "
                "Anbieterausfall: Es braucht kein Software-Escrow, der Code liegt offen auf GitHub.</p>"
                "<p><strong>Betrieb.</strong> Für den Betrieb durch mandari gelten unsere <a href=\"/agb/\">AGB</a> und der "
                "<a href=\"/avv/\">AVV</a>. Vertragsschluss auf Basis Ihrer Vertragsmuster, etwa EVB-IT Cloud, "
                "prüfen wir gern im Einzelfall.</p>"
                "<p><strong>Ausstieg.</strong> Sie erhalten jederzeit einen vollständigen Export Ihrer Daten über OParl, "
                "CSV und JSON. Nach Vertragsende halten wir die Daten 30 Tage als Sicherung vor und löschen sie danach "
                "unwiderruflich, einschließlich des mandantenspezifischen Verschlüsselungsschlüssels.</p>"
                "<p><strong>Rechnungen.</strong> Rechnungen erhalten Sie elektronisch; die Angabe einer Leitweg-ID für "
                "XRechnung ist möglich.</p>",
                [
                    m.rand_ablauf("Ihr Ausstieg, Schritt für Schritt",
                                  ("bis Vertragsende", "vollständiger Export jederzeit: OParl, CSV, JSON"),
                                  ("Vertragsende", "die Daten liegen nur noch in der Sicherung"),
                                  ("+30 Tage", "unwiderrufliche Löschung, auch des Schlüssels Ihres Mandanten")),
                    m.rand_links("Zum Nachlesen", ("AGB", "/agb/"), ("Muster-AVV", "/avv/"),
                                 ("Kündigung und Widerruf", "/kuendigung/")),
                    m.rand_text("<p>Eigene Vertragsmuster prüfen wir mit Ihnen: "
                                "<a href=\"mailto:hello@mandari.de?subject=Vergabe\">hello@mandari.de</a></p>"),
                ],
                anchor="vertragsgrundlagen",
            ),
            m.einladung(
                "Fragen zur Beschaffung?",
                "Wir beantworten Fragebögen, füllen Ihre Formulare aus und stellen Arbeitsfassungen fehlender "
                "Dokumente bereit. Antwort in der Regel innerhalb eines Werktags.",
                "Nachricht schreiben", "/kontakt/?subject=Vergabe#nachricht",
                wege=[("E-Mail", "hello@mandari.de", ""), ("Gespräch", "per Video, am Telefon oder in Münster", ""),
                      ("Für die IT", "Trust Center", "/trust/"), ("Für Verwaltungen", "mandari Session", "/kommunen/")],
            ),
        ],

        # ════════════════════════════════════════════════════════════
        # /roadmap/ — Verbindlichkeitsstufen, Swimlanes je Modul, Compliance, Änderungsprotokoll
        # ════════════════════════════════════════════════════════════
        "roadmap": [
            # Neufassung 26.11.2026 (Sven: „Die Seite ist immer noch unlesbar!“): Register statt Quartalsachse. Die drei
            # Spalten der Achse waren ungleich lang (5, 2, 12 Karten) und ließen am Desktop große Leerflächen; jetzt eine
            # Tabelle je Zeitraum, ein Satz je Vorhaben, Produkt unter dem Titel, Verbindlichkeit in der letzten Spalte.
            ("hero", {
                "badge_text": "", "badge_icon": "", "badge_color": "primary",
                "title": "mandari", "title_highlight": "Roadmap",
                "subline": "Woran wir arbeiten und wann es kommt. Was schon fertig ist, steht in den Releases. Stand "
                           "6. Januar 2027, die nächste Aktualisierung folgt mit mandari 0.17.",
                "subline_secondary": "„Zugesagt“ heißt: Darauf können Sie sich verlassen, auch in einem Angebot. "
                                     "„Geplant“ heißt: Wir arbeiten im genannten Zeitraum daran, Änderungen sind möglich.",
                "ctas": [cta("Meilensteine auf GitHub", "https://github.com/mandariOSS/mandari/milestones", "github", "primary"),
                         cta("Releases", "/releases/", "tag", "secondary")],
                "background_color": "primary",
            }),
            m.register(
                "Was als Nächstes kommt",
                [
                    m.gruppe(
                        "Bis Ende 2026",
                        m.zeile("Pilotbetrieb Work und Bürgerportal",
                                "Erste Kommunen und Fraktionen nutzen mandari Work und das Bürgerportal im Alltag.",
                                url="/kontakt/?subject=Pilot-Kommune", ort="mandari Work und Insight",
                                stand="Zugesagt, 2026"),
                        m.zeile("Barrierefreiheit nach BITV 2.0",
                                "Bedienung mit Screenreader und Tastatur, gute Kontraste, verständliche Formulare. Wir "
                                "bewerten selbst nach BITV 2.0 und veröffentlichen den Prüfbericht.",
                                url="https://github.com/mandariOSS/mandari/issues/44", ort="mandari Session",
                                stand="Zugesagt"),
                        m.zeile("Vergabeunterlagen",
                                "Leistungsbeschreibung je Produkt, Preisblatt, Eigenerklärungen und Referenzblatt. Eine "
                                "erste Fassung ist online.",
                                url="/vergabe/", ort="alle Produkte", stand="Zugesagt"),
                        m.zeile("Ratsinformationssysteme ohne OParl anbinden",
                                "Bietet eine Kommune keine OParl-Schnittstelle, lesen wir ihre öffentlichen Daten "
                                "direkt. SessionNet und ALLRIS laufen, weitere Systeme folgen.",
                                url="https://github.com/mandariOSS/mandari/issues/125", ort="mandari Insight",
                                stand="Geplant, bis 2027"),
                    ),
                    m.gruppe(
                        "2027",
                        m.zeile("Pilotbetrieb Sitzungsdienst",
                                "Erste Verwaltungen führen Sitzungen, Vorlagen, Niederschriften und Beschlusskontrolle "
                                "mit mandari Session.",
                                url="/kontakt/?subject=Pilot-Kommune", ort="mandari Session", stand="Zugesagt, 2027"),
                        m.zeile("Pilotbetrieb mandari Voice",
                                "Erste Kommunen übertragen ihre Sitzungen, untertiteln sie live und lassen die "
                                "Niederschrift entwerfen. Pilotkommunen gesucht.",
                                url="/voice/", ort="mandari Voice", stand="Geplant, 2027"),
                        m.zeile("KI-Entwurf der Niederschrift",
                                "Aus der Aufnahme entsteht über mandari Voice ein Entwurf je Tagesordnungspunkt. Der "
                                "Sitzungsdienst prüft und übernimmt ihn.",
                                url="https://github.com/mandariOSS/mandari/issues/180", ort="mandari Session",
                                stand="Geplant"),
                        m.zeile("Eigener Bereich für Ratsmitglieder",
                                "„Meine Gremien“ zeigt alle Unterlagen der eigenen Gremien, auch die nichtöffentlichen. "
                                "Konten und Leserechte aus dem Mandat sind mit mandari 0.16 da.",
                                url="https://github.com/mandariOSS/mandari/issues/1903", ort="mandari Work und Session",
                                stand="Geplant"),
                        m.zeile("Hybride und digitale Gremiensitzungen",
                                "Sitzungsformat und Live-Cockpit gibt es schon. Es folgen Abstimmung am eigenen Gerät, "
                                "Rednerliste, Saalanzeige und die Anbindung von Videokonferenzen.",
                                url="https://github.com/mandariOSS/mandari/issues/156", ort="mandari Session",
                                stand="Geplant"),
                        m.zeile("Livestream und Video mit Sprungmarken",
                                "Livestream und Aufzeichnungen im Bürgerportal, mit einem Sprung zu jedem "
                                "Tagesordnungspunkt.",
                                url="https://github.com/mandariOSS/mandari/issues/146", ort="mandari Insight",
                                stand="Geplant"),
                        m.zeile("Vollständige Ratsarbeit",
                                "Was der Sitzungsdienst sonst noch braucht: Vorlagenarten mit Nummernkreisen, "
                                "parallele Mitzeichnung, Schwärzung, Räume und elektronische Signatur. Übergabe an die "
                                "E-Akte und Entschädigung nach Regeln sind mit mandari 0.15 da.",
                                url="https://github.com/mandariOSS/mandari/issues/496", ort="mandari Session",
                                stand="Geplant"),
                        m.zeile("Native App für Android und iOS",
                                "Termine, Vorlagen und Benachrichtigungen auf dem Smartphone, später mit Sitzungsmappen "
                                "auch ohne Netz.",
                                url="https://github.com/mandariOSS/mandari/issues/113", ort="mandari Insight",
                                stand="Geplant"),
                        m.zeile("mandari Data: Open-Data-Plattform",
                                "Offene Daten der Kommune an einem Ort, von Tabellen bis Geodaten, mit Anbindung an "
                                "GovData. Die Ratsdaten fließen automatisch ein.",
                                url="https://github.com/mandariOSS/mandari/issues/112", ort="mandari Insight",
                                stand="Geplant"),
                    ),
                    m.gruppe(
                        "Mit Version 1.0",
                        m.zeile("Version 1.0",
                                "Das Ende der Beta: stabile Schnittstellen, eine Service-Level-Vereinbarung und ein "
                                "externes Sicherheitsaudit.",
                                url="https://github.com/mandariOSS/mandari/milestone/4", ort="alle Produkte",
                                stand="Geplant, 2027"),
                        m.zeile("Import aus Bestandssystemen",
                                "Daten aus dem bisherigen System über OParl übernehmen, damit niemand abtippen muss. "
                                "Gremien, Fraktionen und Besetzungen lassen sich schon heute per Tabelle einlesen.",
                                url="https://github.com/mandariOSS/mandari/issues/42", ort="mandari Session",
                                stand="Geplant"),
                        m.zeile("Service-Level-Vereinbarung",
                                "Zugesagte Verfügbarkeit, Wartungsfenster, Reaktions- und Wiederherstellungszeiten und "
                                "Gutschriften bei Ausfällen.",
                                url="https://github.com/mandariOSS/mandari/issues/93", ort="alle Produkte",
                                stand="Geplant"),
                        m.zeile("Externer Penetrationstest",
                                "Eine unabhängige Prüfung von Web, Schnittstellen, Anmeldung und Mandantentrennung. Die "
                                "Zusammenfassung veröffentlichen wir im Trust Center.",
                                url="https://github.com/mandariOSS/mandari/issues/97", ort="alle Produkte",
                                stand="Geplant"),
                    ),
                ],
                spalten=["Vorhaben", "Worum es geht", "Stand"],
                kopfart="ueber",
                subline="Bis zur Version 1.0 liegt unser Schwerpunkt auf dem Sitzungsdienst mit mandari Session. "
                        "Jede Zeile führt zum Vorhaben auf GitHub oder zur passenden Seite.",
                anchor="plan",
            ),
            # Muster 5b: Änderungen als Begriffe (nicht dreimal Register hintereinander)
            m.begriffe(
                "Was sich zuletzt geändert hat",
                [
                    m.begriff("Sicherheit und Lieferkette",
                              "Bis März 2027 zugesagt, mit mandari 0.16 geliefert: strenge Regeln für Skripte im Browser, "
                              "signierte Nachweise an jeder Version und Programmpakete, die sich aus dem Quellcode "
                              "nachbauen lassen.",
                              link_label="Release mandari 0.16.0", link_url="/releases/mandari-0-16-0/"),
                    m.begriff("Sitzungsdienst am Smartphone und Tablet",
                              "Stand früher unter „In Prüfung“ und ist mit mandari 0.16 da: Tagesordnung, Cockpit und "
                              "Freigabe lassen sich unterwegs bedienen."),
                    m.begriff("Single Sign-on für Session",
                              "Mit mandari 0.15 geliefert: Anmeldung über den Identitätsdienst der Verwaltung per SAML 2.0 "
                              "oder OpenID Connect, die Rollen kommen aus den Gruppen dort.",
                              link_label="Release mandari 0.15.0", link_url="/releases/mandari-0-15-0/"),
                    m.begriff("Übergabe an DMS und E-Akte",
                              "Mit mandari 0.15 geliefert, als Teil der vollständigen Ratsarbeit: Akten mit Aktenplan "
                              "und Übergabe per CMIS, xdomea oder WebDAV. Dazu rechnet Session die Entschädigung nach "
                              "Regeln der Hauptsatzung ab und übergibt sie an SAP S/4HANA."),
                    m.begriff("Release-Politik vereinfacht",
                              "Unterstützt wird immer die jüngste Version. Pflegeversionen und Langzeitversionen (LTS) "
                              "gibt es nicht mehr, und eine neue Hauptversion kündigen wir mindestens drei Monate vorher "
                              "an.",
                              link_label="Release- und Support-Politik",
                              link_url="https://docs.mandari.de/entwicklung/release-politik/"),
                    m.begriff("mandari Voice",
                              "Neu auf der Roadmap: Übertragung, Live-Untertitel und Niederschrift als eigenes Produkt, "
                              "in der Pilotphase. Der KI-Entwurf der Niederschrift in Session kommt über Voice.",
                              link_label="mandari Voice ansehen", link_url="/voice/"),
                    m.begriff("Vorlagen in Einfacher Sprache",
                              "Stand früher unter „In Prüfung“ und ist jetzt geliefert: Seit mandari 0.13 zeigt das "
                              "Bürgerportal zu jedem Vorgang eine KI-Kurzfassung und auf Wunsch eine Fassung in "
                              "Einfacher Sprache."),
                    m.begriff("Release-Takt",
                              "Eine neue Version erscheint, sobald ihr Umfang fertig ist und sie in unserem Betrieb läuft, "
                              "etwa alle zwei Wochen."),
                ],
                subline="Stand Januar 2027.",
                anchor="aenderungen",
            ),
            *seeds_vergleich.roadmap_luecken(),
            # Muster 5a: kurze Absätze links, Verweise rechts
            m.randspalte(
                "Was wir bewusst nicht bauen",
                "<p>Einen Windows-Installer gibt es nicht. Für den Selbstbetrieb unterstützen wir Docker Compose unter "
                "Linux.</p>"
                "<p>Sicherheit kostet nichts extra: Zwei-Faktor-Anmeldung, Verschlüsselung und Audit-Log gibt es in "
                "jedem Paket.</p>"
                "<p>Im Bürgerportal und in der App gibt es weder Tracking noch Werbung.</p>"
                "<p>Eine geschlossene Ausgabe wird es nicht geben. mandari Session, Work und Insight bleiben unter "
                "AGPL-3.0.</p>",
                [m.rand_links("Mehr dazu", ("Offener Quellcode", "/open-source/"), ("Trust Center", "/trust/"))],
                anchor="nicht",
            ),
            m.einladung(
                "Fehlt etwas?",
                "Kommunen und Fraktionen, die mandari einsetzen, gestalten die Roadmap mit. Legen Sie ein Issue an, "
                "kommentieren Sie bestehende Vorschläge oder schreiben Sie uns.",
                "Issue erstellen", "https://github.com/mandariOSS/mandari/issues/new",
                link_label="Direkt schreiben", link_url="/kontakt/?subject=Roadmap-Idee",
                wege=[("E-Mail", "hello@mandari.de", ""), ("Nächste Aktualisierung", "mit mandari 0.17", ""),
                      ("Meilensteine", "auf GitHub", "https://github.com/mandariOSS/mandari/milestones"),
                      ("Was geliefert ist", "Releases", "/releases/")],
            ),
        ],

        # ════════════════════════════════════════════════════════════
        # /vergleich/ + /vergleich/mandari-vs-<anbieter>/ — Daten und
        # Aufbau in marketing/seeds_vergleich.py.
        # ════════════════════════════════════════════════════════════
        "vergleich": seeds_vergleich.uebersichtsseite(),
        **{slug: seeds_vergleich.anbieterseite(slug) for slug in seeds_vergleich.ANBIETER},
        # /vergleich/mandari-voice/ + /vergleich/mandari-voice-vs-<anbieter>/ (marketing/seeds_vergleich_voice.py)
        "mandari-voice": seeds_vergleich_voice.uebersichtsseite(),
        **{slug: seeds_vergleich_voice.anbieterseite(slug) for slug in seeds_vergleich_voice.ANBIETER},
    }


def get_legal_definitions() -> dict:
    """Legal-Pages (LegalPage Model) → body_stream StreamField."""

    return {
        # Note: impressum / datenschutz / agb werden hier bewusst NICHT mehr
        # definiert. Die authoritative Fassung dieser Rechtstexte liegt in
        # .legal-content/*.html und wird von `setup_initial_pages` in das
        # RichText-Feld LegalPage.body geseedet (gerendert via
        # marketing/legal_page.html). Ein body_stream-Seed wuerde das
        # Template auf legal_streamfield_page.html umschalten und die
        # authoritative Fassung verdecken.

        # ════════════════════════════════════════════════════════════
        # /quellen/ — Quellennachweise
        # ════════════════════════════════════════════════════════════
        "quellen": [
            ("hero", {
                "badge_text": "Transparenz über Transparenz", "badge_icon": "list-tree", "badge_color": "primary",
                "title": "Quellen-", "title_highlight": "nachweise",
                "subline": "mandari aggregiert öffentliche Daten aus Ratsinformationssystemen deutscher Kommunen. Hier eine vollständige Übersicht aller Quellen, Lizenzen und eingesetzten Standards.",
                "ctas": [], "background_color": "primary",
            }),
            ("richtext_section", {
                "header": hdr(title="Ratsinformationen aus OParl-Schnittstellen"),
                "background": "white",
                "body": "<p>mandari nutzt den offenen Standard <a href=\"https://oparl.org/\" target=\"_blank\" rel=\"noopener\">OParl</a> (Versionen 1.0 und 1.1), um Daten aus den Ratsinformationssystemen deutscher Kommunen strukturiert abzurufen. Es werden ausschließlich öffentlich zugängliche Daten verarbeitet.</p><p>Die jeweilige Kommune bleibt rechtlich verantwortliche Stelle für die bereitgestellten Inhalte. mandari nimmt keine inhaltlichen Veränderungen vor und verlinkt grundsätzlich auf die Originalquelle.</p><p>Wie unser Ingestor die Daten abruft, welche Regeln er einhält und wie Kommunen Kontakt aufnehmen können, steht auf der Seite <a href=\"/ingestor/\">Über unseren Ingestor</a>.</p><p><a href=\"/insight/\">Alle Kommunen im Bürgerportal</a></p>",
            }),
            ("richtext_section", {
                "header": hdr(title="Lizenz der Ratsinformationen"),
                "background": "gray",
                "body": "<p>Die meisten Kommunen stellen ihre OParl-Daten unter einer der folgenden Lizenzen bereit:</p><ul><li><strong>Datenlizenz Deutschland – Zero – Version 2.0</strong> (<a href=\"https://www.govdata.de/dl-de/zero-2-0\" target=\"_blank\" rel=\"noopener\">DL-DE-Zero-2.0</a>)</li><li><strong>CC0 1.0 Universell</strong> (Public Domain)</li><li><strong>CC-BY 4.0</strong></li></ul><p>Falls eine Kommune ihre Daten unter einer einschränkenden Lizenz bereitstellt, indizieren wir nur Metadaten, keinen Volltext.</p>",
            }),
            ("richtext_section", {
                "header": hdr(title="Karten und Geokodierung"),
                "background": "white",
                "body": "<ul><li><strong>OpenStreetMap</strong> (ODbL): Kartenkacheln und Geometrien (<a href=\"https://www.openstreetmap.org/copyright\" target=\"_blank\" rel=\"noopener\">openstreetmap.org/copyright</a>)</li><li><strong>Nominatim</strong> (BSD-2): Geokodierung auf Grundlage der OpenStreetMap-Daten</li><li><strong>Land NRW, Bauleitplanung</strong> (Datenlizenz Deutschland – Namensnennung – 2.0, <a href=\"https://www.govdata.de/dl-de/by-2-0\" target=\"_blank\" rel=\"noopener\">govdata.de/dl-de/by-2-0</a>): amtliche Umringe rechtskräftiger Bebauungspläne; die Quelle steht an jeder Karte</li></ul>",
            }),
            ("richtext_section", {
                "header": hdr(title="KI-Komponenten"),
                "background": "gray",
                "body": "<p>Die KI-Funktionen nutzen zwei Dienste:</p><ul><li><strong>Claude API</strong> (Anthropic, PBC, USA): Zusammenfassungen und Kostenangaben öffentlicher Ratsdokumente im Bürgerportal, als KI-erstellt gekennzeichnet; übermittelt werden nur Texte öffentlicher Dokumente</li><li><strong>Hetzner Inference API</strong> (Hetzner Online GmbH, Deutschland) mit den Sprachmodellen GLM 5.3 (Z.AI, GLM-5.3 License), GLM 5.3 Flash (Z.AI, MIT-Lizenz) und Kolibri 1 (Aleph Alpha, Apache-Lizenz 2.0): KI-Recherche und Ortsangaben im Bürgerportal, KI-Funktionen in mandari Work, dort nur auf Aufruf der Nutzer:innen</li></ul><p>Anthropic verarbeitet weltweit, auch in den USA; Hetzner nur in der EU, in eigenen Rechenzentren, ohne Anfragen und Antworten zu speichern. Die Texterkennung (OCR) läuft auf unseren eigenen Systemen. Ein selbst betriebenes Sprachmodell ist für die geplanten KI-Funktionen im Sitzungsdienst vorgesehen (2027). Alle Unterauftragsverarbeiter mit Zweck und Sitz stehen im <a href=\"/trust/#subprocessors\">Trust Center</a>.</p>",
            }),
            ("richtext_section", {
                "header": hdr(title="Software-Lizenzen"),
                "background": "white",
                "body": "<p>Vollständige Liste aller Tech-Partner und Open-Source-Abhängigkeiten siehe <a href=\"/open-source/#danke\">Open Source: Auf wessen Schultern wir stehen</a>.</p><p>Software Bill of Materials (SBOM) im Format CycloneDX an jedem <a href=\"https://github.com/mandariOSS/mandari/releases\" target=\"_blank\" rel=\"noopener\">GitHub-Release</a>, beschrieben in <a href=\"https://github.com/mandariOSS/mandari/blob/main/DEPENDENCIES.md#st%C3%BCckliste-sbom-je-release\" target=\"_blank\" rel=\"noopener\">DEPENDENCIES.md</a>.</p>",
            }),
            ("disclaimer_box", {
                "icon": "info", "color": "gray",
                "body": "<p>Stand: <strong>Dezember 2026</strong>. Bei Fehlern oder fehlenden Nachweisen: <a href=\"mailto:hello@mandari.de\">hello@mandari.de</a>.</p>",
            }),
        ],
    }


def _release_section(title, body):
    """Abschnitt einer Release-Seite: Zwischenüberschrift + Fließtext (gerendert von blog/release.html)."""
    return ("richtext_section", {"header": hdr(title=title), "background": "white", "body": body})


def get_release_definitions() -> dict:
    """Release-Seiten (blog.ReleasePage) → Meta-Felder + body StreamField.

    Struktur pro Slug: {"meta": {...}, "blocks": [...]}.
    Neue Releases werden hier einfach als weiterer Eintrag ergänzt —
    `setup_initial_pages` legt fehlende ReleasePages unter /releases/ an,
    `refresh_seeded_page <slug> --force` aktualisiert bestehende.

    Release-Seiten erklären eine Version für Laien: was neu ist und für wen, in
    Sie-Form. Technische Update-Hinweise für den Selbstbetrieb und Details zu
    Sicherheitskorrekturen stehen nur in den Release-Notes auf GitHub.
    """

    return {
        # ════════════════════════════════════════════════════════════
        # /releases/mandari-0-16-0/ — mandari 0.16.0, 06.01.2027 (Minor-Release, Meilenstein 0.16)
        # Ab Werk aus und deshalb hier nicht beworben: Push-Mitteilungen, E-Mails zu einem Vorgang, Anmeldelink.
        # Stadtteile nur, wo Flächen geladen sind; eigenes Portal je Kommune nur nach Buchung.
        # „Meine Gremien“ (mandari#1903) folgt später: Mandatskonten öffnen in mandari noch keine Unterlagen.
        # ════════════════════════════════════════════════════════════
        "mandari-0-16-0": {
            "meta": {
                "title": "mandari 0.16.0",
                "version": "0.16.0",
                "release_type": "minor",
                "release_date": "2027-01-06",
                "github_url": "https://github.com/mandariOSS/mandari/releases/tag/v0.16.0",
                "breaking_changes": False,
                "seo_title": "mandari 0.16.0 – Release-Notes",
                "search_description": (
                    "mandari 0.16.0 vom 6. Januar 2027: Vorlagen kommen von selbst in die Fraktionssitzung, das "
                    "Bürgerportal hat Seiten je Thema und Stadtteil, Anmeldung mit Passkey."
                ),
            },
            "blocks": [
                _release_section("Das Wichtigste in Kürze", (
                    "<p>Mit mandari 0.16 begleitet Work eine Vorlage durch alle Gremien: Sie landet von selbst in der "
                    "passenden Fraktionssitzung, und Position und Rede gehen mit, bis im Rat entschieden ist. Im "
                    "Bürgerportal sehen Sie auf einer Seite, was sich bei einem Thema oder in Ihrem Stadtteil tut. "
                    "Verwaltungen vergeben Rechte so fein, wie ihre Aufgaben verteilt sind, und bearbeiten Anträge und "
                    "Anfragen der Fraktionen bis zur Antwort in mandari.</p>"
                    "<p>Dazu melden Sie sich auf Wunsch mit einem Passkey an, ganz ohne Passwort. Vor heiklen Schritten "
                    "fragt mandari noch einmal nach, und bei einer Anmeldung mit einem neuen Gerät bekommen Sie eine "
                    "E-Mail.</p>"
                )),
                _release_section("Für Fraktionen: eine Vorlage, ein Weg", (
                    "<ul>"
                    "<li>Setzt ein Ausschuss eine Vorlage auf die Tagesordnung, schlägt Work sie für die nächste "
                    "Fraktionssitzung davor vor. Sie nehmen sie auf oder lehnen ab, einzeln oder gesammelt.</li>"
                    "<li>Wer im Ausschuss sitzt, bekommt die Aufgabe, eine Position vorzuschlagen. Kommt die Vorlage "
                    "später in den Rat, liegt die bisherige Position mit Begründung schon bereit.</li>"
                    "<li>Recherche, Sitzungsvorbereitung und Fraktionssitzung zeigen denselben Verlauf: wer eingebracht "
                    "hat, wo beraten wurde, was vertagt ist und ob es eine neue Fassung gibt.</li>"
                    "<li>Arbeitet Ihre Verwaltung mit mandari Session, sehen Sie am eigenen Antrag, bei welchem Amt er "
                    "liegt und wann die Antwort kommt.</li>"
                    "<li>E-Mails kommen gebündelt statt einzeln. Sie legen fest, worüber Sie Bescheid bekommen und wann "
                    "Ruhe ist.</li>"
                    "</ul>"
                )),
                _release_section("Für Bürger:innen: näher an der eigenen Frage", (
                    "<ul>"
                    "<li>16 Themen von „Kita und Schule“ bis „Haushalt und Steuern“ haben in jeder Kommune eine eigene "
                    "Seite, mit den nächsten Beratungen und dem, was in den letzten zwei Jahren beschlossen wurde.</li>"
                    "<li>Wo die Stadtteilgrenzen vorliegen, gibt es dieselbe Seite für Ihren Stadtteil, mit Karte und "
                    "den nächsten Sitzungen der Bezirksvertretung.</li>"
                    "<li>„Mitreden“ zeigt die nächsten Sitzungen mit Einwohnerfragestunde. In Nordrhein-Westfalen und "
                    "Niedersachsen steht dort auch, wie Sie eine Anregung an den Rat richten.</li>"
                    "<li>Die Suche versteht ganze Fragen: „Wann wird der Radweg an der Hammer Straße gebaut?“ führt zum "
                    "richtigen Vorgang.</li>"
                    "<li>Wird ein Antrag verwiesen, sagt die Seite, dass noch nichts entschieden ist und was als "
                    "Nächstes kommt. In Münster steht dabei, was die Verwaltung aus dem Antrag gemacht hat.</li>"
                    "</ul>"
                )),
                _release_section("Für Verwaltungen: genau die Rechte, die jemand braucht", (
                    "<ul>"
                    "<li>Rollen bestehen aus 64 einzelnen Rechten und gelten auf Wunsch nur für ein Amt, ein Gremium "
                    "oder eine Mitgliedsgemeinde. So prüft eine Person das Sitzungsgeld, und eine andere ordnet es an. "
                    "Bestehende Rollen behalten ihre Rechte.</li>"
                    "<li>Anträge und Anfragen laufen mit Federführung, Stellungnahmen anderer Ämter, Fristen und "
                    "Antwort an einer Stelle.</li>"
                    "<li>Besonders Sensibles stellen Sie „vertraulich“. Dann sieht es nur, wer dafür benannt ist, auch "
                    "die Administration nicht.</li>"
                    "<li>Einladung, Niederschrift und Beschlussauszug erscheinen in Ihrem Layout: Word-Dokument mit "
                    "Platzhaltern hochladen, fertig.</li>"
                    "<li>Word-, Excel- und PowerPoint-Anlagen öffnen sich im Browser und stehen mit ihren Seiten in der "
                    "Sitzungsmappe.</li>"
                    "<li>Mandatstragende reichen Kilometer, Verdienstausfall und Belege selbst ein.</li>"
                    "<li>Der Sitzungsdienst lässt sich am Smartphone und Tablet vollständig bedienen.</li>"
                    "</ul>"
                )),
                _release_section("Ihre Daten gehören Ihnen", (
                    "<p>Mit dem Gesamtexport nehmen Sie alle Daten Ihrer Organisation in einem Paket mit, kostenlos und "
                    "so oft Sie wollen: jeden Datensatz, alle Dateien im Original, Niederschriften und Beschlüsse als "
                    "PDF/A. Das Format ist offen beschrieben, und Prüfsummen belegen, dass nichts fehlt.</p>"
                )),
                _release_section("Nachprüfbar sicher", (
                    "<p>Jede Version trägt ab jetzt eine signierte Freigabe, und unsere Programmpakete lassen sich aus "
                    "dem offenen Quellcode Bit für Bit nachbauen. Damit kann jede IT-Abteilung selbst prüfen, dass "
                    "bei ihr genau das läuft, was wir veröffentlicht haben.</p>"
                    "<p><strong>In der mandari-Cloud ist das Update schon da.</strong> Sie müssen nichts tun.</p>"
                )),
                _release_section("Alle Änderungen im Detail", (
                    "<p>Die vollständige Liste steht im "
                    "<a href=\"https://github.com/mandariOSS/mandari/blob/main/CHANGELOG.md\">Changelog</a>. "
                    "Wenn Sie mandari selbst betreiben, finden Sie die Hinweise für das Update in den "
                    "<a href=\"https://github.com/mandariOSS/mandari/releases/tag/v0.16.0\">Release-Notes "
                    "auf GitHub</a>.</p>"
                )),
            ],
        },
        # ════════════════════════════════════════════════════════════
        # /releases/mandari-0-15-8/ — mandari 0.15.8, 27.12.2026
        # ════════════════════════════════════════════════════════════
        "mandari-0-15-8": {
            "meta": {
                "title": "mandari 0.15.8",
                "version": "0.15.8",
                "release_type": "patch",
                "release_date": "2026-12-27",
                "github_url": "https://github.com/mandariOSS/mandari/releases/tag/v0.15.8",
                "breaking_changes": False,
                "seo_title": "mandari 0.15.8 – Release-Notes",
                "search_description": (
                    "mandari 0.15.8 vom 27. Dezember 2026: Vorlagen nennen auch frühere Beratungen mit Sitzung und "
                    "Datum, und gemeldet werden nur noch echte Änderungen."
                ),
            },
            "blocks": [
                _release_section("Das Wichtigste in Kürze", (
                    "<p><strong>Auch frühere Beratungen mit Sitzung und Datum.</strong> In einigen Kommunen, etwa in "
                    "Darmstadt, fehlten bei vergangenen Terminen Sitzung und Datum. Jetzt sehen Sie an jeder Vorlage, "
                    "wann welches Gremium sie beraten hat, auch Jahre zurück.</p>"
                    "<p><strong>Nur noch echte Änderungen.</strong> Manche Ratsinformationssysteme liefern dieselbe "
                    "Beratung einmal ausführlich und einmal verkürzt. mandari behält die ausführliche Fassung und "
                    "meldet nur, was sich wirklich geändert hat.</p>"
                    "<p><strong>In der mandari-Cloud ist das Update schon da.</strong> Sie müssen nichts tun, der "
                    "Bestand ist bereits ergänzt.</p>"
                )),
                _release_section("Alle Änderungen im Detail", (
                    "<p>Die vollständige Liste steht im "
                    "<a href=\"https://github.com/mandariOSS/mandari/blob/main/CHANGELOG.md\">Changelog</a>. "
                    "Wenn Sie mandari selbst betreiben, finden Sie die Hinweise für das Update in den "
                    "<a href=\"https://github.com/mandariOSS/mandari/releases/tag/v0.15.8\">Release-Notes "
                    "auf GitHub</a>.</p>"
                )),
            ],
        },
        # ════════════════════════════════════════════════════════════
        # /releases/mandari-0-15-7/ — mandari 0.15.7, 26.12.2026
        # ════════════════════════════════════════════════════════════
        "mandari-0-15-7": {
            "meta": {
                "title": "mandari 0.15.7",
                "version": "0.15.7",
                "release_type": "patch",
                "release_date": "2026-12-26",
                "github_url": "https://github.com/mandariOSS/mandari/releases/tag/v0.15.7",
                "breaking_changes": False,
                "seo_title": "mandari 0.15.7 – Release-Notes",
                "search_description": (
                    "mandari 0.15.7 vom 26. Dezember 2026: Der Weg einer Vorlage durch die Gremien ist vollständiger, "
                    "und Daten aus den Ratsinformationssystemen kommen zuverlässiger an."
                ),
            },
            "blocks": [
                _release_section("Das Wichtigste in Kürze", (
                    "<p><strong>Der ganze Weg einer Vorlage.</strong> Eine vertagte Vorlage steht auf mehreren "
                    "Tagesordnungen. mandari zeigt sie jetzt in jeder dieser Sitzungen, und die Vorlage nennt alle "
                    "Termine. So sehen Fraktionen und Bürger:innen lückenlos, wann worüber beraten wurde.</p>"
                    "<p><strong>Zuverlässigere Daten aus den Kommunen.</strong> Manche Ratsinformationssysteme melden "
                    "Unterlagen für kurze Zeit als gelöscht oder antworten sehr langsam. mandari erkennt beides, "
                    "behält die Unterlagen und liest auch lange Listen bis zum Ende.</p>"
                    "<p><strong>Klare Uhrzeiten.</strong> Hat die Kommune kein Ende einer Sitzung angegeben, steht "
                    "dort nur noch der Beginn statt „bis 23:59 Uhr“.</p>"
                    "<p><strong>In der mandari-Cloud ist das Update schon da.</strong> Sie müssen nichts tun. Der "
                    "Bestand wird in den Tagen nach dem Update Kommune für Kommune ergänzt.</p>"
                )),
                _release_section("Alle Änderungen im Detail", (
                    "<p>Die vollständige Liste steht im "
                    "<a href=\"https://github.com/mandariOSS/mandari/blob/main/CHANGELOG.md\">Changelog</a>. "
                    "Wenn Sie mandari selbst betreiben, finden Sie die Hinweise für das Update in den "
                    "<a href=\"https://github.com/mandariOSS/mandari/releases/tag/v0.15.7\">Release-Notes "
                    "auf GitHub</a>.</p>"
                )),
            ],
        },
        # ════════════════════════════════════════════════════════════
        # /releases/mandari-0-15-6/ — mandari 0.15.6, 24.12.2026
        # ════════════════════════════════════════════════════════════
        "mandari-0-15-6": {
            "meta": {
                "title": "mandari 0.15.6",
                "version": "0.15.6",
                "release_type": "patch",
                "release_date": "2026-12-24",
                "github_url": "https://github.com/mandariOSS/mandari/releases/tag/v0.15.6",
                "breaking_changes": False,
                "seo_title": "mandari 0.15.6 – Release-Notes",
                "search_description": (
                    "mandari 0.15.6 vom 24. Dezember 2026: Sicherheitspatch für die Ende-zu-Ende-Verschlüsselung "
                    "in mandari Work. Sie müssen nichts tun."
                ),
            },
            "blocks": [
                _release_section("Das Wichtigste in Kürze", (
                    "<p><strong>Ende-zu-Ende-Verschlüsselung auf dem neuesten Stand.</strong> mandari Work "
                    "verschlüsselt Kommentare auf Wunsch so, dass nur die Mitglieder Ihrer Organisation sie lesen. "
                    "mandari 0.15.6 bringt den Baustein dafür auf die aktuelle Fassung. In der alten waren "
                    "Sicherheitslücken bekannt geworden, die ein manipulierter Server beim Bestätigen von Personen "
                    "hätte ausnutzen können.</p>"
                    "<p><strong>In der mandari-Cloud ist das Update schon da.</strong> Sie müssen nichts tun und "
                    "nichts neu einrichten, und an der Bedienung ändert sich nichts.</p>"
                    "<p><strong>Für eigene Installationen.</strong> Spielen Sie das Update zeitnah ein, wenn Ihre "
                    "Organisation die Ende-zu-Ende-Verschlüsselung nutzt. Es bringt keine Änderungen an der "
                    "Datenbank und keine neuen Einstellungen mit.</p>"
                )),
                _release_section("Alle Änderungen im Detail", (
                    "<p>Die vollständige Liste steht im "
                    "<a href=\"https://github.com/mandariOSS/mandari/blob/main/CHANGELOG.md\">Changelog</a>. "
                    "Wenn Sie mandari selbst betreiben, finden Sie die Hinweise für das Update in den "
                    "<a href=\"https://github.com/mandariOSS/mandari/releases/tag/v0.15.6\">Release-Notes "
                    "auf GitHub</a>.</p>"
                )),
            ],
        },
        # ════════════════════════════════════════════════════════════
        # /releases/mandari-0-15-5/ — mandari 0.15.5, 23.12.2026
        # ════════════════════════════════════════════════════════════
        "mandari-0-15-5": {
            "meta": {
                "title": "mandari 0.15.5",
                "version": "0.15.5",
                "release_type": "patch",
                "release_date": "2026-12-23",
                "github_url": "https://github.com/mandariOSS/mandari/releases/tag/v0.15.5",
                "breaking_changes": False,
                "seo_title": "mandari 0.15.5 – Release-Notes",
                "search_description": (
                    "mandari 0.15.5 vom 23. Dezember 2026: Sicherheitspatch mit aktualisierten Bausteinen. Neue "
                    "Funktionen gibt es keine, und Sie müssen nichts tun."
                ),
            },
            "blocks": [
                _release_section("Das Wichtigste in Kürze", (
                    "<p><strong>Zwei Bausteine auf dem neuesten Stand.</strong> mandari 0.15.5 bringt die Bausteine "
                    "für Vektorbilder und für die Datenbank auf ihre aktuellen Fassungen. In den alten waren "
                    "Sicherheitslücken bekannt geworden. Nach unserer Prüfung war mandari davon nicht "
                    "betroffen, weil es die fehlerhaften Teile nicht benutzt.</p>"
                    "<p><strong>In der mandari-Cloud ist das Update schon da.</strong> Sie müssen nichts tun, "
                    "und an der Bedienung ändert sich nichts.</p>"
                    "<p><strong>Für eigene Installationen.</strong> Das Update bringt keine Änderungen an der "
                    "Datenbank und keine neuen Einstellungen mit.</p>"
                )),
                _release_section("Alle Änderungen im Detail", (
                    "<p>Die vollständige Liste steht im "
                    "<a href=\"https://github.com/mandariOSS/mandari/blob/main/CHANGELOG.md\">Changelog</a>. "
                    "Wenn Sie mandari selbst betreiben, finden Sie die Hinweise für das Update in den "
                    "<a href=\"https://github.com/mandariOSS/mandari/releases/tag/v0.15.5\">Release-Notes "
                    "auf GitHub</a>.</p>"
                )),
            ],
        },
        # ════════════════════════════════════════════════════════════
        # /releases/mandari-0-15-4/ — mandari 0.15.4, 17.12.2026
        # ════════════════════════════════════════════════════════════
        "mandari-0-15-4": {
            "meta": {
                "title": "mandari 0.15.4",
                "version": "0.15.4",
                "release_type": "patch",
                "release_date": "2026-12-17",
                "github_url": "https://github.com/mandariOSS/mandari/releases/tag/v0.15.4",
                "breaking_changes": False,
                "seo_title": "mandari 0.15.4 – Release-Notes",
                "search_description": (
                    "mandari 0.15.4 vom 17. Dezember 2026: Support-Anfragen aus mandari Work landen direkt im "
                    "Ticketsystem des Support-Teams, die Antwort kommt per E-Mail."
                ),
            },
            "blocks": [
                _release_section("Das Wichtigste in Kürze", (
                    "<p><strong>Ihre Support-Anfrage landet direkt beim Team.</strong> Was Sie in mandari Work "
                    "unter „Hilfe &amp; Support“ schreiben, übernimmt das Support-Team in sein Ticketsystem, samt "
                    "Anhängen und dem bisherigen Verlauf. Am Ticket in Work sehen Sie die Nummer, unter der es "
                    "bearbeitet wird.</p>"
                    "<p><strong>Antworten per E-Mail.</strong> Die Antwort kommt per E-Mail. Sie antworten einfach "
                    "darauf, und Ihre Nachricht landet wieder im selben Ticket, auch wenn Sie gerade nicht in Work "
                    "angemeldet sind.</p>"
                    "<p><strong>Für eigene Installationen.</strong> Wer mandari selbst betreibt, kann Support-Tickets "
                    "über die Provisioning-Schnittstelle an ein eigenes Ticketsystem übergeben. Ohne den neuen "
                    "Schalter bleibt alles wie bisher.</p>"
                )),
                _release_section("Alle Änderungen im Detail", (
                    "<p>Die vollständige Liste steht im "
                    "<a href=\"https://github.com/mandariOSS/mandari/blob/main/CHANGELOG.md\">Changelog</a>. "
                    "Wenn Sie mandari selbst betreiben, finden Sie die Hinweise für das Update in den "
                    "<a href=\"https://github.com/mandariOSS/mandari/releases/tag/v0.15.4\">Release-Notes "
                    "auf GitHub</a>.</p>"
                )),
            ],
        },
        # ════════════════════════════════════════════════════════════
        # /releases/mandari-0-15-3/ — mandari 0.15.3, 13.12.2026
        # ════════════════════════════════════════════════════════════
        "mandari-0-15-3": {
            "meta": {
                "title": "mandari 0.15.3",
                "version": "0.15.3",
                "release_type": "patch",
                "release_date": "2026-12-13",
                "github_url": "https://github.com/mandariOSS/mandari/releases/tag/v0.15.3",
                "breaking_changes": False,
                "seo_title": "mandari 0.15.3 – Release-Notes",
                "search_description": (
                    "mandari 0.15.3 vom 13. Dezember 2026: Die Suche filtert nach Stand und Gremium, versteht "
                    "Zeiträume und Namen und findet zusammengesetzte Wörter. Dazu die Fraktion an der Person in "
                    "der OParl-Schnittstelle."
                ),
            },
            "blocks": [
                _release_section("Das Wichtigste in Kürze", (
                    "<p><strong>Filtern nach Stand und Gremium.</strong> Die Suche im Bürgerportal zeigt zu jeder "
                    "Anfrage, wie viele Vorgänge beschlossen, abgelehnt oder vertagt sind und in welchen Gremien "
                    "sie beraten wurden. Ein Klick genügt, und die Liste zeigt nur noch, was Sie suchen. Die "
                    "Recherche in mandari Work zählt die Treffer ebenfalls nach ihrem Stand.</p>"
                    "<p><strong>Die Suche versteht, was Sie meinen.</strong> Schreiben Sie „Radweg seit 2024“, "
                    "„März 2025“ oder „letztes Jahr“, wird daraus ein Zeitraum. Der Name eines Ratsmitglieds holt "
                    "seine Vorgänge nach vorn. Beides steht sichtbar über der Liste, und Sie können es mit einem "
                    "Klick wieder abwählen.</p>"
                    "<p><strong>Zusammengesetzte Wörter.</strong> Wer nach „Satzung“ sucht, findet auch die "
                    "„Haushaltssatzung“, „Schule“ findet die „Grundschule“, „Lärm“ die „Lärmschutzwand“. mandari "
                    "kennt die zusammengesetzten Wörter, die in Vorlagen und Protokollen häufig sind.</p>"
                    "<p><strong>Die Fraktion an der Person.</strong> Viele Ratsinformationssysteme führen "
                    "Fraktionen nicht als eigenes Gremium. Die offene Schnittstelle nach OParl nennt jetzt bei "
                    "jedem Ratsmitglied die Fraktion samt Quelle. Wer die Ratsdaten weiterverwendet, muss sie "
                    "nicht mehr selbst zusammensuchen.</p>"
                    "<p><strong>Bessere Texte aus Dokumenten.</strong> mandari erkennt Texte, die beim Auslesen "
                    "einer PDF schiefgegangen sind, etwa Zeichensalat oder fast leere Seiten, und liest diese "
                    "Dokumente neu. Die Suche findet dadurch mehr.</p>"
                )),
                _release_section("Alle Änderungen im Detail", (
                    "<p>Die vollständige Liste steht im "
                    "<a href=\"https://github.com/mandariOSS/mandari/blob/main/CHANGELOG.md\">Changelog</a>. "
                    "Wenn Sie mandari selbst betreiben, finden Sie die Hinweise für das Update in den "
                    "<a href=\"https://github.com/mandariOSS/mandari/releases/tag/v0.15.3\">Release-Notes "
                    "auf GitHub</a>.</p>"
                )),
            ],
        },
        # ════════════════════════════════════════════════════════════
        # /releases/mandari-0-15-2/ — mandari 0.15.2, 12.12.2026
        # ════════════════════════════════════════════════════════════
        "mandari-0-15-2": {
            "meta": {
                "title": "mandari 0.15.2",
                "version": "0.15.2",
                "release_type": "patch",
                "release_date": "2026-12-12",
                "github_url": "https://github.com/mandariOSS/mandari/releases/tag/v0.15.2",
                "breaking_changes": False,
                "seo_title": "mandari 0.15.2 – Release-Notes",
                "search_description": (
                    "mandari 0.15.2 vom 12. Dezember 2026: Beschlusskontrolle für jede Kommune, offene Daten mit "
                    "der Lizenz der Kommune, Passwörter mit Argon2id und die Anmeldung für die mandari App."
                ),
            },
            "blocks": [
                _release_section("Das Wichtigste in Kürze", (
                    "<p><strong>Beschlusskontrolle für jede Kommune.</strong> Viele Ratsinformationssysteme nennen "
                    "das Ergebnis einer Abstimmung nur als Text, etwa „einstimmig beschlossen“ oder „vertagt“. "
                    "mandari liest daraus das Ergebnis ab und kennzeichnet es als abgeleitet. Ihre Fraktion sieht "
                    "in mandari Work damit die Beschlüsse ihrer Kommune, auch wenn die Verwaltung nicht mit mandari "
                    "arbeitet. Allein in den angebundenen Kommunen sind das über eine halbe Million "
                    "Tagesordnungspunkte mit Ergebnis.</p>"
                    "<p><strong>Offene Daten mit der Lizenz der Kommune.</strong> Der Datenkatalog nach "
                    "DCAT-AP.de führt die Ratsdaten einer Kommune, sobald die Kommune selbst eine offene Lizenz "
                    "dafür erklärt hat, mit Verweis auf ihre Erklärung. Der Katalog besteht die offizielle "
                    "Prüfung nach DCAT-AP.de und ist bereit für Datenportale wie GovData.</p>"
                    "<p><strong>Mehr Schutz für Ihr Konto.</strong> Neue und geänderte Passwörter speichert "
                    "mandari mit Argon2id. Schalten Sie den zweiten Faktor ab oder setzen Sie Ihr Passwort per Link "
                    "neu, enden alle anderen Sitzungen sofort.</p>"
                    "<p><strong>Bereit für die mandari App.</strong> Die kommende App meldet sich mit Ihrem "
                    "mandari-Konto an, mit dem gleichen Schutz wie im Browser.</p>"
                )),
                _release_section("Alle Änderungen im Detail", (
                    "<p>Die vollständige Liste steht im "
                    "<a href=\"https://github.com/mandariOSS/mandari/blob/main/CHANGELOG.md\">Changelog</a>. "
                    "Wenn Sie mandari selbst betreiben, finden Sie die Hinweise für das Update in den "
                    "<a href=\"https://github.com/mandariOSS/mandari/releases/tag/v0.15.2\">Release-Notes "
                    "auf GitHub</a>.</p>"
                )),
            ],
        },
        # ════════════════════════════════════════════════════════════
        # /releases/mandari-0-15-1/ — mandari 0.15.1, 12.12.2026
        # ════════════════════════════════════════════════════════════
        "mandari-0-15-1": {
            "meta": {
                "title": "mandari 0.15.1",
                "version": "0.15.1",
                "release_type": "patch",
                "release_date": "2026-12-12",
                "github_url": "https://github.com/mandariOSS/mandari/releases/tag/v0.15.1",
                "breaking_changes": False,
                "seo_title": "mandari 0.15.1 – Release-Notes",
                "search_description": (
                    "mandari 0.15.1 vom 12. Dezember 2026: Der Filter „Art“ in der Suche findet auch Anfragen "
                    "ohne eigene Vorlage, und der Filter „Zeitraum“ zählt jeden Zeitraum richtig."
                ),
            },
            "blocks": [
                _release_section("Das Wichtigste in Kürze", (
                    "<p>Manche Kommunen veröffentlichen Anfragen nicht als Vorlage, sondern nur als Punkt der "
                    "Tagesordnung, mit der Anfrage als Anlage. Der Filter „Art“ in der Suche findet diese Anfragen "
                    "jetzt mit: Wählen Sie zum Beispiel „Große Anfragen“, erscheinen sie unter ihrer Sitzung. Die "
                    "Zahlen beim Filter „Zeitraum“ zählen außerdem jeden Zeitraum, nicht nur den gewählten.</p>"
                    "<p>Wenn Sie mandari selbst betreiben, behebt 0.15.1 außerdem drei Fehler im Betrieb: das "
                    "Update des Schlüsseltresors, den Neuaufbau der Suche hinter einem Verbindungspool und kurze "
                    "Schreibpausen der Suche beim Neustart. Fehlt die Einstellung für den Entwicklungsmodus, bleibt "
                    "er jetzt aus.</p>"
                )),
                _release_section("Alle Änderungen im Detail", (
                    "<p>Die vollständige Liste steht im "
                    "<a href=\"https://github.com/mandariOSS/mandari/blob/main/CHANGELOG.md\">Changelog</a>. "
                    "Wenn Sie mandari selbst betreiben, finden Sie die Hinweise für das Update in den "
                    "<a href=\"https://github.com/mandariOSS/mandari/releases/tag/v0.15.1\">Release-Notes "
                    "auf GitHub</a>.</p>"
                )),
            ],
        },
        # ════════════════════════════════════════════════════════════
        # /releases/mandari-0-15-0/ — mandari 0.15.0, 12.12.2026 (Minor-Release, Meilenstein 0.15)
        # Funktionen hinter Schaltern des Betriebs (Suche nach Bedeutung, DCAT-Katalog) und solche, die die
        # Organisation erst einrichtet (eigene Ordner als KI-Quelle, Anfragen per Weiterleitung), stehen mit
        # diesem Vorbehalt da. Sicherheitskorrekturen nur allgemein, die Advisories sind noch privat.
        # ════════════════════════════════════════════════════════════
        "mandari-0-15-0": {
            "meta": {
                "title": "mandari 0.15.0",
                "version": "0.15.0",
                "release_type": "minor",
                "release_date": "2026-12-12",
                "github_url": "https://github.com/mandariOSS/mandari/releases/tag/v0.15.0",
                "breaking_changes": False,
                "seo_title": "mandari 0.15.0 – Release-Notes",
                "search_description": (
                    "mandari 0.15.0 vom 12. Dezember 2026: Teilen über Organisationsgrenzen, Kalenderabgleich, "
                    "Ende-zu-Ende-Verschlüsselung und Single Sign-on für Session."
                ),
            },
            "blocks": [
                _release_section("Das Wichtigste in Kürze", (
                    "<p>Mit mandari 0.15 reicht Ihre Arbeit über die eigene Organisation hinaus. Fraktionen teilen "
                    "Dokumente mit Koalitionspartnern, einzelnen Personen oder der ganzen Partei, Termine stehen "
                    "direkt in Ihrem Kalenderprogramm, und vertrauliche Diskussionen verschlüsseln Sie auf Wunsch "
                    "Ende-zu-Ende. Verwaltungen melden sich mit ihrem eigenen Identitätsdienst an, legen Akten in "
                    "ihrem DMS ab und buchen Entschädigungen direkt im Finanzverfahren.</p>"
                    "<p>Darunter liegt ein neues Fundament: Inhalte, Titel und Dateien jeder Organisation liegen "
                    "verschlüsselt, persönliche Angaben mit einem eigenen Schlüssel je Person. Wird eine Person "
                    "gelöscht, wird ihr Schlüssel vernichtet. Nach spätestens sieben Tagen sind ihre Daten dann auch "
                    "in allen Sicherungen unlesbar, die nach der Umstellung entstanden sind.</p>"
                )),
                _release_section("Für Fraktionen: Zusammenarbeit ohne Grenzen", (
                    "<ul>"
                    "<li>Dokumente und Ordner teilen Sie mit anderen Organisationen zum Lesen, Kommentieren oder "
                    "Bearbeiten. Die Stufe ändern Sie jederzeit, und entziehen Sie eine Freigabe, endet auch eine "
                    "laufende Bearbeitung sofort.</li>"
                    "<li>Eine Freigabe erreicht auf Wunsch nur eine einzelne Person einer anderen Organisation, "
                    "über ihre E-Mail-Adresse.</li>"
                    "<li>Koalitionen gründen Sie selbst: Partner einladen, einmal teilen, alle sehen es. Wer "
                    "austritt, verliert den Zugriff sofort.</li>"
                    "<li>Mit der ganzen Partei oder dem Landesverband teilen Sie zum Lesen oder Kommentieren. Dafür "
                    "bestätigen wir einmal die Parteizugehörigkeit Ihrer Organisation.</li>"
                    "<li>Ob Organisationen Ihrer Partei Sie beim Teilen finden, entscheiden Sie in den "
                    "Einstellungen.</li>"
                    "<li>Die Dokumente arbeiten wie ein Cloud-Speicher: Menü an jeder Zeile, Ordner per Ziehen und "
                    "Ablegen, mehrere Dokumente auf einmal verschieben. Der Papierkorb leert sich auf Wunsch nach 30 "
                    "Tagen oder drei Monaten von selbst.</li>"
                    "<li>Vorlagen holen Sie über Suche und Filter in die Tagesordnung der Fraktionssitzung, auch "
                    "solche ohne Ratssitzung.</li>"
                    "</ul>"
                )),
                _release_section("Termine, die überall stimmen", (
                    "<ul>"
                    "<li>Ihr Kalender in Work gleicht sich in beide Richtungen ab, über CalDAV mit iPhone, Thunderbird, "
                    "DAVx⁵ und anderen Kalenderprogrammen. Was Sie dort anlegen oder ändern, steht auch in "
                    "mandari.</li>"
                    "<li>Terminumfragen erreichen Gäste ohne Konto über einen Link. Gäste sehen nur diese Umfrage, "
                    "nie die Namen oder Antworten Ihrer Mitglieder.</li>"
                    "<li>Ob die Antworten der anderen sofort, erst nach der eigenen Antwort oder erst nach der Frist "
                    "sichtbar sind, legen Sie beim Anlegen fest.</li>"
                    "</ul>"
                )),
                _release_section("Gemeinsam, in Echtzeit", (
                    "<p>Offene Seiten zeigen Änderungen anderer, ohne dass jemand neu lädt: Aufgaben, Dokumente, "
                    "Sitzungen und Vorlagen bleiben von selbst auf dem Stand. Unter dem Titel einer "
                    "Fraktionssitzung, eines Termins oder einer Sitzung steht „Gerade hier“ mit den Namen der "
                    "Kolleg:innen, die die Seite offen haben. Füllt jemand dasselbe Formular aus wie Sie, sehen Sie "
                    "„… bearbeitet das gerade auch.“ So entsteht keine doppelte Arbeit.</p>"
                )),
                _release_section("Vertrauliches bleibt vertraulich", (
                    "<ul>"
                    "<li><strong>Ende-zu-Ende-Verschlüsselung:</strong> Schaltet Ihre Organisation sie ein, "
                    "verschlüsselt Ihr Browser Kommentare an Aufgaben und Dokumenten sowie die Diskussion am "
                    "Tagesordnungspunkt. Der Server speichert nur Geheimtext; lesen können ihn allein die Mitglieder "
                    "auf ihren Geräten. Mitglieder bestätigen einander per Emoji-Vergleich, eine "
                    "Wiederherstellungs-Passphrase bringt frühere Beiträge auf ein neues Gerät.</li>"
                    "<li><strong>Verschlüsselte Organisationsdaten:</strong> Titel, Texte und Dateien Ihrer "
                    "Organisation liegen mit ihrem eigenen Schlüssel verschlüsselt, in Work wie in Session, "
                    "Anlagen und Sitzungsmappen eingeschlossen.</li>"
                    "<li><strong>Löschen per Schlüssel:</strong> Persönliche Angaben verschlüsselt mandari mit einem "
                    "Schlüssel je Person, der getrennt in einem eigenen Schlüsseltresor liegt. Wird die Person "
                    "gelöscht, wird ihr Schlüssel vernichtet.</li>"
                    "<li><strong>Volle Kontrolle über verbundene Anwendungen:</strong> Unter „Verbundene "
                    "Anwendungen“ sehen Sie, wann eine Anwendung zuletzt in Ihrem Namen zugegriffen und was sie "
                    "abgerufen hat. Passt etwas nicht, widerrufen Sie den Zugang mit einem Klick.</li>"
                    "</ul>"
                )),
                _release_section("Recherche mit Belegen", (
                    "<ul>"
                    "<li>„Mit KI recherchieren“ steht in Work direkt neben „Suchen“. Sie sehen, wie die Recherche "
                    "Vorgänge sucht und liest, die Antwort nennt ihre Fundstellen, und Rückfragen stellen Sie im "
                    "selben Verlauf. Zu jeder Vorlage gibt es „Fragen zu dieser Vorlage“.</li>"
                    "<li>Fragen an die Ratsdaten und Antwortentwürfe nennen ihre Fundstellen als Fußnoten. Die "
                    "Belegprüfung zeigt, welche Absätze belegt sind und welche Sie prüfen sollten.</li>"
                    "<li>Die Schreibhilfe im Editor antwortet auf Wunsch aus den Ratsdaten und macht daraus einen "
                    "Änderungsvorschlag mit Quellen, über den Sie entscheiden.</li>"
                    "<li>Ist Ihre Fraktion im Ratsinformationssystem hinterlegt, kennt die KI auch Ihre eigenen "
                    "öffentlichen Anträge und Anfragen zum Thema.</li>"
                    "<li>Die neue Auswertung zeigt, zu welchen Themen Bürger- und Presseanfragen kommen und wo die "
                    "Ratsdaten nicht reichen.</li>"
                    "<li>Mit Einrichtung: Ordner mit Wahlprogramm oder Positionspapieren geben Sie als Quelle für "
                    "Entwürfe frei, sobald Ihre KI dafür zugelassen ist. Und Bürger- und Presseanfragen leiten Sie "
                    "aus Ihrem Mailprogramm weiter, sobald der Eingang für Ihre Organisation eingerichtet ist.</li>"
                    "</ul>"
                )),
                _release_section("Eine Suche, die versteht", (
                    "<p>Suchen Sie nach „Radwege an Schulen“, findet mandari auch Vorlagen, die es anders sagen, "
                    "etwa „Sichere Schulwege für den Fahrradverkehr“. Die Suche nach Bedeutung liest den Text der "
                    "Dokumente, findet einzelne Tagesordnungspunkte und zeigt zu jedem Vorgang ähnliche Vorgänge. "
                    "Ihre Suchanfrage verlässt dabei unseren Betrieb nicht.</p>"
                    "<p>Dazu kommt in Work eine Suche über Ihre eigenen Inhalte: Mit Strg K finden Sie Dokumente "
                    "samt hochgeladener Dateien, Aufgaben, interne Sitzungen mit Protokollen, Notizen, Kommentare und "
                    "Termine, zusammen mit den Ratsdaten. Sie sehen nur, was Sie auch öffnen dürfen, und der "
                    "Suchindex liegt mit dem Schlüssel Ihrer Organisation verschlüsselt. Beide schalten wir "
                    "im Bürgerportal und in Work schrittweise ein.</p>"
                    "<p>Schon jetzt versteht die Suche, was Sie meinen: „Anträge Radweg“ zeigt nur Anträge, ein "
                    "genanntes Gremium, eine Jahreszahl oder ein Stadtteil ordnen die Treffer, und eine "
                    "Vorlagennummer mitten im Satz holt den Vorgang nach oben.</p>"
                )),
                _release_section("Für Verwaltungen: mandari Session", (
                    "<ul>"
                    "<li><strong>Single Sign-on:</strong> Ihre Beschäftigten melden sich über Ihren Identitätsdienst "
                    "an, per SAML 2.0 oder OpenID Connect, etwa mit Entra ID, Keycloak, ADFS oder dem Dienst Ihres "
                    "Rechenzentrums. Die Rollen kommen aus den Gruppen dort, eingerichtet wird in den Einstellungen, "
                    "ohne Programmierung.</li>"
                    "<li><strong>Ablage und E-Akte:</strong> Jede Vorlage, Sitzung und jedes Gremium hat seine Akte, "
                    "mit Aktenzeichen aus Ihrem Aktenplan. Mit dem Abschluss gehen die Dokumente an Ihr DMS, per "
                    "CMIS, xdomea oder WebDAV.</li>"
                    "<li><strong>Vorlagen wie in Word:</strong> Der Text einer Vorlage entsteht auf den Seiten Ihrer "
                    "Hausvorlage, mit Briefkopf, Infoblock und Beratungsfolge. Die Freigabe prüft, ob alle "
                    "Pflichtabschnitte gefüllt sind.</li>"
                    "<li><strong>Entschädigung nach Ihrer Hauptsatzung:</strong> Neben dem Sitzungsgeld rechnet "
                    "Session Wegepauschale, Fahrtkosten, Verdienstausfall, Kinderbetreuung und Pflege nach Regeln "
                    "ab, die Sie aus Hauptsatzung und Landesrecht übernehmen. Die genehmigten Beträge gehen auf "
                    "Knopfdruck an SAP S/4HANA.</li>"
                    "<li><strong>Rollen für die ganze Verwaltung:</strong> Sitzungsdienst, Dezernat, Büro der "
                    "Verwaltungsleitung, Amtsleitung und Kämmerei sind mitgeliefert. Rechte lassen sich auf eine "
                    "Körperschaft, ein Gremium oder ein Amt beschränken.</li>"
                    "<li>Fraktionen reichen ihre Anträge auch dann digital ein, wenn Ihre Verwaltung mandari "
                    "Session in einer eigenen Installation betreibt.</li>"
                    "</ul>"
                )),
                _release_section("Im Bürgerportal", (
                    "<ul>"
                    "<li>Die Seite einer laufenden Sitzung bleibt von selbst auf dem Stand: welcher "
                    "Tagesordnungspunkt gerade beraten wird, welche Ergebnisse und Beschlüsse feststehen.</li>"
                    "<li>Wird eine Sitzung übertragen, führt der Knopf „Live-Übertragung“ direkt zur Live-Seite. Das "
                    "gibt es bisher in ersten Kommunen.</li>"
                    "<li>KI-Assistenten nutzen alle Formulare des Bürgerportals. Abschicken, was Ihre Daten "
                    "enthält, müssen Sie selbst.</li>"
                    "</ul>"
                )),
                _release_section("Offen für andere Programme", (
                    "<p>Eigene Anwendungen lesen jetzt auch Anträge, Fraktionssitzungen, Aufgaben und Termine aus "
                    "Work, mit denselben Rechten wie in mandari. Jeder Zugriff steht im Prüfprotokoll, und ein "
                    "Beispiel einer eigenen Fraktions-App liegt im Quellcode bei.</p>"
                    "<p>Für offene Daten bringt mandari einen Katalog nach DCAT-AP.de mit einer Schnittstelle, die "
                    "Datenportale wie CKAN verstehen. Er ist in der Installation einschaltbar; die Anbindung an die "
                    "Datenportale folgt.</p>"
                    "<p>Die bisherige Fraktions-API unter <code>/api/public/v1/</code> hat einen Nachfolger mit "
                    "demselben Token und bleibt mindestens bis zum 30. Juni 2027 erreichbar.</p>"
                )),
                _release_section("Sicherheit und Betrieb", (
                    "<p>mandari 0.15 schließt mehrere Sicherheitslücken aus unserer laufenden Prüfung. Eine "
                    "Ausnutzung ist uns nicht bekannt. Wenn Sie mandari selbst betreiben, aktualisieren Sie bitte "
                    "zügig. Im Browser läuft mandari jetzt ganz ohne eingebettete Skripte, die strenge "
                    "Sicherheitsregeln des Browsers greifen damit überall.</p>"
                    "<p>Im Selbstbetrieb gehört der Schlüsseltresor in eine eigene Datenbank, getrennt von den "
                    "Sicherungen der übrigen Daten. Die Suche nach Bedeutung läuft mit pgvector und einem "
                    "Einbettungsdienst in Ihrem eigenen Betrieb. Neu sind außerdem die Wiederherstellung auf einen "
                    "Zeitpunkt aus einem S3-Speicher, ein Prüfbefehl für alle Anbindungen und ein Helm-Chart auf "
                    "dem Stand von Docker Compose.</p>"
                )),
                _release_section("Alle Änderungen im Detail", (
                    "<p>Die vollständige Liste steht im "
                    "<a href=\"https://github.com/mandariOSS/mandari/blob/main/CHANGELOG.md\">Changelog</a>. "
                    "Wenn Sie mandari selbst betreiben, finden Sie die Hinweise für das Update, besonders zur "
                    "Umstellung auf die Verschlüsselung, in den "
                    "<a href=\"https://github.com/mandariOSS/mandari/releases/tag/v0.15.0\">Release-Notes "
                    "auf GitHub</a>.</p>"
                )),
            ],
        },
        # ════════════════════════════════════════════════════════════
        # /releases/mandari-0-14-7/ — mandari 0.14.7, 09.12.2026
        # ════════════════════════════════════════════════════════════
        "mandari-0-14-7": {
            "meta": {
                "title": "mandari 0.14.7",
                "version": "0.14.7",
                "release_type": "patch",
                "release_date": "2026-12-09",
                "github_url": "https://github.com/mandariOSS/mandari/releases/tag/v0.14.7",
                "breaking_changes": False,
                "seo_title": "mandari 0.14.7 – Release-Notes",
                "search_description": (
                    "mandari 0.14.7 vom 9. Dezember 2026: Eigene Anlagen stehen in jedem Gremium, das die "
                    "Vorlage berät, und die Auswahl „Andere …“ ist wieder gut lesbar."
                ),
            },
            "blocks": [
                _release_section("Das Wichtigste in Kürze", (
                    "<p>Eine Vorlage wandert durch mehrere Gremien, und Ihre Unterlagen wandern jetzt mit. Legen "
                    "Sie in der Sitzungsvorbereitung eine Datei oder einen Link an einem TOP mit Vorlage ab, steht "
                    "die Anlage in jedem Gremium, das dieselbe Vorlage berät: Der Änderungsantrag aus dem "
                    "Finanzausschuss liegt so auch in der Vorbereitung des Rates bereit. Das gilt auch für alles, "
                    "was Sie schon abgelegt haben. Ein eigener Haken ist dafür nicht mehr nötig, und andere "
                    "Fraktionen sehen Ihre Anlagen weiterhin nicht.</p>"
                    "<p>Außerdem ist die Auswahl „Andere …“ für die Position der Fraktion im dunklen Modus wieder "
                    "gut lesbar und zeigt nur noch die Positionen, die Sie wählen können.</p>"
                )),
                _release_section("Alle Änderungen im Detail", (
                    "<p>Die vollständige Liste steht im "
                    "<a href=\"https://github.com/mandariOSS/mandari/blob/main/CHANGELOG.md\">Changelog</a>. "
                    "Wenn Sie mandari selbst betreiben, finden Sie die Hinweise für das Update in den "
                    "<a href=\"https://github.com/mandariOSS/mandari/releases/tag/v0.14.7\">Release-Notes "
                    "auf GitHub</a>.</p>"
                )),
            ],
        },
        # ════════════════════════════════════════════════════════════
        # /releases/mandari-0-14-6/ — mandari 0.14.6, 09.12.2026
        # ════════════════════════════════════════════════════════════
        "mandari-0-14-6": {
            "meta": {
                "title": "mandari 0.14.6",
                "version": "0.14.6",
                "release_type": "patch",
                "release_date": "2026-12-09",
                "github_url": "https://github.com/mandariOSS/mandari/releases/tag/v0.14.6",
                "breaking_changes": False,
                "seo_title": "mandari 0.14.6 – Release-Notes",
                "search_description": (
                    "mandari 0.14.6 vom 9. Dezember 2026: Der Beratungsverlauf einer Vorlage als eigener Reiter "
                    "in der Sitzungsvorbereitung und Redebeiträge als Dokument im vollen Editor."
                ),
            },
            "blocks": [
                _release_section("Das Wichtigste in Kürze", (
                    "<p>Mit mandari 0.14.6 sehen Fraktionen in der Sitzungsvorbereitung auf einen Blick, welchen "
                    "Weg eine Vorlage nimmt. Der neue Reiter „Beratungsverlauf“ zeigt, wann sie eingebracht wurde, "
                    "in welchen Gremien sie beraten wird oder wurde, mit welchem Ergebnis und mit welcher Position "
                    "Ihrer Fraktion. Von jeder Station geht es direkt in die Vorbereitung der jeweiligen Sitzung.</p>"
                    "<p>Redebeiträge schreiben Sie jetzt als Dokument im vollen Dokumenteditor. „Redebeitrag "
                    "schreiben“ legt das Dokument an und ordnet es unter Dokumente › Redebeiträge nach Sitzung ein. "
                    "Es bleibt privat, bis Sie es mit Ihrer Organisation teilen, und der Teleprompter steht wie "
                    "gewohnt bereit. Für kurze Notizen bleibt der Editor direkt in der Vorbereitung.</p>"
                    "<p>Außerdem erscheinen die Unterlagen der Sitzungsvorbereitung jetzt auch in älteren "
                    "Safari-Versionen.</p>"
                )),
                _release_section("Alle Änderungen im Detail", (
                    "<p>Die vollständige Liste steht im "
                    "<a href=\"https://github.com/mandariOSS/mandari/blob/main/CHANGELOG.md\">Changelog</a>. "
                    "Wenn Sie mandari selbst betreiben, finden Sie die Hinweise für das Update in den "
                    "<a href=\"https://github.com/mandariOSS/mandari/releases/tag/v0.14.6\">Release-Notes "
                    "auf GitHub</a>.</p>"
                )),
            ],
        },
        # ════════════════════════════════════════════════════════════
        # /releases/mandari-0-14-5/ — mandari 0.14.5, 08.12.2026
        # ════════════════════════════════════════════════════════════
        "mandari-0-14-5": {
            "meta": {
                "title": "mandari 0.14.5",
                "version": "0.14.5",
                "release_type": "patch",
                "release_date": "2026-12-08",
                "github_url": "https://github.com/mandariOSS/mandari/releases/tag/v0.14.5",
                "breaking_changes": False,
                "seo_title": "mandari 0.14.5 – Release-Notes",
                "search_description": (
                    "mandari 0.14.5 vom 8. Dezember 2026: In der Sitzungsvorbereitung gehört ein eigener Text "
                    "zur Position jetzt sicher zu genau einem Tagesordnungspunkt."
                ),
            },
            "blocks": [
                _release_section("Das Wichtigste in Kürze", (
                    "<p>Mit mandari 0.14.5 bereiten Fraktionen ihre Position zu jedem Tagesordnungspunkt "
                    "noch genauer vor. Unter „Andere …“ wählen Sie Vertagung, Verweisung, Mit Änderungsantrag "
                    "oder Kenntnisnahme wieder direkt aus einer Liste. Wer eine eigene Formulierung braucht, "
                    "etwa „Kenntnisnahme mit Bitte um Bericht im Ausschuss“, wählt „Eigener Text …“ und "
                    "schreibt sie in das Feld daneben.</p>"
                    "<p>Dieser Text gehört jetzt sicher zu genau dem Tagesordnungspunkt, an dem Sie ihn "
                    "geschrieben haben, auch wenn Sie gleich danach zum nächsten Punkt wechseln. Bisher konnte "
                    "der zuletzt getippte Text auf anderen Punkten der Sitzung erscheinen. Das gilt in der "
                    "Leiste am Bildschirm wie im Positionsblatt am Handy.</p>"
                )),
                _release_section("Alle Änderungen im Detail", (
                    "<p>Die vollständige Liste steht im "
                    "<a href=\"https://github.com/mandariOSS/mandari/blob/main/CHANGELOG.md\">Changelog</a>. "
                    "Wenn Sie mandari selbst betreiben, finden Sie die Hinweise für das Update in den "
                    "<a href=\"https://github.com/mandariOSS/mandari/releases/tag/v0.14.5\">Release-Notes "
                    "auf GitHub</a>.</p>"
                )),
            ],
        },
        # ════════════════════════════════════════════════════════════
        # /releases/mandari-0-14-4/ — mandari 0.14.4, 03.12.2026
        # ════════════════════════════════════════════════════════════
        "mandari-0-14-4": {
            "meta": {
                "title": "mandari 0.14.4",
                "version": "0.14.4",
                "release_type": "patch",
                "release_date": "2026-12-03",
                "github_url": "https://github.com/mandariOSS/mandari/releases/tag/v0.14.4",
                "breaking_changes": False,
                "seo_title": "mandari 0.14.4 – Release-Notes",
                "search_description": (
                    "mandari 0.14.4 vom 3. Dezember 2026: KI-Funktionen bei Hetzner in Rechenzentren der "
                    "Europäischen Union, und der KI-Assistent im Bürgerportal speichert keine Fragen mehr."
                ),
            },
            "blocks": [
                _release_section("Das Wichtigste in Kürze", (
                    "<p>Ab mandari 0.14.4 laufen die KI-Funktionen auf mandari.de bei Hetzner, in "
                    "Rechenzentren in der Europäischen Union. Hetzner speichert die Anfragen und Antworten nicht "
                    "und nutzt sie nicht zum Training. Damit liegen Ihre Daten auch für die KI bei dem Partner, "
                    "bei dem mandari ohnehin zu Hause ist. Jede Aufgabe bekommt das passende offene Modell: "
                    "GLM&nbsp;5.3 für anspruchsvolle Aufgaben wie Antwortentwürfe, Kolibri von Aleph Alpha aus "
                    "Heidelberg für kurze wie Titelvorschläge. Wer mandari selbst betreibt, richtet Hetzner mit "
                    "einer fertigen Vorlage ein.</p>"
                    "<p>Der KI-Assistent im Bürgerportal speichert Ihre Fragen nicht mehr. Für die "
                    "Nutzungsgrenze bleiben nur wenige Angaben, und zwar acht Tage lang. Wer mandari betreibt, "
                    "kann den Assistenten eigens abschalten; Zusammenfassungen und die Ortsangaben auf der "
                    "Karte laufen dann weiter.</p>"
                    "<p>Außerdem bremsen Wartungsaufgaben am frühen Morgen den Betrieb nicht mehr. Die "
                    "Rückmeldung zu einer Ladung und die Bestätigung einer Einreichung per E-Mail klappen "
                    "wieder in jedem Browser.</p>"
                )),
                _release_section("Alle Änderungen im Detail", (
                    "<p>Die vollständige Liste steht im "
                    "<a href=\"https://github.com/mandariOSS/mandari/blob/main/CHANGELOG.md\">Changelog</a>. "
                    "Wenn Sie mandari selbst betreiben, finden Sie die Hinweise für das Update in den "
                    "<a href=\"https://github.com/mandariOSS/mandari/releases/tag/v0.14.4\">Release-Notes "
                    "auf GitHub</a>.</p>"
                )),
            ],
        },
        # ════════════════════════════════════════════════════════════
        # /releases/mandari-0-14-3/ — mandari 0.14.3, 02.12.2026
        # ════════════════════════════════════════════════════════════
        "mandari-0-14-3": {
            "meta": {
                "title": "mandari 0.14.3",
                "version": "0.14.3",
                "release_type": "patch",
                "release_date": "2026-12-02",
                "github_url": "https://github.com/mandariOSS/mandari/releases/tag/v0.14.3",
                "breaking_changes": False,
                "seo_title": "mandari 0.14.3 – Release-Notes",
                "search_description": (
                    "mandari 0.14.3 vom 2. Dezember 2026: eigene Positionen in der Sitzungsvorbereitung, das "
                    "Hauptdokument einer Vorlage zuerst und ein genauerer Import aus PDF."
                ),
            },
            "blocks": [
                _release_section("Das Wichtigste in Kürze", (
                    "<p>mandari 0.14.3 verbessert vor allem die Sitzungsvorbereitung in mandari Work. Ihre "
                    "Position zu einem Tagesordnungspunkt tippen Sie jetzt auch frei ein, etwa „Zustimmung mit "
                    "Maßgabe“. Unterlagen flackern nicht mehr, und das Hauptdokument einer Vorlage steht immer "
                    "zuerst, die Anlagen der Reihe nach. Diese Reihenfolge gilt auch im Bürgerportal.</p>"
                    "<p>Der Import aus PDF hält sich genauer an das Original: Titelblätter bleiben eigene Seiten, "
                    "gestaltete PDFs behalten Farben und Hintergründe.</p>"
                    "<p>Die Parteizugehörigkeit einer Fraktion legt jetzt allein der mandari-Support fest. In "
                    "den Einstellungen sieht jede Fraktion nur noch ihre eigenen Parteien. Außerdem geht der "
                    "Quellcode von mandari ab dieser Version automatisch auch nach "
                    "<a href=\"https://gitlab.opencode.de/mandari/mandari\">openCode</a>, die Plattform der "
                    "öffentlichen Verwaltung für offenen Quellcode.</p>"
                )),
                _release_section("Alle Änderungen im Detail", (
                    "<p>Die vollständige Liste steht im "
                    "<a href=\"https://github.com/mandariOSS/mandari/blob/main/CHANGELOG.md\">Changelog</a>. "
                    "Wenn Sie mandari selbst betreiben, finden Sie die Hinweise für das Update in den "
                    "<a href=\"https://github.com/mandariOSS/mandari/releases/tag/v0.14.3\">Release-Notes "
                    "auf GitHub</a>.</p>"
                )),
            ],
        },
        # ════════════════════════════════════════════════════════════
        # /releases/mandari-0-14-2/ — mandari 0.14.2, 01.12.2026
        # ════════════════════════════════════════════════════════════
        "mandari-0-14-2": {
            "meta": {
                "title": "mandari 0.14.2",
                "version": "0.14.2",
                "release_type": "patch",
                "release_date": "2026-12-01",
                "github_url": "https://github.com/mandariOSS/mandari/releases/tag/v0.14.2",
                "breaking_changes": False,
                "seo_title": "mandari 0.14.2 – Release-Notes",
                "search_description": (
                    "mandari 0.14.2 vom 1. Dezember 2026: Die Karte im Bürgerportal zeigt noch weniger falsche "
                    "Orte, etwa aus Briefköpfen."
                ),
            },
            "blocks": [
                _release_section("Das Wichtigste in Kürze", (
                    "<p>mandari 0.14.2 räumt die Karte im Bürgerportal weiter auf. Angaben wie „Straße 4“ und "
                    "weitere Briefköpfe gelten nicht mehr als Ort eines Vorgangs. Allein in Köln verschwinden "
                    "damit gut 10.000 falsche Punkte von der Karte.</p>"
                    "<p>Außerdem baut die Suche die Vorschau einer Vorlage jetzt immer gleich auf. Sie merken "
                    "davon nichts; es ist ein Schritt auf dem Weg, die Suche ganz an die gemeinsame Schnittstelle "
                    "von mandari anzuschließen.</p>"
                )),
                _release_section("Alle Änderungen im Detail", (
                    "<p>Die vollständige Liste steht im "
                    "<a href=\"https://github.com/mandariOSS/mandari/blob/main/CHANGELOG.md\">Changelog</a>. "
                    "Wenn Sie mandari selbst betreiben, finden Sie die Hinweise für das Update in den "
                    "<a href=\"https://github.com/mandariOSS/mandari/releases/tag/v0.14.2\">Release-Notes "
                    "auf GitHub</a>.</p>"
                )),
            ],
        },
        # ════════════════════════════════════════════════════════════
        # /releases/mandari-0-14-1/ — mandari 0.14.1, 01.12.2026
        # ════════════════════════════════════════════════════════════
        "mandari-0-14-1": {
            "meta": {
                "title": "mandari 0.14.1",
                "version": "0.14.1",
                "release_type": "patch",
                "release_date": "2026-12-01",
                "github_url": "https://github.com/mandariOSS/mandari/releases/tag/v0.14.1",
                "breaking_changes": False,
                "seo_title": "mandari 0.14.1 – Release-Notes",
                "search_description": (
                    "mandari 0.14.1 vom 1. Dezember 2026: Die Anmeldung anderer Programme über mandari ist sicherer "
                    "und jetzt eingeschaltet. Vertagte Tagesordnungspunkte gelten nicht mehr als Beschluss."
                ),
            },
            "blocks": [
                _release_section("Das Wichtigste in Kürze", (
                    "<p>mandari 0.14.1 macht die Anmeldung anderer Programme über mandari sicherer. Seit dieser "
                    "Version ist sie in unserem Betrieb eingeschaltet.</p>"
                    "<ul>"
                    "<li>Zugänge, Rollen und Rechte, Einladungen und Sicherheitseinstellungen ändern Sie nur selbst "
                    "in mandari. Ein Programm, dem Sie den Zugriff erlaubt haben, kann das nicht, auch wenn Sie es "
                    "dürften.</li>"
                    "<li>Ein Programm, das in Work in Ihrem Namen handelt, braucht dafür Ihre Anmeldung mit zweitem "
                    "Faktor.</li>"
                    "<li>Spätestens nach 90 Tagen meldet sich jedes Programm neu bei Ihnen an.</li>"
                    "</ul>"
                )),
                _release_section("Für Verwaltungen: mandari Session", (
                    "<p>Ein vertagter Tagesordnungspunkt ist kein Beschluss. Er bekommt keine Beschlussnummer und "
                    "steht weder im Beschlussregister noch in der Beschlusskontrolle. Mit „Erneut terminieren“ setzen "
                    "Sie die Beratung auf eine spätere Sitzung desselben Gremiums. Die Niederschrift der Sitzung, in "
                    "der vertagt wurde, bleibt, wie sie ist.</p>"
                )),
                _release_section("Alle Änderungen im Detail", (
                    "<p>Die vollständige Liste steht im "
                    "<a href=\"https://github.com/mandariOSS/mandari/blob/main/CHANGELOG.md\">Changelog</a>. "
                    "Wenn Sie mandari selbst betreiben, finden Sie die Hinweise für das Update in den "
                    "<a href=\"https://github.com/mandariOSS/mandari/releases/tag/v0.14.1\">Release-Notes "
                    "auf GitHub</a>.</p>"
                )),
            ],
        },
        # ════════════════════════════════════════════════════════════
        # /releases/mandari-0-14/ — mandari 0.14, 01.12.2026
        # ════════════════════════════════════════════════════════════
        "mandari-0-14": {
            "meta": {
                "title": "mandari 0.14",
                "version": "0.14.0",
                "release_type": "minor",
                "release_date": "2026-12-01",
                "github_url": "https://github.com/mandariOSS/mandari/releases/tag/v0.14.0",
                "breaking_changes": False,
                "seo_title": "mandari 0.14 – Release-Notes",
                "search_description": (
                    "mandari 0.14 vom 1. Dezember 2026: Dokumente in Work sehen aus wie das fertige PDF, KI-Credits "
                    "statt Kontingent, und alles, was Session und Work können, geht auch über die offene Schnittstelle."
                ),
            },
            "blocks": [
                _release_section("Das Wichtigste in Kürze", (
                    "<p>mandari 0.14 bringt einen neuen Editor für Dokumente in Work: Sie schreiben auf echten "
                    "Seiten, so wie das Dokument später gedruckt aussieht. Außerdem steht mandari jetzt anderen "
                    "Programmen offen. Alles, was Sie in mandari Session und mandari Work tun, geht auch über die "
                    "offene Schnittstelle.</p>"
                    "<p>Vor der Veröffentlichung haben wir die Version auf unserer Testumgebung mit allen Rollen "
                    "durchgeprüft.</p>"
                )),
                _release_section("Für Fraktionen: Dokumente wie gedruckt", (
                    "<ul>"
                    "<li>Der Editor zeigt Seiten mit Kopf- und Fußzeile und Seitenumbruch, genau wie im PDF.</li>"
                    "<li>Einen Antrag als PDF, etwa mit Briefkopf, übernehmen Sie und schreiben darin weiter. Logo "
                    "und Briefkopf bleiben, wo sie waren, und jede Zeile steht wie im Original.</li>"
                    "<li>Fertige Dokumente laden Sie als PDF, Word, OpenDocument, Markdown oder Text herunter.</li>"
                    "<li>Änderungsvorschläge gehen Sie der Reihe nach durch. Nach jedem Annehmen oder Ablehnen "
                    "springt der Editor zum nächsten offenen Vorschlag.</li>"
                    "<li>Die KI überarbeitet eine markierte Stelle als Änderungsvorschlag. Sie entscheiden, ob er "
                    "übernommen wird.</li>"
                    "<li>Entwürfe tragen auf Wunsch das Wasserzeichen „Entwurf“, und aus einem Dokument wird mit "
                    "einem Klick eine Vorlage.</li>"
                    "<li>Große Dokumente mit Bildern werden wieder zuverlässig gesichert.</li>"
                    "</ul>"
                )),
                _release_section("KI-Credits statt Kontingent", (
                    "<p>Die KI-Funktionen in Work rechnen jetzt in KI-Credits. Jede Organisation bekommt jeden Monat "
                    "freie Credits. Reichen sie nicht, kaufen Sie im Kundenportal ein Paket mit 10.000 Credits für "
                    "14,99 €. Gekaufte Credits verfallen nicht.</p>"
                )),
                _release_section("Für Verwaltungen: mandari Session", (
                    "<ul>"
                    "<li>Im Sitzungscockpit unterbrechen Sie eine Sitzung und setzen sie später fort. Beginn und "
                    "Ende der Unterbrechung stehen im Protokoll.</li>"
                    "<li>Einen Protokolldienst können Sie anbinden. Er erfährt, welcher Tagesordnungspunkt gerade "
                    "läuft, und gibt seinen Entwurf der Niederschrift als Vorschlag zurück. Ob der Vorschlag "
                    "übernommen wird, entscheidet die Schriftführung.</li>"
                    "</ul>"
                )),
                _release_section("Offen für andere Programme", (
                    "<p>Jede Änderung in mandari Session und mandari Work läuft jetzt über dieselbe Schnittstelle, "
                    "auch die über unsere eigene Oberfläche. Ein Fachverfahren der Verwaltung oder ein Werkzeug der "
                    "Fraktion legt damit Sitzungen, Vorlagen, Aufgaben oder Dokumente an, mit denselben Rechten und "
                    "Prüfungen wie in mandari selbst.</p>"
                    "<p>Programme melden sich dafür über mandari an (OpenID Connect), im Namen einer Person oder als "
                    "Dienstkonto einer Kommune. Was ein Programm darf, legen Sie bei der Freigabe fest. Die "
                    "Einzelheiten stehen in der <a href=\"https://docs.mandari.de/\">Dokumentation</a>.</p>"
                )),
                _release_section("Im Bürgerportal", (
                    "<ul>"
                    "<li>Die Karte zeigt genauere Orte. Briefköpfe und Absender gelten nicht mehr als Ort eines "
                    "Vorgangs.</li>"
                    "<li>Tagesordnungspunkte anstehender Sitzungen nennen ihre Vorlage jetzt auch bei Kommunen mit "
                    "ALLRIS.</li>"
                    "<li>Aufgeklappte Auswahllisten sind im dunklen Modus wieder lesbar.</li>"
                    "</ul>"
                )),
                _release_section("Wenn Sie mandari selbst betreiben", (
                    "<p>Session, Work und das Bürgerportal lassen sich je Installation einzeln abschalten. Wer nur "
                    "das Bürgerportal betreibt, bekommt keine Adressen und Zeitpläne der anderen Module. Für Cache "
                    "und Sperren nutzt mandari jetzt Valkey statt Redis, weil Redis nicht mehr unter einer offenen "
                    "Lizenz steht. Unterstützt wird künftig immer die jüngste Version; Pflegeversionen gibt es nicht "
                    "mehr.</p>"
                )),
                _release_section("Alle Änderungen im Detail", (
                    "<p>Die vollständige Liste steht im "
                    "<a href=\"https://github.com/mandariOSS/mandari/blob/main/CHANGELOG.md\">Changelog</a>. "
                    "Wenn Sie mandari selbst betreiben, finden Sie die Hinweise für das Update in den "
                    "<a href=\"https://github.com/mandariOSS/mandari/releases/tag/v0.14.0\">Release-Notes "
                    "auf GitHub</a>.</p>"
                )),
            ],
        },
        # ════════════════════════════════════════════════════════════
        # /releases/mandari-0-13-4/ — mandari 0.13.4, 21.11.2026
        # ════════════════════════════════════════════════════════════
        "mandari-0-13-4": {
            "meta": {
                "title": "mandari 0.13.4",
                "version": "0.13.4",
                "release_type": "patch",
                "release_date": "2026-11-21",
                "github_url": "https://github.com/mandariOSS/mandari/releases/tag/v0.13.4",
                "breaking_changes": False,
                "seo_title": "mandari 0.13.4 – Release-Notes",
                "search_description": (
                    "mandari 0.13.4 vom 21. November 2026: Das Bürgerportal zeigt Personen nur noch, solange sie "
                    "ein Amt haben, und keine Fotos mehr."
                ),
            },
            "blocks": [
                _release_section("Das Wichtigste in Kürze", (
                    "<p>mandari 0.13.4 zeigt im Bürgerportal weniger persönliche Daten. Öffentlich erscheint nur "
                    "noch, wer derzeit ein Amt hat, also in einem bestehenden Gremium Mitglied ist. Wer kein Amt "
                    "mehr hat, bleibt im Bestand, wird aber nicht mehr angezeigt.</p>"
                    "<ul>"
                    "<li>Statt Fotos zeigt das Bürgerportal die Initialen.</li>"
                    "<li>Kontaktdaten von Personen stehen nicht mehr auf den Seiten.</li>"
                    "<li>Vorlagen mit sensiblen Angaben über Personen landen nicht mehr im Suchindex.</li>"
                    "</ul>"
                    "<p>mandari Session ändert sich dadurch nicht.</p>"
                )),
                _release_section("Alle Änderungen im Detail", (
                    "<p>Die vollständige Liste steht im "
                    "<a href=\"https://github.com/mandariOSS/mandari/blob/main/CHANGELOG.md\">Changelog</a>. "
                    "Wenn Sie mandari selbst betreiben, finden Sie die Hinweise für das Update in den "
                    "<a href=\"https://github.com/mandariOSS/mandari/releases/tag/v0.13.4\">Release-Notes "
                    "auf GitHub</a>.</p>"
                )),
            ],
        },
        # ════════════════════════════════════════════════════════════
        # /releases/mandari-0-13-3/ — mandari 0.13.3, 21.11.2026
        # ════════════════════════════════════════════════════════════
        "mandari-0-13-3": {
            "meta": {
                "title": "mandari 0.13.3",
                "version": "0.13.3",
                "release_type": "patch",
                "release_date": "2026-11-21",
                "github_url": "https://github.com/mandariOSS/mandari/releases/tag/v0.13.3",
                "breaking_changes": False,
                "seo_title": "mandari 0.13.3 – Release-Notes",
                "search_description": (
                    "mandari 0.13.3 vom 21. November 2026: KI-Assistenten finden die offenen Ratsinformationen "
                    "des Bürgerportals jetzt von selbst, mit MCP-Server, Katalog für KI-Agenten und WebMCP."
                ),
            },
            "blocks": [
                _release_section("Das Wichtigste in Kürze", (
                    "<p>mandari 0.13.3 macht die offenen Ratsinformationen für KI-Assistenten auffindbar. Wer "
                    "Claude, ChatGPT oder einen anderen Assistenten nach Beschlüssen und Sitzungen seiner Kommune "
                    "fragt, soll Antworten aus den Originaldaten bekommen, mit Link zur Quelle im Bürgerportal.</p>"
                    "<p>Alle Neuerungen liefen vor der Veröffentlichung bereits in unserem Betrieb.</p>"
                )),
                _release_section("Für KI-Assistenten: offene Ratsinformationen", (
                    "<ul>"
                    "<li>Unser MCP-Server stellt eine Visitenkarte nach dem Standard des Model Context Protocol "
                    "bereit. KI-Werkzeuge lesen daraus, wie sie sich verbinden.</li>"
                    "<li>Ein Katalog für KI-Agenten nennt den MCP-Server und die offene OParl-Schnittstelle an einer "
                    "festen Adresse. So finden Agenten beides, ohne dass jemand es ihnen vorher sagt.</li>"
                    "<li>Die Schnittstelle selbst und die Seite <a href=\"/offene-daten/\">Offene Daten</a> nennen "
                    "den MCP-Server jetzt ebenfalls.</li>"
                    "<li>KI-Agenten im Browser können die Suche und die Kommunensuche des Bürgerportals direkt "
                    "bedienen und landen auf der Ergebnisseite.</li>"
                    "</ul>"
                    "<p>Wie Sie mandari als Connector in Claude eintragen, steht in der "
                    "<a href=\"https://docs.mandari.de/insight/oparl-api/#connector-in-claude\">Dokumentation</a>.</p>"
                )),
                _release_section("Alle Änderungen im Detail", (
                    "<p>Die vollständige Liste steht im "
                    "<a href=\"https://github.com/mandariOSS/mandari/blob/main/CHANGELOG.md\">Changelog</a>. "
                    "Wenn Sie mandari selbst betreiben, finden Sie die Hinweise für das Update in den "
                    "<a href=\"https://github.com/mandariOSS/mandari/releases/tag/v0.13.3\">Release-Notes "
                    "auf GitHub</a>.</p>"
                )),
            ],
        },
        # ════════════════════════════════════════════════════════════
        # /releases/mandari-0-13-2/ — mandari 0.13.2, 21.11.2026
        # ════════════════════════════════════════════════════════════
        "mandari-0-13-2": {
            "meta": {
                "title": "mandari 0.13.2",
                "version": "0.13.2",
                "release_type": "patch",
                "release_date": "2026-11-21",
                "github_url": "https://github.com/mandariOSS/mandari/releases/tag/v0.13.2",
                "breaking_changes": False,
                "seo_title": "mandari 0.13.2 – Release-Notes",
                "search_description": (
                    "mandari 0.13.2 vom 21. November 2026: Der Kostencheck im Bürgerportal trennt Bau, "
                    "Zahlungsjahre und Haushaltsbelastung, der Beratungsverlauf zeigt geplante Beratungen, "
                    "der Kalender in mandari Work wird ein eigener Bereich."
                ),
            },
            "blocks": [
                _release_section("Das Wichtigste in Kürze", (
                    "<p>mandari 0.13.2 baut zwei Neuerungen aus 0.13.1 aus. Der Kostencheck im Bürgerportal "
                    "liest mehr aus den Anlagen einer Vorlage und erklärt die Kosten in vier klaren Schritten. "
                    "Der Kalender in mandari Work wird ein eigener Bereich und unterscheidet die eigenen Gremien "
                    "von allen anderen. Dazu zeigt der Beratungsverlauf, wann eine Vorlage voraussichtlich wo "
                    "beraten wird.</p>"
                    "<p>Alle Neuerungen liefen vor der Veröffentlichung bereits in unserem Betrieb.</p>"
                )),
                _release_section("Für Bürger:innen: das Bürgerportal", (
                    "<ul>"
                    "<li>„Was kostet das?“ liest deutlich mehr aus den Anlagen, auch Finanzpläne und "
                    "Folgekostenberechnungen. Getrennt steht da, was der Bau kostet und wer ihn zahlt, wann das "
                    "Geld fließt und wie stark das Vorhaben den Haushalt jedes Jahr belastet. Der Anteil der "
                    "Kommune am Bau wird dabei nicht doppelt gezählt. Fördergeld, das noch nicht zugesagt ist, "
                    "ist schraffiert. Darunter steht, was noch offen ist, etwa eine fehlende Förderzusage oder "
                    "ein älterer Kostenstand. Ein Programm rechnet die Summen nach.</li>"
                    "<li>Der Beratungsverlauf zeigt geplante Beratungen an der richtigen Stelle und mit ihrem "
                    "Gremium, dazu die Sitzung, in der sie voraussichtlich stattfinden. Beratungen, die die "
                    "Kommune gestrichen hat, verschwinden aus dem Verlauf.</li>"
                    "<li>Sitzungen heißen zuerst nach ihrem Gremium, ein eigener Name steht dahinter, etwa "
                    "„Rat: Sondersitzung zum Haushalt“.</li>"
                    "</ul>"
                )),
                _release_section("Für Fraktionen: mandari Work", (
                    "<ul>"
                    "<li>Der Kalender ist ein eigener Bereich der Seitenleiste, direkt unter „Start“.</li>"
                    "<li>Sitzungen der eigenen Gremien und weiterer Gremien sehen unterschiedlich aus und lassen "
                    "sich einzeln ausblenden. Als eigen gelten die Gremien Ihrer Mitglieder, Ihrer Organisation "
                    "und die, denen Sie folgen.</li>"
                    "<li>Sitzungen einer Reihe stehen zu ihrer festen Zeit im Kalender, auch wenn sie erst nach "
                    "Mitternacht endeten.</li>"
                    "<li>Weitere Aktionen in den Kopfzeilen, etwa „PDF importieren“ oder „Gast einladen“, sind "
                    "jetzt Knöpfe mit Symbol statt Textlinks.</li>"
                    "</ul>"
                )),
                _release_section("Alle Änderungen im Detail", (
                    "<p>Die vollständige Liste steht im "
                    "<a href=\"https://github.com/mandariOSS/mandari/blob/main/CHANGELOG.md\">Changelog</a>. "
                    "Wenn Sie mandari selbst betreiben, finden Sie die Hinweise für das Update in den "
                    "<a href=\"https://github.com/mandariOSS/mandari/releases/tag/v0.13.2\">Release-Notes "
                    "auf GitHub</a>.</p>"
                )),
            ],
        },
        # ════════════════════════════════════════════════════════════
        # /releases/mandari-0-13-1/ — mandari 0.13.1, 20.11.2026 (außerhalb des Zwei-Wochen-Takts)
        # ════════════════════════════════════════════════════════════
        "mandari-0-13-1": {
            "meta": {
                "title": "mandari 0.13.1",
                "version": "0.13.1",
                "release_type": "patch",
                "release_date": "2026-11-20",
                "github_url": "https://github.com/mandariOSS/mandari/releases/tag/v0.13.1",
                "breaking_changes": False,
                "seo_title": "mandari 0.13.1 – Release-Notes",
                "search_description": (
                    "mandari 0.13.1 vom 20. November 2026: Was kostet das? Kosten von Vorlagen im Bürgerportal, "
                    "Kalender mit eigenen Terminen und Terminumfragen in Work, vollständigere Tagesordnungen."
                ),
            },
            "blocks": [
                _release_section("Das Wichtigste in Kürze", (
                    "<p>mandari 0.13.1 erscheint außerhalb des Zwei-Wochen-Takts. Das Bürgerportal zeigt bei "
                    "Vorlagen, was ein Vorhaben kostet. Fraktionen planen ihre Termine direkt im Kalender von "
                    "mandari Work. Und Vorlagen und Unterlagen kommen an den Tagesordnungspunkten vollständiger "
                    "an.</p>"
                    "<p>Alle Neuerungen liefen vor der Veröffentlichung bereits in unserem Betrieb.</p>"
                )),
                _release_section("Für Bürger:innen: das Bürgerportal", (
                    "<ul>"
                    "<li>„Was kostet das?“: Auf der Seite einer Vorlage steht in ersten Kommunen, was ein "
                    "Vorhaben insgesamt kostet, wie viel davon Fördergeld ist, was die Kommune selbst zahlt, "
                    "wann gezahlt wird und was danach jedes Jahr bleibt, mit kleinen Grafiken. Eine KI liest "
                    "die Zahlen aus den Dokumenten der Vorlage, ein Programm prüft jede Zahl gegen die "
                    "Dokumente. Der Bereich ist als KI-Ergebnis gekennzeichnet.</li>"
                    "<li>Dokumente, die das Ratsinformationssystem direkt an einen Tagesordnungspunkt hängt, "
                    "etwa Anträge ohne eigene Vorlage, stehen jetzt auf der Seite der Sitzung.</li>"
                    "<li>Sitzungen, die das Ratsinformationssystem nur „Sitzung“ nennt, heißen wieder nach "
                    "ihrem Gremium.</li>"
                    "</ul>"
                )),
                _release_section("Für Fraktionen: mandari Work", (
                    "<ul>"
                    "<li>Der Kalender zeigt alles an einem Ort: Sitzungen der Gremien, interne Sitzungen, "
                    "Fristen der Dokumente und fällige Aufgaben.</li>"
                    "<li>Eigene Termine mit Einladungen, Zu- und Absagen. Terminumfragen finden den passenden "
                    "Zeitpunkt; das Ergebnis wird ein Termin oder gleich eine interne Sitzung.</li>"
                    "<li>Den persönlichen Kalender abonnieren Sie in Google Kalender, Outlook, Thunderbird "
                    "oder auf dem iPhone.</li>"
                    "<li>„Anfrage beantworten“: Aus einer Bürger- oder Presseanfrage entsteht ein Antwortentwurf "
                    "aus den öffentlichen Ratsdaten, mit Quellen und als Dokument übernehmbar.</li>"
                    "<li>Tagesordnungspunkte zeigen ihre Vorlagen und Unterlagen vollständiger, auch Anträge, "
                    "die direkt am Punkt hängen.</li>"
                    "<li>Tastaturkürzel, „Neu“ in der Seitenleiste und Zahlen an der Navigation; die "
                    "Dokumentliste filtert mit einem Klick. Der Bereich „Fraktionssitzungen“ heißt jetzt "
                    "„Interne Sitzungen“.</li>"
                    "<li>Hochgeladene PDF-Anhänge öffnen im Browser, und beim Export mit Briefkopf trägt jede "
                    "Seite wieder ihren eigenen Inhalt.</li>"
                    "</ul>"
                )),
                _release_section("Datenqualität und Betrieb", (
                    "<p>Der Abgleich mit den Ratsinformationssystemen ist robuster: Fehlende Beratungen lädt "
                    "mandari einzeln nach, veraltete markiert es, und ein unterbrochener Vollabgleich setzt "
                    "dort fort, wo er stand. Ein neuer täglicher Datenabgleich vergleicht unseren Bestand mit "
                    "der OParl-Schnittstelle jeder Kommune und meldet Lücken, bevor sie auffallen.</p>"
                )),
                _release_section("Alle Änderungen im Detail", (
                    "<p>Die vollständige Liste steht im "
                    "<a href=\"https://github.com/mandariOSS/mandari/blob/main/CHANGELOG.md\">Changelog</a>. "
                    "Wenn Sie mandari selbst betreiben, finden Sie die Hinweise für das Update in den "
                    "<a href=\"https://github.com/mandariOSS/mandari/releases/tag/v0.13.1\">Release-Notes "
                    "auf GitHub</a>.</p>"
                )),
            ],
        },
        # ════════════════════════════════════════════════════════════
        # /releases/mandari-0-13/ — mandari 0.13, 17.11.2026 (erste Version im Zwei-Wochen-Takt)
        # ════════════════════════════════════════════════════════════
        "mandari-0-13": {
            "meta": {
                "title": "mandari 0.13",
                "version": "0.13.0",
                "release_type": "minor",
                "release_date": "2026-11-17",
                "github_url": "https://github.com/mandariOSS/mandari/releases/tag/v0.13.0",
                "breaking_changes": False,
                "seo_title": "mandari 0.13 – Release-Notes",
                "search_description": (
                    "mandari 0.13 vom 17. November 2026: Unterpunkte und Verschieben in der Fraktionssitzung, "
                    "Aufgaben für mehrere Personen, Beschlüsse und Abos ohne Konto im Bürgerportal, offene "
                    "Daten leichter zu finden."
                ),
            },
            "blocks": [
                _release_section("Das Wichtigste in Kürze", (
                    "<p>mandari 0.13 ist die erste Version im neuen Takt: Ab jetzt erscheint alle zwei Wochen "
                    "eine neue Version. Fraktionen planen und leiten ihre Sitzungen flexibler und verteilen "
                    "Aufgaben auf mehrere Personen. Das Bürgerportal zeigt, was entschieden wurde, und lässt "
                    "sich ohne Konto abonnieren.</p>"
                    "<p>Alle Neuerungen liefen vor der Veröffentlichung bereits in unserem Betrieb.</p>"
                )),
                _release_section("Für Fraktionen: mandari Work", (
                    "<ul>"
                    "<li>Tagesordnungspunkte werden per Ziehen zu Unterpunkten: aus TOP 4 wird 3.1, und "
                    "zurück.</li>"
                    "<li>In der laufenden Sitzung lassen sich Tagesordnungspunkte verschieben, auch in den "
                    "anderen Teil der Tagesordnung. Notizen, Beschluss und Unterlagen wandern mit.</li>"
                    "<li>Die Anwesenheit ist schneller aufgenommen, das Protokoll bekommt mehr Platz, und "
                    "offene TOP-Vorschläge stehen auch während der Sitzung bereit.</li>"
                    "<li>Kleine Änderungen der Tagesordnung nach dem Versand brauchen keine neue "
                    "Einladung.</li>"
                    "<li>Aufgaben lassen sich mehreren Personen zuordnen; Änderungen im Panel einer Aufgabe "
                    "speichern sofort.</li>"
                    "<li>Mitgliedschaften können mit 30 Tagen Frist auslaufen. Bis zur Löschung sieht die "
                    "Person nur noch das Löschdatum und den Export ihrer eigenen Daten.</li>"
                    "<li>Was neu ist, steht jetzt direkt in Work: unten in der Seitenleiste bei der "
                    "Versionsnummer.</li>"
                    "</ul>"
                )),
                _release_section("Für Bürger:innen: das Bürgerportal", (
                    "<ul>"
                    "<li>„Beschlüsse“ zeigt auf einen Blick, was in den Sitzungen entschieden wurde. Jeder "
                    "Tagesordnungspunkt nennt sein Ergebnis, etwa beschlossen, abgelehnt oder vertagt.</li>"
                    "<li>Jeder Vorgang zeigt seinen Weg als Zeitleiste, von der Vorlage über Stellungnahmen "
                    "und Änderungsanträge bis zum Beschluss.</li>"
                    "<li>Neues lässt sich ohne Konto und ohne E-Mail-Adresse abonnieren, für jede gefilterte "
                    "Liste und jede Suche. Sitzungstermine speichern Sie mit einem Klick im eigenen "
                    "Kalender.</li>"
                    "<li>Zusammenfassungen kommen schneller zum Punkt, gibt es auch in Einfacher Sprache und "
                    "lassen sich mit einem Klick bewerten.</li>"
                    "<li>Gefilterte Listen lassen sich teilen. Vorgänge und Sitzungen verlinken auf ihre Seite "
                    "im Ratsinformationssystem der Kommune, wo die Quelle sie nennt.</li>"
                    "<li>Privatanschriften aus Eingaben der Einwohnerschaft erscheinen nicht mehr als Punkt "
                    "auf der Karte.</li>"
                    "<li>Alle Neuigkeiten des Bürgerportals stehen auf einer eigenen Seite, erreichbar über "
                    "die Versionsnummer im Fuß.</li>"
                    "</ul>"
                )),
                _release_section("Für Verwaltungen und Datenportale: Schnittstellen", (
                    "<p>Die OParl-Schnittstelle ist leichter zu finden: Die Seite "
                    "<a href=\"/offene-daten/\">Offene Daten</a> nennt den Einstieg und kurze Adressen mit dem "
                    "Namen der Kommune. Eine Beschreibung aller Schnittstellen im Format OpenAPI 3.1 liegt "
                    "unter <code>/api/openapi.json</code>.</p>"
                    "<p>Für Installationen, die mandari mit anderen Anwendungen verbinden, sind drei "
                    "Bausteine neu und zunächst ausgeschaltet: Anmeldung mit dem mandari-Konto in anderen "
                    "Anwendungen (OpenID Connect), Einreichen von Anträgen und Anfragen über die "
                    "Schnittstelle und eine geschützte Ausgabe nichtöffentlicher Inhalte.</p>"
                )),
                _release_section("Sicherheit und Betrieb", (
                    "<p>mandari 0.13 enthält die Sicherheitskorrekturen, die am 12. November auch als "
                    "<a href=\"/releases/mandari-0-12-1/\">mandari 0.12.1</a> und "
                    "<a href=\"/releases/mandari-0-11-2/\">mandari 0.11.2</a> erschienen sind, und weitere "
                    "aus derselben internen Prüfung. Eine Ausnutzung ist uns nicht bekannt. Wenn Sie mandari "
                    "selbst betreiben, aktualisieren Sie bitte zügig.</p>"
                    "<p>Ab jetzt erscheint alle zwei Wochen eine neue Version. Die Regeln stehen in der "
                    "<a href=\"https://docs.mandari.de/entwicklung/release-politik/\">Release- und "
                    "Support-Politik</a>. Nachtrag vom 26. November 2026: Pflegeversionen mit sechs Monaten "
                    "Sicherheitskorrekturen gibt es nicht mehr. Unterstützt wird die jüngste Version.</p>"
                )),
                _release_section("Alle Änderungen im Detail", (
                    "<p>Die vollständige Liste steht im "
                    "<a href=\"https://github.com/mandariOSS/mandari/blob/main/CHANGELOG.md\">Changelog</a>. "
                    "Wenn Sie mandari selbst betreiben, finden Sie die Hinweise für das Update in den "
                    "<a href=\"https://github.com/mandariOSS/mandari/releases/tag/v0.13.0\">Release-Notes "
                    "auf GitHub</a>.</p>"
                )),
            ],
        },
        # ════════════════════════════════════════════════════════════
        # /releases/mandari-0-12-1/ — mandari 0.12.1, 12.11.2026 (Patch der Linie 0.12)
        # ════════════════════════════════════════════════════════════
        "mandari-0-12-1": {
            "meta": {
                "title": "mandari 0.12.1",
                "version": "0.12.1",
                "release_type": "patch",
                "release_date": "2026-11-12",
                "github_url": "https://github.com/mandariOSS/mandari/releases/tag/v0.12.1",
                "breaking_changes": False,
                "seo_title": "mandari 0.12.1 – Release-Notes",
                "search_description": (
                    "mandari 0.12.1 vom 12. November 2026: Sicherheitskorrekturen für die Linie 0.12, ohne "
                    "neue Funktionen."
                ),
            },
            "blocks": [
                _release_section("Das Wichtigste in Kürze", (
                    "<p>mandari 0.12.1 bringt Sicherheitskorrekturen in die Linie 0.12, ohne neue Funktionen "
                    "und ohne Änderungen an der Datenbank. Wir haben die Lücken bei einer internen Prüfung "
                    "gefunden; eine Ausnutzung ist uns nicht bekannt. Wenn Sie mandari selbst betreiben, "
                    "aktualisieren Sie bitte zügig.</p>"
                    "<p>Wenn Sie mandari bei uns nutzen, müssen Sie nichts tun: Unser Betrieb hat die "
                    "Korrekturen bereits.</p>"
                )),
                _release_section("Alle Änderungen im Detail", (
                    "<p>Die Hinweise für das Update finden Sie in den "
                    "<a href=\"https://github.com/mandariOSS/mandari/releases/tag/v0.12.1\">Release-Notes "
                    "auf GitHub</a>.</p>"
                )),
            ],
        },
        # ════════════════════════════════════════════════════════════
        # /releases/mandari-0-11-2/ — mandari 0.11.2, 12.11.2026 (Patch der Linie 0.11)
        # ════════════════════════════════════════════════════════════
        "mandari-0-11-2": {
            "meta": {
                "title": "mandari 0.11.2",
                "version": "0.11.2",
                "release_type": "patch",
                "release_date": "2026-11-12",
                "github_url": "https://github.com/mandariOSS/mandari/releases/tag/v0.11.2",
                "breaking_changes": False,
                "seo_title": "mandari 0.11.2 – Release-Notes",
                "search_description": (
                    "mandari 0.11.2 vom 12. November 2026: die Sicherheitskorrekturen aus 0.12.1 für "
                    "Installationen, die noch bei 0.11 bleiben."
                ),
            },
            "blocks": [
                _release_section("Das Wichtigste in Kürze", (
                    "<p>mandari 0.11.2 bringt die Sicherheitskorrekturen aus "
                    "<a href=\"/releases/mandari-0-12-1/\">mandari 0.12.1</a> in die Linie 0.11, ohne neue "
                    "Funktionen und ohne Änderungen an der Datenbank. Es richtet sich an alle, die mandari "
                    "selbst betreiben und noch nicht auf 0.12 wechseln. Bitte aktualisieren Sie in diesem "
                    "Fall zügig.</p>"
                    "<p>Wenn Sie mandari bei uns nutzen, müssen Sie nichts tun: Unser Betrieb hat die "
                    "Korrekturen bereits.</p>"
                )),
                _release_section("Alle Änderungen im Detail", (
                    "<p>Die Hinweise für das Update finden Sie in den "
                    "<a href=\"https://github.com/mandariOSS/mandari/releases/tag/v0.11.2\">Release-Notes "
                    "auf GitHub</a>.</p>"
                )),
            ],
        },
        # ════════════════════════════════════════════════════════════
        # /releases/mandari-0-12/ — mandari 0.12, 03.11.2026
        # ════════════════════════════════════════════════════════════
        "mandari-0-12": {
            "meta": {
                "title": "mandari 0.12",
                "version": "0.12.0",
                "release_type": "minor",
                "release_date": "2026-11-03",
                "github_url": "https://github.com/mandariOSS/mandari/releases/tag/v0.12.0",
                "breaking_changes": False,
                "seo_title": "mandari 0.12 – Release-Notes",
                "search_description": (
                    "mandari 0.12 vom 3. November 2026: Tagesordnung in der laufenden Fraktionssitzung, "
                    "hybride Sitzungen nach Landesrecht, antragstellende Fraktionen im Bürgerportal und "
                    "Sicherheitskorrekturen."
                ),
            },
            "blocks": [
                _release_section("Das Wichtigste in Kürze", (
                    "<p>mandari 0.12 bündelt die Arbeit seit September. Fraktionen ergänzen die Tagesordnung "
                    "jetzt auch während der Sitzung, die Verwaltung führt präsente, hybride und digitale "
                    "Sitzungen nach den Regeln ihres Landes, und das Bürgerportal zeigt, welche Fraktion einen "
                    "Antrag gestellt hat.</p>"
                    "<p>Das Release schließt außerdem Sicherheitslücken, die wir bei einer internen Prüfung "
                    "gefunden haben. Alle Neuerungen liefen vor der Veröffentlichung bereits im Betrieb.</p>"
                )),
                _release_section("Für Fraktionen: mandari Work", (
                    "<ul>"
                    "<li>In der laufenden Fraktionssitzung lassen sich Tagesordnungspunkte ergänzen, etwa wenn "
                    "zu Beginn eine geänderte Tagesordnung beschlossen wird.</li>"
                    "<li>Tagesordnungspunkte lassen sich in der Planung per Ziehen zwischen öffentlichem und "
                    "nichtöffentlichem Teil verschieben. In den nichtöffentlichen Teil dürfen das nur "
                    "Vereidigte.</li>"
                    "<li>Anträge gehen per E-Mail an die Verwaltung, wenn Ihre Fraktion nicht mit mandari "
                    "Session verbunden ist – als PDF und mit Anhängen.</li>"
                    "<li>Anhänge an Dokumenten laden Sie selbst hoch, benennen sie um oder entfernen sie.</li>"
                    "<li>Verlässt ein Mitglied die Fraktion, bleiben die gemeinsam genutzten Inhalte erhalten.</li>"
                    "</ul>"
                )),
                _release_section("Für Verwaltungen: mandari Session", (
                    "<ul>"
                    "<li>Sitzungen finden präsent, hybrid oder digital statt. mandari prüft das Format gegen "
                    "das Landesrecht, Profile gibt es für alle 16 Länder.</li>"
                    "<li>Die Anwesenheit hält fest, wer vor Ort und wer zugeschaltet ist. Die "
                    "Beschlussfähigkeit berücksichtigt Verbindungsstörungen, die Niederschrift nennt die "
                    "Teilnahmeart.</li>"
                    "<li>Ein aus mandari Work eingereichter Antrag kommt automatisch als PDF an.</li>"
                    "<li>Die Veröffentlichung im Bürgerportal lässt sich vorübergehend abschalten, als Archiv "
                    "behalten oder zurücknehmen – jederzeit umkehrbar.</li>"
                    "<li>Die OParl-Schnittstelle schalten Sie je Mandant frei. E-Mail-Adressen von Personen "
                    "erscheinen dort nur mit Einwilligung.</li>"
                    "</ul>"
                )),
                _release_section("Für Bürger:innen: das Bürgerportal", (
                    "<p>Im <a href=\"/insight/\">Bürgerportal</a> sehen Sie bei Anträgen und Anfragen, welche "
                    "Fraktion sie gestellt hat – auch über die OParl-Schnittstelle. Vorlagen zu "
                    "Bebauungsplänen zeigen den amtlichen Planbereich aus dem Geodienst der Kommune oder des "
                    "Landes NRW.</p>"
                )),
                _release_section("Sicherheit und Betrieb", (
                    "<p>Bei einer internen Sicherheitsprüfung haben wir mehrere Lücken gefunden, darunter eine "
                    "kritische. mandari 0.12 schließt sie, in unserem Betrieb waren die Korrekturen schon vor "
                    "der Veröffentlichung aktiv. Eine Ausnutzung ist uns nicht bekannt. Wenn Sie mandari selbst "
                    "betreiben, aktualisieren Sie bitte zügig. Für die Linie 0.11 gibt es dieselben "
                    "Korrekturen als <a href=\"/releases/mandari-0-11-1/\">mandari 0.11.1</a>.</p>"
                    "<p>Ändern sich Passwort, zweiter Faktor oder Sicherheitsschlüssel Ihres Zugangs, "
                    "informiert mandari Sie per E-Mail.</p>"
                )),
                _release_section("Alle Änderungen im Detail", (
                    "<p>Die vollständige Liste steht im "
                    "<a href=\"https://github.com/mandariOSS/mandari/blob/main/CHANGELOG.md\">Changelog</a>. "
                    "Wenn Sie mandari selbst betreiben, finden Sie die Hinweise für das Update und die "
                    "Einzelheiten zu den Sicherheitskorrekturen in den "
                    "<a href=\"https://github.com/mandariOSS/mandari/releases/tag/v0.12.0\">Release-Notes "
                    "auf GitHub</a>.</p>"
                )),
            ],
        },
        # ════════════════════════════════════════════════════════════
        # /releases/mandari-0-11-1/ — mandari 0.11.1, 03.11.2026 (Patch der Linie 0.11)
        # ════════════════════════════════════════════════════════════
        "mandari-0-11-1": {
            "meta": {
                "title": "mandari 0.11.1",
                "version": "0.11.1",
                "release_type": "patch",
                "release_date": "2026-11-03",
                "github_url": "https://github.com/mandariOSS/mandari/releases/tag/v0.11.1",
                "breaking_changes": False,
                "seo_title": "mandari 0.11.1 – Release-Notes",
                "search_description": (
                    "mandari 0.11.1 vom 3. November 2026: die Sicherheitskorrekturen aus 0.12 für "
                    "Installationen, die noch bei 0.11 bleiben, ohne neue Funktionen."
                ),
            },
            "blocks": [
                _release_section("Das Wichtigste in Kürze", (
                    "<p>mandari 0.11.1 bringt die Sicherheitskorrekturen aus "
                    "<a href=\"/releases/mandari-0-12/\">mandari 0.12</a> in die Linie 0.11 – ohne neue "
                    "Funktionen und ohne Änderungen an der Datenbank. Es richtet sich an alle, die mandari "
                    "selbst betreiben und noch nicht auf 0.12 wechseln. Bitte aktualisieren Sie in diesem "
                    "Fall zügig.</p>"
                    "<p>Wenn Sie mandari bei uns nutzen, müssen Sie nichts tun: Unser Betrieb hat die "
                    "Korrekturen bereits.</p>"
                )),
                _release_section("Alle Änderungen im Detail", (
                    "<p>Die Hinweise für das Update und die Einzelheiten zu den Korrekturen finden Sie in den "
                    "<a href=\"https://github.com/mandariOSS/mandari/releases/tag/v0.11.1\">Release-Notes "
                    "auf GitHub</a>.</p>"
                )),
            ],
        },
        # ════════════════════════════════════════════════════════════
        # /releases/mandari-0-11/ — mandari 0.11, 27.09.2026
        # ════════════════════════════════════════════════════════════
        "mandari-0-11": {
            "meta": {
                "title": "mandari 0.11",
                "version": "0.11.0",
                "release_type": "minor",
                "release_date": "2026-09-27",
                "github_url": "https://github.com/mandariOSS/mandari/releases/tag/v0.11.0",
                "breaking_changes": False,
                "seo_title": "mandari 0.11 – Release-Notes",
                "search_description": (
                    "mandari 0.11 vom 27. September 2026: gemeinsame Sitzungen, geschützte "
                    "Niederschriften, Rückmeldungen zu Anträgen und Umkreissuche im Bürgerportal."
                ),
            },
            "blocks": [
                _release_section("Das Wichtigste in Kürze", (
                    "<p>mandari 0.11 ist das erste Release nach der Beta vom Juli. Es bringt vor allem den "
                    "Sitzungsdienst voran: mandari Session begleitet eine Sitzung jetzt von der Ladung bis zur "
                    "genehmigten Niederschrift. Fraktionen sehen in mandari Work, was aus ihren Anträgen wird, "
                    "und das Bürgerportal findet Vorgänge in Ihrer Nachbarschaft.</p>"
                    "<p>Alle Neuerungen liefen vor der Veröffentlichung bereits im Betrieb. Eine eigene "
                    "Version 0.10 gibt es nicht, ihre Inhalte sind in 0.11 aufgegangen.</p>"
                )),
                _release_section("Für Verwaltungen: mandari Session", (
                    "<ul>"
                    "<li>Gemeinsame Sitzungen mehrerer Gremien. Mehrere Körperschaften lassen sich als Gruppe "
                    "mit einer gemeinsamen Leitstelle führen.</li>"
                    "<li>Ladungen mit Empfangsbestätigung und Rückmeldung. Den Zustellweg legen Sie für jede "
                    "Person fest.</li>"
                    "<li>Nach der Genehmigung ist die Niederschrift geschützt. Korrekturen laufen als "
                    "nachvollziehbare Berichtigung, die öffentliche Fassung erscheint im Bürgerportal und in "
                    "der OParl-Schnittstelle.</li>"
                    "<li>Vorlagen und Anlagen behalten jede Fassung – mit Vergleich und Wiederherstellung.</li>"
                    "<li>Freigaben und Genehmigungen nach dem Vier-Augen-Prinzip, mit Vertretungen.</li>"
                    "<li>Die Sitzungsmappe als ein PDF oder ZIP-Archiv, eigene Nummernkreise für Vorlagen und "
                    "Drucksachen.</li>"
                    "<li>Jede Änderung wird lückenlos und manipulationssicher protokolliert, mit Prüfexport "
                    "und Archiv.</li>"
                    "<li>Neue Mandanten sind mit einem Assistenten in wenigen Schritten arbeitsfähig.</li>"
                    "</ul>"
                )),
                _release_section("Für Fraktionen: mandari Work", (
                    "<p>Ihre Fraktion sieht direkt in mandari Work, was die Verwaltung aus einem eingereichten "
                    "Antrag macht: Vorlagennummer, Beratungsfolge und Beschluss. Neue Mitglieder registrieren "
                    "sich selbst, die Fraktion gibt den Zugang frei. Die Anmeldung schützt ein zweiter Faktor – "
                    "ein Code aus einer App oder ein Sicherheitsschlüssel.</p>"
                )),
                _release_section("Für Bürger:innen: das Bürgerportal", (
                    "<p>Jede Körperschaft hat im <a href=\"/insight/\">Bürgerportal</a> einen eigenen "
                    "Einstieg. Neue Kommunen werden automatisch auf der Karte verortet, bis zur Hausnummer, "
                    "und die Umkreissuche findet Vorgänge rund um Ihre Adresse. Das Portal liest jetzt auch "
                    "Ratsinformationssysteme, die noch den älteren Standard OParl 1.0 verwenden.</p>"
                )),
                _release_section("Sicherheit und Betrieb", (
                    "<p>Rechte und Sichtbarkeit prüft mandari in allen Portalen und Schnittstellen "
                    "durchgängig auf dem Server, sensible Einstellungen liegen verschlüsselt. Updates spielen "
                    "wir mit automatischer Prüfung und Rückfall ein, Schlüssel wechseln wir ohne "
                    "Ausfallzeit.</p>"
                )),
                _release_section("Alle Änderungen im Detail", (
                    "<p>Die vollständige Liste steht im "
                    "<a href=\"https://github.com/mandariOSS/mandari/blob/main/CHANGELOG.md\">Changelog</a>. "
                    "Wenn Sie mandari selbst betreiben, finden Sie die Hinweise für das Update in den "
                    "<a href=\"https://github.com/mandariOSS/mandari/releases/tag/v0.11.0\">Release-Notes "
                    "auf GitHub</a>.</p>"
                )),
            ],
        },
        # ════════════════════════════════════════════════════════════
        # /releases/mandari-0-9-beta/ — mandari 0.9 (Beta), 19.07.2026
        # ════════════════════════════════════════════════════════════
        "mandari-0-9-beta": {
            "meta": {
                "title": "mandari 0.9 (Beta)",
                "version": "0.9.0-beta",
                "release_type": "beta",
                "release_date": "2026-07-19",
                "github_url": "https://github.com/mandariOSS/mandari/releases/tag/v0.9.0-beta",
                "breaking_changes": False,
                "seo_title": "mandari 0.9 (Beta) – Release-Notes",
                "search_description": (
                    "mandari 0.9 (Beta) vom 19. Juli 2026: drei Produkte, OParl-Schnittstelle mit "
                    "Tombstones, Karte, gemeinsamer Editor und Zwei-Faktor-Anmeldung."
                ),
            },
            "blocks": [
                _release_section("Das Wichtigste in Kürze", (
                    "<p>mandari 0.9 ist das erste öffentlich versionierte Release, veröffentlicht am "
                    "19. Juli 2026. Es bündelt den Stand aller drei Produkte – Bürgerportal, Fraktionsarbeit "
                    "und Sitzungsdienst – mit einer offenen OParl-Schnittstelle und der Sicherheitsausstattung "
                    "der Plattform. Die Funktionen sind im Einsatz, einzelne Bereiche verfeinern wir bis zur "
                    "Version 1.0.</p>"
                )),
                _release_section("Für Bürger:innen: das Bürgerportal", (
                    "<p>Das <a href=\"/insight/\">Bürgerportal</a> macht Ratsinformationen ohne Anmeldung und "
                    "ohne Tracking zugänglich. Die Volltextsuche versteht kommunale Begriffe und verzeiht "
                    "Tippfehler, eingescannte Sitzungsdokumente werden automatisch lesbar. Eine Karte zeigt "
                    "Vorgänge in Ihrer Nachbarschaft, jede Kommune hat eigene Seiten.</p>"
                )),
                _release_section("Für Fraktionen: mandari Work", (
                    "<p>Fraktionen bereiten Sitzungen gemeinsam vor – mit Positionen, Notizen und Diskussion "
                    "in Echtzeit. Anträge durchlaufen eine Antragsdatenbank mit Status, Fristen, Checklisten "
                    "und Freigaben. Im gemeinsamen Editor schreiben mehrere Personen zugleich, mit "
                    "Versionshistorie und Export im eigenen Briefkopf. Gastzugänge und ein modulares "
                    "Rechtesystem halten jede Fraktion strikt getrennt.</p>"
                )),
                _release_section("Für Verwaltungen: mandari Session", (
                    "<p>Der Sitzungsdienst verwaltet Sitzungen, Vorlagen und Drucksachen, Anträge und "
                    "Tagesordnungen. Niederschriften durchlaufen eine Genehmigung, Anwesenheit und "
                    "Sitzungsgelder sind erfasst, jede Änderung steht im Protokoll.</p>"
                )),
                _release_section("Offene Schnittstelle: OParl mit Tombstones", (
                    "<p>mandari stellt die zusammengeführten Daten selbst als OParl-1.1-Schnittstelle bereit: "
                    "<a href=\"https://oparl.mandari.de/oparl/v1/system\">oparl.mandari.de</a>. Tombstones "
                    "markieren zurückgezogene Objekte, damit nachnutzende Systeme Löschungen nachvollziehen "
                    "können. Enthalten sind alle zwölf OParl-Objekttypen, seitenweise Abfragen und der Filter "
                    "modified_since.</p>"
                )),
                _release_section("Sicherheit und Betrieb", (
                    "<p>Sensible Inhalte verschlüsselt mandari je Mandant (AES-256-GCM). Die Anmeldung "
                    "unterstützt einen zweiten Faktor, aktive Sitzungen lassen sich verwalten, öffentliche "
                    "Schnittstellen begrenzen die Zahl der Anfragen.</p>"
                )),
                _release_section("Alle Änderungen im Detail", (
                    "<p>Die vollständigen Release-Notes und den Quellcode finden Sie "
                    "<a href=\"https://github.com/mandariOSS/mandari/releases/tag/v0.9.0-beta\">auf GitHub</a>. "
                    "Wie es weitergeht, zeigt die <a href=\"/roadmap/\">Roadmap</a>.</p>"
                )),
            ],
        },
    }


# ════════════════════════════════════════════════════════════════════════
#  COMMAND-KLASSE
# ════════════════════════════════════════════════════════════════════════


class Command(BaseCommand):
    help = "Migriert alle Marketing- und Legal-Pages auf das StreamField-System."

    def add_arguments(self, parser):
        parser.add_argument("--pages", nargs="+", type=str, default=None,
                            help="Optionale Liste von Slugs (Default: alle definierten Pages)")
        parser.add_argument("--force", action="store_true",
                            help="Überschreibt bestehende body-Inhalte")
        parser.add_argument("--marketing-only", action="store_true", help="Nur Marketing-Pages migrieren")
        parser.add_argument("--legal-only", action="store_true", help="Nur Legal-Pages migrieren")

    def handle(self, *args, **options):
        from marketing.models import LegalPage, MarketingPage
        from marketing.blocks import MarketingStreamBlock
        from marketing.management.commands.setup_initial_pages import seeded_custom_template

        marketing_defs = get_marketing_definitions()
        legal_defs = get_legal_definitions()

        slugs_filter = options["pages"]
        force = options["force"]
        marketing_only = options["marketing_only"]
        legal_only = options["legal_only"]

        stream_block = MarketingStreamBlock()

        def migrate(slug, blocks_data, page_class, body_field):
            page = page_class.objects.filter(slug=slug).first()
            if not page:
                self.stdout.write(self.style.ERROR(f"  ✗ {slug}/ - Page nicht in DB"))
                return False

            existing_body = getattr(page, body_field)
            if existing_body and len(list(existing_body)) > 0 and not force:
                self.stdout.write(self.style.WARNING(
                    f"  ◯ {slug}/ - body bereits gefüllt ({len(list(existing_body))} Blöcke), --force"
                ))
                return False

            new_value = StreamValue(stream_block, blocks_data, is_lazy=False)
            setattr(page, body_field, new_value)
            old_template = page.custom_template
            # Standard-Template, außer der Seed nennt ein eigenes (MARKETING_PAGE_META)
            page.custom_template = seeded_custom_template(slug)
            page.save()
            page.save_revision().publish()

            self.stdout.write(self.style.SUCCESS(
                f"  ✓ {slug}/ - {len(blocks_data)} Blöcke (custom_template '{old_template}' → '{page.custom_template}')"
            ))
            return True

        # Marketing-Pages
        if not legal_only:
            self.stdout.write(self.style.MIGRATE_HEADING("\n=== Marketing-Pages ==="))
            for slug, blocks in marketing_defs.items():
                if slugs_filter and slug not in slugs_filter:
                    continue
                migrate(slug, blocks, MarketingPage, "body")

        # Legal-Pages
        if not marketing_only:
            self.stdout.write(self.style.MIGRATE_HEADING("\n=== Legal-Pages ==="))
            for slug, blocks in legal_defs.items():
                if slugs_filter and slug not in slugs_filter:
                    continue
                migrate(slug, blocks, LegalPage, "body_stream")

        self.stdout.write("\n" + self.style.SUCCESS("Migration komplett."))
