"""mandari Voice: Produktseite /voice/, Preise auf /preise/, Einträge auf /produkte/, /kommunen/ und /roadmap/, im
Menü, in /llms.txt und in den Strukturdaten. Das Bild folgt: Bis die Dateien vorliegen, rendern Seitenkopf und
Produktfläche ohne Bild (``bild_da`` in marketing/templatetags/baender.py)."""

import json
import re
from io import StringIO
from unittest import mock

from django.core.management import call_command
from django.test import SimpleTestCase, TestCase

from marketing import preisrechner, seeds_voice, seo
from marketing.contact import topic_for_subject
from marketing.management.commands.migrate_pages_to_streamfield import get_marketing_definitions
from marketing.management.commands.setup_initial_pages import MARKETING_PAGE_META
from marketing.templatetags import baender

LD = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)


def text(wert):
    """Alle Texte einer Blockliste als ein String."""
    return " ".join(str(w) for _, w in wert) if isinstance(wert, list) else str(wert)


def euro(betrag):
    return float(betrag.replace("ab ", "").replace(" €", "").replace(".", "").replace(",", "."))


class SeedTests(SimpleTestCase):
    def setUp(self):
        self.seite = get_marketing_definitions()["voice"]
        self.bloecke = dict(self.seite)

    def test_nach_dem_musterkatalog(self):
        typen = [typ for typ, _ in self.seite]
        self.assertEqual(typen[0], "hero")
        self.assertEqual(typen.count("hero"), 1)
        self.assertEqual(typen[-1], "gradient_cta")
        hero = self.bloecke["hero"]
        self.assertEqual(hero["title"], "Nach der Sitzung liegt der Entwurf bereit.")
        self.assertEqual([c["label"] for c in hero["ctas"]], ["Erstgespräch vereinbaren", "Preis berechnen"])
        self.assertEqual(hero["ctas"][1]["url"], "/preise/?fuer=verwaltung&voice=minutes#rechner")

    def test_eigenstaendig_frueh_und_deutlich(self):
        # Ganz wichtig (Sven): Voice läuft unabhängig vom Rest, das steht direkt nach dem Leitsatz
        typen = [typ for typ, _ in self.seite]
        ris = self.seite[typen.index("randspalte")][1]
        self.assertLessEqual(typen.index("randspalte"), 2)
        self.assertEqual(ris["header"]["title"], "Mit oder ohne Ratsinformationssystem")
        for wort in ("Ohne Schnittstelle geht es auch", "OParl", "SAML", "OpenID Connect", "mandari-Konto",
                     "gescannte Seiten",
                     "mandari Session"):
            self.assertIn(wort, ris["body"], wort)
        erste = self.bloecke["accordion_faq"]["items"][0]
        self.assertEqual(erste["question"], "Brauchen wir dafür mandari Session?")
        self.assertTrue(erste["answer"].startswith("<p>Nein."))

    def test_pflichtfragen(self):
        fragen = [i["question"] for i in self.bloecke["accordion_faq"]["items"]]
        for frage in ("Brauchen wir dafür mandari Session?", "Erkennt mandari Voice Stimmen?", "Wo laufen die Daten?",
                      "Was passiert mit der Aufnahme?"):
            self.assertIn(frage, fragen)
        self.assertTrue(5 <= len(fragen) <= 7)

    def test_nichts_erfunden_keine_pilotkonditionen(self):
        alles = text(self.seite) + text(seeds_voice.zusatz_gruppe()) + str(preisrechner.tabelle())
        for wort in ("Sonderkonditionen", "Kunden", "Referenz", "Sitzungsstunden", "Stundenkontingent ", "Zitat"):
            self.assertNotIn(wort, alles, wort)
        # Prozente nur für Mehrwertsteuer und den Nachlass mit Session, keine Zeitersparnis
        self.assertEqual(set(re.findall(r"\d+ %", alles)), {"19 %", "20 %"})

    def test_preise_aus_einer_quelle(self):
        # Rechner, Tabelle und Texte lesen dieselben Zahlen (seeds_voice.VOICE_KLASSEN)
        daten = preisrechner.daten()
        self.assertEqual([k["kuerzel"] for k in daten["klassen"]], ["XS", "S", "M", "L", "XL", "XXL"])
        for klasse, (kuerzel, bis, _, minutes, e_minutes, komplett, e_komplett) in zip(
                daten["klassen"], seeds_voice.VOICE_KLASSEN, strict=True):
            self.assertEqual((klasse["bis"], klasse["minutes"], klasse["minutes_einrichtung"], klasse["komplett"],
                              klasse["komplett_einrichtung"]), (bis, minutes, e_minutes, komplett, e_komplett))
        tabelle = str(preisrechner.tabelle())
        for _, einwohner, minutes, einr_minutes, komplett, einr_komplett in seeds_voice.KLASSEN:
            for wert in (einwohner, minutes, einr_minutes, komplett, einr_komplett):
                self.assertIn(wert, tabelle)
        # Klassen steigen, Komplett kostet in jeder Klasse mehr als Minutes
        self.assertEqual([k["bis"] for k in daten["klassen"]], sorted(k["bis"] for k in daten["klassen"]))
        self.assertTrue(all(k["komplett"] > k["minutes"] for k in daten["klassen"]))
        self.assertEqual((daten["bridge"], daten["nachlass_session"], daten["probephase"]), (1990, 20, 357))
        # Session und Work für alle Fraktionen je Klasse; mit Session ist die Fraktions-Flat nie teurer
        for klasse in daten["klassen"]:
            self.assertEqual((klasse["session"], klasse["session_einrichtung"]), preisrechner.SESSION[klasse["kuerzel"]])
            self.assertLessEqual(klasse["flat_mit_session"], klasse["flat_ohne_session"])
        self.assertEqual([k["session"] for k in daten["klassen"]], sorted(k["session"] for k in daten["klassen"]))
        self.assertIn("Interne Besprechungen", text(seeds_voice.zusatz_gruppe()))
        self.assertIn("Sie zahlen nicht nach Stunden oder Nutzer:innen", text(self.seite))
        # Der Teaser nennt den Einstieg aus der Tabelle und führt in den Rechner
        self.assertIn(seeds_voice.KLASSEN[0][2], self.bloecke["zahlensatz"]["satz"])
        self.assertIn("/preise/?fuer=verwaltung&voice=minutes#rechner", self.bloecke["zahlensatz"]["rand"])

    def test_euro(self):
        self.assertEqual(seeds_voice.euro(1990), "1.990 €")
        self.assertEqual(seeds_voice.euro(39.9), "39,90 €")
        self.assertEqual(seeds_voice.euro(3990, ab=True), "ab 3.990 €")
        self.assertEqual(seeds_voice.netto(79), "66,39 €")

    def test_netto_und_jahr_stimmen(self):
        self.assertAlmostEqual(euro(seeds_voice.MINUTES_AB) / 1.19, euro(seeds_voice.MINUTES_AB_NETTO), places=2)
        self.assertAlmostEqual(euro(seeds_voice.PROBEPHASE_PREIS) / 1.19, euro(seeds_voice.PROBEPHASE_NETTO), places=2)
        self.assertEqual(euro(seeds_voice.JAHR_AB), 10 * euro(seeds_voice.MINUTES_AB))

    def test_probephase_als_einladung(self):
        einladung = self.bloecke["gradient_cta"]
        self.assertEqual(einladung["title"], "Pilotkommunen gesucht.")
        self.assertEqual([c["label"] for c in einladung["ctas"]], ["Erstgespräch vereinbaren", "Probephase anfragen"])
        self.assertTrue(all(c["url"].startswith("/kontakt/?subject=mandari-Voice") for c in einladung["ctas"]))
        self.assertIn(seeds_voice.PROBEPHASE_PREIS, einladung["subline"])

    def test_suchtreffer_ohne_preise(self):
        meta = next(m for m in MARKETING_PAGE_META if m["slug"] == "voice")
        titel = seo.full_title(meta["seo_title"])
        self.assertTrue(30 <= len(titel) <= 60, titel)
        self.assertTrue(120 <= len(meta["search_description"]) <= 155, len(meta["search_description"]))
        for wert in (titel, meta["search_description"]):
            self.assertNotRegex(wert, r"€|\d+,\d\d")

    def test_kontakt_waehlt_das_thema_vor(self):
        self.assertEqual(topic_for_subject("mandari-Voice"), "verwaltung")
        self.assertEqual(topic_for_subject("mandari-Voice-Probephase"), "verwaltung")


