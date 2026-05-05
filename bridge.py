"""iMessage <-> Telegram bridge.

POC: Phase A relays only iMessages from SELF_HANDLES (your own Apple ID),
Phase B adds WHITELIST_HANDLES. Single Telegram chat with `From <name>:` prefixes.

Patterned after homelab-docker/claude-tg/bot/bot.py (allowlist gate, atomic
state save, message chunking).
"""
from __future__ import annotations

import asyncio
import json
import logging
import os
import tempfile
import time
from collections import deque
from pathlib import Path

import config as _bridge_config  # noqa: E402 — must run before env-consuming imports
_bridge_config.apply_to_environ()

from telegram import (
    InlineQueryResultArticle, InputTextMessageContent, Update,
)
from telegram.constants import ChatAction
from telegram.ext import (
    Application, CommandHandler, ContextTypes, InlineQueryHandler,
    MessageHandler, filters,
)

from dataclasses import dataclass

from chat_db import ChatDBReader, InboundMessage
from contacts import load_lookup as load_contacts
from echo_log import register as echo_register, seen_recently as echo_seen
from imessage_send import (
    SendResult, send_file_confirm, send_file_to_chat_confirm,
    send_text_confirm, send_text_to_chat_confirm,
)
from prefix import ReplyTarget, format_inbound, parse_reply_target
from whitelist import (
    add as wl_add, add_group as wl_add_group,
    all_handles as wl_all, all_groups as wl_all_groups,
    remove as wl_remove, remove_group as wl_remove_group,
)

logging.basicConfig(
    format="%(asctime)s %(name)s %(levelname)s %(message)s",
    level=logging.INFO,
)
# httpx at INFO prints the bot-token-bearing getUpdates URL every ~10s.
# Stderr is world-readable on this Mac; anything that leaks the token there
# owns the bot.
logging.getLogger("httpx").setLevel(logging.WARNING)
log = logging.getLogger("imessage-tg")

TELEGRAM_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
ALLOWED_USER_IDS = {
    int(x.strip())
    for x in os.environ.get("TELEGRAM_ALLOWED_USER_IDS", "").split(",")
    if x.strip()
}
if not ALLOWED_USER_IDS:
    raise SystemExit("TELEGRAM_ALLOWED_USER_IDS must contain at least one numeric user ID")

SELF_HANDLES = {
    h.strip().lower()
    for h in os.environ.get("SELF_HANDLES", "").split(",")
    if h.strip()
}


def relay_handles() -> set[str]:
    """Live view: SELF (env) + whitelist (runtime-mutable file)."""
    return SELF_HANDLES | wl_all()


def relay_groups() -> set[str]:
    """Live view of whitelisted group-chat GUIDs. Groups are opt-in: none are
    seeded from env, they're added via inline search or /whitelist_add."""
    return wl_all_groups()


if not (SELF_HANDLES or wl_all()):
    raise SystemExit("SELF_HANDLES or WHITELIST_HANDLES must contain at least one handle")

POLL_INTERVAL_S = float(os.environ.get("POLL_INTERVAL_S", "2"))

# Optional observer/debug log: when set, every relayed inbound message and
# successful outbound send is appended as one JSONL line. Not touched by
# normal operation; safe to `tail -f` from a separate SSH session.
DEBUG_MIRROR_FILE = os.environ.get("DEBUG_MIRROR_FILE", "").strip() or None

STATE_DIR = Path.home() / ".imessage-tg"
STATE_DIR.mkdir(parents=True, exist_ok=True)
STATE_PATH = STATE_DIR / "state.json"

# handle -> display name lookup, refreshed on /refresh-contacts.
CONTACTS: dict[str, str] = {}

# Shared chat.db reader, initialized in amain(). Command handlers use it for
# capability lookups (services_for). Kept module-global so handlers can reach
# it without re-opening chat.db (TCC denies fresh opens after ~4 min on this
# host — see project memory).
CHATDB_READER: "ChatDBReader | None" = None

# When set to a future epoch second, _push_inbound is a no-op until then.
_mute_until: float = 0.0

# Plain-text Telegram messages with no /send and no reply-to fall back to
# this target if it's still within STICKY_TTL_S.
STICKY_TTL_S = 600  # 10 min


@dataclass
class SendTarget:
    """Where to send an outbound iMessage. Either a 1:1 handle or a group chat."""
    kind: str   # "handle" or "chat"
    value: str  # handle string OR chat GUID
    label: str  # human label for UI — contact name or group name

    @property
    def is_group(self) -> bool:
        return self.kind == "chat"


_last_target: tuple[SendTarget, float] | None = None


def remember_last_target(target: SendTarget) -> None:
    global _last_target
    _last_target = (target, time.time())


# chat_name tag (lowercased) -> chat GUID. Populated whenever we relay an
# inbound group message so replies in Telegram can route to the right chat
# without carrying a GUID in the visible prefix. Lost on restart; rebuilds
# as new messages arrive.
_chat_guid_by_tag: dict[str, str] = {}


def _chat_tag(msg: InboundMessage) -> str:
    """Stable, user-visible label for a group chat.

    Named groups use their display_name verbatim, with brackets replaced —
    the prefix parser keys on `[...]` delimiters, so embedded brackets would
    confuse the reply round-trip. Unnamed groups fall back to a short tag
    derived from chat_identifier so they're still unique.
    """
    if msg.chat_name:
        return msg.chat_name.replace("[", "(").replace("]", ")")
    short = (msg.chat_identifier or "").removeprefix("chat")[-6:] or "?"
    return f"Group {short}"


