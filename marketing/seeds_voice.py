"""
Seed-Inhalt der Produktseite /voice/ (mandari Voice) und der Preise für mandari Voice auf /preise/.

mandari Voice überträgt Gremiensitzungen, untertitelt sie live und macht aus der Aufnahme eine prüffertige
Niederschrift mit Sprechernamen. Die Seite folgt der Dramaturgie Vision, Verständnis, Lösung, Beweis, Einladung:

* Seitenkopf mit dem Claim, ein Satz, ein Aufruf (Bild folgt: ``PRODUKTE["voice"]`` in
  ``marketing/templatetags/baender.py``, bis dahin kompakt ohne Bild),
* „Läuft neben Ihrem Ratsinformationssystem. Oder ganz ohne.“ früh und mit Randspalte: Voice ist ein eigenes Produkt
  mit eigenem Zugang, mandari Session ist keine Voraussetzung,
* Ablauf einer Sitzung als Kette wie auf /kommunen/: ein echter Bildschirm aus der Demo (Tagesordnung mit Datenschutz
  je Punkt) und je Schritt, was daraus entsteht,
* die fünf Bausteine nach Paket gegliedert (beide Pakete, nur Komplett, Gerät dazu), Grundsätze als Zusagen,
  Betrieb, Preis-Teaser, häufige Fragen, Einladung.

Überarbeitung 25.11.2026 (Prüfung mit den Skills impeccable und web-design-guidelines): Der Leitsatz „Was im Rat
öffentlich gesagt wird, gehört allen.“ ist entfallen (Riesenüberschrift mit Leerfläche, Werbesatz); sein Inhalt
steht jetzt in der Kette. Im Preissatz sind nur noch die Preise fett.

Vorgaben (Abstimmung mit Sven, 24.11.2026):

* nichts erfinden: keine Kunden, Referenzen, Nutzerzahlen, Zitate oder Prozentangaben zur Zeitersparnis; Stand
  „Pilotphase“ nur als Etikett, dazu die Einladung „Pilotkommunen gesucht“, Pilotkonditionen stehen nicht hier,
* keine Wettbewerber (Anbieter anderer Transkriptions- oder Streamingdienste); Ratsinformationssysteme stehen nur als
  Systeme da, neben denen Voice läuft,
* Funktionen nach dem Stand des Dienstes mandari-voice (README und docs/ dort, 24.11.2026); keine Hostnamen, keine
  Infrastruktur, keine internen Preise,
* Preise brutto inklusive 19 % MwSt., Monatspreis bei Jahresvertrag, der Jahrespreis entspricht zehn Monatspreisen;
  „unbegrenzt für alle Gremiensitzungen“ statt Sitzungsstunden, interne Besprechungen der Verwaltung auf Anfrage.

Nach Änderungen: ``refresh_seeded_page voice --force`` und, wenn die Preise betroffen sind,
``refresh_seeded_page preise --force``.
"""

from __future__ import annotations

from marketing import seeds_muster as m

KONTAKT = "/kontakt/?subject=mandari-Voice#termin"
PROBEPHASE_URL = "/kontakt/?subject=mandari-Voice-Probephase#termin"
PREISE_URL = "/preise/#addons"
PILOT = "Pilotphase"

#: Gremien, die in jedem Paket enthalten sind (statt Sitzungsstunden)
GREMIEN = "Rat, Ausschüsse, Beiräte, Bezirksvertretungen, Ortsräte"

MWST = 0.19


def euro(betrag, *, ab=False):
    """Betrag in Euro wie auf der Website: 1990 → „1.990 €“, 39.9 → „39,90 €“."""
    text = (f"{betrag:,.0f}" if float(betrag).is_integer() else f"{betrag:,.2f}")
    text = text.replace(",", "#").replace(".", ",").replace("#", ".") + " €"
    return f"ab {text}" if ab else text


def netto(brutto):
    return euro(round(brutto / (1 + MWST), 2))


