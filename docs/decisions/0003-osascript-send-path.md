# ADR 0003: osascript-Only Send Path (macOS Only)

## Status

Accepted

## Date

2025-05-15

## Context

There are two ways to send an iMessage programmatically on macOS:

1. Write directly to chat.db via SQLite INSERT. Fast, but Apple does not document the schema, and direct writes can corrupt the database or cause Messages.app to desync.
2. osascript (AppleScript) to tell Messages.app to send a message. This goes through the official Messages.app code path, ensuring delivery receipts, iMessage/SMS fallback, and sync with iCloud.

Chatwire needs to send messages reliably without risking the user Messages database.

## Decision

All outbound messages go through osascript targeting Messages.app. The chat_send.py module wraps AppleScript execution with retry logic, timeout handling, and confirmation polling. The bridge never writes to chat.db; it is read-only.

For Docker deployments where Messages.app is not local, sends are forwarded over SSH to a Mac running Messages.app (CHATWIRE_OSASCRIPT_SSH=user@host).

## Consequences

- Positive: Zero risk of chat.db corruption. Apple own code handles delivery, fallback, and sync.
- Positive: Delivery receipts and read receipts work correctly because Messages.app manages the conversation state.
- Negative: Chatwire is macOS-only for sending. There is no cross-platform send path.
- Negative: osascript is slow (200-500ms per send) compared to a direct DB write.
- Negative: Requires Full Disk Access and Accessibility TCC permissions for the bridge process.
