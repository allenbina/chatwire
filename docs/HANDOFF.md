# Handoff — Phase 20: Anti-Spam Hardening + Unlock Code System

> Phase 19 complete. Plugin management, log viewer, marketplace shipped.
> v1.12.0 on mbair. 144 Vitest, 737 pytest. All green.

## Overview

Make anti-spam invisible, always-on infrastructure. Escalating fuse chain.
Google Form-based unlock process for permanent lockouts.
Email: chatwireapp@gmail.com

## Chunks

### Chunk 1: Remove anti-spam UI + harden core fuse

1. **Remove from Settings UI**:
   - Delete anti-spam accordion from SettingsPage.tsx
   - Delete spam whitelist textarea + related API endpoints
   - Delete any enable/disable toggle
   - Anti-spam is always on, no user config

2. **Harden chat_send.py** — escalating fuse:
   - State file: `~/.chatwire/fuse_state.json`
     ```json
     {"step": 0, "cooldown_until": null, "last_trigger": null, "triggers_1h": 0}
     ```
   - On broadcast detected: increment step (cap at 6), set cooldown:
     - Step 1: 5 min
     - Step 2: 30 min
     - Step 3: 2 hours
     - Step 4: 24 hours
     - Step 5: 24 hours
     - Step 6: permanent (requires unlock code)
   - If triggered again within 1 hour of last trigger: skip to next step
   - All send paths check fuse: if `now < cooldown_until` → `RateLimitError`
   - Remove any whitelist bypass code paths

3. **Machine-bound unlock code** (generated on step 4+):
   - Format: `CW-XXXX-YYYY`
   - XXXX = first 4 hex chars of `sha256(machine_id + first_run_ts)`
   - YYYY = random 4 hex chars per lockout event
   - Machine ID on macOS: `ioreg -rd1 -c IOPlatformExpertDevice` → IOPlatformUUID
   - Fallback: `sha256(hostname + username)`
   - Written to `~/.chatwire/lockout.json`

4. **API endpoint**: `GET /api/ui/fuse-status`
   - Returns: `{locked, step, cooldown_remaining_s, unlock_code}`

5. Run: `python3 -m pytest tests/ --tb=short -q`
   Commit. Push.

### Chunk 2: Compose box cooldown UI (steps 1-3)

1. **Update ComposeBox.tsx**:
   - Poll `GET /api/ui/fuse-status` (on mount + after each send attempt)
   - When locked (steps 1-3): replace textarea + buttons with:
     ```
     ⏸ Sends paused for 4:32 — chatwire detected a broadcast pattern.
        Normal chatting resumes soon.
     ```
   - Countdown timer updates every second
   - When cooldown expires: restore compose box (re-fetch status)
   - Rest of UI stays normal

2. Run: `npm run build && npm test -- --run`
   Commit. Push.

### Chunk 3: Full lockout screen (steps 4-6)

1. **Create LockoutOverlay.tsx**:
   - Shown when fuse step >= 4 (check fuse-status on load)
   - Replaces chat area content
   - Centered chatwire logo (use favicon SVG)
   - Warm, firm message:
     ```
     Outbound messaging is locked.

     Chatwire was made to help you stay connected with the
     people you care about — not for bulk or automated messaging.

     If this was a mistake, we'd love to help.
     ```
   - Steps 4-5: countdown timer ("Resumes in 23:45:12")
   - Step 6: unlock code display + Google Form link + unlock code input field

2. **Unlock code input** (step 6):
   - Text field: "Paste your unlock code"
   - `POST /api/ui/unlock` with `{code: "UL-XXXX-XXXX"}`
   - Backend validates: `hmac_sha256(cw_code, secret)` matches
   - Valid → reset fuse to step 0, clear lockout.json, reload
   - Invalid → "Invalid code"
   - HMAC secret: generate a random 32-byte hex string, store in
     `~/.chatwire/config.json` as `unlock_secret` (generated on first run)

3. Run: `npm run build && npm test -- --run`
   Commit. Push.

### Chunk 4: Server-side send blocking + notifications

1. **Block ALL send paths**:
   - `POST /send` → 429 with `{cooldown_remaining, step, message}`
   - `POST /api/v1/send` → 429 (API key users)
   - `ctx.send_text()` / `ctx.send_file()` → raise `RateLimitError`
   - Include friendly message in 429 response body

2. **Notify on trigger** through all notify plugins:
   - Fire `SanitizedEvent(event="anti_spam_triggered", ...)`
   - All enabled notify plugins (ntfy, Apprise, web push) receive it

3. Run tests. Commit. Push. Deploy to mbair.

### Chunk 5: Google Form Apps Script + setup docs

