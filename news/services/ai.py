"""AI features powered by the Claude API: article analysis and 'ask the news' Q&A."""
import json
import re

from django.conf import settings

CATEGORIES = ["politics", "business", "technology", "science", "health", "sports", "entertainment", "world", "other"]


class AIUnavailable(Exception):
    pass


def _client():
    if not settings.ANTHROPIC_API_KEY:
        raise AIUnavailable("ANTHROPIC_API_KEY is not set.")
    import anthropic

    return anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)


def _ask(system: str, prompt: str, max_tokens: int = 600) -> str:
    msg = _client().messages.create(
        model=settings.AI_MODEL,
        max_tokens=max_tokens,
        system=system,
        messages=[{"role": "user", "content": prompt}],
    )
    return "".join(b.text for b in msg.content if b.type == "text").strip()


def analyze_article(title: str, content: str) -> dict:
    """Return summary, category, sentiment and topics for an article."""
    system = (
        "You are a news analyst. Reply with ONLY a JSON object with keys: "
        '"summary" (2 sentences max), '
        f'"category" (one of {CATEGORIES}), '
        '"sentiment" (positive, neutral or negative), '
        '"topics" (list of up to 5 short lowercase keywords).'
    )
    raw = _ask(system, f"Title: {title}\n\nText: {content[:4000]}")
    match = re.search(r"\{.*\}", raw, re.S)
    data = json.loads(match.group(0)) if match else {}
    category = str(data.get("category", "other")).lower()
    sentiment = str(data.get("sentiment", "neutral")).lower()
    return {
        "summary": str(data.get("summary", ""))[:1000],
        "category": category if category in CATEGORIES else "other",
        "sentiment": sentiment if sentiment in ("positive", "neutral", "negative") else "neutral",
        "topics": [str(t)[:40] for t in data.get("topics", [])][:5],
    }


def answer_question(question: str, articles) -> str:
    """Answer a question using only the supplied articles as context."""
    context = "\n\n".join(
        f"[{i}] {a.title} ({a.source})\n{a.ai_summary or a.content[:600]}" for i, a in enumerate(articles, 1)
    )
    system = (
        "You answer questions about the news using ONLY the numbered articles provided. "
        "Cite sources like [1]. If the articles do not contain the answer, say so."
    )
    return _ask(system, f"Articles:\n{context}\n\nQuestion: {question}", max_tokens=800)
