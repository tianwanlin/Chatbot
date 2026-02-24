import asyncio
import json
import logging
import os
from dotenv import load_dotenv

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

from app.schemas import RAGState

logger = logging.getLogger(__name__)

# Load environment variables from .env
load_dotenv()

# Long-lived MCP client that maintains a persistent streamable HTTP connection to an MCP server
class MCPClient:
    def __init__(self, url: str):
        self.url = url
        self.session: ClientSession | None = None
        self._task: asyncio.Task | None = None
        self._ready = asyncio.Event()
        self._error: Exception | None = None

    # Starts the MCP client in the background and waits until it is ready or has failed
    async def start(self):
        self._ready.clear()
        self._error = None
        
        # Run the MCP connection loop in a background task
        self._task = asyncio.create_task(self._run())

        await self._ready.wait()

        if self._error:
            raise self._error

    # Internal coroutine that:
    # - opens the streamable HTTP transport
    # - initializes MCP session
    # - keeps the connection alive indefinitely
    async def _run(self):
        try:
            # streamable_http_client yields read/write streams
            async with streamable_http_client(self.url) as (read, write, _):
                
                async with ClientSession(read, write) as session:
                    
                    # ClientSession wraps the MCP protocol on top
                    await session.initialize()
                    self.session = session
                    self._ready.set()    
                    
                    # Block forever to keep the connection alive
                    await asyncio.get_event_loop().create_future()
        except asyncio.CancelledError:
            logger.info("MCP client task cancelled")
        except Exception as e:
            logger.error("MCP client error: %s", e, exc_info=True)
            self._error = e
            self._ready.set()  
        finally:
            self.session = None

    # Calls an MCP tool on the connected server.
    async def call_tool(self, name: str, args: dict):
        if not self.session:
            raise RuntimeError("MCP client not connected.")
        
        # MCP tool invocation
        result = await self.session.call_tool(name, args)

        # MCP tool results come back as text content
        if result.content:
            parsed = json.loads(result.content[0].text)
            return parsed

        return []

    async def close(self):
        if self._task and not self._task.done():
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        self.session = None

# Singleton MCP client instance (shared across the app)
mcp_client = MCPClient(os.getenv("MCP_SERVER_URL"))

# Node: Database data retrieval using MCP (used in graph.py)
async def mcp_node(state: RAGState) -> dict:
    try:
        # Ensure MCP session is active
        if not mcp_client.session:
            logger.warning("MCP session missing — reconnecting")
            await mcp_client.start()

        # Query the database
        results_db = await mcp_client.call_tool("search_db", {"query": state["query"]})

        # Query Confluence pages
        results_confluence = await mcp_client.call_tool("search_confluence", {"query": state["query"]})

        # Build context string
        context_parts = []

        if isinstance(results_db, list) and results_db:
            db_text = "\n\n".join(
                f"Q: {r.get('question', 'N/A')}\nA: {r.get('answer', 'N/A')}"
                for r in results_db
            )
            context_parts.append(f"[Database]\n{db_text}")
            logger.info("DB context: %d results, %d chars", len(results_db), len(db_text))

        if isinstance(results_confluence, list) and results_confluence:
            conf_text = "\n\n".join(
                f"Title: {r.get('title', 'N/A')}\nURL: {r.get('link', 'N/A')}\nContent:\n{r.get('content', 'N/A')}"
                for r in results_confluence
            )
            context_parts.append(f"[Confluence]\n{conf_text}")
            logger.info("Confluence context: %d results, %d chars", len(results_confluence), len(conf_text))
        
        # Merge both contexts
        mcp_context = "\n\n".join(context_parts)

        if not mcp_context:
            logger.warning("No results from MCP tools")

        return {"mcp_context": mcp_context}

    except Exception as e:
        logger.error("Error in mcp_node: %s", e, exc_info=True)
        return {"mcp_context": ""}

# App lifecycle hook to start MCP client
async def start_mcp():
    await mcp_client.start()

# App lifecycle hook to end MCP client
async def close_mcp():
    await mcp_client.close()