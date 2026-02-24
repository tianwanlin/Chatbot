import json
import logging
import os
from typing import Any

from mcp import types
from mcp.server import Server

from mcp_server.confluence import search_confluence_by_keywords
from mcp_server.db import search_db_by_keywords
from mcp_server.utils import extract_keywords

logger = logging.getLogger(__name__)

SEARCH_LIMIT: int = int(os.getenv("MCP_SEARCH_LIMIT", "5"))

def register_tools(server: Server):

    # Returns the list of tools this MCP server exposes
    @server.list_tools()
    async def list_tools() -> list[types.Tool]:
        return [
            types.Tool(
            # DB search tool
                name="search_db",
                description="Search QnA database for data rows relevant to a query",
                inputSchema={"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]},
            ),
            # Confluence search tool
            types.Tool(
                name="search_confluence",
                description="Search Confluence pages for entries relevant to a query",
                inputSchema={"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]},
            )
        ]

    # Executes the requested MCP tool
    @server.call_tool()
    async def call_tool(name: str, arguments: dict[str, Any]) -> list[types.TextContent]:
        query: str = arguments.get("query", "").strip()
        if not query:
            return [types.TextContent(type="text", text=json.dumps([]))]

        keywords = await extract_keywords(query)
        
        # Getting results from db or confluence
        if name == "search_db":
            results = await search_db_by_keywords(keywords, limit=SEARCH_LIMIT)

        elif name == "search_confluence":
            results = await search_confluence_by_keywords(keywords, query, limit=SEARCH_LIMIT)

        else:
            results = {"error": f"Unknown tool: {name}"}

        return [types.TextContent(type="text", text=json.dumps(results, default=str))]