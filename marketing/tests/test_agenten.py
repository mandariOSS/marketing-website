"""Die Website für KI-Agenten: Markdown je Seite, llms-full.txt, WebMCP, Speculation Rules, Katalog, Feed."""

import json
import re
from io import StringIO
from unittest import mock

from django.core.cache import cache
from django.core.management import call_command
from django.test import SimpleTestCase, TestCase, override_settings

from marketing import agenten
from marketing.markdown import html_zu_markdown

TOKEN = "AbCdEf0123456789+/="


class MarkdownUmwandlungTests(SimpleTestCase):
    SEITE = """<!DOCTYPE html><html lang="de"><head><title>Preise | mandari</title>
        <meta name="description" content="Was mandari kostet.">
        <link rel="canonical" href="https://mandari.de/preise/">
        <script>var x = 1;</script><style>p { color: red }</style></head>
        <body><header><nav><a href="/">Start</a></nav></header>
        <main id="main-content">
          <section><h1>Preise   für <em>alle</em></h1>
            <p>Ein <strong>klarer</strong> Preis mit <a href="/kontakt/">Kontakt</a>
              und <a href="#rechner">Anker</a>.</p>
            <ul><li>Erstens</li><li>Zweitens<ul><li>Unterpunkt</li></ul></li></ul>
            <ol><li>Eins</li><li>Zwei</li></ol>
            <table><caption>Übersicht</caption><thead><tr><th>Produkt</th><th>Preis</th></tr></thead>
              <tbody><tr><td>Work</td><td>39,90 € | Monat</td></tr></tbody></table>
            <dl><div><dt>Frage</dt><dd>Antwort</dd></div></dl>
            <div x-cloak><p>Nur mit JavaScript</p></div>
            <form><label>Name <input name="name"></label><button>Senden</button></form>
            <p aria-hidden="true">Verborgen</p>
            <img src="/static/bild.png" alt="Bildschirm von Work"><img src="/deko.png" alt="">
            <svg><text>Grafik</text></svg>
            <address>mandari<br>Straße 1</address>
          </section>
        </main><footer><p>Fußzeile</p></footer></body></html>"""

    def setUp(self):
        self.md = html_zu_markdown(self.SEITE, "https://mandari.de/preise/")

    def test_vorspann_aus_dem_kopf(self):
        self.assertTrue(self.md.startswith('---\ntitle: "Preise | mandari"\ndescription: "Was mandari kostet."\n'))
        self.assertIn('url: "https://mandari.de/preise/"\n---\n', self.md)

    def test_nur_der_hauptinhalt(self):
        for weg in ("Start", "Fußzeile", "var x", "color: red", "Nur mit JavaScript", "Senden", "Verborgen", "Grafik"):
            self.assertNotIn(weg, self.md)

    def test_ueberschriften_absaetze_links(self):
        self.assertIn("# Preise für *alle*", self.md)
        self.assertIn("Ein **klarer** Preis mit [Kontakt](https://mandari.de/kontakt/) und Anker.", self.md)

    def test_listen(self):
        self.assertIn("- Erstens\n- Zweitens\n  - Unterpunkt", self.md)
        self.assertIn("1. Eins\n2. Zwei", self.md)

    def test_tabelle_und_definitionen(self):
        self.assertIn("| Produkt | Preis |\n|---|---|\n| Work | 39,90 € \\| Monat |", self.md)
        self.assertIn("*Übersicht*", self.md)
        self.assertIn("- **Frage**\n  Antwort", self.md)

    def test_bilder_nur_mit_alternativtext(self):
        self.assertIn("![Bildschirm von Work](https://mandari.de/static/bild.png)", self.md)
        self.assertNotIn("deko.png", self.md)

    def test_zeilenumbruch(self):
        self.assertIn("mandari  \nStraße 1", self.md)

    def test_liste_unter_nummer_eingerueckt_wie_ihr_text(self):
        # CommonMark: Unter „1. “ gehört die verschachtelte Liste drei Stellen eingerückt, sonst wird sie eigenständig
        md = html_zu_markdown(
            "<main><ol><li>Schicht<ul><li>Teil<ol><li>Tief</li></ol></li></ul></li></ol></main>", "https://mandari.de/"
        )
        self.assertIn("1. Schicht\n   - Teil\n     1. Tief", md)

    def test_bild_im_picture(self):
        md = html_zu_markdown(
            '<main><picture><source srcset="/a.avif" type="image/avif">'
            '<img src="/a.png" alt="Bildschirm von Session"></picture></main>',
            "https://mandari.de/",
        )
        self.assertIn("![Bildschirm von Session](https://mandari.de/a.png)", md)