1. **Write `docs/admin/unlock-apps-script.js`**:
   - `onFormSubmit(e)`: log submission, count machine prefix priors
   - `onEdit(e)`: on Approval column change, generate HMAC unlock code,
     email user from chatwireapp@gmail.com
   - `computeHmac(code, secret)`: HMAC-SHA256, format as UL-XXXX-XXXX
   - Email templates for approval and denial

2. **Write `docs/admin/unlock-setup.md`**:
   - Step-by-step: create Form, link Sheet, paste Apps Script,
     set HMAC_SECRET in Script Properties, configure triggers,
     share Sheet with mods
   - Include the HMAC secret value (must match chatwire's unlock_secret)

3. **Add Google Form URL** as a constant in the codebase:
   - Used in LockoutOverlay.tsx for the "Request unlock" link
   - Configurable via env var or config.json for self-hosters who
     want their own form

4. Commit. Push.

## 1. State

- **mbair**: v1.12.0 deployed and healthy.
- **Tests**: 144 Vitest, 737 pytest. All green.
- **Google account**: chatwireapp@gmail.com

## 2. Task list

- [x] Chunk 1: Remove anti-spam UI + harden core fuse (0f0fb52)
- [x] Chunk 1: Remove anti-spam UI + harden core fuse (0f0fb52)
- [x] Chunk 2: Compose box cooldown UI (steps 1-3) (f7b7297)
- [ ] Chunk 3: Full lockout screen + unlock input (steps 4-6)
- [x] Chunk 4: Server-side send blocking + notifications (3404283)
- [ ] Chunk 5: Google Form Apps Script + setup docs

## 3. Follow-ups (not in this phase)

- #20 Automation engine + #28 trigger grammar
- #27 MQTT output
- #37 Theme picker dropdowns
- #38 Photo CDN
- #39 Full semantic color picker
- #41 Demo app
- #42 Visual polish pass
- #43 Downloadable theme packages
- #44 Apprise notification plugin
- #52 Move ntfy config to plugin
- #53 Hiatus mode + reminders
- #21, #22 Documentation
- #24 Discord server
- #1 Mac DMG
- #2 Custom marketplaces

## 6. Next prompt

```
Read docs/HANDOFF.md in full. This is your state file.

STATE: Phase 20 — Anti-Spam Hardening + Unlock Code System.
  v1.12.0 on mbair. 751 pytest — all green.
  Chunks 1, 2, and 4 are ALREADY DONE (committed). Do NOT redo them.

PRIORITY: Chunk 3 — Full lockout screen + unlock input (steps 4-6).

NOTE: The backend send-blocking and notify hook (Chunk 4) are already
committed (3404283). Chunk 3 is purely frontend + one new backend
endpoint (POST /api/ui/unlock).

STEP 1: Add POST /api/ui/unlock to web/api_ui.py
  - Body: {code: str}
  - Validate: hmac_sha256(cw_unlock_code_from_lockout_json, unlock_secret) == code
  - unlock_secret: 32-byte hex in ~/.chatwire/config.json (generate on first run
    if absent — same pattern as existing config loading in api_ui.py)
  - Valid → reset fuse to step 0 (call _fuse.reset() or equivalent), delete
    ~/.chatwire/lockout.json, return {ok: true}
  - Invalid → return 400 {error: "Invalid code"}

STEP 2: Create web/src/LockoutOverlay.tsx
  - Shown when fuse step >= 4 (poll GET /api/ui/fuse-status on mount)
  - Replaces chat area content (see §Chunks Chunk 3 for exact copy)
  - Centered chatwire logo (use favicon SVG)
  - Steps 4-5: countdown timer ("Resumes in 23:45:12")
  - Step 6: show unlock_code from fuse-status response
           + Google Form link (use placeholder URL from config or env)
           + text input "Paste your unlock code"
           + POST /api/ui/unlock; on success reload; on failure show "Invalid code"

STEP 3: Wire LockoutOverlay into the main chat view
  - Import and render when fuse-status step >= 4

STEP 4: npm run build && npm test -- --run
  Fix failures. Commit when green. Push.

After Chunk 3 — notify:
  curl -s -d "Phase 20 Chunk 3 complete — LockoutOverlay + unlock input" ntfy.sh/p9SKpYzY70LlyK1N

Then continue to Chunk 5. Read the spec before starting.

NOTE: Run pytest as: python3 -m pytest tests/ --tb=short -q

After EACH chunk — commit, push, and notify:
  curl -s -d "Phase 20 Chunk N complete — <summary>" ntfy.sh/p9SKpYzY70LlyK1N

The loop script auto-deploys frontend dist to mbair after each session.
```
