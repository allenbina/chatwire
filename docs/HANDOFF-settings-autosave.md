# HANDOFF: Settings Auto-Save on Change

## Problem

The Settings page has multiple "Save" buttons across different sections. When a user changes a setting, they clearly want it saved — the explicit save step is unnecessary friction. Some sections (Advanced toggles, MCP) already auto-save on change; the rest should follow suit.

## What exists today

**File:** `web/frontend/src/pages/SettingsPage.tsx`

### Already auto-saving (leave alone):
- **Advanced Section** (port onBlur, bind/proxy/update_check onChange) — lines ~2514-2544
- **MCP Section** — toggles and selects auto-save onChange

### Still require explicit Save button:
1. **Notification Sounds** (~line 277) — form submit to `/api/ui/sounds/config`
2. **Custom CSS** (~line 452) — `handleSave()` to `/api/ui/theme-override`
3. **Notification Detail** (~line 2122) — `useSettingsMutation` to `/api/settings/notification_detail`
4. **Notification Heartbeat** (~line 2123) — `useSettingsMutation` to `/api/settings/heartbeat_alert`
5. **Notification Depth** (~line 2127) — `depthMutation` to `/api/ui/settings/notification_depth`
6. **Notification Hiatus** (~line 2124) — `useSettingsMutation` to `/api/settings/hiatus_settings`
7. **Notification Reminder** (~line 2125) — `useSettingsMutation` to `/api/settings/reminder_settings`
8. **Content Filter** (~line 2942) — `saveMutation.mutate()` to `/api/ui/plugins/content_filter/config`

### Reusable components:
- `SaveButton` component (lines 103-109) — submit button
- `SaveOk` component (lines 111-114) — green "Saved" flash, 2 seconds
- `useSettingsMutation` hook (lines 142-156) — wraps useMutation, shows 2s success flash

## What to build

### Convert all Save-button sections to auto-save on change

For each section listed above:

1. **Replace Save button click** with onChange/onBlur handlers that call the same mutation
2. **Keep the `SaveOk` flash** — show "Saved" briefly after each auto-save so the user has confirmation
3. **Debounce text inputs** — for free-text fields (Custom CSS textarea, port number), save on blur, not on every keystroke. For checkboxes, selects, toggles: save immediately on change.
4. **Remove the Save button** from each section after converting

### Pattern to follow

The Advanced section already does this correctly. Example from ~line 2532:

```tsx
// Toggle → immediate save
<Switch checked={updateCheck} onCheckedChange={(v) => {
  setUpdateCheck(v)
  saveUpdateCheck(v)  // saves immediately
}} />
```

For text fields, use onBlur:
```tsx
<Input value={port} onChange={e => setPort(e.target.value)}
       onBlur={() => savePort()} />
```

### Specific notes per section

**Notification Sound config:** Currently a form with a submit button. Change each select/toggle to auto-save its own value via individual PATCH or the existing POST with the full config object on each change.

**Custom CSS:** This is a textarea — save on blur (when user clicks away). Show "Saved" flash. Do NOT save on every keystroke.

**Notification Detail/Heartbeat/Hiatus/Reminder:** These use `useSettingsMutation`. Change each input's onChange to call `mutate()` directly (or onBlur for text fields). Remove the form wrapper and Save button.

**Content Filter:** Toggle-heavy — each toggle should save immediately. Text fields (blocked words list) save on blur.

## Files to modify

| File | Change |
|------|--------|
| `web/frontend/src/pages/SettingsPage.tsx` | Convert 8 sections from explicit Save to auto-save on change |

## Acceptance criteria

- [ ] All settings sections auto-save on change (toggles, selects) or on blur (text inputs)
- [ ] No Save buttons remain in Settings (except theme pack creation which is a deliberate "create new" action, not a settings change)
- [ ] `SaveOk` "Saved" flash still appears briefly after each save
- [ ] Custom CSS saves on blur, not on every keystroke
- [ ] TypeScript compiles cleanly (`npx tsc --noEmit`)
- [ ] No regressions — each endpoint still receives the same payload format

## Do NOT

- Add new npm dependencies
- Add debounce libraries — onBlur is sufficient for text fields
- Change the backend API endpoints or payload formats
- Remove the `SaveButton` or `SaveOk` components from the file (other code might use them)
- Touch theme pack creation ("Save as new theme pack" is a create action, not a settings change)
