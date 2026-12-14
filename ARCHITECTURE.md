# Weather & News Agent — Architecture Proposal

## Goal

A small Python 3.10+ Streamlit chat app that answers weather and news questions using two MCP tool servers. It needs no LLM key and no news API key.

## Data sources

- **Weather:** Open-Meteo APIs, exposed through a dedicated Python MCP server.
- **News:** public Google News RSS feeds, exposed through a dedicated Python MCP server. This keeps the app key-free. It differs from the named commercial APIs in the assignment, so that deviation must be stated in the README.

## Components

```mermaid
flowchart LR
    U[User] --> UI[Streamlit chat UI]
    UI --> ORCH[Custom query orchestrator]
    ORCH -->|weather tools| WMCP[Weather MCP server]
    ORCH -->|news tools| NMCP[News RSS MCP server]
    WMCP --> GEO[Open-Meteo Geocoding API]
    WMCP --> WX[Open-Meteo Forecast API]
    NMCP --> RSS[Google News RSS]
    ORCH --> FMT[Response formatter]
    FMT --> UI
    UI <--> HIST[Session conversation history]
```

## Agent orchestration

Use a small custom, deterministic orchestrator rather than a hosted LLM framework. The task needs intent routing and parameter extraction, not open-ended reasoning; deterministic routing also keeps the demo runnable without model credentials.

1. Normalize the incoming message and classify intent as `weather`, `news`, `both`, or `clarify` using English and Russian phrase patterns.
2. Extract city/location, topic, and time hints. Resolve omitted values from recent conversation state when the user asks a follow-up.
3. If a required value is missing or ambiguous, ask one short follow-up instead of guessing.
4. Call only the relevant MCP tool(s). For `both`, call weather and news independently and combine the results.
5. Convert tool errors or empty results into a clear partial response; keep a successful service's result if the other service fails.
6. Format source-backed results and update Streamlit's session history.

## MCP tool contracts

### Weather server

- `get_weather(location, date_range)` — geocode a place, then return current conditions and/or requested forecast fields (temperature, precipitation probability, weather description, wind).
- `get_forecast(location, date)` — return a concise daily forecast for a date such as tomorrow.

### News server

- `get_top_headlines(region, limit)` — fetch latest entries from the selected public RSS feed.
- `search_news(query, limit)` — search a topic through a public RSS search feed.

Both servers return structured records (title, summary, source, published time, URL, plus weather fields where relevant). They own network timeouts and translate upstream failures into MCP tool errors.

## Proposed project layout

```text
weather_news_agent/
├── app.py
├── agents/
│   ├── orchestrator.py
│   ├── intent_parser.py
│   └── response_formatter.py
├── mcp_servers/
│   ├── weather_server.py
│   └── news_server.py
├── mcp_config/
│   └── servers.json
├── requirements.txt
├── README.md
├── ARCHITECTURE.md
└── video_link.txt
```

## UI

One Streamlit page with a chat-style message history, a text input, and example prompts. Weather answers get a compact conditions/forecast block; news answers get headline cards with source, timestamp, summary, and clickable article links. Combined requests show both blocks in one assistant turn.

## Limitations and decisions to document

- The news integration uses public RSS, not one of the assignment's named API vendors, because those vendors require registration/token access or do not document truly keyless access. Confirm this interpretation against the rubric before implementation.
- RSS search and article summaries depend on what the feed exposes; full article text is not promised.
- Without an LLM, intent parsing is rule-based. Unsupported or unclear phrasing should produce a clarification prompt.
- The servers should use explicit timeouts and return service-specific error messages. No key or credential belongs in the repository.