class BildTests(SimpleTestCase):
    """Das Bild von mandari Voice erscheint erst, wenn alle Dateien vorliegen."""

    def setUp(self):
        baender.bild_da.cache_clear()
        self.addCleanup(baender.bild_da.cache_clear)

    def test_ohne_dateien_kein_bild(self):
        with mock.patch.object(baender.finders, "find", return_value=None):
            self.assertFalse(baender.bild_da("voice"))
            self.assertIsNone(baender.produkt_bild("voice"))
            self.assertEqual(baender.hero_bild({"page": mock.Mock(slug="voice")}), "")
            # Die vorhandenen Bilder hängen nicht an der Prüfung
            self.assertTrue(baender.bild_da("session"))
            self.assertEqual(baender.hero_bild({"page": mock.Mock(slug="kommunen")}), "session")

    def test_mit_dateien_erscheint_das_bild(self):
        with mock.patch.object(baender.finders, "find", return_value="vorhanden"):
            self.assertTrue(baender.bild_da("voice"))
            self.assertEqual(baender.hero_bild({"page": mock.Mock(slug="voice")}), "voice")
            bild = baender.produkt_bild("voice")
            self.assertIn("hero-voice-800.webp", bild["url"])
            self.assertIn("hero-voice-1600.avif 1600w", bild["srcset_avif"])
            self.assertTrue(bild["alt"].startswith("mandari Voice"))


class SeitenTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("setup_initial_pages", stdout=StringIO())
        call_command("migrate_pages_to_streamfield", stdout=StringIO())

    def seite(self, url):
        antwort = self.client.get(url)
        self.assertEqual(antwort.status_code, 200, url)
        return antwort.content.decode("utf-8")

    def test_produktseite(self):
        html = self.seite("/voice/")
        for wort in ("Nach der Sitzung liegt der Entwurf bereit.", "Mit oder ohne Ratsinformationssystem",
                     'id="ablauf"', 'id="bausteine"', 'id="grundsaetze"', 'id="betrieb"', "Probephase anfragen",
                     'href="/preise/?fuer=verwaltung&amp;voice=minutes#rechner"', "Pilotphase", "Pilotkommunen gesucht."):
            self.assertIn(wort, html)
        # Ablauf als Kette mit echtem Bildschirm aus der Demo; Bausteine nach Paket gegliedert
        ablauf = html[html.find('id="ablauf"'):html.find('id="bausteine"')]
        self.assertIn("voice-tagesordnung-960.avif", ablauf)
        self.assertIn("Daraus entsteht", ablauf)
        for gruppe in ("In beiden Paketen", "Nur in Voice Komplett", "Auf Wunsch dazu"):
            self.assertIn(gruppe, html)
        # Voice Bridge ist Software in beiden Paketen, das Gerät gibt es auf Wunsch (Sven 02.12.2026)
        bausteine = html[html.find('id="bausteine"'):html.find('id="grundsaetze"')]
        beide = bausteine[bausteine.find("In beiden Paketen"):bausteine.find("Nur in Voice Komplett")]
        self.assertIn("Voice Bridge", beide)
        self.assertIn("Gerät für den Saal", bausteine[bausteine.find("Auf Wunsch dazu"):])
        self.assertNotIn("gehört allen", html)
        hero = html[html.find('role="main"'):]
        hero = hero[:hero.find("</section>")]
        if baender.bild_da("voice"):
            # Bild geliefert: im Kopf wie bei Session und Work
            self.assertIn("hero-voice-800.webp", hero)
        else:
            self.assertNotIn("<figure", hero)
            self.assertNotIn("hero-voice", html)
        graph = json.loads(LD.search(html).group(1))["@graph"]
        produkte = [k["name"] for k in graph if k["@type"] == "SoftwareApplication"]
        self.assertIn("mandari Voice", produkte)
        self.assertIn("FAQPage", [k["@type"] for k in graph])

    def test_preise(self):
        html = self.seite("/preise/")
        # Seitenkopf führt in den Rechner; der Rechner bringt seine Daten und die Tabelle für alle ohne JavaScript mit
        self.assertIn('href="#rechner"', html)
        rechner = html[html.find('id="rechner"'):html.find('id="addons"')]
        self.assertIn('id="preisrechner-daten"', rechner)
        self.assertIn('x-data="preisrechner"', rechner)
        for _, _, minutes, _, komplett, _ in seeds_voice.KLASSEN:
            self.assertIn(f"<strong>{minutes}</strong> im Monat", rechner)
            self.assertIn(f"<strong>{komplett}</strong> im Monat", rechner)
        self.assertIn(seeds_voice.GREMIEN, rechner)
        self.assertIn("js/preisrechner.js", html[:html.find("</head>")])
        # Übersicht und Zusatzleistungen
        self.assertIn(f"ab {seeds_voice.MINUTES_AB} im Monat", html[html.find('id="produkte"'):])
        zusatz = html[html.find('id="addons"'):]
        self.assertIn("300 € netto", zusatz)
        self.assertIn("Probephase Voice Minutes", zusatz)
        self.assertNotIn("pricing_table", html)
        # Andere Seiten laden das Skript nicht
        self.assertNotIn("js/preisrechner.js", self.seite("/voice/"))

    def test_auf_den_uebrigen_seiten(self):
        produkte = self.seite("/produkte/")
        self.assertIn('id="voice"', produkte)
        self.assertIn('href="/voice/"', produkte[produkte.find('role="main"'):])
        self.assertIn('href="/voice/"', self.seite("/kommunen/").split('role="main"', 1)[1])
        roadmap = self.seite("/roadmap/")
        self.assertIn("Pilotbetrieb mandari Voice", roadmap)
        self.assertIn('<a class="reg-titel" href="/voice/">Pilotbetrieb mandari Voice</a>', roadmap)
        start = self.seite("/")
        fuss = start[start.rfind("<footer"):]
        self.assertIn('<a href="/voice/">mandari Voice</a>', fuss)


