"""Whitelist helpers — reads WHITELIST_HANDLES from config.

Created to satisfy imports from api_ui.py.
"""
from __future__ import annotations


def all_entries() -> list[str]:
    """Return all whitelisted handles/groups as a sorted list."""
    import config as _cfg  # noqa: PLC0415
    c = _cfg.load_config()
    return sorted(c.get("WHITELIST_HANDLES", []))


def all_groups() -> list[dict]:
    """Return named group chats from chat.db."""
    from web.main import _list_named_groups  # noqa: PLC0415
    return _list_named_groups()
