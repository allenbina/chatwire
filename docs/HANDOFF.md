# Handoff — Phase 18: Bug Fixes

> v1.12.0 shipped. 132 Vitest, 15 E2E, 615 pytest — all green.

## 1. State

- **mbair**: v1.12.0 deployed and healthy.
- **Tests**: 132 Vitest, 15 E2E, 615 pytest. All green.

## 2. Bugs to fix

### Chunk 1: Link previews + video fallback + popout window

1. **Link previews not rendering (#30)**:
   - The backend returns a `link_preview` object on messages that have URLs:
     `{url, domain, image_path}`
   - The old Jinja2 template rendered these as cards with image + domain + URL
   - Check `MessageBubble.tsx` — it likely ignores the `link_preview` field
   - Fix: render a `<a>` card with preview image, domain text, and URL when
     `msg.link_preview` exists
   - Reference the old template: `git show a026de1:web/templates/_messages.html`
     (search for `link_preview`)

2. **Video fallback (#32)**:
   - When a browser can't play HEVC video, show a download link instead of
     the browser's error message
   - Add `onError` handler to any `<video>` element in MessageBubble.tsx:
     ```tsx
     onError={(e) => {
       const video = e.currentTarget
       const link = document.createElement('a')
       link.href = video.src
       link.download = ''
       link.className = '...'
       link.textContent = 'Download video'
       video.replaceWith(link)
     }}
     ```
   - Or use React state: `const [videoError, setVideoError] = useState(false)`
     and conditionally render download link vs video element

3. **Popout opens in tab instead of window (#35)**:
   - In `ChatPage.tsx`, the popout link uses `<a href target="_blank">`
   - Change to `onClick` handler with `window.open(url, '_blank', 'width=480,height=720')`
   - Prevent default link behavior

4. Run: `npm run build && npm test -- --run`
   Commit. Push.

### Chunk 2: Bubble shapes + about section + contact photos

1. **Bubble shapes lost (#33)**:
   - The old UI had `rounded-2xl` with `rounded-br-sm` for sent and
     `rounded-bl-sm` for received — the signature iMessage look
   - Check `MessageBubble.tsx` current border-radius classes
   - Restore: sent bubbles get `rounded-2xl rounded-br-sm`, received get
     `rounded-2xl rounded-bl-sm`
   - Should use structural theme var `--radius-bubble` for the main radius
     but always use `rounded-br-sm` / `rounded-bl-sm` for the tail corner

2. **About section out of accordion (#31)**:
   - In `SettingsPage.tsx`, move the About info (version, Python, macOS,
     uptime, license) out of the accordion
   - Render it as plain text below the accordion, smaller font, muted color
   - No collapse/expand needed — it's always visible

3. **Contact photos not showing (#34)**:
   - Check if `ConversationList.tsx` and `ChatPage.tsx` render `<img>` for
     contact avatars using the `/avatar?handle=...` endpoint
   - The backend serves contact photos from macOS Contacts.app
   - If the `<img>` is missing or the endpoint isn't being called, add it
   - Use the same fallback pattern as the old UI: show initials when no
     photo available
   - Check the Avatar component from shadcn — it has `AvatarImage` +
     `AvatarFallback` which is exactly this pattern

4. Run: `npm run build && npm test -- --run`
   Commit. Push.

### Chunk 3: Tests + deploy

1. Add regression tests for each fix:
   - Link preview renders when msg.link_preview exists
   - Video element has onError handler
   - Popout triggers window.open (mock window.open, verify called)
   - Sent bubble has rounded-br-sm, received has rounded-bl-sm
   - About section is NOT inside an accordion
   - Avatar img src includes /avatar endpoint
   ~6-8 new tests

2. Run full suite: `npm run build && npm test -- --run`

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
   curl -s -d "Phase 18 complete — 6 bugs fixed + deployed" ntfy.sh/p9SKpYzY70LlyK1N
   ```

## 3. Follow-ups (not in this phase)

- #20 Automation engine
- #28 Trigger grammar
- #27 MQTT output
- #23 Data exposure warning
- #14 Theme plugin registration
- #15 Per-theme custom CSS scoping
- #36 Pinnable settings
- #37 Theme picker dropdowns
- #38 Photo CDN
- #39 Full semantic color picker
- #40 CSS library evaluation
- #41 Demo app with sample data
- #21, #22 Documentation
- #24 Discord server
- #25 Uninstaller
- #1 Mac DMG
- #2 Custom marketplaces

## 6. Next prompt

```
Read docs/HANDOFF.md in full. This is your state file.

STATE: Phase 18 — Bug Fixes.
  v1.12.0 on mbair. 132 Vitest, 15 E2E, 615 pytest — all green.

PRIORITY: Chunk 1 — Link previews + video fallback + popout window.

STEP 1: Fix link previews (#30)
  Read MessageBubble.tsx. Check if it handles msg.link_preview.
  If not, add a link preview card: image + domain + URL.
  Reference old template: git show a026de1:web/templates/_messages.html
  (search for link_preview).

STEP 2: Fix video fallback (#32)
  Add onError handler to <video> elements in MessageBubble.tsx.
  On error, replace with a download link. Use React state approach:
  const [videoError, setVideoError] = useState(false)

STEP 3: Fix popout window (#35)
  In ChatPage.tsx, change popout from <a target="_blank"> to
  onClick with window.open(url, '_blank', 'width=480,height=720').

STEP 4: npm run build && npm test -- --run
  Fix any failures. Commit when green. Push.

Then continue to Chunks 2 and 3 per specs above.

After EACH chunk — commit, push, and notify:
  curl -s -d "Phase 18 Chunk N complete — <summary>" ntfy.sh/p9SKpYzY70LlyK1N

The loop script auto-deploys frontend dist to mbair after each session.
```
