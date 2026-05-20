"""chatwire-toolbar — macOS menu bar icon for chatwire.

Runs as a lightweight rumps app that shows service status and provides
one-click access to the web UI, service restarts, and settings.

Usage:
    chatwire-toolbar          # start the menu bar app

Design notes:
- Uses rumps (Rumps is not a macOS-native app framework; it wraps AppKit via
  PyObjC). Only available on macOS — importing on other platforms raises
  RuntimeError so test code can still import the module's pure helpers.
- Checks service status via two mechanisms:
    1. launchctl list — determines whether the launchd agent is loaded
    2. GET /healthz — confirms the web service is actually responding
- Status is refreshed every 30 s via a rumps.Timer.
- The app does NOT manage services itself beyond kicking launchctl; it never
  modifies config or the database.
"""
from __future__ import annotations

import subprocess
import sys
import urllib.error
import urllib.request
from typing import NamedTuple

import _version

# ---------------------------------------------------------------------------
# Platform guard — pure helpers below this line are importable on any OS.
# ---------------------------------------------------------------------------

HEALTHZ_URL = "http://localhost:8723/healthz"
HEARTBEAT_URL = "http://localhost:8723/api/heartbeat"
SETTINGS_URL = "http://localhost:8723/settings"
WEB_URL = "http://localhost:8723/"

LABEL_PREFIX = "dev.chatwire"
SERVICES = ("bridge", "web")
REFRESH_INTERVAL = 30  # seconds

# Menu bar icon text: solid C = healthy, outline C = unhealthy.
# Using unicode fullwidth/math characters that render distinctly.
ICON_HEALTHY = "\u1d04"   # ᴄ (small cap C — solid appearance)
ICON_UNHEALTHY = "\u24d2"  # ⓒ (circled lowercase c — outline appearance)


class ServiceStatus(NamedTuple):
    name: str
    loaded: bool        # launchd agent is loaded
    responding: bool    # healthz returned 200 (web only; False for others)


# ---------------------------------------------------------------------------
# Pure status-checking helpers (no rumps dependency; testable on Linux).
# ---------------------------------------------------------------------------

