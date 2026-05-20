"""Tests for _run_osascript SSH mode.

Covers:
  - Without CHATWIRE_OSASCRIPT_SSH: command is ["osascript", "-e", script]
  - With CHATWIRE_OSASCRIPT_SSH set: command is prefixed with ssh -o BatchMode=yes <target>
  - BatchMode=yes is present in SSH mode
  - Non-zero returncode raises RuntimeError in both modes
"""
from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest


def _make_proc(returncode=0, stdout="", stderr=""):
    proc = MagicMock()
    proc.returncode = returncode
    proc.stdout = stdout
    proc.stderr = stderr
    return proc


class TestRunOsascriptNativeMode:

    def test_native_command_list(self, monkeypatch):
        """Without env var, command is exactly ['osascript', '-e', script]."""
        monkeypatch.delenv("CHATWIRE_OSASCRIPT_SSH", raising=False)
        from chat_send import _run_osascript

        with patch("chat_send.subprocess.run", return_value=_make_proc()) as mock_run:
            _run_osascript("tell application \"Messages\" to return 1")
            called_cmd = mock_run.call_args[0][0]
            assert called_cmd == ["osascript", "-e", "tell application \"Messages\" to return 1"]

    def test_native_no_ssh_prefix(self, monkeypatch):
        """Without env var, 'ssh' does not appear in the command."""
        monkeypatch.delenv("CHATWIRE_OSASCRIPT_SSH", raising=False)
        from chat_send import _run_osascript

        with patch("chat_send.subprocess.run", return_value=_make_proc()) as mock_run:
            _run_osascript("return 1")
            called_cmd = mock_run.call_args[0][0]
            assert "ssh" not in called_cmd

    def test_native_failure_raises(self, monkeypatch):
        """Non-zero returncode raises RuntimeError in native mode."""
        monkeypatch.delenv("CHATWIRE_OSASCRIPT_SSH", raising=False)
        from chat_send import _run_osascript

        with patch("chat_send.subprocess.run", return_value=_make_proc(returncode=1, stderr="some error")):
            with pytest.raises(RuntimeError, match="osascript failed"):
                _run_osascript("bad script")


class TestRunOsascriptSSHMode:

    def test_ssh_command_list(self, monkeypatch):
        """With env var set, command starts with ssh -o BatchMode=yes <target>."""
        monkeypatch.setenv("CHATWIRE_OSASCRIPT_SSH", "allen@host.docker.internal")
        from chat_send import _run_osascript

        with patch("chat_send.subprocess.run", return_value=_make_proc()) as mock_run:
            _run_osascript("return 1")
            called_cmd = mock_run.call_args[0][0]
            assert called_cmd[0] == "ssh"
            assert "-o" in called_cmd
            assert "BatchMode=yes" in called_cmd
            assert "allen@host.docker.internal" in called_cmd
            assert "osascript" in called_cmd
            assert "-e" in called_cmd
            assert "return 1" in called_cmd

    def test_ssh_batchmode_yes(self, monkeypatch):
        """BatchMode=yes appears immediately after -o in SSH mode."""
        monkeypatch.setenv("CHATWIRE_OSASCRIPT_SSH", "user@machost")
        from chat_send import _run_osascript

        with patch("chat_send.subprocess.run", return_value=_make_proc()) as mock_run:
            _run_osascript("return 1")
            called_cmd = mock_run.call_args[0][0]
            # Find the -o index and check the next element is BatchMode=yes
            o_idx = called_cmd.index("-o")
            assert called_cmd[o_idx + 1] == "BatchMode=yes"

    def test_ssh_target_in_command(self, monkeypatch):
        """The SSH target from env var appears in the command."""
        target = "myuser@192.168.1.5"
        monkeypatch.setenv("CHATWIRE_OSASCRIPT_SSH", target)
        from chat_send import _run_osascript

        with patch("chat_send.subprocess.run", return_value=_make_proc()) as mock_run:
            _run_osascript("return 1")
            called_cmd = mock_run.call_args[0][0]
            assert target in called_cmd

    def test_ssh_script_passed_after_e(self, monkeypatch):
        """The script is passed after 'osascript -e' in SSH mode."""
        monkeypatch.setenv("CHATWIRE_OSASCRIPT_SSH", "user@host")
        from chat_send import _run_osascript

        script = "tell application \"Messages\" to return name"
        with patch("chat_send.subprocess.run", return_value=_make_proc()) as mock_run:
            _run_osascript(script)
            called_cmd = mock_run.call_args[0][0]
            e_idx = called_cmd.index("-e")
            assert called_cmd[e_idx + 1] == script

    def test_ssh_failure_raises(self, monkeypatch):
        """Non-zero returncode raises RuntimeError in SSH mode."""
        monkeypatch.setenv("CHATWIRE_OSASCRIPT_SSH", "user@host")
        from chat_send import _run_osascript

        with patch("chat_send.subprocess.run", return_value=_make_proc(returncode=255, stderr="ssh: connect failed")):
            with pytest.raises(RuntimeError, match="osascript failed"):
                _run_osascript("bad script")

    def test_ssh_no_env_uses_native(self, monkeypatch):
        """Unsetting env var after setting it reverts to native osascript."""
        monkeypatch.setenv("CHATWIRE_OSASCRIPT_SSH", "user@host")
        monkeypatch.delenv("CHATWIRE_OSASCRIPT_SSH")
        from chat_send import _run_osascript

        with patch("chat_send.subprocess.run", return_value=_make_proc()) as mock_run:
            _run_osascript("return 1")
            called_cmd = mock_run.call_args[0][0]
            assert called_cmd[0] == "osascript"
            assert "ssh" not in called_cmd
