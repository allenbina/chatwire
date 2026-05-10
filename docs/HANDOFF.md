# Handoff — Phase 18: Bug Fixes (complete)

> v1.12.0 shipped. 144 Vitest, 15 E2E, 615 pytest — all green.
> Phase 18 all 6 bugs fixed and deployed to mbair.

## 1. State

- **mbair**: v1.12.0 deployed and healthy (`/healthz` → ok).
- **Vitest**: 144 tests (up from 132). All green.
- **Phase 18**: All three chunks shipped.

## 2. What shipped this phase

### Chunk 1 (commit a20dd8a)
1. **Link previews (#30)** — `LinkPreview` TypeScript type updated to include
   `domain` and `image_path` (matching what the backend actually sends).
   `PreviewCard` now serves the image via `/attachment?path=...&size=thumb`
   and shows `domain` as the label — matching the old Jinja2 `_messages.html`.

2. **Video fallback (#32)** — `VideoAttachment` uses `useState(false)` for
   `videoError`. On `<video onError>`, swaps the video for a `<a download>`
   link so HEVC-incapable browsers get a useful fallback.

3. **Popout window (#35)** — `ConversationHeader` now uses `<button>` +
   `window.open(url, '_blank', 'width=480,height=720,noopener')` instead of
   `<a target="_blank">`, so the popout opens as a true window, not a tab.

### Chunk 2 (commit 0cc3793)
4. **Bubble shapes (#33)** — replaced `rounded-[var(--radius-bubble)]` with
   `rounded-2xl` in all three bubble containers. The Tailwind v4 arbitrary-
   value class was conflicting with `rounded-br-sm` / `rounded-bl-sm` ordering;
   using the named class makes the CSS output order deterministic.

5. **About section (#31)** — removed About from the settings accordion.
   `AboutSection` now renders below the accordion as always-visible plain text
   (smaller font, muted color). `InfoIcon` helper removed (was only used here).

6. **Contact photos (#34)** — `ConversationList` and `ConversationHeader`
   (ChatPage) now include `<AvatarImage src="/avatar?handle=...">` inside the
   shadcn `Avatar` shell for 1:1 conversations. `AvatarFallback` (initials)
   shows automatically when the endpoint returns no image.

### Chunk 3 (commit 7d293d8)
- Added `MessageBubble.test.tsx` (6 new tests):
  link preview renders, preview img uses /attachment endpoint, video onError
  replaces element with download link, bubble corner classes.
- Added 2 tests to `ConversationList.test.tsx`:
  avatar img has `/avatar?handle=` src for 1:1, no avatar img for groups.
  Added `@radix-ui/react-avatar` mock so AvatarImage renders unconditionally
  in jsdom (radix removes the img from DOM on load error in jsdom).
- Deployed dist to mbair; health check confirmed green.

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

STATE: Phase 18 complete — all 6 bugs fixed and deployed.
  v1.12.0 on mbair. 144 Vitest, 15 E2E, 615 pytest — all green.

Pick the highest-value item from §3 (Follow-ups) and implement it.
Suggested next: #20 Automation engine or #36 Pinnable settings.

Before starting, check the issue tracker / any relevant design docs.
Implement, test (npm run build && npm test -- --run), commit, push.
Update HANDOFF.md when done. Notify ntfy.sh/p9SKpYzY70LlyK1N on completion.
```
