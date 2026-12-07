"""
Die Website für KI-Agenten, KI-Suchen und Browser mit Agenten (GEO): Markdown, WebMCP, Vorab-Laden.

**Markdown je Seite** (``marketing/markdown.py``). Jede Seite gibt es auch als Markdown, auf zwei Wegen:

* unter derselben Adresse mit ``Accept: text/markdown`` (Content Negotiation; HTML-Antworten tragen dafür
  ``Vary: Accept``),
* unter der Adresse mit ``.md`` (``/preise.md``, Startseite ``/index.md``; wie bei llmstxt.org auch
  ``/preise/index.html.md``). Diese Antworten nennen die HTML-Seite als kanonische Adresse (``Link: rel=canonical``),
  damit Suchmaschinen sie nicht als Doppel führen.

``/llms-full.txt`` fasst die Seiten aus ``/llms.txt`` als Markdown zusammen (je Prozess eine Stunde
zwischengespeichert).

**WebMCP** (Chrome, Origin-Trial): Den Token für die Domain schickt die Website als Kopfzeile ``Origin-Trial``
(``WEBMCP_ORIGIN_TRIAL_TOKEN``), nicht als ``<meta>``: Das HTML der ersten Antwort bleibt so klein wie bisher
(``scripts/check_kritisches_css.py``). Die Werkzeuge selbst stehen an den Formularen (``toolname``) und in
``static/js/webmcp.js``.

**Speculation Rules**: Die Kopfzeile ``Speculation-Rules`` verweist auf ``/speculationrules.json``. Chrome lädt damit
eine Seite der Website schon vor, wenn der Zeiger auf ihrem Link ruht oder er den Link antippt; der Seitenwechsel ist
dann sofort da. Ausgenommen sind die Anwendung (Bürgerportal, Work), Verwaltung, Dateien und Adressen mit Parametern.
"""

from __future__ import annotations

import json
import logging
import re
from urllib.parse import urlsplit

from django.conf import settings
from django.core.cache import cache
from django.http import HttpResponse
from django.utils.cache import patch_vary_headers
from django.views.decorators.http import require_http_methods

from marketing import seo
from marketing.markdown import html_zu_markdown

logger = logging.getLogger(__name__)

MARKDOWN = "text/markdown; charset=utf-8"
#: Pfade, die nicht die Website ausliefert oder die kein Markdown bekommen
OHNE_MARKDOWN = ("/cms-admin/", "/django-admin/", "/documents/", "/static/", "/media/", "/altcha/", "/health/")
LLMS_FULL_CACHE = "agenten:llms-full"
LLMS_FULL_SEKUNDEN = 3600

#: Vorab-Laden (Speculation Rules) für Links auf Seiten der Website; ``moderate``: beim Verweilen des Zeigers oder
#: beim Antippen, nicht für jeden Link der Seite
SPECULATION_RULES = {
    "prerender": [
        {
            "where": {
                "and": [
                    {"href_matches": "/*"},
                    {
                        "not": {
                            "href_matches": [
                                "/insight/*",
                                "/work/*",
                                "/api/*",
                                "/oparl/*",
                                "/cms-admin/*",
                                "/django-admin/*",
                                "/documents/*",
                                "/altcha/*",
                                "/*\\?*",
                                "/*.md",
                                "/*.txt",
                                "/*.xml",
                            ]
                        }
                    },
                    {"not": {"selector_matches": "[rel~=nofollow], [download], [target=_blank]"}},
                ]
            },
            "eagerness": "moderate",
        }
    ]
}


def html_pfad(md_pfad: str) -> str | None:
    """HTML-Adresse zu einer Markdown-Adresse: ``/preise.md`` und ``/preise/index.html.md`` → ``/preise/``."""
    if not md_pfad.endswith(".md") or md_pfad.startswith(OHNE_MARKDOWN):
        return None
    pfad = md_pfad[: -len(".md")]
    for ende in ("/index.html", "/index"):
        if pfad.endswith(ende):
            pfad = pfad[: -len(ende)]
            break
    pfad = pfad.rstrip("/")
    if "//" in pfad or "/." in pfad:
        return None
    return f"{pfad}/" if pfad else "/"


