# Handoff — Wave 2: Infrastructure + Security (7 chunks)

> Plugin security, marketplace, update system, transform pipeline, doctor
> check, wizard cleanup, and uninstall script.

## 1. State as of 2026-05-08 (updated after chunk 3)

- **PyPI**: chatwire 1.1.0 live.
- **mbair**: running 1.1.0, healthz green (port 8723). All services restarted.
- **Tests**: 168, all green.
- **Backend plugin system**: solid — `chatwire.integrations` entry points,
  `SETTINGS_SCHEMA` validation, `BridgeContext` Protocol. Discovery in
  `bridge.py:_discover_integration_classes()`. Three built-ins: web, webhook,
  telegram (extracted to chatwire-telegram).
- **ntfy plugin**: `chatwire-ntfy` 0.1.0 at github.com/allenbina/chatwire-ntfy.
  Installed in mbair's chatwire venv. Entry point verified.
- **Web UI plugin support**: accordion sections auto-generated from installed
  plugins' SETTINGS_SCHEMA. Toggle + per-field save routes working.
- **Favorites**: shipped. Gold star badge, sidebar sort, settings management.
- **Stats plugin**: shipped. Built-in, SQL queries, CSS-only charts.
- **Settings footer**: version + bug report + sponsor links.
- **Link previews**: shipped (44cb60b). pluginPayloadAttachment cards.
- **Unread count**: shipped (c42f7cc). Title badge on inbound.
- **Attachment preview**: shipped (0458cf7). Thumbnail + cancel button.
- **Plugin settings UX**: fields hidden when disabled (9aebe7f).
- **Loop watchdog**: shipped (123ca6c). Timeout + doctor recovery.
- **Wizard cleanup** (chunk 1): Telegram step removed from setup wizard (0223ab8).
  Flow is now: permissions → identity → whitelist → security → done.
  Telegram onboarding lives in the plugin's Settings accordion.
- **chatwire doctor** (chunk 2): `chatwire doctor` CLI subcommand fully
  implemented (f161d77). Six checks: macOS version, Python ≥3.10, Full Disk
  Access, Automation→Messages, pipx, sips. ANSI color output. Exit 1 on
  critical failures (FDA/Automation). New `web/probes.py` module (FastAPI-free)
  holds `probe_fda()`, `probe_automation()`, `preflight_warnings()` — shared by
  CLI, wizard, and tests. Wizard permissions step shows pre-flight banner for
  environment warnings. 24 new tests; 192 total, all green.
- **Plugin signature verification** (chunk 3): Ed25519 signing gate shipped
  (ef4e7b2). New `verify.py` — `verify_plugin(dist_name)` raises
  `PluginNotTrusted` for unsigned/tampered/missing packages. Public key baked
  in (`NBYf1ow8qExZtCren5TsQXMEEIyIXtdfX6ZRCmb5EuY=`); private key held
  offline by Allen. `bridge.py:_discover_integration_classes()` calls
  `verify_plugin()` for every pip-installed entry-point plugin before loading
  its code — unsigned plugins are warned and skipped. `cryptography>=2.6` added
  to dependencies. `scripts/gen_signing_key.py` helper: `--keygen` for a new
  pair, `--sign <dist> <version>` to produce CHATWIRE_SIGNATURE content.
  `CHATWIRE_TRUST_UNSIGNED=1` bypasses all checks (dev only). 19 new tests;
  211 total, all green. Built-ins (integrations/ directory scan) are trusted
  by construction and bypass the check.

## 2. Architecture decisions (locked in)

- **Plugin settings**: auto-generated from `SETTINGS_SCHEMA` JSON Schema.
  Each schema property's `title`, `description`, `enum`, `default`, and
  `x-ui-*` extensions drive the form rendering.
- **Plugin placement**: additional accordion sections in Settings, below
  core sections, separated by a "Plugins" divider.
- **Plugin discovery**: `importlib.metadata.entry_points` +
  `integrations/` directory scan.
