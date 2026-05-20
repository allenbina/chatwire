# Handoff — Docker Full-Bridge Deployment (4 chunks)

> Enable full iMessage bridge functionality in Docker by SSH-ing to
> the macOS host for osascript and bind-mounting chat.db. Currently
> Docker is web-dashboard-only; this wave makes it first-class.

## 1. State

- **Dev repo**: chatwire-dev (active), chatwire (public mirror).
- **Tests**: 1161 pytest / 459 Vitest / 29 mobile jest — all green
  (1 pre-existing App.test.tsx jsdom failure).
- **mbair**: running latest, healthz green, macOS 12.7.6 Intel.
- **Existing Docker**: `Dockerfile` builds web-only image. CMD runs
  `web/main.py`. CI at `.github/workflows/docker.yml` pushes to
  `ghcr.io/allenbina/chatwire` on `v*` tags (amd64 + arm64).

## 2. Architecture decisions

- **SSH for osascript**: `_run_osascript()` detects `CHATWIRE_OSASCRIPT_SSH`
  env var and prefixes the subprocess call with `ssh -o BatchMode=yes $target`.
  No fallback, no retry — if SSH fails, the send fails (same as native osascript
  failure). `BatchMode=yes` prevents hanging on password prompts.
- **chat.db path configurable**: `CHATWIRE_CHAT_DB` env var overrides the
  hardcoded `~/Library/Messages/chat.db`. Default unchanged for native installs.
- **Bind mount, not Docker volume**: `~/.chatwire/` from host is bind-mounted
  into the container. Config and state live on the host filesystem, visible
  and editable without Docker. Survives `docker compose down/up` cycles.
- **Same image, two modes**: No separate Dockerfile. The existing image gains
  openssh-client. Without `CHATWIRE_OSASCRIPT_SSH` set, it behaves exactly
  as today (web-only). With it set, full bridge works.
- **Menu bar out**: Docker users get health info from `docker logs`, `/healthz`,
  and `docker ps` (HEALTHCHECK). No replacement app.
- **User manages SSH setup**: We do NOT auto-configure sshd, authorized_keys,
  or TCC permissions. Docs explain what's needed; user does it. Docker path
  is for users who know Docker — easy path is the DMG.
- **Plugin ports are user-managed**: Plugins that bind ports need manual `-p`
  mapping. We log a clear message on port bind failure in Docker mode. Full
  plugin port declaration/registry is a future item.
- **Runs as current Mac user**: `${USER}` in compose; SSH target is their own
  account. No assumptions about username.

## 3. Task list

1. [ ] Chunk 1: `_run_osascript` SSH mode + `chat_db.py` configurable path
2. [ ] Chunk 2: Dockerfile + docker-compose.yml + HEALTHCHECK
3. [ ] Chunk 3: Startup banner + plugin port-bind error handling
4. [ ] Chunk 4: Documentation (setup guide in Dockerfile comments + docs/)

## 3b. One-time setup (before chunk 2)

Install Docker Desktop on mbair (Intel Mac, macOS 12.7.6):
1. Download from https://docs.docker.com/desktop/setup/install/mac-install/ (Intel chip DMG)
2. Drag to /Applications, launch, grant permissions when prompted
3. Verify: `docker --version && docker run hello-world`

This is a manual step — Allen does it on mbair, not the subtask agent.
The subtask can build/test the Dockerfile on plinux (Docker already there),
but compose verification with real SSH-to-host needs mbair.

## 4. Follow-ups (not this wave)

- Plugin port declaration metadata in `SETTINGS_SCHEMA`
- DockerHub mirror (if users request it; ghcr.io works now)
- Supervisor/launcher for bridge+web in single container (currently TBD)
- `docker run` one-liner docs (compose-first for now)

## 5. Chunks

### Chunk 1: osascript SSH mode + configurable chat.db path

**Goal**: The two code changes that enable full bridge in Docker.

**File 1: `chat_send.py`** (line 687-694, `_run_osascript` function)

Current:
```python
def _run_osascript(script: str) -> None:
    proc = subprocess.run(
        ["osascript", "-e", script],
        capture_output=True, text=True, timeout=OSASCRIPT_TIMEOUT_S,
    )
    if proc.returncode != 0:
        raise RuntimeError(
            f"osascript failed (exit {proc.returncode}): {proc.stderr.strip()}"
        )
```

