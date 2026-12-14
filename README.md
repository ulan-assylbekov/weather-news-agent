# Weather & News Agent

A Python and Streamlit chat application that answers questions about current weather, short-term forecasts, and recent news. A custom orchestrator routes requests to two local MCP servers. The app does not require an LLM key or a news API key.

## Requirements

- Python 3.10 or newer
- Internet access for Open-Meteo and Google News RSS

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate       # Windows: .venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
streamlit run app.py
```

The weather and news MCP servers are started as local stdio subprocesses by the app. Their commands and transport are listed in `mcp_config/servers.json`.

## Example questions

- `What's the weather in Almaty?`
- `Will it rain tomorrow in Astana?`
- `What are the latest headlines?`
- `News about artificial intelligence`
- `Weather in London and news about climate`
- Follow up with `And tomorrow?` to reuse the last location.

The parser recognizes common English and Russian phrases. If the city is missing, the assistant asks for it and reuses the answer in the next turn.

## Architecture

```text
Streamlit chat → custom orchestrator → MCP stdio client
                                  ├─ weather MCP server → Open-Meteo geocoding + forecast APIs
                                  └─ news MCP server → Google News RSS
```

- `agents/intent_parser.py` classifies weather, news, combined, and unclear turns and extracts simple location/topic hints.
- `agents/orchestrator.py` routes tools, runs combined requests concurrently, preserves conversational context, and handles partial failures.
- `mcp_servers/weather_server.py` exposes current conditions and daily forecasts as MCP tools.
- `mcp_servers/news_server.py` exposes top headlines and topic search as MCP tools.
- `app.py` renders the chat and conversation history.

## News source note

This implementation uses public Google News RSS feeds so news requests work without an API key. The assignment names TheNews API, GNews, and NewsAPI. Their official documentation requires authentication or an API key for requests, so this project prioritizes the rubric's no-key criterion and uses Google News RSS instead. This is a documented deviation from the named-provider list. Google News RSS does not guarantee full article text; the app links to the publisher's article and displays whatever summary the feed provides.

## Data attribution and limitations

- Weather data is provided by [Open-Meteo](https://open-meteo.com/).
- Headlines/search results come from [Google News RSS](https://news.google.com/), with source links shown in the chat.
- Query understanding is deterministic and has no hosted LLM dependency. Unrecognized wording may need rephrasing or a clarification.
- Results require an internet connection. Network outages are shown as service-specific errors.

## Screencast

Public screencast: [Weather & News Agent — Streamlit + MCP](https://youtu.be/PbVc_g9jXGg). The URL is also included in `video_link.txt`.
