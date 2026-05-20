# Handoff — Plugin Install Methods: Zip Upload, Git Repo, CLI (3 chunks)

> Users can currently install plugins from the curated registry (web UI)
> or manually via `pipx inject`. This wave adds three more paths:
> zip file upload, git repo URL, and a CLI command. All three must
> support uninstall and be covered by the test script.

## 1. State

- **Existing install path**: Web UI registry → `POST /api/plugins/install`
  → runs `pipx inject chatwire <package>` under the hood.
- **Existing uninstall**: Web UI remove button → `DELETE /api/ui/plugins/{name}`
  → runs `pipx uninject`.
- **Existing registry**: `chatwire-plugins/plugins.json` — 8 curated plugins.
- **Plugin discovery**: `importlib.metadata.entry_points(group="chatwire.integrations")`.
- **Plugin config**: `~/.chatwire/plugins/<name>/config.json`.
- **Plugin state**: `~/.chatwire/plugins/<name>/state.json` (health tracking).
- **Theme discovery**: `importlib.metadata.entry_points(group="chatwire.themes")`.
- **Relevant files**:
  - `web/main.py` — API endpoints for plugin management
  - `chatwire_cli.py` — CLI commands
  - `web/frontend/src/` — plugin settings page components
  - `integrations/base.py` — plugin protocol
  - `plugin_state.py` — health tracking

## 2. Architecture decisions

- **Zip upload**: User uploads a `.zip` containing a Python package
  (must have `pyproject.toml` or `setup.py`). Server extracts to a temp
  dir, validates structure, runs `pip install` into the chatwire venv.
  Max file size: 10MB. Validation: must declare `chatwire.integrations`
  or `chatwire.themes` entry point. No arbitrary code execution during
  install beyond what pip does (setup.py runs — warn user).
- **Git repo**: User provides a git URL. Server clones (shallow, depth=1),
  validates same as zip, runs `pip install`. User chooses update policy:
  - "Manual" — never auto-update, user triggers from UI
  - "Check on startup" — pull + reinstall on bridge restart
  - "Check daily" — background check every 24h
  Store the git URL + update policy in plugin config so it survives
  restarts.
- **CLI**: `chatwire plugin install <source>` where source is a PyPI
  package name, local path, zip file, or git URL. Detects type
  automatically. `chatwire plugin remove <name>`. `chatwire plugin list`.
- **Uninstall**: All three methods use the same uninstall path — pip
  uninstall from the venv + optionally remove config/state.
- **Security**: Zip and git installs show a warning: "This plugin runs
  code in the chatwire process. Only install plugins you trust."
  Registry plugins are marked as "reviewed" in the UI.
- **Sandbox tier**: Zip/git plugins default to `notify` tier (safest
  non-trivial tier). User can promote to `official` in settings. Only
  built-in plugins get `core`.

## 3. Task list

1. [ ] Chunk 1: Backend API + CLI for all three install methods
2. [ ] Chunk 2: Web UI — upload, git URL, update policy
3. [ ] Chunk 3: Tests + test script integration

---

## 4. Chunks

### Chunk 1: Backend API + CLI

**Goal**: Three new install paths work from the API and CLI.

**File 1: `web/main.py`** — new/modified endpoints

New endpoints:
```
POST /api/plugins/install-zip
  - Accepts multipart file upload (.zip)
  - Extracts to temp dir
  - Validates: pyproject.toml or setup.py exists,
    declares chatwire.integrations or chatwire.themes entry point
  - Runs pip install into chatwire's venv
  - Returns {name, version, tier, status}
  - Max upload: 10MB
  - Error cases: invalid zip, no entry point, pip install fails

POST /api/plugins/install-git
  - Body: {url: string, update_policy: "manual"|"startup"|"daily"}
  - Validates URL format (https:// or git://)
  - Shallow clone to temp dir (git clone --depth 1)
  - Same validation as zip (pyproject.toml, entry points)
  - Runs pip install
  - Stores {git_url, update_policy} in plugin config
  - Returns {name, version, tier, status}
  - Error cases: clone fails, no entry point, pip fails

DELETE /api/plugins/{name}
  - Already exists — extend to handle all install sources
  - Remove pip package from venv
  - Optionally remove config/state (query param ?purge=true)
  - Remove git clone cache if git-installed
```

Modify existing:
```
POST /api/plugins/install
  - Currently takes {package: string} (PyPI name)
  - Add optional {source: "pypi"|"zip"|"git"} field
  - Default to "pypi" for backwards compatibility
```