Change to:
```python
def _run_osascript(script: str) -> None:
    ssh_target = os.environ.get("CHATWIRE_OSASCRIPT_SSH")
    if ssh_target:
        cmd = ["ssh", "-o", "BatchMode=yes", ssh_target, "osascript", "-e", script]
    else:
        cmd = ["osascript", "-e", script]
    proc = subprocess.run(
        cmd, capture_output=True, text=True, timeout=OSASCRIPT_TIMEOUT_S,
    )
    if proc.returncode != 0:
        raise RuntimeError(
            f"osascript failed (exit {proc.returncode}): {proc.stderr.strip()}"
        )
```

Note: `os` is already imported in chat_send.py. Confirm this before adding
an import.

**File 2: `chat_db.py`** (line 20)

Current:
```python
CHAT_DB = Path.home() / "Library" / "Messages" / "chat.db"
```

Change to:
```python
CHAT_DB = Path(os.environ.get("CHATWIRE_CHAT_DB", str(Path.home() / "Library" / "Messages" / "chat.db")))
```

Note: Check if `os` is imported in chat_db.py. Add `import os` if not.

**Tests**:
- Add `tests/test_osascript_ssh.py`:
  - Test that `_run_osascript` builds correct command list when
    `CHATWIRE_OSASCRIPT_SSH` is set (mock subprocess.run, check cmd arg).
  - Test that without env var, command list is `["osascript", "-e", ...]`.
  - Test `BatchMode=yes` is present in SSH mode.
  - Use `monkeypatch.setenv` / `monkeypatch.delenv`.
- Add `tests/test_chat_db_path.py`:
  - Test that `CHATWIRE_CHAT_DB` env var overrides the default path.
  - Test that without env var, default path is `~/Library/Messages/chat.db`.

**Verify**: `python3 -m pytest tests/ --tb=short -q` — all pass.
Commit message: `feat: add SSH mode for osascript + configurable chat.db path`

---

### Chunk 2: Dockerfile + docker-compose.yml + HEALTHCHECK

**Goal**: Extend the existing Dockerfile for full-bridge mode. Add compose file.

**File 1: `Dockerfile`** — modify the existing file.

Changes:
1. Add `openssh-client` and `curl` to the `apt-get install` line (line 52-55).
   `curl` is needed for HEALTHCHECK.
2. Update the header comments (lines 14-46): replace the "What DOES NOT work"
   section. iMessage reading and sending now work when `CHATWIRE_OSASCRIPT_SSH`
   is set and chat.db is bind-mounted. Menu bar toolbar remains unavailable.
3. Add new env var docs to the comments:
   ```
   #   CHATWIRE_OSASCRIPT_SSH  SSH target for osascript (e.g. user@host.docker.internal)
   #   CHATWIRE_CHAT_DB        Path to chat.db inside container (e.g. /data/chat.db)
   ```
4. Add HEALTHCHECK before CMD:
   ```dockerfile
   HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
     CMD curl -sf http://localhost:${WEB_PORT}/healthz || exit 1
   ```
5. Change CMD to run bridge.py (bridge.py starts the web server too when
   integrations include web — verify this is the case by reading bridge.py's
   `amain()` startup sequence). If bridge.py does NOT start web, use a simple
   shell CMD that runs both:
   ```dockerfile
   CMD ["sh", "-c", "python bridge.py & python web/main.py"]
   ```
   Check bridge.py first. If it starts web via the web integration, just:
   ```dockerfile
   CMD ["python", "bridge.py"]
   ```

**File 2: `docker-compose.yml`** (new file in repo root)

