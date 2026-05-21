# HANDOFF: Plugin Page Rework

## Problems

Multiple UX issues on the Plugins page identified in user testing:

1. **Duplicate enabled toggle.** Every plugin with `enabled` in its `SETTINGS_SCHEMA` shows two on/off toggles — the outer plugin-level toggle AND an inner "Enable stats" / "Enable ..." toggle in the settings form. They control the same value. Remove the inner one.

2. **Plugin settings have a Save button.** Should auto-save on change (same as the Settings page rework). Remove the Save button, save each field on change (toggles/selects) or blur (text fields).

3. **Theme plugins not in Installed list.** User installed `chatwire-theme-rosepine` but it doesn't appear in the Installed tab. Theme plugins register via `chatwire.theme` entry point, not `chatwire.integrations` — the installed list only scans integrations. Theme plugins need to appear in the installed list too, with an uninstall option.

4. **chatwire-ha still in Marketplace.** The remote plugin registry at `https://raw.githubusercontent.com/allenbina/chatwire-plugins/main/plugins.json` still lists `chatwire-ha`. It was deleted from the main repo but the **separate** `allenbina/chatwire-plugins` GitHub repo wasn't updated. Remove it from there. The mbair on-disk cache (`~/.chatwire/plugin_registry_cache.json`) was already cleared.

5. **Uninstall button placement.** User wants uninstall right next to the on/off toggle in the installed list header row — not hidden inside the expanded accordion. Move the trash icon to be immediately visible next to the toggle for all pip-installed plugins.

6. **Filters should apply to both Installed and Marketplace.** Currently filters (if any exist) only apply to one tab. Make them universal.

## What exists today

### Plugin discovery: `_installed_plugins()` (web/main.py ~line 2645)
- Scans `integrations/` directory for built-in plugins
- Scans `chatwire.integrations` entry points for third-party plugins
- Does NOT scan `chatwire.theme` entry points

### SchemaForm (PluginsPage.tsx ~line 547)
- Renders ALL properties from `SETTINGS_SCHEMA` including `enabled`
- Line 558: `const entries = Object.entries(props)` — no filtering

### Plugin settings save (PluginsPage.tsx ~line 914)
- Explicit Save button, `saveMutation.mutate(effectiveConfig)` on click
- `handleFieldChange` (line 732) only updates local state, doesn't save

### Remote registry (web/registry.py)
- URL: `https://raw.githubusercontent.com/allenbina/chatwire-plugins/main/plugins.json`
- 24-hour TTL cache at `~/.chatwire/plugin_registry_cache.json`

### Plugins with `enabled` in SETTINGS_SCHEMA (all have the duplicate toggle):
- `integrations/stats/__init__.py` — line 51
- `integrations/rules/__init__.py` — line 416
- `integrations/mcp/__init__.py` — line 930
- `integrations/tinfoil/__init__.py` — line 123
- `integrations/web/__init__.py` — line 42

## What to build

### 1. Filter `enabled` from SchemaForm

**File:** `web/frontend/src/pages/PluginsPage.tsx`, `SchemaForm` function (~line 558)

Change:
```tsx
const entries = Object.entries(props)
```
To:
```tsx
const entries = Object.entries(props).filter(([key]) => key !== 'enabled')
```

The outer toggle already reads/writes `config.enabled`. No functional change — just removes the visual duplicate.

### 2. Auto-save plugin settings

**File:** `web/frontend/src/pages/PluginsPage.tsx`

Change `handleFieldChange` (~line 732) to save immediately after updating local state:

```tsx
const handleFieldChange = useCallback((key: string, value: unknown) => {
  setLocalConfig((prev) => {
    const next = { ...(prev ?? configData?.config ?? {}), [key]: value }
    // Auto-save after state update
    saveMutation.mutate(next)
    return next
  })
}, [configData?.config, saveMutation])
```

Remove the Save button (lines ~914-920). Keep the SaveOk flash or use a toast.

For text fields in SchemaForm, save on blur not on keystroke. The SchemaForm `onChange` fires on every keystroke for text inputs — change text `<Input>` and `<Textarea>` to call `onChange` on blur instead.

### 3. Include theme plugins in Installed list

