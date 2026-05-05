"""chat-bridge runtime core.

Responsibility breakdown:

  - **This file** owns the chat.db poll loop, the relay-scope filter (SELF +
    whitelist), bridge-echo dedup so our own outbound doesn't bounce back,
    the JSONL debug mirror, and the integration registry.
  - **`integrations/<name>/`** owns rendering inbound events on a specific
    surface (Telegram, webhook, …) and translating that surface's user
    actions into outbound iMessage sends. Integrations call back into this
    file via the `BridgeContext` they receive in `start()`.

Outbound is initiated by an integration via `ctx.send_text` / `ctx.send_file`;
the context wraps the AppleScript send and records the echo so the next poll
doesn't relay our own send back through every integration.
"""
from __future__ import annotations

import asyncio
import json
import logging
import os
import time
from collections import deque
from pathlib import Path

import config as _bridge_config  # noqa: E402 — must run before env-consuming imports
_bridge_config.apply_to_environ()

from chat_db import ChatDBReader, InboundMessage
from contacts import load_lookup as load_contacts
from echo_log import register as echo_register, seen_recently as echo_seen
from chat_send import (
    SendResult, send_file_confirm, send_file_to_chat_confirm,
    send_text_confirm, send_text_to_chat_confirm,
)
from whitelist import all_groups as wl_all_groups, all_handles as wl_all
from integrations.base import BridgeContext, SendOutcome, SendTarget
from integrations.telegram import TelegramIntegration
from integrations.webhook import WebhookIntegration

logging.basicConfig(
    format="%(asctime)s %(name)s %(levelname)s %(message)s",
    level=logging.INFO,
)
# httpx at INFO prints the bot-token-bearing getUpdates URL every ~10s.
# Stderr is world-readable on this Mac; anything that leaks the token there
# owns the bot.
logging.getLogger("httpx").setLevel(logging.WARNING)
log = logging.getLogger("chat-bridge")

# ---------- core configuration ----------

SELF_HANDLES = {
    h.strip().lower()
    for h in os.environ.get("SELF_HANDLES", "").split(",")
    if h.strip()
}

POLL_INTERVAL_S = float(os.environ.get("POLL_INTERVAL_S", "2"))

# Optional observer/debug log: when set, every relayed inbound message and
# successful outbound send is appended as one JSONL line. Not touched by
# normal operation; safe to `tail -f` from a separate SSH session.
DEBUG_MIRROR_FILE = os.environ.get("DEBUG_MIRROR_FILE", "").strip() or None

STATE_DIR = Path.home() / ".imessage-tg"
STATE_DIR.mkdir(parents=True, exist_ok=True)
STATE_PATH = STATE_DIR / "state.json"

# ---------- relay scope ----------

def relay_handles() -> set[str]:
    """Live view: SELF (env) + whitelist (runtime-mutable file)."""
    return SELF_HANDLES | wl_all()


def relay_groups() -> set[str]:
    """Live view of whitelisted group-chat GUIDs. Groups are opt-in: none are
    seeded from env, they're added via inline search or /whitelist_add."""
    return wl_all_groups()


# ---------- mirror (debug JSONL) ----------

