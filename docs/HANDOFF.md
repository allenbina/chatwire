# Handoff — Phase 18: Automation Engine (#20) Planning + Follow-ups

> Phases 11-17 complete. v1.12.0 shipped to PyPI, mbair deployed, Homebrew tap
> bumped, GitHub Release created. All pipeline jobs green.

## 1. State

- **mbair**: v1.12.0 deployed and healthy (`{"ok":true,"release":"1.12.0"}`).
- **PyPI**: chatwire 1.12.0 live.
- **GitHub Release**: v1.12.0 created with wheel + sdist attached.
- **Homebrew tap**: formula bumped to 1.12.0 by CI.
- **Tests**: 132 Vitest, 15 E2E, 615 pytest. All green.
- **CI fix**: publish.yml in public repo restored to push-on-tag trigger
  (was overwritten by rsync with the manual-only dev version). Fixed in
  commit bd96be6. Future rsyncs must not clobber `.github/workflows/publish.yml`
  in the public repo — see §4 note.

## 2. What shipped in Phase 17 (v1.12.0)

- **Chunk 1** — Scoped API keys (#26): `cwk_` prefixed keys, PBKDF2 hashing,
  per-key scope enforcement, Settings UI with one-time reveal.
- **Chunk 2** — Mark all read (#19): `POST /api/ui/read-state/all`, sidebar
  button, `clearAppBadge()`, Shift+Escape shortcut.
- **Chunk 3** — Settings appearance revamp (#9): structural theme picker,
  color scheme picker, accent hex input, custom CSS override section.
- **Chunk 4** — Sidebar footer quick-access (#10): Appearance quick-link,
  hash-driven accordion scroll.
- **Chunk 5** — v1.12.0 release: public repo synced, PyPI published, mbair
  upgraded, notification sent.

## 3. Follow-ups (priority order)

| # | Issue | Notes |
|---|-------|-------|
| #20 | Automation engine | Core action tier — blocks #28, #27, #23 |
| #28 | Trigger grammar | Depends on #20 |
| #27 | MQTT output | Depends on #20 |
| #23 | Data exposure warning | Depends on #20 |
| #14 | Theme plugin registration | Standalone, moderate scope |
| #21 | User documentation | Can start any time |
| #22 | Dev/plugin documentation | Can start any time |
| #24 | Discord server | Non-code task |
| #25 | Uninstaller testing | QA task |
| #1  | Mac DMG | Needs Apple Dev account |
| #2  | Custom marketplaces | Deferred |

## 4. Known issues / gotchas

- **rsync clobbers publish.yml**: The Chunk 5 sync step (`rsync -av --exclude='.git'`)
  overwrites `.github/workflows/publish.yml` in the public repo with the dev
  version (manual-only trigger). Future release sessions must either:
  - Exclude `.github/workflows/` from rsync, OR
  - Re-apply the tag-trigger fix after rsync (as was done in Phase 17 retry).
  Recommended: add `--exclude='.github/'` to the rsync command in §2 Chunk 5.

## 5. Automation engine design notes (#20)

High-level sketch for Phase 18 planning:

- **Action tier**: a registry of named actions (send_message, run_script,
  call_webhook, set_status, etc.) each with a typed parameter schema.
- **Trigger grammar** (#28): YAML/TOML rules — `on: message_received`,
  `if: contact == "Mom"`, `do: send_message(...)`.
- **Execution**: rules evaluated per-event in a sandboxed subprocess (reuses
  plugin sandbox from Phase 11).
- Start small: implement 3-4 built-in actions, one trigger type, no external
  grammar parser.

## 6. Next prompt

```
Read docs/HANDOFF.md in full. This is your state file.

STATE: Phase 18 — Automation engine foundation (#20).
  v1.12.0 is live on PyPI and mbair. Dev repo is clean. All tests green.

IMPORTANT: When running the Chunk 5 release rsync in future phases, add
  --exclude='.github/' to prevent clobbering the public repo's publish.yml
  (which has push-on-tag trigger). See §4 for details.

TASK: Implement the automation engine foundation (#20).

Start with the minimum viable action tier:
  1. Create `bridge/automation/` package:
     - `actions.py`: ActionRegistry, base Action class, 3 built-in actions:
       SendMessage, RunScript, CallWebhook
     - `triggers.py`: TriggerRule dataclass, simple condition evaluator
       (contact name match, keyword match, time-of-day)
     - `engine.py`: AutomationEngine — loads rules from
       ~/.chatwire/automations.json, evaluates triggers on each incoming
       message event, dispatches matching actions.
  2. Wire engine into the bridge message loop (bridge/bridge.py or wherever
     incoming messages are processed).
  3. Settings UI: new "Automations" accordion in SettingsPage.tsx
     - List existing rules (name, trigger summary, action summary, enabled toggle)
     - Add/edit rule form (basic — name, trigger type, condition, action type,
       action params as JSON textarea)
     - DELETE rule button
     - API endpoints: GET/POST/PUT/DELETE /api/ui/automations
  4. Tests: at least 5 pytest for engine + action dispatch, 2 Vitest for UI.
  5. Run all tests. Commit. Push.

After code is done and tests pass:
  - Bump version to 1.13.0 in _version.py
  - Update CHANGELOG.md
  - Sync public repo (rsync with --exclude='.github/')
  - Tag v1.13.0 and push
  - Trigger PyPI publish workflow manually:
      gh -R allenbina/chatwire workflow run publish.yml --ref v1.13.0
  - Wait for all 5 CI jobs to pass
  - Deploy to mbair and health-check
  - Notify via ntfy
  - Update HANDOFF.md for Phase 19
```
