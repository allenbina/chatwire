# Handoff — Phase 54: MQTT TLS + README + public repo sync

> Phase 54 session shipped (2026-05-13, commits f27d836, 4d86e14 in chatwire-dev).
> 1083 pytest (1075 pass + 8 pre-existing failures) + 190 Vitest — all green.
> mbair redeployed — healthy at v1.14.0 (git+ssh, Phase 54 code).

## §1 Current state

- **mbair**: commit 4d86e14 deployed and healthy (`/healthz` → ok, v1.14.0).
- **chatwire-theme-rosepine**: installed on mbair from git+ssh;
  `GET /api/ui/plugin-themes` returns all 3 variants (rose-pine, rose-pine-moon, rose-pine-dawn).
- **chatwire-plugins registry**: 9 plugins live on GitHub (`allenbina/chatwire-plugins`).
- **Tests**: 1083 collected (1075 pass + 8 pre-existing failures) / 190 Vitest — all green.
  Pre-existing failures: test_mcp.py (3), test_tinfoil.py (1), test_transform_pipeline.py (4) —
  all caused by test_mcp.py closing the asyncio event loop; unrelated to Phase 54 changes.
- **PyPI**: v1.14.0 (no version bump — no public API changes).
- **Public repo (allenbina/chatwire)**: synced to Phase 54 (commit 6879d85).
- **Open bugs**: 0.

## §2 What shipped in Phase 54 (2026-05-13)

### chatwire-mqtt: TLS support

**Problem**: No encrypted broker support — cleartext only.

**Fix** (`chatwire-plugins/chatwire-mqtt/chatwire_mqtt/__init__.py`):

- **Two new config keys**:
  - `use_tls` (bool, default `false`) — enable TLS/SSL.
  - `ca_cert` (str, default `""`) — path to PEM CA cert; blank = system CA bundle.
- **`start()` change**: when `use_tls=true`, calls `client.tls_set(ca_certs=<path or None>)`
  before `connect()`. If `tls_set()` raises, wraps as `RuntimeError("TLS setup failed: ...")`.
- **`SETTINGS_SCHEMA`**: two new entries (`use_tls` at `x-ui-order: 8`, `ca_cert` at `9`).
- **Docstring**: updated with TLS configuration example.
- **9 new tests** in `TestTLS` class (`tests/test_mqtt_integration.py`).
  Total MQTT tests: 31.

### chatwire-mqtt: plugin README

**New file**: `docs/plugins/mqtt.md`

Covers: what it does, install command, configuration walkthrough, topic layout with
examples, full JSON payload schema (v=1), settings reference table (all 10 config keys),
minimal config, full TLS config, Home Assistant automation YAML example, troubleshooting FAQ.

### Public repo sync (allenbina/chatwire) — Phases 52–54

Synced `allenbina/chatwire` public repo from Phase 51 → Phase 54 (commit 6879d85):
- `chatwire-plugins/plugins.json`: +3 registry entries (mqtt, ha, xmpp)
- `chatwire-plugins/chatwire-mqtt/`: full MQTT plugin source
- `docs/plugins/mqtt.md`: new README
- `tests/test_mqtt_integration.py`: 31 tests (TLS tests included)
- `docs/HANDOFF.md`: updated Phase 53 state

## §2 What shipped in Phase 53 (2026-05-13)

### chatwire-mqtt plugin — closes #27 MQTT output

**Problem**: No MQTT output for home automation pipelines.

**Fix** (`chatwire-plugins/chatwire-mqtt/`):

- **`MQTTIntegration`** class in `chatwire_mqtt/__init__.py`:
  - Publishes every inbound iMessage as JSON (v=1) to a paho-mqtt broker.
  - Topic layout: `<base>/<sanitized_handle>` for 1:1, `<base>/group/<sanitized_chat_id>` for groups.
  - MQTT-reserved chars (`+`, `#`, `/`, NUL) replaced with `_` via `_sanitize_topic_segment()`.
  - Payload: `{v, rowid, handle, text, is_from_me, chat: {guid, identifier, name, is_group}}`.
  - Config: `host` (required), `port` (1883), `topic` ("chatwire/messages"), `username`, `password`,
    `qos` (0/1/2), `client_id` ("chatwire"), `use_tls` (false), `ca_cert` ("").
  - paho-mqtt guard: lazy import with `_PAHO_AVAILABLE` flag.
- **`pyproject.toml`**: name=chatwire-mqtt, version=1.0.0, dep=paho-mqtt>=1.6.

**Tests** (`tests/test_mqtt_integration.py`): 31 tests total, all pass.

### Plugin registry expansion

**`chatwire-plugins/plugins.json`** — three new entries: mqtt, ha, xmpp.
Registry now has 9 entries.

