import re
from datetime import datetime, timezone

import feedparser
from django.conf import settings
from django.utils import timezone as dj_tz

from news.models import Article
from . import ai


def _clean(html: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html or "")).strip()


def _image(e) -> str:
    """Best image URL from an RSS entry (media:content / media:thumbnail / enclosure)."""
    media = list(e.get("media_content", [])) + list(e.get("media_thumbnail", []))
    media = [m for m in media if m.get("url")]
    if media:
        def width(m):
            try:
                return int(m.get("width", 0))
            except (TypeError, ValueError):
                return 0
        url = max(media, key=width)["url"]
        return url.replace("/standard/240/", "/standard/800/")  # BBC: request larger rendition
    for link in e.get("links", []):
        if link.get("rel") == "enclosure" and str(link.get("type", "")).startswith("image"):
            return link.get("href", "")
    return ""


def fetch_feeds() -> int:
    """Pull RSS feeds into the database. Returns number of new articles."""
    created = 0
    for feed_url in settings.NEWS_FEEDS:
        feed = feedparser.parse(feed_url)
        for e in feed.entries:
            link = e.get("link")
            if not link:
                continue
            published = None
            if e.get("published_parsed"):
                published = datetime(*e.published_parsed[:6], tzinfo=timezone.utc)
            image = _image(e)[:1000]
            obj, was_created = Article.objects.get_or_create(
                url=link[:1000],
                defaults={
                    "title": e.get("title", "")[:500],
                    "content": _clean(e.get("summary", "")),
                    "source": feed.feed.get("title", "")[:200],
                    "image_url": image,
                    "published_at": published,
                },
            )
            if not was_created and image and not obj.image_url:
                obj.image_url = image
                obj.save(update_fields=["image_url"])
            created += was_created
    return created


def analyze_pending(limit: int = 20) -> int:
    """Run AI analysis on articles that have not been processed yet."""
    done = 0
    for a in Article.objects.filter(ai_processed_at__isnull=True)[:limit]:
        result = ai.analyze_article(a.title, a.content)
        a.ai_summary = result["summary"]
        a.ai_category = result["category"]
        a.ai_sentiment = result["sentiment"]
        a.ai_topics = result["topics"]
        a.ai_processed_at = dj_tz.now()
        a.save()
        done += 1
    return done
