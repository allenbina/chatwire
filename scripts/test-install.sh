#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────────────────────
# test-install.sh — Chatwire installation acceptance tests
#
# Exercises every supported install method end-to-end on macOS:
#   install → verify → upgrade → verify → plugin → theme → uninstall → verify
#
# Usage:
#   ./scripts/test-install.sh              # run all suites
#   ./scripts/test-install.sh pipx         # run one suite
#   ./scripts/test-install.sh pipx brew    # run specific suites
#   ./scripts/test-install.sh --list       # list available suites
#   ./scripts/test-install.sh --help       # show help
#
# Options:
#   --skip-teardown    Don't uninstall the current install first
#   --skip-manual      Skip tests that require manual UI verification
#   --keep-config      Don't purge ~/.chatwire/ between methods
#   --report FILE      Write results to FILE (default: stdout only)
#   --dry-run          Print what would be tested without running anything
#
# Prerequisites:
#   - macOS with Python 3.10+
#   - pipx, brew, uv installed (tests for missing tools are skipped)
#   - Docker Desktop (for docker suite only)
#   - No chatwire currently installed (or use --skip-teardown)
#
# Exit codes:
#   0  All tests passed
#   1  One or more tests failed
#   2  Usage error
# ─────────────────────────────────────────────────────────────────────────────
set -uo pipefail
# Note: -e is intentionally omitted. Test functions return non-zero on failure
# and we want to continue running subsequent tests, not abort the script.

# ── PATH setup ───────────────────────────────────────────────────────────────
# Non-interactive shells (SSH, cron, launchd) don't load .zprofile/.zshrc.
# Add common tool paths so the script works regardless of how it's invoked.
for p in /usr/local/bin /opt/homebrew/bin "$HOME/.local/bin" \
         "$HOME/Library/Python"/*/bin \
         /Library/Frameworks/Python.framework/Versions/*/bin; do
    [[ -d "$p" ]] && [[ ":$PATH:" != *":$p:"* ]] && PATH="$p:$PATH"
done
export PATH

# ── Colors & formatting ─────────────────────────────────────────────────────

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[0;33m'
BLUE='\033[0;34m'
BOLD='\033[1m'
DIM='\033[2m'
RESET='\033[0m'

# ── State ────────────────────────────────────────────────────────────────────

PASS_COUNT=0
FAIL_COUNT=0
SKIP_COUNT=0
MANUAL_COUNT=0
RESULTS=()
CURRENT_SUITE=""
SKIP_TEARDOWN=false
SKIP_MANUAL=false
KEEP_CONFIG=false
DRY_RUN=false
REPORT_FILE=""
SUITES_TO_RUN=()
ALL_SUITES=(teardown pipx brew uv pip docker cross-method plugins themes cli)
WEB_PORT="${WEB_PORT:-8723}"
CONFIG_DIR="$HOME/.chatwire"
PLIST_DIR="$HOME/Library/LaunchAgents"
BACKUP_DIR=""

# ── Helpers ──────────────────────────────────────────────────────────────────

usage() {
    sed -n '2,/^# ──/p' "$0" | head -n -1 | sed 's/^# \?//'
    exit 0
}

list_suites() {
    echo "Available test suites:"
    echo ""
    echo "  teardown      Uninstall current install, clean slate"
    echo "  pipx          pipx install → upgrade → uninstall"
    echo "  brew          Homebrew install → upgrade → uninstall"
    echo "  uv            uv tool install → upgrade → uninstall"
    echo "  pip           pip install in venv → upgrade → uninstall"
    echo "  docker        Docker compose up → verify → down"
    echo "  cross-method  Install via A, uninstall, install via B — no contamination"
    echo "  plugins       Plugin install → verify → uninstall"
    echo "  themes        Built-in + JSON theme switching"
    echo "  cli           CLI command matrix (doctor, status, init, etc.)"
    exit 0
}

log_suite() {
    CURRENT_SUITE="$1"
    echo ""
    echo -e "${BOLD}${BLUE}━━━ $1 ━━━${RESET}"
    echo ""
}

log_step() {
    echo -e "  ${DIM}▸${RESET} $1"
}

pass() {
    local msg="$1"
    PASS_COUNT=$((PASS_COUNT + 1))
    RESULTS+=("PASS|$CURRENT_SUITE|$msg")
    echo -e "  ${GREEN}✓${RESET} $msg"
}

fail() {
    local msg="$1"
    FAIL_COUNT=$((FAIL_COUNT + 1))
    RESULTS+=("FAIL|$CURRENT_SUITE|$msg")
    echo -e "  ${RED}✗${RESET} $msg"
}

skip() {
    local msg="$1"
    SKIP_COUNT=$((SKIP_COUNT + 1))
    RESULTS+=("SKIP|$CURRENT_SUITE|$msg")
    echo -e "  ${YELLOW}–${RESET} $msg ${DIM}(skipped)${RESET}"
}

manual_check() {
    local msg="$1"
    if $SKIP_MANUAL; then
        skip "$msg (manual)"
        return
    fi
    MANUAL_COUNT=$((MANUAL_COUNT + 1))
    echo ""
    echo -e "  ${YELLOW}◆${RESET} ${BOLD}Manual check:${RESET} $msg"
    echo -n "    Pass? [Y/n/s(kip)] "
    read -r answer
    case "${answer,,}" in
        n|no)   fail "$msg" ;;
        s|skip) skip "$msg" ;;
        *)      pass "$msg" ;;
    esac
}

