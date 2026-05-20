# Handoff — Kitchen Sink Test Plugin (1 chunk)

> A "chatwire-test-plugin" package that exercises every plugin capability.
> Used as a pre-release gate: install, verify all features work, uninstall.
> Logs structured pass/fail for each capability so the test script can
> verify programmatically.

## 1. State

- **Plugin protocol**: `integrations/base.py` — `start()`, `stop()`,
  `on_inbound()`, `on_notify()`, `on_official_message()`, `on_outbound()`,
  `transform_inbound()`, `transform_outbound()`.
- **Sandbox tiers**: ui, notify, official, core (`integrations/sandbox.py`).
- **Theme entry point**: `chatwire.themes` — module with `SCHEMES` list +
  `CSS` string (`chatwire-plugins/chatwire-theme-example/` as reference).
- **Settings schema**: JSON Schema with `x-ui-type` extensions.
- **Plugin state**: auto-tracked in `~/.chatwire/plugins/<name>/state.json`
  (error count, consecutive failures, health derivation).
- **Health tiers**: healthy (0 errors/24h) → degraded (1-5) → failing (5+).
- **Existing examples**: `chatwire-example` (minimal), `chatwire-webhook`
  (official tier), `chatwire-theme-example` (ui tier).

## 2. Design

### Package: `chatwire-test-plugin`

Location: `chatwire-plugins/chatwire-test-plugin/`

Two entry points in one package:
```toml
[project.entry-points."chatwire.integrations"]
test_plugin = "chatwire_test_plugin:TestPlugin"

[project.entry-points."chatwire.themes"]
chatwire_test_plugin = "chatwire_test_plugin.theme"
```

### Tier: `official`

Needs official tier to test message text access, opaque IDs, and send
capability. This is the highest tier available to third-party plugins.

### Capabilities to exercise

| Capability | How it's tested | Log tag |
|---|---|---|
| **start()** | Log on load, record timestamp | `TEST_PLUGIN:START` |
| **stop()** | Log on unload | `TEST_PLUGIN:STOP` |
| **on_notify()** | Receive sanitized event, log sender name + is_group | `TEST_PLUGIN:NOTIFY` |
| **on_official_message()** | Receive message text + opaque ID, log summary | `TEST_PLUGIN:MESSAGE` |
| **on_outbound()** | Receive outgoing message event, log target | `TEST_PLUGIN:OUTBOUND` |
| **transform_inbound()** | Prepend `[TEST]` to inbound text (if enabled in settings) | `TEST_PLUGIN:TRANSFORM_IN` |
| **transform_outbound()** | Append ` [test]` to outbound text (if enabled) | `TEST_PLUGIN:TRANSFORM_OUT` |
| **SETTINGS_SCHEMA** | Boolean toggles, password field, number with min/max, select dropdown | `TEST_PLUGIN:SETTINGS` |
| **Theme (SCHEMES + CSS)** | Register "Test Neon" theme (bright green on black) | `TEST_PLUGIN:THEME` |
| **Health tracking** | Intentionally fail on_notify every 10th call to test degraded state | `TEST_PLUGIN:HEALTH` |
| **MIN_SDK/MAX_SDK** | Set reasonable bounds, verify load succeeds | `TEST_PLUGIN:SDK` |
| **Config persistence** | Write a counter to config.json on each start, verify it increments | `TEST_PLUGIN:CONFIG` |
| **DISPLAY_NAME/DESCRIPTION/ICON** | Set metadata, verify in `chatwire status` | — |

### Structured log format

All logs go through Python's `logging.getLogger("chatwire_test_plugin")`.
Format: `TEST_PLUGIN:<CAPABILITY>:<PASS|FAIL>:<detail>`

Examples:
```
TEST_PLUGIN:START:PASS:loaded in 12ms, start_count=3
TEST_PLUGIN:NOTIFY:PASS:received event from "John" (group=false)
TEST_PLUGIN:MESSAGE:PASS:received 42 chars, conv_id=opaque_abc123
TEST_PLUGIN:TRANSFORM_IN:PASS:prepended [TEST] to "hello"
TEST_PLUGIN:HEALTH:PASS:intentional failure (count=10, testing degraded)
TEST_PLUGIN:SETTINGS:PASS:schema validated, 4 fields rendered
TEST_PLUGIN:THEME:PASS:registered "Test Neon" scheme
TEST_PLUGIN:STOP:PASS:clean shutdown, uptime=3600s
```

### Settings schema

