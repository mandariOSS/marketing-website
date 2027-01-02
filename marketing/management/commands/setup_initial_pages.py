"""
Management Command: Erstellt den initialen Wagtail Page-Tree.

Idempotent — kann beliebig oft ausgeführt werden.
Erstellt nur Seiten, die noch nicht existieren.

Usage:
    python manage.py setup_initial_pages
"""

from django.core.management.base import BaseCommand
from django.template import TemplateDoesNotExist
from django.template.loader import get_template as load_template
from wagtail.models import Page, Site

from marketing import seo_texte

# Kontaktseite (ContactPage, eigener Seitentyp) – `refresh_seeded_page kontakt --force`
# bringt Titel und SEO-Felder einer bestehenden Seite auf diesen Stand.
CONTACT_PAGE_META = {
    "title": "Kontakt",
    "slug": "kontakt",
    "seo_title": "Kontakt",
    "search_description": (
        "Erstgespräch mit mandari vereinbaren oder eine Nachricht schreiben – für Verwaltungen, Fraktionen, "
        "Partner und Presse. Antwort innerhalb eines Werktags."
    ),
}


def seeded_custom_template(slug: str) -> str:
    """Template, das der Seed für eine Marketing-Seite vorsieht ('' = Standard-Template).

    Steht im Eintrag von MARKETING_PAGE_META ein ``custom_template`` (Seiten mit festen
    Abschnitten, z. B. company/unternehmen.html), setzen es `migrate_pages_to_streamfield`
    und `refresh_seeded_page`; sonst rendert marketing_page.html.
    """
    meta = next((m for m in MARKETING_PAGE_META if m["slug"] == slug), None)
    return (meta or {}).get("custom_template", "")


# ── Startseite: Metadaten ─────────────────────────────────────────────────
# Inhalt der Startseite steht in templates/marketing/landing.html; Titel und
# SEO-Felder hier, damit `refresh_seeded_page startseite --nur-meta` sie auf
# bestehenden Datenbanken nachzieht.
# Seitentitel mit dem Suchbegriff „Ratsinformationssystem“ (Entscheidung Sven, Issue mandariOSS/mandari#939). Er ist
# länger als die 60 Zeichen der Unterseiten; für die Startseite gilt kein Längenziel (scripts/check_site_structure.py).
# H1, Text und Blöcke der Startseite bleiben unverändert.
HOME_PAGE_META = {
    "title": "mandari",
    "subtitle": "Software für die offene Verwaltung",
    "seo_title": "mandari – Ratsinformationssystem und Software für die offene Verwaltung",
    "search_description": (
        "mandari, das offene Ratsinformationssystem: Sitzungsdienst, Fraktionsarbeit, Übertragung und "
        "Bürgerportal auf einer Plattform. Open Source aus Deutschland."
    ),
}


