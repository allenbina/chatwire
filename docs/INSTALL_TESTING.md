# Install & Build Testing

Comprehensive test checklist for every install method, upgrade path, plugin/theme
lifecycle, and uninstall. Run on mbair (macOS 12.7.6, Intel).

---

## Prerequisites by machine

### mbair (macOS 12.7.6, x86_64 — production + test host)

| Tool | Status | Install command |
|------|--------|----------------|
| Python 3.14 | Installed | (python.org framework build) |
| pipx | Installed | `brew install pipx` |
| uv 0.11.14 | Installed | `curl -LsSf https://astral.sh/uv/install.sh \| sh` |
| Homebrew | Installed | (slow on macOS 12 — compiles from source, no bottles) |
| Docker Desktop | **NOT installed** | Download Intel DMG from docker.com |
| Xcode CLT | Installed | (needed for AppleScript/TCC) |

### plinux (Ubuntu 20.04, x86_64 — dev host)

| Tool | Status | Notes |
|------|--------|-------|
| Docker | Installed | Can build + smoke test Docker image |
| Python 3.8 | Installed | Too old for chatwire (needs 3.10+) |
| Cannot test native installs | — | Not macOS, no chat.db |

---

## Test order

Test each method in isolation. Between methods, verify no leftover state
contaminates the next install.

