# First run: chatwire setup

After installing chatwire and the launchd agents, the `chatwire setup` command (or `chatwire init`) walks you through the first-time configuration and writes `~/.chatwire/config.json`.

## Before you begin

Make sure:
- chatwire is installed (`chatwire --version` works)
- The launchd agents are installed (`chatwire install-agents` was run)
- Messages.app is signed in with your Apple ID and has at least one conversation

## Run setup

```bash
chatwire setup
```

This runs interactive CLI prompts in your terminal. It does **not** open a web browser — configuration happens entirely on the command line.

!!! note
    The web-based setup wizard is available at `http://localhost:8723/setup` when the web agent is running, but `chatwire setup` itself is CLI-only.

---

## Step 1: Identity

The setup command prompts for your iMessage handles (phone numbers and Apple ID emails). These tell the bridge which messages you sent (outbound) vs. received.

Enter all handles that belong to you — some people have both a phone number and an email registered. Format: `+15551234567` or `you@icloud.com`.

---

## Step 2: Launchd agents

The setup command asks whether to install launchd agents now. If you already ran `chatwire install-agents`, you can skip this step.

---

## What setup writes

`~/.chatwire/config.json` (mode 600) with roughly:

```json
{
  "version": 4,
  "self_handles": ["+15551234567"],
  "install_method": "pipx",
  "web": {
    "port": 8723,
    "vapid": {
      "private": "<generated>",
      "public": "<generated>",
      "contact": "mailto:admin@example.com"
    }
  }
}
```

VAPID keys are generated automatically for web push notifications.

---

## macOS permissions

After setup, you still need to grant two macOS permissions. See [macOS permissions](permissions.md) for the full walkthrough.

**Full Disk Access** — the bridge needs to read `~/Library/Messages/chat.db`:

1. Open System Settings → Privacy & Security → Full Disk Access
2. Toggle on the Python entry

**Automation → Messages** — required to send messages via AppleScript:

1. Open System Settings → Privacy & Security → Automation
2. Find Python in the list, expand it, and enable **Messages**

---

## Start the services

```bash
launchctl kickstart -k gui/$(id -u)/dev.chatwire.bridge
launchctl kickstart -k gui/$(id -u)/dev.chatwire.web
```

Then navigate to <http://localhost:8723>.

If you set a password, you'll see a login screen. Once logged in, the conversation list populates as the bridge syncs recent messages. Initial sync may take 30–60 seconds depending on the size of `chat.db`.

---

## Additional CLI commands

### `chatwire status`

Shows a summary of your chatwire installation: version, install method, config status, port, agent status, and discovered plugins.

```bash
chatwire status
```

### `chatwire uninstall-agents`

Unloads and removes the launchd agent plists:

```bash
chatwire uninstall-agents
```

### `chatwire migrate`

Migrates a legacy `.env` configuration to the current `config.json` format:

```bash
chatwire migrate
```

Run this if `chatwire doctor` suggests a migration.

---

## Run the health check

```bash
chatwire doctor
```

All critical checks must show a checkmark:

| Check | What it verifies |
|-------|-----------------|
| macOS | Platform detection |
| Python | Version >= 3.10 |
| Full Disk Access | Can read `chat.db` |
| Automation → Messages | Can send via AppleScript |
| config.json | Exists and is mode 600 |
| agent bridge | Plist installed |
| agent web | Plist installed |
| loaded bridge | In `launchctl list` |
| loaded web | In `launchctl list` |
| MCP | MCP package available |
| install method | pipx/uv/standalone detected |
| duplicates | No conflicting installs |

A green checkmark on Full Disk Access and Automation → Messages means the bridge can relay messages.

---

## What's next

- **Send a message**: click a conversation, type, press Return
- **Install a plugin**: [Plugins guide](../guide/plugins.md)
- **Set up Telegram relay**: [Telegram guide](../guide/telegram.md)
- **Configure themes**: [Themes guide](../guide/themes.md)
- **Add the mobile app**: [Mobile guide](../guide/mobile.md)
- **View logs**: `chatwire logs -f`
- **Monitor health**: `curl localhost:8723/healthz`
