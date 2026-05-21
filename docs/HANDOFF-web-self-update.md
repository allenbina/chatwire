# HANDOFF: Self-Update from Web UI

## Problem

The UpdateBanner currently shows "new version available" with a link to the GitHub releases page. Users have to manually SSH in and run `pipx upgrade chatwire`. All the building blocks exist — we just need to wire them together.

## What exists today

1. **`UpdateBanner.tsx`** — fetches latest release from GitHub API, compares semver against `/healthz` version. Shows a dismissible banner when newer version is available. Currently links to GitHub releases page.

2. **`chatwire_cli.py`** — `detect_install_method()` returns one of: `pipx`, `brew`, `uv`, `pyapp`, `dev`. `UPGRADE_COMMANDS` dict maps each to its shell command:
   - pipx → `pipx upgrade chatwire`
   - brew → `brew upgrade chatwire`
   - uv → `uv tool upgrade chatwire`
   - pyapp → (download DMG)
   - dev → `git pull`

3. **`/api/service/toggle`** — POST endpoint that calls `launchctl bootstrap` / `launchctl bootout` to start/stop services.

4. **`/healthz`** — returns `{"ok": true, "version": "...", "release": "1.15.0"}`.

## What to build

### Backend: `/api/ui/update` endpoint

**File:** `web/api_ui.py`

Add a POST endpoint that:

1. Detects the install method (import from `chatwire_cli` or reimplement the detection — check `sys.executable` path)
2. Runs the appropriate upgrade command via `subprocess.run()`
3. After upgrade succeeds, restarts both services via `launchctl kickstart -k`
4. Returns status: `{"ok": true, "method": "pipx", "from_version": "1.15.0", "to_version": "1.16.0"}` or `{"ok": false, "error": "..."}`

**Important considerations:**
- The web process is restarting ITSELF — run the launchctl kickstart in a subprocess that outlives the current process (e.g. `nohup` or `at now`)
- Add a brief delay before restart so the HTTP response can be sent first
- Gate behind authentication (same as other admin endpoints)
- For `pyapp` / standalone: return `{"ok": false, "method": "pyapp", "manual": true, "url": "https://github.com/allenbina/chatwire/releases/latest"}` — can't auto-update, link to download
- For `dev` (git clone): run `git pull` in the repo root, then restart

### Backend: `/api/ui/update/check` endpoint

**File:** `web/api_ui.py`

GET endpoint that returns:
```json
{
  "current": "1.15.0",
  "latest": "1.16.0",
  "update_available": true,
  "install_method": "pipx",
  "can_auto_update": true,
  "release_url": "https://github.com/allenbina/chatwire/releases/tag/v1.16.0",
  "release_notes": "..." 
}
```

Use the existing version check logic from `web/version_check.py` if it exists, or the GitHub API call that UpdateBanner already makes.

For `pyapp`/standalone: `can_auto_update: false`.

### Frontend: Update `UpdateBanner.tsx`

**File:** `web/frontend/src/components/UpdateBanner.tsx`

Replace the current "link to releases" banner with 4 action buttons:

```
┌─────────────────────────────────────────────────────────────────┐
│ ⬆ chatwire 1.16.0 is available (you're on 1.15.0)             │
│                                                                 │
│  [Update Now]   [Release Notes]   [Remind Me Later]   [✕]      │
└─────────────────────────────────────────────────────────────────┘
```

**Button behaviors:**

1. **Update Now** — POST `/api/ui/update`. Show a progress state ("Updating..."). On success, show "Updated to 1.16.0 — reloading..." and reload the page after a few seconds (the web process is restarting). On failure, show error via toast. If `can_auto_update` is false, this button should say "Download" and open the release URL in a new tab instead.

2. **Release Notes** — opens `release_url` in a new tab. Small/secondary button style.

3. **Remind Me Later** — dismisses the banner for 24 hours. Store the dismissal timestamp in localStorage (key: `chatwire_update_remind_later`). On next page load, if less than 24h have passed, don't show the banner even if an update is available.

4. **✕ (Dismiss)** — dismisses the banner for THIS version permanently. Store the dismissed version in localStorage (key: `chatwire_update_dismissed_version`). Don't show the banner again until a NEWER version is available.

**States:**
- `idle` — banner visible with all 4 buttons
- `updating` — "Updating..." with spinner, buttons disabled
- `success` — "Updated! Reloading..." then `window.location.reload()` after 3s
- `failed` — error toast, banner returns to idle
- `manual` — for pyapp/standalone: "Download" button instead of "Update Now"

### Frontend: Settings page update status

**File:** `web/frontend/src/pages/SettingsPage.tsx`

Add a small section (in the existing About/System area if one exists, or at the bottom) showing:
- Current version
- Install method
- Last update check
- "Check for updates" button (calls `/api/ui/update/check`)

This is secondary — the banner is the primary UX. Only add this if there's already an About section in Settings. If not, skip it.

## Files to modify

| File | Change |
|------|--------|
| `web/api_ui.py` | Add `/api/ui/update` POST and `/api/ui/update/check` GET endpoints |
| `web/frontend/src/components/UpdateBanner.tsx` | Replace link with 4-button banner + update flow |
| `web/frontend/src/api.ts` | Add `checkForUpdate()` and `triggerUpdate()` API functions |
| `web/frontend/src/pages/SettingsPage.tsx` | Optional: add version/update section if About area exists |

## Edge cases

- **Update while messages are sending:** The restart should wait for any in-flight sends to complete. If that's too complex, just restart — the bridge will pick up where it left off on next start.
- **Update fails midway:** The upgrade command is atomic (pipx/brew handle rollback). If the command fails, the old version is still running. Return the error.
- **No internet:** The upgrade command will fail with a network error. Return it.
- **Multiple users hitting update:** Gate with a simple lock file or in-memory flag. Return "update already in progress" if a second request comes in.

## Acceptance criteria

- [ ] `/api/ui/update/check` returns current version, latest version, install method, and whether auto-update is possible
- [ ] `/api/ui/update` runs the correct upgrade command for the detected install method
- [ ] After successful update, services are restarted automatically
- [ ] UpdateBanner shows 4 buttons: Update Now, Release Notes, Remind Me Later, ✕
- [ ] "Update Now" triggers the update and shows progress/success/failure states
- [ ] "Remind Me Later" hides banner for 24 hours (localStorage)
- [ ] "✕" hides banner for the current version permanently (localStorage)
- [ ] For pyapp/standalone: "Download" button opens release URL instead of auto-updating
- [ ] TypeScript compiles cleanly (`npx tsc --noEmit`)

## Do NOT

- Add new npm dependencies
- Change the install detection logic in chatwire_cli.py (import it or reimplement the detection)
- Auto-update without user action (no silent updates)
- Remove the existing version check toggle (`web.update_check` config)
- Touch the bridge process directly — only restart via launchctl
