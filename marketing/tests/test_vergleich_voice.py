"""Voice-Vergleich (/vergleich/mandari-voice/ und Einzelvergleiche): Regeln für vergleichende Werbung (§ 6 UWG)."""

import re
from io import StringIO

from django.core.management import call_command
from django.test import TestCase

from marketing import seeds_vergleich_voice as sv

KUERZEL = re.compile(r"\[([A-Z]{2}\d+)(?:, ([A-Z]{2}\d+))*\]")


class DatenTests(TestCase):
    def test_jede_angabe_zu_einem_anbieter_hat_eine_quelle(self):
        for slug, v in sv.ANBIETER.items():
            for key, (status, zusatz) in v["cells"].items():
                self.assertIn(status, ("yes", "partial", "unknown"), f"{slug}/{key}")
                if status == "unknown":
                    continue
                treffer = re.findall(r"[A-Z]{2}\d+", zusatz)
                self.assertTrue(treffer, f"{slug}/{key}: Angabe ohne Quelle: {zusatz}")
                for kuerzel in treffer:
                    self.assertIn(kuerzel, sv.QUELLEN, f"{slug}/{key}: Quelle {kuerzel} fehlt")
                    self.assertTrue(kuerzel.startswith(v["praefix"]), f"{slug}/{key}: fremde Quelle {kuerzel}")

    def test_alle_kriterien_belegt_oder_offen(self):
        schluessel = {key for _, rows in sv.GRUPPEN for key, _ in rows}
        self.assertEqual(set(sv._voice()), schluessel)
        for slug, v in sv.ANBIETER.items():
            self.assertLessEqual(set(v["cells"]), schluessel, slug)

    def test_nie_fehlt_behaupten(self):
        for slug, v in sv.ANBIETER.items():
            for key, (_, zusatz) in v["cells"].items():
                for wort in ("fehlt", "nicht vorhanden", "nicht möglich", "bietet kein", "gibt es nicht"):
                    self.assertNotIn(wort, zusatz.lower(), f"{slug}/{key}: {zusatz}")

    def test_voice_nennt_offen_was_fehlt(self):
        voice = sv._voice()
        self.assertEqual(voice["kunden"][0], "open")
        self.assertEqual(voice["aufnahme"][0], "partial")


class SeitenTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("setup_initial_pages", stdout=StringIO())
        call_command("migrate_pages_to_streamfield", stdout=StringIO())

    def test_uebersicht_und_einzelvergleiche(self):
        html = self.client.get("/vergleich/mandari-voice/").content.decode("utf-8")
        self.assertIn("mandari Voice im Vergleich", html)
        self.assertIn('id="uebersicht"', html)
        self.assertIn("keine öffentliche Angabe", html)
        for slug, v in sv.ANBIETER.items():
            self.assertIn(f'href="/vergleich/{slug}/"', html)
            seite = self.client.get(f"/vergleich/{slug}/")
            self.assertEqual(seite.status_code, 200, slug)
            text = seite.content.decode("utf-8")
            self.assertIn(v["kurzname"], text)
            self.assertIn("Hinweis zu diesem Vergleich", text)
            for kuerzel in sv.QUELLEN:
                if kuerzel.startswith(v["praefix"]):
                    self.assertIn(f"[{kuerzel}]", text, f"{slug}: Quelle {kuerzel} fehlt in der Liste")

    def test_verlinkt_von_voice_und_ris_vergleich(self):
        for url in ("/voice/", "/vergleich/"):
            self.assertIn('href="/vergleich/mandari-voice/"', self.client.get(url).content.decode("utf-8"), url)
