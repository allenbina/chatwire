"""Thread safety stress tests for SQLite-backed modules.

Spawns concurrent threads to exercise read_state functions simultaneously,
verifying no exceptions are raised and data integrity is preserved after
concurrent writes.
"""
from __future__ import annotations

import threading
import time
from pathlib import Path
from unittest.mock import patch


def test_read_state_concurrent(tmp_path: Path) -> None:
    """10 concurrent threads calling mark_seen + get_all_last_seen for 2s.

    Asserts:
    - No exceptions raised by any thread
    - All marks are present in the DB after the run
    """
    db_path = tmp_path / "read_state.db"

    import read_state

    errors: list[Exception] = []
    # Track every (conv_id, rowid) written by each thread so we can verify later.
    written: list[tuple[str, int]] = []
    written_lock = threading.Lock()

    def worker(thread_id: int, stop_event: threading.Event) -> None:
        base_rowid = thread_id * 1000
        iteration = 0
        while not stop_event.is_set():
            conv_id = f"thread-{thread_id}-conv-{iteration % 5}"
            rowid = base_rowid + iteration
            try:
                read_state.mark_seen(conv_id, f"iface-{thread_id}", rowid)
                read_state.get_all_last_seen()
                with written_lock:
                    written.append((conv_id, rowid))
            except Exception as exc:
                errors.append(exc)
            iteration += 1

    # Patch the DB path to use tmp_path so tests don't touch ~/.chatwire/
    with patch.object(read_state, "DB_PATH", db_path):
        # Reset module-level connection so it picks up the patched path
        read_state._db = None

        stop = threading.Event()
        threads = [
            threading.Thread(target=worker, args=(i, stop), daemon=True)
            for i in range(10)
        ]
        for t in threads:
            t.start()

        time.sleep(2)
        stop.set()

        for t in threads:
            t.join(timeout=5)

    assert not errors, f"Thread errors: {errors}"

    # Verify data integrity: every written (conv_id, rowid) should have left a
    # mark such that get_all_last_seen()[conv_id] >= rowid (last-write-wins).
    all_seen = read_state.get_all_last_seen()
    for conv_id, rowid in written:
        assert conv_id in all_seen, f"conv_id {conv_id!r} missing from read_state DB"
        assert all_seen[conv_id] >= rowid, (
            f"Expected {conv_id!r} >= {rowid}, got {all_seen[conv_id]}"
        )
