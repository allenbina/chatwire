"""Tests for the contact scope setting ("approved" vs "everyone").

Covers the store (whitelist.py), the bridge's inbound filter, the REST API and
web UI send gates, and that the MCP server keeps to the approved list unless
its own contact filter is "all".
"""
from __future__ import annotations

import json
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import bridge
import integrations.mcp as mcp_mod
import web.api_ui as ui_mod
import web.api_v1 as v1_mod
import whitelist as wl

APPROVED = "+15551234567"
STRANGER = "+15550009999"
APPROVED_GROUP = "iMessage;+;chat1"
OTHER_GROUP = "iMessage;+;chat2"


@pytest.fixture
def store(tmp_path, monkeypatch):
    f = tmp_path / "whitelist.json"
    f.write_text(json.dumps({"handles": [APPROVED], "groups": [APPROVED_GROUP]}))
    monkeypatch.setattr(wl, "WHITELIST_FILE", f)
    monkeypatch.setattr(wl, "_cached_mtime", -1.0)
    return f


class TestStore:
    def test_file_without_scope_means_approved(self, store):
        assert wl.contact_scope() == "approved"
        assert not wl.allows_everyone()

    @pytest.mark.parametrize("bad", ["Everyone", "", None, 1, ["everyone"]])
    def test_unrecognised_scope_means_approved(self, store, bad):
        store.write_text(json.dumps({"scope": bad, "handles": [], "groups": []}))
        assert not wl.allows_everyone()

    def test_missing_file_means_approved_and_is_not_created(self, store):
        store.unlink()
        assert not wl.allows_everyone()
        assert not store.exists()

    def test_set_scope_persists_and_keeps_approved_list(self, store):
        wl.set_contact_scope("everyone")
        assert wl.allows_everyone()
        assert json.loads(store.read_text())["scope"] == "everyone"
        assert wl.all_handles() == {APPROVED}
        assert wl.all_groups() == {APPROVED_GROUP}

    def test_editing_the_list_keeps_the_scope(self, store):
        wl.set_contact_scope("everyone")
        wl.add("+15557654321")
        wl.remove(APPROVED)
        wl.add_group(OTHER_GROUP)
        assert wl.allows_everyone()

    def test_set_scope_rejects_unknown_value(self, store):
        with pytest.raises(ValueError):
            wl.set_contact_scope("all")
        assert wl.contact_scope() == "approved"


def _msg(handle="", group="", from_me=False):
    return SimpleNamespace(is_group=bool(group), chat_guid=group, handle=handle,
                           is_from_me=from_me, text="hi", attachments=[])


class TestBridgeFilter:
    def test_approved_scope_relays_only_the_list(self, store):
        assert bridge._should_relay(_msg(APPROVED))
        assert not bridge._should_relay(_msg(STRANGER))
        assert bridge._should_relay(_msg(APPROVED, APPROVED_GROUP))
        assert not bridge._should_relay(_msg(APPROVED, OTHER_GROUP))

    def test_everyone_scope_relays_all_inbound(self, store):
        wl.set_contact_scope("everyone")
        assert bridge._should_relay(_msg(STRANGER))
        assert bridge._should_relay(_msg(STRANGER, OTHER_GROUP))

    def test_everyone_scope_still_skips_own_and_blank(self, store):
        wl.set_contact_scope("everyone")
        assert not bridge._should_relay(_msg(STRANGER, from_me=True))
        assert not bridge._should_relay(_msg(STRANGER, OTHER_GROUP, from_me=True))
        assert not bridge._should_relay(_msg(""))


def _client(mod):
    app = FastAPI()
    app.include_router(mod.router)
    app.dependency_overrides = {}
    return TestClient(app, raise_server_exceptions=False)


