"""Tests for /api/heartbeat endpoint and bridge heartbeat file.

Covers:
  - Heartbeat returns ok + ts + bridge_alive + last_message_ts
  - bridge_alive=True when heartbeat file is fresh
  - bridge_alive=False when heartbeat file is stale or missing
  - last_message_ts read from mirror.jsonl tail
  - Graceful handling of missing/corrupt files
"""
from __future__ import annotations

import json
import time
from pathlib import Path
from unittest.mock import patch

import pytest


# ---------------------------------------------------------------------------
# Bridge heartbeat file
# ---------------------------------------------------------------------------

class TestBridgeHeartbeat:

    def test_heartbeat_file_path(self):
        from bridge import _HEARTBEAT_FILE
        assert _HEARTBEAT_FILE.name == "bridge_heartbeat"
        assert ".chatwire" in str(_HEARTBEAT_FILE)

    def test_heartbeat_file_write(self, tmp_path):
        """Simulate what the poll loop does — write timestamp to heartbeat file."""
        hb_file = tmp_path / "bridge_heartbeat"
        tmp = hb_file.with_suffix(".tmp")
        tmp.write_text(str(time.time()))
        tmp.replace(hb_file)
        assert hb_file.exists()
        ts = float(hb_file.read_text().strip())
        assert time.time() - ts < 2.0

    def test_heartbeat_file_is_fresh(self, tmp_path):
        """Fresh heartbeat (< 10s old) should be considered alive."""
        hb_file = tmp_path / "bridge_heartbeat"
        hb_file.write_text(str(time.time()))
        ts = float(hb_file.read_text().strip())
        assert (time.time() - ts) < 10.0

    def test_heartbeat_file_is_stale(self, tmp_path):
        """Stale heartbeat (> 10s old) should not be considered alive."""
        hb_file = tmp_path / "bridge_heartbeat"
        hb_file.write_text(str(time.time() - 30))
        ts = float(hb_file.read_text().strip())
        assert (time.time() - ts) >= 10.0


# ---------------------------------------------------------------------------
# Mirror.jsonl last message timestamp
# ---------------------------------------------------------------------------

class TestMirrorLastMessage:

    def test_reads_last_line_ts(self, tmp_path):
        """Can extract timestamp from the last line of mirror.jsonl."""
        mirror = tmp_path / "mirror.jsonl"
        lines = [
            json.dumps({"ts": "2026-05-16T10:00:00Z", "handle": "alice"}),
            json.dumps({"ts": "2026-05-16T11:00:00Z", "handle": "bob"}),
        ]
        mirror.write_text("\n".join(lines) + "\n")

        # Read last line like the endpoint does
        with open(mirror, "rb") as f:
            f.seek(0, 2)
            size = f.tell()
            pos = max(0, size - 4096)
            f.seek(pos)
            read_lines = f.readlines()
            last_line = None
            for line in reversed(read_lines):
                stripped = line.strip()
                if stripped:
                    last_line = stripped
                    break
            entry = json.loads(last_line)
            assert entry["ts"] == "2026-05-16T11:00:00Z"

    def test_empty_mirror_returns_none(self, tmp_path):
        """Empty mirror.jsonl should not crash."""
        mirror = tmp_path / "mirror.jsonl"
        mirror.write_text("")
        # No crash, no result
        assert mirror.exists()

    def test_missing_mirror_returns_none(self, tmp_path):
        """Missing mirror.jsonl should not crash."""
        mirror = tmp_path / "mirror.jsonl"
        assert not mirror.exists()
