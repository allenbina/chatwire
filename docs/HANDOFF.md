# Handoff — Phase 24: Follow-up Features

> Phase 23 complete. v1.13.0 on mbair. 163 Vitest, 757 pytest.

## 1. State

- **mbair**: v1.13.0 deployed and healthy.
- **Tests**: 163 Vitest, 757 pytest. E2E: continue-on-error.

## 2. What shipped in Phase 23

### Chunk 1: Structured logging — all official plugins + core (#67)
- `bridge.py` — startup, shutdown, inbound (sender name only), fan-out errors, tier violations
- `integrations/webhook/` — POST success/warn/error with URL + status
- `integrations/mcp/` — tool calls, rate limit, broadcast block, result
- `integrations/tinfoil/` — encrypt/decrypt events
- `integrations/content_filter/` — filter matches
- `chat_send.py` — rate limit exceeded, broadcast warn/block (source: `anti_spam`)
- `contacts.py` — sync start + complete with count (source: `contacts`)

### Chunk 2: Theme/style dropdowns (#37)
- Replaced swatch-button grids in `SettingsPage.tsx` with `<select>` dropdowns
- Color scheme: one dropdown listing all 21 schemes with `<optgroup>` for dark/light
- Structural style: one dropdown listing Default / Compact / Flat with descriptions
- Auto sub-scheme pickers preserved; applying state removed

### Chunk 3: SDK logging + LOGS_VISIBLE (#66)
- `integrations/sandbox.py` — added `log_info()`, `log_warn()`, `log_error()` methods
  routing to `web.log_stream` (if `LOGS_VISIBLE=True`) or private plugin file otherwise
- `packages/sdk/` — `PluginManifest.logs_visible` field; `BaseIntegration.LOGS_VISIBLE`
  class var; `log_info/warn/error` convenience methods; manifest() picks up the flag
- `bridge.py` — passes `logs_visible=` to `SandboxedContext` from integration manifest

### Chunk 4: `chatwire uninstall --purge` (#50)
- `chatwire_cli.py` — `uninstall` subcommand:
  - No `--purge`: prints pipx/brew instructions, notes config is preserved
  - `--purge`: per-item [y/N] prompts (config, plugins, read_state, *.jsonl, LaunchAgents)
  - `--purge --dry-run`: preview without changes
- `tests/test_uninstall.py` — 6 new `TestUninstallNoPurge` tests + existing dry-run suite

### Chunk 5: Developer wiki (#68)
- `docs/wiki/install-uninstall.md` — all install methods + manual uninstall steps
- `docs/wiki/disk-layout.md` — every file and directory chatwire creates
- `docs/wiki/permissions.md` — FDA, Automation→Messages, Contacts, TCC troubleshooting
- `docs/wiki/plugin-development.md` — tiers, SDK quick start, settings schema, LOGS_VISIBLE, official-tier API, publishing
- `docs/wiki/architecture.md` — process model, IPC channels, config format, log sources, sandbox diagram
- `README.md` — wiki links added (Repo layout + Contributing sections)

## 3. Follow-ups

- #20 Automation engine + #28 trigger grammar
- #27 MQTT output
- #44 Apprise notification plugin
- #53 Hiatus mode + reminders
- #39 Full semantic color picker
- #43 Downloadable theme packages
- #38 Photo CDN
- #36 Pinnable settings
- #41 Demo app on chatwire.app
- #14, #15 Theme plugin registration, per-theme CSS
- #23 Data exposure warning
- #24 Discord server
- #1 Mac DMG, #2 Custom marketplaces

## 6. Next prompt

```
Read docs/HANDOFF.md in full. This is your state file.

STATE: Phase 24 — Follow-up features.
  v1.13.0 on mbair. 163 Vitest, 757 pytest — all green.

Pick the highest-priority items from §3 and implement them.

Suggested order:
  1. #44 Apprise notification plugin — new notify-tier integration using the
     apprise Python library. Scaffold under integrations/apprise/, add
     SETTINGS_SCHEMA for the Apprise URL, on_notify fires apprise.notify().
     Add to integration discovery. Tests in tests/test_apprise.py.

  2. #53 Hiatus mode — bridge reads a `hiatus_until` ISO timestamp from
     config.json; if now < hiatus_until, skip fan-out and log via _ls.
     CLI: `chatwire hiatus <duration>` (e.g. "2h", "1d", "off").
     Web UI toggle in Settings → General.

  3. #27 MQTT output — new official-tier integration that publishes inbound
     messages to an MQTT topic. Uses paho-mqtt. SETTINGS_SCHEMA: broker,
     port, topic template, optional user/pass. Source: "mqtt".

For each: implement, add tests, commit, push, notify via ntfy.

NOTE: Run pytest as: python3 -m pytest tests/ --tb=short -q

After EACH chunk — commit, push, and notify:
  curl -s -d "Phase 24 Chunk N complete — <summary>" ntfy.sh/p9SKpYzY70LlyK1N

The loop script auto-deploys via pip install from git after each session.
```