def register_chat_tag(tag: str, guid: str) -> None:
    if tag and guid:
        _chat_guid_by_tag[tag.lower()] = guid


def resolve_chat_tag(tag: str) -> str | None:
    return _chat_guid_by_tag.get(tag.lower())


def format_send_reply(verb: str, target: SendTarget, r: SendResult) -> str:
    """Human reply for /send, slug sends, photo sends. verb ∈ {'sent', 'sent photo'}."""
    label = target.label
    status = r.status
    via = " via SMS" if r.fell_back_to_sms else ""
    if status == "delivered":
        return f"✓ delivered{via} → {label}"
    if status == "sent":
        return f"✓ {verb}{via} → {label} (awaiting delivery receipt)"
    if status == "pending":
        return f"⏳ {verb}{via} → {label}, pending — {r.hint}"
    # failed
    return f"⚠️ NOT delivered → {label}: {r.hint or 'unknown error'}"


def get_sticky_target() -> SendTarget | None:
    if _last_target is None:
        return None
    tgt, t = _last_target
    if time.time() - t > STICKY_TTL_S:
        return None
    return tgt

# iMessage's "object replacement character" — placeholder body iMessage uses
# when a row is purely an attachment carrier. Don't relay it as text.
ORC = "\ufffc"

TELEGRAM_CHUNK = 4000

# Single delivery target: the first allowlisted user. Inbound iMessages are
# pushed to this chat. (For POC, ALLOWED_USER_IDS has one entry anyway.)
TARGET_CHAT_ID = next(iter(ALLOWED_USER_IDS))


def authorized(update: Update) -> bool:
    user = update.effective_user
    return user is not None and user.id in ALLOWED_USER_IDS


async def reject(update: Update) -> None:
    user = update.effective_user
    log.warning("rejected user_id=%s name=%s",
                user.id if user else None,
                user.full_name if user else None)
    if update.effective_message:
        await update.effective_message.reply_text("Not authorized.")


def chunk_for_telegram(text: str, n: int = TELEGRAM_CHUNK) -> list[str]:
    if not text:
        return ["(empty)"]
    parts: list[str] = []
    remaining = text
    while remaining:
        if len(remaining) <= n:
            parts.append(remaining)
            break
        split = remaining.rfind("\n", 0, n)
        if split < n // 2:
            split = n
        parts.append(remaining[:split])
        remaining = remaining[split:].lstrip("\n")
    return parts


# ---------- inbound: iMessage -> Telegram ----------

# Short-lived memory of what the bridge itself just sent, so we don't echo our
# own outbound through Telegram when chat.db records it. Keyed by (handle,
# body_trimmed, timestamp). iMessage records bridge sends as is_from_me=1 with
# handle == recipient, so without this every /send would bounce back.
SENT_ECHO_WINDOW_S = 30
_sent_recently: deque[tuple[str, str, float]] = deque(maxlen=64)
# Photos can't be deduped by body (chat.db records them with text="￼"), so
# track a separate "we just sent SOME photo to <handle>" memory.
_sent_photos_recently: deque[tuple[str, float]] = deque(maxlen=64)


def record_bridge_send(handle: str, body: str) -> None:
    _sent_recently.append((handle.lower(), body.strip(), time.time()))
    echo_register(handle, "text", body)


def record_bridge_photo(handle: str) -> None:
    _sent_photos_recently.append((handle.lower(), time.time()))
    echo_register(handle, "photo")


def _is_recent_photo_send(handle: str) -> bool:
    now = time.time()
    target = handle.lower()
    while _sent_photos_recently and now - _sent_photos_recently[0][1] > SENT_ECHO_WINDOW_S:
        _sent_photos_recently.popleft()
    if any(h == target for h, _ in _sent_photos_recently):
        return True
    return echo_seen(handle, "photo", None, SENT_ECHO_WINDOW_S)


