"""
Marketing-specific Django views.

Most marketing pages are rendered by Wagtail. This module holds the few routes
that live outside the page tree: Altcha challenges, robots.txt, security.txt,
the Responsible-Disclosure policy and the info page of the mandari-ingestor
(/ingestor/). /status/ and the former /crawler/ are plain 301 redirects (see
website/urls.py).
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import logging
import secrets
import time
from urllib.parse import parse_qs

from django.conf import settings
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.http import require_GET, require_http_methods

logger = logging.getLogger(__name__)


# ─────────────────────────── Altcha (DSGVO-konformer Captcha-Ersatz) ─────────
#
# Altcha ist ein Open-Source-Captcha auf Proof-of-Work-Basis. Kein Drittland,
# keine User-Tracking, kein externes API. Wir hosten die JS-Library lokal
# unter static/vendor/altcha/ und betreiben Challenge-Generierung +
# Validierung selbst.
#
# Algorithmus (aus der Altcha-Spec):
#   1. Server würfelt salt + number, bildet challenge = sha256(salt + number)
#   2. Server signiert challenge mit HMAC-SHA256(secret) → signature
#   3. Client (Browser) versucht number durch Brute-Force zu finden (PoW)
#   4. Client schickt payload (base64-JSON) zurück mit number, salt, sig
#   5. Server prüft: hash stimmt + signature stimmt + Aufgabe nicht abgelaufen
#      (Ablaufzeit steht als ?expires=<Unix-Sekunden> im Salt und ist damit von der
#      Signatur gedeckt; das Widget holt nach Ablauf selbst eine neue Aufgabe).
#      Die Einmal-Prüfung je Formular übernimmt der Form-Handler.
#
# Dependency-frei — alles in Python-stdlib.


@require_GET
def altcha_challenge(request):
    """Generiert eine Altcha-Challenge (JSON), die der <altcha-widget> abholt."""
    secret = getattr(settings, "ALTCHA_HMAC_KEY", "")
    max_number = getattr(settings, "ALTCHA_MAX_NUMBER", 100000)
    expires = int(time.time()) + int(getattr(settings, "ALTCHA_EXPIRES_SECONDS", 3600))

    salt = f"{secrets.token_hex(16)}?expires={expires}"
    number = secrets.randbelow(max_number)
    challenge = hashlib.sha256(f"{salt}{number}".encode()).hexdigest()
    signature = hmac.new(
        secret.encode(),
        challenge.encode(),
        hashlib.sha256,
    ).hexdigest()

    return JsonResponse(
        {
            "algorithm": "SHA-256",
            "challenge": challenge,
            "salt": salt,
            "signature": signature,
            "maxnumber": max_number,
        }
    )


def altcha_expires(salt: str) -> int | None:
    """Ablaufzeit einer Aufgabe (Unix-Sekunden) aus ihrem Salt, ``None`` ohne Angabe."""
    value = parse_qs(str(salt).partition("?")[2]).get("expires", [""])[0]
    return int(value) if value.isascii() and value.isdigit() else None


def verify_altcha_payload(payload_b64: str) -> bool:
    """Verifiziert eine Altcha-Lösung. Aufrufen im Form-Handler.

    Beispiel im Kontakt-View:

        from marketing.views import verify_altcha_payload

        def kontakt(request):
            if request.method == "POST":
                if not verify_altcha_payload(request.POST.get("altcha", "")):
                    messages.error(request, "Captcha-Prüfung fehlgeschlagen.")
                    return redirect("kontakt")
                # ...rest der Form-Verarbeitung...

    Returns ``True`` bei gültiger Signatur, korrektem PoW und nicht abgelaufener
    Aufgabe, sonst ``False``.
    """
    if not payload_b64:
        return False
    try:
        payload = json.loads(base64.b64decode(payload_b64))
        salt = payload["salt"]
        number = payload["number"]
        challenge = payload["challenge"]
        signature = payload["signature"]
        algorithm = payload.get("algorithm", "")
    except (KeyError, ValueError, TypeError, json.JSONDecodeError):
        logger.warning("Altcha payload malformed")
        return False

    if algorithm != "SHA-256":
        return False

    # Prüfe: Hash der Lösung entspricht der Challenge
    expected_challenge = hashlib.sha256(f"{salt}{number}".encode()).hexdigest()
    if not isinstance(challenge, str) or not hmac.compare_digest(expected_challenge.encode(), challenge.encode()):
        return False

    # Prüfe: Signatur ist valide (challenge wurde von uns ausgestellt)
    secret = getattr(settings, "ALTCHA_HMAC_KEY", "")
    expected_signature = hmac.new(
        secret.encode(),
        challenge.encode(),
        hashlib.sha256,
    ).hexdigest()
    if not hmac.compare_digest(expected_signature.encode(), str(signature).encode()):
        return False

    # Prüfe: Aufgabe ist nicht abgelaufen (Aufgaben ohne Ablaufzeit gelten nicht)
    expires = altcha_expires(salt)
    return expires is not None and expires > time.time()


# ─────────────────────────── robots.txt (RFC 9309) ──────────────────────────


@require_http_methods(["GET", "HEAD"])
def robots_txt(request):
    """Serves /robots.txt according to RFC 9309.

    Standardized crawl directives for search engines and bots. Must be served
    as text/plain at the site root and return 200.

    Format reference: https://www.rfc-editor.org/rfc/rfc9309
    """
    site_url = (getattr(settings, "SITE_URL", "") or "https://mandari.de").rstrip("/")

    body = f"""# mandari robots.txt