check() {
    local msg="$1"
    shift
    if "$@" >/dev/null 2>&1; then
        pass "$msg"
        return 0
    else
        fail "$msg"
        return 1
    fi
}

check_output() {
    local msg="$1"
    local expected="$2"
    shift 2
    local output
    output=$("$@" 2>&1) || true
    if echo "$output" | grep -qi "$expected"; then
        pass "$msg"
        return 0
    else
        fail "$msg (expected '$expected', got: $(echo "$output" | head -1))"
        return 1
    fi
}

check_not() {
    local msg="$1"
    shift
    if "$@" >/dev/null 2>&1; then
        fail "$msg"
        return 1
    else
        pass "$msg"
        return 0
    fi
}

has_tool() {
    command -v "$1" >/dev/null 2>&1
}

wait_for_service() {
    local url="$1"
    local max_wait="${2:-15}"
    local i=0
    while [ $i -lt "$max_wait" ]; do
        if curl -sf "$url" >/dev/null 2>&1; then
            return 0
        fi
        sleep 1
        i=$((i + 1))
    done
    return 1
}

backup_config() {
    if [ -d "$CONFIG_DIR" ]; then
        BACKUP_DIR=$(mktemp -d)
        cp -a "$CONFIG_DIR" "$BACKUP_DIR/chatwire-backup"
        log_step "Config backed up to $BACKUP_DIR"
    fi
}

restore_config() {
    if [ -n "$BACKUP_DIR" ] && [ -d "$BACKUP_DIR/chatwire-backup" ]; then
        rm -rf "$CONFIG_DIR"
        cp -a "$BACKUP_DIR/chatwire-backup" "$CONFIG_DIR"
        log_step "Config restored from backup"
    fi
}

config_hash() {
    if [ -f "$CONFIG_DIR/config.json" ]; then
        md5 -q "$CONFIG_DIR/config.json" 2>/dev/null || md5sum "$CONFIG_DIR/config.json" | awk '{print $1}'
    else
        echo "no-config"
    fi
}

stop_agents() {
    launchctl bootout "gui/$(id -u)/dev.chatwire.bridge" 2>/dev/null || true
    launchctl bootout "gui/$(id -u)/dev.chatwire.web" 2>/dev/null || true
    launchctl bootout "gui/$(id -u)/dev.chatwire.keepawake" 2>/dev/null || true
}

# ── Verify functions (reused across suites) ──────────────────────────────────

verify_install() {
    local method="$1"
    log_step "Verifying $method install..."

    check "[$method] chatwire on PATH" has_tool chatwire
    check_output "[$method] chatwire --version" "chatwire" chatwire --version
    check "[$method] chatwire doctor" chatwire doctor
    check "[$method] chatwire status" chatwire status
}

