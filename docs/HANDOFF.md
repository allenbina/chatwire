# Handoff — Phase 19: Plugin Management System

> Phase 18 bugs fixed. v1.12.0 on mbair. 144 Vitest, 15 E2E, 615 pytest.
> Plugin sandbox (tiers, SandboxedContext) already shipped in Phase 11.
> This phase builds the user-facing plugin management UI and lifecycle.

## Overview

Build the full plugin management experience:
1. Plugin page UI (VS Code / Notepad++ style)
2. Plugin settings isolation + inline config
3. Health monitoring + status indicators
4. Update checking + version badges
5. Marketplace browse + install flow
6. Log viewer with filtering + export
7. Logout icon on main screen

## Architecture

### Plugin storage
```
~/.chatwire/
  config.json              ← app config (password, self handles, etc.)
  plugins/
    <plugin-name>/
      config.json          ← plugin-specific settings (isolated)
      state.json           ← health data (last run, error count)
  read_state.db            ← conversation read tracking
  chatwire.jsonl           ← structured app logs
  plugin-audit.jsonl       ← security audit log (already exists)
```

Each plugin can only access its own `plugins/<name>/` directory.
SandboxedContext enforces this.

### Plugin manifest (in plugin's Python package)
```python
class MyPlugin(Integration):
    NAME = "my-plugin"
    TIER = "notify"
    VERSION = "1.0.0"
    MIN_SDK = "1.12.0"
    MAX_SDK = "2.0.0"
    ICON = "bell"                    # lucide icon name, or emoji
    DISPLAY_NAME = "My Plugin"
    DESCRIPTION = "Does cool things"
    TAGS = ["notify", "push"]
    SETTINGS_SCHEMA = {
        "api_url": {"type": "text", "label": "API URL", "required": True},
        "enabled": {"type": "toggle", "label": "Enabled", "default": False},
    }
```

### Health tracking
```json
// ~/.chatwire/plugins/<name>/state.json
{
  "last_run": "2026-05-10T16:42:31Z",
  "last_success": "2026-05-10T16:42:31Z",
  "last_error": null,
  "errors_24h": 0,
  "total_runs": 1847,
  "status": "healthy"          // healthy | degraded | failing
}
```

Status derived from:
- healthy: 0 errors in 24h
- degraded: 1-5 errors in 24h
- failing: 5+ errors in 24h OR last 3 consecutive runs failed

## Chunks

### Chunk 1: Plugin settings isolation + health tracking

1. **Create `plugin_state.py`** (alongside bridge.py):
   - `plugin_config_dir(name)` → `~/.chatwire/plugins/<name>/`
   - `load_plugin_config(name)` → reads plugin's config.json
   - `save_plugin_config(name, data)` → writes plugin's config.json
   - `record_plugin_run(name, success, error_msg=None)` → updates state.json
   - `get_plugin_health(name)` → returns status + stats from state.json
   - `get_all_plugin_health()` → returns health for all installed plugins

2. **Update bridge.py**:
   - After each `on_inbound` / `on_notify` / `on_official_message` call,
     wrap in try/except and call `record_plugin_run(name, success, error)`
   - Pass plugin config dir to SandboxedContext so plugins can read their
     own config via `self._ctx.plugin_config`

3. **Add API endpoints** in `web/api_ui.py`:
   - `GET /api/ui/plugins` — list installed plugins with health, tier, settings schema
   - `GET /api/ui/plugins/<name>/config` — get plugin config
   - `POST /api/ui/plugins/<name>/config` — save plugin config
   - `POST /api/ui/plugins/<name>/enable` — enable plugin
   - `POST /api/ui/plugins/<name>/disable` — disable plugin
   - `GET /api/ui/plugins/marketplace` — fetch registry (already exists in registry.py)

4. Run: `pytest --tb=short -q`
   Commit. Push.

### Chunk 2: Plugin management UI — installed section

