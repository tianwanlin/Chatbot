import asyncio
import json
import logging
import os
import uuid
import uvicorn
from typing import Any
from dotenv import load_dotenv

from mcp import types
from mcp.server import Server
from mcp.server.streamable_http import StreamableHTTPServerTransport
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.routing import Route

from mcp_server.tools import register_tools

# Logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logging.getLogger("fakeredis").setLevel(logging.WARNING)
logging.getLogger("docket.worker").setLevel(logging.WARNING)

logger = logging.getLogger(__name__)

# Load environment variables from .env
load_dotenv()

# Builds and configures the MCP server
def build_mcp_server() -> Server:
    server = Server("mcp-server")
    register_tools(server)
        
    return server

# Create the MCP server instance
mcp_server = build_mcp_server()

if mcp_server is None:
    raise RuntimeError("MCP server failed to initialize!")

# Active MCP sessions:
# session_id -> (transport, background_task)
_sessions: dict[str, tuple[StreamableHTTPServerTransport, asyncio.Task]] = {}

# Extracts MCP session ID from HTTP headers
def get_session_id(scope) -> str | None:
    headers = dict(scope.get("headers", []))
    value = headers.get(b"mcp-session-id", b"").decode()
    return value or None

# Handles MCP traffic over HTTP.
# Manages:
# - session reuse
# - session creation
# - stream lifecycle
async def handle_mcp_request(scope, receive, send):
    session_id = get_session_id(scope)

    # Reuse existing session
    if session_id and session_id in _sessions:
        transport, _ = _sessions[session_id]
        await transport.handle_request(scope, receive, send)
        return

    # New session
    new_id = str(uuid.uuid4())
    transport = StreamableHTTPServerTransport(mcp_session_id=new_id)

    # Event signals that connect() context is entered and streams are ready
    connected = asyncio.Event()

    # Background task running MCP protocol
    async def run_session():
        try:
            async with transport.connect() as (read_stream, write_stream):
                connected.set()
                await mcp_server.run(
                    read_stream,
                    write_stream,
                    mcp_server.create_initialization_options(),
                )
        except asyncio.CancelledError:
            pass
        except Exception as e:
            logger.error("Session %s error: %s", new_id, e, exc_info=True)
        finally:
            _sessions.pop(new_id, None)
            logger.info("Session closed: %s", new_id)

    task = asyncio.create_task(run_session())
    _sessions[new_id] = (transport, task)

    await connected.wait()

    logger.info("New session: %s (total: %d)", new_id, len(_sessions))
    await transport.handle_request(scope, receive, send)

# Health endpoint (optional -- Starlette can be removed)
async def handle_health(request: Request) -> Response:
    return JSONResponse({"status": "ok", "sessions": len(_sessions)})

_starlette = Starlette(
    routes=[
        Route("/health", handle_health, methods=["GET"]),
    ]
)

# ASGI entrypoint
# Routes MCP traffic manually, everything else to Starlette
async def app(scope, receive, send):
    if scope["type"] == "http" and scope["path"].rstrip("/") == "/mcp":
        method = scope.get("method", "")
        
        if method in ("POST", "GET"):
            await handle_mcp_request(scope, receive, send)
            
        elif method == "DELETE":
            # Explicit session termination
            session_id = get_session_id(scope)
            if session_id and session_id in _sessions:
                transport, task = _sessions.pop(session_id)
                transport.terminate()
                task.cancel()
                logger.info("Session terminated: %s", session_id)
                
            await Response(status_code=200)(scope, receive, send)
            
        else:
            await Response("Method not allowed", status_code=405)(scope, receive, send)
            
    else:
        await _starlette(scope, receive, send)


if __name__ == "__main__":
    uvicorn.run("mcp_server.main:app", host="127.0.0.1", port=int(os.getenv("PORT_NUMBER")))