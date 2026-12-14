"""Short-lived stdio MCP client sessions for local tool servers."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


ROOT = Path(__file__).resolve().parent
with (ROOT / "mcp_config" / "servers.json").open(encoding="utf-8") as config_file:
    SERVERS = {
        name: ROOT / entry["script"]
        for name, entry in json.load(config_file).items()
        if entry.get("transport") == "stdio"
    }


async def call_tool(server: str, tool_name: str, arguments: dict) -> dict:
    """Start the selected MCP server, call one tool, and close the session."""
    if server not in SERVERS:
        raise ValueError(f"Unknown MCP server: {server}")
    params = StdioServerParameters(
        command=sys.executable,
        args=[str(SERVERS[server])],
    )
    async with stdio_client(params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            result = await session.call_tool(tool_name, arguments)
    if result.isError:
        details = " ".join(getattr(item, "text", "") for item in result.content).strip()
        raise RuntimeError(details or f"MCP tool '{tool_name}' failed")
    text_parts = [getattr(item, "text", "") for item in result.content if getattr(item, "text", "")]
    if not text_parts:
        return {}
    try:
        return json.loads(text_parts[0])
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"MCP server returned invalid JSON: {exc}") from exc