1. **Create `web/frontend/src/pages/PluginsPage.tsx`**:
   - Route: `/plugins` (add to App.tsx, lazy-loaded)
   - Top section: **Installed Plugins** (non-scrollable)
   - Each plugin row:
     - Icon (lucide icon from manifest, or first-letter fallback)
     - Plugin name + description
     - Tier badge (🟢 ui / 🟡 notify / ⚡ action / 🔵 official)
     - Health dot (green / yellow / red)
     - Status text: "✓ Connected" / "⚠️ Setup required" / "❌ Error: ..."
     - [Disable] / [Enable] button
     - [Remove] button
     - Update badge: ↑ arrow if newer version available
   - Each row is an accordion — expand to show inline settings form
   - Settings form generated from plugin's SETTINGS_SCHEMA:
     - `text` → Input field
     - `password` → Password input
     - `toggle` → Switch
     - `select` → Dropdown
     - `textarea` → Textarea
     - [Save] button per plugin
   - Plugins with missing required settings show ⚠️ badge

2. **Add link to Plugins page**:
   - Sidebar footer: "Settings | Plugins"
   - Or within Settings as a prominent link/section

3. Run: `npm run build && npm test -- --run`
   Commit. Push.

### Chunk 3: Marketplace browse + install flow

1. **Bottom section of PluginsPage**: **Browse Marketplace**
   - Search text input for filtering by name/description
   - Tag filter buttons: notify, action, theme, color, ui, bridge
   - Scrollable list of available plugins from registry
   - Each row: icon, name, tier badge, description, [Install] button
   - Already-installed plugins show "Installed ✓" instead of Install button

2. **Install flow** — when [Install] is clicked:
   - Show progress overlay with steps:
     ```
     ☐ Downloading package...
     ☐ Verifying signature...
     ☐ Installing dependencies...
     ☐ Registering plugin...
     ```
   - Each step gets ✓ as it completes
   - Backend endpoint: `POST /api/ui/plugins/install` with `{package_name}`
   - Backend runs: `pip install <package>` in the chatwire venv
   - On success: plugin appears in Installed section (disabled, ⚠️ if needs config)
   - On failure: show error, offer retry
   - **No forced config** — plugin sits disabled until user configures and enables

3. **Uninstall**: `DELETE /api/ui/plugins/<name>`
   - Backend: `pip uninstall -y <package>`, remove `~/.chatwire/plugins/<name>/`
   - Confirm dialog: "Remove plugin and its settings?"

4. Run: `npm run build && npm test -- --run`
   Commit. Push.

### Chunk 4: Update checking + SDK version compat

1. **Update check** on app start + daily:
   - Compare installed plugin versions against registry
   - Store latest check result in `~/.chatwire/plugin-updates.json`
   - API: `GET /api/ui/plugins/updates` → list of plugins with available updates

2. **Update badge**: ↑ on plugin icon in the installed list
   - Click → runs `pip install --upgrade <package>`
   - Shows same progress overlay as install

3. **SDK version check**:
   - On chatwire upgrade, check each plugin's MIN_SDK / MAX_SDK
   - If outside range, show warning: "Plugin X may not be compatible with
     this version of chatwire"
   - Don't prevent loading — just warn

4. Run tests. Commit. Push.

### Chunk 5: Log viewer

1. **Backend structured logging**:
   - Create `web/log_stream.py`:
     - All log output goes to `~/.chatwire/chatwire.jsonl`
     - Each line: `{"ts": "...", "source": "core|<plugin>", "level": "info|warn|error", "msg": "..."}`
     - Auto-rotate at 10MB
   - Update bridge.py to use structured logger for all events
   - Update each integration to log through the structured logger

2. **SSE endpoint**: `GET /api/ui/logs/stream?source=all&level=warn`
   - Streams new log lines as SSE events
   - Filterable by source and level

3. **History endpoint**: `GET /api/ui/logs?since=<ts>&limit=100&source=&level=`
   - Returns recent log lines as JSON array

4. **Frontend `LogsPage.tsx`**:
   - Route: `/logs` (add to App.tsx, lazy-loaded)
   - Filter bar: source dropdown (All / Core / each plugin), level dropdown
   - Search text input
   - Log lines in a virtualised list (reuse @tanstack/react-virtual)
   - Pause button (stops auto-scroll, keeps receiving)
   - Export button → downloads as .log or .json
   - Auto-scroll follows latest unless user scrolls up

5. **Link from sidebar footer**: "Settings | Plugins | Logs"

6. Run tests. Commit. Push.

### Chunk 6: Logout icon + final deploy

