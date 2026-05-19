# Docs vs Code Audit Report

Generated 2026-05-18. Phase 1 findings only — no changes made.

---

## 1a. Plugin Audit

### Documented plugins

| Name | Docs claim | Code reality | PyPI | Verdict |
|------|-----------|--------------|------|---------|
| Content Filter | index.md says `chatwire-content-filter` package; individual page says built-in | Built-in at `integrations/content_filter/`, TIER="core" | not on PyPI | **wrong in index** — index claims package, page and code say built-in |
| Export | Built-in feature | Backend routes in `web/main.py`, frontend `ExportDropdown` | N/A | **match** |
| Favorites | Built-in, stored in `config.json` under `favorites` | Stored under `config["web"]["favorites"]`, not top-level | N/A | **outdated** — wrong config path in docs |
| Home Assistant | External plugin `chatwire-ha` | Package at `chatwire-plugins/chatwire-ha/`, 261 LOC, httpx | 1.0.0 | **match** — but decision made to gut (automation line) |
| MCP Server | Built-in, 4 tools, stdio transport | Built-in, **10 tools**, 4 scopes, confirmation flow, dual transport (stdio + HTTP/SSE) | N/A | **outdated** — docs describe v1, code is v2. Largest gap. |
| MQTT | External plugin `chatwire-mqtt` | Package exists, paho-mqtt, matches docs | 1.0.0 | **match** |
| Popout View | Built-in web UI feature | `PopoutPage.tsx` exists | N/A | **match** |
| Smart Notifications | Built-in, notification depth/hiatus/reminders | Backend and frontend match docs | N/A | **match** |
| Stats | Built-in (docs correct); `plugins.json` lists fake `chatwire-stats` PyPI entry | Built-in at `integrations/stats/`, TIER="ui" | 404 | **wrong in plugins.json** — fake PyPI entry |
| Tinfoil Hat | index.md says `chatwire-tinfoil` package; individual page says built-in | Built-in at `integrations/tinfoil/`, TIER="official" | not on PyPI | **wrong in index** — index claims package, page and code say built-in |
| XMPP | External plugin `chatwire-xmpp` | Package exists, slixmpp, matches docs | 1.0.0 | **match** |

### Undocumented plugins (code exists, no docs page)

| Name | Location | PyPI | Notes |
|------|----------|------|-------|
| chatwire-telegram | `chatwire-plugins/chatwire-telegram/` + separate repo | 0.1.0 (separate repo); monorepo has different 1.0.0 | **Major omission** — primary integration, no docs page |
| chatwire-webhook | `chatwire-plugins/chatwire-webhook/` | not on PyPI | Code exists (222 LOC), in plugins.json, no docs |
| chatwire-apprise | `chatwire-plugins/chatwire-apprise/` | not on PyPI | Code exists (160 LOC), in plugins.json, no docs |
| chatwire-theme-rosepine | `chatwire-plugins/chatwire-theme-rosepine/` | 1.0.0 | Published but undocumented. Also: Rose Pine variants are ALSO built-in in `themes.py` — duplicate |
| chatwire-example | `chatwire-plugins/chatwire-example/` | not on PyPI | Dev scaffold, acceptable |
| chatwire-theme-example | `chatwire-plugins/chatwire-theme-example/` | not on PyPI | Dev scaffold, acceptable |
| chatwire-theme-template | `chatwire-plugins/chatwire-theme-template/` | not on PyPI | Dev scaffold, acceptable |

### Other plugin issues

- `integrations/telegram/` and `integrations/webhook/` are empty dirs (pycache only) — leftover from extraction to pip packages
- `plugins.json` claims `chatwire-stats` is a PyPI package — it's not
- Telegram has two copies: separate repo (0.1.0 on PyPI) and monorepo (1.0.0, unpublished)

---

## 1b. API Audit

### Documented endpoints that match code: 3

| Endpoint | Verdict |
|----------|---------|
| `GET /healthz` | **match** |
| `GET /api/heartbeat` | **match** |
| `GET /version` | **match** |

### Documented endpoints with wrong shapes or paths: 7

| Endpoint | Docs say | Code does | Verdict |
|----------|----------|-----------|---------|
| `GET /api/v1/conversations` | Array with `guid`, `display_name`, `is_group` | `{conversations: [...]}` wrapped, different field names, no guid/display_name/is_group | **wrong** |
| `GET /api/v1/conversations/{guid}/messages` | Nested path, `before_rowid` param | Flat `GET /api/v1/messages?handle=...&since=...` | **wrong** |
| `POST /api/v1/send` | Response `{ok, rowid}` | Response `{ok, status, hint, service}` | **outdated** |
| `GET/POST/PUT/DELETE /api/v1/rules` | Path `/rules`, string conditions | Path is `/automations`, different schema | **wrong** |
| `GET /api/logs` | SSE stream | Actual path: `GET /api/ui/logs/stream` | **wrong** |
| `GET /api/v1/events` | `{type, chat_guid, rowid}` shape | Streams raw mirror.jsonl entries | **outdated** |
| `GET /api/ui/stats` | `{by_hour, by_day}` | `{hour_counts, dow_counts, top_groups, date_range}` | **outdated** |
| `GET /api/ui/themes` | `{built_in, packages, active}` | `{themes, current}` | **wrong** |

