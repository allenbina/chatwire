# HANDOFF: Per-Plugin Test Suites

## Context

Every plugin in `chatwire-plugins/` needs its own test suite. Currently none of them have tests (except chatwire-test-plugin which is a kitchen-sink test harness, not a real plugin). These tests should run before every big release.

**Repo:** `/home/mediafront/git/chatwire` (single repo — chatwire-dev was merged in)

## Plugins to test

Each plugin lives at `chatwire-plugins/<name>/` and has a single `__init__.py` with the integration class.

| Plugin | Directory | Notes |
|--------|-----------|-------|
| chatwire-telegram | `chatwire-plugins/chatwire-telegram/` | Two-way bridge, uses httpx for Telegram Bot API |
| chatwire-webhook | `chatwire-plugins/chatwire-webhook/` | POSTs to webhook URL, uses httpx |
| chatwire-apprise | `chatwire-plugins/chatwire-apprise/` | Uses apprise library, never been tested |
| chatwire-mqtt | `chatwire-plugins/chatwire-mqtt/` | Uses paho-mqtt, pub/sub |
| chatwire-ntfy | `chatwire-plugins/chatwire-ntfy/` | Uses httpx to POST to ntfy server |
| chatwire-xmpp | `chatwire-plugins/chatwire-xmpp/` | Uses slixmpp, never been tested |

## What to do

For each plugin:

1. **Read** `chatwire-plugins/<name>/chatwire_<name>/__init__.py` to understand:
   - The class name and what it inherits
   - What hooks it implements (on_message, on_send, start, stop, health_check, etc.)
   - What external deps it uses (httpx, paho.mqtt, slixmpp, apprise)
   - Its SETTINGS_SCHEMA
   - Any edge cases or error handling

2. **Create** `chatwire-plugins/<name>/tests/test_<name>.py` with:
   - Mock all external dependencies (httpx, MQTT client, XMPP client, apprise, etc.) — tests must run without network
   - Test initialization with valid config
   - Test initialization with missing/invalid config (should fail gracefully)
   - Test each hook (on_message, on_send if present) with mocked deps
   - Test health_check if present
   - Test start/stop lifecycle
   - Test error handling (network failure, auth failure, timeout)
   - Test SETTINGS_SCHEMA validation if applicable
   - Use pytest fixtures, tmp_path for any file I/O

3. **Create** `chatwire-plugins/<name>/tests/__init__.py` (empty)

## Style guidelines

- Look at existing tests in `tests/` for patterns (e.g., `test_mcp.py`, `test_plugin_installer.py`)
- Use `unittest.mock.patch` and `MagicMock` for external deps
- Use `pytest.mark.asyncio` for async hooks
- Each test file should be self-contained — no cross-plugin test deps
- Structured: group tests in classes by capability (TestInit, TestOnMessage, TestHealthCheck, etc.)
- No network calls, no real MQTT brokers, no real Telegram API calls

## Acceptance criteria

- [ ] 6 test files created (one per plugin)
- [ ] Each test file has at least 5 meaningful tests
- [ ] All tests pass: `python -m pytest chatwire-plugins/*/tests/ -v`
- [ ] No tests require network access or real credentials
- [ ] xmpp and apprise are tested (they never have been)

## Do NOT

- Modify any plugin source code
- Create handoff docs
- Touch anything outside `chatwire-plugins/*/tests/`
