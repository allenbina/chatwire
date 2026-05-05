"""Single source of truth for the bridge release version.

Bumped at release time. Used by:
  - web/main.py for /healthz and the update-check banner
  - imessage_bridge_cli.py for `--version`
  - the eventual setup.py / pyproject.toml when those land

Format: PEP 440-flavored semver. Pre-1.0 dev builds carry a `-dev` suffix
which the update-check JS treats as "skip the check" (no point pinging
GitHub when you cloned from main).
"""
__version__ = "0.0.0-dev"
