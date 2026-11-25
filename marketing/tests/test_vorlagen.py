"""Vorlagen ohne mehrzeilige Kurzkommentare.

Django kennt ``{# … #}`` nur innerhalb einer Zeile. Reicht der Kommentar über einen Zeilenumbruch, steht er als Text
auf der Seite (so auf /preise/ im Entwurf vom 25.11.2026 und in mandari zweimal in Produktion). Mehrzeilige
Kommentare gehören in ``{% comment %} … {% endcomment %}``.
"""

import re

from django.conf import settings
from django.test import SimpleTestCase

KURZKOMMENTAR = re.compile(r"\{#(?!.*?#\}).*$", re.MULTILINE)


class VorlagenTests(SimpleTestCase):
    def test_keine_mehrzeiligen_kurzkommentare(self):
        funde = []
        for datei in sorted((settings.BASE_DIR / "templates").rglob("*.html")):
            for nummer, zeile in enumerate(datei.read_text(encoding="utf-8").splitlines(), 1):
                if KURZKOMMENTAR.search(zeile):
                    funde.append(f"{datei.relative_to(settings.BASE_DIR)}:{nummer}")
        self.assertEqual(funde, [], "{# … #} über mehrere Zeilen: {% comment %} verwenden")
