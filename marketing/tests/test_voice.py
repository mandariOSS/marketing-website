"""mandari Voice: Produktseite /voice/, Preise auf /preise/, Einträge auf /produkte/, /kommunen/ und /roadmap/, im
Menü, in /llms.txt und in den Strukturdaten. Das Bild folgt: Bis die Dateien vorliegen, rendern Seitenkopf und
Produktfläche ohne Bild (``bild_da`` in marketing/templatetags/baender.py)."""

import json
import re
from io import StringIO
from unittest import mock

from django.core.management import call_command
from django.test import SimpleTestCase, TestCase

from marketing import seeds_voice, seo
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
        self.assertEqual(hero["title"], "Demokratie hörbar machen.")
        self.assertEqual([c["label"] for c in hero["ctas"]], ["Erstgespräch vereinbaren", "Preise ansehen"])
        self.assertEqual(hero["ctas"][1]["url"], "/preise/#voice")

    def test_eigenstaendig_frueh_und_deutlich(self):
        # Ganz wichtig (Sven): Voice läuft unabhängig vom Rest, das steht direkt nach dem Leitsatz
        typen = [typ for typ, _ in self.seite]
        ris = self.seite[typen.index("randspalte")][1]
        self.assertLessEqual(typen.index("randspalte"), 2)
        self.assertEqual(ris["header"]["title"], "Läuft neben Ihrem Ratsinformationssystem. Oder ganz ohne.")
        for wort in ("Ganz ohne RIS", "OParl", "SAML", "OpenID Connect", "mandari-Konto", "Texterkennung",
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
        alles = text(self.seite) + text(seeds_voice.preise()) + str(seeds_voice.preisstufe())
        for wort in ("Sonderkonditionen", "Kunden", "Referenz", "Sitzungsstunden", "Stundenkontingent ", "Zitat"):
            self.assertNotIn(wort, alles, wort)
        # Prozente nur für Mehrwertsteuer und den Nachlass mit Session, keine Zeitersparnis
        self.assertEqual(set(re.findall(r"\d+ %", alles)), {"19 %", "20 %"})

    def test_preise_aus_einer_quelle(self):
        preise = text(seeds_voice.preise())
        for _, einwohner, minutes, einr_minutes, komplett, einr_komplett in seeds_voice.KLASSEN:
            for wert in (einwohner, minutes, einr_minutes, komplett, einr_komplett):
                self.assertIn(wert, preise)
        self.assertEqual([k[0] for k in seeds_voice.KLASSEN], ["XS", "S", "M", "L", "XL", "XXL"])
        self.assertIn(seeds_voice.GREMIEN, preise)
        self.assertIn("Interne Besprechungen", preise)
        self.assertIn("keine Stundenkontingente, keine Nutzerlizenzen", preise)
        self.assertIn("Keine Stundenkontingente, keine Nutzerlizenzen", text(self.seite))
        self.assertIn("Word-Vorlage", preise)
        # Teaser und Preisstufe nennen den Einstieg aus der Tabelle
        self.assertIn(seeds_voice.KLASSEN[0][2], self.bloecke["zahlensatz"]["satz"])
        self.assertEqual(seeds_voice.preisstufe()["price_main"], f"ab {seeds_voice.KLASSEN[0][2]}")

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
        for wort in ("Demokratie hörbar machen.", "Läuft neben Ihrem Ratsinformationssystem. Oder ganz ohne.",
                     'id="ablauf"', 'id="bausteine"', 'id="grundsaetze"', 'id="betrieb"', "Probephase anfragen",
                     'href="/preise/#voice"', "Pilotphase", "Pilotkommunen gesucht."):
            self.assertIn(wort, html)
        # Ablauf als Kette mit echtem Bildschirm aus der Demo; Bausteine nach Paket gegliedert
        ablauf = html[html.find('id="ablauf"'):html.find('id="bausteine"')]
        self.assertIn("voice-tagesordnung-960.avif", ablauf)
        self.assertIn("Daraus entsteht", ablauf)
        for gruppe in ("In beiden Paketen", "Nur in Voice Komplett", "Zu beiden Paketen dazu"):
            self.assertIn(gruppe, html)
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
        self.assertIn('id="voice"', html)
        self.assertIn('href="#voice"', html)
        abschnitt = html[html.find('id="voice"'):]
        for _, _, minutes, _, komplett, _ in seeds_voice.KLASSEN:
            self.assertIn(f"<strong>{minutes}</strong> im Monat", abschnitt)
            self.assertIn(f"<strong>{komplett}</strong> im Monat", abschnitt)
        self.assertIn("300 € netto", abschnitt)
        self.assertIn("Probephase Voice Minutes", abschnitt)

    def test_auf_den_uebrigen_seiten(self):
        produkte = self.seite("/produkte/")
        self.assertIn('id="voice"', produkte)
        self.assertIn('href="/voice/"', produkte[produkte.find('role="main"'):])
        self.assertIn('href="/voice/"', self.seite("/kommunen/").split('role="main"', 1)[1])
        roadmap = self.seite("/roadmap/")
        self.assertIn("Pilotbetrieb mandari Voice", roadmap)
        self.assertRegex(roadmap, r'<li class="produkt-voice">\s*<p class="text-sm"><span class="font-semibold kenn">Voice')
        start = self.seite("/")
        fuss = start[start.rfind("<footer"):]
        self.assertIn('<a href="/voice/">mandari Voice</a>', fuss)