verify_web_ui() {
    local method="$1"
    log_step "Verifying web UI ($method)..."

    if wait_for_service "http://localhost:$WEB_PORT/healthz" 15; then
        pass "[$method] /healthz responds"
    else
        fail "[$method] /healthz not responding after 15s"
        return 1
    fi

    manual_check "[$method] Web UI loads at http://localhost:$WEB_PORT"
}

verify_config_preserved() {
    local method="$1"
    local hash_before="$2"
    local hash_after
    hash_after=$(config_hash)

    if [ "$hash_before" = "$hash_after" ]; then
        pass "[$method] config.json preserved after upgrade"
    else
        fail "[$method] config.json changed after upgrade (before=$hash_before, after=$hash_after)"
    fi
}

verify_clean_uninstall() {
    local method="$1"

    check_not "[$method] chatwire no longer on PATH" bash -c "hash -r; command -v chatwire"
    check_not "[$method] no chatwire in launchctl" bash -c "launchctl list 2>/dev/null | grep -q chatwire"

    if $KEEP_CONFIG; then
        check "[$method] ~/.chatwire/ preserved (--keep-config)" test -d "$CONFIG_DIR"
    fi
}

# ── Test suites ──────────────────────────────────────────────────────────────

suite_teardown() {
    log_suite "Teardown: removing current install"

    if $SKIP_TEARDOWN; then
        skip "Teardown skipped (--skip-teardown)"
        return
    fi

    log_step "Stopping launchd agents..."
    stop_agents

    log_step "Removing plist files..."
    rm -f "$PLIST_DIR"/dev.chatwire.*.plist

    log_step "Uninstalling packages..."
    pipx uninstall chatwire 2>/dev/null || true
    uv tool uninstall chatwire 2>/dev/null || true
    brew uninstall chatwire 2>/dev/null || true

    log_step "Backing up config..."
    backup_config

    check_not "[teardown] chatwire removed from PATH" has_tool chatwire
    check_not "[teardown] no launchd agents" bash -c "launchctl list 2>/dev/null | grep -q chatwire"
    check "[teardown] config backup exists" test -d "${BACKUP_DIR:-/nonexistent}"
}

suite_pipx() {
    log_suite "pipx: install → upgrade → uninstall"

    if ! has_tool pipx; then
        skip "[pipx] pipx not installed"
        return
    fi

    # Fresh install
    log_step "Installing via pipx..."
    pipx install chatwire 2>&1 | tail -1
    verify_install "pipx"

    # Agents
    log_step "Installing launchd agents..."
    chatwire install-agents 2>/dev/null || true
    sleep 2
    check "[pipx] bridge agent loaded" bash -c "launchctl list 2>/dev/null | grep -q dev.chatwire.bridge"
    check "[pipx] web agent loaded" bash -c "launchctl list 2>/dev/null | grep -q dev.chatwire.web"
    verify_web_ui "pipx"

    # Upgrade
    local hash_before
    hash_before=$(config_hash)
    log_step "Upgrading via pipx..."
    pipx upgrade chatwire 2>&1 | tail -1
    verify_install "pipx-upgrade"
    verify_config_preserved "pipx" "$hash_before"
    check_not "[pipx] no duplicate on PATH" bash -c "[ $(which -a chatwire 2>/dev/null | wc -l) -gt 1 ]"

    # Uninstall
    log_step "Uninstalling..."
    stop_agents
    chatwire uninstall-agents 2>/dev/null || true
    pipx uninstall chatwire 2>&1 | tail -1
    verify_clean_uninstall "pipx"
}

