# Docs Phase 2 — Fix docs, wire mkdocstrings

## Context

Phase 1 audit at `docs/AUDIT-docs-vs-code.md` found major drift between docs and code. A lot of features are hypothetical/untested (MCP v2, rules DSL, edit/unsend). The goal isn't perfection — it's to stop the docs from lying and set up auto-generation so they don't drift again.

## Strategy

Two sources of truth:
1. **Code docstrings** → mkdocstrings auto-generates reference pages (plugin API, settings schemas, CLI flags)
2. **Hand-written narrative** → install guides, user guide, tutorials stay manual but get corrected

## Work items (in order)

### 0. Move docs into chatwire-dev (monorepo)

The docs site was created as a separate repo (`chatwire-docs`) by mistake. Docs describe the code — they should live with the code. This also solves the mkdocstrings import problem (source is right there).

Steps:
- Copy `mkdocs.yml` and `docs/` content from `chatwire-docs` into `chatwire-dev` (the docs/ dir already exists with handoffs etc — merge the mkdocs content pages into it)
- Copy `.github/workflows/deploy.yml` from `chatwire-docs` and adapt it for the monorepo (build from `chatwire-dev/`, install chatwire as editable for mkdocstrings)
- Update GitHub Pages: enable on `chatwire-dev` repo or keep separate deploy target
- Set `docs.chatwire.app` custom domain on whichever repo serves the built site
- Archive `chatwire-docs` repo
- Test: `mkdocs build --strict` passes locally

**Decision:** GitHub Pages can only serve one site per repo. Options:
- (a) Deploy docs from chatwire-dev repo's GitHub Pages (means chatwire-dev gets `docs.chatwire.app` as custom domain)
- (b) Keep chatwire-docs as a deploy-only repo (CI in chatwire-dev builds, pushes to chatwire-docs)
- (c) Deploy to Cloudflare Pages or Netlify instead of GitHub Pages

Option (a) is simplest — chatwire-dev is a private repo so Pages won't conflict with the public chatwire repo. Do this.

### 1. Wire mkdocstrings

Now that docs are in the same repo:
- `pip install mkdocstrings[python]` and add to deploy workflow
- Add `mkdocstrings` plugin to `mkdocs.yml` with `paths: [.]` pointing at repo root
- Create a test page with `::: integrations.base` to verify it pulls docstrings

### 2. Fix plugin index lies

In `/home/mediafront/git/chatwire-docs/docs/plugins/index.md`:
- Content Filter: change from `chatwire-content-filter` to "built-in"
- Tinfoil: change from `chatwire-tinfoil` to "built-in"
- Remove fake `chatwire-stats` claim
- Add missing plugins: Telegram, Apprise (note: not Webhook until we decide if it stays)
- Mark untested plugins clearly

### 3. Fix API reference

In `/home/mediafront/git/chatwire-docs/docs/dev/api-reference.md`:
- Remove the 8 endpoints that don't exist in code
- Fix response shapes for endpoints that do exist
- Fix paths (`/automations` not `/rules`, etc.)
- Don't try to document all ~90 undocumented endpoints — that's what mkdocstrings + OpenAPI is for
- Add a note: "For the full API surface, see the OpenAPI spec at `/docs` when the server is running"

### 4. Fix feature claims

In guide pages:
- Remove "virtualized" claim from web-ui.md (MessageList is not virtualized)
- Remove "offline queue" claim from mobile/PWA docs
- Fix theme count (21 not 23)
- Fix ntfy references → apprise
- Fix rules storage location (`config.json` not `rules.json`)
- Fix MCP docs: update tool count, scopes, or mark as "docs reflect planned v2 — not yet tested"
- Fix API key scopes (5 scopes not 2)
- Fix SPA route (`/` not `/app/`)
- Mark edit/unsend as "planned, not yet implemented" or remove
- Mark rules DSL as "planned, not yet implemented" or remove

### 5. Fix CLI docs

- Fix `chatwire setup` description — it runs CLI prompts, not a web wizard
- Add `chatwire uninstall-agents`, `chatwire status`, `chatwire migrate`
- Update doctor check list
- Fix config version in examples (4 not 3)

### 6. Fix architecture doc

- Fix SPA mount path, SSE route, tier count, page list, hook names
- Add missing packages (tauri, sdk, mobile) to repo layout
- Add missing frontend pages and hooks

### 7. Add docstrings to plugin classes

In `/home/mediafront/git/chatwire-dev/`:
- Each plugin class gets a docstring that describes what it does, its settings, its tier
- Format: class docstring + `Settings:` section listing config keys
- These become the auto-generated reference via mkdocstrings
- Start with: `integrations/base.py` (Protocol), `integrations/mcp/`, `chatwire-plugins/chatwire-mqtt/`, `chatwire-plugins/chatwire-telegram/`

## Rules

- Docs changes only unless adding docstrings to existing code
- No new features, no code fixes, no refactoring
- If something is hypothetical/untested, mark it as such — don't remove it silently
- Commit after each numbered item
- Run `mkdocs build --strict` after every docs change
- The audit report is the source of truth for what to fix

## Notes from user

- MCP was never tested — mark accordingly
- A lot of stuff is hypothetical — needs to go in docs somewhere, even if as "planned"
- Home Assistant plugin: decision to gut is deferred to the plugin audit loop
- Don't jump into changes without thinking about the high-level picture first
