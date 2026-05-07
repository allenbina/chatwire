"""Theme discovery and selection for the web UI.

Themes are CSS files in `web/static/themes/` that set `--app-*` variables;
the bridge file `_bridge.css` propagates those onto Shoelace's `--sl-*`
tokens. A user picks one via `web.theme` in `config.json`; the value must
match a shipped theme slug (the basename of the CSS file, sans extension).

Files starting with "_" are bridge/internal and not user-selectable.
"""
from __future__ import annotations

from pathlib import Path

THEMES_DIR = Path(__file__).resolve().parent / "static" / "themes"
DEFAULT_THEME = "default"


def available_themes() -> list[str]:
    """Slugs of every selectable theme, sorted, with default first.

    Discovered at call time, not cached, so dropping a new theme file in
    place is picked up on the next request without a restart. The cost is
    one directory listing per call — negligible at our request rates.
    """
    if not THEMES_DIR.is_dir():
        return [DEFAULT_THEME]
    slugs = sorted(
        p.stem for p in THEMES_DIR.glob("*.css")
        if not p.name.startswith("_")
    )
    if DEFAULT_THEME in slugs:
        slugs.remove(DEFAULT_THEME)
        slugs.insert(0, DEFAULT_THEME)
    return slugs or [DEFAULT_THEME]


def selected_theme(cfg: dict) -> str:
    """The configured theme, validated against `available_themes()`.

    Falls back to `DEFAULT_THEME` for any unknown / missing value, so a
    theme that's been removed from disk doesn't 404 its stylesheet.
    """
    web = cfg.get("web") or {}
    requested = web.get("theme") or DEFAULT_THEME
    if requested in available_themes():
        return requested
    return DEFAULT_THEME