# RFC 9309 — https://www.rfc-editor.org/rfc/rfc9309
#
# Welcome, crawler. mandari is an open-source Ratsinformationssystem.
# Public source: https://github.com/mandariOSS/mandari

# Default rule: crawl everything except admin & system endpoints
User-agent: *
Allow: /
Disallow: /cms-admin/
Disallow: /django-admin/
Disallow: /documents/
Disallow: /altcha/
Disallow: /work/

# Dateivorschau: nichts für den Suchindex, und sie ruft Dokumente an der Quelle ab
Disallow: /insight/dokumente/

# Nichts für den Suchindex: Hilfe zum Abonnieren, Feeds einzelner Vorgänge und Gremien, Kalenderdateien.
# Die Seiten selbst stehen in den Sitemaps, Feeds ganzer Listen (etwa /insight/vorgaenge/feed.atom) bleiben offen
Disallow: /insight/abonnieren/
Disallow: /insight/vorgaenge/*/feed.atom
Disallow: /insight/gremien/*/feed.atom
Disallow: /insight/termine/*/kalender.ics

# Varianten derselben Seite: Die kanonische Adresse steht ohne diese Parameter in den Sitemaps
Disallow: /*?download=
Disallow: /*&download=
Disallow: /*?subject=
Disallow: /insight/?body=
Disallow: /insight/kommunen/?

# Inhalte dürfen in Suchen und als Grundlage für Antworten von KI-Assistenten erscheinen
# (Content Signals, https://contentsignals.org/)
Content-Signal: search=yes, ai-input=yes

# Unser eigener Abruf: Die Demo-Quelle liegt auf diesem Host, ihre Dateien tragen ?download=1
User-agent: mandari-ingestor
Allow: /

# Sitemaps (sitemaps.org)
Sitemap: {site_url}/sitemap.xml
Sitemap: {site_url}/sitemap-insight-index.xml

# Für KI-Agenten: Katalog (Agentic Resource Discovery) mit MCP-Server und Schnittstelle
Agentmap: {site_url}/.well-known/ard.json
# Übersicht für Sprachmodelle: {site_url}/llms.txt, alle Seiten als Markdown: {site_url}/llms-full.txt
#
# Ganze Kommunen bitte nicht Seite für Seite abrufen. Alle Daten einer Kommune gibt es in einem Abruf,
# danach nur noch die Änderungen, kostenlos und ohne Anmeldung (Anleitung in {site_url}/llms.txt):
# https://oparl.mandari.de/oparl/v1/body/<name>/kommparl/snapshot
# https://oparl.mandari.de/oparl/v1/body/<name>/kommparl/changes?after=<cursor>
"""
    return HttpResponse(body, content_type="text/plain; charset=utf-8")


# ─────────────────────────── Security.txt (RFC 9116) ────────────────────────


def security_disclosure_view(request):
    """Render /sicherheit/disclosure/ — Responsible Disclosure policy.

    Served via Django (not Wagtail) because Wagtail's MarketingPage tree
    doesn't allow nesting under /sicherheit/. This route is registered in
    website/urls.py BEFORE the Wagtail catch-all.
    """
    return render(request, "marketing/sicherheit_disclosure.html")


def ingestor_info_view(request):
    """Render /ingestor/ — Infoseite zum mandari-ingestor.

    Der User-Agent des Ingestors verweist auf diese Seite (Transparenz gegenüber
    RIS-Betreibern); via Django-View vor dem Wagtail-Catch-all registriert.
    Bis 18.10.2026 hieß sie /crawler/, die alte Adresse leitet dauerhaft hierher.
    """
    return render(request, "marketing/ingestor.html")


def _beispiel_seit() -> str:
    """Beginn des Vormonats (UTC): Das Beispiel liefert etwas, und die Seite ändert sich höchstens monatlich."""
    from datetime import timedelta

    from django.utils import timezone

    erster = timezone.localdate().replace(day=1)
    return (erster - timedelta(days=1)).replace(day=1).isoformat() + "T00:00:00Z"


def _system_url() -> str:
    """Einstieg der Schnittstelle, auch ohne abrufbare Übersicht."""
    from marketing import offene_daten

    return (offene_daten.quelle() or "https://oparl.mandari.de/oparl/").rstrip("/") + "/v1/system"


@require_http_methods(["GET", "HEAD"])
def offene_daten_view(request):
    """/offene-daten/: Einstieg in die OParl-Schnittstelle und die Adressen je Kommune (mandari#1309)."""
    from marketing import offene_daten, seo

    verzeichnis = offene_daten.verzeichnis()
    system_url = verzeichnis.system if verzeichnis else _system_url()
    beispiel = None
    if verzeichnis and verzeichnis.kommunen:
        beispiel = verzeichnis.kommune("muenster") or verzeichnis.kommunen[0]
    seite = seo.absolute_url(reverse("offene_daten"))
    katalog = {
        "@type": "DataCatalog",
        "name": "mandari: Ratsinformationen als offene Daten (OParl 1.1)",
        "url": seite,
        "inLanguage": "de",
        "sameAs": system_url,
        "dataset": [
            offene_daten.datensatz(
                k, seo.absolute_url(reverse("offene_daten_kommune", kwargs={"slug": k.slug})) if k.slug else seite
            )
            for k in (verzeichnis.kommunen if verzeichnis else ())
        ],
    }
    return render(
        request,
        "marketing/offene_daten.html",
        {
            "verzeichnis": verzeichnis,
            "system_url": system_url,
            "bodies_url": system_url.rsplit("/", 1)[0] + "/bodies",
            "beispiel": beispiel,
            "beispiel_vorlagen": beispiel.liste("paper") if beispiel else None,
            "beispiel_seit": _beispiel_seit(),
            # Ältere Stände im Zwischenspeicher kennen das Feld noch nicht
            "mcp_url": getattr(verzeichnis, "mcp", ""),
            "doku_url": settings.OPARL_DOKU_URL,
            "strukturdaten_zusatz": [katalog],
        },
    )


@require_http_methods(["GET", "HEAD"])
def offene_daten_kommune_view(request, slug):
    """/offene-daten/<slug>/: die OParl-Adressen einer Kommune auf eigener Seite (mandari#1309)."""
    from django.http import Http404

    from marketing import offene_daten, seo

    verzeichnis = offene_daten.verzeichnis()
    kommune = verzeichnis.kommune(slug) if verzeichnis else None
    if kommune is None:
        raise Http404("Keine offenen Daten unter diesem Namen")
    seite = seo.absolute_url(reverse("offene_daten_kommune", kwargs={"slug": kommune.slug}))
    return render(
        request,
        "marketing/offene_daten_kommune.html",
        {
            "kommune": kommune,
            "vorlagen": kommune.liste("paper"),
            "system_url": verzeichnis.system,
            "beispiel_seit": _beispiel_seit(),
            "doku_url": settings.OPARL_DOKU_URL,
            "strukturdaten_zusatz": [offene_daten.datensatz(kommune, seite)],
        },
    )


@require_http_methods(["GET", "HEAD"])
def security_txt(request):
    """Serves /.well-known/security.txt according to RFC 9116.

    Standardized location for security researchers to find disclosure
    contact information. Must be served as text/plain over HTTPS.

    Format reference: https://www.rfc-editor.org/rfc/rfc9116
    """
    site_url = (getattr(settings, "SITE_URL", "") or "https://mandari.de").rstrip("/")

    # Expiration date — RFC 9116 requires this. Fixed date, aligned with the
    # published PGP key (valid until 07/2028); regenerate before expiry.
    expires = "2027-07-31T00:00:00.000Z"

    body = f"""# mandari Security Disclosure
# RFC 9116 — https://www.rfc-editor.org/rfc/rfc9116

Contact: mailto:security@mandari.de
Contact: {site_url}/sicherheit/disclosure/
Expires: {expires}
Encryption: {site_url}/wstatic/security/mandari-pgp-key.asc
Preferred-Languages: de, en
Canonical: {site_url}/.well-known/security.txt
Policy: {site_url}/sicherheit/disclosure/
Acknowledgments: {site_url}/sicherheit/disclosure/#hall-of-fame

# PGP-Fingerprint: 5D06 A2BC B71C 6095 7A23 0BD8 7E96 93FD 0505 3234
# Eingangsbestätigung innerhalb von 3 Werktagen, erste Einschätzung mit
# Schweregrad (CVSS 3.1) innerhalb von 7 Tagen, Zwischenstand spätestens
# nach zwei Wochen.
# Korrektur nach Schweregrad: kritisch innerhalb von 72 Stunden, hoch
# innerhalb von 7 Tagen, mittel innerhalb von 30 Tagen.
# Vollständige Offenlegung 90 Tage nach Veröffentlichung des Fixes, früher
# bei bereits ausgenutzten Lücken. Safe-Harbor für gutgläubige Forschung —
# siehe Policy. Fristen wie in
# https://github.com/mandariOSS/mandari/blob/main/SECURITY.md

# Andere Meldewege (RFC 2142):
#   abuse@mandari.de         — Spam, illegaler Content, Belästigung, Urheberrecht
#                              ({site_url}/abuse/)
#   datenschutz@mandari.de   — DSGVO-Anfragen, Auskunft, Löschung
#   legal@mandari.de         — Behörden-Anfragen, Rechtliches
#   conduct@mandari.de       — Code-of-Conduct-Verstöße in der Community
#   barrierefreiheit@mandari.de — BFSG-Feedback ({site_url}/barrierefreiheit/)
#   postmaster@mandari.de    — E-Mail-Probleme
"""
    return HttpResponse(body, content_type="text/plain; charset=utf-8")