```yaml
# docker-compose.yml — full iMessage bridge on macOS with Docker
#
# Prerequisites:
#   1. Docker Desktop installed and running
#   2. sshd enabled on macOS host (System Settings > Sharing > Remote Login)
#   3. SSH key generated and authorized:
#        ssh-keygen -t ed25519 -f ~/.ssh/chatwire-docker -N ""
#        cat ~/.ssh/chatwire-docker.pub >> ~/.ssh/authorized_keys
#   4. Messages.app Automation permission granted to Terminal/sshd
#   5. Docker Desktop may need Full Disk Access for chat.db bind mount
#
# Usage:
#   docker compose up -d
#   docker compose logs -f
#   docker compose down
#
# Update:
#   docker compose pull && docker compose up -d
#
services:
  chatwire:
    image: ghcr.io/allenbina/chatwire:latest
    ports:
      - "${WEB_PORT:-8723}:${WEB_PORT:-8723}"
    volumes:
      - ${HOME}/.chatwire:/root/.chatwire
      - ${HOME}/Library/Messages:/data/messages:ro
      - ${CHATWIRE_SSH_KEY:-${HOME}/.ssh/chatwire-docker}:/root/.ssh/id_ed25519:ro
    environment:
      CHATWIRE_CHAT_DB: /data/messages/chat.db
      CHATWIRE_OSASCRIPT_SSH: ${USER}@host.docker.internal
      WEB_PORT: ${WEB_PORT:-8723}
    # CHATWIRE_SSH_KEY: override to use an existing key instead of the default
    #   e.g. CHATWIRE_SSH_KEY=~/.ssh/id_ed25519 docker compose up -d
    extra_hosts:
      - "host.docker.internal:host-gateway"
    restart: unless-stopped
```

**File 3: `docker-entrypoint.sh`** (new, in repo root)

A thin wrapper script that validates the environment before starting:
```bash
#!/bin/sh
set -e

# Check SSH key if bridge mode is enabled
if [ -n "$CHATWIRE_OSASCRIPT_SSH" ]; then
  if [ ! -f /root/.ssh/id_ed25519 ]; then
    echo "ERROR: No SSH key found at /root/.ssh/id_ed25519."
    echo ""
    echo "Either generate a dedicated key:"
    echo "  ssh-keygen -t ed25519 -f ~/.ssh/chatwire-docker -N \"\""
    echo "  cat ~/.ssh/chatwire-docker.pub >> ~/.ssh/authorized_keys"
    echo ""
    echo "Or point to an existing key:"
    echo "  CHATWIRE_SSH_KEY=~/.ssh/id_ed25519 docker compose up -d"
    exit 1
  fi
fi

exec "$@"
```

In the Dockerfile, add before CMD:
```dockerfile
COPY docker-entrypoint.sh /usr/local/bin/
RUN chmod +x /usr/local/bin/docker-entrypoint.sh
ENTRYPOINT ["docker-entrypoint.sh"]
```

**File 4: `.dockerignore`** — add `docker-compose.yml` and
`docker-entrypoint.sh` is NOT in the ignore list (it must be copied).

**Tests**: No new tests for Dockerfile itself (tested via build + manual
verification). Existing tests must still pass.

**Verify**:
- `docker build -t chatwire .` succeeds.
- `python3 -m pytest tests/ --tb=short -q` — all pass.
- Commit message: `feat: Docker full-bridge support (compose + healthcheck)`

---

### Chunk 3: Startup banner + plugin port-bind error handling

**Goal**: Docker users see useful info in `docker logs`. Port binding
failures log a helpful message instead of crashing.

**File 1: `bridge.py`** — add a startup banner in `amain()` after
integrations are loaded (find the right spot — after plugin discovery
and config loading, before the main poll loop).

Banner should log:
```
chatwire v{VERSION} starting
  mode:     {"docker (SSH)" if CHATWIRE_OSASCRIPT_SSH else "native"}
  web:      http://0.0.0.0:{WEB_PORT}
  chat.db:  {CHAT_DB path}
  ssh:      {CHATWIRE_OSASCRIPT_SSH or "n/a"}
  plugins:  {comma-separated list of loaded plugin names, or "none"}
```

Use `log.info()` with the standard Python logger (check what bridge.py
already uses — likely `logging.getLogger(__name__)`).

**File 2: `integrations/web/__init__.py`** (lines 81-115, `start()` method)

Wrap the uvicorn server startup task with error handling. When the server
task fails (check how to detect — likely the asyncio.Task raises on
`await` or via a done callback), log:

```
Plugin "web" failed to bind port {port}. In Docker, ensure the port
is mapped: docker run -p {port}:{port} ...
```

This is tricky because uvicorn.Server.serve() is async and runs as a task.
The failure may not surface until the task is awaited. Approach:
- After creating the task, `await asyncio.sleep(0.5)` to let bind happen.
- Check `self._task.done()` — if done and has exception, log the error
  and re-raise with the helpful message.