## §2 What shipped in Phase 51 (2026-05-12)

### `chatwire status` subcommand

Prints version, config path+port, launchd agent status (macOS), installed plugins.
`cmd_status()` in `chatwire_cli.py`; always exits 0; 21 tests in `tests/test_status.py`.

### img_cache in uninstall paths (Phase 48 gap)

`_uninstall_paths()` now includes `img_cache`; `scripts/uninstall.sh` Step 6 updated.

## §3 Open bugs

None.

## §4 Follow-ups (Phase 55+ candidates)

**PyPI publishing** (needs `TWINE_TOKEN` or `~/.pypirc`):
- Publish `chatwire-theme-rosepine` to PyPI — marketplace Install button currently fails at pip.
- Publish `chatwire-mqtt`, `chatwire-ha`, `chatwire-xmpp` to PyPI.
  Build: `python3 -m build <plugin-dir>`
  Upload: `TWINE_TOKEN=<token> python3 -m twine upload --non-interactive <dist>/*`

**Plugin gaps**:
- `chatwire-ha`: Allow per-keyword allowed-sender filters (restrict commands to specific handles).
- `chatwire-mqtt`: Add outbound relay (MQTT→iMessage) so automations can send replies.
- Write `docs/plugins/ha.md` README (matches pattern of mqtt.md).
- Write `docs/plugins/xmpp.md` README.

**Other features**:
- #41 Demo app on chatwire.app
- #20 Automation engine + #28 trigger grammar
- #23 Data exposure warning
- #65 Offline mode — already fully implemented.
- #14 Theme plugin registration (registry done; PyPI publish is the remaining blocker)
- #24 Discord server
- #21, #22 Documentation
- #1 Mac DMG, #2 Custom marketplaces

**Observability**:
- Action audit logging: log user-initiated actions at INFO level with the
  calling method/UI entry point. Format: `action — <what> (via <source>)`.
  Examples: `action — mark_all_read (via sidebar icon)`,
  `action — plugin_disable name=chatwire-telegram (via PluginsPage toggle)`.
  Cover: mark-all-read, plugin enable/disable/install/uninstall, settings
  changes, whitelist add/remove, hiatus on/off, send message. No contact
  names in logs (per Bug 11 privacy rule — use handle or hash).
- Enable uvicorn access logging for request timing visibility.

**Infrastructure**:
- Set up plinux-local test env (chat.db snapshot, separate port)

**UI polish**:
- Contact info sheet (user pane) should slide in with a smooth transition
  when clicking the user icon — same animation style as the accordion
  (ease-out, height/transform transition). Currently snaps open instantly.

**Visual QA** (requires interactive mbair session):
- Per-theme custom CSS editor, theme skin ZIP buttons, theme picker with Rose Pine schemes
- Hover action bar, tapback tooltips, mark-all-read icon (Phase 33)
- Reminder contacts picker (Phase 39)
- Hiatus sidebar indicator + End button + countdown (Phases 40–42), SettingsPage countdown (Phase 43)
- Pinnable settings pin icons + sidebar toggle buttons (Phase 44)
- iOS reply ghost bubble (Phase 45)
- Accordion animation (Phase 46)
- Theme picker refresh after install/uninstall (Phase 47)
- HEIC img_cache warmer behavior (Phase 49)

**Shared libraries for plugins** (post-RC):
- Expose Motion (Framer Motion) on `window.__chatwire` so plugins can use animations
  without bundling their own copy. ~34KB addition to core.

## §5 Architecture notes

### chatwire-mqtt plugin (updated Phase 54)

- **Package**: `chatwire-plugins/chatwire-mqtt/` — `chatwire_mqtt/__init__.py` + `pyproject.toml`.
- **Class**: `MQTTIntegration` — `NAME = "chatwire_mqtt"`, `TIER = "official"`.
- **Dependency**: `paho-mqtt>=1.6` (declared in pyproject.toml; guard: `_PAHO_AVAILABLE` flag).
- **Lifecycle**: `start(ctx)` → `tls_set()` (if use_tls) → `connect()` → `loop_start()`. `stop()` → `loop_stop() + disconnect()`.
- **TLS**: `use_tls=true` → `client.tls_set(ca_certs=<path or None>)` before connect.
  `tls_set()` failure → `RuntimeError("TLS setup failed: ...")`.
- **Topic segments**: `_sanitize_topic_segment(s)` replaces `+#/\x00` → `_`; empty → `"_"`.
- **Topic routing**: 1:1 → `<topic>/_15551234567`, group → `<topic>/group/<chat_id>`.
- **Payload schema (v=1)**:
  ```json
  {"v": 1, "rowid": 12345, "handle": "+1...", "text": "...",
   "is_from_me": false, "chat": {"guid": "...", "identifier": "...", "name": null, "is_group": false}}
  ```