def mirror(event: str, **fields: object) -> None:
    """Append one JSONL line to DEBUG_MIRROR_FILE if set. Never raises."""
    if not DEBUG_MIRROR_FILE:
        return
    line = json.dumps({"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "event": event, **fields},
                       ensure_ascii=False, default=str)
    try:
        with open(DEBUG_MIRROR_FILE, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        log.exception("mirror append failed")


def _is_bridge_echo(handle: str, body: str) -> bool:
    now = time.time()
    target = (handle.lower(), body.strip())
    while _sent_recently and now - _sent_recently[0][2] > SENT_ECHO_WINDOW_S:
        _sent_recently.popleft()
    if any((h, b) == target for h, b, _ in _sent_recently):
        return True
    # Also check the cross-process echo log so web-originated text sends
    # don't bounce back through the bridge.
    return echo_seen(handle, "text", body, SENT_ECHO_WINDOW_S)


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
    # Self-messages to your own Apple ID are recorded ONLY as is_from_me=1 in
    # chat.db (there's no separate "received" row on the same account). Relay
    # those so the Phase A self-test actually produces Telegram traffic.
    if msg.is_from_me:
        if h not in SELF_HANDLES:
            return False  # bridge's own outbound to non-self contacts — skip
        if _is_bridge_echo(msg.handle, msg.text):
            return False  # we just sent this text from Telegram; don't bounce
        if msg.attachments and _is_recent_photo_send(msg.handle):
            return False  # we just sent a photo from Telegram; don't bounce
    return True


async def _push_inbound(app: Application, msg: InboundMessage) -> None:
    if time.time() < _mute_until:
        return  # /mute is active

    body = msg.text.strip()
    # Drop the lone object-replacement char when it's just a placeholder for
    # an attachment-only message — the attachment send below carries the info.
    if body == ORC and msg.attachments:
        body = ""

    name = CONTACTS.get(msg.handle.lower())

    chat_tag = _chat_tag(msg) if msg.is_group else ""
    if chat_tag:
        register_chat_tag(chat_tag, msg.chat_guid)

    quote_line = ""
    if msg.parent_text or msg.parent_handle:
        parent_name = (
            "you" if msg.parent_is_from_me
            else (CONTACTS.get(msg.parent_handle.lower()) or msg.parent_handle or "?")
        )
        snippet = (msg.parent_text or "(attachment)").replace(ORC, "(attachment)").strip()
        if len(snippet) > 60:
            snippet = snippet[:60].rstrip() + "…"
        quote_line = f"↪ {parent_name}: {snippet}\n"

    if body or quote_line:
        text = quote_line + format_inbound(
            msg.handle, name, body or "(no text)", chat_name=chat_tag or None,
        )
        for chunk in chunk_for_telegram(text):
            await app.bot.send_message(chat_id=TARGET_CHAT_ID, text=chunk)

    if not msg.is_from_me:
        if msg.is_group:
            remember_last_target(SendTarget(
                kind="chat", value=msg.chat_guid, label=chat_tag,
            ))
        else:
            label = CONTACTS.get(msg.handle.lower(), msg.handle)
            remember_last_target(SendTarget(
                kind="handle", value=msg.handle, label=label,
            ))

    mirror("inbound", handle=msg.handle, is_from_me=msg.is_from_me,
           text=body, attachments=[str(a.path) for a in msg.attachments],
           reply_to=msg.parent_handle or None,
           chat_guid=msg.chat_guid or None,
           chat_name=chat_tag or None)

    for att in msg.attachments:
        if not att.ready:
            await app.bot.send_message(
                chat_id=TARGET_CHAT_ID,
                text=f"(attachment from {msg.handle} not yet downloaded: {att.path.name})",
            )
            continue
        try:
            caption = f"From {CONTACTS.get(msg.handle.lower()) or msg.handle}"
            with att.path.open("rb") as fh:
                if att.mime_type == "image/gif" or att.path.suffix.lower() == ".gif":
                    await app.bot.send_animation(chat_id=TARGET_CHAT_ID, animation=fh,
                                                 caption=caption)
                elif att.mime_type.startswith("image/"):
                    await app.bot.send_photo(chat_id=TARGET_CHAT_ID, photo=fh,
                                             caption=caption)
                elif att.mime_type.startswith("video/"):
                    await app.bot.send_video(chat_id=TARGET_CHAT_ID, video=fh,
                                             caption=caption)
                else:
                    await app.bot.send_document(chat_id=TARGET_CHAT_ID, document=fh,
                                                caption=caption)
        except Exception:
            log.exception("failed to send attachment %s", att.path)


def _group_consecutive(messages: list[InboundMessage]) -> list[list[InboundMessage]]:
    """Collapse runs of relayable messages from the same handle AND chat into
    batches.

    Multi-line bursts ("yes\\nyes\\nlol") that arrive in one poll get rendered
    as a single Telegram message instead of N separate ones. We also key on
    chat_guid so an Eileen-in-Civi-kids message doesn't get merged with a
    Eileen-1:1 message that happens to arrive in the same poll.
    Messages with attachments or threaded-reply context aren't merged because
    the prefix/quote rendering makes mashing them visually messy.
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


async def poll_loop(app: Application, reader: ChatDBReader) -> None:
    log.info("poll loop starting (interval=%.1fs, relay_handles=%s)",
             POLL_INTERVAL_S, sorted(relay_handles()))
    while True:
        try:
            messages = reader.poll()
            for batch in _group_consecutive(messages):
                if len(batch) == 1:
                    await _push_inbound(app, batch[0])
                else:
                    head = batch[0]
                    merged = InboundMessage(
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
                    await _push_inbound(app, merged)
        except Exception:
            log.exception("poll iteration failed; sleeping and retrying")
        await asyncio.sleep(POLL_INTERVAL_S)


# ---------- outbound: Telegram -> iMessage ----------

async def _resolve_target(update: Update, body: str) -> tuple[SendTarget | None, str]:
    """Return (target, body_after_command_prefix). target=None means could not resolve.

    Reply-to-a-relayed-message is the primary routing signal: if the replied
    text carries a [Group] tag, the reply goes back to that group; otherwise
    it goes to the sender's handle. /send <handle> <body> is always a 1:1
    send (no group syntax; use the /menu slug for groups). Finally, the
    sticky target from the most recent inbound is used as fallback.
    """
    msg = update.effective_message
    if msg.reply_to_message and msg.reply_to_message.text:
        rt = parse_reply_target(msg.reply_to_message.text)
        if rt:
            target = _target_from_reply(rt)
            if target:
                return target, body
    if body.startswith("/send"):
        parts = body.split(maxsplit=2)
        if len(parts) >= 2:
            handle = parts[1]
            rest = parts[2] if len(parts) == 3 else ""
            label = CONTACTS.get(handle.lower(), handle)
            return SendTarget(kind="handle", value=handle, label=label), rest
    sticky = get_sticky_target()
    if sticky:
        return sticky, body
    return None, body


def _target_from_reply(rt: ReplyTarget) -> SendTarget | None:
    """Turn a parsed reply prefix into a concrete SendTarget.

    If the prefix carried a [Group] tag and we've seen that tag before,
    route the reply to the group. Otherwise route to the sender's handle.
    If the tag doesn't resolve (bridge restarted since the original message
    was relayed), fall back to 1:1 with a label hint so the caller can warn.
    """
    if rt.chat_name:
        guid = resolve_chat_tag(rt.chat_name)
        if guid:
            return SendTarget(kind="chat", value=guid, label=rt.chat_name)
        # Unresolved group tag: don't silently DM the sender — that's the
        # exact footgun we're fixing. Return None so the caller surfaces it.
        return None
    label = CONTACTS.get(rt.handle.lower(), rt.handle)
    return SendTarget(kind="handle", value=rt.handle, label=label)


async def _send_via_target(target: SendTarget, body: str) -> SendResult:
    """Dispatch a text send to handle vs chat, returning the SendResult."""
    if target.is_group:
        return await asyncio.to_thread(send_text_to_chat_confirm, target.value, body)
    return await asyncio.to_thread(send_text_confirm, target.value, body)


async def _send_file_via_target(target: SendTarget, path: Path) -> SendResult:
    if target.is_group:
        return await asyncio.to_thread(send_file_to_chat_confirm, target.value, path)
    return await asyncio.to_thread(send_file_confirm, target.value, path)


def _record_target_echo(target: SendTarget, body: str) -> None:
    """Remember what we just sent so the inbound poll doesn't bounce it back.

    For 1:1 sends this is the existing handle-keyed dedup. For group sends,
    the outgoing chat.db row has handle='' and is dropped by _should_relay,
    so no echo tracking is needed — but we still remember the target as
    sticky so a quick followup text finds it.
    """
    if not target.is_group:
        record_bridge_send(target.value, body)
    remember_last_target(target)


async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not authorized(update):
        await reject(update); return
    await update.effective_message.reply_text(
        "iMessage bridge online.\n"
        "Reply to a relayed message, or use /send <handle> <body>.\n"
        "/whoami for IDs, /handles to see relay scope."
    )


async def cmd_whoami(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not authorized(update):
        await reject(update); return
    u = update.effective_user
    c = update.effective_chat
    await update.effective_message.reply_text(
        f"user_id={u.id}\nchat_id={c.id}\nallowed={sorted(ALLOWED_USER_IDS)}"
    )


def _parse_duration(s: str) -> int | None:
    """Parse '1h', '30m', '2d', '120s', or bare seconds into seconds."""
    s = s.strip().lower()
    if not s:
        return None
    units = {"s": 1, "m": 60, "h": 3600, "d": 86400}
    if s[-1] in units:
        try:
            return int(float(s[:-1]) * units[s[-1]])
        except ValueError:
            return None
    try:
        return int(s)
    except ValueError:
        return None


async def cmd_mute(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not authorized(update):
        await reject(update); return
    global _mute_until
    arg = (update.effective_message.text or "").partition(" ")[2].strip() or "1h"
    secs = _parse_duration(arg)
    if not secs or secs <= 0:
        await update.effective_message.reply_text("usage: /mute <duration>  (e.g. 30m, 2h, 1d)")
        return
    _mute_until = time.time() + secs
    until_str = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(_mute_until))
    await update.effective_message.reply_text(f"muted relay until {until_str} ({secs}s)")


async def cmd_unmute(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not authorized(update):
        await reject(update); return
    global _mute_until
    _mute_until = 0.0
    await update.effective_message.reply_text("relay unmuted")


async def cmd_refresh_contacts(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not authorized(update):
        await reject(update); return
    global CONTACTS
    CONTACTS = await asyncio.to_thread(load_contacts)
    await _register_commands(context.application)
    await update.effective_message.reply_text(f"contacts reloaded: {len(CONTACTS)} handles; menu refreshed")


async def cmd_handles(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not authorized(update):
        await reject(update); return
    groups = relay_groups()
    await update.effective_message.reply_text(
        "self: " + (", ".join(sorted(SELF_HANDLES)) or "(none)") +
        "\nwhitelist: " + (", ".join(sorted(wl_all())) or "(none)") +
        f"\ngroups: {len(groups)} (use /whitelist to list)"
    )


def _looks_like_group_guid(s: str) -> bool:
    """AppleScript chat GUIDs look like "iMessage;+;chat123…" or "SMS;+;chat…".

    The distinguishing marker is the `;+;` (or `;-;` for 1:1) segment. We only
    treat the group form as a group here; 1:1 GUIDs shouldn't appear in user
    input for the whitelist.
    """
    s = s.strip()
    return (s.startswith("iMessage;") or s.startswith("SMS;")) and ";+;chat" in s


def _resolve_whitelist_input(s: str) -> tuple[list[str], list[str]]:
    """User typed a handle, a Contacts display name, or a group GUID.

    Returns (handles_to_add, groups_to_add). Names expand to every known
    handle for that contact. Group GUIDs stay as-is. A bare literal that
    doesn't match a name is treated as a single literal handle (unchanged
    from the old single-target behavior)."""
    s = s.strip()
    if not s:
        return [], []
    if _looks_like_group_guid(s):
        return [], [s]
    low = s.lower()
    matches = [h for h, name in CONTACTS.items() if name.lower() == low]
    return (matches if matches else [low]), []


def _resolve_handles_for_input(s: str) -> list[str]:
    """Back-compat shim for /check: groups don't have a capability to report,
    so /check ignores them and resolves handles only."""
    handles, _ = _resolve_whitelist_input(s)
    return handles


def _fmt_capability(
    handle: str,
    services: list[str],
    outcomes: dict[str, dict] | None = None,
) -> str:
    """Honest capability label — reflects current reachability, not config.

    `services` is what's configured in chat.db's handle table. `outcomes` is
    actual per-service send results (see ChatDBReader.outcomes_for). Apple
    leaves iMessage handle rows around after deregistration, so `services`
    alone would say "iMessage works" for contacts who haven't in months —
    `outcomes` corrects that by surfacing err=22 lineage and SMS fallbacks.
    """
    outcomes = outcomes or {}
    im = outcomes.get("iMessage") or {}
    sms = outcomes.get("SMS") or {}
    has_im_cfg = "iMessage" in services
    has_sms_cfg = "SMS" in services
    if not services:
        return "never contacted"

    im_total = im.get("total", 0)
    im_delivered = im.get("delivered", 0)
    im_latest_err = im.get("latest_error", 0)
    sms_total = sms.get("total", 0)
    sms_delivered = sms.get("delivered", 0)
    sms_latest_err = sms.get("latest_error", 0)

    # SMS carriers don't return delivery receipts to Messages.app, so
    # is_delivered=0 is the norm for SMS even when the message landed. Only
    # err=0 is a trustworthy SMS-success signal; we don't show SMS delivered
    # counts because they'd read as "0 delivered" forever.
    if has_im_cfg:
        if im_latest_err == 22:
            if sms_total > 0 and sms_latest_err == 0:
                return f"iMessage deregistered → SMS ✓ ({sms_total} sent 30d)"
            if sms_total > 0:
                return f"iMessage deregistered → SMS err={sms_latest_err}"
            return "iMessage deregistered (SMS untested)"
        if im_total == 0 and "latest_rowid" not in im:
            if has_sms_cfg and sms_total > 0:
                return f"iMessage configured (untested 30d), SMS {sms_total} sent"
            return "iMessage configured (untested 30d)"
        if im_delivered > 0:
            tail = f", SMS {sms_total} sent" if sms_total > 0 else ""
            return f"iMessage ✓ {im_delivered}/{im_total} 30d{tail}"
        return f"iMessage {im_total} sent / 0 delivered 30d, latest err={im_latest_err}"

    if has_sms_cfg:
        if sms_total == 0:
            return "SMS only (untested 30d)"
        if sms_latest_err == 0:
            return f"SMS ✓ {sms_total} sent 30d"
        return f"SMS err={sms_latest_err} ({sms_total} sent 30d)"

    return "+".join(services) + " (unknown)"


def _capability_lines(handles: list[str]) -> list[str]:
    """Format each handle as `• <label> — <capability>` for a TG reply."""
    if CHATDB_READER is None:
        return [f"• {CONTACTS.get(h, h)} ({h})" for h in handles]
    svc = CHATDB_READER.services_for(handles)
    outcomes = CHATDB_READER.outcomes_for(handles)
    out = []
    for h in handles:
        hl = h.lower()
        cap = _fmt_capability(h, svc.get(hl, []), outcomes.get(hl))
        name = CONTACTS.get(hl)
        label = f"{name} ({h})" if name else h
        out.append(f"• {label} — {cap}")
    return out


def _group_lines(guids: list[str]) -> list[str]:
    """One line per group: label, participant count. Pulls the display_name
    from the chat_tag map if we've seen the group since startup; otherwise
    asks chat.db."""
    if not guids:
        return []
    reverse_tag = {g: t for t, g in _chat_guid_by_tag.items()}
    all_groups_info: dict[str, dict] = {}
    if CHATDB_READER is not None:
        try:
            for g in CHATDB_READER.list_groups():
                all_groups_info[g["guid"]] = g
        except Exception:
            log.exception("list_groups failed")
    out = []
    for g in guids:
        info = all_groups_info.get(g, {})
        name = info.get("name") or reverse_tag.get(g) or "(unnamed group)"
        participants = info.get("participants") or []
        p_note = f", {len(participants)} members" if participants else ""
        out.append(f"• [{name}]{p_note}")
    return out


async def cmd_whitelist(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not authorized(update):
        await reject(update); return
    handles = sorted(wl_all())
    groups = sorted(relay_groups())
    if not handles and not groups:
        await update.effective_message.reply_text("whitelist empty")
        return
    lines = []
    if handles:
        lines.append(f"handles ({len(handles)}):")
        lines.extend(_capability_lines(handles))
    if groups:
        if lines:
            lines.append("")
        lines.append(f"groups ({len(groups)}):")
        lines.extend(_group_lines(groups))
    await update.effective_message.reply_text("\n".join(lines))


async def cmd_whitelist_add(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not authorized(update):
        await reject(update); return
    arg = (update.effective_message.text or "").partition(" ")[2].strip()
    if not arg:
        await update.effective_message.reply_text(
            "usage: /whitelist_add <handle or contact name or group GUID>"
        )
        return
    handles, groups = _resolve_whitelist_input(arg)
    added_h = [h for h in handles if wl_add(h)]
    added_g = [g for g in groups if wl_add_group(g)]
    await _register_commands(context.application)
    if not added_h and not added_g:
        await update.effective_message.reply_text("nothing added (already whitelisted or unknown)")
        return
    lines: list[str] = []
    if added_h:
        lines.append(f"added {len(added_h)} handle(s):")
        lines.extend(_capability_lines(added_h))
    if added_g:
        if lines:
            lines.append("")
        lines.append(f"added {len(added_g)} group(s):")
        lines.extend(_group_lines(added_g))
    await update.effective_message.reply_text("\n".join(lines))


async def cmd_check(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Report iMessage/SMS capability for a handle or contact name.

    `/check <handle>` — checks that exact handle.
    `/check <name>`   — expands to every known handle for that contact.
    No arg — lists capability for the whole whitelist.
    """
    if not authorized(update):
        await reject(update); return
    arg = (update.effective_message.text or "").partition(" ")[2].strip()
    if arg:
        handles = _resolve_handles_for_input(arg)
        if not handles:
            await update.effective_message.reply_text("no handles resolved from that input")
            return
    else:
        handles = sorted(wl_all())
        if not handles:
            await update.effective_message.reply_text(
                "whitelist empty — /check <handle or name> to check one"
            )
            return
    await update.effective_message.reply_text("\n".join(_capability_lines(handles)))