# ── Marketing-Seiten: Metadaten (Titel, SEO) ──────────────────────────────
# Modul-Level, damit `refresh_seeded_page` bei Live-Updates auch Titel und
# SEO-Felder auf den aktuellen Seed-Stand bringen kann.
# SEO-Titel und Descriptions einzelner Seiten überschreibt marketing/seo_texte.py (unter der Liste).
MARKETING_PAGE_META = [
    # ── Produkt / Lösungen ────────────────────────────────────────────
    # /produkte/ (Plattform-Übersicht) und /fraktionen/ (mandari Work) ersetzen
    # das frühere /produkt/ — es leitet per 301 auf /fraktionen/ (website/urls.py)
    # und wird mit `retire_page produkt --redirect /fraktionen/` zurückgezogen.
    {
        "title": "Produkte",
        "slug": "produkte",
        "seo_title": "Produkte für die offene Verwaltung",
        "search_description": (
            "Ratsinformationssystem, Fraktionsarbeit und Bürgerportal auf einer offenen Plattform: "
            "mandari Session, Work und Insight mit allen Funktionen im Überblick."
        ),
    },
    # Sachseite zum Begriff (SEO, Issue mandariOSS/mandari#914): Was ein Ratsinformationssystem ist und was
    # mandari davon abdeckt. Ohne Preise; im Produkte-Menü und in der Fußzeile verlinkt.
    {
        "title": "Ratsinformationssystem",
        "slug": "ratsinformationssystem",
        "seo_title": "Ratsinformationssystem für Kommunen",
        "search_description": (
            "Was ein Ratsinformationssystem leistet und wie mandari es umsetzt: Sitzungsdienst, Fraktionsarbeit "
            "und Bürgerportal mit offener OParl-Schnittstelle."
        ),
    },
    # Sachseiten zu weiteren Suchbegriffen (SEO-Kaufbegriffe, Issue mandariOSS/mandari#939), ohne Preise; in der
    # Fußzeile unter Produkte und als Textlinks aus /produkte/, /kommunen/ und /ratsinformationssystem/ verlinkt.
    # Inhalte: marketing/seeds_sitzungsmanagement.py, seeds_buergerinformationssystem.py, seeds_oparl.py.
    {
        "title": "Sitzungsmanagement",
        "slug": "sitzungsmanagement",
        "seo_title": "Sitzungsmanagement-Software für Verwaltungen",
        "search_description": (
            "Sitzungs- und Gremienmanagement mit mandari Session (Pilotphase): Sitzungen, Ladung, Vorlagen, "
            "Niederschrift und Beschlusskontrolle in einem System."
        ),
    },
    {
        "title": "Bürgerinformationssystem",
        "slug": "buergerinformationssystem",
        "seo_title": "Bürgerinformationssystem und Bürgerportal",
        "search_description": (
            "Das Bürgerinformationssystem mandari Insight: Sitzungen, Vorlagen und Beschlüsse Ihrer Kommune im "
            "Volltext finden, auf der Karte sehen, ohne Anmeldung."
        ),
    },
    # Nicht /oparl/: Den Pfad bedient in jeder Installation die mandari-Anwendung (OParl-API, Caddyfile).
    {
        "title": "OParl-Schnittstelle",
        "slug": "oparl-schnittstelle",
        "seo_title": "OParl-Schnittstelle für offene Ratsdaten",
        "search_description": (
            "Die OParl-Schnittstelle von mandari: Ratsdaten nach OParl 1.1 maschinenlesbar abrufen, als offene "
            "Daten nachnutzen und aus dem bisherigen RIS einlesen."
        ),
    },
    # mandari Voice: eigenständiges Produkt für Übertragung, Live-Untertitel und Niederschrift (Inhalt in
    # marketing/seeds_voice.py); im Produkte-Menü und in der Fußzeile verlinkt, keine Preise in Titel und Description.
    {
        "title": "mandari Voice",
        "slug": "voice",
        "seo_title": "mandari Voice: Livestream und Niederschrift",
        "search_description": (
            "mandari Voice überträgt Ratssitzungen, untertitelt sie live und entwirft die Niederschrift mit "
            "Sprechernamen. Neben jedem RIS, ohne Stimmbiometrie."
        ),
    },
    # Suchbegriff „Fraktionssoftware“ (#939); keine Preise in Titel und Description
    {
        "title": "Für Fraktionen",
        "slug": "fraktionen",
        "seo_title": "Fraktionssoftware für die Ratsarbeit",
        "search_description": (
            "Fraktionssoftware mandari Work: Sitzungen im Team vorbereiten, Anträge mit Fristen und Freigaben "
            "führen – mit den Ratsdaten Ihrer Kommune."
        ),
    },
    {
        "title": "Preise",
        "slug": "preise",
        "seo_title": "Preise",
        "search_description": (
            "Was mandari kostet: Das Bürgerportal ist kostenlos, mandari Work gibt es ab 49,90 € im Monat nach Größe "
            "der Fraktion (bei Buchung bis 31.12.2026 noch 39,90 €), "
            "mandari Session kalkulieren wir je Kommune."
        ),
    },
    # Suchbegriff „Sitzungsdienst“ (#939); den Begriff Ratsinformationssystem trägt /ratsinformationssystem/,
    # Sitzungsmanagement als Sachbegriff /sitzungsmanagement/
    {
        "title": "Für Kommunen & Verwaltungen",
        "slug": "kommunen",
        "seo_title": "Sitzungsdienst-Software für Kommunen",
        "search_description": (
            "mandari Session für Ihren Sitzungsdienst: Sitzungen, Vorlagen und Niederschriften in einem System, mit "
            "OParl, Betrieb in Deutschland und offenem Code."
        ),
    },
    {
        "title": "Migration",
        "slug": "migration",
        "seo_title": "Migration vom Alt-RIS",
        "search_description": "Wechsel von ALLRIS, regisafe oder Somacos zu mandari Session. Vier-Schritte-Plan, was mitkommt, Pilot-Konditionen.",
    },
    {
        "title": "Roadmap",
        "slug": "roadmap",
        "seo_title": "Roadmap",
        "search_description": "Öffentliche Roadmap und geplante Features.",
    },

    # ── Vergleich (Übersicht + Unterseiten via "parent"-Key) ──────────
    # Inhalte kommen aus marketing/seeds_vergleich.py.
    {
        "title": "RIS-Vergleich",
        "slug": "vergleich",
        "show_in_menus": False,
        "seo_title": "Ratsinformationssysteme im Vergleich",
        "search_description": (
            "mandari im sachlichen Vergleich mit Somacos, Sternberg, ALLRIS und regisafe: "
            "48 Funktionen mit Quellen und was mandari auszeichnet. Stand Oktober 2026."
        ),
    },
    {
        "title": "mandari vs. Sternberg SD.NET",
        "slug": "mandari-vs-sternberg",
        "parent": "vergleich",
        "show_in_menus": False,
        "seo_title": "SD.NET-Alternative? mandari vs. Sternberg im Vergleich",
        "search_description": (
            "mandari und Sternberg SD.NET im Vergleich: 48 Funktionen mit Quellen, "
            "von Sitzungsdienst bis KI, und was mandari anders macht. Stand Oktober 2026."
        ),
    },
    {
        "title": "mandari vs. ALLRIS",
        "slug": "mandari-vs-allris",
        "parent": "vergleich",
        "show_in_menus": False,
        "seo_title": "ALLRIS-Alternative? mandari vs. ALLRIS im Vergleich",
        "search_description": (
            "mandari und ALLRIS (CC e-gov) im Vergleich: 48 Funktionen mit Quellen, "
            "von Sitzungsdienst bis KI, und was mandari anders macht. Stand Oktober 2026."
        ),
    },
    {
        "title": "mandari vs. Somacos Session",
        "slug": "mandari-vs-somacos",
        "parent": "vergleich",
        "show_in_menus": False,
        "seo_title": "SessionNet-Alternative? mandari vs. Somacos Session",
        "search_description": (
            "mandari und Somacos Session im Vergleich: 48 Funktionen mit Quellen, "
            "von Sitzungsdienst bis KI, und was mandari anders macht. Stand Oktober 2026."
        ),
    },
    {
        "title": "mandari vs. regisafe",
        "slug": "mandari-vs-regisafe",
        "parent": "vergleich",
        "show_in_menus": False,
        "seo_title": "regisafe-Alternative? mandari vs. regisafe im Vergleich",
        "search_description": (
            "mandari und regisafe im Vergleich: 48 Funktionen mit Quellen, "
            "von Sitzungsdienst bis KI, und was mandari anders macht. Stand Oktober 2026."
        ),
    },
    # Voice-Vergleich (marketing/seeds_vergleich_voice.py), Sven 26.11.2026
    {
        "title": "mandari Voice im Vergleich",
        "slug": "mandari-voice",
        "parent": "vergleich",
        "show_in_menus": False,
        "seo_title": "KI-Protokoll und Livestream für Gremien im Vergleich",
        "search_description": (
            "mandari Voice im sachlichen Vergleich mit SpeechMind, VIDEO.TAXI und Tucan.ai: 24 Funktionen von "
            "Livestream bis Niederschrift, jede Angabe mit Quelle. Stand November 2026."
        ),
    },
    {
        "title": "mandari Voice vs. SpeechMind",
        "slug": "mandari-voice-vs-speechmind",
        "parent": "vergleich",
        "show_in_menus": False,
        "seo_title": "SpeechMind-Alternative? mandari Voice im Vergleich",
        "search_description": (
            "mandari Voice und SpeechMind im Vergleich: 24 Funktionen mit Quellen, von Livestream und Live-"
            "Untertiteln bis zur Niederschrift. Stand November 2026."
        ),
    },
    {
        "title": "mandari Voice vs. VIDEO.TAXI",
        "slug": "mandari-voice-vs-video-taxi",
        "parent": "vergleich",
        "show_in_menus": False,
        "seo_title": "VIDEO.TAXI-Alternative? mandari Voice im Vergleich",
        "search_description": (
            "mandari Voice und VIDEO.TAXI im Vergleich: 24 Funktionen mit Quellen, von Livestream und Live-"
            "Untertiteln bis zur Niederschrift. Stand November 2026."
        ),
    },
    {
        "title": "mandari Voice vs. Tucan.ai",
        "slug": "mandari-voice-vs-tucan-ai",
        "parent": "vergleich",
        "show_in_menus": False,
        "seo_title": "Tucan.ai-Alternative? mandari Voice im Vergleich",
        "search_description": (
            "mandari Voice und Tucan.ai im Vergleich: 24 Funktionen mit Quellen, von Livestream und Live-"
            "Untertiteln bis zur Niederschrift. Stand November 2026."
        ),
    },

    # ── Vertrauen ─────────────────────────────────────────────────────
    # /sicherheit/ wurde in /trust/ integriert (komplette Doppelung)
    {
        "title": "Vergabe und Unterlagen",
        "slug": "vergabe",
        "seo_title": "Vergabe und Unterlagen: Dokumente für Beschaffung und Prüfung | mandari",
        "search_description": "Muster-AVV, TOM, Löschkonzept, Unterauftragsverarbeiter, SBOM, Erklärung zur Barrierefreiheit und Funktionsübersicht für Vergabestellen und IT-Leitungen.",
    },
    {
        "title": "Trust Center",
        "slug": "trust",
        "seo_title": "Trust Center: Datenschutz, Betrieb und Sicherheit",
        "search_description": "Trust Center von mandari: Auftragsverarbeitung nach Art. 28 DSGVO, Unterauftragsverarbeiter, Betrieb in Deutschland, Sicherung und Fahrplan der Nachweise.",
        # Seit 25.11.2026 aus den Mustern (Zusagen, Register, Randspalte) statt Dokumentseite
    },
    {
        "title": "Transparenzbericht",
        "slug": "transparenz",
        "seo_title": "Transparenzbericht 2026",
        "search_description": "Behördenanfragen, Sicherheitsvorfälle und die Reichweite des Bürgerportals.",
    },
    {
        "title": "Barrierefreiheit",
        "slug": "barrierefreiheit",
        "seo_title": "Erklärung zur Barrierefreiheit",
        "search_description": "Pflichterklärung nach BFSG, BITV 2.0, EN 301 549. Konformitätsstand, Feedback, Schlichtungsstelle.",
    },
    {
        "title": "Missbrauch melden",
        "slug": "abuse",
        "seo_title": "Missbrauch melden – Abuse-Kontakte",
        "search_description": "Abuse-Meldestelle für Spam, illegalen Content, Datenschutz, Urheberrecht, Belästigung. DSA- und NetzDG-konform.",
    },

    # ── Community ─────────────────────────────────────────────────────
    {
        "title": "Open Source",
        "slug": "open-source",
        "seo_title": "Open Source",
        "search_description": (
            "mandari steht vollständig unter AGPL-3.0. Was offener Quellcode für Verwaltungen bedeutet: "
            "freie Anbieterwahl, Prüfbarkeit bis zur letzten Zeile, dauerhafte Verfügbarkeit."
        ),
    },
    {
        "title": "Mitmachen",
        "slug": "mitmachen",
        "seo_title": "Mitmachen",
        "search_description": "Werde Teil der mandari-Community. Entwicklung, Dokumentation, Übersetzung.",
    },

    # ── Unternehmen ───────────────────────────────────────────────────
    # Inhalte: marketing/seeds_unternehmen.py. /ueber-uns/ ist in /unternehmen/
    # aufgegangen: 301 in website/urls.py, eine bestehende Seite zieht
    # `retire_page ueber-uns --redirect /unternehmen/` zurück.
    {
        "title": "Unternehmen",
        "slug": "unternehmen",
        "seo_title": "Unternehmen",
        "search_description": (
            "mandari ist ein GovTech-Startup aus Münster: Mission, Wertekompass, Geschäftsmodell, Wegmarken "
            "und die Angaben zum Unternehmen für Eignungsprüfung und Vergabe."
        ),
        # Angaben zum Unternehmen kommen aus „Einstellungen → Unternehmensangaben“ (company.CompanySettings)
        "custom_template": "company/unternehmen.html",
    },
    {
        "title": "Karriere",
        "slug": "karriere",
        "seo_title": "Karriere",
        "search_description": (
            "Arbeiten bei mandari, dem GovTech-Startup aus Münster: Software mit Wirkung bauen, Open Source "
            "by default, früh dabei sein. So arbeiten wir – und so bewirbst du dich."
        ),
    },
    {
        "title": "Partner",
        "slug": "partner",
        "seo_title": "Partner",
        "search_description": (
            "Mit mandari zusammenarbeiten: kommunale IT-Dienstleister und Systemhäuser, Pilotkommunen, "
            "Förderer und Stiftungen sowie die Civic-Tech-Gemeinschaft."
        ),
    },
    {
        "title": "Presse",
        "slug": "presse",
        "seo_title": "Presse",
        "search_description": (
            "Pressebereich von mandari: Kurzprofil, Fakten und Kennzahlen mit Stand, das Logo-Paket zum "
            "Herunterladen und der direkte Weg für Presseanfragen."
        ),
        # Logo-Paket aus static/brand/ (templates/company/_logopaket.html)
        "custom_template": "company/presse.html",
    },
    # /faq/ wurde aufgelöst — Page-spezifische FAQs sind direkt in
    # /preise/, /kontakt/, /migration/ integriert

    # Note: /status/ und /sicherheit/disclosure/ sind KEINE Wagtail-Pages —
    # sie werden von Django-Views (`status_view`, `security_disclosure_view`)
    # in website/urls.py BEFORE dem Wagtail catch-all gerendert.
    # Note: /loesungen/, /team/, /danksagungen/ wurden in Produkt /
    # Über-uns / Open-Source konsolidiert — werden via Django-Redirects
    # in website/urls.py auf die neuen URLs umgeleitet.
]

