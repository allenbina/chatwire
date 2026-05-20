# chatwire documentation

chatwire is a self-hosted iMessage bridge that runs on your Mac and gives you access to your messages from any browser, phone, or Telegram — with zero telemetry and no third-party servers.

## What chatwire does

- **Reads your messages.** A background bridge polls `~/Library/Messages/chat.db` and surfaces every conversation in a modern web UI.
- **Sends messages as you.** Reply from any browser tab or from Telegram; the bridge drives Messages.app via AppleScript so messages go out as normal iMessages or SMS.
- **Relays to integrations.** Telegram relay, ntfy push notifications, webhooks, MQTT, XMPP — install only what you need.
- **Extends via plugins.** A typed SDK lets third-party packages add new integrations, settings UI sections, and sidebar widgets.

## Install

```bash
# Recommended path: pipx with python.org Python
python3 -m pip install --user pipx && python3 -m pipx ensurepath
pipx install --python /Library/Frameworks/Python.framework/Versions/Current/bin/python3 chatwire
chatwire install-agents
chatwire setup
```

Then open <http://localhost:8723>.

## Documentation sections

### Install

| Page | What it covers |
|------|---------------|
| [Choose your install method](install/index.md) | Decision tree — pipx vs Homebrew vs uv vs DMG |
| [pipx (recommended)](install/pipx.md) | Full pipx walkthrough with python.org Python |
| [Homebrew](install/homebrew.md) | `brew tap` + install + caveats |
| [uv](install/uv.md) | `uv tool install` — fast, modern alternative |
| [Standalone / DMG](install/standalone.md) | Future Tauri app |
| [macOS permissions](install/permissions.md) | FDA + Automation TCC grants |
| [First run](install/first-run.md) | `chatwire init` walkthrough, web wizard |
| [Troubleshooting](install/troubleshooting.md) | Common issues and fixes |

### User guide

| Page | What it covers |
|------|---------------|
| [User guide overview](guide/index.md) | Feature map and navigation |
| [Web UI tour](guide/web-ui.md) | Layout, sidebar, chat view, keyboard shortcuts |
| [Sending messages](guide/sending.md) | Compose, reply, groups, attachments, reactions |
| [Notifications](guide/notifications.md) | Push via ntfy, connection banner, sounds |
| [Telegram relay](guide/telegram.md) | Bot setup, relay commands, group routing |
| [Automation rules](guide/automation-rules.md) | Rules engine: conditions, actions, DSL |
| [Themes](guide/themes.md) | Theme picker, custom CSS, scheme vs style |
| [Plugins](guide/plugins.md) | Install, remove, configure plugins |
| [MCP integration](guide/mcp.md) | Scopes, tools, LLM client setup |
| [Mobile app](guide/mobile.md) | React Native app — connect, features, build |
| [Security](guide/security.md) | Fuse system, password, API keys |
| [FAQ](guide/faq.md) | Frequently asked questions |

### Developer reference

| Page | What it covers |
|------|---------------|
| [Developer guide overview](dev/index.md) | Architecture summary and contribution paths |
| [Architecture](dev/architecture.md) | Bridge → web → frontend → plugins in depth |
| [Contributing](dev/contributing.md) | Clone, deps, tests, PR process |
| [Plugin SDK](dev/plugin-sdk.md) | Entry points, hooks, slot API, settings schema |
| [Theme format](dev/theme-format.md) | CSS variables, scheme/style, packaging |
| [API reference](dev/api-reference.md) | REST + SSE + MCP endpoints |
| [Testing](dev/testing.md) | pytest + vitest + mobile Jest |
| [Release process](dev/release-process.md) | Versions, PyPI, Homebrew, changelogs |
| [Dependencies & requirements](dev/dependencies.md) | Every library, port, permission, and network call |

## Quick links

- [GitHub repository](https://github.com/allenbina/chatwire)
- [Open an issue](https://github.com/allenbina/chatwire/issues)
- [Sponsor the project](https://github.com/sponsors/allenbina)
- [Health check](http://localhost:8723/healthz) (while running)
- [Monitoring](monitoring.md)
- [Privacy](privacy.md)
