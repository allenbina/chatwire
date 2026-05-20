# Handoff: No Phone Home + CI Test Runner

## Context

chatwire claims zero telemetry but makes outbound requests without user consent. Three places phone home: version check (daily, automatic), plugin registry (on page open), plugin state/updates (on page open). All need to be gated behind explicit user action.

Also: no CI test runner exists. Bugs like the `from push import` sat undetected for weeks. Need pytest + vitest on push.

## Philosophy

Nothing phones home without the user either opting in or clicking a button. Default is always off/manual.

---

## Task 1: Version Check — Onboarding Opt-In

### Current behavior
`web/version_check.py` checks PyPI once per day automatically. No setting to disable.

### Target behavior
- Add a config key: `web.update_check` (boolean, default `false`)
- During onboarding (`chatwire setup` / first-run wizard), ask: "Check for updates? chatwire will check PyPI once per day for new versions." Yes/No.
- If yes, set `web.update_check: true` in config.json
- `version_check.py` reads this setting — if false, never fires
- Settings UI: toggle under Advanced to change later
- The banner in the web UI only shows if the check is enabled AND a new version exists

### Files
- `web/version_check.py` — add config check before fetching
- `config.py` — add `web.update_check` to schema, default false
- `chatwire_cli.py` (cmd_init) — add the onboarding question
- `web/setup_wizard.py` — add to web wizard if it exists
- Frontend Settings (Advanced section) — add toggle

---

## Task 2: Plugin Page — Manual Refresh

### Current behavior
`web/registry.py` fetches the plugin marketplace registry. `plugin_state.py` checks PyPI for plugin updates. Both fire on page load.

### Target behavior

**Plugin marketplace (registry):**
- Do NOT fetch on page open by default
- Show a "Refresh" button at the top of the Plugins page
- Next to it: a small toggle "Auto-refresh on open" (default off)
- Show "Last refreshed: [timestamp]" (or "Never" if never refreshed)
- Store the toggle + last refresh timestamp in config.json under `web.plugin_registry_auto_refresh` (boolean, default false) and cache the registry response locally

**Plugin updates:**
- Same pattern: manual "Check for updates" button
- Toggle "Auto-check on open" (default off)  
- "Last checked: [timestamp]"
- Store under `web.plugin_updates_auto_check` (boolean, default false)

### Files
- `web/registry.py` — don't fetch on import/init, add an explicit `refresh()` method
- `web/api_ui.py` — add endpoints: `POST /api/ui/plugins/marketplace/refresh`, `GET /api/ui/plugins/marketplace/status` (returns last_refreshed + auto_refresh setting)
- `plugin_state.py` — same pattern, explicit check method
- Frontend `PluginsPage.tsx` — add refresh button, toggle, last-refreshed display
- `config.py` — add the two new config keys

---

## Task 3: CI Test Runner

### Current state
No tests run on push. Self-hosted runner on plinux exists and works.

### Target
GitHub Actions workflow that runs on push to main:
- `pytest tests/ -x` (Python tests)
- `cd web/frontend && npx vitest run` (frontend tests)
- Runs on self-hosted runner (plinux)
- Fails the build if tests fail
- workflow_dispatch for manual trigger

### File
- `.github/workflows/test.yml` — new workflow

### Notes
- Don't run on every push to every branch — just main
- Don't block merges (no branch protection) — just report red/green
- Keep it simple: install deps, run tests, done

---

## Execution order

1. Version check opt-in (onboarding change + config + version_check.py)
2. Plugin page manual refresh (backend + frontend)
3. CI test runner (new workflow)

## Rules
- Default is ALWAYS off/manual for outbound requests
- Don't change any test content — just wire them to run in CI
- Commit after each task
- Run existing tests before pushing
