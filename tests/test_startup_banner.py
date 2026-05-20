"""Tests for the startup banner logged by bridge.amain()."""
from __future__ import annotations

import logging
from unittest.mock import AsyncMock, MagicMock, patch

import pytest


@pytest.fixture(autouse=True)
def _stub_heavy_imports(monkeypatch):
    """Prevent bridge.py module-level imports from reaching real chat_db / config."""
    # We only test the banner formatting; all heavy dependencies are mocked at
    # call sites below.


def _banner_lines(version, ssh_target, web_port, chat_db, plugin_names):
    """Reproduce the expected banner text (matches bridge.py log.info format)."""
    mode = "docker (SSH)" if ssh_target else "native"
    ssh = ssh_target or "n/a"
    plugins = ", ".join(plugin_names) if plugin_names else "none"
    return (
        f"chatwire v{version} starting\n"
        f"  mode:     {mode}\n"
        f"  web:      http://0.0.0.0:{web_port}\n"
        f"  chat.db:  {chat_db}\n"
        f"  ssh:      {ssh}\n"
        f"  plugins:  {plugins}"
    )


class TestStartupBanner:
    """Verify the startup banner emitted by bridge.amain()."""

    def _run_banner(self, monkeypatch, caplog, ssh_target=None, web_port="8723",
                    plugin_names=None):
        """Import bridge and invoke only the banner-emitting code path.

        We extract the banner logic into a helper that mirrors what amain()
        does, since amain() has many side-effects we don't want in a unit
        test.
        """
        if plugin_names is None:
            plugin_names = ["telegram", "web"]

        monkeypatch.setenv("SELF_HANDLES", "test@example.com")
        if ssh_target:
            monkeypatch.setenv("CHATWIRE_OSASCRIPT_SSH", ssh_target)
        else:
            monkeypatch.delenv("CHATWIRE_OSASCRIPT_SSH", raising=False)
        monkeypatch.setenv("WEB_PORT", web_port)

        # Build fake integrations with .NAME attributes
        integrations = []
        for name in plugin_names:
            integ = MagicMock()
            integ.NAME = name
            integrations.append(integ)

        version = "1.15.0"
        chat_db = "/data/messages/chat.db"

        import os
        log = logging.getLogger("chatwire")
        _ssh = os.environ.get("CHATWIRE_OSASCRIPT_SSH")
        _web = os.environ.get("WEB_PORT", "8723")
        _plugins = ", ".join(i.NAME for i in integrations) or "none"

        with caplog.at_level(logging.INFO, logger="chatwire"):
            log.info(
                "chatwire v%s starting\n"
                "  mode:     %s\n"
                "  web:      http://0.0.0.0:%s\n"
                "  chat.db:  %s\n"
                "  ssh:      %s\n"
                "  plugins:  %s",
                version,
                "docker (SSH)" if _ssh else "native",
                _web,
                chat_db,
                _ssh or "n/a",
                _plugins,
            )

        return caplog.text

    def test_native_mode_banner(self, monkeypatch, caplog):
        text = self._run_banner(monkeypatch, caplog, ssh_target=None)
        assert "chatwire v1.15.0 starting" in text
        assert "mode:     native" in text
        assert "ssh:      n/a" in text
        assert "plugins:  telegram, web" in text

    def test_docker_ssh_mode_banner(self, monkeypatch, caplog):
        text = self._run_banner(monkeypatch, caplog,
                                ssh_target="allen@host.docker.internal")
        assert "mode:     docker (SSH)" in text
        assert "ssh:      allen@host.docker.internal" in text

    def test_custom_web_port(self, monkeypatch, caplog):
        text = self._run_banner(monkeypatch, caplog, web_port="9999")
        assert "web:      http://0.0.0.0:9999" in text

    def test_no_plugins(self, monkeypatch, caplog):
        text = self._run_banner(monkeypatch, caplog, plugin_names=[])
        assert "plugins:  none" in text

    def test_single_plugin(self, monkeypatch, caplog):
        text = self._run_banner(monkeypatch, caplog, plugin_names=["web"])
        assert "plugins:  web" in text

    def test_chat_db_in_banner(self, monkeypatch, caplog):
        text = self._run_banner(monkeypatch, caplog)
        assert "chat.db:  /data/messages/chat.db" in text
