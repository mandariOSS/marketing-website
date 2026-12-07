"""
Feeds der Website:

* ``BlogFeed`` – RSS-Feed für den mandari Blog (ruht, keine Beiträge; ``/blog/feed/`` leitet auf den Release-Feed).
* ``ReleaseFeed`` – Atom-Feed der Releases unter ``/releases/feed.xml``: jede Version von mandari mit Datum, Titel,
  Kurzbeschreibung und Link auf ihre Release-Seite. Feed-Leser, Suchmaschinen und KI-Suchen erfahren so von neuen
  Versionen, ohne die Übersicht abzurufen. Die Release-Seiten verweisen im Kopf darauf (``<link rel="alternate">``).
"""

from datetime import datetime, time, timezone

from django.contrib.syndication.views import Feed
from django.utils.feedgenerator import Atom1Feed
from django.utils.html import strip_tags

from marketing import seo

from .models import BlogPostPage, ReleasePage, releases_chronologisch


class BlogFeed(Feed):
    title = "mandari Blog"
    link = "/blog/"
    description = (
        "Neuigkeiten, Tutorials und Updates rund um mandari – die Open-Source-Plattform für kommunalpolitische "
        "Transparenz."
    )

    def items(self):
        return BlogPostPage.objects.live().order_by("-date")[:20]

    def item_title(self, item):
        return item.title

    def item_description(self, item):
        if item.excerpt:
            return item.excerpt
        # Fallback: Ersten Text aus StreamField extrahieren
        for block in item.body:
            text = strip_tags(str(block.value))
            if text.strip():
                return text[:300]
        return ""

    def item_link(self, item):
        return item.url

    def item_pubdate(self, item):
        # Feed erwartet datetime, date reicht aber für RSS 2.0
        from datetime import datetime, time

        from django.utils.timezone import make_aware

        return make_aware(datetime.combine(item.date, time.min))

    def item_categories(self, item):
        return [item.get_category_display()]


class ReleaseFeed(Feed):
    feed_type = Atom1Feed
    title = "mandari – Releases"
    subtitle = "Neue Versionen von mandari mit den wichtigsten Änderungen."
    description = subtitle
    language = "de"

    def link(self):
        return seo.absolute_url("/releases/")

    def feed_url(self):
        return seo.absolute_url("/releases/feed.xml")

    def author_name(self):
        return seo.BRAND

    def items(self):
        return list(reversed(releases_chronologisch(ReleasePage.objects.live().public())))[:50]

    def item_title(self, item: ReleasePage):
        return item.seo_title or item.title

    def item_description(self, item: ReleasePage):
        return item.search_description or f"mandari {item.version}"

    def item_link(self, item: ReleasePage):
        return seo.absolute_url(item.get_url() or "/releases/")

    def item_pubdate(self, item: ReleasePage):
        return datetime.combine(item.release_date, time(9, 0), tzinfo=timezone.utc)

    def item_updateddate(self, item: ReleasePage):
        return item.last_published_at or self.item_pubdate(item)

    def item_categories(self, item: ReleasePage):
        return [item.get_release_type_display()]
