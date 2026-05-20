# HANDOFF — Remaining Chatwire Work (2026-05-20)

## What just happened

- chatwire-dev merged into chatwire (single repo now, chatwire-dev deleted from GitHub)
- chatwire-ha removed (finally, for real)
- Plugin test suites created: 147 tests across 6 plugins, all passing
- RC gates 1-3 (security, tech debt, docs) already complete from prior sessions

## Backups on plinux

- `/home/mediafront/git/chatwire-dev-backup-2026-05-20.zip` (119MB source)
- `/home/mediafront/git/chatwire-dev-history-2026-05-20.bundle` (36MB full git history)

---

## Chunk 1: Commit plugin tests + update Todoist

**Repo:** `/home/mediafront/git/chatwire`

1. `git add chatwire-plugins/*/tests/` and commit with message:
   `test: add per-plugin test suites (telegram, webhook, apprise, mqtt, ntfy, xmpp)`
2. Verify: `python3 -m pytest chatwire-plugins/*/tests/ -v --override-ini="testpaths=." --rootdir=/home/mediafront/git/chatwire`
3. Push to origin/main
4. Update Todoist (project Homelab, id `6gQc7535H2mV5HMF`):
   - Mark "Chatwire: Docker deployment option via SSH-to-host osascript" as complete (code is done, testing blocked on Docker engine)
   - API token: `/home/mediafront/.config/claude-secrets/todoist-api-token`
   - API is v1 now: `https://api.todoist.com/api/v1/tasks`

---

## Chunk 2: Docker engine on mbair

**Machine:** `ssh allen@192.168.50.89` — macOS 12.7.6 Monterey, 2017 Intel MacBook Air. allen has sudo.

**Problem:** Docker Desktop no longer supports macOS 12. Need an alternative container runtime.

**Try in order:**

1. Check what's already installed: `which docker`, `which colima`, `which lima`, `which rancher`
2. **Colima via GitHub binary** (preferred):
   - `sudo curl -L -o /usr/local/bin/colima https://github.com/abiosoft/colima/releases/latest/download/colima-Darwin-x86_64`
   - `sudo chmod +x /usr/local/bin/colima`
   - Colima needs QEMU. Check `which qemu-system-x86_64`. If missing, this is the hard part — QEMU has no standalone macOS binary, it's brew-only. If brew is the only path, note it but **do NOT start a brew install** — it compiles from source on macOS 12 and takes hours. Just document that it's needed and move on.
3. **Docker CLI binary:**
   - `curl -L https://download.docker.com/mac/static/stable/x86_64/docker-<latest>.tgz -o /tmp/docker.tgz`
   - `tar xzf /tmp/docker.tgz -C /tmp && sudo mv /tmp/docker/docker /usr/local/bin/`
4. **docker-compose binary:**
   - Download Darwin-x86_64 from `https://github.com/docker/compose/releases`
   - `sudo mkdir -p /usr/local/lib/docker/cli-plugins && sudo mv docker-compose /usr/local/lib/docker/cli-plugins/docker-compose && sudo chmod +x /usr/local/lib/docker/cli-plugins/docker-compose`
5. Start and verify: `colima start && docker ps && docker compose version`

**If colima can't work without brew-compiled QEMU:** Document the blocker. Options:
- User runs `brew install qemu` overnight (it WILL take hours)
- Test Docker deployment on plinux instead (Linux, Docker already available)
- Revisit when/if user upgrades macOS

**Do NOT:**
- Run `brew install` anything without checking if it has a bottle first (`brew info <pkg>` — look for "bottle" section, check if monterey is listed)
- Start any compile that will take more than 5 minutes
- Install Docker Desktop

---

## Chunk 3: Verify theme import cascade implementation

**Repo:** `/home/mediafront/git/chatwire`

The theme import cascade was specced in detail (2026-05-12) but may not be implemented in the frontend.

**Spec (from memory):**

