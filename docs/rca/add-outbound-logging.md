# Issue: add-outbound-logging

Symptom: File sends from the web UI produce no structured log entry in chatwire.jsonl. The Log Viewer shows nothing for outgoing image sends, even failed ones. Additionally, tapback, edit, and unsend actions are also unlogged.

Reproduction: Send a file via POST /api/ui/upload and check the Log Viewer (chatwire.jsonl). No entry appears. Similarly, send a tapback, edit, or unsend -- no log entries.

Hypothesis: The upload endpoint and tapback/edit/unsend endpoints were implemented without adding _ls.info() / _ls.error() calls that other endpoints (like /send) already have.

Root cause: The /upload endpoint has no _ls.info() or _ls.error() calls at all. The /tapback, /edit, and /unsend endpoints similarly lack structured logging. The /send endpoint logs success but not failures (HTTPException is raised before the log call). This is a missing-feature gap, not a bug in existing logic.

Why the obvious fix is wrong: Adding logging naively could leak PII (filenames, file paths, phone numbers, message text). The fix must follow the existing PII-safe conventions: log action type, outcome, MIME type and size for files -- never filenames, paths, or message content.

Proposed fix: Add _ls.info() and _ls.error() calls to all five outbound endpoints (/send, /upload, /tapback, /edit, /unsend) following the established PII-safe logging pattern. For /upload, log MIME type and size but not filename or path. For /send, add failure logging. For tapback/edit/unsend, log the action and whether it succeeded or failed.