# SEO-Titel und Descriptions mit geprüften Längen (Issue mandariOSS/mandari#914) gehen den Einträgen oben vor.
seo_texte.anwenden(MARKETING_PAGE_META)


# ── Blog ──────────────────────────────────────────────────────────────────
# Der Blog ruht (keine Beiträge): /blog/ und /blog/feed/ leiten auf /releases/
# (website/urls.py), ein vorhandener Blog-Index wird mit
# `retire_page /blog/ --redirect /releases/` zurückgezogen. Neue Datenbanken
# bekommen keinen Blog-Index mehr. Reaktivieren: README, Abschnitt „Blog reaktivieren“.
BLOG_ENABLED = False

# ── Meta-Descriptions für Seiten ohne eigene Seed-Beschreibung ─────────────
# Werden nur in LEERE search_description-Felder geschrieben (neue und bestehende
# Seiten); im CMS gepflegte Texte bleiben unangetastet.
SEO_DESCRIPTION_DEFAULTS = {
    "impressum": (
        "Impressum von mandari: Anbieter nach § 5 DDG, Kontakt, Umsatzsteuer-Identifikationsnummer "
        "und inhaltlich Verantwortliche."
    ),
    "datenschutz": (
        "Datenschutzerklärung von mandari: welche Daten wir beim Besuch der Website und bei der "
        "Nutzung unserer Dienste verarbeiten, wozu und welche Rechte Sie haben."
    ),
    "agb": (
        "Allgemeine Geschäftsbedingungen für mandari Work und mandari Session: Leistungen, Preise, "
        "Laufzeit und Kündigung, Verfügbarkeit, Datenschutz und Haftung."
    ),
    "quellen": (
        "Quellennachweise von mandari: OParl-Schnittstellen der Kommunen, Lizenzen der "
        "Ratsinformationen, Karten, Geokodierung und KI-Komponenten."
    ),
}

