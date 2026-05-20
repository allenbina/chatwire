"""Tests for web/plugin_installer.py — install from zip, git, PyPI.

Strategy:
  - Use tmp_path for hermetic venv_path and config_dir.
  - Mock subprocess.run so tests never call pip or git.
  - Test _validate_package with real temp directories.
  - Test detect_install_source for classification.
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
    detect_install_source,
)


# ---------------------------------------------------------------------------
# Fixture: PluginInstaller with tmp dirs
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


def _make_pyproject(path: Path, *, name: str = "test-plugin",
                    entry_points: bool = True) -> None:
    """Write a minimal pyproject.toml with optional chatwire entry points."""
    lines = [
        '[project]',
        f'name = "{name}"',
        'version = "0.1.0"',
    ]
    if entry_points:
        lines.extend([
            '',
            '[project.entry-points."chatwire.integrations"]',
            f'test = "{name}:TestIntegration"',
        ])
    (path / "pyproject.toml").write_text("\n".join(lines))


def _make_zip(tmp_path: Path, *, name: str = "test-plugin",
              entry_points: bool = True, size_bytes: int = 0) -> Path:
    """Create a zip file containing a valid (or invalid) plugin package."""
    pkg_dir = tmp_path / "pkg_src"
    pkg_dir.mkdir(exist_ok=True)
    _make_pyproject(pkg_dir, name=name, entry_points=entry_points)
    (pkg_dir / "__init__.py").write_text("")

    zip_path = tmp_path / f"{name}.zip"
    with zipfile.ZipFile(zip_path, "w") as zf:
        for f in pkg_dir.rglob("*"):
            zf.write(f, f.relative_to(pkg_dir))

    # If caller wants an oversized zip, pad it.
    if size_bytes > 0:
        with open(zip_path, "ab") as f:
            current = zip_path.stat().st_size
            if size_bytes > current:
                f.write(b"\x00" * (size_bytes - current))

    return zip_path


def _success_result():
    """Return a mock subprocess.CompletedProcess for success."""
    r = MagicMock()
    r.returncode = 0
    r.stdout = ""
    r.stderr = ""
    return r


def _fail_result(msg: str = "error"):
    r = MagicMock()
    r.returncode = 1
    r.stdout = ""
    r.stderr = msg
    return r


# ---------------------------------------------------------------------------
# _validate_package
# ---------------------------------------------------------------------------

class TestValidatePackage:
    def test_validate_package_with_entry_points(self, installer, tmp_path):
        """Valid package with pyproject.toml + chatwire entry points passes."""
        pkg_dir = tmp_path / "valid_pkg"
        pkg_dir.mkdir()
        _make_pyproject(pkg_dir, name="my-plugin", entry_points=True)

        meta = installer._validate_package(pkg_dir)
        assert meta["name"] == "my-plugin"

    def test_validate_package_no_entry_points_fails(self, installer, tmp_path):
        """Package without chatwire entry points is rejected."""
        pkg_dir = tmp_path / "no_ep_pkg"
        pkg_dir.mkdir()
        _make_pyproject(pkg_dir, name="no-ep", entry_points=False)

        with pytest.raises(PluginInstallError, match="entry point"):
            installer._validate_package(pkg_dir)

    def test_validate_package_no_pyproject_fails(self, installer, tmp_path):
        """Package without pyproject.toml or setup.py is rejected."""
        pkg_dir = tmp_path / "bare_pkg"
        pkg_dir.mkdir()
        (pkg_dir / "README.md").write_text("nothing here")

        with pytest.raises(PluginInstallError, match="pyproject.toml or setup.py"):
            installer._validate_package(pkg_dir)

    def test_validate_package_with_setup_py(self, installer, tmp_path):
        """Package with setup.py declaring chatwire entry points passes."""
        pkg_dir = tmp_path / "setup_pkg"
        pkg_dir.mkdir()
        (pkg_dir / "setup.py").write_text(
            'from setuptools import setup\n'
            'setup(entry_points={"chatwire.integrations": ["x=x:X"]})\n'
        )
        meta = installer._validate_package(pkg_dir)
        assert "name" in meta


# ---------------------------------------------------------------------------
# detect_install_source
# ---------------------------------------------------------------------------

class TestInstallSourceDetection:
    def test_zip_extension(self):
        assert detect_install_source("plugin.zip") == "zip"

    def test_zip_path(self):
        assert detect_install_source("/tmp/my-plugin.zip") == "zip"

    def test_https_url(self):
        assert detect_install_source("https://github.com/user/repo") == "git"

    def test_git_protocol(self):
        assert detect_install_source("git://github.com/user/repo") == "git"

    def test_file_url(self):
        assert detect_install_source("file:///path/to/repo") == "git"

    def test_bare_name_is_pypi(self):
        assert detect_install_source("chatwire-ntfy") == "pypi"

    def test_bare_name_with_version(self):
        assert detect_install_source("chatwire-ntfy==1.0.0") == "pypi"


# ---------------------------------------------------------------------------
# install_from_git — update policy stored
# ---------------------------------------------------------------------------

class TestGitUpdatePolicyStored:
    def test_git_update_policy_stored(self, installer, tmp_path):
        """Git install stores url + update_policy in plugin config."""
        pkg_dir = tmp_path / "git_pkg"
        pkg_dir.mkdir()
        _make_pyproject(pkg_dir, name="git-plugin", entry_points=True)

        with patch("subprocess.run") as mock_run:
            # First call: git clone — create the package in the clone dir
            def side_effect(cmd, **kwargs):
                if cmd[0] == "git":
                    # Simulate clone by copying files to the target dir
                    clone_target = Path(cmd[-1])
                    clone_target.mkdir(parents=True, exist_ok=True)
                    _make_pyproject(clone_target, name="git-plugin",
                                    entry_points=True)
                    return _success_result()
                else:
                    return _success_result()

            mock_run.side_effect = side_effect

            info = asyncio.run(
                installer.install_from_git(
                    "https://github.com/user/git-plugin",
                    update_policy="daily",
                )
            )

        assert info.name == "git-plugin"

        # Check config was written
        cfg_path = installer.config_dir / "git-plugin" / "config.json"
        assert cfg_path.exists()
        cfg = json.loads(cfg_path.read_text())
        assert cfg["install_source"] == "git"
        assert cfg["install_url"] == "https://github.com/user/git-plugin"
        assert cfg["update_policy"] == "daily"
        assert "installed_at" in cfg


# ---------------------------------------------------------------------------
# uninstall
# ---------------------------------------------------------------------------

class TestUninstall:
    def test_uninstall_removes_package(self, installer):
        """Uninstall calls pip uninstall for the package."""
        with patch("subprocess.run", return_value=_success_result()) as mock_run:
            asyncio.run(
                installer.uninstall("test-plugin")
            )

        # Verify pip uninstall was called
        call_args = mock_run.call_args
        cmd = call_args[0][0]
        assert "uninstall" in cmd
        assert "-y" in cmd
        assert "test-plugin" in cmd

    def test_uninstall_purge_removes_config(self, installer):
        """Uninstall with purge=True removes the config directory."""
        # Create a config dir for the plugin
        cfg_dir = installer.config_dir / "my-plugin"
        cfg_dir.mkdir(parents=True)
        (cfg_dir / "config.json").write_text('{"key": "val"}')
        (cfg_dir / "state.json").write_text('{"total_runs": 5}')
        assert cfg_dir.exists()

        with patch("subprocess.run", return_value=_success_result()):
            asyncio.run(
                installer.uninstall("my-plugin", purge=True)
            )

        assert not cfg_dir.exists()

    def test_uninstall_no_purge_keeps_config(self, installer):
        """Uninstall without purge keeps the config directory."""
        cfg_dir = installer.config_dir / "keep-plugin"
        cfg_dir.mkdir(parents=True)
        (cfg_dir / "config.json").write_text('{"key": "val"}')

        with patch("subprocess.run", return_value=_success_result()):
            asyncio.run(
                installer.uninstall("keep-plugin", purge=False)
            )

        assert cfg_dir.exists()


# ---------------------------------------------------------------------------
# Zip max size enforcement
# ---------------------------------------------------------------------------

class TestZipMaxSize:
    def test_zip_max_size_enforced(self, installer, tmp_path):
        """Zip files larger than MAX_ZIP_SIZE (10 MB) are rejected."""
        zip_path = _make_zip(
            tmp_path, name="big-plugin",
            size_bytes=MAX_ZIP_SIZE + 1,
        )

        with pytest.raises(PluginInstallError, match="too large"):
            asyncio.run(
                installer.install_from_zip(zip_path)
            )

    def test_zip_under_limit_accepted(self, installer, tmp_path):
        """Zip files under the limit are accepted (validation continues)."""
        zip_path = _make_zip(tmp_path, name="small-plugin")
        assert zip_path.stat().st_size < MAX_ZIP_SIZE

        with patch("subprocess.run", return_value=_success_result()):
            info = asyncio.run(
                installer.install_from_zip(zip_path)
            )
        assert info.name == "small-plugin"
        assert info.tier == "notify"
