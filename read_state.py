"""Cross-interface read-state tracking.

Stores the highest message rowid each interface (web, xmpp, telegram, …) has
acknowledged for each conversation.  The "last seen" for a conversation is the
MAX across all interfaces — so opening a chat in the web UI suppresses the
notification badge on XMPP and vice versa.

conversation_id:
  - 1:1 handles:  the raw handle string, e.g. "+15550001111"
  - group chats:  the iMessage GUID, e.g. "chat00112233-4455-..."
"""
from __future__ import annotations

import sqlite3
import threading
from pathlib import Path

from handle_util import normalize_handle

DB_PATH = Path("~/.chatwire/read_state.db").expanduser()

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
        _db.row_factory = sqlite3.Row
        _db.execute("""CREATE TABLE IF NOT EXISTS read_state (
            conversation_id TEXT NOT NULL,
            interface       TEXT NOT NULL,
            last_seen_rowid INTEGER NOT NULL,
            updated_at      TEXT NOT NULL DEFAULT (datetime('now')),
            PRIMARY KEY (conversation_id, interface)
        )""")
        _db.commit()
    return _db


def mark_seen(conversation_id: str, interface: str, last_rowid: int) -> None:
    """Record that `interface` has seen up to `last_rowid` in this conversation."""
    # Normalize handle-style conversation IDs; group GUIDs (containing ';') pass through unchanged.
    norm_id = normalize_handle(conversation_id) if conversation_id else conversation_id
    with _lock:
        db = _get_db()
        db.execute(
            "INSERT OR REPLACE INTO read_state VALUES (?, ?, ?, datetime('now'))",
            (norm_id, interface, last_rowid),
        )
        db.commit()


def get_last_seen(conversation_id: str) -> int:
    """Highest seen rowid across ALL interfaces for this conversation.

    Returns 0 if the conversation has never been marked seen.
    """
    norm_id = normalize_handle(conversation_id) if conversation_id else conversation_id
    with _lock:
        db = _get_db()
        row = db.execute(
            "SELECT MAX(last_seen_rowid) FROM read_state WHERE conversation_id = ?",
            (norm_id,),
        ).fetchone()
        return int(row[0]) if row and row[0] is not None else 0


def get_all_last_seen() -> dict[str, int]:
    """Return {conversation_id: max_last_seen_rowid} for all tracked conversations."""
    with _lock:
        db = _get_db()
        rows = db.execute(
            "SELECT conversation_id, MAX(last_seen_rowid) AS m FROM read_state GROUP BY conversation_id"
        ).fetchall()
        return {r["conversation_id"]: int(r["m"]) for r in rows}


def mark_all_seen(interface: str, conversations: list[dict]) -> None:
    """Mark all conversations as seen up to their latest message rowid."""
    with _lock:
        db = _get_db()
        for c in conversations:
            conv_id = c.get("handle") or c.get("guid") or ""
            last_rowid = c.get("last_rowid", 0)
            if conv_id and last_rowid:
                db.execute(
                    "INSERT OR REPLACE INTO read_state VALUES (?, ?, ?, datetime('now'))",
                    (conv_id, interface, last_rowid),
                )
        db.commit()
