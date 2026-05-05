"""Config loader for the bridge.

Source-of-truth precedence (highest first):
  1. process environment (already-set env vars win)
  2. ~/.imessage-bridge/config.json   (new home)
  3. ~/.imessage-tg/.env              (legacy; one-release fallback)

Both bridge.py and web/main.py call `apply_to_environ()` once at startup.
This populates `os.environ` (via setdefault) so the rest of the codebase
keeps reading config the way it always has — no per-call refactor needed
in Phase 1. The shape revisits in Phase 4 when integrations get factored.

config.json is flat in v1: same keys as the legacy .env, JSON-shaped.
A v2 reshuffle into `{integrations: {...}, web: {...}}` ships with the
integration interface in Phase 4 and runs through the same migrator
mechanism that took us from .env to v1 here.
"""
from __future__ import annotations

import json
import logging
import os
import stat
from pathlib import Path

log = logging.getLogger("imessage-bridge.config")

CONFIG_DIR = Path.home() / ".imessage-bridge"
CONFIG_PATH = CONFIG_DIR / "config.json"

LEGACY_ENV_DIR = Path.home() / ".imessage-tg"
LEGACY_ENV_PATH = LEGACY_ENV_DIR / ".env"

CURRENT_VERSION = 1


def _read_legacy_env() -> dict[str, str]:
    """Parse the legacy ~/.imessage-tg/.env if present. Returns empty dict if not."""
    out: dict[str, str] = {}
    if not LEGACY_ENV_PATH.exists():
        return out
    for line in LEGACY_ENV_PATH.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, _, v = line.partition("=")
        out[k.strip()] = v.strip()
    return out


def _read_config_json() -> dict | None:
    if not CONFIG_PATH.exists():
        return None
    try:
        return json.loads(CONFIG_PATH.read_text())
    except json.JSONDecodeError:
        log.exception("config.json is invalid JSON; falling back to env")
        return None


def _ensure_secure(path: Path) -> None:
    """Refuse to load a config that's group/world readable. Telegram tokens
    live here — anyone with read on this file can take over the bot."""
    if not path.exists():
        return
    mode = path.stat().st_mode & 0o777
    if mode & 0o077:
        raise SystemExit(
            f"refusing to load {path}: permissions {oct(mode)} are too open. "
            f"run `chmod 600 {path}` and retry."
        )


def load_config() -> dict:
    """Return the merged config dict. Does not touch os.environ."""
    cfg = _read_config_json()
    if cfg is None:
        # Fall back to legacy .env, mapped into the same flat shape.
        legacy = _read_legacy_env()
        if legacy:
            return {"version": 1, **legacy}
        return {"version": CURRENT_VERSION}
    return cfg


def apply_to_environ() -> dict:
    """Populate os.environ from config (without overwriting already-set vars).

    Call this once at process start. Mirrors the legacy `.env` loader in
    bridge.py / web/main.py, just with config.json as primary source. Runs
    pending schema migrations before populating env so callers see the latest
    shape.
    """
    if CONFIG_PATH.exists():
        _ensure_secure(CONFIG_PATH)
    cfg = load_config()
    cfg = _run_migrations(cfg)
    for k, v in cfg.items():
        if k == "version":
            continue
        if isinstance(v, (str, int, float, bool)):
            os.environ.setdefault(k, str(v))
    return cfg


def _run_migrations(cfg: dict) -> dict:
    """Apply pending migrations and persist if any ran. Best-effort: import
    failures are logged but don't block startup (the fallback flat-dict shape
    keeps working)."""
    try:
        import migrations
    except ImportError:
        return cfg
    cfg, ran = migrations.apply_pending(cfg)
    if ran and CONFIG_PATH.exists():
        log.info("applied %d migration(s); saving config", len(ran))
        save_config(cfg)
    elif ran:
        # Config was synthesized from legacy .env or empty defaults; nothing
        # on disk yet to update.
        pass
    return cfg


def save_config(cfg: dict) -> None:
    """Write config.json atomically with chmod 600."""
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    cfg = {"version": CURRENT_VERSION, **{k: v for k, v in cfg.items() if k != "version"}}
    tmp = CONFIG_PATH.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(cfg, indent=2, sort_keys=True))
    os.chmod(tmp, stat.S_IRUSR | stat.S_IWUSR)
    tmp.replace(CONFIG_PATH)


def migrate_legacy_env() -> bool:
    """If config.json is absent and a legacy .env exists, write config.json
    from it. Returns True if a migration ran. Idempotent: a no-op once
    config.json exists.
    """
    if CONFIG_PATH.exists():
        return False
    legacy = _read_legacy_env()
    if not legacy:
        return False
    log.info("migrating %s → %s (%d keys)",
             LEGACY_ENV_PATH, CONFIG_PATH, len(legacy))
    save_config(legacy)
    return True
