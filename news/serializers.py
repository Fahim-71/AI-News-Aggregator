from rest_framework import serializers

from .models import Article


class ArticleSerializer(serializers.ModelSerializer):
    bookmarked = serializers.SerializerMethodField()

    class Meta:
        model = Article
        fields = ["id", "title", "url", "source", "image_url", "content", "published_at",
                  "ai_summary", "ai_category", "ai_sentiment", "ai_topics", "bookmarked"]

    def get_bookmarked(self, obj):
        return obj.id in self.context.get("bookmarked_ids", set())