def _launchctl_list() -> set[str]:
    """Return the set of launchd labels currently loaded for this user.

    Returns an empty set on non-macOS or if launchctl is not available.
    """
    if sys.platform != "darwin":
        return set()
    try:
        result = subprocess.run(
            ["launchctl", "list"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        labels: set[str] = set()
        for line in result.stdout.splitlines():
            parts = line.split()
            if len(parts) >= 3:
                labels.add(parts[2])
        return labels
    except (FileNotFoundError, subprocess.TimeoutExpired, OSError):
        return set()


def _healthz_ok() -> bool:
    """Return True if the web service responds 200 to /healthz."""
    try:
        with urllib.request.urlopen(HEALTHZ_URL, timeout=3) as resp:
            return resp.status == 200
    except (urllib.error.URLError, OSError):
        return False


def _fetch_heartbeat() -> dict:
    """Fetch /api/heartbeat and return the parsed JSON, or empty dict on error."""
    import json
    try:
        with urllib.request.urlopen(HEARTBEAT_URL, timeout=3) as resp:
            return json.loads(resp.read())
    except (urllib.error.URLError, OSError, ValueError):
        return {}


def _format_uptime(seconds: float) -> str:
    """Format seconds into a human-readable uptime string."""
    if seconds < 60:
        return f"{int(seconds)}s"
    if seconds < 3600:
        return f"{int(seconds // 60)}m"
    hours = int(seconds // 3600)
    mins = int((seconds % 3600) // 60)
    return f"{hours}h {mins}m" if mins else f"{hours}h"


def _format_ago(ts: float) -> str:
    """Format a unix timestamp as 'X ago'."""
    import time
    diff = time.time() - ts
    if diff < 60:
        return f"{int(diff)}s ago"
    if diff < 3600:
        return f"{int(diff // 60)}m ago"
    return f"{int(diff // 3600)}h ago"


def get_service_statuses() -> list[ServiceStatus]:
    """Return the current status for each chatwire launchd service."""
    loaded_labels = _launchctl_list()
    web_responding = _healthz_ok()
    statuses = []
    for name in SERVICES:
        label = f"{LABEL_PREFIX}.{name}"
        loaded = label in loaded_labels
        responding = web_responding if name == "web" else False
        statuses.append(ServiceStatus(name=name, loaded=loaded, responding=responding))
    return statuses


def service_status_line(status: ServiceStatus) -> str:
    """Human-readable one-liner for a service status."""
    if status.name == "web":
        if status.loaded and status.responding:
            return f"{status.name}: running"
        elif status.loaded:
            return f"{status.name}: loaded (not responding)"
        else:
            return f"{status.name}: stopped"
    else:
        return f"{status.name}: {'running' if status.loaded else 'stopped'}"


def _restart_service(name: str) -> None:
    """Kick a launchd agent via launchctl kickstart -k."""
    if sys.platform != "darwin":
        return
    label = f"{LABEL_PREFIX}.{name}"
    try:
        subprocess.run(
            ["launchctl", "kickstart", "-k", f"gui/{_get_uid()}/{label}"],
            check=False,
            timeout=10,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired, OSError):
        pass


def _get_uid() -> int:
    """Return the current user's UID."""
    import os
    return os.getuid()


def _list_installed_plugins() -> list[str]:
    """Return the names of installed chatwire plugin packages.

    Scans importlib.metadata for distributions that declare a
    ``chatwire.integrations`` entry point.  Falls back to an empty list on
    any error so the toolbar still starts if metadata is unavailable.
    """
    try:
        from importlib.metadata import entry_points
        eps = entry_points(group="chatwire.integrations")
        return [ep.name for ep in eps]
    except Exception:
        return []


# ---------------------------------------------------------------------------
# rumps application — only available on macOS.
# ---------------------------------------------------------------------------

def _build_app() -> "rumps.App":  # noqa: F821 — runtime import
    """Construct and return the rumps App object (does not start the event loop)."""
    import rumps  # type: ignore[import]

    app = ChatwireToolbarApp()
    return app


class ChatwireToolbarApp:
    """Thin wrapper so we can instantiate/test the class without running the loop."""

    def __init__(self) -> None:
        import rumps  # type: ignore[import]

        self._rumps = rumps
        self._app = rumps.App(
            f"chatwire {_version.__version__}",
            title="⬡",   # placeholder title shown in menu bar
            quit_button=None,  # we add our own Quit at the bottom
        )
        self._build_menu()
        self._timer = rumps.Timer(self._refresh, REFRESH_INTERVAL)

    # ------------------------------------------------------------------
    # Menu construction
    # ------------------------------------------------------------------

    def _build_menu(self) -> None:
        rumps = self._rumps
        app = self._app

        # --- status header (non-clickable) ---
        self._status_item = rumps.MenuItem("chatwire — checking…")
        self._status_item.set_callback(None)

        # --- Open web UI ---
        open_item = rumps.MenuItem("Open web UI", callback=self._open_web)

        # --- Services submenu ---
        self._service_items: dict[str, rumps.MenuItem] = {}
        self._restart_items: dict[str, rumps.MenuItem] = {}
        services_menu = rumps.MenuItem("Services")
        for name in SERVICES:
            svc_label = rumps.MenuItem(f"{name}: …")
            svc_label.set_callback(None)
            restart_btn = rumps.MenuItem(
                f"Restart {name}",
                callback=self._make_restart_cb(name),
            )
            self._service_items[name] = svc_label
            self._restart_items[name] = restart_btn
            services_menu.add(svc_label)
            services_menu.add(restart_btn)
            services_menu.add(rumps.separator)
        self._services_menu = services_menu

        # --- Plugins submenu ---
        self._plugins_menu = rumps.MenuItem("Plugins")
        self._refresh_plugins_menu()

        # --- Info items (port, interfaces, uptime, last message) ---
        self._port_item = rumps.MenuItem("Port: …")
        self._port_item.set_callback(None)
        self._bind_item = rumps.MenuItem("Listening: …")
        self._bind_item.set_callback(None)
        self._uptime_item = rumps.MenuItem("Uptime: …")
        self._uptime_item.set_callback(None)
        self._last_msg_item = rumps.MenuItem("Last message: …")
        self._last_msg_item.set_callback(None)

        # --- Settings ---
        settings_item = rumps.MenuItem("Settings…", callback=self._open_settings)

        # --- Quit ---
        quit_item = rumps.MenuItem("Quit chatwire toolbar", callback=self._quit)

        app.menu = [
            self._status_item,
            self._port_item,
            self._bind_item,
            self._uptime_item,
            self._last_msg_item,
            rumps.separator,
            open_item,
            self._services_menu,
            self._plugins_menu,
            rumps.separator,
            settings_item,
            rumps.separator,
            quit_item,
        ]

    # ------------------------------------------------------------------
    # Refresh logic
    # ------------------------------------------------------------------

    def _refresh(self, _timer=None) -> None:
        """Update status items. Called by timer and on startup."""
        import time as _time

        statuses = get_service_statuses()
        all_running = all(s.loaded for s in statuses)
        web_ok = any(s.name == "web" and s.responding for s in statuses)

        # Menu bar title: solid C (healthy) or outline C (unhealthy)
        self._app.title = ICON_HEALTHY if web_ok else ICON_UNHEALTHY

        # Status header
        if web_ok:
            self._status_item.title = f"chatwire {_version.__version__} — running"
        elif all_running:
            self._status_item.title = f"chatwire {_version.__version__} — loaded"
        else:
            self._status_item.title = f"chatwire {_version.__version__} — stopped"

        # Per-service items
        for status in statuses:
            if status.name in self._service_items:
                self._service_items[status.name].title = service_status_line(status)

        # Info items from config + heartbeat
        try:
            import config as _cfg
            cfg = _cfg.load_config()
            web_cfg = cfg.get("web", {})
            port = web_cfg.get("port", 8723)
            bind = web_cfg.get("bind", "0.0.0.0")
            self._port_item.title = f"Port: {port}"
            self._bind_item.title = f"Listening: {bind}"
        except Exception:
            self._port_item.title = "Port: 8723"
            self._bind_item.title = "Listening: unknown"

        # Heartbeat info (uptime + last message)
        hb = _fetch_heartbeat()
        if hb.get("ok"):
            # Uptime: time since first heartbeat (approximate via process uptime)
            if not hasattr(self, '_started_at'):
                self._started_at = _time.time()
            uptime_s = _time.time() - self._started_at
            self._uptime_item.title = f"Up: {_format_uptime(uptime_s)}"

            last_hb = hb.get("last_heartbeat")
            if last_hb:
                self._last_msg_item.title = f"Last message: {_format_ago(last_hb)}"
            else:
                self._last_msg_item.title = "Last message: —"
        else:
            self._uptime_item.title = "Uptime: —"
            self._last_msg_item.title = "Last message: —"

        self._refresh_plugins_menu()

    def _refresh_plugins_menu(self) -> None:
        rumps = self._rumps
        plugins = _list_installed_plugins()
        menu = self._plugins_menu
        # Clear existing children
        for key in list(menu.keys()):
            del menu[key]
        if plugins:
            for p in plugins:
                item = rumps.MenuItem(p)
                item.set_callback(None)
                menu.add(item)
        else:
            no_plugins = rumps.MenuItem("No plugins installed")
            no_plugins.set_callback(None)
            menu.add(no_plugins)

    # ------------------------------------------------------------------
    # Callbacks
    # ------------------------------------------------------------------

    def _open_web(self, _) -> None:
        import webbrowser
        webbrowser.open(WEB_URL)

    def _open_settings(self, _) -> None:
        import webbrowser
        webbrowser.open(SETTINGS_URL)

    def _make_restart_cb(self, name: str):
        def _cb(_):
            _restart_service(name)
            # refresh after a short delay — the service needs a moment to load
            import threading
            threading.Timer(2.0, self._refresh).start()
        return _cb

    def _quit(self, _) -> None:
        self._rumps.quit_application()

    # ------------------------------------------------------------------
    # Entry point
    # ------------------------------------------------------------------

    def run(self) -> None:
        self._timer.start()
        self._refresh()
        self._app.run()


# ---------------------------------------------------------------------------
# Console script entry point
# ---------------------------------------------------------------------------

def main() -> None:
    if sys.platform != "darwin":
        sys.exit(
            "chatwire-toolbar requires macOS (rumps wraps AppKit via PyObjC)."
        )
    try:
        import rumps  # noqa: F401 — confirm import before building app
    except ImportError:
        sys.exit(
            "rumps is not installed. Run: pip install rumps\n"
            "(or reinstall chatwire: pipx install chatwire)"
        )
    app = ChatwireToolbarApp()
    app.run()


if __name__ == "__main__":
    main()
