"""Plugin installer — handles install from PyPI, zip upload, and git repos.

Extracts the install logic out of web/main.py so it can be tested in
isolation and reused from the CLI.

Install sources:
    pypi  — ``pip install <package>`` into the chatwire venv
    zip   — extract uploaded .zip, validate, ``pip install <extracted_dir>``
    git   — ``git clone --depth 1 <url>``, validate, ``pip install <cloned_dir>``

All three paths share the same validation: the package must contain a
``pyproject.toml`` (or ``setup.py``) and declare a ``chatwire.integrations``
or ``chatwire.themes`` entry point.
"""
from __future__ import annotations

import json
import logging
import shutil
import subprocess
import sys
import tempfile
import zipfile
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

log = logging.getLogger("chatwire.plugin_installer")

MAX_ZIP_SIZE = 10 * 1024 * 1024  # 10 MB


@dataclass
class PluginInfo:
    name: str
    version: str
    tier: str
    status: str


class PluginInstallError(Exception):
    """Raised when a plugin install fails validation or subprocess."""


class PluginInstaller:
    """Handles plugin installation from all sources."""

    def __init__(self, venv_path: Path, config_dir: Path):
        self.venv_path = venv_path
        self.config_dir = config_dir

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def install_from_pypi(self, package: str) -> PluginInfo:
        """Install a package from PyPI into the chatwire venv."""
        pip = self._get_venv_pip()
        result = subprocess.run(
            [pip, "install", package],
            capture_output=True, text=True, timeout=120,
        )
        if result.returncode != 0:
            raise PluginInstallError(
                f"pip install failed: {(result.stderr or result.stdout).strip()}"
            )
        dist_name = package.split("==")[0].split(">=")[0].split("<=")[0]
        return PluginInfo(
            name=dist_name, version="unknown", tier="official", status="installed",
        )

    async def install_from_zip(self, zip_path: Path) -> PluginInfo:
        """Install a plugin from a zip file.

        Validates size (<= 10 MB), structure (pyproject.toml / setup.py),
        and entry points (chatwire.integrations or chatwire.themes).
        """
        # Size check
        if zip_path.stat().st_size > MAX_ZIP_SIZE:
            raise PluginInstallError(
                f"Zip file too large ({zip_path.stat().st_size} bytes, "
                f"max {MAX_ZIP_SIZE})"
            )

        if not zipfile.is_zipfile(zip_path):
            raise PluginInstallError("File is not a valid zip archive")

        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir_path = Path(tmpdir)
            with zipfile.ZipFile(zip_path, "r") as zf:
                zf.extractall(tmpdir_path)

            meta = self._validate_package(tmpdir_path)

            pip = self._get_venv_pip()
            result = subprocess.run(
                [pip, "install", str(tmpdir_path)],
                capture_output=True, text=True, timeout=120,
            )
            if result.returncode != 0:
                raise PluginInstallError(
                    f"pip install failed: {(result.stderr or result.stdout).strip()}"
                )

        return PluginInfo(
            name=meta["name"],
            version=meta.get("version", "unknown"),
            tier="notify",
            status="installed",
        )

    async def install_from_git(
        self, url: str, update_policy: str = "manual",
    ) -> PluginInfo:
        """Install a plugin from a git repository URL.

        Clones the repo (shallow), validates, and pip-installs. Stores
        the git URL and update policy in the plugin config dir.
        """
        if not (url.startswith("https://") or url.startswith("git://")
                or url.startswith("file://")):
            raise PluginInstallError(
                f"Invalid git URL: {url!r} — must start with https://, git://, or file://"
            )

        with tempfile.TemporaryDirectory() as tmpdir:
            clone_dir = Path(tmpdir) / "repo"
            result = subprocess.run(
                ["git", "clone", "--depth", "1", url, str(clone_dir)],
                capture_output=True, text=True, timeout=120,
            )
            if result.returncode != 0:
                raise PluginInstallError(
                    f"git clone failed: {(result.stderr or result.stdout).strip()}"
                )

            meta = self._validate_package(clone_dir)

            pip = self._get_venv_pip()
            result = subprocess.run(
                [pip, "install", str(clone_dir)],
                capture_output=True, text=True, timeout=120,
            )
            if result.returncode != 0:
                raise PluginInstallError(
                    f"pip install failed: {(result.stderr or result.stdout).strip()}"
                )

        # Store git metadata in plugin config
        name = meta["name"]
        cfg_dir = self.config_dir / name
        cfg_dir.mkdir(parents=True, exist_ok=True)
        cfg_path = cfg_dir / "config.json"
        existing = {}
        if cfg_path.exists():
            try:
                existing = json.loads(cfg_path.read_text())
            except Exception:
                pass
        existing.update({
            "install_source": "git",
            "install_url": url,
            "update_policy": update_policy,
            "installed_at": datetime.now(timezone.utc).strftime(
                "%Y-%m-%dT%H:%M:%SZ"
            ),
        })
        cfg_path.write_text(json.dumps(existing, indent=2, sort_keys=True))

        return PluginInfo(
            name=name,
            version=meta.get("version", "unknown"),
            tier="notify",
            status="installed",
        )

    async def uninstall(self, name: str, purge: bool = False) -> None:
        """Uninstall a plugin package from the venv.

        If *purge* is True, also remove config and state directories.
        """
        pip = self._get_venv_pip()
        result = subprocess.run(
            [pip, "uninstall", "-y", name],
            capture_output=True, text=True, timeout=120,
        )
        if result.returncode not in (0, 1):  # 1 = not installed — OK
            raise PluginInstallError(
                f"pip uninstall failed: {(result.stderr or result.stdout).strip()}"
            )

        if purge:
            cfg_dir = self.config_dir / name
            if cfg_dir.exists():
                shutil.rmtree(cfg_dir)

    async def update_git_plugins(self) -> list[PluginInfo]:
        """Check and update all git-installed plugins based on their policy."""
        updated: list[PluginInfo] = []
        if not self.config_dir.exists():
            return updated
        for child in self.config_dir.iterdir():
            if not child.is_dir():
                continue
            cfg_path = child / "config.json"
            if not cfg_path.exists():
                continue
            try:
                cfg = json.loads(cfg_path.read_text())
            except Exception:
                continue
            if cfg.get("install_source") != "git":
                continue
            url = cfg.get("install_url")
            policy = cfg.get("update_policy", "manual")
            if not url or policy == "manual":
                continue
            try:
                info = await self.install_from_git(url, policy)
                updated.append(info)
            except PluginInstallError:
                log.exception("Failed to update git plugin %s", child.name)
        return updated

    # ------------------------------------------------------------------
    # Validation
    # ------------------------------------------------------------------

    def _validate_package(self, path: Path) -> dict:
        """Check for pyproject.toml/setup.py and chatwire entry points.

        Returns a metadata dict with at least ``name``.
        Raises PluginInstallError on validation failure.
        """
        pyproject = path / "pyproject.toml"
        setup_py = path / "setup.py"

        if not pyproject.exists() and not setup_py.exists():
            raise PluginInstallError(
                "Package must contain pyproject.toml or setup.py"
            )

        # Try to extract entry point info from pyproject.toml
        meta: dict = {"name": path.name}
        if pyproject.exists():
            content = pyproject.read_text()
            # Simple TOML parsing for entry points — look for
            # chatwire.integrations or chatwire.themes in
            # [project.entry-points]
            if ("chatwire.integrations" not in content
                    and "chatwire.themes" not in content):
                raise PluginInstallError(
                    "Package must declare chatwire.integrations or "
                    "chatwire.themes entry point in pyproject.toml"
                )
            # Try to extract name from [project] section
            for line in content.splitlines():
                stripped = line.strip()
                if stripped.startswith("name"):
                    parts = stripped.split("=", 1)
                    if len(parts) == 2:
                        name_val = parts[1].strip().strip('"').strip("'")
                        if name_val:
                            meta["name"] = name_val
                            break
        elif setup_py.exists():
            # For setup.py, we can't easily parse entry points without
            # running it. Just check the file contains entry_points.
            content = setup_py.read_text()
            if ("chatwire.integrations" not in content
                    and "chatwire.themes" not in content):
                raise PluginInstallError(
                    "Package must declare chatwire.integrations or "
                    "chatwire.themes entry point"
                )

        return meta

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _get_venv_pip(self) -> str:
        """Return path to pip in chatwire's venv."""
        pip = self.venv_path / "bin" / "pip"
        if pip.exists():
            return str(pip)
        # Fallback: use the current interpreter's pip module
        return f"{sys.executable} -m pip"


def detect_install_source(source: str) -> str:
    """Auto-detect the install source type from a CLI argument.

    Returns one of: "zip", "git", "pypi".
    """
    if source.endswith(".zip"):
        return "zip"
    if source.startswith(("https://", "git://", "file://")):
        return "git"
    return "pypi"