### Documented endpoints that don't exist in code: 8

- `POST /api/v1/send/chat` (group sends)
- `POST /api/v1/send/file` (file upload)
- `GET/POST /api/v1/settings`
- `GET /api/v1/whitelist`, `POST /api/v1/whitelist/add`, `POST /api/v1/whitelist/remove`
- `GET/POST/DELETE /api/v1/plugins/{name}`

### Endpoints in code but not in docs: ~90+

The entire `/api/ui/*` surface (~70 endpoints), all `/api/settings/*` legacy routes (~20), export routes, push routes, service control, setup wizard, auth endpoints, sound endpoints, theme override endpoints, plugin management, MCP config, and more.

**Key finding:** The docs describe an API that largely doesn't exist as documented. The real API surface is 5-10x larger than what's documented.

---

## 1c. CLI Audit

| Command | Docs claim | Code reality | Verdict |
|---------|-----------|--------------|---------|
| `chatwire setup` | Opens 4-step web wizard at localhost:8723/setup | Alias for `cmd_init` — runs CLI-only prompts, never opens browser | **wrong** — docs describe web wizard, code is CLI-only |
| `chatwire init` | CLI-only alternative to setup | Prompts for handles, generates VAPID keys, writes config | **match** (but docs understate what it does) |
| `chatwire install-agents` | Installs launchd agents | Correct. Has undocumented flags: `--label-prefix`, `--install-dir`, `--venv-python`, `--log-dir` | **match** |
| `chatwire doctor` | 9 checks listed | Code runs 12-13 checks (adds MCP, pipx, install method, duplicates, sips) | **outdated** |
| `chatwire logs -f` | Basic log following | Correct. Has undocumented flags: `-n`, `--log-dir`, `--service` | **match** |
| `chatwire mcp` | Starts MCP stdio server | Correct | **match** |
| `chatwire uninstall` | Remove with `--purge` and `--dry-run` | Correct | **match** |
| `chatwire --version` | Shows version | Correct | **match** |
| `chatwire uninstall-agents` | Not documented | Exists — unloads and removes plists | **missing-from-docs** |
| `chatwire status` | Mentioned in passing only | Exists — shows version, install method, config, port, agents, plugins | **missing-from-docs** |
| `chatwire migrate` | Mentioned only in doctor hints | Exists — migrates legacy .env to config.json | **missing-from-docs** |
| `chatwire setup --no-open` | Not documented | Dead code — flag exists in parser but never read | **dead code** |

**Critical:** `chatwire setup` docs describe a web wizard that the CLI doesn't open. The web wizard exists at `/setup` when the web server is running, but the CLI command just runs interactive prompts.

---

## 1d. Config/Settings Audit

| Setting | Docs claim | Code reality | Verdict |
|---------|-----------|--------------|---------|
| Config version | Example shows `"version": 3` | `CURRENT_VERSION = 4` | **stale** |
| `self_handles` | Array of phone/email | Correct | **match** |
| `web.port` | 8723 default | Correct | **match** |
| `web.bind` | `127.0.0.1` default | Correct | **match** |
| `web.secure_cookie` | Not documented | Exists — flattened to `WEB_SECURE_COOKIE` env var | **missing-from-docs** |
| `web.vapid.*` | VAPID keys block | Correct | **match** |
| Config file at `~/.chatwire/config.json` | Mode 600 | Correct, enforced by `_ensure_secure` | **match** |
| `notifications.notification_depth` | Per-plugin depth levels | Correct | **match** |
| `debug.mirror_file` | Not documented | Exists — debug-only, acceptable omission | **acceptable** |

---

## 1e. Feature Audit

### Features documented correctly: ~30 (majority match)

Most core features (sidebar, chat view, compose, tapbacks, reactions, read receipts, themes, settings, Telegram relay, mobile app, security, anti-spam fuse, VAPID push, sounds, hiatus) match code.

### Features documented incorrectly

