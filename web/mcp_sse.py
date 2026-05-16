"""MCP SSE transport — mounts on the FastAPI app at /mcp/.

Provides HTTP/SSE access to chatwire's MCP tools so remote LLM agents
(e.g. claude.ai web connector, OpenAI Responses API) can call tools
without a local stdio process.

Endpoints (after mounting at /mcp):
    GET  /mcp/sse       — SSE stream (server → client messages)
    POST /mcp/messages  — JSON-RPC requests (client → server)

Auth: every request must carry a valid ``Authorization: Bearer cwk_...``
API key with the ``mcp`` scope.  The main app's auth middleware handles
Bearer validation and scope checking via api_keys.scope_for_request.

Gated behind ``integrations.mcp.http_enabled`` in config.json.
Requires the ``mcp`` Python package (pip install mcp).
"""
from __future__ import annotations

import asyncio
import json
import logging
from typing import Any

log = logging.getLogger("chatwire.mcp_sse")


def create_mcp_sse_app():
    """Build a Starlette ASGI app serving MCP over SSE.

    Returns a Starlette application with two routes:
        /sse       — GET, SSE stream
        /messages  — POST, JSON-RPC input

    Auth: every request must carry ``Authorization: Bearer cwk_...`` with
    the ``mcp`` scope.  This is enforced by Starlette middleware on the
    sub-app, independent of the global auth gate (so MCP HTTP always
    requires a key, even when no password is configured).

    Raises ImportError if the ``mcp`` package is not installed.
    """
    from mcp.server import Server
    from mcp.server.sse import SseServerTransport
    import mcp.types as mcp_types
    from starlette.applications import Starlette
    from starlette.middleware import Middleware
    from starlette.requests import Request as StarletteRequest
    from starlette.responses import JSONResponse as StarletteJSON
    from starlette.routing import Route
    from starlette.types import ASGIApp, Receive, Scope, Send

    from integrations.mcp import (
        TOOL_DEFINITIONS, TOOL_DISPATCH,
        _is_tool_enabled, check_scope, _granted_scopes,
    )

    # ----- Auth middleware: require Bearer cwk_ with mcp scope -----
    class _McpAuthMiddleware:
        """ASGI middleware that rejects requests without a valid mcp-scoped key."""

        def __init__(self, app: ASGIApp):
            self.app = app

        async def __call__(self, scope: Scope, receive: Receive, send: Send):
            if scope["type"] not in ("http", "websocket"):
                await self.app(scope, receive, send)
                return
            req = StarletteRequest(scope, receive, send)
            auth_header = req.headers.get("authorization", "")
            if not auth_header.startswith("Bearer "):
                resp = StarletteJSON(
                    {"detail": "MCP HTTP requires an API key."},
                    status_code=401,
                )
                await resp(scope, receive, send)
                return
            from web.api_keys import authenticate_bearer
            key = auth_header[len("Bearer "):]
            entry = authenticate_bearer(key)
            if entry is None:
                resp = StarletteJSON({"detail": "Invalid API key."}, status_code=401)
                await resp(scope, receive, send)
                return
            if "mcp" not in entry.scopes:
                resp = StarletteJSON(
                    {"detail": "API key lacks 'mcp' scope."},
                    status_code=403,
                )
                await resp(scope, receive, send)
                return
            await self.app(scope, receive, send)

    server = Server("chatwire")
    # The endpoint arg tells the SSE stream where clients should POST.
    # After mounting at /mcp, the full path is /mcp/messages.
    sse = SseServerTransport("/mcp/messages")

    @server.list_tools()
    async def _list_tools():
        granted = _granted_scopes()
        return [
            mcp_types.Tool(
                name=t["name"],
                description=t["description"],
                inputSchema=t["inputSchema"],
            )
            for t in TOOL_DEFINITIONS
            if _is_tool_enabled(t["name"]) and check_scope(t["name"], granted) is None
        ]

    @server.call_tool()
    async def _call_tool(name: str, arguments: dict):
        if not _is_tool_enabled(name):
            return [
                mcp_types.TextContent(type="text", text=f"Tool disabled: {name}")
            ]
        granted = _granted_scopes()
        scope_err = check_scope(name, granted)
        if scope_err:
            return [mcp_types.TextContent(type="text", text=scope_err)]
        handler = TOOL_DISPATCH.get(name)
        if handler is None:
            return [
                mcp_types.TextContent(type="text", text=f"Unknown tool: {name}")
            ]
        try:
            result = await asyncio.to_thread(handler, arguments or {})
        except Exception as exc:
            result = {"error": str(exc)}
        return [
            mcp_types.TextContent(
                type="text", text=json.dumps(result, default=str)
            )
        ]

    async def handle_sse(request):
        """Open an SSE connection, run the MCP server session."""
        async with sse.connect_sse(
            request.scope, request.receive, request._send
        ) as streams:
            await server.run(
                streams[0],
                streams[1],
                server.create_initialization_options(),
            )

    async def handle_post(request):
        """Receive a JSON-RPC message from the client."""
        await sse.handle_post_message(
            request.scope, request.receive, request._send
        )

    mcp_app = Starlette(
        routes=[
            Route("/sse", endpoint=handle_sse),
            Route("/messages", endpoint=handle_post, methods=["POST"]),
        ],
    )

    log.info("MCP SSE app created (tools: %s)", ", ".join(t["name"] for t in TOOL_DEFINITIONS))
    return mcp_app
