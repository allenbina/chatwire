# Handoff — Phase 27: Fix MEDIUM + Ship Issue #85

> Phase 26 audit complete. 787 pytest + 163 Vitest — all passing.

## §1 Current state

- Branch: `main`
- Version: 1.11.0 (deployed on mbair)
- All doctor-passed chunks audited — see `docs/AUDIT-REPORT.md`
- 1 MEDIUM item needs fixing; 0 LOW items
- Next feature: issue #85 (tapbacks + inline replies + read receipts)

## §2 What shipped in Phase 26

Ran a full audit of every doctor-passed chunk from Phases 1–20.
Results written to `docs/AUDIT-REPORT.md`.

**Findings:**
- 16 of 17 doctor-passed chunks → HIGH confidence (code exists, tests pass)
- 1 chunk → MEDIUM: Phase 17 logout icon is a plain text `<a>` link,
  no `<LogOut />` icon from lucide-react is rendered.
- 0 LOW, 0 DEPRECATED items.

## §3 Follow-ups / next tasks

1. **[MEDIUM fix]** Add `LogOut` icon to the sign-out link in `SettingsPage.tsx:2276`
   - Import `LogOut` from `lucide-react`
   - Wrap: `<LogOut className="inline-block w-4 h-4 mr-1" /> Sign out`
   - Run Vitest to confirm no regressions

2. **[Feature #85]** Tapbacks + inline replies + read receipts
   - Tapback reactions on messages (emoji picker anchored to bubble)
   - Inline reply threading (quoted message preview in ComposeBox)
   - Read receipt indicators in MessageBubble (distinct from delivery status)
   - API: `POST /api/ui/messages/{id}/tapback`, `GET /api/ui/messages/{id}/tapbacks`
   - Backend: new `tapbacks` table in chat_db.py
   - Tests: Vitest for new components; pytest for new endpoints

## §4 Architecture notes

- Sandbox tiers: ui < notify < official < core (all verified in bridge.py)
- Read state: cross-interface, persisted to `~/.chatwire/read_state.db`
- Anti-spam: token bucket (20/60s) + 6-step escalating fuse in chat_send.py
- Plugin management: install/uninstall via pip subprocess in api_ui.py
- CSS themes: HSL-native in `web/frontend/src/styles/schemes.css`

## §5 Deployment notes

- No version bump needed for the MEDIUM fix (icon only, no API change)
- Issue #85 will require a version bump (new DB table + new API endpoints)
- Visual QA requires mbair GUI — cannot be done headless; note in HANDOFF

## §6 Next prompt

```
Read docs/HANDOFF.md in full. This is your state file.

STATE: Phase 27 — Fix MEDIUM item, then begin issue #85.
  787 pytest, 163 Vitest — all passing.
  See docs/AUDIT-REPORT.md for full audit results.

YOUR JOBS (in order):

1. Fix the MEDIUM item from the audit:
   File: web/frontend/src/pages/SettingsPage.tsx
   Line: 2276
   What: Add a LogOut icon from lucide-react to the sign-out link.
   How: Import LogOut from 'lucide-react'. Change:
     <a href="/logout" className="hover:text-foreground">Sign out</a>
   To:
     <a href="/logout" className="flex items-center gap-1 hover:text-foreground">
       <LogOut className="w-4 h-4" />Sign out
     </a>
   Run: npm --prefix web/frontend test -- --run  (163 must still pass)
   Commit: "fix: add LogOut icon to sign-out link in settings footer"

2. Implement issue #85 — Tapbacks + inline replies + read receipts.
   Break into commits:
   a. Backend: add tapbacks table to chat_db.py + CRUD in new tapbacks.py
   b. API: POST /api/ui/messages/{id}/tapback + GET tapbacks endpoint in api_ui.py
   c. React: TapbackPicker component + tapback display on MessageBubble
   d. React: InlineReplyBar in ComposeBox (quoted message preview)
   e. React: read receipt dots/ticks in MessageBubble (distinct from delivery status)
   f. Tests: Vitest + pytest for all new code
   Run full test suite after each commit. All 787+ pytest + 163+ Vitest must pass.

3. Bump version to 1.12.0:
   - Edit _version.py
   - Update CHANGELOG.md
   - Commit, tag v1.12.0, push

4. Ship to mbair (follow the release pipeline in memory/feedback_headless.md).

5. Rewrite HANDOFF.md §1–§6 when done.

NOTE: Run pytest as: python3 -m pytest tests/ --tb=short -q
NOTE: Run vitest as: npm --prefix web/frontend test -- --run
NOTE: Visual QA (screenshots) not possible headless — note in HANDOFF.
```