| Feature | Docs say | Code does | Verdict |
|---------|----------|-----------|---------|
| Message virtualization | "~30 DOM nodes at a time" via react-virtual | Uses `flex-direction: column-reverse`, no virtualization | **wrong** |
| PWA offline queue | "Queues unsent messages when offline" | `useOnline.ts` exists but no offline queue in ComposeBox | **wrong** (aspirational) |
| ntfy plugin | `chatwire-ntfy` | Plugin is `chatwire-apprise` (wraps apprise including ntfy) | **wrong** |
| Theme count | 23 built-in schemes | 21 selectable themes | **wrong** |
| Rose Pine | Requires `chatwire-theme-rosepine` plugin | Built-in in `themes.py` (also exists as plugin — duplicate) | **wrong** |
| Rules storage | Separate `~/.chatwire/rules.json` | Stored in `config.json` under `integrations.chatwire_rules.rules` | **wrong** |
| Rules DSL module | `integrations.rules.dsl` | Module directory missing from repo (tests reference it) | **missing-from-code** |
| MCP tools | 4-6 tools, 2 scopes | 10 tools, 4 scopes | **outdated** |
| API key scopes | `read` and `write` | 5 scopes: `trigger_actions`, `read_conversations`, `send_messages`, `manage_settings`, `mcp` | **wrong** |
| Edit/unsend messages | AppleScript edit/unsend | Not found in `chat_send.py` | **missing-from-code** (likely aspirational) |
| Data warning dismiss | Clear `read_state.db` to re-show | Dismiss state likely in localStorage, not read_state.db | **wrong** |
| SPA route | Served at `/app/*` | Served at root `/` | **wrong** |

### Features in code but not in docs

- Tauri desktop app (`packages/tauri/`)
- Python SDK (`packages/sdk/`)
- Command palette (`CommandPalette.tsx`)
- Debug page (`DebugPage.tsx`)
- Media gallery (`MediaGallery.tsx`)
- Logs page (`LogsPage.tsx`)
- Plugins management page (`PluginsPage.tsx`)
- Login page (`LoginPage.tsx`)
- MCP HTTP/SSE transport (`web/mcp_sse.py`)
- Plugin install/update from web UI
- Message/photo export endpoints
- `PluginFrame.tsx` sandboxing component

---

## 1f. Architecture Audit

### Correct: ~25 items

Two-process model, bridge polling, IPC files, integration discovery (directory walk + entry points), plugin sandbox, frontend stack (React 18, Vite, TanStack Query, Zustand), slot system, optimistic updates — all match.

### Wrong or outdated

| Item | Docs say | Code does | Verdict |
|------|----------|-----------|---------|
| SPA mount path | `GET /app/*` with redirect from `/` | Served at root `/` directly | **wrong** |
| SSE route | `GET /api/logs` | `GET /events` (legacy) + `GET /api/ui/logs/stream` | **wrong** |
| Plugin tiers | 2 tiers (notify, official) | 4 tiers (ui, notify, official, core) | **outdated** |
| Frontend pages | 3 (ChatPage, SettingsPage, PopoutPage) | 7 (+ LoginPage, LogsPage, PluginsPage, DebugPage) | **outdated** |
| MessageList virtualization | `@tanstack/react-virtual` | Not virtualized; react-virtual only in LogsPage | **wrong** |
| Hook name | `useServerEvents.ts` | `useSSE.ts` | **wrong** |

### Missing from architecture doc

- `packages/tauri/` (Tauri desktop app)
- `packages/sdk/` (Python SDK)
- `packages/mobile/` (mentioned in guide but not architecture)
- `web/mcp_sse.py` (HTTP/SSE MCP transport)
- 4 additional frontend pages
- 3 additional hooks (`useOnline.ts`, `usePinnedSettings.ts`, `useSwipeBack.ts`)
- `PluginFrame.tsx` (plugin sandboxing)

---

## Summary

| Section | Match | Outdated | Wrong | Missing from docs | Missing from code |
|---------|:-----:|:--------:|:-----:|:-----------------:|:-----------------:|
| Plugins | 6 | 1 (MCP) | 3 (index lies, fake PyPI, telegram undocumented) | 3 real plugins | 0 |
| API | 3 | 3 | 5 | ~90 endpoints | 8 documented but never built |
| CLI | 5 | 1 | 1 (setup wizard) | 3 commands | 1 dead flag |
| Config | 7 | 1 (version) | 0 | 1 setting | 0 |
| Features | ~30 | 2 | 10 | 12 features | 2 (rules DSL, edit/unsend) |
| Architecture | ~25 | 3 | 3 | 8 components | 0 |

**Biggest gaps:**
1. API docs describe a surface that largely doesn't exist — ~90 real endpoints undocumented, 8 documented ones never built
2. MCP docs describe v1, code is v2 (10 tools, 4 scopes, confirmation, dual transport)
3. Multiple "wrong" claims (virtualization, theme count, rules storage, scopes, routes)
4. Three published plugins have no docs pages (telegram, webhook, apprise)
5. `chatwire setup` docs describe a web wizard the CLI doesn't open