class PfadTests(SimpleTestCase):
    def test_markdown_adressen(self):
        self.assertEqual(agenten.html_pfad("/preise.md"), "/preise/")
        self.assertEqual(agenten.html_pfad("/preise/index.html.md"), "/preise/")
        self.assertEqual(agenten.html_pfad("/preise/index.md"), "/preise/")
        self.assertEqual(agenten.html_pfad("/index.md"), "/")
        self.assertEqual(agenten.html_pfad("/index.html.md"), "/")
        self.assertEqual(agenten.html_pfad("/releases/mandari-0-14.md"), "/releases/mandari-0-14/")
        self.assertIsNone(agenten.html_pfad("/preise/"))
        self.assertIsNone(agenten.html_pfad("/static/readme.md"))
        self.assertIsNone(agenten.html_pfad("/../geheim.md"))

    def test_hin_und_zurueck(self):
        for pfad in ("/", "/preise/", "/vergleich/mandari-vs-allris/"):
            self.assertEqual(agenten.html_pfad(agenten.md_pfad(pfad)), pfad)

    def test_accept(self):
        self.assertTrue(agenten.will_markdown("text/markdown"))
        self.assertTrue(agenten.will_markdown("text/markdown, text/html;q=0.9"))
        self.assertTrue(agenten.will_markdown("text/markdown, text/html"))
        self.assertFalse(agenten.will_markdown("text/html,application/xhtml+xml,*/*;q=0.8"))
        self.assertFalse(agenten.will_markdown("text/html, text/markdown;q=0.5"))
        self.assertFalse(agenten.will_markdown("text/markdown;q=0"))
        self.assertFalse(agenten.will_markdown(""))


@override_settings(
    SITE_URL="https://mandari.de",
    ALLOWED_HOSTS=["mandari.de", "testserver"],
    WEBMCP_ORIGIN_TRIAL_TOKEN=TOKEN,
)
class AgentenSeitenTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("setup_initial_pages", stdout=StringIO())

    def setUp(self):
        cache.clear()

    def get(self, pfad, **kopf):
        return self.client.get(pfad, HTTP_HOST="mandari.de", **kopf)

    def test_html_mit_origin_trial_speculation_rules_und_vary(self):
        antwort = self.get("/preise/")
        self.assertEqual(antwort.status_code, 200)
        self.assertEqual(antwort["Origin-Trial"], TOKEN)
        self.assertEqual(antwort["Speculation-Rules"], '"/speculationrules.json"')
        self.assertIn("Accept", antwort["Vary"])

    @override_settings(WEBMCP_ORIGIN_TRIAL_TOKEN="")
    def test_ohne_token_kein_origin_trial(self):
        self.assertNotIn("Origin-Trial", self.get("/preise/"))

    def test_link_kopfzeile_mit_katalog_und_markdown(self):
        link = self.get("/preise/")["Link"]
        self.assertIn('<https://mandari.de/.well-known/ard.json>; rel="ard"', link)
        self.assertIn('</preise.md>; rel="alternate"; type="text/markdown"', link)

    def test_md_adresse(self):
        antwort = self.get("/preise.md")
        self.assertEqual(antwort.status_code, 200)
        self.assertEqual(antwort["Content-Type"], "text/markdown; charset=utf-8")
        self.assertEqual(antwort["Link"], '<https://mandari.de/preise/>; rel="canonical"')
        self.assertNotIn("Content-Security-Policy", antwort)
        self.assertNotIn("Origin-Trial", antwort)
        text = antwort.content.decode()
        self.assertTrue(text.startswith("---\ntitle: "))
        self.assertIn('url: "https://mandari.de/preise/"', text)
        self.assertNotIn("<", text.split("---", 2)[2][:2000].replace("<Version>", ""))
        # Länge der Markdown-Fassung, nicht die der HTML-Seite (CommonMiddleware trägt sie vorher ein)
        self.assertEqual(int(antwort["Content-Length"]), len(antwort.content))

    def test_startseite_als_markdown(self):
        self.assertEqual(self.get("/index.md").status_code, 200)
        self.assertEqual(self.get("/index.html.md").status_code, 200)

    def test_accept_markdown(self):
        antwort = self.get("/kontakt/", HTTP_ACCEPT="text/markdown")
        self.assertEqual(antwort["Content-Type"], "text/markdown; charset=utf-8")
        self.assertIn("Accept", antwort["Vary"])
        self.assertNotIn("csrfmiddlewaretoken", antwort.content.decode())

    def test_browser_bekommt_html(self):
        antwort = self.get("/kontakt/", HTTP_ACCEPT="text/html,application/xhtml+xml,*/*;q=0.8")
        self.assertTrue(antwort["Content-Type"].startswith("text/html"))

    def test_unbekannte_md_adresse(self):
        self.assertEqual(self.get("/gibt-es-nicht.md").status_code, 404)

    def test_markdown_verweis_nur_wo_es_markdown_gibt(self):
        self.assertNotIn("text/markdown", self.get("/gibt-es-nicht/").get("Link", ""))
        self.assertNotIn("text/markdown", self.get("/cms-admin/login/").get("Link", ""))

    def test_weiterleitung_bleibt_markdown(self):
        antwort = self.get("/produkt.md")
        self.assertEqual(antwort.status_code, 301)
        self.assertEqual(antwort["Location"], "/fraktionen.md")

    def test_weiterleitung_behaelt_den_anker(self):
        from wagtail.contrib.redirects.models import Redirect

        Redirect.objects.create(old_path="/alt-mit-anker", redirect_link="/open-source/#danke", is_permanent=True)
        antwort = self.get("/alt-mit-anker.md")
        self.assertEqual(antwort.status_code, 301)
        self.assertEqual(antwort["Location"], "/open-source.md#danke")

    def test_llms_full(self):
        antwort = self.get("/llms-full.txt")
        self.assertEqual(antwort.status_code, 200)
        self.assertEqual(antwort["Content-Type"], "text/plain; charset=utf-8")
        text = antwort.content.decode()
        self.assertTrue(text.startswith("# mandari"))
        self.assertIn("Quelle: https://mandari.de/preise/", text)
        self.assertIn("Quelle: https://mandari.de/kontakt/", text)
        self.assertNotIn("<main", text)
        self.assertNotIn("\ntitle: ", text, "Vorspann je Seite entfällt in der Sammeldatei")

    def test_llms_full_bei_serverfehler_nicht_zwischengespeichert(self):
        with mock.patch.object(agenten, "_seite_markdown", side_effect=agenten.SeiteGestoert("/preise/: HTTP 500")):
            with self.assertLogs("marketing.agenten", level="WARNING"):
                antwort = self.get("/llms-full.txt")
        self.assertEqual(antwort.status_code, 503)
        self.assertIsNone(cache.get(agenten.LLMS_FULL_CACHE))
        # Danach wieder vollständig
        self.assertEqual(self.get("/llms-full.txt").status_code, 200)
        self.assertIsNotNone(cache.get(agenten.LLMS_FULL_CACHE))

    def test_speculation_rules(self):
        antwort = self.get("/speculationrules.json")
        self.assertEqual(antwort["Content-Type"], "application/speculationrules+json")
        regeln = json.loads(antwort.content)
        regel = regeln["prerender"][0]
        self.assertEqual(regel["eagerness"], "moderate")
        ausgenommen = regel["where"]["and"][1]["not"]["href_matches"]
        for pfad in ("/insight/*", "/work/*", "/cms-admin/*"):
            self.assertIn(pfad, ausgenommen)

    def test_verwaltung_ohne_markdown_und_ohne_kopfzeilen(self):
        antwort = self.get("/cms-admin/login/", HTTP_ACCEPT="text/markdown")
        self.assertFalse(antwort["Content-Type"].startswith("text/markdown"))
        self.assertNotIn("Speculation-Rules", antwort)