1. **Logout icon** (#45):
   - Check if password is set: `GET /api/ui/auth/has-password`
   - If yes, show small `LogOut` icon from lucide in sidebar footer
   - Click → `GET /logout`
   - If no password, don't show the icon

2. **Final test suite**: `npm run build && npm test -- --run && pytest --tb=short -q`

3. **Deploy to mbair**:
   ```bash
   SITE="/Users/allen/.local/pipx/venvs/chatwire/lib/python3.14/site-packages/web"
   ssh mbair "rm -rf $SITE/frontend/dist"
   scp -r web/frontend/dist mbair:"$SITE/frontend/dist"
   scp web/main.py mbair:"$SITE/main.py"
   scp web/api_ui.py mbair:"$SITE/api_ui.py"
   ssh mbair "find $SITE -name __pycache__ -exec rm -rf {} + 2>/dev/null; true"
   ssh mbair "/bin/launchctl kickstart -k gui/501/dev.chatwire.web"
   ssh mbair "/usr/bin/curl -sf localhost:8723/healthz"
   ```

4. **Notify**:
   ```bash
   curl -s -d "Phase 19 complete — plugin management UI, marketplace, health, logs, logout icon" ntfy.sh/p9SKpYzY70LlyK1N
   ```

## 1. State

- **mbair**: v1.12.0 deployed and healthy.
- **Tests**: 144 Vitest, 15 E2E, 615 pytest. All green.

## 2. Task list

- [x] Chunk 1: Plugin settings isolation + health tracking (backend)
- [x] Chunk 2: Plugin management UI — installed section (frontend)
- [x] Chunk 3: Marketplace browse + install flow
- [ ] Chunk 4: Update checking + SDK version compat
- [ ] Chunk 5: Log viewer (backend + frontend)
- [ ] Chunk 6: Logout icon + final deploy

## 3. Follow-ups (not in this phase)

- #20 Automation engine + #28 trigger grammar
- #27 MQTT output
- #23 Data exposure warning
- #37 Theme picker dropdowns
- #38 Photo CDN
- #39 Full semantic color picker
- #40 CSS library evaluation
- #41 Demo app
- #42 Visual polish pass
- #43 Downloadable theme packages
- #44 Apprise notification plugin
- #14, #15 Theme plugin registration, per-theme CSS
- #36 Pinnable settings
- #21, #22 Documentation
- #24 Discord server
- #1 Mac DMG
- #2 Custom marketplaces

## 6. Next prompt

```
Read docs/HANDOFF.md in full. This is your state file.

STATE: Phase 19 — Plugin Management System.
  v1.12.0 on mbair. 144 Vitest, 15 E2E, 615 pytest — all green.
  Chunks 1–3 committed and pushed. Next: Chunk 4.

KNOWN BUG to fix first:
  In web/frontend/src/pages/PluginsPage.tsx, InstallOverlay (around line 555)
  uses `useState(() => { fetch(...) })` to fire the install fetch.
  This should be `useEffect(() => { fetch(...) }, [packageName])`.
  Add `useEffect` to the React import at line 10 and fix the call.

PRIORITY: Chunk 4 — Update checking + SDK version compat.
  See §Chunks Chunk 4 for full spec.

STEP 1: Update check on app start + daily
  Compare installed plugin versions against registry.
  Store result in ~/.chatwire/plugin-updates.json.
  API: GET /api/ui/plugins/updates

STEP 2: Update badge in PluginsPage
  ↑ arrow on plugin row if update available.
  Click → pip install --upgrade <package>, same InstallOverlay.

STEP 3: SDK version check
  On chatwire start, check each plugin's MIN_SDK / MAX_SDK against
  current chatwire version. Warn in health status if out of range.
  Do not block loading — just flag in the UI.

STEP 4: npm run build && npm test -- --run && pytest --tb=short -q
  Fix failures. Commit when green. Push.
  notify: curl -s -d "Phase 19 Chunk 4 complete — update checking" ntfy.sh/p9SKpYzY70LlyK1N

Then continue to Chunks 5–6 in order. Read each spec before starting.

After EACH chunk — commit, push, and notify:
  curl -s -d "Phase 19 Chunk N complete — <summary>" ntfy.sh/p9SKpYzY70LlyK1N

The loop script auto-deploys frontend dist to mbair after each session.
```