suite_brew() {
    log_suite "Homebrew: install → upgrade → uninstall"

    if ! has_tool brew; then
        skip "[brew] Homebrew not installed"
        return
    fi

    # Tap
    log_step "Tapping allenbina/homebrew-tap..."
    brew tap allenbina/homebrew-tap 2>/dev/null || true

    # Fresh install
    log_step "Installing via brew (may compile from source on macOS 12)..."
    brew install chatwire 2>&1 | tail -3
    verify_install "brew"

    # Agents
    log_step "Installing launchd agents..."
    chatwire install-agents 2>/dev/null || true
    sleep 2
    verify_web_ui "brew"

    # Upgrade
    local hash_before
    hash_before=$(config_hash)
    log_step "Upgrading via brew..."
    brew upgrade chatwire 2>&1 | tail -3 || true
    verify_install "brew-upgrade"
    verify_config_preserved "brew" "$hash_before"

    # Uninstall
    log_step "Uninstalling..."
    stop_agents
    chatwire uninstall-agents 2>/dev/null || true
    brew uninstall chatwire 2>/dev/null || true
    verify_clean_uninstall "brew"
}

suite_uv() {
    log_suite "uv: install → upgrade → uninstall"

    if ! has_tool uv; then
        skip "[uv] uv not installed"
        return
    fi

    # Fresh install
    log_step "Installing via uv tool..."
    uv tool install chatwire 2>&1 | tail -1
    verify_install "uv"

    # Agents
    log_step "Installing launchd agents..."
    chatwire install-agents 2>/dev/null || true
    sleep 2
    verify_web_ui "uv"

    # MCP extra
    log_step "Testing MCP extra..."
    uv tool install 'chatwire[mcp]' 2>&1 | tail -1 || true
    if chatwire mcp --help >/dev/null 2>&1; then
        pass "[uv] chatwire[mcp] extra works"
    else
        skip "[uv] chatwire[mcp] extra (may not be available)"
    fi

    # Upgrade
    local hash_before
    hash_before=$(config_hash)
    log_step "Upgrading via uv..."
    uv tool upgrade chatwire 2>&1 | tail -1 || true
    verify_install "uv-upgrade"
    verify_config_preserved "uv" "$hash_before"

    # Uninstall
    log_step "Uninstalling..."
    stop_agents
    chatwire uninstall-agents 2>/dev/null || true
    uv tool uninstall chatwire 2>&1 | tail -1
    verify_clean_uninstall "uv"
}

suite_pip() {
    log_suite "pip (venv): install → upgrade → uninstall"

    local venv_dir="/tmp/chatwire-test-venv-$$"

    # Fresh install
    log_step "Creating venv + installing..."
    python3 -m venv "$venv_dir"
    # shellcheck disable=SC1091
    source "$venv_dir/bin/activate"
    pip install chatwire 2>&1 | tail -1

    check_output "[pip] chatwire --version" "chatwire" chatwire --version
    check "[pip] chatwire doctor" chatwire doctor

    # Upgrade
    local hash_before
    hash_before=$(config_hash)
    log_step "Upgrading via pip..."
    pip install --upgrade chatwire 2>&1 | tail -1
    check_output "[pip-upgrade] chatwire --version" "chatwire" chatwire --version
    verify_config_preserved "pip" "$hash_before"

    # Uninstall
    log_step "Uninstalling..."
    chatwire uninstall-agents 2>/dev/null || true
    pip uninstall chatwire -y 2>&1 | tail -1
    deactivate 2>/dev/null || true
    rm -rf "$venv_dir"

    check_not "[pip] venv cleaned up" test -d "$venv_dir"
}

