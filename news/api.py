from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db.models import Q
from django.middleware.csrf import get_token
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from .models import Article, Bookmark
from .serializers import ArticleSerializer
from .services import ai, ingest


def _user(u):
    return {"username": u.username} if u.is_authenticated else None


@api_view(["GET"])
@permission_classes([AllowAny])
def me(request):
    """Current user + CSRF token (also sets the csrftoken cookie for the SPA)."""
    return Response({"user": _user(request.user), "csrf": get_token(request), "categories": ai.CATEGORIES})


@api_view(["POST"])
@permission_classes([AllowAny])
def register(request):
    username = str(request.data.get("username", "")).strip()
    password = str(request.data.get("password", ""))
    if not username or not password:
        return Response({"error": "Username and password are required."}, status=400)
    if User.objects.filter(username__iexact=username).exists():
        return Response({"error": "That username is taken."}, status=400)
    try:
        validate_password(password)
    except ValidationError as exc:
        return Response({"error": " ".join(exc.messages)}, status=400)
    user = User.objects.create_user(username=username, password=password)
    login(request, user)
    return Response({"user": _user(user)}, status=201)


@api_view(["POST"])
@permission_classes([AllowAny])
def login_view(request):
    user = authenticate(request, username=request.data.get("username", ""), password=request.data.get("password", ""))
    if not user:
        return Response({"error": "Invalid username or password."}, status=400)
    login(request, user)
    return Response({"user": _user(user)})


@api_view(["POST"])
@permission_classes([AllowAny])
def logout_view(request):
    logout(request)
    return Response({"user": None})


def _bookmarked_ids(request):
    if request.user.is_authenticated:
        return set(Bookmark.objects.filter(user=request.user).values_list("article_id", flat=True))
    return set()


@api_view(["GET"])
@permission_classes([AllowAny])
def articles(request):
    qs = Article.objects.all()
    p = request.query_params
    if p.get("category"):
        qs = qs.filter(ai_category=p["category"])
    if p.get("sentiment"):
        qs = qs.filter(ai_sentiment=p["sentiment"])
    if p.get("q"):
        qs = qs.filter(Q(title__icontains=p["q"]) | Q(ai_summary__icontains=p["q"]) | Q(content__icontains=p["q"]))
    if p.get("bookmarked") == "1":
        if not request.user.is_authenticated:
            return Response({"error": "Login required."}, status=401)
        qs = qs.filter(bookmarks__user=request.user)
    try:
        limit = min(int(p.get("limit", 60)), 200)
        offset = max(int(p.get("offset", 0)), 0)
    except ValueError:
        limit, offset = 60, 0
    total = qs.count()
    ctx = {"bookmarked_ids": _bookmarked_ids(request)}
    data = ArticleSerializer(qs[offset:offset + limit], many=True, context=ctx).data
    return Response({"count": total, "results": data})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def toggle_bookmark(request, pk):
    try:
        article = Article.objects.get(pk=pk)
    except Article.DoesNotExist:
        return Response({"error": "Not found."}, status=404)
    obj, created = Bookmark.objects.get_or_create(user=request.user, article=article)
    if not created:
        obj.delete()
    return Response({"bookmarked": created})


@api_view(["POST"])
@permission_classes([AllowAny])
def ask(request):
    question = str(request.data.get("question", "")).strip()
    if not question:
        return Response({"error": "Question is required."}, status=400)
    words = [w for w in question.lower().split() if len(w) > 3]
    cond = Q()
    for w in words:
        cond |= Q(title__icontains=w) | Q(ai_summary__icontains=w) | Q(content__icontains=w)
    found = list(Article.objects.filter(cond)[:8]) if words else []
    found = found or list(Article.objects.all()[:8])
    try:
        answer = ai.answer_question(question, found)
    except ai.AIUnavailable as exc:
        return Response({"error": str(exc)}, status=503)
    except Exception as exc:
        return Response({"error": f"AI error: {exc}"}, status=502)
    return Response({"answer": answer, "sources": [{"id": a.id, "title": a.title, "url": a.url} for a in found]})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def refresh(request):
    new = ingest.fetch_feeds()
    result = {"new": new, "analyzed": 0, "warning": None}
    try:
        result["analyzed"] = ingest.analyze_pending()
    except ai.AIUnavailable as exc:
        result["warning"] = f"AI skipped: {exc}"
    except Exception as exc:
        result["warning"] = f"AI error: {exc}"
    return Response(result)
