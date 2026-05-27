"""Dismiss-state tracking for failed messages.

Stores which message rowids a user has dismissed per conversation.
Dismissed messages are hidden from the web UI's /messages endpoint.

conversation_id:
  - 1:1 handles:  the raw handle string, e.g. "+15550001111"
  - group chats:  the iMessage GUID, e.g. "chat00112233-4455-..."
"""
from __future__ import annotations

import sqlite3
import threading
from pathlib import Path

from handle_util import normalize_handle

DB_PATH = Path("~/.chatwire/dismissed.db").expanduser()

# Module-level connection + lock so concurrent callers (FastAPI ThreadPoolExecutor,
# asyncio.to_thread, bridge polling) don't race on connection create/destroy.
_db: sqlite3.Connection | None = None
_lock = threading.Lock()


def _get_db() -> sqlite3.Connection:
    """Return (creating if necessary) the module-level connection."""
    global _db
    if _db is None:
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        _db = sqlite3.connect(str(DB_PATH), check_same_thread=False)
        _db.execute("""CREATE TABLE IF NOT EXISTS dismissed_messages (
            rowid           INTEGER PRIMARY KEY,
            conversation_id TEXT NOT NULL,
            dismissed_at    TEXT NOT NULL DEFAULT (datetime('now'))
        )""")
        _db.commit()
    return _db


def dismiss(rowid: int, conversation_id: str) -> None:
    """Record that `rowid` has been dismissed in this conversation."""
    norm_id = normalize_handle(conversation_id) if conversation_id else conversation_id
    with _lock:
        db = _get_db()
        db.execute(
            "INSERT OR IGNORE INTO dismissed_messages (rowid, conversation_id, dismissed_at) VALUES (?, ?, datetime('now'))",
            (rowid, norm_id),
        )
        db.commit()


def get_dismissed(conversation_id: str) -> list[int]:
    """Return all dismissed rowids for this conversation."""
    norm_id = normalize_handle(conversation_id) if conversation_id else conversation_id
    with _lock:
        db = _get_db()
        rows = db.execute(
            "SELECT rowid FROM dismissed_messages WHERE conversation_id = ?",
            (norm_id,),
        ).fetchall()
        return [r[0] for r in rows]


def undismiss(rowid: int) -> None:
    """Remove a dismissal (for future use)."""
    with _lock:
        db = _get_db()
        db.execute("DELETE FROM dismissed_messages WHERE rowid = ?", (rowid,))
        db.commit()
