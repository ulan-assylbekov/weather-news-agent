"""Small rule-based intent parser for English and Russian questions."""

from __future__ import annotations

import re
from dataclasses import dataclass


WEATHER_TERMS = (
    "weather", "forecast", "temperature", "rain", "raining", "snow",
    "погод", "температур", "дожд", "снег", "ветер",
)
NEWS_TERMS = (
    "news", "headline", "headlines", "latest", "новост", "заголов",
)
TOMORROW_TERMS = ("tomorrow", "завтра")
CURRENT_TERMS = ("now", "currently", "today", "сейчас", "сегодня")

_LOCATION_PATTERNS = (
    re.compile(r"\b(?:in|at|for)\s+(.+)$", re.IGNORECASE),
    re.compile(r"\b(?:в|для)\s+(.+)$", re.IGNORECASE),
)
_TOPIC_PATTERNS = (
    re.compile(r"\b(?:about|on)\s+(.+)$", re.IGNORECASE),
    re.compile(r"\b(?:про|о|об|на тему)\s+(.+)$", re.IGNORECASE),
)
_TRAILING_TIME = re.compile(
    r"\s+(?:today|tomorrow|tonight|now|currently|сегодня|завтра|сейчас|вечером)\b.*$",
    re.IGNORECASE,
)


@dataclass
class ParsedQuery:
    intent: str
    location: str | None = None
    topic: str | None = None
    timeframe: str = "current"


def _has_term(text: str, terms: tuple[str, ...]) -> bool:
    normalized = text.casefold()
    return any(term in normalized for term in terms)


def _clean_capture(value: str) -> str:
    value = re.sub(r"[?!.,;:]+$", "", value).strip()
    value = _TRAILING_TIME.sub("", value).strip(" ,.?;:")
    return value


def _capture(text: str, patterns: tuple[re.Pattern[str], ...]) -> str | None:
    for pattern in patterns:
        match = pattern.search(text)
        if match:
            result = _clean_capture(match.group(1))
            # Drop the second service clause from combined questions while
            # keeping multi-word place names and topics intact.
            result = re.split(
                r"\s+(?:and|и)\s+(?=(?:(?:the\s+)?(?:latest|top)\s+)?(?:weather|news|headlines?|погод|новост|заголов))",
                result,
                maxsplit=1,
                flags=re.IGNORECASE,
            )[0].strip()
            if result:
                return result
    return None


def parse_query(text: str, context: dict | None = None) -> ParsedQuery:
    """Infer intent and simple parameters, using recent context for follow-ups."""
    context = context or {}
    asks_weather = _has_term(text, WEATHER_TERMS)
    asks_news = _has_term(text, NEWS_TERMS)

    if asks_weather and asks_news:
        intent = "both"
    elif asks_weather:
        intent = "weather"
    elif asks_news:
        intent = "news"
    elif _has_term(text, TOMORROW_TERMS + CURRENT_TERMS) and context.get("intent") in {"weather", "both"}:
        intent = "weather"
    elif context.get("intent") in {"weather", "news", "both"} and len(text.split()) <= 8:
        intent = context["intent"]
    else:
        intent = "clarify"

    timeframe = "tomorrow" if _has_term(text, TOMORROW_TERMS) else "current"
    location = _capture(text, _LOCATION_PATTERNS)
    topic = _capture(text, _TOPIC_PATTERNS)

    if intent in {"weather", "both"} and not location:
        location = context.get("location")
        if not location and context.get("awaiting_location"):
            location = _clean_capture(text)
    if intent in {"news", "both"} and not topic:
        generic_headline_request = _has_term(
            text, ("latest", "headlines", "headline", "top stories", "latest news", "заголов", "главные новости")
        )
        if context.get("awaiting_topic"):
            topic = _clean_capture(text)
        elif generic_headline_request:
            topic = ""
        elif not asks_news:
            topic = context.get("topic")
        else:
            topic = ""

    return ParsedQuery(intent=intent, location=location, topic=topic, timeframe=timeframe)