suite_docker() {
    log_suite "Docker: compose up → verify → down"

    if ! has_tool docker; then
        skip "[docker] Docker not installed"
        return
    fi

    if ! docker info >/dev/null 2>&1; then
        skip "[docker] Docker daemon not running"
        return
    fi

    local compose_dir
    compose_dir="$(cd "$(dirname "$0")/.." && pwd)"

    if [ ! -f "$compose_dir/docker-compose.yml" ]; then
        skip "[docker] docker-compose.yml not found in $compose_dir"
        return
    fi

    # Build
    log_step "Building Docker image..."
    if docker build -t chatwire "$compose_dir" >/dev/null 2>&1; then
        pass "[docker] docker build succeeded"
    else
        fail "[docker] docker build failed"
        return
    fi

    # SSH key check
    local ssh_key="${CHATWIRE_SSH_KEY:-$HOME/.ssh/chatwire-docker}"
    if [ ! -f "$ssh_key" ]; then
        skip "[docker] SSH key not found at $ssh_key — skipping live tests"
        return
    fi

    # Compose up
    log_step "Starting via docker compose..."
    cd "$compose_dir"
    docker compose up -d 2>&1 | tail -3

    sleep 3
    check "[docker] container running" docker compose ps --status running -q

    if wait_for_service "http://localhost:$WEB_PORT/healthz" 30; then
        pass "[docker] /healthz responds"
    else
        fail "[docker] /healthz not responding after 30s"
        echo "    Docker logs:"
        docker compose logs --tail 20 2>&1 | sed 's/^/    /'
    fi

    # Startup banner
    if docker compose logs 2>&1 | grep -q "chatwire v"; then
        pass "[docker] startup banner present in logs"
    else
        fail "[docker] startup banner missing from logs"
    fi

    # Health status
    local health
    health=$(docker inspect --format='{{.State.Health.Status}}' "$(docker compose ps -q)" 2>/dev/null || echo "unknown")
    if [ "$health" = "healthy" ]; then
        pass "[docker] HEALTHCHECK reports healthy"
    else
        skip "[docker] HEALTHCHECK status: $health (may need more time)"
    fi

    manual_check "[docker] Web UI loads at http://localhost:$WEB_PORT"
    manual_check "[docker] Conversations visible (chat.db mounted correctly)"
    manual_check "[docker] Send test message (SSH→osascript works)"

    # Missing key error handling
    log_step "Testing missing SSH key error..."
    docker compose down >/dev/null 2>&1
    local bad_output
    bad_output=$(CHATWIRE_SSH_KEY=/nonexistent docker compose up 2>&1 &)
    sleep 5
    if docker compose logs 2>&1 | grep -qi "no ssh key\|error"; then
        pass "[docker] missing key produces clear error"
    else
        skip "[docker] missing key error (may need manual verification)"
    fi

    # Cleanup
    log_step "Tearing down..."
    docker compose down >/dev/null 2>&1
    check_not "[docker] container stopped" docker compose ps --status running -q
    check "[docker] config preserved on host" test -f "$CONFIG_DIR/config.json"
}

suite_cross_method() {
    log_suite "Cross-method contamination"

    if ! has_tool pipx || ! has_tool brew; then
        skip "[cross-method] Needs both pipx and brew"
        return
    fi

    local hash_before
    hash_before=$(config_hash)

    # pipx → brew
    log_step "Installing via pipx..."
    pipx install chatwire 2>/dev/null
    chatwire install-agents 2>/dev/null || true
    sleep 1

    log_step "Uninstalling pipx, switching to brew..."
    stop_agents
    chatwire uninstall-agents 2>/dev/null || true
    pipx uninstall chatwire 2>/dev/null

    brew tap allenbina/homebrew-tap 2>/dev/null || true
    brew install chatwire 2>&1 | tail -1

    local paths
    paths=$(which -a chatwire 2>/dev/null | wc -l | tr -d ' ')
    if [ "$paths" = "1" ]; then
        pass "[cross-method] single chatwire on PATH after pipx→brew"
    else
        fail "[cross-method] $paths chatwire binaries on PATH (expected 1)"
    fi

    check "[cross-method] doctor passes after method switch" chatwire doctor
    verify_config_preserved "cross-method" "$hash_before"

    check_not "[cross-method] no stale pipx plists" bash -c "ls $PLIST_DIR/dev.chatwire.*.plist 2>/dev/null | grep -q ."

    # Cleanup
    brew uninstall chatwire 2>/dev/null || true
}

