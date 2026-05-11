# Handoff — Phase 23: Follow-ups and New Features

> Phase 22 complete. v1.13.0 on mbair. 163 Vitest, 751 pytest.

## 1. State

- **mbair**: v1.13.0 deployed and healthy (`/healthz` returns ok).
- **Tests**: 163 Vitest, 751 pytest. E2E: continue-on-error (mocks stale).
- **Phase 22 shipped**: All 5 chunks complete — log viewer wiring, groups
  fix, API key edit, auto dark/light theme, offline indicator + mark-seen
  on scroll.

## 2. What shipped in Phase 22

| Chunk | Issue | Summary |
|-------|-------|---------|
| 1 | #60 | `web.log_stream` wired into web process — startup, inbound msg (sender name only), outbound send, plugin enable/disable written to `~/.chatwire/chatwire.jsonl` |
| 2 | #61 | Removed WHITELIST guard from `GET /api/ui/messages` — groups 403 on open fixed |
| 3 | #63 | API key inline edit — Edit button per row, inline name+scope form, PATCH endpoint |
| 4 | #62 | Auto dark/light theme — 'Auto' option in scheme picker, matchMedia listener, dark/light sub-dropdowns |
| 5 | #64 #65 | Mark seen on scroll (not on open); offline indicator in sidebar + compose box |

## 3. Follow-ups (pick from here)

### High priority

- **#20 Automation engine + #28 trigger grammar**: Visual rule builder for
  `if message contains X → do Y`. Core feature for power users.
- **#27 MQTT output plugin**: Publish inbound messages as JSON to an MQTT
  broker. ~50 lines in `integrations/mqtt/`.
- **#44 Apprise notification plugin**: Send push to arbitrary services via
  Apprise. Hook into the notify tier.
- **#53 Hiatus mode + reminders**: Scheduled quiet hours + per-contact
  reminder cadence (already has a partial backend in the bridge).

### Medium priority

- **#37 Theme/scheme dropdowns**: Replace the icon-button picker in Settings
  with searchable dropdowns (especially helpful now there are 20+ schemes).
- **#39 Full semantic color picker**: Per-token color overrides, not just
  accent. Extend the custom CSS approach with a structured UI.
- **#43 Downloadable theme packages**: Export/import theme JSON bundles.
- **#38 Photo CDN**: Proxy attachment thumbnails through a CDN or local cache
  to reduce repeated reads of the macOS Attachments dir.
- **#36 Pinnable settings**: Favorite/pin frequently-used settings to a
  "Quick settings" panel.

### Low priority / deferred

- **#50 chatwire uninstall --purge**: CLI flag to wipe state dir on uninstall.
- **#41 Demo app on chatwire.app**: Hosted demo with fake data.
- **#14 #15 Theme plugin registration, per-theme CSS**: Let plugins inject
  their own CSS scoped to a theme.
- **#21 #22 Documentation**: Improve docs site.
- **#24 Discord server**: Community server setup.
- **#25 Uninstaller testing**: Add tests for `uninstall.sh`.
- **#1 Mac DMG, #2 Custom marketplaces**: Packaging work.
- **#23 Data exposure warning**: Warn when a plugin requests broad data access.

## 6. Next prompt

```
Read docs/HANDOFF.md in full. This is your state file.

STATE: Phase 23 — Follow-ups and New Features.
  v1.13.0 on mbair. 163 Vitest, 751 pytest — all green.

PRIORITY: Pick ONE item from §3. Small, shippable unit preferred.
  Good candidates: #27 MQTT plugin, #50 uninstall --purge, #37 theme
  dropdowns, #36 pinnable settings.

For each item:
  1. Read the relevant source files before writing any code.
  2. Implement the feature.
  3. python3 -m pytest tests/ --tb=short -q  — fix failures.
  4. npm test --prefix web/frontend -- --run  — fix failures.
  5. Commit + push + notify ntfy.

After ALL work in the session:
  - Bump _version.py (minor if new feature, patch if fix only).
  - Commit, tag vX.Y.Z, push tag.
  - Deploy: scp dist to mbair, pip install from git, restart, healthz.
  - Rewrite HANDOFF.md §1, §2, §3, §6 for the next session. Commit + push.

NOTE: Run pytest as: python3 -m pytest tests/ --tb=short -q
NOTE: Visual QA requires mbair GUI — skip and note in HANDOFF.md.

After deployment notify:
  curl -s -d "Phase 23 complete — <summary>" ntfy.sh/p9SKpYzY70LlyK1N
```
