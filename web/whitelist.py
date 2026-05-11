"""Whitelist helpers — reads WHITELIST_HANDLES from config.

WHITELIST_HANDLES can be a comma-separated string or a list.
"""
from __future__ import annotations


def _parse_handles() -> list[str]:
    """Return whitelist handles as a list, regardless of storage format."""
    import config as _cfg  # noqa: PLC0415
    c = _cfg.load_config()
    raw = c.get("WHITELIST_HANDLES", [])
    if isinstance(raw, str):
        return [h.strip() for h in raw.split(",") if h.strip()]
    return list(raw)


def all_entries() -> list[str]:
    """Return all whitelisted handles/groups as a sorted list."""
    return sorted(_parse_handles())


def all_groups() -> set[str]:
    """Return set of whitelisted group GUIDs."""
    return {h for h in _parse_handles() if ";" in h}
