# Documentation ↔ Code Reconciliation

## Goal

Bring docs and code into alignment. Understand what's real, what's aspirational, and what fell off. Establish a standard so they don't drift again.

## Phase 1 — Audit (no changes)

Walk the codebase and the docs site. For every claim in docs, verify it exists in code. For every public interface in code, verify it's documented.

### 1a. Plugin audit
For each plugin listed in docs/plugins/:
- Does the package exist? Where? (monorepo, separate repo, built-in)
- Is it published to PyPI?
- Does the code match what the docs describe?
- Is it a real plugin or a frontend feature mislabeled as a plugin?

For each plugin in the codebase NOT in docs:
- Should it be documented?
- Is it a skeleton/template/test fixture?

### 1b. API audit
For each endpoint documented in docs/dev/api-reference.md:
- Does it exist in web/api_ui.py, web/api_v1.py, web/main.py?
- Do the request/response shapes match?
- Are there undocumented endpoints?

### 1c. CLI audit
For each command documented (install-agents, setup, doctor, logs, status, migrate, mcp):
- Does it exist in chatwire_cli.py?
- Do the flags/args match?
- Are there undocumented commands?

### 1d. Settings/config audit
For each setting described in the user guide:
- Does it exist in config.py / config.json schema?
- Does the UI match what docs describe?

### 1e. Feature audit
For each feature described in the user guide pages:
- Does it exist in code?
- Is the description accurate?
- Anything shipped but not documented?

### 1f. Architecture audit
For docs/dev/architecture.md:
- Does the repo layout match?
- Are the described patterns still accurate?
- Any major components missing from the description?

### Output
A single markdown report: `docs/AUDIT-docs-vs-code.md` with tables for each section. Columns: item, docs claim, code reality, status (match / outdated / missing-from-docs / missing-from-code / wrong).

No changes to any files. Just the report.

## Phase 2 — Reconcile (decisions, then changes)

Read the Phase 1 report. For each discrepancy, decide:
- **Docs wrong, code right:** Fix docs.
- **Code wrong, docs right:** Flag for a code fix (don't fix code in a docs loop).
- **Feature never built:** Remove from docs, or mark as "planned."
- **Feature built but not documented:** Write the docs.
- **Plugin crosses the automation line:** Gut the code, update docs (per HA decision).

Write changes in batches. Commit after each batch. Run mkdocs build --strict after every commit to catch broken links.

## Phase 3 — Establish the standard

### Docstring format
All public classes and functions get docstrings. Format:

```python
class MQTTIntegration:
    """Publish inbound messages to an MQTT broker.

    Connects to the configured broker on start() and publishes a JSON
    payload for each inbound message to the configured topic prefix.

    Settings:
        broker_url: MQTT broker URL (mqtt://host:port)
        topic_prefix: Topic prefix (default: chatwire/messages)
        qos: QoS level 0-2 (default: 1)
    """
```

### mkdocstrings
Add mkdocstrings plugin to the docs site. Plugin SDK reference pages auto-generate from code docstrings. Hand-written narrative docs (install guides, user guide) stay manual.

### Going forward
When new code ships, it ships with docstrings. The docs site rebuilds automatically. Narrative docs (guides, tutorials) are updated manually when features change — but the API reference stays in sync because it comes from code.

## Rules for this loop

- Phase 1 produces a report only. No file changes except the report itself.
- Phase 2 changes docs files only. No code changes.
- Phase 3 adds mkdocstrings config and docstring format to contributing guide.
- Commit after each meaningful batch.
- Run mkdocs build --strict after every docs change.
- If a decision is unclear (e.g. should feature X stay or go), note it in the report and move on — don't decide unilaterally.