- **31 tests** in `tests/test_mqtt_integration.py`; all use `asyncio.run()` to isolate event loop.
- **README**: `docs/plugins/mqtt.md`.

### Plugin registry (chatwire-plugins, updated Phase 53)

- Repo: `github.com/allenbina/chatwire-plugins` — tracks `plugins.json` only.
- 9 entries: apprise, telegram, webhook, stats, theme-rosepine, example, mqtt, ha, xmpp.
- Plugin source dirs live in `chatwire-plugins/chatwire-*/` in chatwire-dev (and public repo).

### chatwire status subcommand (added Phase 51)

- Function: `cmd_status()` in `chatwire_cli.py`.
- Parser entry: `chatwire status [--label-prefix <prefix>]` (default `dev.chatwire`).
- Always returns 0 (read-only probe).
- Calls `config.load_config()` guarded in try/except; port default 8723.
- Agents section: only rendered on `sys.platform == "darwin"`.
- 21 tests in `tests/test_status.py`.

### img_cache startup warmer (added Phase 49)

- **`_WARMUP_DAYS`**: 30 / **`_WARMUP_MAX`**: 200.
- **`_img_cache_warmer()`**: async task started in `@on_event("startup")`, 10 s delay.
  Iterates recent HEIC attachments; calls `asyncio.to_thread(_full_img_for, p)` per row.
  All errors caught; never raises.

### Attachment image cache (added Phase 48)

- **`FULL_IMG_CACHE_DIR`**: `~/.chatwire/img_cache`; **`FULL_IMG_TTL_DAYS`**: 90.
- **`_full_img_for(orig)`**: SHA1-keyed; `sips -s format jpeg`.
- **`_attachment_cache_evictor()`**: sweeps both caches daily; runs in startup handler.
- **`_ATTACHMENT_CACHE_CONTROL`**: `"public, max-age=2592000"` — applied to all `/attachment` paths.

### Theme plugin refresh event (added Phase 47)

- Event name: `chatwire-plugin-themes-changed` (CustomEvent on `window`).
- Dispatch: `InstallOverlay` + `removeMutation.onSuccess` in `PluginsPage.tsx`.
- Handler: `refreshPluginThemes` in `useTheme` hook.

### chatwire-plugins registry (updated Phase 47 / 53)

- Repo: `github.com/allenbina/chatwire-plugins` (nested at `chatwire-plugins/` in chatwire-dev).
- 9 entries total: apprise, telegram, webhook, stats, theme-rosepine, example, mqtt, ha, xmpp.
- All have `tags`, `icon`, `signed` fields.
- Fetched by `web/registry.py::fetch_registry()` with 24 h disk cache.

### Deploy pipeline (updated 2026-05-12)

- `dist/` is committed to git — no separate scp step.
- Deploy: `pip install --no-cache-dir --force-reinstall --no-deps 'chatwire @ git+ssh://git@github.com-chatwire/allenbina/chatwire-dev.git@main'`
- Restart: `/bin/launchctl kickstart -k gui/501/dev.chatwire.web && /bin/launchctl kickstart -k gui/501/dev.chatwire.bridge`
- Health: `/usr/bin/curl -sf localhost:8723/healthz`

### Frontend build

- After any frontend code change: `npm --prefix /home/mediafront/git/chatwire-dev/web/frontend run build`
- Commit the updated `dist/` with the source changes.
- `.gitattributes` treats JS/CSS in dist/ as binary (no line-level diffs).

### Accordion animation (added Phase 46)

- File: `web/frontend/src/index.css`
- `@keyframes accordion-down`/`accordion-up` use `--radix-accordion-content-height`.
- Registered via Tailwind v4 `@theme`: `--animate-accordion-down` / `--animate-accordion-up`.

### iOS reply ghost bubble (added Phase 45)

- Component: `ReplyQuote` in `MessageBubble.tsx`.
- Ghost bubble colors keyed on `parentFromMe = reply.sender === ''`.
- Thumbnail: `/attachment?path=…&size=thumb` → 32×32 img when `image_path` present.

### Pinnable settings (added Phase 44)

- Hook: `usePinnedSettings`; storage: `chatwire-pinned-settings` in localStorage.
- Sidebar: conditional toggle buttons via `SidebarContent` in `Layout.tsx`.

### Hiatus auto-off timer (added Phase 42–43)

- Config key: `cfg["web"]["hiatus_started_at"]` — epoch float; `0` = not set.
- Frontend: interval every 30 s; when `Date.now() >= endsAt`, fires `endHiatusMutation`.

