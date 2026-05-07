#!/usr/bin/env bash
# chatwire-loop.sh — chained headless claude sessions for chatwire dev.
#
# Reads HANDOFF.md §6 as the seed prompt, runs `claude -p`, then checks
# whether HANDOFF.md was rewritten with a new §6. If so, commits and
# loops with the fresh prompt. Stops when §6 is unchanged, the iteration
# cap is reached, or claude exits non-zero.
#
# Modeled on overnight-claude.sh but adds session chaining.
#
# Usage:
#   scripts/chatwire-loop.sh                         # defaults
#   scripts/chatwire-loop.sh --max-iterations 5      # cap at 5 sessions
#   scripts/chatwire-loop.sh --model opus             # model override
#   scripts/chatwire-loop.sh --budget-usd 20          # per-session cap
#   scripts/chatwire-loop.sh --dry-run                # show prompt, don't fire

set -euo pipefail

# --- PATH bootstrap (cron's PATH is bare) ---
export PATH="$HOME/.local/bin:$HOME/.npm-global/bin:$HOME/bin:$PATH"

# --- Force subscription auth: never API key ---
if [[ -n "${ANTHROPIC_API_KEY:-}" ]]; then
    _ANTHROPIC_API_KEY_WAS_SET=1
    unset ANTHROPIC_API_KEY
fi
unset ANTHROPIC_AUTH_TOKEN ANTHROPIC_BEDROCK_BASE_URL ANTHROPIC_VERTEX_PROJECT_ID 2>/dev/null || true

# --- Resolve paths ---
SCRIPT_DIR="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
REPO_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
HANDOFF="$REPO_DIR/docs/HANDOFF.md"
LOGS_DIR="${CHATWIRE_LOGS_DIR:-$HOME/.local/state/chatwire-loop/logs}"
mkdir -p "$LOGS_DIR"

# --- Defaults ---
MODEL="sonnet"
FALLBACK_MODEL="claude-opus-4-7"
BUDGET_USD=""
MAX_ITERATIONS=10
NTFY_TOPIC="p9SKpYzY70LlyK1N"
DRY_RUN=0

# --- Args ---
while [[ $# -gt 0 ]]; do
    case "$1" in
        --model)           MODEL="$2"; shift 2 ;;
        --fallback-model)  FALLBACK_MODEL="$2"; shift 2 ;;
        --budget-usd)      BUDGET_USD="$2"; shift 2 ;;
        --max-iterations)  MAX_ITERATIONS="$2"; shift 2 ;;
        --ntfy-topic)      NTFY_TOPIC="$2"; shift 2 ;;
        --dry-run)         DRY_RUN=1; shift ;;
        -h|--help)
            sed -n '2,6p' "$0"
            echo
            echo "Usage: $0 [--model NAME] [--budget-usd N] [--max-iterations N] [--ntfy-topic TOPIC] [--dry-run]"
            exit 0
            ;;
        *) echo "Unknown arg: $1" >&2; exit 2 ;;
    esac
done

# --- Ntfy helper ---
ntfy_send() {
    local title="$1" priority="${2:-default}" body="${3:-}"
    [[ "${#body}" -gt 4000 ]] && body="${body:0:4000}"$'\n...(truncated)'
    curl -fsS -X POST \
        -H "Title: $title" \
        -H "Priority: $priority" \
        -H "Tags: robot_face" \
        --data-binary "$body" \
        "https://ntfy.sh/$NTFY_TOPIC" >/dev/null 2>&1 || true
}

# --- Failure trap ---
NTFY_SENT=0
_failure_ntfy() {
    local rc=$?
    [[ $NTFY_SENT -eq 1 ]] && return
    [[ $rc -eq 0 ]] && return
    local body="chatwire-loop wrapper exited rc=$rc"
    if [[ -n "${LOG:-}" && -f "${LOG:-}" ]]; then
        body="$(tail -30 "$LOG" 2>/dev/null)"
    fi
    ntfy_send "chatwire-loop FAILED (exit $rc)" "high" "$body"
}
trap _failure_ntfy EXIT

# --- Sanity ---
[[ -f "$HANDOFF" ]] || { echo "HANDOFF.md not found at $HANDOFF" >&2; exit 2; }

# --- Extract §6 prompt from HANDOFF.md ---
# §6 is a fenced code block after "## 6." heading. Extract content between ``` fences.
extract_section6() {
    sed -n '/^## 6\./,$ p' "$HANDOFF" \
        | sed -n '/^```$/,/^```$/ { /^```$/d; p; }'
}

