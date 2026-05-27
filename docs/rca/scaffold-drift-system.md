# Issue: scaffold-drift-system

Symptom: Pipeline drift detection gates (adr_lint, doc_drift, RCA check) fail because required artifacts do not exist in the repository.

Reproduction: Run any pipeline drift tool — adr_lint finds no ADRs in docs/decisions/, doc_drift has no ARCHITECTURE.md reference, and the RCA gate blocks code work because docs/rca/ does not exist.

Hypothesis: The repository predates the pipeline drift detection tooling and was never scaffolded with the required artifact directories and configuration files.

Root cause: The drift detection system was added to the pipeline after the chatwire repository was established. The required artifacts (ADR directory, RCA directory, .driftcheck.yml) were never created because they did not exist as requirements at the time of initial development.

Why the obvious fix is wrong: Simply creating empty placeholder files would satisfy the file-existence checks but would not provide meaningful content for the tools to validate against. The ADRs need real architectural decisions, ARCHITECTURE.md needs an accurate module map, and .driftcheck.yml needs correct thresholds.

Proposed fix: Scaffold all required drift detection artifacts with accurate content derived from the actual codebase: ARCHITECTURE.md (already exists), 5 ADRs documenting key design decisions, docs/rca/ directory, and .driftcheck.yml with appropriate thresholds and allow-lists.