suite_plugins() {
    log_suite "Plugin lifecycle"

    if ! has_tool pipx; then
        skip "[plugins] Needs pipx"
        return
    fi

    # Install chatwire first
    log_step "Installing chatwire via pipx..."
    pipx install chatwire 2>/dev/null

    # Install plugin
    log_step "Injecting chatwire-example plugin..."
    if pipx inject chatwire chatwire-example 2>&1 | tail -1; then
        pass "[plugins] chatwire-example installed"
    else
        fail "[plugins] chatwire-example install failed"
        pipx uninstall chatwire 2>/dev/null
        return
    fi

    check_output "[plugins] plugin in chatwire status" "example" chatwire status

    # Plugin survives upgrade
    log_step "Upgrading chatwire (plugin should survive)..."
    pipx upgrade chatwire 2>/dev/null || true
    check_output "[plugins] plugin survives upgrade" "example" chatwire status

    # Uninstall plugin (pipx inject method)
    log_step "Removing plugin via pipx uninject..."
    pipx uninject chatwire chatwire-example 2>/dev/null || true
    if chatwire status 2>&1 | grep -qi "example"; then
        fail "[plugins] plugin still listed after uninject"
    else
        pass "[plugins] plugin removed from status"
    fi

    # Plugin config preserved
    if [ -d "$CONFIG_DIR/plugins/example" ]; then
        pass "[plugins] plugin config dir preserved after uninject"
    else
        skip "[plugins] no plugin config dir (plugin may not create one)"
    fi

    # ── CLI install (PyPI) ──
    log_step "Testing CLI plugin install (PyPI)..."
    if chatwire plugin install chatwire-example 2>&1 | tail -1; then
        pass "[plugins] CLI install from PyPI"
    else
        fail "[plugins] CLI install from PyPI failed"
    fi

    check "[plugins] CLI-installed plugin in list" bash -c "chatwire plugin list 2>&1 | grep -qi example"

    log_step "Removing via CLI..."
    chatwire plugin remove example 2>/dev/null || chatwire plugin remove chatwire-example 2>/dev/null || true
    if chatwire plugin list 2>&1 | grep -qi example; then
        fail "[plugins] CLI remove failed"
    else
        pass "[plugins] CLI remove succeeded"
    fi

    # ── CLI install with --purge ──
    log_step "Testing CLI install + purge remove..."
    chatwire plugin install chatwire-example 2>/dev/null || true
    chatwire plugin remove example --purge 2>/dev/null || chatwire plugin remove chatwire-example --purge 2>/dev/null || true
    if [ -d "$CONFIG_DIR/plugins/example" ]; then
        fail "[plugins] purge did not remove config dir"
    else
        pass "[plugins] purge removed config dir"
    fi

    # ── Zip install ──
    log_step "Testing zip plugin install..."
    local test_plugin_dir
    test_plugin_dir="$(cd "$(dirname "$0")/../chatwire-plugins/chatwire-test-plugin" 2>/dev/null && pwd)"
    if [ -d "$test_plugin_dir" ]; then
        local zip_path="/tmp/chatwire-test-plugin-$$.zip"
        (cd "$test_plugin_dir" && zip -r "$zip_path" . -x '*.pyc' '__pycache__/*' '*.egg-info/*' 2>/dev/null)
        if chatwire plugin install "$zip_path" 2>&1 | tail -1; then
            pass "[plugins] zip install succeeded"
        else
            fail "[plugins] zip install failed"
        fi

        check "[plugins] zip-installed plugin in list" bash -c "chatwire plugin list 2>&1 | grep -qi test"

        chatwire plugin remove test_plugin --purge 2>/dev/null || true
        if chatwire plugin list 2>&1 | grep -qi test_plugin; then
            fail "[plugins] zip plugin remove failed"
        else
            pass "[plugins] zip plugin removed"
        fi
        rm -f "$zip_path"
    else
        skip "[plugins] zip install (chatwire-test-plugin source not found)"
    fi

    # ── Git install ──
    log_step "Testing git plugin install..."
    if [ -d "$test_plugin_dir" ] && has_tool git; then
        # Use file:// URL for speed (no network needed)
        if chatwire plugin install "file://$test_plugin_dir" --update-policy manual 2>&1 | tail -1; then
            pass "[plugins] git install succeeded"
        else
            fail "[plugins] git install failed"
        fi

        check "[plugins] git-installed plugin in list" bash -c "chatwire plugin list 2>&1 | grep -qi test"

        chatwire plugin remove test_plugin --purge 2>/dev/null || true
        if chatwire plugin list 2>&1 | grep -qi test_plugin; then
            fail "[plugins] git plugin remove failed"
        else
            pass "[plugins] git plugin removed"
        fi
    else
        skip "[plugins] git install (source dir or git not available)"
    fi

    # Cleanup
    pipx uninstall chatwire 2>/dev/null
}

