from django.contrib import admin

from .models import Article


@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    list_display = ("title", "source", "ai_category", "ai_sentiment", "published_at")
    list_filter = ("ai_category", "ai_sentiment", "source")
    search_fields = ("title", "content", "ai_summary")