Preference cascade — always prefer the theme:
| Theme has | User mode | Action |
|-----------|-----------|--------|
| No scheme | any | Keep current scheme + mode |
| Dark + Light | auto | Keep auto, set both |
| Dark + Light | dark | Keep dark, set dark scheme |
| Dark only | any | Switch to dark |
| Light only | any | Switch to light |

Color override hierarchy (top wins):
1. User color overrides (per-scheme)
2. Theme package colors
3. Base scheme from schemes.css

Theme bundle structure:
```
chatwire-theme-name/
  theme.json        ← manifest
  style.css         ← structural CSS
  scheme-dark.css   ← optional
  scheme-light.css  ← optional
  custom.css        ← optional
  plugins/          ← optional bundled UI plugins
```

**What to check:**

1. Read `web/frontend/src/pages/SettingsPage.tsx` — look for theme import logic
2. Read any theme-related files: `grep -r "theme" web/frontend/src/ --include="*.ts" --include="*.tsx" -l`
3. Check if the cascade table is implemented or just the basic "apply theme" logic
4. Check if per-scheme color overrides persist across scheme switches
5. Check if theme bundles (style + scheme + plugins) are supported or just flat themes

**Output:** Report what's implemented vs what's spec-only. For anything spec-only, note what files need changes and roughly how much work.

**Do NOT:** Implement anything. This is audit only.

---

## Chunk 4: MCP v2 implementation

**Repo:** `/home/mediafront/git/chatwire`
**Full plan:** `~/.claude/plans/linear-crafting-teapot.md`

This is 3 sessions of work. The handoff here is session 1 only.

**Session 1 scope: Backend scope model + new tools**

Read the full plan at the path above, then implement:

1. **Scope model** — 4 scopes: `mcp:read` (ON default), `mcp:send` (OFF default), `mcp:contacts` (ON), `mcp:meta` (ON)
2. **Per-tool config** — `tools: { "tool_name": { enabled: true, confirmation?: "always", contact_filter?: "all" } }` — absent keys inherit master defaults
3. **Contact filter** — whitelist (default) / all / explicit — configurable
4. **Confirmation flow** — always / contacts_only / never — per-tool overridable
5. **New tools (Phase 1):** resolve_contact, send_message_to_group, get_unread_summary, get_status, draft_message

**Key files:**
- `integrations/mcp/__init__.py` — main MCP integration, tool definitions
- `integrations/mcp/fts_index.py` — FTS5 search
- `web/mcp_sse.py` — SSE transport
- `config.py` — settings model

**Send OFF by default** — new MCP connections are read-only until user explicitly enables send.

**Do NOT:**
- Touch the frontend (that's session 2)
- Add caching (that's session 3)
- Change the transport layer (session 3)

**Tests:** Add tests for scope enforcement, contact filtering, confirmation flow. All new tools need at least one happy-path and one denied-by-scope test.

---

## Chunk 5: Blog config showcase page

**Repo:** `/home/mediafront/git/allenbina.github.io`

This is chunk 2 from the original HANDOFF-blog.md (chunk 1 — blog personalization — is done).

Create a page at `/config-showcase` (or similar) that shows all available Astro Starter Hero templates, layouts, and configuration options in one scrollable page. Purpose: let the user see everything at a glance so they can pick what they like.

1. Read the Astro Starter Hero docs/source to catalog all available:
   - Page layouts
   - Component variants
   - Color themes / config options
   - Typography options
   - Hero section variants
2. Build a single page that renders examples of each
3. Add to navigation

---

## Execution order

1. **Chunk 1** (commit + Todoist) — do first, quick
2. **Chunk 2** (Docker engine) and **Chunk 3** (theme audit) — can run in parallel
3. **Chunk 4** (MCP v2 session 1) — biggest piece, run after chunks 1-3
4. **Chunk 5** (blog) — independent, run whenever

## Do NOT

- Use brew on mbair unless absolutely no alternative exists AND the formula has a monterey bottle
- Modify plugin source code (tests only in chunk 1 verify)
- Launch chatwire go-live or propose timelines
- Create new memory files or handoff docs from within chunks
