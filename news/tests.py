from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from .models import Article, Bookmark
from .services import ai, ingest


def make_article(**kw):
    defaults = {"title": "Chip makers rally", "url": "https://example.com/a1", "source": "Test", "content": "Shares rose."}
    defaults.update(kw)
    return Article.objects.create(**defaults)


class AIServiceTests(TestCase):
    @override_settings(ANTHROPIC_API_KEY="")
    def test_unavailable_without_key(self):
        with self.assertRaises(ai.AIUnavailable):
            ai.analyze_article("t", "c")

    @patch("news.services.ai._ask")
    def test_analyze_parses_and_sanitizes(self, ask):
        ask.return_value = 'Sure! {"summary": "S", "category": "TECHNOLOGY", "sentiment": "weird", "topics": ["a","b"]}'
        r = ai.analyze_article("t", "c")
        self.assertEqual(r["category"], "technology")
        self.assertEqual(r["sentiment"], "neutral")  # invalid value falls back
        self.assertEqual(r["topics"], ["a", "b"])

    @patch("news.services.ai._ask", return_value="no json here")
    def test_analyze_handles_garbage(self, _):
        r = ai.analyze_article("t", "c")
        self.assertEqual(r["category"], "other")


class IngestTests(TestCase):
    def test_image_extraction_prefers_largest(self):
        e = {"media_thumbnail": [{"url": "https://i/a.jpg", "width": "100"}, {"url": "https://i/b.jpg", "width": "700"}]}
        self.assertEqual(ingest._image(e), "https://i/b.jpg")

    def test_image_empty(self):
        self.assertEqual(ingest._image({}), "")

    @patch("news.services.ai._ask")
    def test_analyze_pending_marks_processed(self, ask):
        ask.return_value = '{"summary": "S", "category": "world", "sentiment": "positive", "topics": []}'
        a = make_article()
        self.assertEqual(ingest.analyze_pending(), 1)
        a.refresh_from_db()
        self.assertEqual(a.ai_category, "world")
        self.assertIsNotNone(a.ai_processed_at)


class APITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.article = make_article()

    def test_articles_list_and_filters(self):
        make_article(url="https://example.com/a2", title="Other", ai_category="sports")
        r = self.client.get("/api/articles/")
        self.assertEqual(r.json()["count"], 2)
        r = self.client.get("/api/articles/", {"category": "sports"})
        self.assertEqual(r.json()["count"], 1)
        r = self.client.get("/api/articles/", {"q": "chip"})
        self.assertEqual(r.json()["count"], 1)

    def test_register_login_logout(self):
        r = self.client.post("/api/auth/register/", {"username": "ann", "password": "S3cure-pass-99"}, format="json")
        self.assertEqual(r.status_code, 201)
        self.assertEqual(self.client.get("/api/me/").json()["user"]["username"], "ann")
        self.client.post("/api/auth/logout/")
        self.assertIsNone(self.client.get("/api/me/").json()["user"])
        r = self.client.post("/api/auth/login/", {"username": "ann", "password": "bad"}, format="json")
        self.assertEqual(r.status_code, 400)
        r = self.client.post("/api/auth/login/", {"username": "ann", "password": "S3cure-pass-99"}, format="json")
        self.assertEqual(r.status_code, 200)

    def test_register_rejects_weak_and_duplicate(self):
        self.assertEqual(self.client.post("/api/auth/register/", {"username": "x", "password": "1"}, format="json").status_code, 400)
        User.objects.create_user("bob", password="S3cure-pass-99")
        self.assertEqual(self.client.post("/api/auth/register/", {"username": "BOB", "password": "S3cure-pass-99"}, format="json").status_code, 400)

    def test_bookmark_requires_login_and_toggles(self):
        url = f"/api/articles/{self.article.id}/bookmark/"
        self.assertIn(self.client.post(url).status_code, (401, 403))
        user = User.objects.create_user("cy", password="S3cure-pass-99")
        self.client.force_authenticate(user)
        self.assertTrue(self.client.post(url).json()["bookmarked"])
        self.assertEqual(Bookmark.objects.count(), 1)
        self.assertEqual(self.client.get("/api/articles/", {"bookmarked": "1"}).json()["count"], 1)
        self.assertFalse(self.client.post(url).json()["bookmarked"])
        self.assertEqual(Bookmark.objects.count(), 0)

    def test_bookmarks_are_per_user(self):
        u1 = User.objects.create_user("u1", password="S3cure-pass-99")
        u2 = User.objects.create_user("u2", password="S3cure-pass-99")
        Bookmark.objects.create(user=u1, article=self.article)
        self.client.force_authenticate(u2)
        self.assertEqual(self.client.get("/api/articles/", {"bookmarked": "1"}).json()["count"], 0)

    @override_settings(ANTHROPIC_API_KEY="")
    def test_ask_without_key_is_503(self):
        r = self.client.post("/api/ask/", {"question": "What happened with chips?"}, format="json")
        self.assertEqual(r.status_code, 503)

    @patch("news.services.ai._ask", return_value="Chips rose [1].")
    def test_ask_returns_answer_and_sources(self, _):
        with override_settings(ANTHROPIC_API_KEY="test"):
            r = self.client.post("/api/ask/", {"question": "How are chip makers doing?"}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertIn("Chips rose", r.json()["answer"])
        self.assertEqual(r.json()["sources"][0]["id"], self.article.id)

    def test_ask_requires_question(self):
        self.assertEqual(self.client.post("/api/ask/", {}, format="json").status_code, 400)

    def test_refresh_requires_login(self):
        self.assertIn(self.client.post("/api/refresh/").status_code, (401, 403))


class PageTests(TestCase):
    def test_home_and_ask_pages(self):
        make_article()
        self.assertEqual(self.client.get("/").status_code, 200)
        self.assertEqual(self.client.get("/ask/").status_code, 200)
