# Handoff — Plugin System (6 chunks)

> Add plugin settings framework to web UI. Ship ntfy, favorites, and stats
> plugins. Plugins get auto-generated accordion sections in Settings from
> their JSON Schema.

## 1. State as of 2026-05-08

- **PyPI**: chatwire 1.0.0 live.
- **mbair**: running 1.0.0, healthz green (port 8723).
- **Tests**: 168, all green.
- **Backend plugin system**: solid — `chatwire.integrations` entry points,
  `SETTINGS_SCHEMA` validation, `BridgeContext` Protocol. Discovery in
  `bridge.py:_discover_integration_classes()`. Three built-ins: web, webhook,
  telegram (extracted to chatwire-telegram).
- **ntfy plugin**: `chatwire-ntfy` 0.1.0 at github.com/allenbina/chatwire-ntfy.
  Installed in mbair's chatwire venv. Entry point verified. Supports ntfy.sh +
  self-hosted, notify_mode filter (all/whitelist_only), auth_token, include_body.
- **Web UI plugin support**: accordion sections auto-generated from installed
  plugins' SETTINGS_SCHEMA. Toggle + per-field save routes working.
- **Favorites**: shipped (c72f834). `web.favorites` list in config.json.
  Favorites sorted to top of sidebar; gold star SVG badge on avatar.
  Settings → Favorites accordion: add by handle/contact name, remove per item.
  OOB htmx swap updates sidebar + favorites list simultaneously.
- **GitHub Sponsors**: `.github/FUNDING.yml` + `pyproject.toml` Sponsor URL
  committed (42b5d36).
- **Stats plugin**: shipped (8a22e12). `integrations/stats/__init__.py` —
  `StatsIntegration` (NAME="stats", web-only no-op). `GET /plugins/stats/report`
  in `web/main.py` runs 5 SQL queries against chat.db snapshot (top contacts,
  hour-of-day, day-of-week, sent/received, top groups) and renders a
  self-contained Tailwind+htmx HTML page with CSS-only bar charts and heatmap
  cells. Settings plugin section shows "View stats →" link. Privacy note at top.

## 2. Architecture decisions (locked in)

- **Plugin settings**: auto-generated from `SETTINGS_SCHEMA` JSON Schema.
  Each schema property's `title`, `description`, `enum`, `default`, and
  `x-ui-*` extensions drive the form rendering.
- **Plugin placement**: additional accordion sections in Settings, below
  core sections (Self handles, Whitelist, Password, Appearance), separated
  by a "Plugins" divider.
- **Plugin discovery in web**: `importlib.metadata.entry_points` +
  `integrations/` directory scan (same logic as `bridge.py` but in web
  context).
- **Favorites star**: gold star SVG overlaid on bottom-right of avatar in
  sidebar.
- **Stats**: built-in integration in `integrations/stats/`. All local, no
  telemetry. CSS-only charts for v1.
- **Settings footer**: version + "Report a bug" link + "Sponsor" link at
  bottom of settings.

## 3. Task list

1. ☑ Plugin settings framework — extend base.py, add web discovery, auto-
   render template, add API routes (toggle, settings, browse)
2. ☑ Browse plugins page + settings footer (version, bug report, sponsor)
   (Done as part of chunk 1: footer in _settings.html, browse page created)
3. ☑ ntfy plugin — `chatwire-ntfy` repo created, pushed to GitHub, entry point
   `ntfy = "chatwire_ntfy:NtfyIntegration"` verified on mbair. 168 tests pass.
4. ☑ Favorites (config list, sidebar sort, star badge, settings UI)
5. ☑ Stats plugin (built-in, SQL queries, HTML report, settings section)
6. ☐ Deploy + version bump

## 4. Follow-ups (future, not this handoff)

- REST API plugin (FastAPI sub-app, API key auth, rate limiting)
- Export plugin (JSON/TXT/CSV, photos as ZIP)
- Custom CSS textarea in Appearance settings
- Telegram onboarding via settings accordion (reuse wizard code)
- Web notification improvements (rich/sender-only/private detail levels)
- Notification contact picker (bookmark icons, hiatus timers)
- MCP plugin (expose chatwire as MCP tools)
- XMPP relay (similar to telegram)
- Tinfoil hat (AES-256-GCM with shared passphrase)
- Media improvements (gallery view, thumbnail size setting)
- Mac toolbar icon (rumps library, negative priority)

## 5. Chunks

### Chunk 1: Plugin settings framework

**Goal**: Installed plugins automatically get accordion sections in Settings.

