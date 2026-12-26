"""Tests for web alert delivery: subscribe, unsubscribe, test and the tailer."""
from __future__ import annotations

import asyncio
import json
from types import SimpleNamespace

import pytest
import pywebpush
from fastapi.testclient import TestClient

import web.main as main

SUB = {"endpoint": "https://push.example/abc", "keys": {"p256dh": "k", "auth": "a"}}
OTHER = {**SUB, "endpoint": "https://push.example/def"}
INBOUND = {"event": "inbound", "is_from_me": False, "handle": "+15551234567", "text": "hi"}


@pytest.fixture
def sent(tmp_path, monkeypatch):
    """Record pushes instead of sending them. Raises for endpoints in .fail."""
    calls = SimpleNamespace(items=[], fail={})

    def fake_webpush(**kw):
        code = calls.fail.get(kw["subscription_info"]["endpoint"])
        if code:
            raise pywebpush.WebPushException("no", response=SimpleNamespace(status_code=code, text=""))
        calls.items.append(kw)

    monkeypatch.setattr(pywebpush, "webpush", fake_webpush)
    monkeypatch.setattr(main, "PUSH_SUBS_FILE", tmp_path / "push_subs.json")
    monkeypatch.setattr(main, "VAPID_PRIVATE_KEY", "priv")
    monkeypatch.setattr(main, "VAPID_PUBLIC_KEY", "pub")
    monkeypatch.setattr(main._bridge_config, "load_config", lambda *a, **k: {"web": {}})
    return calls


@pytest.fixture
def client(sent, monkeypatch):
    monkeypatch.setattr(main.app.state, "auth_block", None, raising=False)
    return TestClient(main.app)  # no "with": startup tasks stay off


def test_subscribe_replaces_same_device_and_unsubscribe_removes_it(client):
    for sub in (SUB, SUB, OTHER):
        assert client.post("/push/subscribe", json={"subscription": sub}).status_code == 200
    assert main._load_subs() == [SUB, OTHER]
    assert client.post("/push/unsubscribe", json={"endpoint": SUB["endpoint"]}).status_code == 200
    assert main._load_subs() == [OTHER]


@pytest.mark.parametrize("bad", [
    None, "x", {}, {"endpoint": "https://push.example/a"},
    {**SUB, "endpoint": "http://localhost:1/"}, {**SUB, "keys": {"p256dh": "k"}},
])
def test_subscribe_rejects_invalid_subscriptions(client, bad):
    assert client.post("/push/subscribe", json={"subscription": bad}).status_code == 400
    assert main._load_subs() == []


def test_body_that_is_not_an_object_is_rejected(client):
    assert client.post("/push/subscribe", json=[1]).status_code == 400
    assert client.post("/push/subscribe", content=b"nope").status_code == 400


def test_test_alert_goes_only_to_the_named_device(client, sent):
    main._save_subs([SUB, OTHER])
    assert client.post("/push/test", json={"endpoint": SUB["endpoint"]}).status_code == 200
    assert [c["subscription_info"] for c in sent.items] == [SUB]
    assert client.post("/push/test", json={"endpoint": "https://push.example/zzz"}).status_code == 404
    sent.fail[OTHER["endpoint"]] = 500
    assert client.post("/push/test", json={"endpoint": OTHER["endpoint"]}).status_code == 502


def test_event_reaches_every_device_and_gone_ones_are_removed(sent):
    third = {**SUB, "endpoint": "https://push.example/ghi"}
    main._save_subs([SUB, OTHER, third])
    sent.fail = {SUB["endpoint"]: 410, OTHER["endpoint"]: 500}
    asyncio.run(main._push_event(INBOUND))
    assert [c["subscription_info"] for c in sent.items] == [third]
    assert main._load_subs() == [OTHER, third]
    assert json.loads(sent.items[0]["data"])["handle"] == INBOUND["handle"]
    assert sent.items[0]["ttl"] > 0


def test_event_respects_selected_contacts(sent, monkeypatch):
    main._save_subs([SUB])
    web = {"notify_mode": "selected", "notification_selected_contacts": ["+15550000000"]}
    monkeypatch.setattr(main._bridge_config, "load_config", lambda *a, **k: {"web": web})
    asyncio.run(main._push_event(INBOUND))
    assert sent.items == []
    web["notification_selected_contacts"] = [INBOUND["handle"]]
    asyncio.run(main._push_event(INBOUND))
    assert len(sent.items) == 1


def test_tailer_keeps_running_after_a_bad_event(sent, tmp_path, monkeypatch):
    main._save_subs([SUB])
    mirror = tmp_path / "mirror.jsonl"
    mirror.write_text("")
    monkeypatch.setattr(main, "MIRROR_FILE", mirror)

    async def run():
        task = asyncio.create_task(main._push_tailer())
        await asyncio.sleep(0.1)
        with mirror.open("a") as f:
            f.write("not json\n[1]\n" + json.dumps({**INBOUND, "text": 5}) + "\n")
            f.write(json.dumps(INBOUND) + "\n")
        for _ in range(50):
            await asyncio.sleep(0.1)
            if sent.items or task.done():
                break
        alive = not task.done()
        task.cancel()
        return alive

    assert asyncio.run(run())
    assert len(sent.items) == 1


def test_settings_page_shows_the_saved_detail_level(client, monkeypatch):
    import config

    monkeypatch.setattr(config, "load_config", lambda *a, **k: {"web": {"notification_detail": "private"}})
    assert client.get("/api/ui/settings/notifications").json()["notification_detail"] == "private"
    assert main._notification_detail() == "private"