```python
SETTINGS_SCHEMA = {
    "type": "object",
    "properties": {
        "enabled": {
            "type": "boolean",
            "default": False,
            "description": "Enable the test plugin"
        },
        "transform_inbound": {
            "type": "boolean",
            "default": False,
            "description": "Prepend [TEST] to inbound messages"
        },
        "transform_outbound": {
            "type": "boolean",
            "default": False,
            "description": "Append [test] to outbound messages"
        },
        "fail_interval": {
            "type": "number",
            "default": 10,
            "minimum": 1,
            "maximum": 100,
            "description": "Fail every Nth on_notify call (tests health tracking)"
        },
        "secret_field": {
            "type": "string",
            "default": "",
            "x-ui-type": "password",
            "description": "Test password field (value doesn't matter)"
        },
        "log_level": {
            "type": "string",
            "enum": ["quiet", "normal", "verbose"],
            "default": "normal",
            "description": "How much to log"
        }
    }
}
```

### Theme module (`chatwire_test_plugin/theme.py`)

```python
SCHEMES = [
    {
        "name": "test-neon",
        "label": "Test Neon",
        "isLight": False,
        "swatch": "#00ff41",
    },
]

CSS = """
[data-theme="test-neon"] {
    --color-bg-h: 0;
    --color-bg-s: 0%;
    --color-bg-l: 5%;
    --color-fg-h: 0;
    --color-fg-s: 0%;
    --color-fg-l: 95%;
    --color-brand-h: 135;
    --color-brand-s: 100%;
    --color-brand-l: 50%;
    --color-accent-h: 135;
    --color-accent-s: 100%;
    --color-accent-l: 50%;
}
"""
```

### pyproject.toml

```toml
[project]
name = "chatwire-test-plugin"
version = "0.1.0"
description = "Kitchen-sink test plugin — exercises every plugin capability"
requires-python = ">=3.10"
dependencies = []

[project.entry-points."chatwire.integrations"]
test_plugin = "chatwire_test_plugin:TestPlugin"

[project.entry-points."chatwire.themes"]
chatwire_test_plugin = "chatwire_test_plugin.theme"

[build-system]
requires = ["setuptools>=64"]
build-backend = "setuptools.backends._legacy:_Backend"
```

## 3. Test script integration

The test script (`scripts/test-install.sh`) plugin suite should:

```bash
# Install
pipx inject chatwire chatwire-test-plugin

# Wait for load
sleep 3
grep "TEST_PLUGIN:START:PASS" ~/Library/Logs/chatwire/stderr.log

# Verify in status
chatwire status | grep -i test_plugin

# Verify theme registered
# (check web UI or grep logs for TEST_PLUGIN:THEME:PASS)

# Verify settings rendered
# (check web UI settings page)

# Send a test message (triggers on_official_message + on_outbound)
# Wait for TEST_PLUGIN:MESSAGE:PASS in logs

# Uninstall
pipx uninject chatwire chatwire-test-plugin
sleep 3
grep "TEST_PLUGIN:STOP:PASS" ~/Library/Logs/chatwire/stderr.log
```

## 4. Verification

After building:
1. `cd chatwire-plugins/chatwire-test-plugin && pip install -e .`
2. Start bridge, check logs for `TEST_PLUGIN:START:PASS`
3. `chatwire status` → lists test_plugin
4. Web UI settings → test plugin settings render (boolean toggles, password, dropdown)
5. Web UI themes → "Test Neon" appears and applies green-on-black
6. Send/receive a message → `TEST_PLUGIN:MESSAGE:PASS` and `TEST_PLUGIN:OUTBOUND:PASS` in logs
7. Wait for 10 events → `TEST_PLUGIN:HEALTH:PASS:intentional failure` + health degrades
8. Uninstall → `TEST_PLUGIN:STOP:PASS`
9. `chatwire status` → test_plugin gone
10. Theme "Test Neon" gone from web UI

Commit: `feat: add kitchen-sink test plugin for install acceptance testing`

## 5. Next prompt

```
Read docs/HANDOFF-test-plugin.md and build the chatwire-test-plugin package.

Create chatwire-plugins/chatwire-test-plugin/ with:
- pyproject.toml (entry points for chatwire.integrations + chatwire.themes)
- chatwire_test_plugin/__init__.py (TestPlugin class, official tier)
- chatwire_test_plugin/theme.py (SCHEMES + CSS for "Test Neon")

The plugin must implement ALL hooks from integrations/base.py:
start, stop, on_notify, on_official_message, on_outbound,
transform_inbound, transform_outbound.

Use SETTINGS_SCHEMA with: enabled (bool), transform_inbound (bool),
transform_outbound (bool), fail_interval (number), secret_field
(password), log_level (enum).

All logs use format: TEST_PLUGIN:<CAPABILITY>:<PASS|FAIL>:<detail>

Read integrations/base.py for the exact method signatures.
Read chatwire-plugins/chatwire-webhook/ as a reference for an official-tier plugin.
Read chatwire-plugins/chatwire-theme-example/ for the theme entry point pattern.

Verify: pip install -e . in the plugin dir, then run pytest in the
main repo to make sure nothing breaks.

Commit: "feat: add kitchen-sink test plugin for install acceptance testing"
```
