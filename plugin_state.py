"""Plugin state management — per-plugin config isolation and health tracking.

Directory structure:
    ~/.chatwire/plugins/<name>/
        config.json   — plugin-specific settings (isolated per-plugin)
        state.json    — health data (last run, error count, consecutive fails)

Health status derivation:
    healthy   — 0 errors in last 24 h
    degraded  — 1–5 errors in last 24 h
    failing   — 5+ errors in last 24 h  OR  last 3 consecutive runs failed
"""
from __future__ import annotations

import importlib
import importlib.metadata
import inspect
import json
import logging
import os
import stat
from datetime import datetime, timezone
from pathlib import Path

log = logging.getLogger("chatwire.plugin_state")

_PLUGINS_DIR = Path.home() / ".chatwire" / "plugins"

_FAILING_CONSEC = 3   # consecutive failures → failing
_FAILING_24H = 5      # errors in 24 h → failing
_DEGRADED_24H = 1     # errors in 24 h → degraded (below _FAILING_24H)
_WINDOW_S = 86_400    # 24 hours in seconds


# ---------------------------------------------------------------------------
# Directory helpers
# ---------------------------------------------------------------------------

def plugin_config_dir(name: str) -> Path:
    """Return (and create) the isolated config dir for plugin *name*."""
    d = _PLUGINS_DIR / name
    d.mkdir(parents=True, exist_ok=True)
    return d


# ---------------------------------------------------------------------------
# Per-plugin config (isolated settings)
# ---------------------------------------------------------------------------

def load_plugin_config(name: str) -> dict:
    """Load plugin's config.json. Returns {} if not yet written."""
    path = plugin_config_dir(name) / "config.json"
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text())
        return data if isinstance(data, dict) else {}
    except Exception:
        log.exception("plugin %s: failed to read config.json", name)
        return {}


def save_plugin_config(name: str, data: dict) -> None:
    """Write plugin's config.json atomically with chmod 600."""
    path = plugin_config_dir(name) / "config.json"
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(data, indent=2, sort_keys=True))
    os.chmod(tmp, stat.S_IRUSR | stat.S_IWUSR)
    tmp.replace(path)


# ---------------------------------------------------------------------------
# Health tracking
# ---------------------------------------------------------------------------

def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _load_state(name: str) -> dict:
    path = plugin_config_dir(name) / "state.json"
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text())
        return data if isinstance(data, dict) else {}
    except Exception:
        log.exception("plugin %s: failed to read state.json", name)
        return {}


def _save_state(name: str, state: dict) -> None:
    path = plugin_config_dir(name) / "state.json"
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(state, indent=2, sort_keys=True))
    tmp.replace(path)


def _parse_ts(ts: str) -> float:
    """Parse an ISO timestamp (ending in Z) to a Unix float. Returns 0 on error."""
    try:
        return datetime.fromisoformat(ts.replace("Z", "+00:00")).timestamp()
    except Exception:
        return 0.0


def _derive_status(errors_24h: int, consecutive_errors: int) -> str:
    if errors_24h >= _FAILING_24H or consecutive_errors >= _FAILING_CONSEC:
        return "failing"
    if errors_24h >= _DEGRADED_24H:
        return "degraded"
    return "healthy"


def record_plugin_run(name: str, success: bool, error_msg: str | None = None) -> None:
    """Update health state after a plugin invocation.

    Reads the current state.json, updates counters, and writes it back.
    Best-effort: exceptions are logged and suppressed so health tracking
    never takes down a plugin.
    """
    try:
        now = _now_iso()
        state = _load_state(name)

        total_runs = state.get("total_runs", 0) + 1
        consecutive_errors = state.get("consecutive_errors", 0)

        # Rolling error list: trim entries older than 24 h on each write.
        error_timestamps: list[str] = state.get("error_timestamps", [])
        cutoff = datetime.now(timezone.utc).timestamp() - _WINDOW_S
        error_timestamps = [
            ts for ts in error_timestamps
            if _parse_ts(ts) >= cutoff
        ]

        if success:
            consecutive_errors = 0
            last_success = now
            last_error = state.get("last_error")
        else:
            consecutive_errors += 1
            last_success = state.get("last_success")
            last_error = error_msg or "unknown error"
            error_timestamps.append(now)

        errors_24h = len(error_timestamps)
        status = _derive_status(errors_24h, consecutive_errors)

        _save_state(name, {
            "last_run": now,
            "last_success": last_success,
            "last_error": last_error,
            "errors_24h": errors_24h,
            "consecutive_errors": consecutive_errors,
            "total_runs": total_runs,
            "status": status,
            "error_timestamps": error_timestamps,
        })
    except Exception:
        log.exception("record_plugin_run failed for %s", name)