@pytest.fixture
def sends():
    """Stub the scope sources and AppleScript layer; record guard calls."""
    result = MagicMock(status="delivered", hint="", service="iMessage")
    guard = MagicMock()
    with patch.object(ui_mod, "_relay_handles", return_value={APPROVED}), \
         patch.object(v1_mod, "_relay_handles", return_value={APPROVED}), \
         patch.object(v1_mod, "check_send_guard", guard), \
         patch.object(v1_mod, "send_text_confirm", return_value=result), \
         patch("chat_send.check_send_guard", guard), \
         patch("chat_send.send_text_confirm", return_value=result), \
         patch("chat_send.send_text_to_chat_confirm", return_value=result):
        yield guard


class TestWebUi:
    prefix = ui_mod.router.prefix

    def _send(self, **body):
        return _client(ui_mod).post(f"{self.prefix}/send", json={"handle": "", "text": "hi", **body})

    def test_approved_scope_blocks_strangers(self, store, sends):
        assert self._send(handle=STRANGER).status_code == 403
        assert self._send(guid=OTHER_GROUP).status_code == 403
        sends.assert_not_called()

    def test_everyone_scope_sends_through_the_anti_spam_guard(self, store, sends):
        wl.set_contact_scope("everyone")
        assert self._send(handle=STRANGER).status_code == 200
        assert self._send(guid=OTHER_GROUP).status_code == 200
        assert sends.call_count == 2

    def test_everyone_scope_still_rejects_blank_handle(self, store, sends):
        wl.set_contact_scope("everyone")
        assert self._send(handle="").status_code == 403

    def test_scope_endpoint_round_trip(self, store):
        c, url = _client(ui_mod), f"{self.prefix}/whitelist/scope"
        assert c.get(url).json() == {"scope": "approved"}
        assert c.post(url, json={"scope": "everyone"}).status_code == 200
        assert c.get(url).json() == {"scope": "everyone"}
        assert c.post(url, json={"scope": "nope"}).status_code == 400
        assert c.get(url).json() == {"scope": "everyone"}


class TestRestApi:
    def _call(self, method, path, **kw):
        import hashlib
        key = "k" * 32
        with patch.object(v1_mod, "_api_key_hash",
                          return_value=hashlib.sha256(key.encode()).hexdigest()), \
             patch.object(v1_mod, "_history_for", return_value=([], False)):
            return _client(v1_mod).request(
                method, f"{v1_mod.router.prefix}{path}", headers={"X-API-Key": key}, **kw)

    @pytest.mark.parametrize("scope,status", [("approved", 403), ("everyone", 200)])
    def test_send_and_history_follow_the_scope(self, store, sends, scope, status):
        wl.set_contact_scope(scope)
        r = self._call("POST", "/send", json={"handle": STRANGER, "text": "hi"})
        assert r.status_code == status
        r = self._call("GET", "/messages", params={"handle": STRANGER})
        assert r.status_code == status


class TestMcpStaysOnApprovedList:
    @pytest.mark.parametrize("contact_filter,approved_only",
                             [("whitelist", True), ("explicit", True), ("all", False)])
    def test_listing_tools(self, store, contact_filter, approved_only):
        wl.set_contact_scope("everyone")
        with patch.object(mcp_mod, "_load_mcp_config",
                          return_value={"contact_filter": contact_filter}), \
             patch.object(mcp_mod, "_list_conversations_fn", return_value=[]) as fn:
            mcp_mod.tool_list_conversations()
            mcp_mod.tool_get_unread_summary()
        assert [c.kwargs for c in fn.call_args_list] == [{"approved_only": approved_only}] * 2

    def test_read_messages_refuses_strangers(self, store):
        wl.set_contact_scope("everyone")
        with patch.object(mcp_mod, "_load_mcp_config", return_value={}), \
             patch.object(mcp_mod, "_history_for", return_value=([], False)) as hist:
            assert mcp_mod.tool_read_messages(STRANGER)["error"] == "contact_not_allowed"
            hist.assert_not_called()
            mcp_mod.tool_read_messages(APPROVED)
        hist.assert_called_once_with(APPROVED, approved_only=True)
