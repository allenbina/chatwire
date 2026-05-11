# Handoff — Phase 22: Next Features

> Phase 21 complete: SMS bubble colors, one-bubble SMS fallback, self-chat
> alternating alignment, VCF contact cards inline, ntfy config moved to
> Plugins page, visual spacing polish. v1.12.0 on mbair with new dist.
> 163 Vitest, 737 pytest — all green.

## 1. State

- **mbair**: v1.12.0 deployed and healthy. React dist updated (36bf4d1).
- **Tests**: 163 Vitest, 737 pytest. All green.
- **Phase 21**: All 5 chunks complete.
  - Chunk 1: SMS bubble color (21 schemes), removed "sent" badge
  - Chunk 2: iMessage→SMS fallback collapsed to one bubble
  - Chunk 3: Self-chat alternating alignment
  - Chunk 4: VCF contact cards rendered inline
  - Chunk 5: ntfy config moved to Plugins page; visual spacing polish

## 2. What shipped in Phase 21

| Chunk | Commit | Description |
|-------|--------|-------------|
| 1 | (earlier) | SMS colors in all 21 schemes; `--msg-sms` / `--msg-sms-text` |
| 2 | (earlier) | SMS fallback: collapse failed+SMS pair into one bubble |
| 3 | (earlier) | Self-chat: alternate odd/even bubble alignment |
| 4 | 47623d7 | VCF cards rendered inline with name/phone/email |
| 5a | 0a48011 | ntfy config moved to Plugins page accordion |
| 5b | 36bf4d1 | Visual polish: sidebar rows px-4 py-2.5, avatars h-10 w-10, message gap py-1.5, compose px-3 py-2 |

## 3. Follow-ups (Phase 22 candidates)

- #20 Automation engine + #28 trigger grammar
- #27 MQTT output
- #37 Theme picker dropdowns
- #38 Photo CDN
- #39 Full semantic color picker (live editing)
- #40 CSS library evaluation
- #41 Demo app on chatwire.app
- #43 Downloadable theme packages
- #44 Apprise notification plugin
- #53 Hiatus mode + reminders
- #21, #22 Documentation
- #24 Discord server
- #1 Mac DMG
- #2 Custom marketplaces

## 6. Next prompt

```
Read docs/HANDOFF.md in full. This is your state file.

STATE: Phase 21 complete. All chunks shipped (36bf4d1).
  v1.12.0 on mbair with updated React dist.
  163 Vitest, 737 pytest — all green.

PRIORITY: Pick one item from §3 (Follow-ups) and implement it.
  Recommended starting points (smallest scope):
    - #37 Theme picker dropdowns — add a <select> to SettingsPage
      so users can switch structural theme (default/compact/flat) and
      color scheme from a dropdown rather than typing a name.
    - #44 Apprise notification plugin — new plugin package
      chatwire-apprise that wraps the apprise CLI/library.
    - #53 Hiatus mode — backend already has the field; wire up the
      SettingsPage toggle to actually pause notifications.

After picking, complete the full cycle:
  1. Implement the feature (backend + frontend as needed)
  2. npm run build && npm test -- --run  (fix any failures)
  3. python3 -m pytest tests/ --tb=short -q  (fix any failures)
  4. Commit + push
  5. Deploy React dist to mbair (scp + kickstart)
  6. Health check: ssh mbair "/usr/bin/curl -sf localhost:8723/healthz"
  7. Update HANDOFF.md + commit + push

NOTE: Run pytest as: python3 -m pytest tests/ --tb=short -q
NOTE: Visual QA requires mbair GUI — skip and note any visual-only
      changes in HANDOFF.md for Allen to review.
```
