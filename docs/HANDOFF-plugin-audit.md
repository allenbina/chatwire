# Plugin Audit Handoff

## Context

The plugin system was architecturally designed in earlier phases: everything that can be a plugin should be a plugin, pip-installable, uninstallable from the UI. Three plugin types: integration plugins, theme plugins (CSS), and bundled themes (style + scheme + optional JS plugins). The chatwire-example skeleton was created as a reference.

None of this has been end-to-end tested by the user yet.

## Philosophy (confirmed this session)

chatwire is a personal messaging tool, not an automation platform. Every message is human-triggered. Plugins that automate sending or act on the user's behalf without a human pressing send cross the line.

- MQTT: **keep** — it's a building block, a reference plugin, and doesn't auto-send
- Apprise: **keep** — it's alerts/notifications (inbound direction), not automation
- Home Assistant: **gut** — it auto-replies on keyword match, crosses the automation line. Keep the package on PyPI (so installs don't break) but remove all code and the entry point. Docs page becomes a "how to connect via MQTT/webhooks" guide.
- Webhook: **review** — does it auto-send or just relay? Check before deciding.

## Current state (audited 2026-05-18)

### Published to PyPI
| Package | Version | Has real code | Notes |
|---------|---------|:---:|-------|
| chatwire-ha | 1.0.0 | yes (261 LOC) | **Gut** — auto-replies, crosses automation line |
| chatwire-mqtt | 1.0.0 | yes (487 LOC) | Keep |
| chatwire-xmpp | 1.0.0 | yes (320 LOC) | Keep |
| chatwire-telegram | 0.1.0 | yes (907 LOC separate repo) | **Messy** — monorepo has different 1.0.0 copy |
| chatwire-theme-rosepine | 1.0.0 | yes (157 LOC) | Keep, needs docs page |

### Not published (code exists in monorepo)
| Package | LOC | In registry | Notes |
|---------|-----|:---:|-------|
| chatwire-webhook | 222 | yes (signed) | Review: does it auto-send? |
| chatwire-apprise | 160 | yes (signed) | Keep, publish to PyPI |
| chatwire-ntfy | 197 (separate repo) | no | Keep, publish to PyPI, reconcile with separate repo |
| chatwire-example | 2 | yes (unsigned) | Template, keep as-is |

### Built-in but docs claim they're packages
| Name | Location | Docs claim | Reality |
|------|----------|-----------|---------|
| content-filter | integrations/content_filter/ | `chatwire-content-filter` package | Built-in, core tier |
| tinfoil | integrations/tinfoil/ | `chatwire-tinfoil` package | Built-in, core tier |
| stats | integrations/stats/ | external package | Built-in, fake registry entry |
| mcp | integrations/mcp/ | built-in | Correct (moved to core intentionally) |

### Frontend-only features listed as "plugins" in docs
- Smart Notifications, Export, Popout, Favorites — these are frontend features, not plugins. Docs should clarify.

## Work items

### 1. Gut chatwire-ha
- Remove all code from `__init__.py`, keep deprecation docstring
- Remove httpx dependency from pyproject.toml
- Remove entry point
- Bump to 1.1.0
- Publish to PyPI (so `pipx inject chatwire chatwire-ha` doesn't install the old version)
- Replace docs page with "connect via MQTT or webhooks" guide
- Remove from plugins.json registry

### 2. Fix telegram duplication
- Decide: monorepo copy or separate repo? Pick one, delete the other.
- If monorepo: publish 1.0.0 to PyPI, archive separate repo
- If separate: delete monorepo copy, update registry to point at separate repo

### 3. Publish unpublished plugins
- chatwire-apprise → publish to PyPI
- chatwire-ntfy → reconcile separate repo vs monorepo, publish
- chatwire-webhook → review first (automation line check), then publish or gut

### 4. Fix docs lies
- content-filter, tinfoil, stats: update docs to say "built-in" not external package
- Smart Notifications, Export, Popout, Favorites: update docs to say "built-in feature" not "plugin"
- Add docs page for chatwire-theme-rosepine
- Update plugins/index.md to match reality

### 5. Test the plugin lifecycle
- Install a plugin via `pipx inject`
- Verify it shows up in Settings → Plugins
- Enable/disable from UI
- Uninstall via `pipx uninject`
- Verify it disappears
- Test with: chatwire-mqtt, chatwire-theme-rosepine, chatwire-example

### 6. Auto-generated docs (mkdocstrings)
- Add mkdocstrings to the docs site
- Plugin SDK reference auto-generated from docstrings
- Reduces drift between code and docs

## Order of operations

1. Fix docs lies (quick, no code changes)
2. Gut chatwire-ha (small, publish 1.1.0)
3. Fix telegram duplication (decision needed)
4. Publish unpublished plugins
5. Test plugin lifecycle end-to-end
6. Wire up mkdocstrings (nice-to-have, not blocking)