**Files to modify**:
- `integrations/base.py` — add optional `DISPLAY_NAME`, `DESCRIPTION`, `ICON`
  class vars to the Integration Protocol docstring/examples (NOT to the
  Protocol itself — optional attrs can't be in runtime_checkable Protocols).
  Add a helper `integration_ui_meta(cls)` that reads these with defaults.
- `web/main.py` — add `_installed_plugins()` function that discovers plugins
  via `importlib.metadata.entry_points(group="chatwire.integrations")` +
  `integrations/` dir scan. Add routes:
  - `POST /api/plugins/{name}/toggle` — flip `enabled` in config.json
  - `POST /api/plugins/{name}/settings` — update field values
  - `GET /plugins/browse` — render browse page (chunk 2)
  Add `plugins` to the settings template context.
- `web/templates/_settings.html` — after core accordion sections, add
  "Plugins" divider + loop over `plugins` list, rendering accordion sections.
  Each section: enable toggle + auto-generated form fields from schema.
- `web/templates/_plugin_settings.html` — NEW partial. Receives a plugin
  dict (name, schema, config). Iterates schema properties and renders:
  - `boolean` → Flowbite toggle switch
  - `string` → text input (or `type="password"` if `x-ui-type: password`)
  - `string` + `enum` → `<select>` dropdown
  - `integer`/`number` → number input with min/max from schema
  - Each field: label from `title`, help text from `description`,
    value from plugin config, placeholder from `x-ui-placeholder`
  - All fields POST to `/api/plugins/{name}/settings` on change via htmx

**Schema field rendering rules**:
```
type=boolean                    → toggle switch
type=string                     → <input type="text">
type=string + x-ui-type=password → <input type="password">
type=string + enum=[...]        → <select> with options
type=integer/number             → <input type="number" min= max=>
```

**Verify**: `pytest` passes. The webhook integration (already installed)
appears as an accordion section in Settings with its fields rendered. Toggle
enable/disable works and persists to config.json.

---

### Chunk 2: Browse plugins page + settings footer

**Goal**: "Browse available plugins" link + version/bug-report/sponsor footer.

**Files**:
- `web/templates/_plugins_browse.html` — NEW. Page listing all known plugins:
  ntfy, stats, favorites, telegram, webhook, REST API, export. For each:
  name, icon/emoji, description, install command (`pipx inject chatwire
  chatwire-<name>`), "Installed" badge if detected. Built-ins marked as
  "Built-in (no install needed)".
- `web/templates/_settings.html` — add footer below the accordion:
  ```
  chatwire v1.0.0 · Report a bug · ♡ Sponsor
  ```
  Version from `_version.py`, bug link to GitHub issues, sponsor to
  `https://github.com/sponsors/allenbina`.
- `web/main.py` — route `GET /plugins/browse` renders `_plugins_browse.html`
  into `#main`. Pass installed plugin names set for badge logic.

**Verify**: Settings page shows footer. "Browse available plugins" link works.
Browse page shows plugin catalog.

---

### Chunk 3: ntfy plugin

**Goal**: Ship `chatwire-ntfy` as a separate pip package.

**New repo**: `~/git/chatwire-ntfy/`

**Files**:
- `chatwire_ntfy/__init__.py` — `NtfyIntegration` class:
  - `NAME = "ntfy"`
  - `DISPLAY_NAME = "ntfy notifications"`
  - `DESCRIPTION = "Push notifications via ntfy.sh or self-hosted ntfy"`
  - `ICON = "🔔"`
  - `SETTINGS_SCHEMA` with: enabled, server_url, topic, auth_token
    (x-ui-type=password), notify_mode (enum: all/whitelist_only),
    include_body (boolean)
  - `start()`: store ctx, create httpx.AsyncClient
  - `stop()`: close client
  - `on_inbound()`: skip is_from_me, check notify_mode filter, POST to
    ntfy with title=contact name, body=text or "New message"
- `pyproject.toml`:
  - `[project.entry-points."chatwire.integrations"]`
  - `ntfy = "chatwire_ntfy:NtfyIntegration"`
  - dependency: `chatwire>=0.7.0`

**Test**: Install into chatwire's pipx venv on mbair, configure in
config.json, send a test message, verify ntfy notification arrives.

**Verify**: Plugin appears in Settings accordion. Toggle works. Fields
render. Notifications fire on inbound messages.

---

### Chunk 4: Favorites

**Goal**: Pin contacts to top of sidebar with gold star badge.

**Files**:
- `web/main.py`:
  - Read `web.favorites` list from config (default empty)
  - In conversation list route: sort favorites first (preserve recency
    within), mark each conversation dict with `is_favorite: True/False`
  - `POST /api/favorites/add` — add handle/chat to favorites list in
    config.json, return updated conversation list
  - `POST /api/favorites/remove` — remove from favorites
- `web/templates/_conversations.html`:
  - Avatar wrapper becomes `<div class="relative">` for star overlay
  - If `is_favorite`: gold star SVG `absolute -bottom-0.5 -right-0.5 w-4 h-4
    text-yellow-400 fill-current` on avatar
- `web/templates/_settings.html` (or auto-render if favorites is registered
  as a built-in integration):
  - Favorites section: whitelist-style input + Add button + list with
    remove buttons. Reuse contact autocomplete datalist.

**Verify**: Add a favorite in settings. Sidebar shows star on avatar.
Favorite pinned to top. Remove favorite, star disappears.

---

### Chunk 5: Stats plugin

**Goal**: Built-in stats page with messaging analytics.

**Files**:
- `integrations/stats/__init__.py` — NEW. `StatsIntegration` class:
  - Built-in, `NAME = "stats"`, `DISPLAY_NAME = "Message statistics"`
  - `ICON = "📊"`
  - `SETTINGS_SCHEMA`: enabled (bool), date_range (enum: 30d/90d/365d/all)
  - `start()`/`stop()`: no-op (web-only, no background tasks)
  - `on_inbound()`: no-op
- `web/main.py`:
  - `GET /plugins/stats/report` — generates stats HTML page
  - SQL queries against chat.db snapshot:
    - Top 10 most-texted contacts (bar chart)
    - Messages by hour heatmap (hour × day-of-week)
    - Weekend vs weekday, AM vs PM breakdown
    - Group chat activity (most chatty members)
    - Response time averages
    - Longest gaps per contact
  - Each stat: query → rows → pass to template
- `web/templates/_stats_report.html` — NEW. Self-contained HTML page:
  - Tailwind CDN inline for styling
  - CSS-only bar charts (div widths as percentages)
  - Heatmap as a grid of colored cells
  - Each section: title + chart/table + summary text
  - Privacy note at top: "All stats computed locally from your Messages
    database. No data leaves this machine."
  - "Generate stats" button in plugin's settings section links here

**Verify**: Navigate to stats page. Charts render with real data from
chat.db. Date range filter works. Page is self-contained (can save as HTML).

---

### Chunk 6: Deploy + version bump

**Goal**: Ship everything to mbair, bump version.

**Files**:
- `_version.py` — bump to 1.1.0
- Tag, push, wait for PyPI
- Deploy to mbair: `pipx inject chatwire chatwire-ntfy` (for ntfy plugin)
- `pip install --force-reinstall` for core
- Kill + restart web process
- healthz check
- Brew tap update

**Verify**: Full app works. Settings shows plugin sections. ntfy fires.
Favorites pin. Stats generates. 168+ tests pass.

## 6. Next prompt

```
Start chunk 6: Deploy + version bump.

All code changes are done and pushed to origin main. mbair is currently
running chatwire 1.0.0. The goal is to bump to 1.1.0, ship to PyPI, deploy
to mbair, and verify.

Steps to perform in /home/mediafront/git/chatwire:

1. Bump version
   - Edit _version.py: change __version__ = "1.0.0" → __version__ = "1.1.0"
   - Commit: git add _version.py && git commit -m "chore: bump version to 1.1.0"
   - Tag: git tag v1.1.0
   - Push commit + tag: git push origin main && git push origin v1.1.0
   - GitHub Actions will build and publish to PyPI automatically on the tag push.

2. Wait for PyPI
   - Poll until the package is available:
     curl -sf "https://pypi.org/pypi/chatwire/1.1.0/json" | python3 -c "import sys,json; print(json.load(sys.stdin)['info']['version'])"
   - Retry every 30s, up to ~3 minutes. If not live after 3 min, check GH Actions.

3. Deploy to mbair
   - Upgrade core:
     ssh mbair "~/.local/pipx/venvs/chatwire/bin/python -m pip install --no-cache-dir --index-url https://pypi.org/simple/ chatwire==1.1.0"
   - Verify installed version:
     ssh mbair "~/.local/pipx/venvs/chatwire/bin/python -c 'import _version; print(_version.__version__)'"
   - Restart all three services:
     ssh mbair "/bin/launchctl kickstart -k gui/501/dev.chatwire.bridge && /bin/launchctl kickstart -k gui/501/dev.chatwire.web && /bin/launchctl kickstart -k gui/501/dev.chatwire.keepawake"
   - Health check (retry up to 3×, 5s apart):
     ssh mbair "/usr/bin/curl -sf localhost:8723/healthz"
   - Verify release version matches:
     ssh mbair "/usr/bin/curl -sf localhost:8723/version"

4. Brew tap update
   - On plinux, clone or pull github.com/allenbina/homebrew-tap
   - Edit the chatwire formula: update version string and sha256
     (get sha256 from: curl -sL https://files.pythonhosted.org/packages/... | sha256sum
      or from the PyPI JSON: .urls[].digests.sha256 where packagetype=="sdist")
   - Commit and push the tap formula.

5. Update HANDOFF.md
   - §1: mark mbair on 1.1.0, all chunks complete
   - §3: mark chunk 6 done (☑)
   - §6: write "All chunks complete. No follow-up session needed."
   - Commit and push.

Visual QA (screenshots) requires mbair GUI — skip and note as skipped in HANDOFF.md.
```

## 7. Verbatim opening prompt for next session

Read docs/HANDOFF.md. Pick the task from §6. Implement it fully. Run
`python3 -m pytest` — all tests must pass. Commit and push to main. Then
rewrite §6 with the next chunk's prompt (so the loop chains). If all tasks
in §3 are done, write "All chunks complete. No follow-up session needed."
in §6 and §7.
