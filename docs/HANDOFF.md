# Handoff — Phase 20: Next Up

> Phase 19 complete. Plugin management UI, marketplace, health monitoring, log viewer,
> logout icon — all shipped. v1.12.0 on mbair.
> Tests: 144 Vitest, 737 pytest. All green.

## 1. State

- **mbair**: v1.12.0 deployed and healthy (`/usr/bin/curl -sf localhost:8723/healthz` → ok).
- **Tests**: 144 Vitest, 737 pytest. All passing.
- **Deployed files** (last deploy 2026-05-10):
  - `web/frontend/dist/` — full Phase 19 frontend (plugins page, logs page, logout icon)
  - `web/api_ui.py` — plugin CRUD, health, marketplace, install/uninstall, log endpoints
  - `web/main.py` — unchanged from Phase 18

## 2. What shipped in Phase 19

| Chunk | Description |
|-------|-------------|
| 1 | Plugin settings isolation (`plugin_state.py`), health tracking, API endpoints |
| 2 | Plugin management UI — installed section with accordion settings forms |
| 3 | Marketplace browse + install/uninstall flow with progress overlay |
| 4 | Update checking + SDK version compatibility badges |
| 5 | Structured log viewer backend (`log_stream.py`) + frontend (`LogsPage.tsx`) |
| 6 | Logout icon in sidebar footer + final deploy to mbair |

## 3. Follow-ups (not yet started)

- #20 Automation engine + #28 trigger grammar
- #27 MQTT output
- #23 Data exposure warning
- #37 Theme picker dropdowns
- #38 Photo CDN
- #39 Full semantic color picker
- #40 CSS library evaluation
- #41 Demo app
- #42 Visual polish pass
- #43 Downloadable theme packages
- #44 Apprise notification plugin
- #14, #15 Theme plugin registration, per-theme CSS
- #36 Pinnable settings
- #21, #22 Documentation
- #24 Discord server
- #1 Mac DMG
- #2 Custom marketplaces

## 4. Notes

- **pytest invocation**: must run as `python3 -m pytest tests/ --tb=short -q` from project
  root (not `pytest --tb=short -q`). The bare `pytest` call fails with ModuleNotFoundError
  because it doesn't inherit sys.path from conftest.py properly on Python 3.8.
- **No version bump in Phase 19**: all changes were frontend/web files deployed directly
  via scp. The package version remains 1.12.0 on PyPI.
- **Visual QA skipped** (headless session — no GUI access).

## 5. Deployment reference

```bash
SITE="/Users/allen/.local/pipx/venvs/chatwire/lib/python3.14/site-packages/web"
ssh mbair "rm -rf $SITE/frontend/dist"
scp -r web/frontend/dist mbair:"$SITE/frontend/dist"
scp web/main.py web/api_ui.py mbair:"$SITE/"
ssh mbair "find $SITE -name __pycache__ -exec rm -rf {} + 2>/dev/null; true"
ssh mbair "/bin/launchctl kickstart -k gui/501/dev.chatwire.web"
ssh mbair "/usr/bin/curl -sf localhost:8723/healthz"
```

## 6. Next prompt

```
Read docs/HANDOFF.md in full. This is your state file.

STATE: Phase 19 complete. v1.12.0 on mbair. 144 Vitest, 737 pytest all green.

Pick ONE task from §3 (follow-ups). Recommended starting points:
  - #37 Theme picker dropdowns (small, self-contained UI task)
  - #44 Apprise notification plugin (new plugin package)
  - #42 Visual polish pass (CSS/styling improvements)

Do the work, test, deploy if needed, update HANDOFF.md, commit + push.

NOTE: Run pytest as: python3 -m pytest tests/ --tb=short -q
```
