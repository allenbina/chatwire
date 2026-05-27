# Chatwire Architecture

> One-page guide to the codebase. Read this before planning any work.

## What Chatwire Is

A macOS bridge that connects iMessage (via Messages.app) to web UI, Telegram, and other surfaces. Python backend, React frontend, plugin system.

## Module Map (root-level .py files)

The project uses a **flat module layout** — top-level .py files, not nested under a `chatwire/` package. This is a deliberate choice to avoid a sweeping import rewrite.

| Module | Responsibility |
|--------|---------------|
| `bridge.py` | Core runtime: polls chat.db, relays to integrations, manages lifecycle |
| `chat_db.py` | Read-only access to ~/Library/Messages/chat.db (Apple's iMessage DB) |
| `chat_send.py` | Send iMessages via osascript; anti-spam guards (rate limit + broadcast fuse) |
| `config.py` | Config loader with migration chain; reads ~/.chatwire/config.json |
| `contacts.py` | macOS AddressBook lookup (handle → display name); direct SQLite read |
| `echo_log.py` | JSONL log for dedup — prevents outbound messages from relaying back |
| `handle_util.py` | Canonical handle normalization (email, phone, group GUID). Used everywhere. |
| `whitelist.py` | Runtime-mutable relay filter; thread-safe with mtime reload |
| `read_state.py` | Cross-interface read tracking (SQLite at ~/.chatwire/read_state.db) |
| `prefix.py` | Format "From Name (handle): text" for Telegram relay; round-trip parse |
| `plugin_state.py` | Per-plugin health tracking; windowed failure counting |
| `verify.py` | Ed25519 plugin signature verification |
| `chatwire_cli.py` | CLI: install-agents, setup, logs, doctor, uninstall |
| `chatwire_toolbar.py` | macOS menu bar icon (rumps/PyObjC) |
| `_version.py` | Version string |

## Data Flow

### Inbound (iMessage → all surfaces)

```
chat.db poll (bridge.py, ~2s interval)
  → chat_db.new_messages() [SQL query]
  → contacts.py lookup (handle → name)
  → echo_log.seen_recently() [dedup]
  → whitelist filter
  → prefix.format_inbound()
  → broadcast to integrations: on_inbound(msg)
    ├─ web: append to mirror.jsonl (SSE tails it)
    ├─ telegram: relay to chat
    ├─ rules: evaluate conditions, fire actions
    └─ plugins: custom handlers
```

### Outbound (UI/Telegram → iMessage)

```
Integration calls ctx.send_text() or ctx.send_file()
  → chat_send.check_send_guard()
    - Token bucket: 20 msg/60s
    - Broadcast detection: 5+ unique recipients trips escalating fuse
  → chat_send.send_text_confirm() [osascript to Messages.app]
  → echo_log.register() [prevent relay loop]
  → notify integrations: on_outbound(event)
```

## Web Layer

- **Backend**: FastAPI (`web/main.py`), mounts `web/api_v1.py` (REST) and `web/api_ui.py` (frontend API)
- **Frontend**: React 18 + Vite + TypeScript + Tailwind + Radix UI
  - Built assets: `web/frontend/dist/` (committed to repo, included in wheel via package-data)
  - State: Zustand (minimal — activeHandle, optimistic messages, sidebar)
  - Routing: TanStack Router (lazy-loaded: ChatPage, SettingsPage, PluginsPage, LogsPage)
- **Auth**: Optional session cookies + CSRF; can disable for LAN-only
- **SSE**: Frontend tails `mirror.jsonl` via EventSource (not socket.io)

## Integration / Plugin System

**Protocol** (structural typing, not ABC):
- `start(ctx: BridgeContext)` — called at startup
- `on_inbound(msg)` — push inbound iMessage events
- `on_outbound(event)` — (optional) react to sends
- `stop()` — called at shutdown

**Discovery**: built-in from `integrations/` directory + third-party via `importlib.metadata.entry_points(group="chatwire.integrations")`

**Built-in**: web, rules (automation DSL), stats, tinfoil (content filter), mcp (Claude tool access)

**Plugin metadata** in pyproject.toml:
```toml
[project.entry-points."chatwire.integrations"]
myservice = "chatwire_myservice:MyIntegration"
```

## Packaging

**Layout**: flat py-modules + packages.find for subdirectories

```toml
[tool.setuptools]
py-modules = ["_version", "bridge", "chat_db", "chat_send", "config", ...]

[tool.setuptools.packages.find]
include = ["integrations*", "migrations*", "web*", "templates*"]

[tool.setuptools.package-data]
web = ["templates/**/*.html", "static/**/*", "frontend/dist/**/*"]
templates = ["launchd/*.template"]
```

**Entry points**: `chatwire` → `chatwire_cli:main`, `chatwire-toolbar` → `chatwire_toolbar:main`

**Install methods**: pipx (recommended), uv, Homebrew tap, Docker, pip install -e (dev)

## State Files (~/.chatwire/)

| File | Purpose |
|------|---------|
| `config.json` | Main config (v4 schema) |
| `whitelist.json` | Relay filter: `{"handles": [...], "groups": [...]}` |
| `echo_log.jsonl` | Outbound dedup log |
| `mirror.jsonl` | SSE event source (bridge writes, frontend tails) |
| `read_state.db` | SQLite: per-conversation per-interface read tracking |
| `chatwire.jsonl` | Structured logs (LogsPage source) |
| `fuse_state.json` | Anti-spam fuse escalation state |
| `send_audit.log` | TSV audit trail of all sends |
| `plugins/<name>/` | Per-plugin config.json + state.json |

## Things That Are Not What They Look Like

1. **`integrations/web/` is NOT the web app** — it's an Integration wrapper that can optionally spawn FastAPI in-process. The standalone `web/main.py` is the actual app.
2. **Two `whitelist.py` files**: root (canonical) and `web/whitelist.py` (web routes). Root is source of truth.
3. **`read_state.py` ≠ chat_db**: Separate SQLite DB for cross-interface read tracking. Not part of Apple's Messages.
4. **Chat.db is never written to**: All sends go through osascript → Messages.app. Bridge only reads.
5. **Frontend dist/ is committed**: No npm build needed for wheel install. `web/frontend/dist/**/*` is package-data.
6. **Plugin signatures are real crypto**: Ed25519, not checksums. Bypass only via CHATWIRE_TRUST_UNSIGNED=1.
7. **prefix.py is a serialization format**: The "From Name (handle): text" pattern must survive a Telegram relay and parse back to extract the reply target.
8. **Anti-spam has TWO independent guards**: Token bucket (global rate) AND broadcast detection (unique recipient count). Both must pass.

## Deployment

**macOS native** (default): Two launchd agents — `dev.chatwire.bridge` (bridge.py) and `dev.chatwire.web` (web/main.py uvicorn on port 8723).

**Docker**: 2-stage build (Vite frontend → Python app). Sends via SSH to a real Mac running Messages.app (`CHATWIRE_OSASCRIPT_SSH=user@host`).
