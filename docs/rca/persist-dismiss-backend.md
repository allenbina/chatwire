# Issue: persist-dismiss-backend

Symptom: When a user dismisses a failed message in the web UI, the dismissal is lost on page refresh or when viewing from another device.

Reproduction: Dismiss a failed message badge, then refresh the page — the dismissed message reappears.

Hypothesis: Dismissals are stored only in browser memory (frontend state) with no server-side persistence.

Root cause: There is no server-side storage or API for message dismissals. The frontend dismiss action only updates local component state, which is ephemeral.

Why the obvious fix is wrong: Adding localStorage persistence would only fix it for a single browser — not across devices or after cache clears. The fix must be server-side.

Proposed fix: Create a dismissed.py SQLite module (following read_state.py pattern) and add POST /dismiss + GET /dismissed API endpoints in api_ui.py. Filter dismissed messages from the existing GET /messages response.