# ── Release-Übersicht ─────────────────────────────────────────────────────
# Frühere Seed-Fassungen werden ersetzt, im CMS geänderte Texte bleiben.
RELEASE_INDEX_META = {
    "seo_title": "Releases: alle Versionen mit Release-Notes",
    "search_description": (
        "Alle Versionen von mandari mit verständlichen Release-Notes: was neu ist für Verwaltung, "
        "Fraktionen und Bürgerportal, die neueste Version zuerst."
    ),
    "intro": (
        "<p>Was sich in mandari ändert: jede Version mit den wichtigsten Neuerungen für Verwaltung, "
        "Fraktionen und Bürgerportal. Den vollständigen Änderungsverlauf finden Sie im "
        '<a href="https://github.com/mandariOSS/mandari/blob/main/CHANGELOG.md">Changelog auf GitHub</a>.</p>'
        "<p>Etwa alle zwei Wochen erscheint eine neue Version, die Nummern folgen Semantic Versioning. Unterstützt "
        "wird immer die jüngste Version, und jede Aktualisierung lässt sich ohne Handarbeit einspielen. Die "
        "Regeln stehen in der "
        '<a href="https://docs.mandari.de/entwicklung/release-politik/">Release- und Support-Politik</a>.</p>'
    ),
}
RELEASE_INDEX_LEGACY = {
    "seo_title": {"Releases – Mandari", "Releases"},
    "search_description": {
        "Versionshistorie und Changelogs.",
        "Alle Versionen von mandari mit verständlichen Release-Notes: was neu ist für Verwaltung, "
        "Fraktionen und Bürgerportal.",
    },
    "intro": {
        "<p>Alle Mandari-Releases mit Changelogs und Release-Notes.</p>",
        "<p>Was sich in mandari ändert: jede Version mit den wichtigsten Neuerungen für Verwaltung, "
        "Fraktionen und Bürgerportal. Den vollständigen Änderungsverlauf finden Sie im "
        '<a href="https://github.com/mandariOSS/mandari/blob/main/CHANGELOG.md">Changelog auf GitHub</a>.</p>',
        # bis 11.11.2026: Release alle zwei Monate (mandari#1341)
        "<p>Was sich in mandari ändert: jede Version mit den wichtigsten Neuerungen für Verwaltung, "
        "Fraktionen und Bürgerportal. Den vollständigen Änderungsverlauf finden Sie im "
        '<a href="https://github.com/mandariOSS/mandari/blob/main/CHANGELOG.md">Changelog auf GitHub</a>.</p>'
        "<p>Alle zwei Monate erscheint eine neue Version, die Nummern folgen Semantic Versioning. Die "
        "vorherige Version erhält noch sechs Monate lang Sicherheitskorrekturen. Die Regeln stehen in der "
        '<a href="https://docs.mandari.de/entwicklung/release-politik/">Release- und Support-Politik</a>.</p>',
        # bis 26.11.2026: Pflegeversion je Quartal mit sechs Monaten (Sven: „Viel zu lang! Keine LTS!“)
        "<p>Was sich in mandari ändert: jede Version mit den wichtigsten Neuerungen für Verwaltung, "
        "Fraktionen und Bürgerportal. Den vollständigen Änderungsverlauf finden Sie im "
        '<a href="https://github.com/mandariOSS/mandari/blob/main/CHANGELOG.md">Changelog auf GitHub</a>.</p>'
        "<p>Alle zwei Wochen erscheint eine neue Version, die Nummern folgen Semantic Versioning. Die erste "
        "Version jedes Quartals ist eine Pflegeversion und erhält sechs Monate lang Sicherheitskorrekturen; "
        "so können Verwaltungen seltener aktualisieren. Die Regeln stehen in der "
        '<a href="https://docs.mandari.de/entwicklung/release-politik/">Release- und Support-Politik</a>.</p>',
        # bis 06.01.2027: fester Takt von zwei Wochen (mandari#1341)
        "<p>Was sich in mandari ändert: jede Version mit den wichtigsten Neuerungen für Verwaltung, "
        "Fraktionen und Bürgerportal. Den vollständigen Änderungsverlauf finden Sie im "
        '<a href="https://github.com/mandariOSS/mandari/blob/main/CHANGELOG.md">Changelog auf GitHub</a>.</p>'
        "<p>Alle zwei Wochen erscheint eine neue Version, die Nummern folgen Semantic Versioning. Unterstützt "
        "wird immer die jüngste Version, und jede Aktualisierung lässt sich ohne Handarbeit einspielen. Die "
        "Regeln stehen in der "
        '<a href="https://docs.mandari.de/entwicklung/release-politik/">Release- und Support-Politik</a>.</p>',
    },
}


