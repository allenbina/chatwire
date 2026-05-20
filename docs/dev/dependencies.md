# Dependencies & requirements

Complete inventory of every library, port, permission, and network call chatwire makes.

---

## 1. Python runtime dependencies

From `pyproject.toml` `[project.dependencies]`:

| Package | Version constraint | What it does in chatwire | Phones home? |
|---------|-------------------|--------------------------|--------------|
| fastapi | `>=0.110` | Web framework for the dashboard API — routes, request parsing, SSE | No |
| uvicorn[standard] | `>=0.27` | ASGI server that runs the web process | No |
| jinja2 | `>=3.1` | Template rendering for the setup wizard and launchd plist templates | No |
| python-multipart | `>=0.0.9` | Form and file upload parsing (attachment uploads) | No |
| pywebpush | `>=2.0` | Browser push notifications via Web Push protocol | Yes — sends push payloads to browser vendor endpoints (Google FCM, Mozilla autopush, Apple APNs). This is how browser push works; chatwire only contacts these when you send a notification. |
| httpx | (unpinned) | HTTP client used by plugins for outbound API calls | No — httpx makes no calls on its own. Outbound calls depend on which plugins you enable. |
| jsonschema | `>=4` | Validates plugin `SETTINGS_SCHEMA` blocks and config at startup | No |
| cryptography | `>=2.6` | CSRF tokens, API key hashing, push encryption, Ed25519 plugin signature verification | No |
| rumps | `>=0.4.0` (darwin only) | macOS menu bar toolbar — the tray icon and status item. Only installed on macOS. | No |

---

## 2. Python optional dependencies

| Extra | Package | Version constraint | Purpose |
|-------|---------|-------------------|---------|
| `mcp` | mcp | `>=1.27.1` | Model Context Protocol server for LLM integration. Install with `pip install chatwire[mcp]`. |
| `dev` | pytest | `>=7` | Test runner. Not installed in production. Install with `pip install chatwire[dev]`. |

---

## 3. Plugin dependencies

Plugins are optional — only installed plugins' deps are required.

| Plugin | Package | What it does |
|--------|---------|-------------|
| chatwire-telegram | httpx | Telegram Bot API calls to `api.telegram.org` |
| chatwire-webhook | httpx | POST message events to user-configured webhook URL |
| chatwire-apprise | apprise | Multi-service notification delivery (ntfy, Pushover, Slack, Discord, Gotify, Matrix, and 80+ others) |
| chatwire-mqtt | paho-mqtt | MQTT publish/subscribe to user-configured broker |
| chatwire-ntfy | httpx | POST notifications to user-configured ntfy server |
| chatwire-xmpp | slixmpp | XMPP/Jabber client connecting to user-configured XMPP server |

---

## 4. Frontend dependencies (npm)

The frontend is pre-built and bundled into the pip package. End users do not need Node.js or npm.

### Runtime dependencies

| Package | Version | What it does |
|---------|---------|-------------|
| react, react-dom | `^18.3.1` | UI framework |
| react-router-dom | `^7.1.1` | Client-side routing |
| @tanstack/react-query | `^5.62.7` | Server state management and data fetching |
| zustand | `^5.0.2` | Lightweight client state management |
| @radix-ui/react-accordion | `^1.2.12` | Headless accordion primitive |
| @radix-ui/react-avatar | `^1.1.11` | Headless avatar primitive |
| @radix-ui/react-dialog | `^1.1.15` | Headless dialog/modal primitive |
| @radix-ui/react-dropdown-menu | `^2.1.16` | Headless dropdown menu primitive |
| @radix-ui/react-popover | `^1.1.15` | Headless popover primitive |
| @radix-ui/react-scroll-area | `^1.2.10` | Headless scroll area primitive |
| @radix-ui/react-select | `^2.2.6` | Headless select primitive |
| @radix-ui/react-separator | `^1.1.8` | Headless separator primitive |
| @radix-ui/react-slot | `^1.2.4` | Slot composition utility |
| @radix-ui/react-tabs | `^1.1.13` | Headless tabs primitive |
| @radix-ui/react-tooltip | `^1.2.8` | Headless tooltip primitive |
| sonner | `^2.0.7` | Toast notifications |
| lucide-react | `^1.14.0` | Icon library |
| dompurify | `^3.4.2` | XSS sanitization for rendered HTML |
| cmdk | `^1.1.1` | Command palette |
| next-themes | `^0.4.6` | Dark/light mode switching |
| class-variance-authority | `^0.7.1` | CSS variant utility |
| clsx | `^2.1.1` | Conditional class name utility |
| tailwind-merge | `^3.5.0` | Tailwind class conflict resolution |