@override_settings(SITE_URL="https://mandari.de", ALLOWED_HOSTS=["mandari.de", "testserver"])
class WebmcpFormulareTests(TestCase):
    """Formulare tragen deklaratives WebMCP: Name, Beschreibung, und jedes Feld hat eine Beschriftung."""

    @classmethod
    def setUpTestData(cls):
        call_command("setup_initial_pages", stdout=StringIO())
        call_command("migrate_pages_to_streamfield", stdout=StringIO())

    def _formulare(self, pfad):
        html = self.client.get(pfad, HTTP_HOST="mandari.de").content.decode()
        return re.findall(r"<form\b[^>]*>", html)

    def test_jedes_formular_ist_ein_werkzeug(self):
        for pfad in ("/preise/", "/kontakt/"):
            formulare = self._formulare(pfad)
            self.assertTrue(formulare, pfad)
            for form in formulare:
                self.assertRegex(form, r'toolname="[a-z_]+"', pfad)
                self.assertRegex(form, r'tooldescription="[^"]{40,}"', pfad)

    def test_kontaktformulare_schickt_die_person_selbst_ab(self):
        for form in self._formulare("/kontakt/"):
            self.assertNotIn("toolautosubmit", form)

    def test_preisrechner_antwortet_selbst(self):
        (form,) = self._formulare("/preise/")
        self.assertIn('toolname="preis_berechnen"', form)
        self.assertIn("toolautosubmit", form)


@override_settings(SITE_URL="https://mandari.de", ALLOWED_HOSTS=["mandari.de", "testserver"])
class ReleaseFeedTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("setup_initial_pages", stdout=StringIO())

    def test_atom_feed(self):
        antwort = self.client.get("/releases/feed.xml", HTTP_HOST="mandari.de")
        self.assertEqual(antwort.status_code, 200)
        self.assertTrue(antwort["Content-Type"].startswith("application/atom+xml"))
        text = antwort.content.decode()
        self.assertIn("<title>mandari – Releases</title>", text)
        self.assertIn("https://mandari.de/releases/mandari-0-14/", text)

    def test_release_seiten_verweisen_auf_den_feed(self):
        html = self.client.get("/releases/", HTTP_HOST="mandari.de").content.decode()
        self.assertIn('<link rel="alternate" type="application/atom+xml"', html)

    def test_alter_blog_feed_leitet_weiter(self):
        antwort = self.client.get("/blog/feed/", HTTP_HOST="mandari.de")
        self.assertEqual((antwort.status_code, antwort["Location"]), (301, "/releases/feed.xml"))