# --- Permission scoping ---
# Generous for chatwire dev work but still bounded. The agent needs git push
# to main, ssh to mbair for deployment, gh for monitoring workflow status.
ALLOWED_TOOLS="Read,Edit,Write,Glob,Grep,Agent,WebFetch,WebSearch,Bash(git *),Bash(gh *),Bash(ssh *),Bash(scp *),Bash(rsync *),Bash(python*),Bash(pip*),Bash(pytest*),Bash(curl *),Bash(cat *),Bash(head *),Bash(tail *),Bash(ls *),Bash(mkdir *),Bash(cp *),Bash(diff *),Bash(wc *),Bash(which *),Bash(sleep *),Bash(date *),Bash(md5sum *),Bash(sha256sum *)"

DISALLOWED_TOOLS="Bash(rm -rf /*),Bash(sudo*),Bash(kubectl*),Bash(helm*),Bash(docker*),Bash(ansible*)"

# --- Preamble injected before §6 prompt ---
PREAMBLE='You are running in HEADLESS CHAINED MODE on plinux (mediafront). No human is present — Allen is reachable via ntfy topic '"$NTFY_TOPIC"' for urgent questions only.

Working directory: '"$REPO_DIR"'

Protocol:
1. Read docs/HANDOFF.md in full. It is your state file.
2. Pick ONE concrete unit of work from §3 or §4. Small wins preferred — a theme port, a config flag, a cleanup — anything that ships in one session.
3. Do the work: edit, test (if possible), commit, push to origin main.
4. If the work includes a version bump + ship cycle: bump _version.py, commit, tag vX.Y.Z, push tag (triggers PyPI via GH Actions), wait ~2min for PyPI CDN, then ssh mbair to upgrade + restart launchd agents, bump brew tap formula.
5. When done: rewrite HANDOFF.md to reflect the new state. Update §1 (state), §2 (what shipped), §3 (follow-ups), and §6 (verbatim prompt for the NEXT session). Commit and push the updated HANDOFF.md.
6. If you hit a blocker you cannot resolve, send a message to ntfy: curl -d "BLOCKED: <reason>" https://ntfy.sh/'"$NTFY_TOPIC"'

Deployment (mbair):
- SSH to mbair works from this host: `ssh mbair '<cmd>'`
- mbair PATH is bare over SSH. Use full paths:
    brew:      /usr/local/bin/brew
    pip:       ~/.local/pipx/venvs/chatwire/bin/python -m pip
    launchctl: /bin/launchctl
    curl:      /usr/bin/curl
- Upgrade chatwire on mbair:
    ssh mbair '"'"'~/.local/pipx/venvs/chatwire/bin/python -m pip install --no-cache-dir --index-url https://pypi.org/simple/ "chatwire==X.Y.Z"'"'"'
- Inject a plugin (e.g. chatwire-telegram):
    ssh mbair '"'"'~/.local/pipx/venvs/chatwire/bin/python -m pip install --no-cache-dir chatwire-telegram'"'"'
- Restart services:
    ssh mbair '"'"'/bin/launchctl kickstart -k gui/501/dev.chatwire.bridge && /bin/launchctl kickstart -k gui/501/dev.chatwire.web && /bin/launchctl kickstart -k gui/501/dev.chatwire.keepawake'"'"'
- Health check:
    ssh mbair '"'"'/usr/bin/curl -sf localhost:8080/healthz'"'"'
- Brew tap update: clone/pull github.com/allenbina/homebrew-tap on plinux, edit the formula, commit, push.
- Visual QA (screenshots) requires mbair GUI tools not available headless — skip and note in HANDOFF.md.

Hard rules:
- Never force-push. Never push to branches other than main.
- Never delete user files or directories outside the repo.
- Commit early, commit often. Each commit should be atomic and well-described.
- Do not attempt interactive commands (no vim, no less, no read from stdin).

Here is the opening prompt from the previous session:'

# === Main loop ===
STAMP="$(date +%Y-%m-%d-%H%M%S)"
LOG="$LOGS_DIR/$STAMP.log"

{
    echo "=== chatwire-loop fire ==="
    echo "Host:       $(hostname)"
    echo "Model:      $MODEL (fallback $FALLBACK_MODEL)"
    if [[ -n "$BUDGET_USD" ]]; then echo "Budget:     \$$BUDGET_USD/session"
    else                            echo "Budget:     none (subscription rate-limit)"
    fi
    echo "Max iter:   $MAX_ITERATIONS"
    echo "Auth:       subscription (ANTHROPIC_API_KEY unset)"
    if [[ -n "${_ANTHROPIC_API_KEY_WAS_SET:-}" ]]; then
        echo "            NOTE: ANTHROPIC_API_KEY was set in env; unset for this run"
    fi
    echo "Started:    $(date -Iseconds)"
    echo
} | tee "$LOG"

