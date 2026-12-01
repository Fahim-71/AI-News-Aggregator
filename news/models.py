from django.db import models


class Article(models.Model):
    class Sentiment(models.TextChoices):
        POSITIVE = "positive", "Positive"
        NEUTRAL = "neutral", "Neutral"
        NEGATIVE = "negative", "Negative"

    title = models.CharField(max_length=500)
    url = models.URLField(max_length=1000, unique=True)
    source = models.CharField(max_length=200, blank=True)
    image_url = models.URLField(max_length=1000, blank=True)
    content = models.TextField(blank=True)
    published_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    # AI-generated fields
    ai_summary = models.TextField(blank=True)
    ai_category = models.CharField(max_length=50, blank=True, db_index=True)
    ai_sentiment = models.CharField(max_length=10, choices=Sentiment.choices, blank=True, db_index=True)
    ai_topics = models.JSONField(default=list, blank=True)  # stored as jsonb in PostgreSQL
    ai_processed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-published_at", "-created_at"]

    def __str__(self):
        return self.title


class Bookmark(models.Model):
    user = models.ForeignKey("auth.User", on_delete=models.CASCADE, related_name="bookmarks")
    article = models.ForeignKey(Article, on_delete=models.CASCADE, related_name="bookmarks")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("user", "article")
        ordering = ["-created_at"]
