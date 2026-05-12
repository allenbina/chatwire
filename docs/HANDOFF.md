# Handoff — Phase 26: Doctor-Passed Task Audit

> Phase 24-25 complete. This is a SPECIAL AUDIT phase.
> 163 Vitest, 787+ pytest — all passing.

## PURPOSE

The loop doctor previously committed partial work and marked chunks as
"done" without verifying tests or completeness. 17 doctor interventions
found across all loop runs. This audit verifies each doctor-passed chunk.

DO NOT implement new features. Only VERIFY existing work.

## Instructions

For each chunk below:
1. Read what the chunk was supposed to do
2. Check if the code actually exists and is complete
3. Run relevant tests or manual verification
4. Assign a confidence level:
   - **HIGH** — code exists, tests pass, feature works as spec'd
   - **MEDIUM** — code exists but incomplete, or untested edge cases
   - **LOW** — code is missing, broken, or was never implemented
   - **DEPRECATED** — feature was superseded by later work, skip it
5. If LOW: note what's missing in the report
6. Do NOT fix anything — just audit and report

## Chunks to audit

### Group 1: React Migration (Phases 1-8, early doctors)

Chunk 15-18 (CI, secrets docs, mobile preview, legacy UI removal):
- Check: does ci.yml exist with vitest + pytest jobs?
- Check: does docs/secrets-setup.md exist?

Chunk 19 (legacy Jinja2 UI removal):
- Check: are old templates deleted from web/templates/?
- Check: only wizard/ templates remain?

Chunk 20-22 (React password, login, sign out):
- Check: PasswordSection component exists and renders?
- Check: LoginPage component exists with POST /api/ui/auth/login?
- Check: Sign out link in settings footer?

Chunk 23-31 (tests, CI, a11y, E2E):
- Check: Vitest test files exist for major components?
- Check: Playwright E2E specs exist?
- Check: CI workflow runs on push?

### Group 2: Phase 9 — shadcn/ui migration

Chunk 2 (component migration — doctor partial ca60525):
- Check: ComposeBox uses shadcn Button/Textarea?
- Check: ConversationList uses shadcn Avatar/Badge?
- Check: SettingsPage uses shadcn Accordion?
- Check: LoginPage uses shadcn Input/Button?
- Check: MessageBubble uses shadcn Badge for delivery status?
- Check: Layout uses shadcn Sheet for mobile drawer?

### Group 3: Phase 10 — CSS-native theme system

Chunk 1 (schemes.css + themes.css):
- Check: schemes.css exists with HSL values?
- Check: themes.css exists with structural styles?
- Verify: grep -c 'data-theme' in built CSS (should be 20+)

Chunk 2 (component updates):
- Check: no remaining bg-[--color-*] arbitrary syntax?

### Group 4: Phase 11 — Plugin sandbox

Chunk 1 (SandboxedContext):
- Check: integrations/sandbox.py exists?
- Check: bridge.py has tier-gated fan-out?

Chunk 2 (frontend sandbox):
- Check: PluginFrame.tsx exists?
- Check: CSP headers in main.py?

Chunk 3 (consent UI):
- Check: tier badges in settings?

Chunks 4-5 (read state — doctor b7f5140):
- Check: read_state.py with mark_seen?
- Check: POST /api/ui/read-state endpoint?
- Check: unread pill in MessageList?
- Check: Mark all read button?

Chunk 6 (notification depth — doctor 96027e9):
- Check: SanitizedEvent preview field?
- Check: depth config in settings?

### Group 5: Phase 17 — Ready features

Chunks 4-6 (doctor 2524852):
- Check: plugin update checking?
- Check: LogsPage.tsx + GET /api/ui/logs?
- Check: logout icon?

### Group 6: Phase 19 — Plugin management

- Check: plugin_state.py?
- Check: PluginsPage.tsx?
- Check: install/uninstall endpoints?

### Group 7: Phase 20 — Anti-spam

Chunks 1-2 (fuse — doctor 071fb78):
- Check: fuse logic in chat_send.py?
- Check: cooldown banner in ComposeBox?

Chunk 4 (blocking — doctor 47cc529):
- Check: 429 on send endpoints?

Chunk 5 (Google Form):
- Check: docs/admin/ files exist?

## Output

Write results to `docs/AUDIT-REPORT.md`:

```markdown
# Doctor-Passed Task Audit Report

| Phase | Chunk | Doctor Commit | Confidence | Notes |
|-------|-------|---------------|------------|-------|

## LOW confidence items (need fixing)

## DEPRECATED items (superseded)
```

## 6. Next prompt

```
Read docs/HANDOFF.md in full. This is your state file.

STATE: Phase 26 — Doctor-Passed Task Audit.
  This is a VERIFICATION phase, not an implementation phase.
  163 Vitest, 787+ pytest — all passing.

YOUR JOB: Audit every doctor-passed chunk listed in §Chunks.

For EACH chunk:
1. Check that the described code/feature exists (grep, ls, read files)
2. Run relevant tests if applicable
3. Assign confidence: HIGH / MEDIUM / LOW / DEPRECATED
4. If LOW: note exactly what's missing

DO NOT fix anything. Only audit and report.
Write results to docs/AUDIT-REPORT.md in the format shown in §Output.
Commit and push when done.

After the audit, rewrite §6 with a prompt for Phase 27 that:
- Fixes all LOW confidence items
- Re-verifies all MEDIUM items
- Then continues with #85 (tapbacks + inline replies + read receipts)

NOTE: Run pytest as: python3 -m pytest tests/ --tb=short -q
```
