"""Route user turns to the weather and news MCP tools."""

from __future__ import annotations

import asyncio

from agents.intent_parser import parse_query
from agents.response_formatter import format_error, format_news, format_weather
from mcp_client import call_tool


def _clarification(parsed) -> str:
    if parsed.intent in {"weather", "both"} and not parsed.location:
        return "Which city or location should I use for the weather?"
    return "Should I look up the weather, the latest news, or both? You can include a city or news topic."


async def handle_query(query: str, context: dict | None = None) -> dict:
    parsed = parse_query(query, context)
    if parsed.intent == "clarify" or (parsed.intent in {"weather", "both"} and not parsed.location):
        clarification_context = {
            **(context or {}),
            "intent": parsed.intent,
            "location": parsed.location or (context or {}).get("location"),
            "topic": parsed.topic if parsed.topic is not None else (context or {}).get("topic"),
            "awaiting_location": parsed.intent in {"weather", "both"} and not parsed.location,
            "awaiting_topic": parsed.intent == "news" and parsed.topic is None,
        }
        return {
            "intent": parsed.intent,
            "assistant_text": _clarification(parsed),
            "context": clarification_context,
        }

    jobs: dict[str, asyncio.Task] = {}
    if parsed.intent in {"weather", "both"}:
        tool = "get_weather_forecast" if parsed.timeframe == "tomorrow" else "get_current_weather"
        jobs["weather"] = asyncio.create_task(
            call_tool("weather", tool, {"location": parsed.location})
        )
    if parsed.intent in {"news", "both"}:
        tool = "search_news" if parsed.topic else "get_top_headlines"
        args = {"query": parsed.topic} if parsed.topic else {}
        jobs["news"] = asyncio.create_task(call_tool("news", tool, args))

    results = await asyncio.gather(*jobs.values(), return_exceptions=True)
    outputs = dict(zip(jobs.keys(), results))
    sections: list[str] = []
    weather_data = None
    news_data = None

    if "weather" in outputs:
        result = outputs["weather"]
        if isinstance(result, Exception):
            sections.append(format_error("Weather service", result))
        else:
            weather_data = result
            sections.append(format_weather(result))
    if "news" in outputs:
        result = outputs["news"]
        if isinstance(result, Exception):
            sections.append(format_error("News service", result))
        else:
            news_data = result
            sections.append(format_news(result.get("articles", []), parsed.topic or None))

    next_context = {
        "intent": parsed.intent,
        "location": parsed.location or (context or {}).get("location"),
        "topic": parsed.topic if parsed.topic is not None else (context or {}).get("topic"),
        "awaiting_location": False,
        "awaiting_topic": False,
    }
    return {
        "intent": parsed.intent,
        "weather": weather_data,
        "news": news_data,
        "assistant_text": "\n\n---\n\n".join(sections),
        "context": next_context,
    }