class Command(BaseCommand):
    help = "Erstellt die initiale Seitenstruktur für die Marketing-Website"

    def handle(self, *args, **options):
        from blog.models import BlogIndexPage, ReleaseIndexPage
        from marketing.legal_content import load_legal_content
        from marketing.models import ContactPage, HomePage, LegalPage, MarketingPage

        # Wagtail Root Page holen
        root = Page.objects.filter(depth=1).first()
        if not root:
            self.stderr.write(self.style.ERROR("Keine Wagtail Root Page gefunden. Wurden Migrationen ausgeführt?"))
            return

        # Default "Welcome to your new Wagtail site!" entfernen
        welcome = Page.objects.filter(depth=2, title="Welcome to your new Wagtail site!").first()

        # HomePage erstellen (oder finden)
        home = HomePage.objects.first()
        if not home:
            home = HomePage(
                slug="mandari",
                show_in_menus=True,
                **HOME_PAGE_META,
            )
            root.add_child(instance=home)
            home.save_revision().publish()
            self.stdout.write(self.style.SUCCESS("  Startseite erstellt"))
        else:
            self.stdout.write("  Startseite existiert bereits")

        # Site-Konfiguration: HomePage als Root setzen
        site = Site.objects.filter(is_default_site=True).first()
        if site:
            if site.root_page_id != home.pk:
                site.root_page = home
                site.save()
                self.stdout.write(self.style.SUCCESS("  Site Root → Startseite"))
        else:
            Site.objects.create(
                hostname="localhost",
                root_page=home,
                is_default_site=True,
                site_name="mandari",
            )
            self.stdout.write(self.style.SUCCESS("  Site erstellt"))

        # Welcome-Page entfernen (nach Site-Umstellung)
        if welcome:
            welcome.delete()
            self.stdout.write(self.style.SUCCESS("  Welcome-Page entfernt"))

        # ── Marketing-Seiten ──────────────────────────────────────────────
        # Metadaten liegen modul-weit in MARKETING_PAGE_META (siehe oben),
        # damit `refresh_seeded_page` sie bei Live-Updates wiederverwenden kann.
        marketing_pages = [dict(meta) for meta in MARKETING_PAGE_META]

        # ── Konsolidierung: gemergte Pages aus DB entfernen ────────────────
        # Phase 1 (vorher): loesungen → produkt, team → ueber-uns, danksagungen → open-source
        # Phase 2 (jetzt):  sicherheit → trust, faq → kontakt
        consolidated_slugs = ["loesungen", "team", "danksagungen", "sicherheit", "faq"]
        for slug in consolidated_slugs:
            page = MarketingPage.objects.filter(slug=slug).first()
            if page:
                page.delete()
                self.stdout.write(self.style.WARNING(f"  {slug}/ entfernt (konsolidiert)"))

        # Note: Inhalte kommen aus dem StreamField-Seed (`migrate_pages_to_streamfield`),
        # gerendert über marketing_page.html. Ein custom_template steht nur dort im
        # Seed, wo die Seite feste Abschnitte ergänzt (z. B. company/unternehmen.html);
        # die alten Spezial-Templates (marketing/produkt.html, …) gibt es nicht mehr.
        for page_data in marketing_pages:
            slug = page_data.pop("slug")
            show_in_menus = page_data.pop("show_in_menus", True)
            parent_slug = page_data.pop("parent", None)

            if MarketingPage.objects.filter(slug=slug).exists():
                self.stdout.write(f"  {page_data['title']} existiert bereits")
                continue

            # Optionaler Parent-Slug (z.B. vergleich/mandari-vs-*) — der
            # Parent steht in MARKETING_PAGE_META vor seinen Kindern und
            # existiert an dieser Stelle bereits.
            parent = home
            if parent_slug:
                parent = MarketingPage.objects.filter(slug=parent_slug).first()
                if not parent:
                    self.stderr.write(self.style.ERROR(
                        f"  {slug}/: Parent '{parent_slug}' fehlt — übersprungen"
                    ))
                    continue

            page = MarketingPage(
                slug=slug,
                show_in_menus=show_in_menus,
                **page_data,
            )
            parent.add_child(instance=page)
            page.save_revision().publish()
            self.stdout.write(self.style.SUCCESS(f"  {page_data['title']} erstellt"))

        # ── Kontaktseite ──────────────────────────────────────────────────

        if not ContactPage.objects.exists():
            contact = ContactPage(
                **CONTACT_PAGE_META,
                intro="<p>Wir freuen uns über Ihre Nachricht.</p>",
                thank_you_text="<p>Vielen Dank für Ihre Nachricht! Wir melden uns so schnell wie möglich.</p>",
                show_in_menus=True,
            )
            home.add_child(instance=contact)
            contact.save_revision().publish()
            self.stdout.write(self.style.SUCCESS("  Kontakt erstellt"))
        else:
            self.stdout.write("  Kontakt existiert bereits")

        # ── Rechtliche Seiten ─────────────────────────────────────────────
        # Impressum / Datenschutz / AGB: Inhalte kommen aus .legal-content/
        # (via marketing/legal_content.py) und landen im RichText-Feld `body`.
        # Gerendert wird über das generische marketing/legal_page.html —
        # kein custom_template, kein hardcodierter Rechtstext in Templates.
        legal_content = load_legal_content()

        legal_pages = [
            {
                "title": "Impressum",
                "slug": "impressum",
                "body": legal_content["impressum"],
            },
            {
                "title": "Datenschutz",
                "slug": "datenschutz",
                "body": legal_content["datenschutz"],
            },
            {
                "title": "AGB",
                "slug": "agb",
                "body": legal_content["agb"],
            },
            {
                "title": "Auftragsverarbeitungsvertrag (AVV)",
                "slug": "avv",
                "seo_title": "Auftragsverarbeitungsvertrag (AVV)",
                "search_description": (
                    "Muster-Auftragsverarbeitungsvertrag nach Art. 28 DSGVO für mandari work — "
                    "TOMs, Subunternehmer, Löschung, Kontrollrechte."
                ),
                "body": legal_content["avv"],
            },
            {
                "title": "Kündigung & Widerruf",
                "slug": "kuendigung",
                "seo_title": "Vertrag kündigen",
                "search_description": (
                    "Kündigungsbutton nach § 312k BGB: ordentliche und außerordentliche "
                    "Kündigung sowie Widerruf für mandari work — direkt online kündigen."
                ),
                "body": legal_content["kuendigung"],
            },
            {
                "title": "Quellennachweise",
                "slug": "quellen",
                # Inhalt kommt als StreamField-Blöcke aus
                # `migrate_pages_to_streamfield` (body_stream).
                "body": "<p>Quellennachweise und OParl-Quellenverzeichnis.</p>",
            },
        ]

        # Marker der alten Seed-Platzhalter — nur solche Inhalte werden bei
        # bestehenden Seiten überschrieben. Im Wagtail-Admin gepflegte Texte
        # bleiben unangetastet.
        placeholder_marker = "bitte im Wagtail-Admin vervollständigen"

        for page_data in legal_pages:
            slug = page_data.pop("slug")
            if slug in SEO_DESCRIPTION_DEFAULTS:
                page_data.setdefault("search_description", SEO_DESCRIPTION_DEFAULTS[slug])

            existing = LegalPage.objects.filter(slug=slug).first()
            if existing and not existing.search_description and page_data.get("search_description"):
                existing.search_description = page_data["search_description"]
                existing.save()
                if existing.live:
                    existing.save_revision().publish()
                self.stdout.write(self.style.SUCCESS(f"  {page_data['title']}: Meta-Description ergänzt"))
            if existing:
                new_body = page_data.get("body", "")
                if new_body and (not existing.body or placeholder_marker in existing.body):
                    existing.body = new_body
                    existing.save()
                    existing.save_revision().publish()
                    self.stdout.write(self.style.SUCCESS(f"  {page_data['title']}: Platzhalter durch Inhalt ersetzt"))
                else:
                    self.stdout.write(f"  {page_data['title']} existiert bereits")
                continue

            page = LegalPage(
                slug=slug,
                show_in_menus=False,
                **page_data,
            )
            home.add_child(instance=page)
            page.save_revision().publish()
            self.stdout.write(self.style.SUCCESS(f"  {page_data['title']} erstellt"))

        # ── Blog ──────────────────────────────────────────────────────────

        if not BLOG_ENABLED:
            self.stdout.write("  Blog ruht (BLOG_ENABLED = False) – kein Blog-Index angelegt")
        elif not BlogIndexPage.objects.exists():
            blog = BlogIndexPage(
                title="Blog",
                slug="blog",
                seo_title="Blog",
                search_description="Neuigkeiten, Tutorials und Community-Beiträge rund um mandari.",
                intro="<p>Neuigkeiten und Einblicke aus der Entwicklung von mandari.</p>",
                show_in_menus=True,
            )
            home.add_child(instance=blog)
            blog.save_revision().publish()
            self.stdout.write(self.style.SUCCESS("  Blog erstellt"))
        else:
            self.stdout.write("  Blog existiert bereits")

        # ── Releases ──────────────────────────────────────────────────────

        releases = ReleaseIndexPage.objects.first()
        if not releases:
            releases = ReleaseIndexPage(
                title="Releases",
                slug="releases",
                show_in_menus=True,
                **RELEASE_INDEX_META,
            )
            home.add_child(instance=releases)
            releases.save_revision().publish()
            self.stdout.write(self.style.SUCCESS("  Releases erstellt"))
        else:
            changed = [
                field for field, value in RELEASE_INDEX_META.items()
                if getattr(releases, field) in RELEASE_INDEX_LEGACY[field] and getattr(releases, field) != value
            ]
            for field in changed:
                setattr(releases, field, RELEASE_INDEX_META[field])
            if changed:
                releases.save()
                if releases.live:
                    releases.save_revision().publish()
                self.stdout.write(self.style.SUCCESS(f"  Releases: {', '.join(changed)} aktualisiert"))
            else:
                self.stdout.write("  Releases existiert bereits")

        # ── Release-Einträge (aus get_release_definitions) ────────────────
        # Idempotent: nur fehlende ReleasePages werden angelegt. Updates an
        # bestehenden Releases via `refresh_seeded_page <slug> --force`.
        self._seed_releases()

        # ── Reparatur: verwaiste custom_template-Verweise entfernen ──────
        # Ältere Seed-Versionen setzten custom_template auf Spezial-Templates
        # (z.B. marketing/impressum.html), die in diesem Repo nicht existieren.
        # Solche Seiten würden beim Rendern mit TemplateDoesNotExist crashen —
        # deshalb wird der Verweis idempotent entfernt, wenn das Template
        # nicht auflösbar ist. Danach greifen die Standard-Templates
        # (marketing_page.html / legal_page.html / legal_streamfield_page.html).
        for model in (MarketingPage, LegalPage):
            for page in model.objects.exclude(custom_template=""):
                try:
                    load_template(page.custom_template)
                except TemplateDoesNotExist:
                    self.stdout.write(self.style.WARNING(
                        f"  {page.slug}/: custom_template '{page.custom_template}' fehlt → entfernt"
                    ))
                    page.custom_template = ""
                    page.save()
                    page.save_revision().publish()

        # ── Zusammenfassung ───────────────────────────────────────────────

        total = Page.objects.descendant_of(home).live().count()
        self.stdout.write("")
        self.stdout.write(self.style.SUCCESS(f"Seitenstruktur fertig: {total} Seiten unter /{home.slug}/"))

    def _seed_releases(self):
        """Legt fehlende ReleasePages aus get_release_definitions an (idempotent)."""
        from datetime import date

        from wagtail.blocks import StreamValue

        from blog.models import ReleaseIndexPage, ReleasePage
        from marketing.blocks import MarketingStreamBlock
        from marketing.management.commands.migrate_pages_to_streamfield import (
            get_release_definitions,
        )

        index = ReleaseIndexPage.objects.first()
        if not index:
            return

        stream_block = MarketingStreamBlock()
        for slug, definition in get_release_definitions().items():
            if ReleasePage.objects.filter(slug=slug).exists():
                self.stdout.write(f"  Release {slug} existiert bereits")
                continue

            meta = dict(definition["meta"])
            release_date = date.fromisoformat(meta.pop("release_date"))
            page = ReleasePage(
                slug=slug,
                release_date=release_date,
                show_in_menus=False,
                body=StreamValue(stream_block, definition["blocks"], is_lazy=False),
                **meta,
            )
            index.add_child(instance=page)
            page.save_revision().publish()
            self.stdout.write(self.style.SUCCESS(f"  Release {meta['title']} erstellt"))