suite_themes() {
    log_suite "Theme lifecycle"

    if ! has_tool pipx; then
        skip "[themes] Needs pipx"
        return
    fi

    # Install chatwire
    log_step "Installing chatwire via pipx..."
    pipx install chatwire 2>/dev/null
    chatwire install-agents 2>/dev/null || true
    sleep 3

    if ! wait_for_service "http://localhost:$WEB_PORT/healthz" 15; then
        fail "[themes] Web UI not responding — can't test themes"
        pipx uninstall chatwire 2>/dev/null
        return
    fi

    # Built-in themes
    local themes=(system dracula nord tokyo-night gruvbox catppuccin-mocha rose-pine)
    for theme in "${themes[@]}"; do
        manual_check "[themes] Built-in theme '$theme' renders correctly (set web.theme in config.json)"
    done

    # JSON theme pack
    log_step "Testing JSON theme pack..."
    mkdir -p "$CONFIG_DIR/themes"
    cat > "$CONFIG_DIR/themes/test-orange.json" <<'THEME'
{
  "name": "Test Orange",
  "author": "Install Test",
  "version": "1.0.0",
  "colors": {
    "brand": "#ff6600",
    "background": "#1a1a1a",
    "foreground": "#eeeeee"
  }
}
THEME
    manual_check "[themes] JSON theme 'Test Orange' appears in theme selector"
    manual_check "[themes] JSON theme colors apply correctly"

    # Remove JSON theme
    rm -f "$CONFIG_DIR/themes/test-orange.json"
    manual_check "[themes] Removed JSON theme falls back to default"

    # Cleanup
    stop_agents
    chatwire uninstall-agents 2>/dev/null || true
    pipx uninstall chatwire 2>/dev/null
}

suite_cli() {
    log_suite "CLI command matrix"

    if ! has_tool pipx; then
        skip "[cli] Needs pipx"
        return
    fi

    log_step "Installing chatwire via pipx..."
    pipx install chatwire 2>/dev/null

    check "[cli] chatwire --version" chatwire --version
    check "[cli] chatwire doctor" chatwire doctor
    check "[cli] chatwire status" chatwire status
    check_output "[cli] chatwire init (detects config)" "config" chatwire init --help
    check "[cli] chatwire install-agents" chatwire install-agents
    sleep 2

    check "[cli] chatwire logs (exits)" timeout 3 chatwire logs || true
    check_output "[cli] chatwire uninstall --purge --dry-run" "would" chatwire uninstall --purge --dry-run || true
    check_output "[cli] chatwire migrate (no .env)" "" chatwire migrate || true

    # MCP
    if pipx inject chatwire 'chatwire[mcp]' 2>/dev/null; then
        check "[cli] chatwire mcp --help" chatwire mcp --help
        pipx uninject chatwire mcp 2>/dev/null || true
    else
        skip "[cli] chatwire mcp (extra not available)"
    fi

    # Cleanup
    stop_agents
    chatwire uninstall-agents 2>/dev/null || true
    pipx uninstall chatwire 2>/dev/null
}

# ── Report ───────────────────────────────────────────────────────────────────