### Dev dependencies (build tools — not shipped to users)

| Package | Purpose |
|---------|---------|
| vite, @vitejs/plugin-react | Build toolchain |
| typescript | Type checking |
| tailwindcss, @tailwindcss/vite | CSS framework |
| vitest, @testing-library/{react,jest-dom,user-event} | Unit tests |
| @playwright/test, @axe-core/{playwright,react} | End-to-end and accessibility tests |
| vite-plugin-pwa | Service worker generation |
| @tanstack/react-virtual | Virtualised list (build-time dep) |
| jsdom | DOM environment for unit tests |
| @types/* | TypeScript type definitions |

---

## 5. Network — what phones home

### Chatwire core

| Connection | Destination | When | Can disable? |
|------------|-------------|------|-------------|
| PyPI version check | `https://pypi.org/pypi/chatwire/json` | Every 24 h when `web.update_check` is enabled | Yes — disable in Settings or set `"web": { "update_check": false }` in `config.json` |
| GitHub release check | `https://api.github.com/repos/allenbina/chatwire/releases/latest` | Frontend UpdateBanner polls on page load | Yes — same toggle |
| Browser push | Google FCM / Mozilla autopush / Apple APNs | When sending a browser push notification | Don't enable browser push notifications |

No other outbound connections from core. No analytics, no crash reports, no telemetry.

### Plugin-initiated connections (only when you install and enable them)

| Plugin | Destination | Purpose |
|--------|-------------|---------|
| chatwire-telegram | `api.telegram.org` | Telegram Bot API — send and receive messages |
| chatwire-webhook | User-configured URL | POST message events |
| chatwire-apprise | Depends on configured services | Multi-service notification delivery |
| chatwire-mqtt | User-configured broker | MQTT publish/subscribe |
| chatwire-ntfy | User-configured ntfy server | Push notifications |
| chatwire-xmpp | User-configured XMPP server | XMPP messaging |
| chatwire-mcp | localhost (inbound only) | LLM clients connect TO chatwire — no outbound |

---

## 6. Ports

| Port | Service | Direction | Required? |
|------|---------|-----------|-----------|
| 8723 (default) | Web dashboard + REST API + SSE | Inbound | Yes (configurable in Settings or `config.json`) |
| 8724 | MCP SSE transport | Inbound | Only if MCP enabled (`pip install chatwire[mcp]`) |

These are inbound ports — chatwire listens on them. No ports need to be opened in your firewall for outbound connections (standard HTTPS on 443). If accessing from outside your LAN, use a reverse proxy or Tailscale — do not expose ports directly to the internet.

Plugins may bind additional ports. Check each plugin's documentation.

---

## 7. Permissions

Full details: [macOS Permissions](../install/permissions.md)

| Permission | Required? | Purpose |
|------------|-----------|---------|
| Full Disk Access | Yes | Read `~/Library/Messages/chat.db` |
| Automation → Messages | Yes | Send messages via AppleScript |
| Contacts | Recommended | Display name resolution |

For the full privacy policy, see [Privacy](../privacy.md).

---

## 8. System requirements

| Requirement | Minimum |
|-------------|---------|
| macOS | 12.0 Monterey |
| Python | 3.10+ (`requires-python = ">=3.10"` in `pyproject.toml`) |
| Messages.app | Must be signed into iMessage |
| Disk space | ~50 MB (app) + cache grows with attachment volume |
| RAM | ~100 MB typical |

macOS 12 Monterey is the oldest version the author has tested. macOS 11 Big Sur is missing some TCC privacy APIs used by `chatwire doctor` and is not supported.