**File 2: `web/plugin_installer.py`** (new)

Extract install logic into a dedicated module:

```python
class PluginInstaller:
    """Handles plugin installation from all sources."""

    def __init__(self, venv_path: Path, config_dir: Path):
        self.venv_path = venv_path
        self.config_dir = config_dir

    async def install_from_pypi(self, package: str) -> PluginInfo: ...
    async def install_from_zip(self, zip_path: Path) -> PluginInfo: ...
    async def install_from_git(self, url: str, update_policy: str) -> PluginInfo: ...
    async def uninstall(self, name: str, purge: bool = False) -> None: ...
    async def update_git_plugins(self) -> list[PluginInfo]: ...

    def _validate_package(self, path: Path) -> dict:
        """Check for pyproject.toml/setup.py and entry points."""
        ...

    def _get_venv_pip(self) -> str:
        """Return path to pip in chatwire's venv."""
        ...
```

**File 3: `chatwire_cli.py`** — new subcommands

```
chatwire plugin install <source>
  - Auto-detect source type:
    - Ends with .zip → zip install
    - Starts with https:// or git:// → git install
    - Otherwise → PyPI install
  - Options:
    --update-policy manual|startup|daily (git only, default: manual)
    --tier notify|official (default: notify for zip/git, from registry for pypi)

chatwire plugin remove <name>
  - Uninstall plugin
  - Options:
    --purge  Remove config and state too

chatwire plugin list
  - Show installed plugins with source, version, tier, health

chatwire plugin update [name]
  - Update specific plugin or all updatable plugins
  - PyPI: pip install --upgrade
  - Git: git pull + pip install
  - Manual-policy git plugins skipped unless explicitly named
```

Add parser:
```python
plugin_sp = sub.add_parser("plugin", help="manage plugins")
plugin_sub = plugin_sp.add_subparsers(dest="plugin_action")
plugin_sub.add_parser("install", ...)
plugin_sub.add_parser("remove", ...)
plugin_sub.add_parser("list", ...)
plugin_sub.add_parser("update", ...)
```

**File 4: `plugin_state.py`** — extend plugin metadata

Add fields to track install source:
```python
{
    "install_source": "pypi" | "zip" | "git" | "builtin",
    "install_url": "https://github.com/user/repo",  # git only
    "update_policy": "manual" | "startup" | "daily",  # git only
    "installed_at": "2026-05-20T12:00:00Z",
    "last_update_check": "2026-05-20T12:00:00Z",  # git only
}
```

**Verify**:
- `python3 -m pytest tests/ --tb=short -q` — all pass
- Manual: `chatwire plugin install chatwire-example` → works
- Manual: `chatwire plugin list` → shows it
- Manual: `chatwire plugin remove chatwire-example` → works

**Commit**: `feat: plugin install from zip, git, and CLI`

---

### Chunk 2: Web UI — upload, git URL, update policy

**Goal**: The plugins page gets install-from-zip and install-from-git UI.

**Location**: `web/frontend/src/` — find the plugins settings page component.

**Changes**:

1. **Install section** — add tabs or buttons above the registry list:
   - "Registry" (existing) — browse curated plugins
   - "Upload ZIP" — file picker, drag-and-drop zone, 10MB limit shown
   - "Git Repository" — URL input + update policy dropdown

2. **Upload ZIP tab**:
   - Drag-and-drop zone with file picker fallback
   - Show file name + size after selection
   - "Install" button → POST /api/plugins/install-zip (multipart)
   - Progress indicator during upload + install
   - Success: show plugin name, version, tier
   - Error: show error message from API
   - Warning banner: "Only install plugins you trust. Plugins run code
     in the chatwire process."

3. **Git Repository tab**:
   - URL text input (placeholder: "https://github.com/user/chatwire-plugin")
   - Update policy dropdown:
     - "Manual — I'll update it myself" (default)
     - "Check on startup"
     - "Check daily"
   - "Install" button → POST /api/plugins/install-git
   - Same progress/success/error handling as zip
   - Same trust warning

4. **Plugin cards** — extend existing cards to show:
   - Install source badge: "Registry" / "Uploaded" / "Git" / "Built-in"
   - For git plugins: update policy label + "Check for update" button
   - For git plugins: last update check timestamp

5. **Remove dialog** — extend existing:
   - Add "Also remove plugin settings and data" checkbox (maps to ?purge=true)
   - For git plugins: note that the git cache will be removed

