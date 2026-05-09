"""React UI JSON API — session-cookie authenticated.

Mounted at /api/ui in web/main.py.  Auth is handled by the _auth_gate
middleware already installed on the app, so no per-route API-key
dependency is needed here.  Returns JSON, not HTML.
"""
from __future__ import annotations

import asyncio
import concurrent.futures
import functools
import sys
from pathlib import Path

# asyncio.to_thread polyfill (Python 3.8)
if not hasattr(asyncio, "to_thread"):
    _pool = concurrent.futures.ThreadPoolExecutor()

    async def _to_thread(func, *args, **kwargs):  # type: ignore[misc]
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(_pool, functools.partial(func, *args, **kwargs))

    asyncio.to_thread = _to_thread  # type: ignore[attr-defined]

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

router = APIRouter()


# ---------------------------------------------------------------------------
# Lazy imports — mirror the pattern in api_v1.py to avoid circular imports
# ---------------------------------------------------------------------------

def _list_conversations() -> list:
    from web.main import list_conversations  # noqa: PLC0415
    return list_conversations()


def _history_for(handle: str):
    from web.main import history_for  # noqa: PLC0415
    return history_for(handle)


def _relay_handles() -> set:
    from web.main import relay_handles  # noqa: PLC0415
    return relay_handles()


# ---------------------------------------------------------------------------
# Request models
# ---------------------------------------------------------------------------

class SendBody(BaseModel):
    handle: str
    text: str


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.get("/conversations")
async def ui_conversations():
    """Conversations list in sidebar shape for the React UI.

    Returns the full list including group chats, favorites, and previews.
    No pagination — same as the Jinja2 sidebar.
    """
    convos = await asyncio.to_thread(_list_conversations)
    return {"conversations": convos}


@router.get("/messages")
async def ui_messages(
    handle: str = Query(...),
    since: int = Query(0, ge=0, description="Return only messages with rowid > since"),
    limit: int = Query(50, ge=1, le=500),
):
    """Message history for a 1:1 conversation (oldest-first).

    Supports incremental polling via `since` (rowid cursor).
    """
    if handle.lower() not in _relay_handles():
        raise HTTPException(403, "handle not in relay scope")
    msgs, has_more = await asyncio.to_thread(_history_for, handle)
    if since:
        msgs = [m for m in msgs if m["rowid"] > since]
    msgs = msgs[-limit:]
    return {"handle": handle, "messages": msgs, "has_more": has_more}


@router.post("/send")
async def ui_send(body: SendBody):
    """Send a text message through the existing anti-spam guardrails."""
    from chat_send import (  # noqa: PLC0415
        BroadcastBlockedError,
        RateLimitError,
        check_send_guard,
        send_text_confirm,
    )
    if body.handle.lower() not in _relay_handles():
        raise HTTPException(403, "handle not in relay scope")
    try:
        await asyncio.to_thread(check_send_guard, body.handle, body.text, "ui")
    except RateLimitError as exc:
        raise HTTPException(429, str(exc)) from exc
    except BroadcastBlockedError as exc:
        raise HTTPException(
            429, {"error": str(exc), "retry_after": exc.retry_after}
        ) from exc
    result = await asyncio.to_thread(send_text_confirm, body.handle, body.text)
    return {"status": result.status, "hint": result.hint, "service": result.service}


@router.get("/themes")
async def ui_themes():
    """List available theme names and the currently selected theme."""
    from web.themes import available_themes, selected_theme  # noqa: PLC0415
    import config as _cfg  # noqa: PLC0415, E402
    cfg = _cfg.load_config()
    themes = available_themes()
    current = selected_theme(cfg)
    return {"themes": themes, "current": current}