def get_plugin_health(name: str) -> dict:
    """Return health status and stats for plugin *name*.

    Returns a dict with the same shape as state.json but without the
    internal error_timestamps list.
    """
    state = _load_state(name)
    if not state:
        return {
            "last_run": None,
            "last_success": None,
            "last_error": None,
            "errors_24h": 0,
            "total_runs": 0,
            "status": "healthy",
        }
    return {
        "last_run": state.get("last_run"),
        "last_success": state.get("last_success"),
        "last_error": state.get("last_error"),
        "errors_24h": state.get("errors_24h", 0),
        "total_runs": state.get("total_runs", 0),
        "status": state.get("status", "healthy"),
    }


def get_all_plugin_health() -> dict[str, dict]:
    """Return health dicts for all plugins that have a state.json."""
    if not _PLUGINS_DIR.exists():
        return {}
    out: dict[str, dict] = {}
    for child in _PLUGINS_DIR.iterdir():
        if child.is_dir() and (child / "state.json").exists():
            out[child.name] = get_plugin_health(child.name)
    return out


# ---------------------------------------------------------------------------
# Integration class discovery (for the web UI plugin list)
# ---------------------------------------------------------------------------

def _looks_like_integration(cls: object) -> bool:
    return (
        inspect.isclass(cls)
        and isinstance(getattr(cls, "NAME", None), str)
        and isinstance(getattr(cls, "SETTINGS_SCHEMA", None), dict)
    )


def discover_plugin_classes() -> dict[str, tuple[type, str | None]]:
    """Find every Integration class available to this install.

    Mirrors bridge._discover_integration_classes() but without signature
    verification (verification happens at bridge startup). Safe to call
    from the web process.

    Returns a dict mapping plugin NAME → (cls, dist_name_or_None).
    dist_name is the pip distribution name for pip-installed plugins;
    None for built-in integrations that are part of the chatwire package.
    """
    out: dict[str, tuple[type, str | None]] = {}

    integrations_dir = Path(__file__).parent / "integrations"
    if integrations_dir.is_dir():
        for child in sorted(integrations_dir.iterdir()):
            if not child.is_dir() or child.name.startswith("_"):
                continue
            try:
                mod = importlib.import_module(f"integrations.{child.name}")
                for cls in vars(mod).values():
                    if (_looks_like_integration(cls)
                            and getattr(cls, "__module__", "") == mod.__name__):
                        out[cls.NAME] = (cls, None)  # built-in, no dist_name
            except Exception:
                log.exception("plugin discovery: failed to import integrations.%s", child.name)

    try:
        eps = importlib.metadata.entry_points(group="chatwire.integrations")
    except Exception:
        eps = []
    for ep in eps:
        try:
            cls = ep.load()
        except Exception:
            log.exception("plugin discovery: failed to load entry point %s", ep.name)
            continue
        if not _looks_like_integration(cls):
            continue
        if cls.NAME in out:
            continue
        dist = getattr(ep, "dist", None)
        dist_name = dist.metadata["Name"] if dist is not None else ep.name
        out[cls.NAME] = (cls, dist_name)

    return out


def build_plugin_list(cfg: dict) -> list[dict]:
    """Return a list of plugin dicts for the UI, merging class metadata,
    config (enabled/disabled), and health stats.

    Each dict shape:
        name, display_name, description, icon, tier, version,
        tags, settings_schema, enabled, health, needs_config, dist_name
    """
    classes = discover_plugin_classes()
    int_cfg = cfg.get("integrations") or {}

    out = []
    for name, (cls, dist_name) in sorted(classes.items()):
        block = int_cfg.get(name) or {}
        plugin_cfg = load_plugin_config(name)
        health = get_plugin_health(name)

        # Detect missing required settings.
        # Supports two schema shapes:
        #   1. JSON Schema: {"type": "object", "properties": {...}, "required": [...]}
        #   2. Custom manifest: {"field": {"type": "text", "required": True}, ...}
        schema = getattr(cls, "SETTINGS_SCHEMA", {})
        if schema.get("type") == "object":
            # JSON Schema format — required is a top-level list of field names.
            required_fields = schema.get("required") or []
        else:
            # Custom manifest format — each field dict may have "required": True.
            required_fields = [
                fname
                for fname, fdef in schema.items()
                if isinstance(fdef, dict) and fdef.get("required")
            ]
        needs_config = any(
            not block.get(f) and not plugin_cfg.get(f)
            for f in required_fields
        )

        out.append({
            "name": name,
            "display_name": getattr(cls, "DISPLAY_NAME", name),
            "description": getattr(cls, "DESCRIPTION", ""),
            "icon": getattr(cls, "ICON", None),
            "tier": getattr(cls, "TIER", "official"),
            "version": getattr(cls, "VERSION", None),
            "min_sdk": getattr(cls, "MIN_SDK", None),
            "max_sdk": getattr(cls, "MAX_SDK", None),
            "tags": list(getattr(cls, "TAGS", [])),
            "settings_schema": schema,
            "enabled": bool(block.get("enabled")),
            "health": health,
            "needs_config": needs_config,
            "dist_name": dist_name,  # pip distribution name, None for built-ins
        })
    return out
