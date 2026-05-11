# Handoff — Phase 21: UI Fixes + SMS Colors + Polish

> Phase 20 complete (anti-spam hardening, escalating fuse, lockout screen,
> unlock codes, Google Form setup). v1.12.0 on mbair. 144 Vitest, 737 pytest.

## 1. State

- **mbair**: v1.12.0 deployed and healthy.
- **Tests**: 144 Vitest, 737 pytest. All green.

## 2. Chunks

### Chunk 1: SMS bubble color + remove "sent" badge

1. **Add SMS color variables to all 21 schemes** in `schemes.css`:
   - `--msg-sms` — SMS bubble background (each theme picks its own green)
   - `--msg-sms-text` — text on SMS bubble
   - Add to the `:root` (Dracula) and every `[data-theme="..."]` block
   - Register in `@theme` block in index.css: `--color-msg-sms: hsl(var(--msg-sms))`
   - For Dracula: `--msg-sms: 135 94% 65%` (green), `--msg-sms-text: 231 15% 18%`
   - For each theme: pick a green from their palette that works with their bg

2. **Update MessageBubble.tsx** to use SMS color:
   - If `msg.service === "SMS"` and `msg.from_me`: use `bg-msg-sms text-msg-sms-text`
   - If iMessage and `msg.from_me`: use `bg-primary text-primary-foreground` (existing)
   - If received: use `bg-msg-them text-foreground` (existing)

3. **Remove "sent" badge** from DeliveryBadge:
   - Delete the `status === 'sent'` case entirely
   - Only show: "failed" (red) and ghost/pending states
   - "Delivered" can stay as a subtle indicator for iMessage

4. Run: `npm run build && npm test -- --run`
   Commit. Push.

### Chunk 2: SMS fallback — one bubble not two (#60)

1. **Backend check**: When a message has `fell_back_to_sms: true`, the API
   returns both the failed iMessage attempt AND the successful SMS send as
   separate message rows. Check `web/api_ui.py` or `web/main.py` message
   query — see if we can merge them server-side.

2. **If server-side merge is complex**, do it client-side in MessageList:
   - Detect consecutive messages from the same sender with same text
     where one is `status: "failed"` and the next is `service: "SMS"`
   - Render only the SMS one with a small note:
     "iMessage unavailable — sent via SMS"
   - Use the SMS bubble color

3. Run tests. Commit. Push.

### Chunk 3: Self-chat formatting (#59)

1. **Detect self-chat** in ChatPage or MessageList:
   - All messages have `from_me: true` — no incoming messages
   - Or: the handle matches one of the user's self handles

2. **Fix layout for self-chat**:
   - Option A: alternate alignment (odd messages left, even right) — looks like a conversation with yourself
   - Option B: all left-aligned, no bubble color — like a note/journal view
   - Option C: keep right-aligned but add more vertical spacing between bubbles
   - Recommend Option A — most intuitive

3. Run tests. Commit. Push.

### Chunk 4: VCF contact cards inline (#58)

1. **Detect VCF attachments** in MessageBubble:
   - `att.kind === 'file'` and filename ends with `.vcf`
   - Or check MIME type if available

2. **Parse VCF** — simple regex, vCard format is text:
   ```
   BEGIN:VCARD
   FN:John Smith
   TEL:+15551234567
   EMAIL:john@example.com
   END:VCARD
   ```
   Extract: FN (full name), TEL (phone), EMAIL, ORG (company)

3. **Render inline card** instead of download link:
   - Contact name (bold)
   - Phone number(s)
   - Email(s)
   - Small "Save contact" download link at bottom

4. Run tests. Commit. Push.

### Chunk 5: Visual polish + ntfy config move + deploy

1. **Move ntfy config out of Notifications section** (#52):
   - ntfy-specific settings (URL, topic) should be in the ntfy plugin's
     own accordion in the Plugins page
   - General Notifications section keeps only: per-plugin enable/disable,
     depth dropdown, hiatus toggle, reminder toggle

2. **Visual polish** (#42) — port spacing from old CSS:
   - Compare current UI against `git show a026de1:web/static/style.css`
   - Focus on: conversation list row padding, message spacing,
     compose box height, header sizing
   - Don't change colors (that's the scheme's job) — only spacing/sizing

3. Deploy to mbair:
   ```bash
   SITE="/Users/allen/.local/pipx/venvs/chatwire/lib/python3.14/site-packages/web"
   ssh mbair "rm -rf $SITE/frontend/dist"
   scp -r web/frontend/dist mbair:"$SITE/frontend/dist"
   ssh mbair "/bin/launchctl kickstart -k gui/501/dev.chatwire.web"
   ssh mbair "/usr/bin/curl -sf localhost:8723/healthz"
   ```

4. Notify:
   ```bash
   curl -s -d "Phase 21 complete — SMS colors, self-chat fix, VCF cards, polish" ntfy.sh/p9SKpYzY70LlyK1N
   ```

## 3. Follow-ups (not in this phase)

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

STATE: Phase 21 — UI Fixes + SMS Colors + Polish.
  Chunks 1-4 committed. Chunk 5 Step 1 committed (0a48011).
  v1.12.0 on mbair. 144 Vitest, 737 pytest — all green before Chunk 5.

PRIORITY: CONTINUE Chunk 5 — Visual polish + deploy.
  Step 1 (ntfy config move) is already done and pushed. Skip it.

STEP 1 (DONE): ntfy config moved to PluginsPage ✓

STEP 2: Visual polish (#42)
  Compare current UI against: git show a026de1:web/static/style.css
  Focus on: conversation list row padding, message spacing,
    compose box height, header sizing.
  Do NOT change colors — only spacing/sizing.

STEP 3: npm run build && npm test -- --run
  Fix failures. Commit when green. Push.

STEP 4: Deploy to mbair:
  SITE="/Users/allen/.local/pipx/venvs/chatwire/lib/python3.14/site-packages/web"
  ssh mbair "rm -rf $SITE/frontend/dist"
  scp -r web/frontend/dist mbair:"$SITE/frontend/dist"
  ssh mbair "/bin/launchctl kickstart -k gui/501/dev.chatwire.web"
  ssh mbair "/usr/bin/curl -sf localhost:8723/healthz"

STEP 5: Notify:
  curl -s -d "Phase 21 complete — SMS colors, self-chat fix, VCF cards, ntfy move, polish" ntfy.sh/p9SKpYzY70LlyK1N

NOTE: Run pytest as: python3 -m pytest tests/ --tb=short -q
```