1. Uninstall current pipx install (it's running now)
2. Test pipx (fresh install → upgrade → uninstall)
3. Test Homebrew (fresh install → upgrade → uninstall)
4. Test uv (fresh install → upgrade → uninstall)
5. Test pip (fresh install → upgrade → uninstall)
6. Test Docker (compose up → verify → compose down)
7. Cross-method contamination check
8. Plugin lifecycle
9. Theme lifecycle
10. Reinstall preferred method for daily use

---

## 0. Teardown current install

```bash
# Stop running services
launchctl bootout gui/$(id -u)/dev.chatwire.bridge
launchctl bootout gui/$(id -u)/dev.chatwire.web
launchctl bootout gui/$(id -u)/dev.chatwire.keepawake 2>/dev/null

# Remove plists
rm -f ~/Library/LaunchAgents/dev.chatwire.*.plist

# Uninstall package (keep config for now)
pipx uninstall chatwire

# Verify clean
which chatwire  # should return nothing
launchctl list | grep chatwire  # should return nothing
ls ~/.chatwire/config.json  # should still exist (not purged)
```

- [ ] `chatwire` command gone from PATH
- [ ] No launchd agents loaded
- [ ] `~/.chatwire/` config preserved (intentional — no --purge)

---

## 1. pipx

### 1a. Fresh install

```bash
pipx install chatwire
```

- [ ] `chatwire --version` → prints version (1.14.0)
- [ ] `chatwire doctor` → all checks pass (macOS, Python, FDA, Automation)
- [ ] `chatwire status` → shows version, config path, plugins
- [ ] `chatwire init` → detects existing config, offers to keep or overwrite
- [ ] `chatwire install-agents` → renders plists, loads agents
- [ ] `launchctl list | grep chatwire` → bridge + web loaded
- [ ] Web UI at http://localhost:8723 → loads
- [ ] `curl -s http://localhost:8723/healthz` → returns ok
- [ ] Bridge processes running: `ps aux | grep bridge.py`

### 1b. Upgrade

```bash
pipx upgrade chatwire
```

- [ ] `chatwire --version` → new version (or same if already latest)
- [ ] `~/.chatwire/config.json` → unchanged (diff against backup)
- [ ] `~/.chatwire/whitelist.json` → unchanged
- [ ] Web UI loads → version in /healthz matches
- [ ] Bridge + web restart cleanly (launchd KeepAlive)
- [ ] No duplicate `chatwire` on PATH: `which -a chatwire` → single entry

### 1c. Uninstall

```bash
# Preview first
chatwire uninstall --purge --dry-run
```

- [ ] Shows what would be removed (config, plugins, state, logs, plists)
- [ ] Nothing actually deleted

```bash
chatwire uninstall-agents
```

- [ ] Plists removed from ~/Library/LaunchAgents/
- [ ] `launchctl list | grep chatwire` → nothing

```bash
pipx uninstall chatwire
```

- [ ] `which chatwire` → nothing
- [ ] `~/.chatwire/` still exists (no --purge)

---

## 2. Homebrew

### 2a. Fresh install

```bash
brew tap allenbina/homebrew-tap
brew install chatwire
```

- [ ] `chatwire --version` → correct version
- [ ] `which chatwire` → `/usr/local/bin/chatwire` (Intel Mac)
- [ ] `chatwire doctor` → passes
- [ ] `chatwire status` → shows version, config
- [ ] `chatwire install-agents` → plists loaded
- [ ] Web UI at :8723 → loads
- [ ] `curl -s http://localhost:8723/healthz` → ok

### 2b. Upgrade

```bash
brew upgrade chatwire
```

- [ ] `chatwire --version` → new version
- [ ] Config preserved (`~/.chatwire/config.json` unchanged)
- [ ] Services restart cleanly
- [ ] No duplicate on PATH

### 2c. Uninstall

```bash
chatwire uninstall-agents
brew uninstall chatwire
brew untap allenbina/homebrew-tap
```

- [ ] `which chatwire` → nothing
- [ ] Plists removed
- [ ] `~/.chatwire/` intact (brew doesn't purge user data)

---

## 3. uv

### 3a. Fresh install

```bash
source ~/.local/bin/env
uv tool install chatwire
```

- [ ] `chatwire --version` → correct version
- [ ] `chatwire doctor` → passes
- [ ] `chatwire status` → shows version
- [ ] `chatwire install-agents` → plists loaded
- [ ] Web UI at :8723 → loads

### 3b. With MCP extra

```bash
uv tool install 'chatwire[mcp]'
chatwire mcp --help
```

- [ ] MCP subcommand available
- [ ] No import errors

### 3c. Upgrade

```bash
uv tool upgrade chatwire
```

- [ ] Version bumped
- [ ] Config preserved

### 3d. Uninstall

```bash
chatwire uninstall-agents
uv tool uninstall chatwire
```

- [ ] `which chatwire` → nothing
- [ ] `~/.chatwire/` intact

---

## 4. pip (in venv)

### 4a. Fresh install

```bash
python3 -m venv /tmp/chatwire-test-venv
source /tmp/chatwire-test-venv/bin/activate
pip install chatwire
```

- [ ] `chatwire --version` → correct version
- [ ] `chatwire doctor` → passes
- [ ] `chatwire status` → shows version

### 4b. Upgrade

```bash
pip install --upgrade chatwire
```

- [ ] Version bumped
- [ ] Config preserved

### 4c. Uninstall

```bash
chatwire uninstall-agents
pip uninstall chatwire -y
deactivate
rm -rf /tmp/chatwire-test-venv
```

- [ ] `chatwire` gone (in venv context)
- [ ] `~/.chatwire/` intact

---

## 5. Docker

### 5a. Prerequisites

```bash
# Install Docker Desktop (manual — Intel DMG from docker.com)
docker --version
docker run hello-world

# Generate SSH key for container→host
ssh-keygen -t ed25519 -f ~/.ssh/chatwire-docker -N ""
cat ~/.ssh/chatwire-docker.pub >> ~/.ssh/authorized_keys

# Test SSH to self
ssh -o BatchMode=yes -i ~/.ssh/chatwire-docker localhost "echo ok"
```

- [ ] Docker Desktop running
- [ ] SSH key works for localhost

### 5b. Fresh install

```bash
cd /path/to/chatwire
docker compose up -d
```

- [ ] Container starts: `docker ps | grep chatwire`
- [ ] Health check passes: `docker ps` shows `(healthy)`
- [ ] Web UI at http://localhost:8723
- [ ] `curl -s http://localhost:8723/healthz` → ok
- [ ] `docker logs chatwire` → startup banner shows mode, port, ssh target, plugins
- [ ] Bridge reads chat.db: conversations appear in web UI
- [ ] Bridge sends via SSH: test message from web UI delivers

### 5c. Upgrade

```bash
docker compose pull
docker compose up -d
```

- [ ] New image pulled
- [ ] Container restarts with new version
- [ ] `~/.chatwire/` state preserved (bind mount)
- [ ] Config.json unchanged
- [ ] Whitelist unchanged

### 5d. Custom SSH key

```bash
CHATWIRE_SSH_KEY=~/.ssh/id_ed25519 docker compose up -d
```

- [ ] Container uses the specified key
- [ ] SSH to host works

### 5e. Missing SSH key (error handling)

```bash
CHATWIRE_SSH_KEY=/nonexistent docker compose up
```

- [ ] Container exits with clear error message about missing key
- [ ] Instructions printed for generating or specifying a key

### 5f. Uninstall

```bash
docker compose down
```

- [ ] Container stopped and removed
- [ ] `~/.chatwire/` intact on host
- [ ] No orphan volumes: `docker volume ls | grep chatwire` → nothing

### 5g. Full cleanup

```bash
docker compose down
docker rmi ghcr.io/allenbina/chatwire:latest
rm ~/.ssh/chatwire-docker ~/.ssh/chatwire-docker.pub
# Remove pubkey from authorized_keys (manual edit)
```

- [ ] Image removed
- [ ] SSH key removed
- [ ] authorized_keys cleaned

---

## 6. Cross-method contamination

Install via one method, uninstall, install via another. Verify no leftovers.

### pipx → brew

```bash
pipx install chatwire && chatwire install-agents
chatwire uninstall-agents && pipx uninstall chatwire
brew install chatwire
```

- [ ] `which -a chatwire` → single entry (brew path only)
- [ ] `chatwire doctor` → passes
- [ ] No stale plists from pipx install
- [ ] Config preserved across methods

### brew → uv

```bash
chatwire uninstall-agents && brew uninstall chatwire
uv tool install chatwire
```

- [ ] `which -a chatwire` → single entry (uv path only)
- [ ] No brew leftovers
- [ ] Config preserved

### Config hash check (run between any method switch)

```bash
md5 ~/.chatwire/config.json  # record before
# ... switch install method ...
md5 ~/.chatwire/config.json  # compare after
```

- [ ] Hash identical after method switch

---

## 7. Plugin lifecycle

Test with at least pipx. Repeat with other methods if time allows.

### 7a. Install plugin

```bash
# pipx:
pipx inject chatwire chatwire-example

# pip/venv:
pip install chatwire-example

# brew: not natively supported — use pipx inject into brew's venv
```

- [ ] `chatwire status` → plugin listed
- [ ] Plugin loads on bridge restart (check logs)
- [ ] Plugin config created at `~/.chatwire/plugins/example/`

### 7b. Plugin with real functionality

```bash
pipx inject chatwire chatwire-telegram
```

- [ ] Plugin appears in web UI settings
- [ ] Can configure via settings page
- [ ] Settings saved to `~/.chatwire/plugins/telegram/config.json`

### 7c. Uninstall plugin

```bash
pipx uninject chatwire chatwire-example
```

- [ ] `chatwire status` → plugin gone
- [ ] Plugin config remains at `~/.chatwire/plugins/example/` (preserved)
- [ ] Bridge restarts without errors

### 7d. Plugin survives upgrade

```bash
pipx inject chatwire chatwire-example
pipx upgrade chatwire
```

- [ ] `chatwire status` → plugin still listed
- [ ] Plugin config intact
- [ ] Plugin loads after upgrade

---

## 8. Theme lifecycle

### 8a. Built-in themes

Change `web.theme` in `~/.chatwire/config.json` and reload web UI.

Themes to verify:
- [ ] `system` (default)
- [ ] `dracula`
- [ ] `nord`
- [ ] `tokyo-night`
- [ ] `one-dark`
- [ ] `gruvbox`
- [ ] `catppuccin-mocha`
- [ ] `rose-pine`
- [ ] `solarized-dark`
- [ ] `github-dark`

For each:
- [ ] Web UI loads with correct colors
- [ ] No CSS errors in browser console
- [ ] Theme switch takes effect on reload

### 8b. JSON theme pack (user-created)

Create `~/.chatwire/themes/test-theme.json`:

```json
{
  "name": "Test Theme",
  "author": "Allen",
  "version": "1.0.0",
  "colors": {
    "brand": "#ff6600",
    "background": "#1a1a1a",
    "foreground": "#eeeeee"
  }
}
```

- [ ] Theme appears in theme selector
- [ ] Colors apply correctly
- [ ] Remove file → theme disappears, falls back to default

### 8c. Plugin theme (if available)

```bash
pipx inject chatwire chatwire-theme-example
```

- [ ] Theme registered via entry point
- [ ] Appears in theme list
- [ ] Uninstall plugin → theme removed

---

## 9. CLI commands (run after each install method)

| Command | Expected | Pass? |
|---------|----------|-------|
| `chatwire --version` | Version string | [ ] |
| `chatwire doctor` | All checks pass | [ ] |
| `chatwire status` | Version, config, agents, plugins | [ ] |
| `chatwire init` | Wizard or "config exists" | [ ] |
| `chatwire install-agents` | Plists rendered + loaded | [ ] |
| `chatwire uninstall-agents` | Plists unloaded + removed | [ ] |
| `chatwire logs` | Tails logs | [ ] |
| `chatwire logs -f` | Follows live | [ ] |
| `chatwire uninstall --purge --dry-run` | Preview, no changes | [ ] |
| `chatwire migrate` | No-op if no .env | [ ] |
| `chatwire mcp` (if [mcp] installed) | Starts stdio server | [ ] |

---

## 10. macOS version compatibility

| macOS | Python 3.10+ | Homebrew bottles? | Docker Desktop? | Notes |
|-------|-------------|-------------------|-----------------|-------|
| 12 (Monterey) | Yes (python.org) | Unlikely (EOL) | Yes (4.36+) | mbair. Brew compiles from source. |
| 13 (Ventura) | Yes | Yes | Yes | Minimum recommended |
| 14 (Sonoma) | Yes | Yes | Yes | Current -1 |
| 15 (Sequoia) | Yes | Yes | Yes | `launchctl load -w` deprecated but works. |

---

## Known issues / gaps

- [ ] DMG builder does not exist yet — deferred
- [ ] Homebrew formula may compile from source on macOS 12 (slow)
- [ ] `uv tool install` plugin injection path needs verification
- [ ] `chatwire-theme-example` plugin may not exist yet
- [ ] MCP extra (`chatwire[mcp]`) needs testing via each install method
- [ ] No automated CI for install testing (manual on mbair only)
- [ ] brew plugin injection not natively supported (pipx inject into brew's venv)