**File:** `web/main.py`, `_installed_plugins()` (~line 2700)

After scanning `chatwire.integrations` entry points, also scan `chatwire.theme` entry points:

```python
# Theme plugins (entry point group: chatwire.theme)
try:
    theme_eps = importlib.metadata.entry_points(group="chatwire.theme")
except Exception:
    theme_eps = []
for ep in theme_eps:
    try:
        dist = ep.dist
        dist_name = dist.metadata["Name"] if dist else ep.name
        version = dist.version if dist else None
        seen.setdefault(ep.name, {
            "name": ep.name,
            "display_name": ep.name.replace("chatwire-", "").replace("-", " ").title(),
            "description": f"Theme plugin: {ep.name}",
            "icon": "🎨",
            "schema": {},
            "config": {},
            "enabled": True,  # themes are always active once installed
            "tier": "ui",
            "dist_name": dist_name,
            "installed_version": version,
        })
    except Exception:
        pass
```

This makes theme plugins appear in the Installed tab with a trash icon for uninstall.

### 4. Remove chatwire-ha from remote registry

**Repo:** `allenbina/chatwire-plugins` (separate GitHub repo)

Clone, edit `plugins.json` to remove the `chatwire-ha` entry, commit, push. The next cache refresh (24h or after cache clear) will stop showing it.

If you can't access that repo directly, update the local fallback in `chatwire-plugins/plugins.json` in this repo and change the registry URL in `web/registry.py` to point to the main repo's copy instead:

```python
PLUGIN_REGISTRY_URL = (
    "https://raw.githubusercontent.com/allenbina/chatwire/main/chatwire-plugins/plugins.json"
)
```

This eliminates the drift between the two repos entirely.

### 5. Move uninstall button next to toggle

**File:** `web/frontend/src/pages/PluginsPage.tsx`

The `Trash2` icon button (~line 819-833) is already in the accordion trigger row next to the toggle. But it's only visible for `plugin.dist_name` (pip-installed). Verify it's clearly visible — check sizing, spacing. Per user feedback, it should be right next to the on/off toggle.

### 6. Log all plugin install/uninstall/toggle operations

**Files:** `web/api_ui.py` (install, uninstall, configure endpoints), `web/main.py` (if applicable)

Add `log.info(...)` calls for:
- Plugin install: `log.info("plugin installed: %s (signed=%s)", package_name, signed)`
- Plugin uninstall: `log.info("plugin uninstalled: %s (purge=%s)", name, purge)`
- Plugin enable/disable: `log.info("plugin %s: %s", 'enabled' if enabled else 'disabled', name)`
- Plugin config save: `log.info("plugin config saved: %s", name)`

Also emit to the log stream (`_ls.info(...)`) so they appear in the web log viewer.

## Files to modify

| File | Change |
|------|--------|
| `web/frontend/src/pages/PluginsPage.tsx` | Filter `enabled` from SchemaForm, auto-save settings, verify trash button placement |
| `web/main.py` | Add `chatwire.theme` entry point scanning to `_installed_plugins()` |
| `web/registry.py` | Change registry URL to point to main repo (optional — see item 4) |
| `web/api_ui.py` | Add logging for install/uninstall/toggle/config operations |
| `chatwire-plugins/plugins.json` | Remove `chatwire-ha` if not already done |

## Acceptance criteria

- [ ] No duplicate `enabled` toggle in plugin settings
- [ ] Plugin settings auto-save on change (toggles) or blur (text)
- [ ] No Save button in plugin settings
- [ ] Theme plugins appear in Installed tab after pip install
- [ ] Trash/uninstall icon visible next to toggle for all pip-installed plugins (including themes)
- [ ] `chatwire-ha` removed from marketplace listing
- [ ] All plugin operations logged (install, uninstall, toggle, config save)
- [ ] TypeScript compiles cleanly (`npx tsc --noEmit`)

## Do NOT

- Add new npm dependencies
- Change the plugin sandbox tiers or verification logic
- Remove built-in plugins from the installed list
- Touch the SETTINGS_SCHEMA definitions in Python (the fix is frontend-only — filter `enabled` when rendering)
- Add uninstall for built-in/core plugins (they ship with the package)