**Verify**:
- `npm run build` in web/frontend/ — no errors
- Dev server: all three install paths work in browser
- Upload a test .zip → installs, appears in list
- Add a git URL → installs, shows update policy
- Remove each → plugin gone, optional purge works

**Commit**: `feat: plugin upload and git install UI`

---

### Chunk 3: Tests + test script integration

**Goal**: Automated tests for all install paths. Integration with
`scripts/test-install.sh`.

**File 1: `tests/test_plugin_installer.py`** (new)

```python
class TestPluginInstaller:
    def test_validate_package_with_entry_points(self): ...
    def test_validate_package_no_entry_points_fails(self): ...
    def test_validate_package_no_pyproject_fails(self): ...
    def test_install_source_detection(self):
        # .zip → zip, https:// → git, bare name → pypi
    def test_git_update_policy_stored(self): ...
    def test_uninstall_removes_package(self): ...
    def test_uninstall_purge_removes_config(self): ...
    def test_zip_max_size_enforced(self): ...
```

**File 2: `tests/test_plugin_cli.py`** (new)

```python
class TestPluginCLI:
    def test_plugin_list_empty(self): ...
    def test_plugin_list_with_plugins(self): ...
    def test_plugin_install_pypi(self): ...
    def test_plugin_remove(self): ...
    def test_plugin_install_detects_zip(self): ...
    def test_plugin_install_detects_git(self): ...
```

**File 3: `tests/test_plugin_api.py`** (new or extend existing)

```python
class TestPluginAPI:
    def test_install_zip_valid(self): ...
    def test_install_zip_no_entry_point(self): ...
    def test_install_zip_too_large(self): ...
    def test_install_git_valid(self): ...
    def test_install_git_invalid_url(self): ...
    def test_uninstall_with_purge(self): ...
    def test_uninstall_without_purge(self): ...
```

**File 4: `scripts/test-install.sh`** — extend plugins suite

Add to `suite_plugins()`:

```bash
# ZIP install test
log_step "Testing zip install..."
# Create a test zip from chatwire-test-plugin source
cd chatwire-plugins/chatwire-test-plugin
zip -r /tmp/test-plugin.zip . -x '*.pyc' '__pycache__/*'
chatwire plugin install /tmp/test-plugin.zip
check_output "[plugins] zip install" "test_plugin" chatwire plugin list
chatwire plugin remove test_plugin
check_not "[plugins] zip uninstall" bash -c "chatwire plugin list | grep test_plugin"

# Git install test (uses local file:// URL for speed)
log_step "Testing git install..."
chatwire plugin install file:///path/to/chatwire-test-plugin --update-policy manual
check_output "[plugins] git install" "test_plugin" chatwire plugin list
chatwire plugin remove test_plugin --purge
check_not "[plugins] git uninstall + purge" test -d ~/.chatwire/plugins/test_plugin

# CLI install test (PyPI)
log_step "Testing CLI pypi install..."
chatwire plugin install chatwire-example
check_output "[plugins] cli install" "example" chatwire plugin list
chatwire plugin remove example
```

**Verify**:
- `python3 -m pytest tests/ --tb=short -q` — all pass
- `./scripts/test-install.sh plugins` — all pass on mbair

**Commit**: `test: plugin install methods (zip, git, CLI, API)`

---

## 5. Next prompt (chunk 1)

```
Read docs/HANDOFF-plugin-install-methods.md and execute chunk 1:
backend API + CLI for zip, git, and CLI plugin install.

Create web/plugin_installer.py with PluginInstaller class that handles
install_from_pypi, install_from_zip, install_from_git, uninstall, and
update_git_plugins. Include _validate_package (checks for pyproject.toml
and chatwire entry points).

Add API endpoints in web/main.py:
- POST /api/plugins/install-zip (multipart upload, 10MB max)
- POST /api/plugins/install-git (body: {url, update_policy})
- Extend DELETE /api/plugins/{name} with ?purge=true

Add CLI subcommands in chatwire_cli.py:
- chatwire plugin install <source> (auto-detect: .zip, https://, pypi)
- chatwire plugin remove <name> [--purge]
- chatwire plugin list
- chatwire plugin update [name]

Extend plugin_state.py metadata with install_source, install_url,
update_policy, installed_at, last_update_check.

Run pytest. Commit: "feat: plugin install from zip, git, and CLI"
```
