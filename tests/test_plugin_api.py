"""Tests for plugin install/uninstall API endpoints.

Strategy:
  - Test the PluginInstaller methods that back the API endpoints.
  - Mock subprocess.run for pip/git — no actual installs.
  - Validate error handling: no entry point, too large, invalid URL.
  - No FastAPI TestClient needed — test the logic layer directly,
    matching the pattern in test_marketplace.py.
"""
from __future__ import annotations

import asyncio
import json
import zipfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from web.plugin_installer import (
    MAX_ZIP_SIZE,
    PluginInstallError,
    PluginInstaller,
)


# ---------------------------------------------------------------------------
# Fixture
# ---------------------------------------------------------------------------

@pytest.fixture
def installer(tmp_path):
    venv = tmp_path / "venv"
    venv.mkdir()
    (venv / "bin").mkdir()
    (venv / "bin" / "pip").write_text("#!/bin/sh\n")
    config_dir = tmp_path / "plugins"
    config_dir.mkdir()
    return PluginInstaller(venv_path=venv, config_dir=config_dir)


def _success_run():
    r = MagicMock()
    r.returncode = 0
    r.stdout = ""
    r.stderr = ""
    return r


def _fail_run(msg: str = "error"):
    r = MagicMock()
    r.returncode = 1
    r.stdout = ""
    r.stderr = msg
    return r


def _make_zip(tmp_path: Path, *, name: str = "test-plugin",
              entry_points: bool = True,
              size_bytes: int = 0) -> Path:
    """Create a zip containing a valid or invalid plugin package."""
    pkg_dir = tmp_path / f"pkg_{name}"
    pkg_dir.mkdir(exist_ok=True)

    lines = [
        '[project]',
        f'name = "{name}"',
        'version = "0.1.0"',
    ]
    if entry_points:
        lines.extend([
            '',
            '[project.entry-points."chatwire.integrations"]',
            f'test = "{name}:Integration"',
        ])
    (pkg_dir / "pyproject.toml").write_text("\n".join(lines))
    (pkg_dir / "__init__.py").write_text("")

    zip_path = tmp_path / f"{name}.zip"
    with zipfile.ZipFile(zip_path, "w") as zf:
        for f in pkg_dir.rglob("*"):
            zf.write(f, f.relative_to(pkg_dir))

    if size_bytes > 0:
        with open(zip_path, "ab") as f:
            current = zip_path.stat().st_size
            if size_bytes > current:
                f.write(b"\x00" * (size_bytes - current))

    return zip_path


def _make_git_side_effect(name: str = "git-plugin"):
    """Return a subprocess.run side_effect that simulates git clone + pip install."""
    def side_effect(cmd, **kwargs):
        if cmd[0] == "git":
            clone_target = Path(cmd[-1])
            clone_target.mkdir(parents=True, exist_ok=True)
            (clone_target / "pyproject.toml").write_text(
                f'[project]\nname = "{name}"\nversion = "0.1.0"\n\n'
                f'[project.entry-points."chatwire.integrations"]\n'
                f'test = "{name}:Integration"\n'
            )
            return _success_run()
        return _success_run()
    return side_effect


# ---------------------------------------------------------------------------
# ZIP install
# ---------------------------------------------------------------------------

class TestInstallZipValid:
    def test_install_zip_valid(self, installer, tmp_path):
        """Valid zip with entry points installs successfully."""
        zip_path = _make_zip(tmp_path, name="valid-zip-plugin")

        with patch("subprocess.run", return_value=_success_run()):
            info = asyncio.run(
                installer.install_from_zip(zip_path)
            )

        assert info.name == "valid-zip-plugin"
        assert info.tier == "notify"
        assert info.status == "installed"


class TestInstallZipNoEntryPoint:
    def test_install_zip_no_entry_point(self, installer, tmp_path):
        """Zip without chatwire entry points is rejected."""
        zip_path = _make_zip(
            tmp_path, name="no-ep-plugin", entry_points=False,
        )

        with pytest.raises(PluginInstallError, match="entry point"):
            asyncio.run(
                installer.install_from_zip(zip_path)
            )


class TestInstallZipTooLarge:
    def test_install_zip_too_large(self, installer, tmp_path):
        """Zip exceeding 10 MB is rejected before extraction."""
        zip_path = _make_zip(
            tmp_path, name="oversized",
            size_bytes=MAX_ZIP_SIZE + 1024,
        )

        with pytest.raises(PluginInstallError, match="too large"):
            asyncio.run(
                installer.install_from_zip(zip_path)
            )


# ---------------------------------------------------------------------------
# Git install
# ---------------------------------------------------------------------------

class TestInstallGitValid:
    def test_install_git_valid(self, installer, tmp_path):
        """Valid git URL with entry points installs successfully."""
        with patch("subprocess.run",
                   side_effect=_make_git_side_effect("git-plugin")):
            info = asyncio.run(
                installer.install_from_git(
                    "https://github.com/user/git-plugin",
                    update_policy="startup",
                )
            )

        assert info.name == "git-plugin"
        assert info.tier == "notify"
        assert info.status == "installed"

        # Config stored
        cfg_path = installer.config_dir / "git-plugin" / "config.json"
        assert cfg_path.exists()
        cfg = json.loads(cfg_path.read_text())
        assert cfg["update_policy"] == "startup"


class TestInstallGitInvalidUrl:
    def test_install_git_invalid_url(self, installer):
        """Non-https/git URLs are rejected before cloning."""
        with pytest.raises(PluginInstallError, match="Invalid git URL"):
            asyncio.run(
                installer.install_from_git("ftp://bad-protocol.com/repo")
            )

    def test_install_git_bare_name_rejected(self, installer):
        """Bare package names are not valid git URLs."""
        with pytest.raises(PluginInstallError, match="Invalid git URL"):
            asyncio.run(
                installer.install_from_git("chatwire-ntfy")
            )


# ---------------------------------------------------------------------------
# Uninstall
# ---------------------------------------------------------------------------

class TestUninstallWithPurge:
    def test_uninstall_with_purge(self, installer):
        """Uninstall with purge removes the config directory."""
        cfg_dir = installer.config_dir / "purge-me"
        cfg_dir.mkdir()
        (cfg_dir / "config.json").write_text('{"install_source": "git"}')
        (cfg_dir / "state.json").write_text('{"total_runs": 10}')

        with patch("subprocess.run", return_value=_success_run()):
            asyncio.run(
                installer.uninstall("purge-me", purge=True)
            )

        assert not cfg_dir.exists()


class TestUninstallWithoutPurge:
    def test_uninstall_without_purge(self, installer):
        """Uninstall without purge keeps config and state."""
        cfg_dir = installer.config_dir / "keep-me"
        cfg_dir.mkdir()
        (cfg_dir / "config.json").write_text('{"install_source": "pypi"}')

        with patch("subprocess.run", return_value=_success_run()):
            asyncio.run(
                installer.uninstall("keep-me", purge=False)
            )

        assert cfg_dir.exists()
        assert (cfg_dir / "config.json").exists()