iteration=0
while [[ $iteration -lt $MAX_ITERATIONS ]]; do
    iteration=$((iteration + 1))
    echo "--- Session $iteration / $MAX_ITERATIONS ---" | tee -a "$LOG"

    # Extract current §6
    prompt_body="$(extract_section6)"
    if [[ -z "$prompt_body" ]]; then
        echo "§6 is empty — nothing to seed. Stopping." | tee -a "$LOG"
        ntfy_send "chatwire-loop stopped (§6 empty after $iteration sessions)" "default" "HANDOFF.md §6 was empty. Loop halted."
        NTFY_SENT=1
        break
    fi

    # Record §6 hash to detect changes after session
    section6_hash_before="$(echo "$prompt_body" | md5sum | cut -d' ' -f1)"

    # Compose full prompt
    full_prompt="$PREAMBLE

$prompt_body"

    if [[ $DRY_RUN -eq 1 ]]; then
        echo "=== DRY RUN — would send this prompt ===" | tee -a "$LOG"
        echo "$full_prompt" | tee -a "$LOG"
        echo "=== END DRY RUN ===" | tee -a "$LOG"
        exit 0
    fi

    echo "Firing claude -p ($(date -Iseconds))..." | tee -a "$LOG"

    # Fire
    session_exit=0
    budget_args=()
    if [[ -n "$BUDGET_USD" ]]; then
        budget_args=(--max-budget-usd "$BUDGET_USD")
    fi

    claude -p "$full_prompt" \
        --model "$MODEL" \
        --fallback-model "$FALLBACK_MODEL" \
        "${budget_args[@]}" \
        --permission-mode acceptEdits \
        --output-format text \
        --allowedTools "$ALLOWED_TOOLS" \
        --disallowedTools "$DISALLOWED_TOOLS" \
        >> "$LOG" 2>&1 || session_exit=$?

    echo "Session $iteration ended (exit=$session_exit, $(date -Iseconds))" | tee -a "$LOG"

    if [[ $session_exit -ne 0 ]]; then
        echo "Non-zero exit. Stopping loop." | tee -a "$LOG"
        ntfy_send "chatwire-loop session $iteration FAILED (exit $session_exit)" "high" "$(tail -30 "$LOG")"
        NTFY_SENT=1
        break
    fi

    # Safety net: commit any uncommitted HANDOFF.md changes the agent missed
    if git -C "$REPO_DIR" diff --quiet -- docs/HANDOFF.md 2>/dev/null; then
        : # clean
    else
        echo "HANDOFF.md has uncommitted changes — committing as safety net" | tee -a "$LOG"
        git -C "$REPO_DIR" add docs/HANDOFF.md
        git -C "$REPO_DIR" commit -m "chore: auto-commit HANDOFF.md after session $iteration"
    fi

    # Check if §6 changed
    new_prompt_body="$(extract_section6)"
    section6_hash_after="$(echo "$new_prompt_body" | md5sum | cut -d' ' -f1)"

    if [[ "$section6_hash_before" == "$section6_hash_after" ]]; then
        echo "§6 unchanged after session $iteration — work may be complete. Stopping." | tee -a "$LOG"
        ntfy_send "chatwire-loop done ($iteration sessions, §6 stable)" "low" "HANDOFF.md §6 unchanged after last session. Loop complete."
        NTFY_SENT=1
        break
    fi

    echo "§6 updated — will chain to session $((iteration + 1))" | tee -a "$LOG"
    ntfy_send "chatwire-loop session $iteration complete" "low" "$(head -5 <<< "$new_prompt_body")"
    NTFY_SENT=0  # reset so failure trap works for next iteration
done

# Iteration cap reached
if [[ $iteration -ge $MAX_ITERATIONS && $NTFY_SENT -eq 0 ]]; then
    echo "Iteration cap ($MAX_ITERATIONS) reached. Stopping." | tee -a "$LOG"
    ntfy_send "chatwire-loop stopped (iteration cap $MAX_ITERATIONS)" "default" "Reached max iterations. Manual review recommended."
    NTFY_SENT=1
fi

echo "=== chatwire-loop finished at $(date -Iseconds) ===" | tee -a "$LOG"