def mirror(event: str, **fields: object) -> None:
    """Append one JSONL line to DEBUG_MIRROR_FILE if set. Never raises."""
    if not DEBUG_MIRROR_FILE:
        return
    line = json.dumps(
        {"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "event": event, **fields},
        ensure_ascii=False, default=str,
    )
    try:
        with open(DEBUG_MIRROR_FILE, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        log.exception("mirror append failed")


# ---------- bridge-echo dedup ----------
# Short-lived memory of what the bridge itself just sent, so we don't echo
# our own outbound through the inbound poll. Keyed by (handle, body, ts).
# iMessage records bridge sends as is_from_me=1 with handle == recipient, so
# without this every outbound send would bounce back to every integration.
SENT_ECHO_WINDOW_S = 30
_sent_recently: deque[tuple[str, str, float]] = deque(maxlen=64)
# Photos can't be deduped by body (chat.db records them with text="￼"), so
# track a separate "we just sent SOME photo to <handle>" memory.
_sent_photos_recently: deque[tuple[str, float]] = deque(maxlen=64)


def _record_text_send(handle: str, body: str) -> None:
    _sent_recently.append((handle.lower(), body.strip(), time.time()))
    echo_register(handle, "text", body)


def _record_photo_send(handle: str) -> None:
    _sent_photos_recently.append((handle.lower(), time.time()))
    echo_register(handle, "photo")


def _is_bridge_text_echo(handle: str, body: str) -> bool:
    now = time.time()
    target = (handle.lower(), body.strip())
    while _sent_recently and now - _sent_recently[0][2] > SENT_ECHO_WINDOW_S:
        _sent_recently.popleft()
    if any((h, b) == target for h, b, _ in _sent_recently):
        return True
    # Cross-process: web-originated text sends record into echo_log too.
    return echo_seen(handle, "text", body, SENT_ECHO_WINDOW_S)


def _is_bridge_photo_echo(handle: str) -> bool:
    now = time.time()
    target = handle.lower()
    while _sent_photos_recently and now - _sent_photos_recently[0][1] > SENT_ECHO_WINDOW_S:
        _sent_photos_recently.popleft()
    if any(h == target for h, _ in _sent_photos_recently):
        return True
    return echo_seen(handle, "photo", None, SENT_ECHO_WINDOW_S)


# ---------- inbound filter ----------

def _should_relay(msg: InboundMessage) -> bool:
    # Group-chat path: gate on the chat GUID, not the sender handle. Members
    # of a whitelisted group get relayed regardless of whether their own
    # handle is on the 1:1 whitelist — that's the whole point.
    if msg.is_group:
        if msg.chat_guid not in relay_groups():
            return False
        # Our own outgoing to group chats arrive with handle='' (handle_id is
        # NULL on outgoing group rows); don't relay those as incoming. Bridge
        # echoes on group sends are handled by the same handle=='' filter.
        if msg.is_from_me:
            return False
        return True

    h = msg.handle.lower()
    if h not in relay_handles():
        return False
    # Self-messages to your own Apple ID are recorded ONLY as is_from_me=1
    # in chat.db (there's no separate "received" row on the same account).
    # Relay those so the Phase A self-test actually produces traffic.
    if msg.is_from_me:
        if h not in SELF_HANDLES:
            return False  # bridge's own outbound to non-self contacts — skip
        if _is_bridge_text_echo(msg.handle, msg.text):
            return False  # we just sent this text from an integration; don't bounce
        if msg.attachments and _is_bridge_photo_echo(msg.handle):
            return False  # we just sent a photo from an integration; don't bounce
    return True


def _group_consecutive(messages: list[InboundMessage]) -> list[list[InboundMessage]]:
    """Collapse runs of relayable messages from the same handle AND chat into
    batches.

    Multi-line bursts ("yes\\nyes\\nlol") that arrive in one poll get rendered
    as a single message instead of N separate ones. We also key on chat_guid
    so an Eileen-in-Civi-kids message doesn't get merged with a Eileen-1:1
    message that happens to arrive in the same poll. Messages with
    attachments or threaded-reply context aren't merged because the
    integration's prefix/quote rendering makes mashing them visually messy.
    """
    batches: list[list[InboundMessage]] = []
    for m in messages:
        if not _should_relay(m):
            continue
        if (batches
                and batches[-1][-1].handle == m.handle
                and batches[-1][-1].chat_guid == m.chat_guid
                and not m.attachments
                and not (m.parent_text or m.parent_handle)
                and not batches[-1][-1].attachments
                and not (batches[-1][-1].parent_text or batches[-1][-1].parent_handle)):
            batches[-1].append(m)
        else:
            batches.append([m])
    return batches


# ---------- BridgeContext implementation ----------

def _to_outcome(r: SendResult) -> SendOutcome:
    """SendResult is the rich AppleScript-flavored shape; SendOutcome is the
    integration-friendly shape. The interesting fields line up 1:1."""
    return SendOutcome(
        status=r.status,
        hint=r.hint,
        service=r.service or "",
        fell_back_to_sms=r.fell_back_to_sms,
    )


class BridgeContextImpl:
    """Concrete BridgeContext passed to each integration's start().

    Implements the `integrations.base.BridgeContext` Protocol (send_text,
    send_file, name_for, mirror) plus a few in-repo extras consumed by the
    bundled Telegram (and future web) integrations:

      - `contacts`: shared handle_lc -> display_name dict (mutated by
        reload_contacts; integrations read from it directly for bulk lookup).
      - `chatdb`: the live ChatDBReader, for capability/group queries.
      - `reload_contacts()`: re-read Contacts.app and update the shared dict.
      - `relay_scope()`: SELF + whitelist + group GUIDs.

    Third-party integrations should type their `ctx` as the Protocol and
    only use the four declared methods. The extras are an in-repo
    convenience.
    """

    def __init__(self, contacts: dict[str, str], chatdb: ChatDBReader | None):
        self.contacts = contacts
        self.chatdb = chatdb

    async def send_text(self, target: SendTarget, body: str) -> SendOutcome:
        if target.is_group:
            r = await asyncio.to_thread(send_text_to_chat_confirm, target.value, body)
        else:
            r = await asyncio.to_thread(send_text_confirm, target.value, body)
            # Group outgoing rows have handle='' and are filtered by
            # _should_relay anyway; only 1:1 sends need echo registration.
            _record_text_send(target.value, body)
        return _to_outcome(r)

    async def send_file(self, target: SendTarget, path: Path) -> SendOutcome:
        if target.is_group:
            r = await asyncio.to_thread(send_file_to_chat_confirm, target.value, path)
        else:
            r = await asyncio.to_thread(send_file_confirm, target.value, path)
            _record_photo_send(target.value)
        return _to_outcome(r)

    def name_for(self, handle: str) -> str | None:
        return self.contacts.get(handle.lower())

    def mirror(self, event: str, **fields: object) -> None:
        mirror(event, **fields)

    def reload_contacts(self) -> int:
        new = load_contacts()
        self.contacts.clear()
        self.contacts.update(new)
        return len(self.contacts)

    def relay_scope(self) -> dict[str, set[str]]:
        return {
            "self": set(SELF_HANDLES),
            "handles": relay_handles(),
            "groups": relay_groups(),
        }


# ---------- integration registry ----------

def _build_integrations() -> list:
    """Instantiate enabled integrations from env config.

    Phase 4 step 2 keeps the legacy env-var contract: TELEGRAM_BOT_TOKEN +
    TELEGRAM_ALLOWED_USER_IDS for Telegram, WEBHOOK_URL for webhook. Step 5
    will add nested config.json `integrations: {<name>: {...}}` and
    auto-discovery via importlib.metadata entry points.
    """
    integrations: list = []

    if os.environ.get("TELEGRAM_BOT_TOKEN"):
        allowed = {
            int(x.strip())
            for x in os.environ.get("TELEGRAM_ALLOWED_USER_IDS", "").split(",")
            if x.strip()
        }
        if not allowed:
            raise SystemExit(
                "TELEGRAM_ALLOWED_USER_IDS must contain at least one numeric user ID"
            )
        integrations.append(TelegramIntegration({
            "bot_token": os.environ["TELEGRAM_BOT_TOKEN"],
            "allowed_user_ids": list(allowed),
        }))

    if os.environ.get("WEBHOOK_URL"):
        integrations.append(WebhookIntegration({
            "url": os.environ["WEBHOOK_URL"],
            "secret": os.environ.get("WEBHOOK_SECRET", ""),
            "timeout_s": float(os.environ.get("WEBHOOK_TIMEOUT_S", "10")),
        }))

    return integrations


# ---------- poll loop ----------

async def poll_loop(reader: ChatDBReader, integrations: list) -> None:
    log.info("poll loop starting (interval=%.1fs, integrations=%s, relay_handles=%s)",
             POLL_INTERVAL_S,
             [getattr(i, "NAME", "?") for i in integrations],
             sorted(relay_handles()))
    while True:
        try:
            messages = reader.poll()
            for batch in _group_consecutive(messages):
                if len(batch) == 1:
                    msg = batch[0]
                else:
                    head = batch[0]
                    msg = InboundMessage(
                        rowid=batch[-1].rowid,
                        handle=head.handle,
                        text="\n".join(m.text.strip() for m in batch if m.text.strip()),
                        attachments=[],
                        is_from_me=head.is_from_me,
                        chat_guid=head.chat_guid,
                        chat_identifier=head.chat_identifier,
                        chat_name=head.chat_name,
                        is_group=head.is_group,
                    )
                # Mirror inbound centrally: integrations only mirror their
                # own outbound. Otherwise N integrations would each log the
                # same inbound row N times.
                mirror("inbound", handle=msg.handle, is_from_me=msg.is_from_me,
                       text=msg.text,
                       attachments=[str(a.path) for a in msg.attachments],
                       reply_to=msg.parent_handle or None,
                       chat_guid=msg.chat_guid or None,
                       chat_name=msg.chat_name or None)
                for integ in integrations:
                    try:
                        await integ.on_inbound(msg)
                    except Exception:
                        log.exception("integration %s on_inbound failed",
                                      getattr(integ, "NAME", "?"))
        except Exception:
            log.exception("poll iteration failed; sleeping and retrying")
        await asyncio.sleep(POLL_INTERVAL_S)


# ---------- main ----------

async def amain() -> None:
    if not (SELF_HANDLES or wl_all()):
        raise SystemExit(
            "SELF_HANDLES or WHITELIST_HANDLES must contain at least one handle"
        )

    reader = ChatDBReader(STATE_PATH)
    reader.initialize_to_now()
    contacts = load_contacts()
    ctx = BridgeContextImpl(contacts=contacts, chatdb=reader)

    integrations = _build_integrations()
    if not integrations:
        raise SystemExit(
            "No integrations enabled. Set TELEGRAM_BOT_TOKEN (with "
            "TELEGRAM_ALLOWED_USER_IDS) or WEBHOOK_URL in your config."
        )

    log.info("starting; integrations=%s relay=%s",
             [i.NAME for i in integrations], sorted(relay_handles()))

    started: list = []
    try:
        for integ in integrations:
            await integ.start(ctx)
            started.append(integ)
        await poll_loop(reader, integrations)
    finally:
        for integ in reversed(started):
            try:
                await integ.stop()
            except Exception:
                log.exception("integration %s stop failed",
                              getattr(integ, "NAME", "?"))


def main() -> None:
    asyncio.run(amain())


if __name__ == "__main__":
    main()
