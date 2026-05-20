"""Tests for install-method detection and duplicate-install checking.

Covers:
  - detect_install_method() returns correct method for each venv path pattern
  - check_duplicate_installs() finds duplicates on PATH
  - check_duplicate_installs() excludes current binary
  - check_duplicate_installs() returns empty list when no duplicates
  - UNINSTALL_COMMANDS and UPGRADE_COMMANDS have entries for all methods
"""
from __future__ import annotations

import os
import stat
import sys
from unittest.mock import patch

import pytest

from chatwire_cli import (
    UNINSTALL_COMMANDS,
    UPGRADE_COMMANDS,
    check_duplicate_installs,
    detect_install_method,
)


# ---------------------------------------------------------------------------
# detect_install_method
# ---------------------------------------------------------------------------

class TestDetectInstallMethod:

    def test_pipx_unix(self):
        with patch.object(sys, "executable", "/home/user/.local/pipx/venvs/chatwire/bin/python"):
            assert detect_install_method() == "pipx"

    def test_pipx_windows(self):
        with patch.object(sys, "executable", "C:\\Users\\user\\pipx\\venvs\\chatwire\\python.exe"):
            assert detect_install_method() == "pipx"

    def test_uv_tools(self):
        with patch.object(sys, "executable", "/home/user/.local/share/uv/tools/chatwire/bin/python"):
            assert detect_install_method() == "uv"

    def test_uv_tools_alt_path(self):
        with patch.object(sys, "executable", "/opt/uv/tools/chatwire/bin/python3"):
            assert detect_install_method() == "uv"

    def test_brew_cellar(self):
        with patch.object(sys, "executable", "/usr/local/Cellar/python@3.13/3.13.0/bin/python3"):
            assert detect_install_method() == "brew"

    def test_brew_homebrew_path(self):
        with patch.object(sys, "executable", "/opt/homebrew/bin/python3"):
            assert detect_install_method() == "brew"

    def test_standalone_pyapp(self):
        with patch.object(sys, "executable", "/usr/local/bin/python3"):
            with patch.dict(os.environ, {"PYAPP": "1"}):
                assert detect_install_method() == "standalone"

    def test_dev_fallback(self):
        with patch.object(sys, "executable", "/home/user/git/chatwire-dev/venv/bin/python"):
            with patch.dict(os.environ, {}, clear=True):
                assert detect_install_method() == "dev"

    def test_dev_when_no_markers(self):
        with patch.object(sys, "executable", "/usr/bin/python3"):
            with patch.dict(os.environ, {}, clear=True):
                assert detect_install_method() == "dev"


# ---------------------------------------------------------------------------
# check_duplicate_installs
# ---------------------------------------------------------------------------

class TestCheckDuplicateInstalls:

    def test_no_duplicates_returns_empty(self, tmp_path):
        """No chatwire on PATH → empty list."""
        with patch.dict(os.environ, {"PATH": str(tmp_path)}):
            with patch("chatwire_cli.shutil.which", return_value=None):
                assert check_duplicate_installs() == []

    def test_finds_duplicate(self, tmp_path):
        """Two chatwire binaries on PATH, one is current → returns the other."""
        dir_a = tmp_path / "a"
        dir_b = tmp_path / "b"
        dir_a.mkdir()
        dir_b.mkdir()

        bin_a = dir_a / "chatwire"
        bin_b = dir_b / "chatwire"
        bin_a.write_text("#!/bin/sh\n")
        bin_b.write_text("#!/bin/sh\n")
        bin_a.chmod(bin_a.stat().st_mode | stat.S_IEXEC)
        bin_b.chmod(bin_b.stat().st_mode | stat.S_IEXEC)

        path_str = str(dir_a) + os.pathsep + str(dir_b)
        with patch.dict(os.environ, {"PATH": path_str}):
            with patch("chatwire_cli.shutil.which", return_value=str(bin_a)):
                dupes = check_duplicate_installs()
                assert len(dupes) == 1
                assert str(dir_b) in dupes[0]

    def test_excludes_current(self, tmp_path):
        """Only one chatwire on PATH and it's the current one → no duplicates."""
        dir_a = tmp_path / "a"
        dir_a.mkdir()
        bin_a = dir_a / "chatwire"
        bin_a.write_text("#!/bin/sh\n")
        bin_a.chmod(bin_a.stat().st_mode | stat.S_IEXEC)

        with patch.dict(os.environ, {"PATH": str(dir_a)}):
            with patch("chatwire_cli.shutil.which", return_value=str(bin_a)):
                assert check_duplicate_installs() == []

    def test_no_path_env(self):
        """PATH env not set → empty list, no crash."""
        with patch.dict(os.environ, {}, clear=True):
            with patch("chatwire_cli.shutil.which", return_value=None):
                assert check_duplicate_installs() == []


# ---------------------------------------------------------------------------
# Command maps
# ---------------------------------------------------------------------------

class TestCommandMaps:

    def test_uninstall_commands_has_all_methods(self):
        for method in ("pipx", "uv", "brew", "standalone", "dev"):
            assert method in UNINSTALL_COMMANDS

    def test_upgrade_commands_has_all_methods(self):
        for method in ("pipx", "uv", "brew", "standalone", "dev"):
            assert method in UPGRADE_COMMANDS

    def test_uninstall_commands_are_strings(self):
        for cmd in UNINSTALL_COMMANDS.values():
            assert isinstance(cmd, str)
            assert len(cmd) > 0
