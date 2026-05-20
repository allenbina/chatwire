# MCP integration

chatwire exposes an MCP (Model Context Protocol) server that lets LLM clients — Claude, GPT, and any MCP-compatible agent — read conversations and send messages on your behalf.

## What is MCP?

MCP is an open protocol for connecting LLM clients to external tools and data sources. chatwire implements an MCP server so you can say "reply to Alice's message with ..." in Claude Code or Claude Desktop, and it actually sends the iMessage from your Mac.

## Install MCP support

MCP support is an optional extra — it's not installed by default:

```bash
pipx inject chatwire "chatwire[mcp]"
# or:
pip install "chatwire[mcp]"
```

Verify:

```bash
chatwire doctor
#   ✓ MCP package — installed
```

## Start the MCP server

chatwire's MCP server uses stdio transport (stdin/stdout):

```bash
chatwire mcp
```

Configure this as a local MCP server in your LLM client.

### Claude Code configuration

Add to `~/.claude/claude_desktop_config.json` (or the equivalent MCP server config):

```json
{
  "mcpServers": {
    "chatwire": {
      "command": "chatwire",
      "args": ["mcp"]
    }
  }
}
```

### Claude Desktop configuration

Same format — add to the MCP servers section in Claude Desktop settings.

### Other clients

Any MCP-compatible client that supports stdio transport will work. Point it at `chatwire mcp`.

## Available tools

!!! info "MCP v2"
    The MCP server has been updated to v2 internally (10 tools, 4 scopes, confirmation flow, dual transport). The features listed below exist in code but have not been fully tested end-to-end. If you encounter issues, please report them.

The MCP server exposes these tools to the LLM client:

| Tool | Description |
|------|-------------|
| `list_conversations` | List recent conversations with sender names and timestamps |
| `get_messages` | Get messages in a conversation (by handle or group GUID) |
| `send_message` | Send an iMessage or SMS to a contact |
| `search_messages` | Search messages by text (full-text search) |
| `get_contact` | Look up a contact by handle or name |
| `list_whitelist` | List whitelisted contacts |

Additional tools exist in the v2 codebase (10 total). Run `chatwire mcp` and inspect the tool list for the current set.

## Scopes and access control

MCP tool access is controlled by 4 scopes. Configure which scopes are available in **Settings → MCP**:

| Scope | Tools unlocked |
|-------|---------------|
| `read_conversations` | `list_conversations`, `get_messages`, `search_messages`, `get_contact`, `list_whitelist` |
| `send_messages` | `send_message` |
| `manage_settings` | Configuration read/write tools |
| `trigger_actions` | Automation triggers |

The `send_messages` scope lets the LLM send messages as you. Enable it only with clients you trust.

**Confirmation flow:** When `send_messages` scope is enabled, chatwire can optionally prompt for confirmation before sending. Configure in Settings → MCP → Require confirmation for sends.

**Dual transport:** The MCP server supports both stdio (default, via `chatwire mcp`) and HTTP/SSE transport (via the web server at `/mcp/`). Stdio is recommended for local use; HTTP/SSE enables remote access.

## API keys for MCP

If your chatwire instance has a web UI password set, you'll need an API key for MCP:

1. Open **Settings → Security → API Keys**
2. Click **Generate new key**
3. Choose the scopes (`read_conversations`, `send_messages`, etc.)
4. Copy the key (format: `cwk_<hex>`)

Provide the key as a Bearer token when configuring the MCP client, or set it in the MCP server configuration:

```json
{
  "mcpServers": {
    "chatwire": {
      "command": "chatwire",
      "args": ["mcp"],
      "env": {
        "CHATWIRE_API_KEY": "cwk_yourkeyhere"
      }
    }
  }
}
```

## Security considerations

- **The `send_messages` scope lets an LLM send messages as you.** Only enable it with trusted clients and carefully-scoped agents.
- **Stdio transport** exposes no network port — the LLM client launches `chatwire mcp` as a subprocess on the same machine. HTTP/SSE transport does expose a port; secure it appropriately.
- **Scopes are enforced** — a client with only `read_conversations` scope cannot send messages, even if the LLM asks for it.
- **Rate limiting** — MCP sends go through the same anti-spam fuse as web UI sends.

## Troubleshooting

**`chatwire mcp` fails with import error:**
```
chatwire mcp: MCP support requires the 'mcp' package.
Install it with: pip install 'chatwire[mcp]'
```
Run `pipx inject chatwire "chatwire[mcp]"` and try again.

**Tools don't appear in the LLM client:**
- Verify the MCP server config points to the right `chatwire` binary (`which chatwire`)
- Start `chatwire mcp` manually and check for errors
- Restart the LLM client after updating the config

**Send tool is unauthorized:**
- Check that your API key has `send_messages` scope
- Or disable the web UI password (if on a trusted network) — no auth required then
