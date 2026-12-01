from django.core.management.base import BaseCommand

from news.services import ai, ingest


class Command(BaseCommand):
    help = "Fetch the latest news from RSS feeds and run AI analysis on new articles."

    def handle(self, *args, **opts):
        new = ingest.fetch_feeds()
        self.stdout.write(f"Fetched {new} new articles.")
        try:
            done = ingest.analyze_pending(limit=50)
            self.stdout.write(f"AI analyzed {done} articles.")
        except ai.AIUnavailable as exc:
            self.stdout.write(f"AI skipped: {exc}")
        except Exception as exc:
            self.stderr.write(f"AI error: {exc}")