- This applies to ALL integrations that start servers, not just web.
  But for now, just handle web integration since it's the only one with
  a server.

**Tests**:
- `test_startup_banner.py`: Mock environment vars, capture log output,
  verify banner lines. Test both native and Docker modes.
- Port-bind error: hard to unit test (would need to actually bind a port).
  Skip for now — manual verification.

**Verify**: `python3 -m pytest tests/ --tb=short -q` — all pass.
Commit message: `feat: Docker startup banner + port-bind error logging`

---

### Chunk 4: Documentation

**Goal**: Setup guide for Docker deployment.

**File 1: `docs/docker.md`** (new)

Structure:
1. **Overview** — what Docker mode is (full bridge via SSH, not just dashboard)
2. **Prerequisites** — Docker Desktop, sshd, SSH key, Automation permission,
   Full Disk Access (for Docker Desktop to read chat.db mount)
3. **Quick start** — clone, `docker compose up -d`, verify
4. **SSH setup** — step-by-step (generate key, add to authorized_keys, test
   with `ssh localhost "osascript -e 'tell app \"Messages\" to count services'"`)
5. **Configuration** — env vars reference table (CHATWIRE_OSASCRIPT_SSH,
   CHATWIRE_CHAT_DB, WEB_PORT, SELF_HANDLES, etc.)
6. **Data persistence** — explain bind mount, what's in ~/.chatwire/
7. **Plugins** — same-container, port mapping, third-party plugin install
8. **Updating** — `docker compose pull && docker compose up -d`
9. **Troubleshooting** — common issues:
   - "osascript failed": SSH not configured / sshd not running
   - "Permission denied": authorized_keys not set up
   - "chat.db not found": bind mount path wrong
   - "port already in use": another process on 8723
   - Health check failing: check `docker logs`
10. **Native vs Docker comparison** — what you get/lose

**File 2: Update `Dockerfile` header comments** — if not already done in
chunk 2, ensure the comments at the top accurately describe both modes.

**Tests**: No code tests. Verify markdown renders correctly. All links valid.

**Verify**: `python3 -m pytest tests/ --tb=short -q` — all pass (no code changes).
Commit message: `docs: Docker full-bridge deployment guide`

## 6. Next prompt

```
Read docs/HANDOFF.md and docs/HANDOFF-docker.md. You are starting the
Docker deployment wave. Pick up chunk 1: SSH mode for osascript +
configurable chat.db path.

In chat_send.py, modify _run_osascript() (line ~687) to check
CHATWIRE_OSASCRIPT_SSH env var. If set, prefix the command with
ssh -o BatchMode=yes $target. In chat_db.py (line ~20), make
CHAT_DB configurable via CHATWIRE_CHAT_DB env var with the current
path as default.

Add tests: test_osascript_ssh.py (mock subprocess.run, verify command
lists for both modes, check BatchMode=yes) and test_chat_db_path.py
(verify env var override and default). Use monkeypatch.setenv.

Run pytest. Commit. Then update HANDOFF.md §0 with what shipped and
write §6 with the prompt for chunk 2 (Dockerfile + compose + healthcheck).
Commit the HANDOFF updates.
```

## 7. Verbatim opening prompt for next session

```
Read docs/HANDOFF.md and docs/HANDOFF-docker.md. You are starting the
Docker deployment wave. Pick up chunk 1: SSH mode for osascript +
configurable chat.db path.

In chat_send.py, modify _run_osascript() (line ~687) to check
CHATWIRE_OSASCRIPT_SSH env var. If set, prefix the command with
ssh -o BatchMode=yes $target. In chat_db.py (line ~20), make
CHAT_DB configurable via CHATWIRE_CHAT_DB env var with the current
path as default.

Add tests: test_osascript_ssh.py (mock subprocess.run, verify command
lists for both modes, check BatchMode=yes) and test_chat_db_path.py
(verify env var override and default). Use monkeypatch.setenv.

Run pytest. Commit. Then update HANDOFF.md §0 with what shipped and
write §6 with the prompt for chunk 2 (Dockerfile + compose + healthcheck).
Commit the HANDOFF updates.
```