class WorkStufenTests(SimpleTestCase):
    """mandari Work nach Größe der Fraktion ab dem 01.01.2027 (Sven 30.11.2026), bis dahin der bisherige Preis."""

    def test_stufen_und_bisheriger_preis(self):
        work = preisrechner.daten()["work"]
        self.assertEqual([s["kuerzel"] for s in work["stufen"]], ["klein", "mittel", "gross"])
        self.assertEqual([s["monat"] for s in work["stufen"]], [49.90, 89.90, 129.90])
        # Jahrespreis: zehn Monatspreise (zwei Monate gespart)
        for stufe in work["stufen"]:
            self.assertEqual(stufe["jahr"], round(stufe["monat"] * 10))
        bisher = {"monat": 39.90, "jahr": 399} if preisrechner.work_bisher() else None
        self.assertEqual(work["bisher"], bisher)
        self.assertEqual(preisrechner.work_ab(), "ab 49,90 € im Monat")

    def test_stichtag_01_01_2027(self):
        from datetime import date

        self.assertEqual(preisrechner.work_bisher(date(2026, 12, 31)), (39.90, 399))
        self.assertIsNone(preisrechner.work_bisher(date(2027, 1, 1)))

    def test_preisseite_und_fraktionen_nennen_die_stufen(self):
        definitionen = get_marketing_definitions()
        preise, fraktionen = str(definitionen["preise"]), str(definitionen["fraktionen"])
        # Übersicht mit dem Einstieg, kein Pauschalpreis mehr
        self.assertIn(preisrechner.work_ab(), preise)
        for alt in ("39,90 € im Monat", "Preis je Fraktion", "Der Preis bleibt gleich"):
            self.assertNotIn(alt, preise, alt)
        self.assertNotIn("pauschal für die ganze Fraktion", fraktionen)
        self.assertIn("mandari Work gibt es ab 49,90 € im Monat", fraktionen)
