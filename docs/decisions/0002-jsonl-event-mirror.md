# ADR 0002: JSONL Event Mirror for SSE Streaming

## Status

Accepted

## Date

2025-05-15

## Context

The web frontend needs real-time updates when new iMessages arrive. Common approaches include WebSocket (socket.io), server-sent events (SSE) with in-memory queues, or file-based event streaming.

Chatwire already writes structured event data to JSONL files for logging and deduplication (echo_log.jsonl). The bridge process and the web server run as separate launchd agents, so they do not share memory.

## Decision

Use a JSONL file (mirror.jsonl) as the event bus between bridge and web frontend. The bridge appends one JSON object per line for each inbound/outbound event. The web server tails the file and pushes new lines to the browser via SSE (EventSource API).

## Consequences

- Positive: No inter-process communication needed. File append is the only coordination primitive. Bridge and web server can restart independently.
- Positive: Events are durable on disk. The frontend can request a replay window on reconnect by seeking to a byte offset.
- Positive: JSONL is trivially debuggable (tail -f mirror.jsonl | jq).
- Negative: File I/O adds a small latency compared to in-memory pub/sub (typically under 50ms, acceptable for chat).
- Negative: The mirror file grows unbounded and needs periodic rotation or truncation (handled by a configurable max-size).
