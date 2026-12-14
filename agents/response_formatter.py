"""Turn MCP result records into concise, source-aware chat text."""

from __future__ import annotations

from datetime import datetime


def format_weather(data: dict) -> str:
    location = data.get("location", "the requested location")
    if data.get("kind") == "forecast":
        day = data.get("date", "the requested day")
        return (
            f"**{location} · {day}**\n\n"
            f"{data.get('description', 'Forecast unavailable')}. "
            f"Temperature: {data.get('temperature_min_c', '—')}–{data.get('temperature_max_c', '—')} °C. "
            f"Precipitation chance: {data.get('precipitation_probability_max', '—')}%. "
            "Source: [Open-Meteo](https://open-meteo.com/)."
        )
    return (
        f"**{location} · current conditions**\n\n"
        f"{data.get('description', 'Conditions unavailable')}. "
        f"Temperature: {data.get('temperature_c', '—')} °C "
        f"(feels like {data.get('apparent_temperature_c', '—')} °C), "
        f"humidity {data.get('relative_humidity_percent', '—')}%, "
        f"wind {data.get('wind_speed_kmh', '—')} km/h. "
        "Source: [Open-Meteo](https://open-meteo.com/)."
    )


def format_news(articles: list[dict], topic: str | None = None) -> str:
    heading = f"Latest news about **{topic}**" if topic else "Latest headlines"
    if not articles:
        return f"{heading}\n\nNo matching articles were returned by the RSS feed."
    lines = [heading]
    for article in articles:
        title = article.get("title", "Untitled article")
        url = article.get("url", "")
        source = article.get("source", "Google News RSS")
        published = article.get("published", "")
        detail = " · ".join(part for part in (source, published) if part)
        lines.append(f"- [{title}]({url})" + (f" — {detail}" if detail else ""))
        summary = article.get("summary")
        if summary:
            lines.append(f"  {summary}")
    lines.append("\nSource: [Google News RSS](https://news.google.com/).")
    return "\n".join(lines)


def format_error(service: str, error: Exception | str) -> str:
    message = str(error).strip()
    return f"{service} is temporarily unavailable: {message or 'please try again shortly.'}"
