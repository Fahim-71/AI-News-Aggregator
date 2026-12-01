from django.conf import settings
from django.contrib import messages
from django.http import HttpResponse
from django.db.models import Q
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from .models import Article
from .services import ai, ingest


def spa(request):
    """Serve the built React app."""
    index = settings.FRONTEND_DIST / "index.html"
    if not index.exists():
        return HttpResponse("Frontend not built. Run: cd frontend && npm install && npm run build", status=503)
    return HttpResponse(index.read_text(encoding="utf-8"))


def article_list(request):
    qs = Article.objects.all()
    category = request.GET.get("category", "")
    sentiment = request.GET.get("sentiment", "")
    q = request.GET.get("q", "")
    if category:
        qs = qs.filter(ai_category=category)
    if sentiment:
        qs = qs.filter(ai_sentiment=sentiment)
    if q:
        qs = qs.filter(Q(title__icontains=q) | Q(ai_summary__icontains=q) | Q(content__icontains=q))
    return render(request, "news/home.html", {
        "articles": qs[:60],
        "categories": ai.CATEGORIES,
        "category": category,
        "sentiment": sentiment,
        "q": q,
    })


@require_POST
def refresh(request):
    new = ingest.fetch_feeds()
    messages.success(request, f"Fetched {new} new articles.")
    try:
        done = ingest.analyze_pending()
        messages.success(request, f"AI analyzed {done} articles.")
    except ai.AIUnavailable as exc:
        messages.warning(request, f"AI skipped: {exc}")
    except Exception as exc:  # network / API errors shouldn't break the page
        messages.error(request, f"AI error: {exc}")
    return redirect("article_list")


def ask(request):
    answer = error = None
    question = request.POST.get("question", "").strip() if request.method == "POST" else ""
    if question:
        # Retrieve candidate articles with a simple keyword match, then let the LLM answer.
        words = [w for w in question.lower().split() if len(w) > 3]
        cond = Q()
        for w in words:
            cond |= Q(title__icontains=w) | Q(ai_summary__icontains=w) | Q(content__icontains=w)
        articles = list(Article.objects.filter(cond)[:8]) if words else []
        if not articles:
            articles = list(Article.objects.all()[:8])
        try:
            answer = ai.answer_question(question, articles)
        except ai.AIUnavailable as exc:
            error = str(exc)
        except Exception as exc:
            error = f"AI error: {exc}"
    return render(request, "news/ask.html", {"question": question, "answer": answer, "error": error})
