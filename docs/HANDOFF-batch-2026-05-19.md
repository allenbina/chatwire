# Handoff Batch — 2026-05-19

Four independent tasks. Can run as parallel loops or sequential.

---

## Task 1: Plugin Audit

Handoff already exists at `docs/HANDOFF-plugin-audit.md`. Execute items 2-5:

### 2. Gut chatwire-ha
- Remove all code from `chatwire-plugins/chatwire-ha/chatwire_ha/__init__.py`
- Replace with deprecation docstring pointing users to MQTT + webhooks
- Remove `httpx` dependency from `pyproject.toml`
- Remove entry point from `pyproject.toml`
- Bump version to 1.1.0
- Publish to PyPI (twine upload, token at `/home/mediafront/.config/claude-secrets/twine-token`)
- Update `plugins.json` — remove chatwire-ha entry
- Update site-docs if any references remain

### 3. Fix telegram duplication
- Two copies exist: separate repo (`/home/mediafront/git/chatwire-telegram/`, 0.1.0 on PyPI) and monorepo (`chatwire-plugins/chatwire-telegram/`, 1.0.0 unpublished)
- Decision: **keep monorepo copy** (it's newer, 1.0.0). Archive the separate repo.
- Build and publish monorepo version to PyPI (will supersede 0.1.0)
- `gh repo archive allenbina/chatwire-telegram`

### 4. Publish unpublished plugins
- `chatwire-apprise`: build + publish to PyPI from `chatwire-plugins/chatwire-apprise/`
- `chatwire-ntfy`: reconcile — check if separate repo (`/home/mediafront/git/chatwire-ntfy/`) is newer or older than any monorepo copy. Pick one, publish, archive the other.
- `chatwire-webhook`: review first — does it auto-send messages? If yes, it crosses the automation line and should be gutted like HA. If it just fires HTTP webhooks on inbound messages (outbound notification), keep and publish.

### 5. Test plugin lifecycle
- This needs mbair with chatwire running. Write a test plan if mbair isn't reachable:
  1. `pipx inject chatwire chatwire-mqtt`
  2. Verify it appears in Settings → Plugins
  3. Enable from UI, check logs for "mqtt integration started"
  4. Disable from UI
  5. `pipx uninject chatwire chatwire-mqtt`
  6. Verify it disappears from Plugins page

### Cleanup
- Remove fake `chatwire-stats` entry from `plugins.json`
- Remove empty `integrations/telegram/` and `integrations/webhook/` dirs (leftover stubs)
- Verify `mkdocs build --strict` passes after all changes

---

## Task 2: k3s HA vs Single-Node Writeup

Write as a blog post draft on the personal site at `/home/mediafront/git/allenbina.github.io/`.

### Content
- **Current state:** 3 thin-client nodes running k3s with embedded etcd. Recurring WAL corruption on thinnode1 (two incidents: 2026-04-24 full recovery, 2026-04-27 cleared on reboot). ~30 services.
- **The question:** Is HA worth the operational cost for a homelab, or should I drop to single-node?
- **Path A — Stay HA, harden:**
  - Move etcd to separate disk (SSD) to avoid I/O contention with workloads
  - etcd watchdog for automatic recovery
  - Pros: survives node failure, no migration needed
  - Cons: etcd is the #1 source of outages, 3 nodes = 3x the maintenance, DDR4 RAM upgrades rejected (too expensive)
- **Path B — Single-node SQLite via kine:**
  - One node runs the control plane, others are agents
  - SQLite replaces etcd (simpler, no WAL corruption)
  - Pros: eliminates etcd entirely, simpler operations, proven for small clusters
  - Cons: single point of failure for control plane (workloads survive but no new scheduling)
- **Cost/benefit table**
- **Recommendation:** Lean Path B (from memory), but the post should present both honestly

### Format
- MDX file at `src/content/blog/en/k3s-ha-decision.mdx`
- `draft: true` — don't publish yet
- Match existing blog post frontmatter format (title, description, publishedAt, author, tags)
- Tags: `homelab`, `kubernetes`, `k3s`
- Keep Allen's voice — this is a personal story about a real decision, not a tutorial

---

## Task 3: MCP Testing on mbair

Full live test. SSH to mbair, run chatwire's MCP server, and test all 10 tools.

### Prerequisites
- SSH access: check `ssh mbair` or `ssh allens-macbook-air` or the tailnet IP `100.122.49.67`
- chatwire must be installed and chat.db must have data
- Check if chatwire is running: `ssh mbair 'pgrep -f chatwire'`

### Test plan
1. **Start MCP stdio server:**
   ```
   ssh mbair 'chatwire mcp'
   ```
   Send JSON-RPC initialize request, verify it responds with tool list.

2. **Test each tool (read-only first):**
   - `list_conversations` — should return real conversations from chat.db
   - `read_messages` — pick a conversation, read recent messages
   - `resolve_contact` — look up a phone number or email
   - `get_unread_summary` — check unread counts
   - `get_status` — server health info
   - `search_messages` — search for a common word

3. **Test send flow (careful):**
   - `draft_message` — draft a message (doesn't send yet)
   - `confirm_send` — confirm the draft (this ACTUALLY SENDS — send to Allen's own number or a test contact)

4. **Test scope enforcement:**
   - Try calling `send_message` with only `mcp:read` scope — should be denied

5. **Test HTTP/SSE transport:**
   - If the web server is running, test `/mcp/sse` endpoint

### Output
- Write results to `docs/MCP-TEST-RESULTS.md` in chatwire-dev
- Note what works, what's broken, what's untested
- If something fails, capture the error — don't try to fix it (that's a separate task)

---

## Task 4: Dactyl Manuform Photos

Restructure the README photos into a grid layout — 4 per row where it makes sense.

### Repo
`allenbina/dactyl_manuform` — clone or use gh API.

### Approach
Use HTML `<img>` tags with constrained width so photos display in a grid but can still be clicked/expanded to full size:

```html
<p>
<img src="pictures/photo1.jpg" width="200" alt="caption">
<img src="pictures/photo2.jpg" width="200" alt="caption">
<img src="pictures/photo3.jpg" width="200" alt="caption">
<img src="pictures/photo4.jpg" width="200" alt="caption">
</p>
```

GitHub renders `<img>` tags inline, so 4 images with `width="200"` will sit side by side on desktop and wrap on mobile. Clicking any image opens the full-size version.

### Rules
- Keep all 27 existing photos — don't remove any
- Keep captions — move them to `alt` text and/or a line above the row
- Keep the 5 section structure (3D Printing, Assembly, Hand Wiring, Firmware, etc.)
- Group photos by sub-topic within each section where it makes sense
- Check Immich for additional dactyl photos: search the Immich API for "dactyl" or "keyboard" tags
- Don't rewrite Allen's text — only restructure image layout

### Verify
- README renders correctly on GitHub (check in browser after push)
- Photos display ~4 per row on desktop
- Each photo is clickable to full size
