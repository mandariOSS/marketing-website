"""
Seed-Inhalt der Produktseite /voice/ (mandari Voice) und der Preise für mandari Voice auf /preise/.

mandari Voice macht aus der Aufnahme einer Gremiensitzung einen Entwurf der Niederschrift mit Namen und
überträgt die Sitzung auf Wunsch live mit Untertiteln. Die Seite folgt der Dramaturgie Vision, Verständnis, Lösung, Beweis, Einladung:

* Seitenkopf mit dem Claim, ein Satz, ein Aufruf (Bild folgt: ``PRODUKTE["voice"]`` in
  ``marketing/templatetags/baender.py``, bis dahin kompakt ohne Bild),
* „Mit oder ohne Ratsinformationssystem“ früh und mit Randspalte: Voice ist ein eigenes Produkt
  mit eigenem Zugang, mandari Session ist keine Voraussetzung,
* Ablauf einer Sitzung als Kette wie auf /kommunen/: ein echter Bildschirm aus der Demo (Tagesordnung mit Datenschutz
  je Punkt) und je Schritt, was daraus entsteht,
* die fünf Bausteine nach Paket gegliedert (beide Pakete, nur Komplett, Gerät auf Wunsch), Grundsätze als Zusagen,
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

Voice Bridge (Sven, 02.12.2026): Die Software ist Teil beider Pakete und läuft auf dem Laptop der Schriftführung, der
an die Konferenzanlage kommt. Wer einen festen Rechner im Saal will, zahlt das Gerät einmalig je Saal; Updates laufen
über das Abo, eine eigene Gebühr für die Fernwartung gibt es nicht.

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
#: nutzt; Einrichtung, das Gerät für Voice Bridge und Einbau sind ausgenommen (Sven 25.11.2026)
NACHLASS_SESSION_PROZENT = 20
NACHLASS_SESSION = f"{NACHLASS_SESSION_PROZENT} %"


# ── /preise/ ─────────────────────────────────────────────────────────────────


def uebersicht_zeile():
    """Zeile von mandari Voice in der Übersicht „Alle Produkte“ auf /preise/."""
    return m.zeile("mandari Voice", "Aus der Aufnahme Ihrer Sitzung wird ein Entwurf der Niederschrift, auf "
                   "Wunsch mit Livestream und Untertiteln. Läuft neben jedem Ratsinformationssystem.",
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
        m.zeile("Voice Bridge als Gerät", "Voice Bridge ist in beiden Paketen enthalten und läuft auf dem Laptop "
                "Ihrer Schriftführung. Soll sie fest im Saal laufen, liefern wir ein vorkonfiguriertes Gerät. Es "
                "nimmt zusätzlich jedes Mikrofon als eigene Spur auf. Updates kommen über Ihr Abo.",
                ort="einmalig", stand=f"{BRIDGE_PREIS} je Saal", status="zahl"),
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
    """Blockliste von /voice/.

    Texte überarbeitet 26.11.2026 (Sven: „zu sehr KI“): kurze Sätze aus Sicht der Schriftführung, Überschriften sagen,
    worum es geht, keine fetten Stichworte vor Absätzen, keine Slogans. Abgeglichen mit Vorschlägen eines zweiten
    Modells und dem Ton von SpeechMind (Nutzen zuerst, „Sie behalten das letzte Wort“), ohne erfundene Zahlen.
    """
    from marketing import preisrechner
    from marketing.management.commands.migrate_pages_to_streamfield import cta

    rechner = preisrechner.adresse(fuer="verwaltung", voice="minutes")

    return [
        ("hero", {
            "badge_text": "", "badge_icon": "", "badge_color": "primary",
            "title": "Nach der Sitzung liegt der Entwurf bereit.", "title_highlight": "",
            "subline": (
                "mandari Voice macht aus der Aufnahme Ihrer Sitzung einen Entwurf der Niederschrift, mit den Namen der "
                "Redner:innen. Ihre Schriftführung prüft, korrigiert und gibt frei. Auf Wunsch übertragen Sie die "
                "Sitzung live, mit Untertiteln in mehreren Sprachen."
            ),
            "subline_secondary": "",
            "ctas": [cta("Erstgespräch vereinbaren", KONTAKT), cta("Preis berechnen", rechner, style="outline")],
            "background_color": "primary",
        }),
        # Muster 5a: eigenständig neben jedem RIS, rechts Stand und Anbindung
        m.randspalte(
            "Mit oder ohne Ratsinformationssystem",
            "<p>Voice läuft neben jedem Ratsinformationssystem, ob SessionNet, ALLRIS, SD.NET oder regisafe. Bietet "
            "Ihr System eine OParl-Schnittstelle, holt sich Voice Sitzung, Tagesordnung, Vorlagen und Personen von "
            "dort. Die fertige Niederschrift geht als Word-Datei und PDF zurück, zusammen mit den Daten der Sitzung "
            "im OParl-Format.</p>"
            "<p>Ohne Schnittstelle geht es auch. Sie legen die Sitzung direkt in Voice an und laden Tagesordnung und "
            "Vorlagen hoch, als PDF, Word-Datei oder Scan. Auch gescannte Seiten kann Voice lesen.</p>"
            "<p>Ihre Beschäftigten melden sich mit dem Zugang an, den sie aus Ihrer Verwaltung kennen, über SAML oder "
            "OpenID Connect und mit zweitem Faktor. Ein eigenes mandari-Konto braucht niemand, und die Rollen vergibt "
            "Ihre Verwaltung.</p>"
            "<p>Arbeitet Ihre Kommune schon mit mandari Session, greifen beide ineinander: Tagesordnungspunkt und "
            "Abstimmungsergebnis kommen live aus dem Sitzungscockpit, und der Entwurf landet je Tagesordnungspunkt "
            "als Vorschlag im Sitzungsdienst.</p>",
            [
                m.rand_fakten("mandari Voice", ("Für", "Verwaltungen und ihre Gremien"), ("Stand", PILOT)),
                m.rand_fakten("Anbindung und Anmeldung", ("Ratsinformationssystem", "über OParl 1.0 und 1.1"),
                              ("Dateien hochladen", "PDF, Word und Scans"), ("Anmeldung", "SAML oder OpenID Connect")),
                m.rand_links("Mehr dazu", ("So funktioniert die OParl-Schnittstelle", "/oparl-schnittstelle/"),
                             ("mandari Session für den Sitzungsdienst", "/kommunen/"),
                             ("mandari Voice im Vergleich", "/vergleich/mandari-voice/")),
            ],
            subline="Sie müssen nichts umstellen. mandari Voice hat einen eigenen Zugang und läuft neben dem System, "
                    "das Sie heute nutzen. mandari Session brauchen Sie dafür nicht.",
            anchor="ris",
        ),
        # Muster 11c wie auf /kommunen/: links die Aussage, rechts ein echter Bildschirm aus der Demo, darunter die
        # Schritte einer Sitzung mit dem, was aus jedem entsteht
        m.kette(
            "So läuft eine Sitzung mit Voice ab",
            [m.kettenschritt("Sitzung vorbereiten",
                             "Tagesordnung und Vorlagen holt Voice aus Ihrem Ratsinformationssystem, oder Sie laden "
                             "sie hoch. Für jeden Punkt legen Sie fest, ob er öffentlich ist. Im Sitzplan ordnen Sie "
                             "jedem Mikrofon eine Person zu.",
                             "Tagesordnung mit Datenschutz je Punkt und Sitzplan", ort="vor der Sitzung"),
             m.kettenschritt("Aufnehmen und übertragen",
                             "Den Ton liefert die Konferenzanlage über Voice Bridge, die Videokonferenz oder einfach "
                             "der Browser. Eine fertige Aufnahme können Sie auch hochladen. Mit Voice Komplett laufen "
                             "Stream und Untertitel live, bei nichtöffentlichen Punkten bleiben beide aus.",
                             "Aufnahme, mit Voice Komplett auch Livestream und Untertitel", ort="in der Sitzung"),
             m.kettenschritt("Entwurf schreiben",
                             "Ist die Sitzung vorbei, schreibt Voice die Aufnahme mit Namen aus und entwirft für jeden "
                             "Tagesordnungspunkt die Niederschrift, als Ergebnis-, Verlaufs- oder Wortprotokoll.",
                             "Transkript und Entwurf je Tagesordnungspunkt", ort="nach der Sitzung"),
             m.kettenschritt("Prüfen und zeichnen",
                             "Ihre Schriftführung liest den Entwurf und hört jeden Satz bei Bedarf im Original nach. "
                             "Passt eine Formulierung nicht, ändert sie sie direkt. Dann gibt sie frei, und der Vorsitz "
                             "zeichnet.",
                             "Niederschrift als Word-Datei und PDF, für Ihr Ratsinformationssystem und auf Wunsch in "
                             "Leichter Sprache", ort="Schriftführung und Vorsitz"),
             m.kettenschritt("Genehmigen und löschen",
                             "Sobald das Gremium die Niederschrift genehmigt hat, löscht Voice Aufnahme, Transkript "
                             "und Entwürfe.",
                             "Ein Löschnachweis; die Niederschrift bleibt", ort="das Gremium")],
            produkt="voice", bild="voice-tagesordnung",
            spalten=["Schritt", "So läuft es ab", "Daraus entsteht"],
            subline="Übertragung, Untertitel und Protokoll sind heute oft drei getrennte Aufgaben, jede mit eigener "
                    "Technik und viel Nacharbeit. Mit Voice wird daraus ein Ablauf: Was im Saal gesagt wird, geht live "
                    "in den Stream, erscheint als Untertitel und liegt nach der Sitzung als Entwurf bei Ihrer "
                    "Schriftführung.",
            anchor="ablauf",
        ),
        # Muster 3: die fünf Bausteine nach Paket
        m.register(
            "Was in welchem Paket steckt",
            [m.gruppe(
                "In beiden Paketen",
                m.zeile("Voice Minutes", "Sie nehmen im Browser auf oder laden eine Aufnahme hoch, die Tagesordnung "
                        "kommt per OParl oder als Datei. Voice schreibt daraus ein Transkript mit Namen und für jeden "
                        "Tagesordnungspunkt einen Entwurf, auf Wunsch auch in Leichter Sprache. Dabei gleicht Voice mit "
                        "früheren Niederschriften des Gremiums ab: Namen und Begriffe stimmen, offene Aufträge und "
                        "Wiedervorlagen fallen auf. Im Editor hören Sie jeden Satz nach. Die fertige Niederschrift "
                        "exportieren Sie als Word-Datei, PDF oder Untertitel und geben sie an Ihr "
                        "Ratsinformationssystem weiter.",
                        ort="die Niederschrift"),
                m.zeile("Voice Bridge", "Ein Programm für den Laptop Ihrer Schriftführung. Sie schließen ihn an die "
                        "Konferenzanlage an, zum Beispiel von Bosch (DICENTIS), Televic, Shure oder Sennheiser. Dann "
                        "weiß Voice, welches Mikrofon gerade an ist, und die Namen im Protokoll stimmen. Mit Voice "
                        "Komplett sendet die Bridge auch den Stream und richtet eine schwenkbare Kamera auf den Platz, "
                        "an dem gerade gesprochen wird. Von außen muss niemand auf den Laptop zugreifen.",
                        ort="die Namen im Protokoll")),
             m.gruppe(
                "Nur in Voice Komplett",
                m.zeile("Voice Stream", "Sie übertragen die Sitzung live, Ihre Technik sendet per SRT, RTMP oder WHIP. "
                        "Der Player kommt ohne Tracking aus. Nichtöffentliche Teile blenden Sie in der Regie aus, und "
                        "die Namen aus der Tagesordnung erscheinen als Bauchbinde. Danach steht die Aufzeichnung in der "
                        "Mediathek, mit Kapiteln je Tagesordnungspunkt und Sprungmarken zu jedem Redebeitrag.",
                        ort="die Übertragung"),
                m.zeile("Voice Live", "Untertitel in Echtzeit, auf Wunsch übersetzt in die 24 Amtssprachen der EU, "
                        "für die Saalanzeige, den Live-Ticker und den Stream. Fehler korrigiert die Schriftführung "
                        "direkt; die genaue Fassung für die Niederschrift entsteht nach der Sitzung.",
                        ort="die Untertitel"),
                m.zeile("Voice Connect", "Wer online teilnimmt, ist über Zoom, Microsoft Teams, Webex, OpenTalk, "
                        "BigBlueButton oder Jitsi dabei. Voice übernimmt die Namen direkt von der Plattform.",
                        ort="die hybride Sitzung")),
             m.gruppe(
                "Auf Wunsch dazu",
                m.zeile("Gerät für den Saal", "Soll Voice Bridge fest im Saal laufen, liefern wir ein "
                        "vorkonfiguriertes Gerät. Es startet mit der Sitzung von selbst, niemand muss einen Laptop "
                        "anschließen. Zusätzlich nimmt es jedes Mikrofon als eigene Spur auf (AES67). Das hilft, wenn "
                        "zwei gleichzeitig reden.",
                        ort=f"{BRIDGE_PREIS} einmalig je Saal"),
             )],
            spalten=["Baustein", "Was Sie damit machen"],
            subline="Mit Voice Minutes entsteht die Niederschrift, Voice Bridge holt dafür die Namen aus der "
                    "Konferenzanlage. Voice Komplett bringt Livestream, Untertitel und hybride Sitzungen dazu. Soll "
                    "die Bridge fest im Saal laufen, liefern wir ein Gerät dafür.",
            anchor="bausteine",
        ),
        # Muster 5b: Grundsätze, als Antworten auf die Fragen, die Datenschutz und Gremium stellen
        m.begriffe(
            "Worauf Sie sich verlassen können",
            [
                m.begriff("Wie Voice erkennt, wer spricht",
                          "Am offenen Mikrofon und am Sitzplan, an der Rednerliste und an der Worterteilung, in "
                          "hybriden Sitzungen am Konto der Videokonferenz. Stimmprofile oder Gesichtserkennung gibt "
                          "es nicht."),
                m.begriff("Was die KI nicht zu hören bekommt",
                          "Einwohnerfragestunde und Personalsachen schneidet Voice aus dem Ton, bevor eine KI ihn "
                          "verarbeitet. Nichtöffentliche Punkte bleiben außen vor, bis das Gremium sie mit "
                          "dokumentierter Rechtsgrundlage freigibt; dann laufen sie nur über besonders geschützte "
                          "Infrastruktur. Stream und Untertitel bleiben bei diesen Teilen aus."),
                m.begriff("Sie behalten das letzte Wort",
                          "Beschlusstext und Abstimmungsergebnis übernimmt Voice aus der Vorlage, der Konferenzanlage "
                          "oder von der Schriftführung, nie aus dem Ton. Die KI schlägt vor, Ihre Schriftführung gibt "
                          "frei, der Vorsitz zeichnet."),
                m.begriff("Löschen mit Nachweis",
                          "Jede Sitzung bekommt einen eigenen Schlüssel. Nach der Genehmigung löscht Voice Aufnahme, "
                          "Transkript und Entwürfe, verwirft den Schlüssel und stellt Ihnen einen Löschnachweis aus."),
                m.begriff("Nachvollziehbare KI",
                          "Voice arbeitet mit offenen Sprachmodellen. Zu jedem Entwurf speichert Voice, welches Modell "
                          "und welche Fassung der Anweisung ihn geschrieben haben, und die Niederschrift nennt die "
                          "Modelle."),
                m.begriff("Offener Quellcode",
                          "mandari Voice erscheint wie die ganze Plattform unter AGPL-3.0; den Code veröffentlichen wir in "
                          "Kürze. Dann dürfen Sie ihn prüfen, anpassen und selbst betreiben."),
                m.begriff("Untertitel und Leichte Sprache",
                          "Die Live-Untertitel helfen Ihnen, die Anforderungen an Live-Inhalte nach WCAG 1.2.4 und "
                          "BITV 2.0 umzusetzen. Die Niederschrift gibt es auf Wunsch zusätzlich in Leichter Sprache."),
            ],
            subline="Diese Regeln gelten für jede Sitzung: keine Stimmbiometrie, keine US-Cloud, und Sie sehen, "
                    "welche KI-Modelle gearbeitet haben.",
            anchor="grundsaetze",
        ),
        # Muster 8: drei Wege des Betriebs nach denselben Kriterien
        m.vergleich(
            "Wo Voice läuft, entscheiden Sie",
            [("Betrieb durch mandari", "als Dienst"),
             ("Mit Ihrem KI-Endpunkt", "wir betreiben Voice, die KI läuft bei Ihnen"),
             ("Selbstbetrieb", "im eigenen Rechenzentrum")],
            [
                ("Voice läuft", ["in Rechenzentren in Deutschland", "in Rechenzentren in Deutschland",
                                 "bei Ihnen oder Ihrem IT-Dienstleister"]),
                ("KI für öffentliche Teile", ["in der EU", "über den KI-Endpunkt Ihrer Kommune",
                                              "über Ihren eigenen Endpunkt"]),
                ("KI für nichtöffentliche Teile", ["nur nach Freischaltung, auf BSI-C5-testierter Infrastruktur in "
                                                   "Deutschland", "nur nach Freischaltung, über Ihren geschützten "
                                                   "Endpunkt", "nur nach Freischaltung, auf Ihrer Infrastruktur"]),
                ("Updates und Sicherung", ["mandari", "mandari", "Ihre IT, auf Wunsch mit Betreuungsvertrag"]),
            ],
            subline="Die Software ist immer dieselbe und erscheint unter AGPL-3.0. Sie wählen, ob wir Voice für Sie "
                    "betreiben, ob Ihre eigene KI die Sitzungen verarbeitet oder ob alles in Ihrem Rechenzentrum "
                    "läuft.",
            anchor="betrieb",
            note="<p>Voice schickt Daten nur an KI-Endpunkte, die für Ihre Kommune freigegeben sind, und mit Ihren "
                 "Daten wird kein Modell trainiert. Auf Wunsch rechnet eine eigene GPU nur für Ihre Kommune.</p>",
        ),
        # Muster 9a: Preis im Satz, rechts wie gerechnet wird
        m.zahlensatz(
            "Was mandari Voice kostet",
            f"Voice Minutes gibt es ab <b>{MINUTES_AB}</b> im Monat, Voice Komplett ab <b>{KOMPLETT_AB}</b>. Sie zahlen "
            "nicht nach Stunden oder Nutzer:innen: Alle Gremiensitzungen und alle Beschäftigten sind dabei.",
            rand="<p>Der Monatspreis richtet sich nach der Einwohnerzahl und gilt bei Jahresvertrag, inklusive 19 % "
                 "MwSt. Zur Einrichtung gehören Ihre Word-Vorlage und die Anmeldung über Ihr Verzeichnis. Zum "
                 f"Kennenlernen gibt es drei Monate Voice Minutes für {PROBEPHASE_PREIS}.</p>"
                 f"<p><a href=\"{rechner}\">Preis für Ihre Kommune berechnen</a></p>",
            anchor="preise",
        ),
        ("accordion_faq", {
            "header": m.kopf("Häufige Fragen zu mandari Voice", "Ihre Frage ist nicht dabei? Schreiben Sie uns."),
            "anchor_id": "faq", "background": "white",
            "rand": [
                m.rand_fakten("Direkt fragen", ("E-Mail", "hello@mandari.de"),
                              ("Antwort", "in der Regel innerhalb eines Werktags")),
                m.rand_links("Zum Nachlesen", ("Preis für Ihre Kommune berechnen", rechner),
                             ("mandari Voice im Vergleich", "/vergleich/mandari-voice/"),
                             ("OParl-Schnittstelle", "/oparl-schnittstelle/"),
                             ("mandari Session", "/kommunen/")),
            ],
            "items": [
                {"question": "Brauchen wir dafür mandari Session?",
                 "answer": "<p>Nein. mandari Voice hat einen eigenen Zugang und läuft neben jedem "
                           "Ratsinformationssystem, mit OParl oder ganz ohne Schnittstelle. Ein mandari-Konto braucht "
                           "niemand.</p>"
                           "<p>Nutzen Sie mandari Session, greifen beide ineinander: Tagesordnungspunkt und "
                           "Abstimmungsergebnis kommen live aus dem Sitzungscockpit, und der Entwurf geht als Vorschlag "
                           "zurück in den Sitzungsdienst. Dann sinken die laufenden Kosten von mandari Voice um "
                           f"{NACHLASS_SESSION}.</p>"},
                {"question": "Erkennt mandari Voice Stimmen?",
                 "answer": "<p>Nein, Stimmprofile und Gesichtserkennung gibt es nicht. Wer spricht, ergibt sich aus "
                           "dem offenen Mikrofon und dem Sitzplan, aus der Rednerliste und der Worterteilung, in "
                           "hybriden Sitzungen aus dem Konto der Videokonferenz. Wo das nicht reicht, ordnet die "
                           "Schriftführung den Beitrag selbst zu.</p>"},
                {"question": "Wo laufen die Daten?",
                 "answer": "<p>In Deutschland und in der EU. Voice läuft in Rechenzentren in Deutschland, die KI "
                           "verarbeitet öffentliche Teile in der EU, und mit Ihren Daten wird kein Modell trainiert. "
                           "Nichtöffentliche Punkte verarbeitet Voice nur, wenn das Gremium sie mit dokumentierter "
                           "Rechtsgrundlage freigegeben hat, und dann nur auf BSI-C5-testierter Infrastruktur in "
                           "Deutschland.</p>"
                           "<p>Sie können auch den KI-Endpunkt Ihrer Kommune anbinden oder Voice ganz selbst "
                           "betreiben. Voice schickt Daten nur an Endpunkte, die für Ihre Kommune freigegeben "
                           "sind.</p>"},
                {"question": "Was passiert mit der Aufnahme?",
                 "answer": "<p>Sie wird verschlüsselt gespeichert, mit einem eigenen Schlüssel für jede Sitzung. "
                           "Einwohnerfragestunde und Personalsachen schneidet Voice heraus, bevor eine KI den Ton "
                           "verarbeitet. Hat das Gremium die Niederschrift genehmigt, löscht Voice Aufnahme, "
                           "Transkript und Entwürfe, verwirft den Schlüssel und stellt einen Löschnachweis aus. Darin "
                           "steht auch, bis wann verschlüsselte Sicherungen noch bestehen.</p>"
                           "<p>Die genehmigte Niederschrift behalten Sie. Wie lange Aufzeichnungen in der Mediathek "
                           "bleiben, legen Sie selbst fest.</p>"},
                {"question": "Wer schreibt Beschlüsse und Abstimmungsergebnisse?",
                 "answer": "<p>Nicht die KI. Beschlusstext und Abstimmungsergebnis kommen aus der Vorlage, der "
                           "Konferenzanlage, aus mandari Session oder von der Schriftführung. Die KI entwirft nur den "
                           "Verlauf, und jeden Satz können Sie im Editor nachhören.</p>"},
                {"question": "Welche Regelungen braucht unsere Kommune?",
                 "answer": "<p>Für Aufzeichnung und Übertragung brauchen Sie in der Regel eine Regelung in der "
                           "Geschäftsordnung oder Hauptsatzung, je nach Umfang auch eine Datenschutz-Folgenabschätzung. "
                           "Voice hilft dabei: Aus Ihren Einstellungen entstehen Entwürfe für die Klauseln in "
                           "Geschäftsordnung und Hauptsatzung, eine Vorlage für die Datenschutz-Folgenabschätzung und "
                           "der Aushang nach Art. 13 DSGVO. Prüfen lassen Sie die Texte wie jede Änderung des "
                           "Ortsrechts.</p>"},
            ],
        }),
        m.einladung(
            "Pilotkommunen gesucht.",
            f"Probieren Sie Voice Minutes drei Monate lang mit Ihren eigenen Sitzungen aus, für {PROBEPHASE_PREIS} "
            "inklusive Mehrwertsteuer. Machen Sie danach weiter, rechnen wir den Betrag auf die Einrichtung an. Im "
            "ersten Gespräch klären wir, welche Gremien dabei sind, welche Technik im Saal steht und wann es losgehen "
            "kann.",
            "Erstgespräch vereinbaren", KONTAKT,
            link_label="Probephase anfragen", link_url=PROBEPHASE_URL,
            wege=[("E-Mail", "hello@mandari.de", ""), ("Gespräch", "per Video, am Telefon oder in Münster", ""),
                  ("Preise", "Preis berechnen", rechner),
                  ("Mit mandari Session", "Sitzungsdienst", "/kommunen/")],
        ),
    ]