- **Plugin distribution tiers**: built-in (ships with chatwire), official
  (signed, our PyPI), community (registry-listed), custom (user's risk).
  Signature verification gates community and custom installs.

## 3. Task list

1. [x] Remove Telegram from setup wizard — move to plugin settings (0223ab8)
2. [x] Pre-flight system check (`chatwire doctor`) — verify FDA, Python,
   sips, pipx before wizard runs (f161d77)
3. [x] Plugin signature verification — Ed25519 signing, baked-in public key,
   refuse unsigned by default (ef4e7b2)
4. [ ] Plugin marketplace — community registry (`plugins.json` in
   `chatwire-plugins` repo), custom install (URL/PyPI name), browse page
   sections (Official / Community / Custom). Depends on #3.
5. [ ] Plugin update system — PyPI version check (cached 24h), update
   banner on plugin accordion, in-app `pipx inject --force`. Depends on #3.
6. [ ] Message transform pipeline — `transform_inbound()` /
   `transform_outbound()` optional methods on Integration Protocol,
   `TRANSFORM_SCOPE` control, called in bridge relay loop
7. [ ] Uninstall script — `scripts/uninstall.sh` and/or `chatwire uninstall`
   CLI subcommand, stops services, removes files, lists what it can't remove

## 4. Follow-ups (future, not this handoff)

- REST API plugin (FastAPI sub-app, API key auth, rate limiting)
- Export plugin (JSON/TXT/CSV, photos as ZIP)
- Custom CSS textarea in Appearance settings
- Web notification improvements (rich/sender-only/private detail levels)
- Notification contact picker (bookmark icons, hiatus timers)
- MCP plugin (expose chatwire as MCP tools)
- XMPP relay (similar to telegram)
- Tinfoil hat (AES-256-GCM with shared passphrase)
- Autorespond (away message with aggressive safeguards)
- Media improvements (gallery view, thumbnail size setting, lightbox)
- Message load count setting (configurable HISTORY_LIMIT)
- Advanced settings (port, bind, services, proxy headers, keepawake toggle)
- Popout messages plugin (YouTube-style pop-out conversation window)
- Home Assistant plugin MVP (keyword -> HA service call)
- Android PWA manifest + badge
- Bad word filter + category filtering (needs transform pipeline)
- Mac toolbar icon (rumps library, negative priority)
- Onboarding documentation (needs screenshots from Allen)
- Plugin READMEs
- Licensing / attribution (About section in settings)
- Telegram onboarding via settings accordion

## 5. Chunks

### Chunk 1: Remove Telegram from setup wizard

**Goal**: The setup wizard should not include a Telegram step. Telegram
onboarding belongs in the Telegram plugin's settings section.

**Steps**:
- Read `web/setup_wizard.py` to understand the wizard step flow.
- Remove the telegram step from the wizard step list/routing.
- Remove or archive the telegram wizard template(s).
- Update any step numbering or "next"/"back" navigation affected.
- Wizard flow after: permissions -> identity -> whitelist -> security -> done.
- Run `pytest` to verify nothing breaks.
- Commit with a clear message.

**Verify**: Wizard runs start to finish without a Telegram step. Tests pass.

---

### Chunk 2: Pre-flight system check (`chatwire doctor`)

**Goal**: `chatwire doctor` CLI subcommand that verifies the system is ready.

**Checks**:
- macOS version (whatever chat.db schema we depend on)
- Python version (3.8+ floor or whatever pyproject.toml requires)
- Full Disk Access (probe ~/Library/Messages/chat.db readability)
- Automation permission (probe AppleScript Messages.app access)
- `pipx` installed
- `sips` available (thumbnail generation)

**Output**: green checkmarks for passing, red X with "how to fix" for failures.
Block wizard entry if critical checks fail.

**Files**: `chatwire_cli.py` (new `doctor` subcommand), optionally call from
`web/setup_wizard.py` before step 1.

**Verify**: Run `chatwire doctor` on plinux (will fail macOS checks —
that's expected). Tests pass.

---

### Chunk 3: Plugin signature verification

**Goal**: Verify plugin package integrity before loading. Ed25519 signatures.

**Design**:
- Generate an Ed25519 keypair. Private key stays with Allen (used during
  plugin publish). Public key ships baked into chatwire core.
- At bridge startup: when loading entry points in
  `bridge.py:_discover_integration_classes()`, verify each plugin package's
  signature against the trusted public key.
- Unsigned plugins: refuse to load by default. Clear error message:
  "Plugin X is unsigned. Run with --trust-unsigned to override."
- Uses `cryptography` library for Ed25519.

**Files**:
- NEW `verify.py` module — signature verification logic
- `bridge.py` — call verify in `_discover_integration_classes()`
- `pyproject.toml` — add `cryptography` dependency, embed public key
  or store in a known location

**Key generation**: Generate a keypair, store public key in the repo
(e.g., `chatwire/signing_key.pub`). Private key instructions for Allen
in a comment or README note.

**Verify**: Bridge refuses to load an unsigned test plugin. Bridge loads
a signed plugin. `--trust-unsigned` flag bypasses check. Tests pass.

---

### Chunk 4: Plugin marketplace

**Goal**: Community registry + custom install in the browse page.

**Depends on**: Chunk 3 (signature verification must be in place).

**Design**:
- Browse page gets three sections: Official / Community / Custom install.
- Community registry: JSON file fetched from
  `allenbina/chatwire-plugins` repo (`plugins.json`).
- Custom install: text input for PyPI package name or GitHub URL.
  POST triggers `pipx inject chatwire <package>`. Strongest warnings
  for unsigned packages.
- Community plugins show "Community" badge + warning if unsigned.

**Files**:
- `web/templates/_plugins_browse.html` — add sections
- `web/main.py` — route for install, fetch registry JSON
- Create `chatwire-plugins` registry repo with initial `plugins.json`

**Verify**: Browse page shows sections. Install from PyPI works.
Unsigned warning appears for community plugins. Tests pass.

---

### Chunk 5: Plugin update system

**Goal**: Check for updates, show banners, in-app update.

**Depends on**: Chunk 3 (signature verification).

**Design**:
- On settings page load: check PyPI for latest version of each installed
  plugin (async, cached 24h).
- If newer version exists: show banner on plugin accordion section:
  "Update available: v0.1.0 -> v0.2.0"
- Banner actions: Update now / Remind later / Dismiss
- "Update now" triggers `pipx inject --force chatwire <package>` via POST.
- Core chatwire updates: show in settings footer:
  "chatwire v1.1.0 (v1.2.0 available)"

**Files**:
- `web/main.py` — version check route (GET PyPI JSON API), update route
- `web/templates/_settings.html` or plugin template — update banner markup
- JS for dismiss/remind-later (localStorage)

**Verify**: Plugin with outdated version shows update banner. Update button
works. Core version check works. Tests pass.

---

### Chunk 6: Message transform pipeline

**Goal**: First-class support for plugins that modify messages before rendering.

**Design**:
New optional methods on Integration Protocol (`integrations/base.py`):

```python
def transform_inbound(self, text: str, context: dict) -> str:
    """Modify inbound message text before integrations render it."""

def transform_outbound(self, text: str, target: SendTarget) -> str:
    """Modify outbound text before sending via iMessage."""
```

Scope control via optional class variable:
```python
TRANSFORM_SCOPE = "all"     # default: all surfaces
TRANSFORM_SCOPE = "web"     # web UI only
TRANSFORM_SCOPE = ["web", "telegram"]  # specific surfaces
```

Execution order in `bridge.py`:
1. Bridge reads inbound from chat.db
2. Run all `transform_inbound()` hooks (ordered by plugin load order)
3. Pass transformed message to each integration's `on_inbound()`

For outbound:
1. Integration calls `ctx.send_text(target, body)`
2. BridgeContext runs all `transform_outbound()` hooks
3. Send via AppleScript

**Files**:
- `integrations/base.py` — add optional methods + TRANSFORM_SCOPE
- `bridge.py` — call transforms in relay loop + send path

**Verify**: A test transform plugin that uppercases text works end-to-end.
Original chat.db messages untouched. Tests pass.

---

### Chunk 7: Uninstall script

**Goal**: Clean removal of chatwire from a system.

**Design** (`scripts/uninstall.sh` and/or `chatwire uninstall`):
- Confirmation prompt
- Steps:
  1. `launchctl bootout` all three agents (bridge, web, keepawake)
  2. Remove plist files from `~/Library/LaunchAgents/dev.chatwire.*`
  3. `pipx uninstall chatwire`
  4. Remove `~/.chatwire/` (config, state, echo log, mirror, push subs)
  5. Remove `~/Library/Logs/chatwire/`
  6. Remove thumb cache
- Print what it CAN'T remove:
  - `~/Library/Messages/` — Apple's, we never wrote to it
  - Brew tap: `brew untap allenbina/homebrew-tap`
  - Browser saved passwords/cookies
  - Third-party plugin packages (list them, suggest `pipx uninject`)

**Files**: `scripts/uninstall.sh`, optionally `chatwire_cli.py` (`uninstall`
subcommand that calls the script or reimplements in Python)

**Verify**: Script runs (dry-run mode on plinux). Lists all paths it would
remove. Tests pass.

## 6. Next prompt

```
Read docs/HANDOFF.md. You are in wave 2. Chunks 1–3 are done. Pick up
chunk 4: plugin marketplace.

Goal: add a Browse Plugins page to the Settings UI with three sections —
Official, Community, and Custom install — backed by a community registry.

Design from §5 Chunk 4:
- Community registry: fetch plugins.json from the GitHub raw URL for
  allenbina/chatwire-plugins (create the repo if it doesn't exist yet).
  plugins.json schema: array of objects with at least:
    { "name": "chatwire-ntfy", "pypi": "chatwire-ntfy", "description": "...",
      "author": "...", "signed": true, "homepage": "..." }
- Browse page sections:
    Official — plugins signed by chatwire (signed: true in registry).
    Community — registry plugins where signed: false.
    Custom install — text input: user types a PyPI package name or GitHub URL
      and clicks Install.
- Routes in web/main.py:
    GET /settings/plugins/browse — render _plugins_browse.html
    GET /api/plugins/registry — fetch + cache the registry JSON (24h TTL,
      stored in STATE_DIR/plugin_registry_cache.json)
    POST /api/plugins/install — body: {"package": "chatwire-ntfy"}
      runs: pipx inject chatwire <package>  (async subprocess)
      unsigned packages get an extra warning banner before install
- Signature check before install: call verify_plugin() after install to
  confirm the package is signed; if it fails with PluginNotTrusted, show
  a clear "unsigned — install anyway?" confirmation UI.

Files to touch:
  NEW web/templates/_plugins_browse.html
  web/main.py (registry fetch, install route, browse route)
  NEW allenbina/chatwire-plugins repo with plugins.json (initial entries:
    chatwire-ntfy)

Verify:
  - Browse page renders three sections.
  - Registry fetch hits the cached JSON (mock the HTTP call in tests).
  - Install route triggers pipx inject (mock subprocess in tests).
  - Unsigned warning logic works.
  - Run pytest. All 211+ tests green. Commit. Update HANDOFF.md (chunk 4
    done, chunk 5 prompt).
```

## 7. Verbatim opening prompt for next session

```
Read docs/HANDOFF.md. You are in wave 2. Chunks 1–3 are done. Pick up
chunk 4: plugin marketplace.

Goal: add a Browse Plugins page to the Settings UI with three sections —
Official, Community, and Custom install — backed by a community registry.

Design from §5 Chunk 4:
- Community registry: fetch plugins.json from the GitHub raw URL for
  allenbina/chatwire-plugins (create the repo if it doesn't exist yet).
  plugins.json schema: array of objects with at least:
    { "name": "chatwire-ntfy", "pypi": "chatwire-ntfy", "description": "...",
      "author": "...", "signed": true, "homepage": "..." }
- Browse page sections:
    Official — plugins signed by chatwire (signed: true in registry).
    Community — registry plugins where signed: false.
    Custom install — text input: user types a PyPI package name or GitHub URL
      and clicks Install.
- Routes in web/main.py:
    GET /settings/plugins/browse — render _plugins_browse.html
    GET /api/plugins/registry — fetch + cache the registry JSON (24h TTL,
      stored in STATE_DIR/plugin_registry_cache.json)
    POST /api/plugins/install — body: {"package": "chatwire-ntfy"}
      runs: pipx inject chatwire <package>  (async subprocess)
      unsigned packages get an extra warning banner before install
- Signature check before install: call verify_plugin() after install to
  confirm the package is signed; if it fails with PluginNotTrusted, show
  a clear "unsigned — install anyway?" confirmation UI.

Files to touch:
  NEW web/templates/_plugins_browse.html
  web/main.py (registry fetch, install route, browse route)
  NEW allenbina/chatwire-plugins repo with plugins.json (initial entries:
    chatwire-ntfy)

Verify:
  - Browse page renders three sections.
  - Registry fetch hits the cached JSON (mock the HTTP call in tests).
  - Install route triggers pipx inject (mock subprocess in tests).
  - Unsigned warning logic works.
  - Run pytest. All 211+ tests green. Commit. Update HANDOFF.md (chunk 4
    done, chunk 5 prompt).
```
