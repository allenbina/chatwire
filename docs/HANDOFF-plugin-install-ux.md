# HANDOFF: Plugin Install/Uninstall UX Improvements

## Problems

1. **Plugin install is blocking.** The `InstallOverlay` is a modal dialog that takes over the screen while pip runs (can take 30+ seconds). User can't do anything else. Move progress notifications to the top bar (same pattern as `UpdateBanner`).

2. **Uninstall not discoverable.** The `RemoveDialog` exists and the backend DELETE endpoint works (`/api/ui/plugins/{name}`), but users can't find the uninstall button. Make it more visible.

3. **Install failure: `chatwire-example` not on PyPI.** The registry (`plugins.json`) lists `chatwire-example` with `"pypi": "chatwire-example"` but it's not published to PyPI. This is a data issue, not a code bug — but the error message shown to the user is raw pip output. Show a friendlier error.

4. **chatwire-ha still showing in plugin list on mbair.** The plugin was deleted from the repo but may still be pip-installed in the pipx venv on mbair, or referenced in config. Clean up on deploy.

## What exists today

### Install flow
- **Frontend:** `InstallOverlay` component (PluginsPage.tsx ~line 937) — modal `Dialog` with 3 fake progress steps
- **Backend:** `POST /api/ui/plugins/install` (api_ui.py ~line 2149) — runs `pip install`, returns result
- Steps are fake — all 3 flip to done/error when the single API call completes
- The dialog blocks all UI interaction until install finishes or fails

### Uninstall flow
- **Frontend:** `RemoveDialog` component (PluginsPage.tsx ~line 1017) — confirmation dialog with purge checkbox
- **Frontend:** `removeMutation` (PluginsPage.tsx ~line 1259) — DELETE `/api/ui/plugins/${name}?dist_name=X&purge=Y`
- **Backend:** `DELETE /api/ui/plugins/{name}` (api_ui.py ~line 2195) — runs pip uninstall + optional purge
- **Where is the button?** Look for `onRemove` prop on the installed plugin card component — it's there but may be hard to find visually

### Update banner pattern (model to follow)
- `UpdateBanner.tsx` — non-blocking banner at top of page
- Shows progress, success, failure inline without blocking

## What to build

### 1. Replace blocking install modal with top-bar notification

**Delete** the `InstallOverlay` modal dialog component.

**Add** an install notification to the existing top-bar notification area (or create a `PluginInstallBanner` component similar to `UpdateBanner`):

```
┌─────────────────────────────────────────────────────────────────┐
│ 📦 Installing chatwire-ntfy…                              [✕]  │
└─────────────────────────────────────────────────────────────────┘
```

States:
- `installing` — "Installing {name}..." with spinner
- `success` — "Installed {name} ✓" with auto-dismiss after 5s
- `failed` — "Failed to install {name}: {error}" with dismiss button

The user can continue browsing, switching pages, etc. while install runs.

**Implementation approach:**
- Add install state to the zustand store (`store.ts`) or use a simple context:
  ```ts
  installProgress: { name: string; status: 'installing' | 'success' | 'failed'; error?: string } | null
  ```
- Render the banner in `Layout.tsx` (or wherever UpdateBanner renders) so it's visible on every page
- The install API call is fire-and-forget from the plugins page — status updates via the store

### 2. Make uninstall button more visible

In the installed plugins list, each plugin card should have a visible "Remove" or trash icon button. Check the current `InstalledPluginCard` (or equivalent component) — if the remove button is hidden in a dropdown or submenu, move it to a visible position.

**Rules:**
- Built-in plugins (no `dist_name`) should NOT show Remove
- Third-party plugins should show a red trash/remove icon or "Uninstall" text button
- Keep the confirmation dialog (`RemoveDialog`) — it already has a purge checkbox

### 3. Better error messages

In the install banner's error state, transform common pip errors:

| Raw error | User-friendly message |
|---|---|
| `Could not find a version that satisfies` | "Package not found on PyPI. It may not be published yet." |
| `No matching distribution found` | same as above |
| `pip install failed (exit 1)` prefix | Strip the prefix, show just the meaningful part |
| Network errors | "Network error — check your internet connection." |

### 4. Clean up chatwire-ha on deploy

This is a deploy-time task, not a code change:
```bash
# On mbair, check and remove:
ssh allen@allens-macbook-air "~/.local/pipx/venvs/chatwire/bin/pip list 2>/dev/null | grep -i ha"
ssh allen@allens-macbook-air "~/.local/pipx/venvs/chatwire/bin/pip uninstall -y chatwire-ha 2>/dev/null; echo done"
```

Also delete the stale test file:
- `tests/test_ha_integration.py` — tests a deleted plugin

## Files to modify

| File | Change |
|------|--------|
| `web/frontend/src/pages/PluginsPage.tsx` | Remove `InstallOverlay` modal, trigger install via store, make Remove button visible |
| `web/frontend/src/store.ts` | Add `installProgress` state + actions |
| `web/frontend/src/components/Layout.tsx` | Render `PluginInstallBanner` alongside `UpdateBanner` |
| `web/frontend/src/components/PluginInstallBanner.tsx` | New component — non-blocking install progress banner |
| `tests/test_ha_integration.py` | Delete this file |

## Acceptance criteria

- [ ] Plugin install runs in the background — user can navigate away from plugins page
- [ ] Install progress shown as a top-bar banner (not a blocking modal)
- [ ] Install success auto-dismisses after 5 seconds
- [ ] Install failure shows a human-readable error message
- [ ] Remove/Uninstall button is clearly visible on third-party plugin cards
- [ ] Built-in plugins do NOT show Remove
- [ ] `tests/test_ha_integration.py` deleted
- [ ] TypeScript compiles cleanly (`npx tsc --noEmit`)

## Do NOT

- Add new npm dependencies
- Change the backend install/uninstall API endpoints
- Add real streaming progress (the pip call is a single blocking operation — fake steps are fine as long as the UI isn't blocking)
- Modify plugins.json registry data (the `chatwire-example` not-on-PyPI issue is a publishing task, not a code fix)
- Touch plugin sandboxing or verification logic
