"""Plugin registry cache — fetches and caches plugins.json from GitHub.

Isolated from FastAPI so it can be imported in tests without the web app.

By default the registry is NOT fetched automatically. Call refresh() to
trigger a network fetch. This keeps the module side-effect-free on import
and lets the caller gate outbound requests behind explicit user action.
"""
from __future__ import annotations

import json
import logging
import time
import urllib.request
from pathlib import Path

log = logging.getLogger("chatwire.registry")

PLUGIN_REGISTRY_URL = (
    "https://raw.githubusercontent.com/allenbina/chatwire/main/chatwire-plugins/plugins.json"
)
_REGISTRY_CACHE_TTL = 86_400  # 24 hours


def refresh(cache_path: Path) -> list[dict]:
    """Fetch the plugin registry from GitHub and update the on-disk cache.

    Always attempts a network request (no TTL check). On network failure,
    returns the stale cache if available, else [].

    Updates the cache mtime so callers can derive a "last refreshed" time.
    """
    try:
        req = urllib.request.Request(
            PLUGIN_REGISTRY_URL,
            headers={"User-Agent": "chatwire/1 plugin-marketplace"},
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            raw = resp.read()
        data = json.loads(raw)
        if isinstance(data, list):
            cache_path.parent.mkdir(parents=True, exist_ok=True)
            cache_path.write_bytes(raw)
            return data
        log.warning("plugin registry: unexpected response shape (not a list)")
    except Exception as exc:
        log.warning("plugin registry fetch failed: %s", exc)

    # Network failed — return stale cache or empty list.
    if cache_path.exists():
        try:
            return json.loads(cache_path.read_text())
        except Exception:
            pass
    return []


def load_cached(cache_path: Path) -> list[dict]:
    """Return the cached registry without hitting the network.

    Returns [] if no cache exists.
    """
    if cache_path.exists():
        try:
            return json.loads(cache_path.read_text())
        except Exception:
            pass
    return []


def cache_mtime(cache_path: Path) -> float | None:
    """Return the mtime of the cache file, or None if it doesn't exist."""
    if cache_path.exists():
        try:
            return cache_path.stat().st_mtime
        except Exception:
            pass
    return None


def fetch_registry(cache_path: Path) -> list[dict]:
    """Return the plugin registry, using a 24-hour on-disk cache.

    Legacy entry point: kept for backward compatibility with callers that
    want the old auto-refresh behaviour (e.g. existing tests).

    New code should call load_cached() or refresh() explicitly.

    1. If *cache_path* exists and is < 24 h old, return the cached list.
    2. Otherwise, attempt to fetch from GitHub and update the cache.
    3. On network failure, return the stale cache if available, else [].
    """
    now = time.time()

    # Return fresh cache without hitting the network.
    if cache_path.exists():
        try:
            if now - cache_path.stat().st_mtime < _REGISTRY_CACHE_TTL:
                return json.loads(cache_path.read_text())
        except Exception:
            pass

    return refresh(cache_path)
