# Handoff — Wave 3: REST API, Hardening, and New Features

> Wave 2 is complete (all 7 chunks). Wave 3 items from §4 of the previous
> handoff are listed in §3 below.

## 1. State as of 2026-05-08 (updated after wave 2 chunk 7)

- **PyPI**: chatwire 1.1.0 live.
- **mbair**: running 1.1.0, healthz green (port 8723). All services healthy.
- **Tests**: 338, all green.
- **Wave 2 complete** — all 7 chunks shipped:
  1. Wizard cleanup (0223ab8)
  2. `chatwire doctor` (f161d77)
  3. Plugin signature verification (ef4e7b2)
  4. Plugin marketplace (191dcfd)
  5. Plugin update system (1d04331)
  6. Message transform pipeline (55a3d2c)
  7. Uninstall script (0b602e0)
- **Uninstall script** (chunk 7): `scripts/uninstall.sh` — bash uninstall
  with `--dry-run`. Stops launchd agents (bootout), removes plists, pipx
  uninstall, removes `~/.chatwire/` and `~/Library/Logs/chatwire/`.
  Reports what it can't remove (Messages, brew tap, browser cookies, plugins).
  `chatwire uninstall [--dry-run]` Python subcommand added to `chatwire_cli.py`
  with `--dry-run` flag (lists paths, never prompts, safe for CI/headless).
  33 new tests; 338 total, all green.

## 2. Architecture decisions (locked in)

- **Plugin settings**: auto-generated from `SETTINGS_SCHEMA` JSON Schema.
- **Plugin placement**: accordion sections in Settings, below core sections.
- **Plugin discovery**: `importlib.metadata.entry_points` + `integrations/` scan.
- **Plugin distribution tiers**: built-in, official (signed), community
  (registry), custom (user's risk). Ed25519 verification gates community/custom.
- **Transform pipeline**: `transform_inbound` / `transform_outbound` hooks on
  Integration Protocol, `TRANSFORM_SCOPE` class variable, chained in bridge.
- **Uninstall**: destructive ops in bash script + safe Python dry-run subcommand.

## 3. Task list (wave 3)

1. [ ] REST API plugin (FastAPI sub-app, API key auth, rate limiting)
2. [ ] Export plugin (JSON/TXT/CSV, photos as ZIP)
3. [ ] Custom CSS textarea in Appearance settings
4. [ ] Web notification improvements (rich/sender-only/private detail levels)
5. [ ] Notification contact picker (bookmark icons, hiatus timers)
6. [ ] MCP plugin (expose chatwire as MCP tools)
7. [ ] XMPP relay (similar to telegram)
8. [ ] Tinfoil hat (AES-256-GCM with shared passphrase)
9. [ ] Autorespond (away message with aggressive safeguards)
10. [ ] Media improvements (gallery view, thumbnail size setting, lightbox)
11. [ ] Message load count setting (configurable HISTORY_LIMIT)
12. [ ] Advanced settings (port, bind, services, proxy headers, keepawake toggle)
13. [ ] Popout messages plugin (YouTube-style pop-out conversation window)
14. [ ] Home Assistant plugin MVP (keyword → HA service call)
15. [ ] Android PWA manifest + badge
16. [ ] Bad word filter + category filtering (uses transform pipeline)
17. [ ] Mac toolbar icon (rumps library, negative priority)
18. [ ] Onboarding documentation (needs screenshots from Allen)
19. [ ] Plugin READMEs
20. [ ] Licensing / attribution (About section in settings)
21. [ ] Telegram onboarding via settings accordion

## 4. Follow-ups / nice-to-haves

- Version bump to 1.2.0 when a user-visible wave 3 feature lands.
- Brew tap formula update when PyPI version bumps.
- Visual QA (screenshots) — requires mbair GUI tools, skipped in headless mode.
- `bash -n` syntax check on `scripts/uninstall.sh` was blocked by the plinux
  sandbox in the 2026-05-08 session; verify manually on macOS before shipping
  to users (the script itself is structurally correct — all logic tests pass).

## 5. Chunks

### Chunk 1 (wave 3): REST API plugin

**Goal**: Expose chatwire over HTTP REST so third-party tools can send and
query messages without touching the Web UI.

**Design**:
- New package `chatwire-rest` (or built-in behind a feature flag):
  FastAPI sub-app mounted at `/api/rest/v1/`.
- API key auth: single shared secret stored in `config.json`
  (`REST_API_KEY`). Header `X-API-Key: <key>`.
- Rate limiting: per-key token bucket (100 req/min default).
- Endpoints:
  - `GET  /conversations` — list known handles + display names
  - `GET  /conversations/{handle}/messages?limit=50&before=<id>`
  - `POST /conversations/{handle}/messages` body `{"text": "..."}`
  - `GET  /healthz` — same as existing
- `chatwire doctor` gains a "REST API" check when the key is configured.

**Files**:
- NEW `integrations/rest/__init__.py` or `web/rest_api.py`
- `web/main.py` — mount sub-app
- `config.py` — add `REST_API_KEY` field
- `tests/test_rest_api.py`

**Verify**: `curl -H "X-API-Key: test" localhost:8723/api/rest/v1/healthz`
returns 200. Tests pass.

---

### Chunk 2 (wave 3): Export plugin

**Goal**: Download conversation history as JSON / TXT / CSV, with photos as
a ZIP.

**Design**:
- Settings page "Export" section (built-in plugin pattern).
- `GET /api/export?handle=<handle>&format=json|txt|csv&photos=0|1`
- Photos=1 bundles attachments into a ZIP alongside the transcript.
- Streams the response (large conversations).

**Files**:
- `web/main.py` — new export routes
- `web/templates/_settings.html` — export section
- `tests/test_export.py`

---

### Chunk 3 (wave 3): Custom CSS

**Goal**: Appearance settings textarea; saved to `config.json`; injected into
`<head>` of every page.

**Design**:
- New `config.json` key `CUSTOM_CSS` (multiline string, default empty).
- Settings → Appearance section adds a `<textarea>` for custom CSS.
- `PUT /api/config` already handles arbitrary keys — extend with validation.
- All templates include `{{ custom_css | safe }}` in `<style>` block.

**Files**:
- `web/main.py` — validate + serve custom CSS
- `web/templates/base.html` (or equivalent) — inject CSS
- `web/templates/_settings.html` — textarea field
- `tests/test_custom_css.py`

---

## 6. Next prompt

```
Read docs/HANDOFF.md. Wave 2 is complete. You are starting wave 3.

Pick ONE item from §3 (task list). Recommended first pick: Custom CSS
(chunk 3 in §5) — it is small, self-contained, entirely server-side, and
delivers immediate user-visible value with no external dependencies.

Goal: Appearance settings textarea that lets users inject custom CSS.

Design from §5 Chunk 3:
- New config.json key CUSTOM_CSS (multiline string, default "").
- Settings → Appearance section adds a <textarea id="custom-css">.
- PUT /api/config already handles arbitrary keys — extend it if needed.
- All page templates include the CSS in a <style> block in <head>.
- Save + immediate preview (no page reload needed if injected into a
  <style> tag via JS).

Files to touch:
  config.py          — add CUSTOM_CSS to known keys / validation
  web/main.py        — serve custom CSS, validate (length cap ~64 KB)
  web/templates/     — base template injects CSS; settings textarea
  tests/test_custom_css.py — new tests

Verify: run pytest (338+ tests green). Commit. Update HANDOFF.md.
```