#: Klassen nach Einwohnerzahl wie bei mandari Session; Landkreise zählen eine Klasse unter ihrer Einwohnerzahl.
#: Je Klasse: Kürzel, höchste Einwohnerzahl, Einwohnerzahl als Text, Voice Minutes im Monat, Einrichtung Minutes,
#: Voice Komplett im Monat, Einrichtung Komplett (brutto inklusive 19 % MwSt.). Vorschlag 3 vom 25.11.2026
#: (intern markt/voice_2026-11/PREISE_VOICE.md); in XXL ist die Einrichtung ein Ab-Preis.
VOICE_KLASSEN = (
    ("XS", 5_000, "bis 5.000", 79, 490, 199, 990),
    ("S", 20_000, "5.001 bis 20.000", 119, 490, 290, 990),
    ("M", 50_000, "20.001 bis 50.000", 199, 490, 490, 990),
    ("L", 100_000, "50.001 bis 100.000", 290, 990, 790, 1_990),
    ("XL", 250_000, "100.001 bis 250.000", 449, 990, 1_190, 1_990),
    ("XXL", 500_000, "250.001 bis 500.000", 690, 1_990, 1_790, 3_990),
)
EINRICHTUNG_AB = {"XXL"}

#: Dieselben Klassen als Text: Kürzel, Einwohnerzahl, Minutes, Einrichtung Minutes, Komplett, Einrichtung Komplett
KLASSEN = tuple(
    (kuerzel, text, euro(minutes), euro(e_minutes, ab=kuerzel in EINRICHTUNG_AB), euro(komplett),
     euro(e_komplett, ab=kuerzel in EINRICHTUNG_AB))
    for kuerzel, _bis, text, minutes, e_minutes, komplett, e_komplett in VOICE_KLASSEN
)
MINUTES_AB = KLASSEN[0][2]
KOMPLETT_AB = KLASSEN[0][4]
MINUTES_AB_NETTO = netto(VOICE_KLASSEN[0][3])
JAHR_AB = euro(VOICE_KLASSEN[0][3] * 10)

#: Probephase Voice Minutes (Entscheidung Sven, 24.11.2026)
PROBEPHASE = 357
PROBEPHASE_PREIS = euro(PROBEPHASE)
PROBEPHASE_NETTO = "300 €"

BRIDGE = 1_990
BRIDGE_PREIS = euro(BRIDGE)
#: Nachlass auf die laufenden Kosten von mandari Voice (Monats- und Jahrespreise), wenn die Kommune mandari Session
#: nutzt; Einrichtung, Voice Bridge und Einbau sind ausgenommen (Sven 25.11.2026)
NACHLASS_SESSION_PROZENT = 20
NACHLASS_SESSION = f"{NACHLASS_SESSION_PROZENT} %"


# ── /preise/ ─────────────────────────────────────────────────────────────────


def uebersicht_zeile():
    """Zeile von mandari Voice in der Übersicht „Alle Produkte“ auf /preise/."""
    return m.zeile("mandari Voice", "Sitzungen übertragen, live untertiteln und als Niederschrift mit "
                   "Sprechernamen abschließen. Mit oder ohne mandari Session, neben jedem Ratsinformationssystem.",
                   url="/voice/", ort="für Verwaltungen", stand=f"ab {MINUTES_AB} im Monat", status="zahl")


def zusatz_gruppe():
    """Gruppe „mandari Voice“ in der Liste „Zusatzleistungen“ auf /preise/ (#addons): Probephase, Gerät und was es
    auf Anfrage gibt. Preise je Einwohnerzahl und der Nachlass mit mandari Session stehen im Preisrechner."""
    return m.gruppe(
        "mandari Voice",
        m.zeile("Probephase Voice Minutes",
                "Drei Monate alle Funktionen von Voice Minutes, Einrichtung mit Standardvorlage und eine "
                "Online-Einführung. Schließen Sie danach ab, rechnen wir den Betrag auf die Einrichtung an.",
                url=PROBEPHASE_URL, ort=f"drei Monate, {PROBEPHASE_NETTO} netto",
                stand=PROBEPHASE_PREIS, status="zahl"),
        m.zeile("Voice Bridge", "Vorkonfiguriertes Gerät für einen Sitzungssaal: liest die Mikrofon-Ereignisse der "
                "Konferenzanlage, nimmt Einzelspuren auf und sendet den Stream. Die Fernwartung ist in Voice "
                "Komplett enthalten.", ort="einmalig", stand=f"{BRIDGE_PREIS} je Saal", status="zahl"),
        m.zeile("Einbau vor Ort", "Anschluss an Konferenzanlage, Audionetz und Kamera im Saal.",
                stand="nach Aufwand", status="zahl"),
        m.zeile("Eigene GPU", "Rechenleistung für die KI nur für Ihre Kommune.", stand="auf Anfrage", status="zahl"),
        m.zeile("Selbstbetrieb", "mandari Voice im eigenen Rechenzentrum, Betrieb und Updates mit einem "
                "Betreuungsvertrag.", stand="auf Anfrage", status="zahl"),
        m.zeile("Interne Besprechungen", "Dienstbesprechungen der Verwaltung außerhalb der Gremien, etwa über Teams "
                "oder Zoom, gehören nicht zu den Paketen.", stand="auf Anfrage", status="zahl"),
    )


