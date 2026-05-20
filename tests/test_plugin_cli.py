"""Tests for CLI plugin subcommands — detect_install_source + list/install/remove.

Strategy:
  - Test detect_install_source directly (no subprocess).
  - Test plugin list/install/remove by invoking the PluginInstaller with
    mocked subprocess calls. The CLI subcommands don't exist yet in
    chatwire_cli.py, so we test the detect_install_source utility and
    the PluginInstaller methods that the CLI will delegate to.
"""
from __future__ import annotations

import asyncio
import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from web.plugin_installer import (
    PluginInstaller,
    detect_install_source,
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


def _make_pyproject(path: Path, *, name: str = "test-plugin") -> None:
    (path / "pyproject.toml").write_text(
        f'[project]\nname = "{name}"\nversion = "0.1.0"\n\n'
        f'[project.entry-points."chatwire.integrations"]\n'
        f'test = "{name}:Integration"\n'
    )


# ---------------------------------------------------------------------------
# CLI source detection
# ---------------------------------------------------------------------------

class TestPluginInstallDetectsZip:
    def test_plugin_install_detects_zip(self):
        """CLI auto-detects .zip files."""
        assert detect_install_source("/tmp/my-plugin.zip") == "zip"
        assert detect_install_source("plugin.zip") == "zip"


class TestPluginInstallDetectsGit:
    def test_plugin_install_detects_git(self):
        """CLI auto-detects git URLs."""
        assert detect_install_source("https://github.com/user/repo") == "git"
        assert detect_install_source("git://github.com/user/repo.git") == "git"

    def test_file_url_detected_as_git(self):
        assert detect_install_source("file:///local/repo") == "git"


# ---------------------------------------------------------------------------
# Plugin list (empty and with plugins)
# ---------------------------------------------------------------------------

class TestPluginListEmpty:
    def test_plugin_list_empty(self, installer):
        """List returns no git plugins when config dir has no plugin subdirs."""
        # config_dir exists but is empty
        assert installer.config_dir.exists()
        # No subdirectories with config.json → update_git_plugins returns []
        result = asyncio.run(
            installer.update_git_plugins()
        )
        assert result == []


class TestPluginListWithPlugins:
    def test_plugin_list_with_plugins(self, installer):
        """List returns git plugins that have config with install_source=git."""
        # Create a git-installed plugin config
        plugin_dir = installer.config_dir / "my-git-plugin"
        plugin_dir.mkdir()
        (plugin_dir / "config.json").write_text(json.dumps({
            "install_source": "git",
            "install_url": "https://github.com/user/my-git-plugin",
            "update_policy": "startup",
        }))

        # Also create a non-git plugin (should be skipped)
        other_dir = installer.config_dir / "pypi-plugin"
        other_dir.mkdir()
        (other_dir / "config.json").write_text(json.dumps({
            "install_source": "pypi",
        }))

        with patch("subprocess.run") as mock_run:
            def side_effect(cmd, **kwargs):
                if cmd[0] == "git":
                    clone_target = Path(cmd[-1])
                    clone_target.mkdir(parents=True, exist_ok=True)
                    _make_pyproject(clone_target, name="my-git-plugin")
                    return _success_run()
                return _success_run()

            mock_run.side_effect = side_effect

            result = asyncio.run(
                installer.update_git_plugins()
            )

        # Only the git plugin with non-manual policy should be updated
        assert len(result) == 1
        assert result[0].name == "my-git-plugin"

    def test_manual_policy_skipped(self, installer):
        """Git plugins with manual update policy are not auto-updated."""
        plugin_dir = installer.config_dir / "manual-plugin"
        plugin_dir.mkdir()
        (plugin_dir / "config.json").write_text(json.dumps({
            "install_source": "git",
            "install_url": "https://github.com/user/manual-plugin",
            "update_policy": "manual",
        }))

        with patch("subprocess.run"):
            result = asyncio.run(
                installer.update_git_plugins()
            )

        assert result == []


# ---------------------------------------------------------------------------
# Plugin remove
# ---------------------------------------------------------------------------

class TestPluginRemove:
    def test_plugin_remove(self, installer):
        """Remove uninstalls the package and optionally purges config."""
        cfg_dir = installer.config_dir / "removable"
        cfg_dir.mkdir()
        (cfg_dir / "config.json").write_text('{"key": 1}')

        with patch("subprocess.run", return_value=_success_run()):
            asyncio.run(
                installer.uninstall("removable", purge=True)
            )

        assert not cfg_dir.exists()

    def test_plugin_remove_without_purge(self, installer):
        """Remove without purge keeps config dir."""
        cfg_dir = installer.config_dir / "keepme"
        cfg_dir.mkdir()
        (cfg_dir / "config.json").write_text('{"key": 1}')

        with patch("subprocess.run", return_value=_success_run()):
            asyncio.run(
                installer.uninstall("keepme", purge=False)
            )

        assert cfg_dir.exists()