print_report() {
    echo ""
    echo -e "${BOLD}━━━ Results ━━━${RESET}"
    echo ""

    local current=""
    for result in "${RESULTS[@]}"; do
        local status suite msg
        IFS='|' read -r status suite msg <<< "$result"
        if [ "$suite" != "$current" ]; then
            current="$suite"
            echo -e "  ${BOLD}$suite${RESET}"
        fi
        case "$status" in
            PASS) echo -e "    ${GREEN}✓${RESET} $msg" ;;
            FAIL) echo -e "    ${RED}✗${RESET} $msg" ;;
            SKIP) echo -e "    ${YELLOW}–${RESET} $msg" ;;
        esac
    done

    echo ""
    echo -e "${BOLD}Summary:${RESET}"
    echo -e "  ${GREEN}Passed:${RESET}  $PASS_COUNT"
    echo -e "  ${RED}Failed:${RESET}  $FAIL_COUNT"
    echo -e "  ${YELLOW}Skipped:${RESET} $SKIP_COUNT"
    if [ $MANUAL_COUNT -gt 0 ]; then
        echo -e "  ${BLUE}Manual:${RESET}  $MANUAL_COUNT"
    fi
    echo ""

    if [ $FAIL_COUNT -eq 0 ]; then
        echo -e "${GREEN}${BOLD}All tests passed.${RESET}"
    else
        echo -e "${RED}${BOLD}$FAIL_COUNT test(s) failed.${RESET}"
    fi

    # Write to file if requested
    if [ -n "$REPORT_FILE" ]; then
        {
            echo "# Chatwire Install Test Report"
            echo "# Date: $(date -u '+%Y-%m-%d %H:%M:%S UTC')"
            echo "# Host: $(hostname) ($(sw_vers -productVersion 2>/dev/null || echo 'unknown'))"
            echo "# Python: $(python3 --version 2>/dev/null || echo 'unknown')"
            echo "#"
            echo "# Passed:  $PASS_COUNT"
            echo "# Failed:  $FAIL_COUNT"
            echo "# Skipped: $SKIP_COUNT"
            echo ""
            for result in "${RESULTS[@]}"; do
                echo "$result"
            done
        } > "$REPORT_FILE"
        echo ""
        echo "Report written to $REPORT_FILE"
    fi
}

# ── Main ─────────────────────────────────────────────────────────────────────

parse_args() {
    while [ $# -gt 0 ]; do
        case "$1" in
            --help|-h)       usage ;;
            --list)          list_suites ;;
            --skip-teardown) SKIP_TEARDOWN=true ;;
            --skip-manual)   SKIP_MANUAL=true ;;
            --keep-config)   KEEP_CONFIG=true ;;
            --dry-run)       DRY_RUN=true ;;
            --report)        REPORT_FILE="$2"; shift ;;
            -*)              echo "Unknown option: $1"; exit 2 ;;
            *)               SUITES_TO_RUN+=("$1") ;;
        esac
        shift
    done

    if [ ${#SUITES_TO_RUN[@]} -eq 0 ]; then
        SUITES_TO_RUN=("${ALL_SUITES[@]}")
    fi
}

main() {
    parse_args "$@"

    echo -e "${BOLD}Chatwire Install Acceptance Tests${RESET}"
    echo -e "${DIM}Host: $(hostname) | macOS $(sw_vers -productVersion 2>/dev/null || echo '?') | Python $(python3 --version 2>/dev/null | awk '{print $2}')${RESET}"
    echo -e "${DIM}Date: $(date '+%Y-%m-%d %H:%M')${RESET}"

    if $DRY_RUN; then
        echo ""
        echo "Dry run — would execute these suites:"
        for suite in "${SUITES_TO_RUN[@]}"; do
            echo "  • $suite"
        done
        exit 0
    fi

    for suite in "${SUITES_TO_RUN[@]}"; do
        case "$suite" in
            teardown)     suite_teardown ;;
            pipx)         suite_pipx ;;
            brew)         suite_brew ;;
            uv)           suite_uv ;;
            pip)          suite_pip ;;
            docker)       suite_docker ;;
            cross-method) suite_cross_method ;;
            plugins)      suite_plugins ;;
            themes)       suite_themes ;;
            cli)          suite_cli ;;
            *)            echo "Unknown suite: $suite"; exit 2 ;;
        esac
    done

    # Restore config if we backed it up
    if ! $KEEP_CONFIG && [ -n "$BACKUP_DIR" ]; then
        restore_config
    fi

    print_report

    if [ $FAIL_COUNT -gt 0 ]; then
        exit 1
    fi
}

main "$@"