def md_pfad(pfad: str) -> str:
    """Markdown-Adresse zu einer HTML-Adresse: ``/preise/`` → ``/preise.md``, ``/`` → ``/index.md``."""
    pfad = pfad.rstrip("/")
    return f"{pfad}.md" if pfad else "/index.md"


def will_markdown(accept: str) -> bool:
    """Bevorzugt der Aufrufer Markdown? Nur, wenn ``text/markdown`` mindestens so hoch gewichtet ist wie HTML."""
    gewichte: dict[str, float] = {}
    for teil in accept.split(","):
        typ, *parameter = (p.strip() for p in teil.split(";"))
        q = 1.0
        for p in parameter:
            if p.startswith("q="):
                try:
                    q = float(p[2:])
                except ValueError:
                    q = 0.0
        gewichte[typ.lower()] = max(q, gewichte.get(typ.lower(), 0.0))
    markdown = gewichte.get("text/markdown", 0.0)
    return markdown > 0 and markdown >= gewichte.get("text/html", 0.0)


def _html(response) -> bool:
    return response.get("Content-Type", "").startswith("text/html") and not getattr(response, "streaming", False)


def _als_markdown(request, response, kanonisch: str | None = None):
    """HTML-Antwort (200) in Markdown umwandeln; Kopfzeilen für HTML (CSP) entfallen."""
    if hasattr(response, "render") and not response.is_rendered:
        response.render()
    text = html_zu_markdown(response.content.decode(response.charset or "utf-8"), seo.absolute_url(request.path))
    response.content = text.encode("utf-8")
    response["Content-Type"] = MARKDOWN
    # CommonMiddleware (weiter innen) hat die Länge der HTML-Seite eingetragen
    response["Content-Length"] = str(len(response.content))
    for kopf in ("Content-Security-Policy", "Content-Security-Policy-Report-Only", "Origin-Trial", "Speculation-Rules"):
        if kopf in response:
            del response[kopf]
    if kanonisch:
        response["Link"] = f'<{kanonisch}>; rel="canonical"'
    return response


