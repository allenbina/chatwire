# Docker Deployment

## Overview

chatwire's Docker mode provides the **full iMessage bridge**, not just the
web dashboard.  The container connects back to your Mac via SSH so it can
run `osascript` commands (to send messages) and reads `chat.db` through a
bind mount (to receive messages).  From the outside it looks and behaves
identically to a native install, minus the menu-bar icon.

Without `CHATWIRE_OSASCRIPT_SSH` set the image falls back to **web-only
mode** -- the dashboard and API work, but sending and receiving are
disabled.

## Prerequisites

| Requirement | Why |
|---|---|
| **Docker Desktop** (macOS) | Runs the container. Install from [docker.com](https://docs.docker.com/desktop/setup/install/mac-install/). |
| **Remote Login (sshd)** | The container SSH-es to your Mac to run osascript. Enable in *System Settings > General > Sharing > Remote Login*. |
| **SSH key** | Passwordless auth from container to host. See [SSH setup](#ssh-setup) below. |
| **Automation permission** | macOS must allow the SSH session to control Messages.app. Grant when prompted, or add manually in *System Settings > Privacy & Security > Automation*. |
| **Full Disk Access** (may be required) | Docker Desktop needs to read `~/Library/Messages/chat.db` via the bind mount. If the mount fails silently, grant Full Disk Access to Docker Desktop in *System Settings > Privacy & Security > Full Disk Access*. |

## Quick start

```bash
git clone https://github.com/allenbina/chatwire.git
cd chatwire

# 1. Set up SSH (see next section)

# 2. Start the container
docker compose up -d

# 3. Verify
docker ps                         # STATUS should show (healthy)
curl http://localhost:8723/healthz # should return OK
docker compose logs -f            # watch the startup banner
```

## SSH setup

The container needs passwordless SSH access to your Mac so it can call
`osascript`.  The default compose file expects a dedicated key at
`~/.ssh/chatwire-docker`.

**1. Generate the key**

```
ssh-keygen -t ed25519 -f ~/.ssh/chatwire-docker -N ""
```

**2. Authorize it**

```
cat ~/.ssh/chatwire-docker.pub >> ~/.ssh/authorized_keys
chmod 600 ~/.ssh/authorized_keys
```

**3. Test the connection**

```
ssh -i ~/.ssh/chatwire-docker -o BatchMode=yes localhost \
  "osascript -e 'tell app \"Messages\" to count services'"
```

You should see a number (e.g. `1`).  If macOS shows an Automation
permission prompt, approve it -- this only happens once.

**Using an existing key** -- If you already have an SSH key you'd rather
use, override the mount path:

```
CHATWIRE_SSH_KEY=~/.ssh/id_ed25519 docker compose up -d
```

## Configuration

All environment variables are optional.  The compose file sets sensible
defaults for full-bridge mode.

| Variable | Default | Description |
|---|---|---|
| `CHATWIRE_OSASCRIPT_SSH` | *(unset)* | SSH target for osascript, e.g. `user@host.docker.internal`. When set, enables full bridge mode. The compose file sets this automatically. |
| `CHATWIRE_CHAT_DB` | `~/Library/Messages/chat.db` | Path to chat.db **inside the container**. The compose file maps the host path and sets this to `/data/messages/chat.db`. |
| `WEB_PORT` | `8723` | HTTP port for the dashboard and API. |
| `CHATWIRE_SSH_KEY` | `~/.ssh/chatwire-docker` | Host path to the SSH private key. Mounted read-only into the container. |
| `SELF_HANDLES` | *(unset)* | Comma-separated list of your own iMessage handles (email/phone). Used for relay-scope filtering. |
| `TG_BOT_TOKEN` | *(unset)* | Telegram bot token. Enables the Telegram relay integration. |
| `TG_CHAT_ID` | *(unset)* | Telegram chat or group ID for relay. |
| `WEB_SECRET_KEY` | *(unset)* | HMAC secret for session cookies. Auto-generated if not set. |

To override a variable, either export it in your shell before
`docker compose up` or add it to a `.env` file next to `docker-compose.yml`:

```
WEB_PORT=9000
SELF_HANDLES=you@icloud.com,+15551234567
```

## Data persistence

The compose file bind-mounts `~/.chatwire/` from your Mac into the
container at `/root/.chatwire`.  This directory holds:

- `config.json` -- runtime configuration (integrations, settings)
- `whitelist.json` -- contacts/groups enabled for relay
- `mirror.jsonl` -- debug log of bridged messages (tailed by the SSE stream)
- Plugin state files

Because it is a bind mount (not a Docker volume), the files are directly
visible and editable on your host filesystem.  Data survives
`docker compose down` and `docker compose up -d` cycles.

## Plugins

Plugins run **inside the container**, same process as the bridge.  Built-in
integrations (web, Telegram) work out of the box.

**Port mapping** -- If a plugin binds an additional port, you must map it
yourself.  Add the port to the `ports:` section in `docker-compose.yml`:

```yaml
ports:
  - "${WEB_PORT:-8723}:${WEB_PORT:-8723}"
  - "9090:9090"  # custom plugin port
```

**Third-party plugins** -- To install a plugin that is not bundled:

1. Place the plugin directory under `integrations/` in the source tree.
2. Rebuild the image: `docker build -t chatwire .`
3. Update `docker-compose.yml` to use your local image instead of
   `ghcr.io/allenbina/chatwire:latest`.

## Updating

Pull the latest image and recreate the container:

```
docker compose pull && docker compose up -d
```

Your configuration in `~/.chatwire/` is preserved across updates.

## Troubleshooting

**"osascript failed"**
: SSH to the host is not working.  Verify that Remote Login (sshd) is
  enabled on your Mac and that the SSH key is authorized.  Test manually:
  `ssh -i ~/.ssh/chatwire-docker -o BatchMode=yes localhost whoami`

**"Permission denied (publickey)"**
: The SSH key is not in `~/.ssh/authorized_keys`, or file permissions are
  wrong.  Run `chmod 600 ~/.ssh/authorized_keys` and try again.

**"chat.db not found" or empty dashboard**
: The bind-mount path is incorrect or Docker Desktop lacks Full Disk
  Access.  Confirm that `~/Library/Messages/chat.db` exists on the host
  and that Docker Desktop is listed under Full Disk Access in System
  Settings.

**"port already in use"**
: Another process is listening on port 8723.  Either stop it or change the
  port: `WEB_PORT=9000 docker compose up -d`

**Health check failing (container shows "unhealthy")**
: Run `docker logs chatwire-chatwire-1` and look for errors.  Common
  causes: the web server failed to start, or the port is misconfigured.

**"No SSH key found at /root/.ssh/id_ed25519"**
: The entrypoint could not find the mounted SSH key.  Make sure the key
  file exists at the path specified by `CHATWIRE_SSH_KEY` (default:
  `~/.ssh/chatwire-docker`).  If using a different key, set the variable:
  `CHATWIRE_SSH_KEY=~/.ssh/id_ed25519 docker compose up -d`

## Native vs Docker comparison

| | Native (DMG) | Docker |
|---|---|---|
| iMessage send/receive | Direct osascript | Via SSH to host |
| chat.db access | Direct file read | Bind mount (read-only) |
| Menu-bar icon | Yes (rumps) | No |
| Health monitoring | Menu bar + /healthz | `docker ps` + /healthz + `docker logs` |
| Startup | Login item / launchd | `docker compose up -d` |
| Updates | Re-download DMG | `docker compose pull && docker compose up -d` |
| Config location | `~/.chatwire/` | `~/.chatwire/` (same, bind-mounted) |
| Plugin ports | Bind directly | Must map with `-p` |
| macOS permissions | Granted to app | Granted to sshd / Docker Desktop |

For most users the native install is simpler.  Docker is aimed at users who
prefer containerized deployments or want to run chatwire alongside other
Docker services.
