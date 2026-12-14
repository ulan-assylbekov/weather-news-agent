"""Public Google News RSS tools exposed over the MCP stdio transport."""

from __future__ import annotations

import json
import re
import time
import xml.etree.ElementTree as ET
from html import unescape
from urllib.error import HTTPError, URLError
from urllib.parse import quote_plus
from urllib.request import Request, urlopen

from mcp.server.fastmcp import FastMCP


mcp = FastMCP("google-news-rss")
BASE = "https://news.google.com/rss"
DEFAULT_REGION = "KZ"
DEFAULT_LANGUAGE = "ru"


def _plain_text(value: str) -> str:
    value = unescape(value or "")
    value = re.sub(r"<[^>]+>", " ", value)
    return re.sub(r"\s+", " ", value).strip()


def _fetch_feed(url: str, limit: int) -> list[dict]:
    request = Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; EPAMWeatherNewsAgent/1.0)"})
    last_error = None
    root = None
    for attempt in range(3):
        try:
            with urlopen(request, timeout=12) as response:
                root = ET.fromstring(response.read())
            last_error = None
            break
        except HTTPError as exc:
            last_error = exc
            if exc.code != 429 or attempt == 2:
                break
            retry_after = exc.headers.get("Retry-After", "")
            delay = int(retry_after) if retry_after.isdigit() else attempt + 1
            time.sleep(min(delay, 3))
        except (URLError, TimeoutError, ET.ParseError) as exc:
            last_error = exc
            if attempt == 2:
                break
            time.sleep(attempt + 1)
    if root is None:
        raise RuntimeError(f"Google News RSS could not be reached: {last_error}") from last_error

    articles = []
    for item in root.findall(".//item")[: max(1, min(limit, 10))]:
        source_node = item.find("source")
        articles.append({
            "title": _plain_text(item.findtext("title", "")),
            "summary": _plain_text(item.findtext("description", ""))[:360],
            "source": _plain_text(source_node.text if source_node is not None else "") or "Google News",
            "published": _plain_text(item.findtext("pubDate", "")),
            "url": _plain_text(item.findtext("link", "")),
        })
    return articles


def _region_parts(region: str, language: str) -> str:
    region = (region or DEFAULT_REGION).strip().upper()
    language = (language or DEFAULT_LANGUAGE).strip().lower()
    return f"hl={quote_plus(language)}&gl={quote_plus(region)}&ceid={quote_plus(region + ':' + language)}"


@mcp.tool()
async def get_top_headlines(region: str = DEFAULT_REGION, language: str = DEFAULT_LANGUAGE, limit: int = 5) -> str:
    """Get current top headlines from a public Google News RSS feed."""
    query = _region_parts(region, language)
    articles = _fetch_feed(f"{BASE}?{query}", limit)
    return json.dumps({"query": "top headlines", "articles": articles}, ensure_ascii=False)


@mcp.tool()
async def search_news(query: str, region: str = DEFAULT_REGION, language: str = DEFAULT_LANGUAGE, limit: int = 5) -> str:
    """Search recent news stories for a topic using Google News RSS."""
    if not query.strip():
        raise ValueError("A news topic is required for search.")
    params = _region_parts(region, language)
    url = f"{BASE}/search?q={quote_plus(query.strip())}&{params}"
    articles = _fetch_feed(url, limit)
    return json.dumps({"query": query, "articles": articles}, ensure_ascii=False)


if __name__ == "__main__":
    mcp.run(transport="stdio")