async def cmd_whitelist_remove(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not authorized(update):
        await reject(update); return
    arg = (update.effective_message.text or "").partition(" ")[2].strip()
    if not arg:
        await update.effective_message.reply_text(
            "usage: /whitelist_remove <handle or contact name or group GUID>"
        )
        return
    handles, groups = _resolve_whitelist_input(arg)
    removed_h = [h for h in handles if wl_remove(h)]
    removed_g = [g for g in groups if wl_remove_group(g)]
    await _register_commands(context.application)
    parts: list[str] = []
    if removed_h:
        names = sorted({CONTACTS.get(h, h) for h in removed_h})
        parts.append(f"removed {len(removed_h)} handle(s): " + ", ".join(names))
    if removed_g:
        parts.append(f"removed {len(removed_g)} group(s)")
    if parts:
        await update.effective_message.reply_text("\n".join(parts))
    else:
        await update.effective_message.reply_text("nothing removed (not on whitelist)")


def _slug(name: str) -> str:
    import re
    s = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")
    return s[:28] or "contact"


def _relay_commands() -> list[tuple[str, SendTarget]]:
    """Return [(slug, SendTarget)] for every relay-scope person and whitelisted
    group, with the canonical (most-recent) handle picked per display name.
    Handles without a name are skipped — no useful slug to show in the /menu.
    Groups are prefixed `g_` so they don't collide with contact slugs and are
    visually distinguishable.
    """
    from collections import defaultdict
    seen: dict[str, SendTarget] = {}
    # CONTACTS is {handle_lc: name}. Build name -> [handles].
    by_name: dict[str, list[str]] = defaultdict(list)
    scope = relay_handles()
    for h, n in CONTACTS.items():
        if h in scope:
            by_name[n].append(h)
    for name, hs in sorted(by_name.items(), key=lambda x: x[0].lower()):
        slug = _slug(name)
        i = 2
        unique = slug
        while unique in seen:
            unique = f"{slug}_{i}"
            i += 1
        seen[unique] = SendTarget(kind="handle", value=hs[0], label=name)
        if len(seen) >= 80:  # leave room for groups + /start etc.
            break

    # Whitelisted groups. Look up their display name from the chat_tag map
    # populated as messages arrive; if not yet seen, fall back to the GUID
    # tail so the slug is at least unique. Prefix with "g_" to mark groups.
    reverse_tag: dict[str, str] = {g: t for t, g in _chat_guid_by_tag.items()}
    for guid in sorted(relay_groups()):
        tag = reverse_tag.get(guid) or guid.split(";")[-1][-8:]
        slug_base = "g_" + _slug(tag)
        i = 2
        unique = slug_base
        while unique in seen:
            unique = f"{slug_base}_{i}"
            i += 1
        seen[unique] = SendTarget(kind="chat", value=guid, label=tag)
        if len(seen) >= 90:
            break
    return list(seen.items())


async def _register_commands(app: Application) -> None:
    """Publish the full /menu: built-in commands + one per whitelisted person."""
    from telegram import BotCommand
    cmds: list[BotCommand] = [
        BotCommand("start", "help"),
        BotCommand("whoami", "show IDs"),
        BotCommand("handles", "show relay scope"),
        BotCommand("refresh_contacts", "reload Contacts lookup"),
        BotCommand("mute", "silence relay for a duration"),
        BotCommand("unmute", "resume relay"),
        BotCommand("send", "send <handle> <body>"),
        BotCommand("whitelist", "show whitelist"),
        BotCommand("whitelist_add", "add <handle or name>"),
        BotCommand("whitelist_remove", "remove <handle or name>"),
        BotCommand("check", "iMessage/SMS capability for <handle or name>"),
    ]
    for slug, target in _relay_commands():
        arrow = "→ group" if target.is_group else "→"
        cmds.append(BotCommand(slug, f"{arrow} {target.label}"))
    try:
        await app.bot.set_my_commands(cmds[:100])
        log.info("registered %d bot commands", min(100, len(cmds)))
    except Exception:
        log.exception("set_my_commands failed")


async def cmd_slug(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Dynamic command handler: any /<slug> for a known contact or group sets
    it as sticky target and echoes who's selected. User then types body on
    next line."""
    if not authorized(update):
        await reject(update); return
    slug = (update.effective_message.text or "")[1:].split(maxsplit=1)[0].lower()
    body_part = ""
    parts = (update.effective_message.text or "").split(maxsplit=1)
    if len(parts) == 2:
        body_part = parts[1]
    mapping = dict(_relay_commands())
    target = mapping.get(slug)
    if not target:
        return  # fall through to other handlers / ignored
    if body_part.strip():
        body_text = body_part.strip()
        try:
            r = await _send_via_target(target, body_text)
            _record_target_echo(target, body_text)
            mirror("outbound", kind="text",
                   handle=target.value if not target.is_group else "",
                   chat_guid=target.value if target.is_group else None,
                   text=body_text)
            await update.effective_message.reply_text(format_send_reply("sent", target, r))
        except Exception as e:
            log.exception("slug send failed")
            await update.effective_message.reply_text(f"send failed: {type(e).__name__}: {e}")
    else:
        remember_last_target(target)
        kind_hint = "group" if target.is_group else target.value
        await update.effective_message.reply_text(
            f"target set: {target.label} ({kind_hint})\njust type to send."
        )


async def inline_whitelist(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Inline typeahead over Contacts + group chats. Selecting a result
    pre-fills `/whitelist_add <name_or_guid>` into the chat; user sends to
    confirm. Requires inline mode enabled on the bot via BotFather (/setinline).
    """
    q = update.inline_query
    if q is None or q.from_user is None or q.from_user.id not in ALLOWED_USER_IDS:
        if q is not None:
            await q.answer([], cache_time=1, is_personal=True)
        return
    needle = (q.query or "").strip().lower()
    already_handles = wl_all()
    already_groups = relay_groups()
    results: list[InlineQueryResultArticle] = []

    # Contacts: one entry per unique display name, matching the haystack.
    names = sorted({n for n in CONTACTS.values() if n}, key=str.lower)
    if needle:
        names = [n for n in names if needle in n.lower()]
    for i, name in enumerate(names[:25]):
        same_name_handles = {h for h, nm in CONTACTS.items() if nm == name}
        on_list = bool(same_name_handles & already_handles)
        suffix = "  ✓ already on whitelist" if on_list else ""
        results.append(InlineQueryResultArticle(
            id=f"wl-c-{i}",
            title=name + suffix,
            description="Contact — tap to prefill /whitelist_add",
            input_message_content=InputTextMessageContent(f"/whitelist_add {name}"),
        ))

    # Groups: named iMessage/SMS group chats from chat.db, filtered by needle
    # against name or participant handles. Groups have no display name fall
    # back to a synthetic label so they're still selectable.
    if CHATDB_READER is not None:
        try:
            groups = CHATDB_READER.list_groups()
        except Exception:
            log.exception("list_groups failed in inline search")
            groups = []
        filtered = []
        for g in groups:
            hay = " ".join([
                g.get("name") or "",
                g.get("chat_identifier") or "",
                " ".join(g.get("participants") or []),
            ]).lower()
            if not needle or needle in hay:
                filtered.append(g)
        for i, g in enumerate(filtered[:25]):
            name = g.get("name") or ""
            participants = g.get("participants") or []
            if name:
                title = f"[Group] {name}"
            else:
                # Show up to three participants with their Contacts-resolved names.
                sample = [
                    CONTACTS.get((p or "").lower(), p or "") for p in participants[:3]
                ]
                title = f"[Group] (unnamed) {', '.join(sample) or '(empty)'}"
            on_list = g["guid"] in already_groups
            if on_list:
                title += "  ✓ already on whitelist"
            desc = f"{len(participants)} members — tap to prefill /whitelist_add"
            results.append(InlineQueryResultArticle(
                id=f"wl-g-{i}",
                title=title[:100],
                description=desc,
                input_message_content=InputTextMessageContent(
                    f"/whitelist_add {g['guid']}"
                ),
            ))
    await q.answer(results, cache_time=1, is_personal=True)


_UNRESOLVED_GROUP_HINT = (
    "Can't resolve the group chat this reply points to — I only remember group "
    "tags from messages relayed since the bridge last started. Pick the group "
    "from /menu or send a fresh message in the group first."
)


async def cmd_send(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not authorized(update):
        await reject(update); return
    msg = update.effective_message
    target, body = await _resolve_target(update, msg.text or "")
    if not target or not body:
        await msg.reply_text("usage: /send <handle> <body>"); return
    try:
        r = await _send_via_target(target, body)
        _record_target_echo(target, body)
        mirror("outbound", kind="text",
               handle=target.value if not target.is_group else "",
               chat_guid=target.value if target.is_group else None,
               text=body)
        await msg.reply_text(format_send_reply("sent", target, r))
    except Exception as e:
        log.exception("send_text failed")
        await msg.reply_text(f"send failed: {type(e).__name__}: {e}")


async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Reply-to-context text send (no /send prefix)."""
    if not authorized(update):
        await reject(update); return
    msg = update.effective_message
    body = (msg.text or "").strip()
    if not body:
        return
    # If the user replied to a group message whose tag we can't resolve,
    # refuse instead of silently DMing the sender.
    if msg.reply_to_message and msg.reply_to_message.text:
        rt = parse_reply_target(msg.reply_to_message.text)
        if rt and rt.chat_name and not resolve_chat_tag(rt.chat_name):
            await msg.reply_text(_UNRESOLVED_GROUP_HINT)
            return
    target, body = await _resolve_target(update, body)
    if not target:
        await msg.reply_text(
            "No target. Reply to a relayed message, or use /send <handle> <body>."
        )
        return
    try:
        r = await _send_via_target(target, body)
        _record_target_echo(target, body)
        mirror("outbound", kind="text",
               handle=target.value if not target.is_group else "",
               chat_guid=target.value if target.is_group else None,
               text=body)
        await msg.reply_text(format_send_reply("sent", target, r))
    except Exception as e:
        log.exception("send_text failed")
        await msg.reply_text(f"send failed: {type(e).__name__}: {e}")


async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not authorized(update):
        await reject(update); return
    msg = update.effective_message
    caption = (msg.caption or "").strip()
    if msg.reply_to_message and msg.reply_to_message.text:
        rt = parse_reply_target(msg.reply_to_message.text)
        if rt and rt.chat_name and not resolve_chat_tag(rt.chat_name):
            await msg.reply_text(_UNRESOLVED_GROUP_HINT)
            return
    target, body = await _resolve_target(update, caption)
    if not target:
        await msg.reply_text(
            "No target. Reply to a relayed message, or include `/send <handle>` in the caption."
        )
        return

    photo = msg.photo[-1]  # largest
    file = await context.bot.get_file(photo.file_id)
    with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as tmp:
        tmp_path = Path(tmp.name)
    try:
        await file.download_to_drive(custom_path=str(tmp_path))
        r_photo = await _send_file_via_target(target, tmp_path)
        if not target.is_group:
            record_bridge_photo(target.value)
        remember_last_target(target)
        mirror("outbound", kind="photo",
               handle=target.value if not target.is_group else "",
               chat_guid=target.value if target.is_group else None,
               text=body or None)
        r_text: SendResult | None = None
        if body:
            r_text = await _send_via_target(target, body)
            if not target.is_group:
                record_bridge_send(target.value, body)
        # Report the worse of (photo, text) so failures aren't masked by the
        # other succeeding.
        rank = {"delivered": 0, "sent": 1, "pending": 2, "failed": 3}
        worst = max(
            [r for r in (r_photo, r_text) if r is not None],
            key=lambda r: rank.get(r.status, 0),
        )
        await msg.reply_text(format_send_reply("sent photo", target, worst))
    except Exception as e:
        log.exception("photo send failed")
        await msg.reply_text(f"photo send failed: {type(e).__name__}: {e}")
    finally:
        try:
            tmp_path.unlink()
        except FileNotFoundError:
            pass


async def amain() -> None:
    app = Application.builder().token(TELEGRAM_TOKEN).build()
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("whoami", cmd_whoami))
    app.add_handler(CommandHandler("handles", cmd_handles))
    app.add_handler(CommandHandler("refresh_contacts", cmd_refresh_contacts))
    app.add_handler(CommandHandler("mute", cmd_mute))
    app.add_handler(CommandHandler("unmute", cmd_unmute))
    app.add_handler(CommandHandler("send", cmd_send))
    app.add_handler(CommandHandler("whitelist", cmd_whitelist))
    app.add_handler(CommandHandler("whitelist_add", cmd_whitelist_add))
    app.add_handler(CommandHandler("whitelist_remove", cmd_whitelist_remove))
    app.add_handler(CommandHandler("check", cmd_check))
    # Catch-all for dynamically-registered /<slug> contact commands.
    app.add_handler(MessageHandler(filters.COMMAND, cmd_slug))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    app.add_handler(MessageHandler(filters.PHOTO, handle_photo))
    app.add_handler(InlineQueryHandler(inline_whitelist))

    reader = ChatDBReader(STATE_PATH)
    reader.initialize_to_now()
    global CONTACTS, CHATDB_READER
    CHATDB_READER = reader
    CONTACTS = load_contacts()

    log.info("starting; allowed_user_ids=%s relay=%s",
             sorted(ALLOWED_USER_IDS), sorted(relay_handles()))
    async with app:
        await app.start()
        await _register_commands(app)
        await app.updater.start_polling(allowed_updates=["message", "inline_query"])
        try:
            await poll_loop(app, reader)
        finally:
            await app.updater.stop()
            await app.stop()


def main() -> None:
    asyncio.run(amain())


if __name__ == "__main__":
    main()