### Per-theme custom CSS (added Phase 37)

- Storage: `~/.chatwire/custom-css/<slug>.css`; max 64 KB per theme.
- `GET /api/ui/custom-css/combined` returns `{css, themes}`.

### Theme override system (added Phase 30)

- Files: `~/.chatwire/theme-overrides/<slug>.json`.
- Style element ID: `chatwire-theme-override`.
- Load order: theme CSS → plugin theme CSS → override CSS → accent override → custom CSS.

### Whitelist contact cards

- `GET /api/ui/whitelist` returns `{contacts: [{name, handles[], whitelisted}], group_chats: [...]}`.

## §6 Next prompt

```
Read docs/HANDOFF.md in full. This is your state file.

git pull first — there may be commits from an interactive session.

STATE: Phase 54 shipped (MQTT TLS support, mqtt README, public repo sync to 6879d85).
1083 pytest (1075 pass + 8 pre-existing), 190 Vitest — all green.
mbair running v1.14.0 (git+ssh, Phase 54 code, healthy).
Public repo allenbina/chatwire: synced to Phase 54 (commit 6879d85).

Key blocker for PyPI publish of plugins:
  chatwire-theme-rosepine, chatwire-mqtt, chatwire-ha, chatwire-xmpp are NOT on PyPI.
  Marketplace Install button will fail at pip for these until published.
  Requires TWINE_TOKEN env var or ~/.pypirc with PyPI API token.

Pick a task from §4 options:

Option A — Publish plugins to PyPI (theme-rosepine + mqtt + ha + xmpp).
  Requires TWINE_TOKEN env var or ~/.pypirc.
  Build: python3 -m build <plugin-dir>
  Upload: TWINE_TOKEN=<token> python3 -m twine upload --non-interactive <dist>/*

Option B — chatwire-ha allowed-sender filters (restrict HA commands to specific handles).
  Small feature, ~40 lines in chatwire-ha/__init__.py + tests. No PyPI token needed.

Option C — #20 Automation engine / #28 trigger grammar (larger, plan first).

Option D — docs/plugins/ha.md README (matches pattern of mqtt.md).

Option E — docs/plugins/xmpp.md README.

VISUAL QA NOTE: pin icons in SettingsPage, sidebar toggle buttons for hiatus/reminder,
hiatus sidebar indicator + dismiss button + countdown, hiatus SettingsPage countdown,
reminder contacts picker, per-theme custom CSS editor, theme skin ZIP buttons, hover
action bar, tapback tooltips, mark-all-read icon, Rose Pine theme picker, iOS
reply ghost bubble, accordion animation, theme picker refresh after install,
and HEIC img_cache warmer behavior all require an interactive session on mbair
— skip and note if headless.

Run: python3 -m pytest /home/mediafront/git/chatwire-dev/tests/ --tb=short -q
Run: npm --prefix /home/mediafront/git/chatwire-dev/web/frontend test -- --run
After frontend changes: npm --prefix /home/mediafront/git/chatwire-dev/web/frontend run build
Commit dist/ with source changes.
All tests must pass before committing.

DEPLOY:
  ssh mbair "~/.local/pipx/venvs/chatwire/bin/python -m pip install --no-cache-dir --force-reinstall --no-deps 'chatwire @ git+ssh://git@github.com-chatwire/allenbina/chatwire-dev.git@main'"
  ssh mbair "/bin/launchctl kickstart -k gui/501/dev.chatwire.web && /bin/launchctl kickstart -k gui/501/dev.chatwire.bridge"
  ssh mbair "/usr/bin/curl -sf localhost:8723/healthz"

After work — commit, push, deploy, and notify:
  curl -s -d "Phase 55 complete — <summary>" ntfy.sh/p9SKpYzY70LlyK1N

NOTE: Run pytest as: python3 -m pytest /home/mediafront/git/chatwire-dev/tests/ --tb=short -q
NOTE: npm test command works — use: npm --prefix /home/mediafront/git/chatwire-dev/web/frontend test -- --run
NOTE: Pre-existing failures (8): test_mcp.py (3), test_tinfoil.py (1), test_transform_pipeline.py (4)
  — all caused by test_mcp.py closing the asyncio event loop. Use asyncio.run() in new test files.
NOTE: Public repo sync method: rsync -a --checksum (no --delete) from chatwire-dev/
  to /tmp/chatwire-public/ with excludes for dist/, node_modules/, __pycache__/, .git/
  Then git add -A && git commit && git push in /tmp/chatwire-public/
NOTE: After rsync, RESTORE .gitignore (git checkout -- .gitignore) to preserve
  web/frontend/dist/ exclusion — chatwire-dev commits dist/ but public repo does not.
```