class AgentenMiddleware:
    """Markdown für Agenten (``.md`` und ``Accept: text/markdown``), Origin-Trial und Speculation Rules für HTML.

    Steht in ``MIDDLEWARE`` direkt nach ``ConditionalGetMiddleware``: Deren ETag gilt so für die ausgelieferte Fassung,
    und die inneren Middlewares (Link-Kopfzeile, CSP) arbeiten an der HTML-Seite wie sonst.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        markdown_adresse = request.method in ("GET", "HEAD") and html_pfad(request.path_info)
        if markdown_adresse:
            # Die HTML-Seite rendern lassen, als hätte jemand sie aufgerufen
            request.path_info = markdown_adresse
            request.path = request.META.get("SCRIPT_NAME", "").rstrip("/") + markdown_adresse
            request.META["PATH_INFO"] = markdown_adresse
        response = self.get_response(request)

        if markdown_adresse:
            if 300 <= response.status_code < 400 and response.get("Location", "").startswith("/"):
                ziel = urlsplit(response["Location"])
                response["Location"] = (
                    md_pfad(ziel.path)
                    + (f"?{ziel.query}" if ziel.query else "")
                    + (f"#{ziel.fragment}" if ziel.fragment else "")
                )
            elif response.status_code == 200 and _html(response):
                _als_markdown(request, response, kanonisch=seo.absolute_url(markdown_adresse))
            return response

        if not _html(response) or request.path.startswith(OHNE_MARKDOWN):
            return response
        patch_vary_headers(response, ("Accept",))
        if (
            response.status_code == 200
            and request.method in ("GET", "HEAD")
            and will_markdown(request.headers.get("Accept", ""))
        ):
            return _als_markdown(request, response)
        if 300 <= response.status_code < 400:
            return response
        token = getattr(settings, "WEBMCP_ORIGIN_TRIAL_TOKEN", "")
        if token and "Origin-Trial" not in response:
            response["Origin-Trial"] = token
        if "Speculation-Rules" not in response:
            response["Speculation-Rules"] = '"/speculationrules.json"'
        return response


@require_http_methods(["GET", "HEAD"])
def speculation_rules(request):
    antwort = HttpResponse(
        json.dumps(SPECULATION_RULES, separators=(",", ":")), content_type="application/speculationrules+json"
    )
    antwort["Cache-Control"] = "public, max-age=86400"
    return antwort


class SeiteGestoert(Exception):
    """Eine Seite für /llms-full.txt antwortete mit einem Fehler (5xx); der Zusammenschnitt wäre unvollständig."""


def _seite_markdown(client, pfad: str) -> str:
    antwort = client.get(pfad, HTTP_ACCEPT="text/markdown")
    if antwort.status_code >= 500:
        raise SeiteGestoert(f"{pfad}: HTTP {antwort.status_code}")
    if antwort.status_code != 200 or not antwort.get("Content-Type", "").startswith("text/markdown"):
        return ""  # Seite gibt es nicht (mehr) oder ist keine HTML-Seite: fehlt zu Recht
    return antwort.content.decode("utf-8")


def llms_full_inhalt() -> str:
    """Alle Seiten aus /llms.txt als Markdown, getrennt durch Linien, in der Reihenfolge von /llms.txt.

    Antwortet eine Seite mit einem Serverfehler, bricht ``SeiteGestoert`` ab: Ein Zusammenschnitt ohne sie soll nicht
    eine Stunde lang im Zwischenspeicher stehen.
    """
    # Die Seiten durchlaufen denselben Weg wie ein Aufruf von außen (Middlewares, Kontext, Vorlagen). Der
    # Test-Client tut genau das im selben Prozess und lässt die Datenbankverbindung offen.
    from django.test import Client

    from marketing import llms

    basis = urlsplit(seo.site_url())
    client = Client(
        HTTP_HOST=basis.netloc or "localhost", secure=basis.scheme == "https", raise_request_exception=False
    )
    pfade = ["/"] + [pfad for _, abschnitt in llms.ABSCHNITTE for pfad in abschnitt]
    teile = [
        "# mandari – alle Seiten als Markdown",
        "",
        f"> Volltext der Seiten von {seo.site_url()} für Sprachmodelle. Übersicht: {seo.absolute_url('/llms.txt')}",
    ]
    gesehen = set()
    for pfad in pfade:
        if pfad in gesehen:
            continue
        gesehen.add(pfad)
        text = _seite_markdown(client, pfad)
        if text:
            teile += ["", "---", "", re.sub(r"^---\n.*?\n---\n", "", text, count=1, flags=re.S).strip()]
            teile.append(f"\nQuelle: {seo.absolute_url(pfad)}")
    return "\n".join(teile) + "\n"


@require_http_methods(["GET", "HEAD"])
def llms_full_txt(request):
    inhalt = cache.get(LLMS_FULL_CACHE)
    if inhalt is None:
        try:
            inhalt = llms_full_inhalt()
        except SeiteGestoert:
            logger.warning("llms-full.txt nicht erzeugt, eine Seite antwortete mit einem Fehler", exc_info=True)
            antwort = HttpResponse(
                "Vorübergehend nicht verfügbar. Die Übersicht steht unter /llms.txt.\n",
                content_type="text/plain; charset=utf-8",
                status=503,
            )
            antwort["Retry-After"] = "60"
            antwort["Cache-Control"] = "no-store"
            return antwort
        cache.set(LLMS_FULL_CACHE, inhalt, LLMS_FULL_SEKUNDEN)
    antwort = HttpResponse(inhalt, content_type="text/plain; charset=utf-8")
    antwort["Cache-Control"] = "public, max-age=3600"
    return antwort
