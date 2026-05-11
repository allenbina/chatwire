# Handoff — Phase 23: Structured Logging Migration + Ready Features

> Phase 22 complete. v1.13.0 on mbair. 163 Vitest, 751 pytest.

## 1. State

- **mbair**: v1.13.0 deployed and healthy.
- **Tests**: 163 Vitest, 751 pytest. E2E: continue-on-error.

## 2. Chunks

### Chunk 1: Migrate all official plugins + core to structured logger (#67)

Everything native to the app should log through `_ls` (web.log_stream)
so events appear in the Log Viewer.

1. **Bridge process** (`bridge.py`):
   - Import log_stream: `from web import log_stream as _ls`
   - Log: poll cycle start, inbound message (sender name only), plugin
     fan-out, errors, startup, shutdown
   - Source: `"bridge"`

2. **integrations/webhook/**:
   - Log: POST success/failure, URL, status code
   - Source: `"webhook"`

3. **integrations/mcp/**:
   - Log: tool calls, connection events
   - Source: `"mcp"`

4. **integrations/tinfoil/**:
   - Log: encrypt/decrypt events
   - Source: `"tinfoil"`

5. **integrations/content_filter/**:
   - Log: filter matches
   - Source: `"content_filter"`

6. **chat_send.py**:
   - Log: anti-spam fuse triggers, rate limit events
   - Source: `"anti_spam"`

7. **contacts.py**:
   - Log: contact sync start/complete + count
   - Source: `"contacts"`

8. Run: `python3 -m pytest tests/ --tb=short -q`
   Commit. Push.

### Chunk 2: Theme/scheme dropdowns (#37)

Replace icon-button swatch pickers with searchable dropdowns.

1. **SettingsPage.tsx** — Appearance section:
   - Color scheme: `<select>` dropdown with all 21 schemes
   - Structural style: `<select>` dropdown with Default/Compact/Flat
   - Both apply live on change
   - Remove the swatch grid

2. Run: `npm run build && npm test -- --run`
   Commit. Push.

### Chunk 3: SDK logging method + plugin manifest logs_visible (#66)

1. **Add log methods to SandboxedContext** (`integrations/sandbox.py`):
   ```python
   def log_info(self, msg: str):
       from web import log_stream as _ls
       _ls.info(self._plugin_name, msg)

   def log_warn(self, msg: str):
       from web import log_stream as _ls
       _ls.warn(self._plugin_name, msg)

   def log_error(self, msg: str):
       from web import log_stream as _ls
       _ls.error(self._plugin_name, msg)
   ```

2. **Add `logs_visible` to plugin manifest** (default True):
   - If True: log_info/warn/error write to chatwire.jsonl (visible in viewer)
   - If False: write to `~/.chatwire/plugins/<name>/plugin.log` instead

3. **Update SDK docs** in `packages/sdk/`:
   - Document `self._ctx.log_info()` as recommended logging method
   - Note: private logs via Python logging still allowed

4. Run tests. Commit. Push.

### Chunk 4: chatwire uninstall --purge (#50)

1. **Add `uninstall` subcommand** to `chatwire_cli.py`:
   ```
   chatwire uninstall --purge
   ```
   Prompts for each:
   - Remove config (~/.chatwire/config.json)? [y/N]
   - Remove plugins (~/.chatwire/plugins/)? [y/N]
   - Remove read state (~/.chatwire/read_state.db)? [y/N]
   - Remove logs (~/.chatwire/*.jsonl)? [y/N]
   - Remove LaunchAgents (dev.chatwire.*)? [y/N]

2. Without `--purge`: just prints "Run `pipx uninstall chatwire` or
   `brew uninstall chatwire`. Config at ~/.chatwire/ is preserved."

3. Run tests. Commit. Push.

### Chunk 5: Developer wiki content (#68)

1. **Create `docs/wiki/` directory** with markdown files:
   - `install-uninstall.md` — all install methods + manual uninstall steps
   - `disk-layout.md` — every file and directory chatwire creates
   - `permissions.md` — FDA, Contacts, Accessibility requirements
   - `plugin-development.md` — tiers, SDK, settings schema, logging
   - `architecture.md` — bridge vs web, LaunchAgents, config format

2. **Add link to wiki** in README.md

3. Commit. Push. Deploy.

## 3. Follow-ups (not in this phase)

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

STATE: Phase 23 — Structured Logging Migration + Ready Features.
  v1.13.0 on mbair. 163 Vitest, 751 pytest — all green.

PRIORITY: Chunk 1 — Migrate all official plugins + core to structured logger.

Read each file listed in §2 Chunk 1. For each:
  1. Import log_stream: from web import log_stream as _ls
  2. Replace key logging.getLogger() calls with _ls.info/warn/error
  3. Use the source name specified in the spec
  4. Keep Python logging for internal debug — only migrate user-visible events

Start with bridge.py (most important — it's a separate process that
currently has zero structured logging). Then do the integrations.

STEP FINAL: python3 -m pytest tests/ --tb=short -q
  Fix failures. Commit when green. Push.

Then continue to Chunks 2-5 in order.

NOTE: Run pytest as: python3 -m pytest tests/ --tb=short -q

After EACH chunk — commit, push, and notify:
  curl -s -d "Phase 23 Chunk N complete — <summary>" ntfy.sh/p9SKpYzY70LlyK1N

The loop script auto-deploys via pip install from git after each session.
```