# ── /voice/ ──────────────────────────────────────────────────────────────────


def seite():
    """Blockliste von /voice/."""
    from marketing import preisrechner
    from marketing.management.commands.migrate_pages_to_streamfield import cta

    rechner = preisrechner.adresse(fuer="verwaltung", voice="minutes")

    return [
        ("hero", {
            "badge_text": "", "badge_icon": "", "badge_color": "primary",
            "title": "Demokratie hörbar machen.", "title_highlight": "",
            "subline": (
                "Von der ersten Wortmeldung bis zur fertigen Niederschrift: mandari Voice überträgt Ihre Sitzung, "
                "untertitelt sie live in mehreren Sprachen und macht daraus eine prüffertige Niederschrift mit "
                "Sprechernamen."
            ),
            "subline_secondary": "",
            "ctas": [cta("Erstgespräch vereinbaren", KONTAKT), cta("Preis berechnen", rechner, style="outline")],
            "background_color": "primary",
        }),
        # Muster 5a: eigenständig, mit Stichworten; rechts Stand und Anbindung
        m.randspalte(
            "Läuft neben Ihrem Ratsinformationssystem. Oder ganz ohne.",
            "<p><strong>Mit Ihrem RIS.</strong> mandari Voice läuft neben SessionNet, ALLRIS, SD.NET, regisafe und "
            "jedem anderen Ratsinformationssystem. Spricht Ihr System OParl, übernimmt Voice Sitzung, Tagesordnung, "
            "Vorlagen und Personen von dort. Die fertige Niederschrift geht als Übergabepaket zurück: Word, PDF und "
            "die Daten der Sitzung nach OParl.</p>"
            "<p><strong>Ganz ohne RIS.</strong> Legen Sie die Sitzung in Voice an und laden Sie Tagesordnung und "
            "Vorlagen hoch, als PDF, Word oder Scan. Gescannte Seiten liest Voice per Texterkennung.</p>"
            "<p><strong>Eigener Zugang.</strong> Ihre Beschäftigten melden sich über das Verzeichnis Ihrer Kommune an, "
            "per SAML oder OpenID Connect und mit zweitem Faktor. Ein mandari-Konto braucht niemand, die Rollen "
            "vergibt Ihre Verwaltung.</p>"
            "<p><strong>Mit mandari Session verbunden.</strong> Arbeitet Ihre Kommune mit mandari Session, kommen "
            "Tagesordnungspunkt und Abstimmungsergebnis live aus dem Sitzungscockpit, und die Niederschrift geht je "
            "Tagesordnungspunkt als Vorschlag zurück in den Sitzungsdienst.</p>",
            [
                m.rand_fakten("mandari Voice", ("Für", "Verwaltungen und ihre Gremien"), ("Stand", PILOT)),
                m.rand_fakten("Anbindung", ("Ratsinformationssystem", "über OParl 1.0 und 1.1"),
                              ("Ohne RIS", "PDF, Word und Scans"), ("Anmeldung", "SAML oder OpenID Connect")),
                m.rand_links("Mehr dazu", ("Was die OParl-Schnittstelle ist", "/oparl-schnittstelle/"),
                             ("mandari Session für den Sitzungsdienst", "/kommunen/")),
            ],
            subline="mandari Voice ist ein eigenes Produkt mit eigenem Zugang. Sie brauchen dafür weder mandari "
                    "Session noch einen Wechsel Ihres Systems.",
            anchor="ris",
        ),
        # Muster 11c wie auf /kommunen/: links die Aussage, rechts ein echter Bildschirm aus der Demo, darunter die
        # Schritte einer Sitzung mit dem, was aus jedem entsteht
        m.kette(
            "Eine Sitzung mit mandari Voice.",
            [m.kettenschritt("Vorbereiten",
                             "Tagesordnung und Vorlagen kommen über OParl oder als Upload. Je Punkt legen Sie fest, "
                             "was öffentlich ist; der Sitzplan verbindet Mikrofon und Person.",
                             "Tagesordnung mit Datenschutz je Punkt, Sitzplan", ort="vor der Sitzung"),
             m.kettenschritt("Aufnehmen und übertragen",
                             "Voice Bridge, Videokonferenz oder Browser liefern den Ton, eine fertige Aufnahme laden "
                             "Sie hoch. Stream und Untertitel laufen live, nichtöffentliche Teile bleiben dunkel.",
                             "Aufnahme; mit Voice Komplett Livestream und Untertitel", ort="in der Sitzung"),
             m.kettenschritt("Entwurf",
                             "Voice schreibt das Transkript mit Sprechernamen und je Tagesordnungspunkt einen "
                             "Entwurf: Ergebnis-, Verlaufs- oder Wortprotokoll.",
                             "Transkript und Entwurf je Tagesordnungspunkt", ort="nach der Sitzung"),
             m.kettenschritt("Prüfen und zeichnen",
                             "Die Schriftführung prüft Satz für Satz mit Ton und gibt frei, der Vorsitz zeichnet.",
                             "Niederschrift als Word und PDF, Übergabepaket für Ihr RIS, auf Wunsch in Leichter "
                             "Sprache", ort="Schriftführung und Vorsitz"),
             m.kettenschritt("Genehmigen und löschen",
                             "Nach der Genehmigung durch das Gremium löscht Voice Ton, Transkript und Entwürfe.",
                             "Löschnachweis; die genehmigte Niederschrift bleibt", ort="das Gremium")],
            produkt="voice", bild="voice-tagesordnung",
            spalten=["Schritt", "In mandari Voice", "Daraus entsteht"],
            subline="Übertragung, Untertitel und Niederschrift sind in vielen Kommunen drei getrennte Aufgaben mit "
                    "viel Handarbeit. In mandari Voice ist es ein Ablauf: Was im Saal gesprochen wird, läuft live in "
                    "den Stream, erscheint als Untertitel und wird zur Niederschrift.",
            anchor="ablauf",
        ),
        # Muster 3: die fünf Bausteine mit dem Paket, in dem sie enthalten sind
        m.register(
            "Fünf Bausteine, ein Ablauf.",
            [m.gruppe(
                "In beiden Paketen",
                m.zeile("Voice Minutes", "Aufnahme hochladen oder im Browser aufnehmen, Tagesordnung per OParl oder "
                        "Upload. Transkript mit Sprechernamen, Entwurf je Tagesordnungspunkt als Ergebnis-, Verlaufs- "
                        "oder Wortprotokoll, auf Wunsch in Leichter Sprache. Der Abgleich mit früheren "
                        "Niederschriften des Gremiums findet Schreibweisen, offene Aufträge und Wiedervorlagen. Im "
                        "Editor hören Sie jeden Satz nach; die Schriftführung gibt frei, der Vorsitz zeichnet. Export "
                        "als Word, PDF und Untertitel, Übergabe ans RIS, Löschung nach Genehmigung mit Nachweis.",
                        ort="die Niederschrift")),
             m.gruppe(
                "Nur in Voice Komplett",
                m.zeile("Voice Stream", "Livestream über SRT, RTMP oder WHIP, Player ohne Tracking. Regie mit "
                        "Blackout für nichtöffentliche Teile, eigene Bauchbinden mit den Namen aus der Tagesordnung, "
                        "Mediathek mit Kapiteln je Tagesordnungspunkt und Sprungmarken je Redebeitrag.",
                        ort="die Übertragung"),
                m.zeile("Voice Live", "Untertitel in Echtzeit und Übersetzung in die 24 Amtssprachen der EU, für die "
                        "Saalanzeige, den Live-Ticker und den Stream. Die Schriftführung korrigiert live; die genaue "
                        "Fassung entsteht nach der Sitzung in einem zweiten Lauf.",
                        ort="die Untertitel"),
                m.zeile("Voice Connect", "Hybride Sitzungen mit Zoom, Microsoft Teams, Webex, OpenTalk, "
                        "BigBlueButton und Jitsi. Die Namen der Online-Teilnehmenden kommen von der Plattform.",
                        ort="die hybride Sitzung")),
             m.gruppe(
                "Zu beiden Paketen dazu",
                m.zeile("Voice Bridge", "Das Gerät im Sitzungssaal liest die Mikrofon-Ereignisse der "
                        "Konferenzanlage (Bosch DICENTIS, Televic, Shure, Sennheiser), nimmt Einzelspuren über AES67 "
                        "auf, sendet per SRT und ruft Kamera-Presets ab. Es baut nur ausgehende Verbindungen auf, "
                        "einen offenen Port braucht es nicht.",
                        ort="das Gerät im Saal, je Saal"),
             )],
            spalten=["Baustein", "Was er leistet"],
            subline="Voice Minutes ist der Kern. Voice Komplett nimmt Stream, Live und Connect dazu, Voice Bridge "
                    "bringt den Saal an.",
            anchor="bausteine",
        ),
        # Muster 5b: Grundsätze als Zusagen
        m.begriffe(
            "Worauf Sie sich verlassen können",
            [
                m.begriff("Namen ohne Stimmbiometrie",
                          "Wer spricht, erkennt Voice am offenen Mikrofon und am Sitzplan, an der Rednerliste, an "
                          "der Worterteilung im Text und in hybriden Sitzungen am Konto der Videokonferenz. "
                          "Stimmprofile und Gesichtserkennung gibt es nicht."),
                m.begriff("Datenschutz als Automatik",
                          "Einwohnerfragestunde und Personalsachen schneidet Voice aus dem Ton, bevor eine KI ihn "
                          "verarbeitet. Nichtöffentliche Punkte bleiben ausgeschlossen, bis das Gremium sie mit "
                          "dokumentierter Rechtsgrundlage freischaltet; dann laufen sie nur über geschützte "
                          "Infrastruktur. Stream und Untertitel bleiben in diesen Teilen dunkel."),
                m.begriff("Die KI schreibt Entwürfe, Menschen entscheiden",
                          "Beschlusstext und Abstimmungsergebnis kommen aus der Vorlage, der Konferenzanlage oder der "
                          "Eingabe der Schriftführung, nie aus dem Ton. Die Schriftführung gibt frei, der Vorsitz "
                          "zeichnet."),
                m.begriff("Löschung mit Nachweis",
                          "Jede Sitzung hat einen eigenen Schlüssel. Nach der Genehmigung löscht Voice Ton, "
                          "Transkript und Entwürfe, verwirft den Schlüssel und stellt einen Löschnachweis aus."),
                m.begriff("Offene Modelle, offen benannt",
                          "Voice arbeitet mit Open-Source-Modellen. Jeder Entwurf speichert Modell und Promptversion, "
                          "die Niederschrift nennt die eingesetzten Modelle."),
                m.begriff("Open Source",
                          "mandari Voice steht unter AGPL-3.0, wie die ganze Plattform: Sie dürfen den Code prüfen, "
                          "ändern und selbst betreiben."),
                m.begriff("Barrierefrei von Anfang an",
                          "Live-Untertitel unterstützen Sie bei den Untertiteln für Live-Inhalte nach WCAG 1.2.4 und "
                          "BITV 2.0. Die Niederschrift gibt es auf Wunsch zusätzlich in Leichter Sprache."),
            ],
            subline="Ohne Stimmbiometrie, ohne US-Cloud, mit offen benannten Open-Source-Modellen. Diese Zusagen "
                    "gelten in jeder Sitzung.",
            anchor="grundsaetze",
        ),
        # Muster 8: drei Wege des Betriebs nach denselben Kriterien
        m.vergleich(
            "Betrieb, wie Ihre Kommune ihn braucht.",
            [("Betrieb durch mandari", "als Dienst"), ("Mit Ihrem KI-Endpunkt", "Betrieb durch mandari, KI bei Ihnen"),
             ("Selbstbetrieb", "im eigenen Rechenzentrum")],
            [
                ("Voice läuft", ["in Rechenzentren in Deutschland", "in Rechenzentren in Deutschland",
                                 "bei Ihnen oder Ihrem IT-Dienstleister"]),
                ("Öffentliche Teile", ["KI-Verarbeitung in der EU", "über den KI-Endpunkt Ihrer Kommune",
                                       "über Ihren eigenen Endpunkt"]),
                ("Nichtöffentliche Teile", ["nur nach Freischaltung, auf BSI-C5-testierter Infrastruktur in "
                                            "Deutschland", "nur nach Freischaltung, über Ihren geschützten Endpunkt",
                                            "nur nach Freischaltung, auf Ihrer Infrastruktur"]),
                ("Updates und Sicherung", ["mandari", "mandari", "Ihre IT, auf Wunsch mit Betreuungsvertrag"]),
            ],
            subline="Die Software ist in allen Fällen dieselbe und steht unter AGPL-3.0. Sie entscheiden, wo Voice "
                    "läuft und welche KI Ihre Sitzungen verarbeitet.",
            anchor="betrieb",
            note="<p>Gesendet wird nur an KI-Endpunkte, die für Ihre Kommune freigegeben sind, und mit Ihren Daten "
                 "wird kein Modell trainiert. Auf Wunsch rechnet eine eigene GPU nur für Ihre Kommune.</p>",
        ),
        # Muster 9a: Preis im Satz, rechts wie gerechnet wird
        m.zahlensatz(
            "Was mandari Voice kostet",
            f"Voice Minutes gibt es ab <b>{MINUTES_AB}</b> im Monat, Voice Komplett ab <b>{KOMPLETT_AB}</b>. Keine "
            "Stundenkontingente, keine Nutzerlizenzen: alle Gremiensitzungen und alle Nutzer:innen sind dabei.",
            rand="<p>Monatspreise nach Einwohnerzahl bei Jahresvertrag, inklusive 19 % MwSt. Die Einrichtung umfasst "
                 "Ihre Word-Vorlage und die Anmeldung über Ihr Verzeichnis. Zum Kennenlernen: drei Monate Voice "
                 f"Minutes für {PROBEPHASE_PREIS}.</p>"
                 f"<p><a href=\"{rechner}\">Preis für Ihre Kommune berechnen</a></p>",
            anchor="preise",
        ),
        ("accordion_faq", {
            "header": m.kopf("Häufige Fragen zu mandari Voice", "Steht Ihre Frage nicht dabei? Schreiben Sie uns."),
            "anchor_id": "faq", "background": "white",
            "rand": [
                m.rand_fakten("Direkt fragen", ("E-Mail", "hello@mandari.de"),
                              ("Antwort", "in der Regel innerhalb eines Werktags")),
                m.rand_links("Zum Nachlesen", ("Preis für Ihre Kommune berechnen", rechner),
                             ("OParl-Schnittstelle", "/oparl-schnittstelle/"),
                             ("mandari Session", "/kommunen/")),
            ],
            "items": [
                {"question": "Brauchen wir dafür mandari Session?",
                 "answer": "<p>Nein. mandari Voice ist ein eigenes Produkt mit eigenem Zugang und läuft neben jedem "
                           "Ratsinformationssystem, über OParl oder ganz ohne Schnittstelle. Ein mandari-Konto "
                           "braucht niemand.</p>"
                           "<p>Arbeitet Ihre Kommune mit mandari Session, greifen beide ineinander: "
                           "Tagesordnungspunkt und Abstimmungsergebnis kommen live aus dem Sitzungscockpit, die "
                           f"Niederschrift geht als Vorschlag zurück. Dann gibt es {NACHLASS_SESSION} Nachlass auf "
                           "mandari Voice.</p>"},
                {"question": "Erkennt mandari Voice Stimmen?",
                 "answer": "<p>Nein. Es gibt keine Stimmprofile und keine Gesichtserkennung. Wer spricht, ergibt sich "
                           "aus dem offenen Mikrofon der Konferenzanlage und dem Sitzplan, aus der Rednerliste, aus der "
                           "Worterteilung im Text und in hybriden Sitzungen aus dem Konto der Videokonferenz. Wo das "
                           "nicht reicht, ordnet die Schriftführung zu.</p>"},
                {"question": "Wo laufen die Daten?",
                 "answer": "<p>In Deutschland und in der EU. mandari Voice läuft in Rechenzentren in Deutschland, die "
                           "KI verarbeitet öffentliche Teile in der EU, und mit Ihren Daten wird kein Modell "
                           "trainiert. Nichtöffentliche Tagesordnungspunkte verarbeitet Voice nur, wenn das Gremium "
                           "sie mit dokumentierter Rechtsgrundlage freigeschaltet hat, und dann nur auf "
                           "BSI-C5-testierter Infrastruktur in Deutschland.</p>"
                           "<p>Sie können auch den KI-Endpunkt Ihrer Kommune anbinden oder Voice ganz selbst "
                           "betreiben. Gesendet wird nur an Endpunkte, die für Ihre Kommune freigegeben sind.</p>"},
                {"question": "Was passiert mit der Aufnahme?",
                 "answer": "<p>Sie liegt verschlüsselt, mit einem eigenen Schlüssel je Sitzung. Einwohnerfragestunde "
                           "und Personalsachen schneidet Voice heraus, bevor eine KI sie verarbeitet. Nach der "
                           "Genehmigung der Niederschrift löscht Voice Ton, Transkript und Entwürfe, verwirft den "
                           "Schlüssel der Sitzung und stellt einen Löschnachweis aus. Er nennt auch die Frist, bis zu "
                           "der verschlüsselte Sicherungen noch bestehen.</p>"
                           "<p>Die genehmigte Niederschrift behalten Sie. Für Aufzeichnungen in der Mediathek legen Sie "
                           "eine eigene Frist fest.</p>"},
                {"question": "Wer schreibt Beschlüsse und Abstimmungsergebnisse?",
                 "answer": "<p>Nicht die KI. Beschlusstext und Abstimmungsergebnis kommen aus der Vorlage, aus der "
                           "Konferenzanlage, aus mandari Session oder aus der Eingabe der Schriftführung. Die KI "
                           "entwirft den Verlauf, und jeden Satz können Sie im Editor nachhören.</p>"},
                {"question": "Welche Regelungen braucht unsere Kommune?",
                 "answer": "<p>Für Aufzeichnung und Übertragung in der Regel eine Regelung in Geschäftsordnung oder "
                           "Hauptsatzung, je nach Umfang dazu eine Datenschutz-Folgenabschätzung. Voice erstellt "
                           "dafür Entwürfe aus Ihren Einstellungen: Musterklauseln für Geschäftsordnung und "
                           "Hauptsatzung, eine Vorlage für die Datenschutz-Folgenabschätzung und den Aushang nach "
                           "Art. 13 DSGVO. Prüfen lassen Sie die Texte wie jede Änderung des Ortsrechts.</p>"},
            ],
        }),
        m.einladung(
            "Pilotkommunen gesucht.",
            f"Testen Sie Voice Minutes drei Monate lang mit Ihren eigenen Sitzungen, für {PROBEPHASE_PREIS} inklusive "
            "Mehrwertsteuer. Schließen Sie danach ab, rechnen wir den Betrag auf die Einrichtung an. Im Erstgespräch "
            "klären wir Ihre Gremien, die Technik im Saal und den Zeitplan.",
            "Erstgespräch vereinbaren", KONTAKT,
            link_label="Probephase anfragen", link_url=PROBEPHASE_URL,
            wege=[("E-Mail", "hello@mandari.de", ""), ("Gespräch", "per Video, am Telefon oder in Münster", ""),
                  ("Preise", "Preis berechnen", rechner),
                  ("Mit mandari Session", "Sitzungsdienst", "/kommunen/")],
        ),
    ]
