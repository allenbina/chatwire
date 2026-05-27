# Issue: add-outbound-logging
Symptom: File sends and other outbound actions (tapback, edit, unsend) produce no structured log entries in chatwire.jsonl, making them invisible in the Log Viewer.
Reproduction: Send a file via the web UI, then check the Log Viewer — no entry appears. Same for tapback, edit, and unsend actions.
Hypothesis: The upload endpoint and other action endpoints were implemented without _ls.info()/_ls.error() calls.
Root cause: The /upload, /tapback, /edit, and /unsend endpoints in web/api_ui.py lack _ls.info() and _ls.error() calls. The /send endpoint logs successes but not failures. Text send also leaks handle/guid into log messages.
Why the obvious fix is wrong: Simply adding _ls.info() everywhere would miss failure cases and could leak PII (handles, file paths) into structured logs. Each endpoint needs both success and failure logging with PII-safe messages.
Proposed fix: Add _ls.info() for success and _ls.error() for failure to all 5 outbound endpoints. For /send, split on result.hint to log errors separately and remove handle/guid from messages. For /upload, log MIME type and size but never filename or path.
