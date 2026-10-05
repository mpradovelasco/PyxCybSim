"""L1 cache lifecycle tests; no service or network access."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import sqlite3
import pytest
from core.llm.cache import CacheRecord, DiskCache

pytestmark = pytest.mark.sandbox


def record(text="answer"):
    return CacheRecord("local", "m", text, {})


def test_lazy_versioned_cache_preserves_legacy(tmp_path):
    legacy = tmp_path / "old.json"
    legacy.write_text("legacy")
    cache = DiskCache(tmp_path)
    assert not cache.path.exists()
    assert cache.get("missing") is None
    cache.set("new", record())
    assert cache.get("new") == record()
    cache.clear()
    assert cache.get("new") is None
    assert legacy.read_text() == "legacy"


def test_ttl_quota_and_scoped_clear(tmp_path):
    now = [10.0]
    cache = DiskCache(tmp_path, clock=lambda: now[0], ttl_s=5, quota_bytes=180)
    embed = DiskCache(tmp_path, scope="embedding")
    cache.set("one", record("a" * 40))
    now[0] = 11
    cache.set("two", record("b" * 40))
    assert cache.get("one") is None
    assert cache.get("two")
    cache.set("large", record("c" * 1000))
    assert cache.get("large") is None
    embed.set("vector", record("[1,2]"))
    cache.clear_key("two")
    assert embed.get("vector")
    cache.set("expiry", record())
    now[0] = 17
    assert cache.get("expiry") is None
    cache.clear()
    assert embed.get("vector")


def test_concurrent_complete_records_and_quota(tmp_path):
    cache = DiskCache(tmp_path, quota_bytes=3000)
    def write(i):
        cache.set(str(i % 5), record(str(i) * 80))
        hit = cache.get(str(i % 5))
        assert hit is None or hit.text.isdigit()
    with ThreadPoolExecutor(max_workers=8) as executor:
        list(executor.map(write, range(80)))
    with sqlite3.connect(cache.path) as conn:
        assert conn.execute("SELECT SUM(size) FROM records").fetchone()[0] <= 3000
        assert conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"


def test_corrupt_record_is_miss_and_corrupt_database_retained(tmp_path):
    cache = DiskCache(tmp_path)
    cache.set("k", record())
    with sqlite3.connect(cache.path) as conn:
        conn.execute("UPDATE records SET payload='not JSON'")
    assert cache.get("k") is None
    assert "cache_unavailable_or_corrupt" in cache.diagnostics
    cache.path.write_bytes(b"broken sqlite")
    assert cache.get("k") is None
    cache.set("k", record())
    assert cache.path.read_bytes() == b"broken sqlite"


def test_readonly_storage_reports_no_fallback(tmp_path, monkeypatch):
    cache = DiskCache(tmp_path / "absent")
    def denied(*a, **k):
        raise PermissionError("synthetic")
    monkeypatch.setattr(type(tmp_path), "mkdir", denied)
    cache.set("k", record())
    assert cache.diagnostics == ["cache_storage_unavailable"]
    assert not cache.path.exists()


def test_key_semantics_and_unknown_schema(tmp_path):
    assert DiskCache.make_key({"endpoint": "a", "task": "query"}) != DiskCache.make_key({"endpoint": "b", "task": "query"})
    cache = DiskCache(tmp_path)
    cache.set("k", record())
    with sqlite3.connect(cache.path) as conn:
        conn.execute("PRAGMA user_version=99")
    assert cache.get("k") is None


def test_aborted_transaction_cannot_leave_partial_payload(tmp_path):
    cache = DiskCache(tmp_path)
    def cancelled():
        raise RuntimeError("cancelled")
    with pytest.raises(RuntimeError):
        cache.set("partial", record(), before_commit=cancelled)
    assert cache.get("partial") is None


def test_explicit_corrupt_clear_recovers_only_selected_scope(tmp_path):
    cache = DiskCache(tmp_path)
    cache.set("key", record())
    cache.path.write_bytes(b"broken")
    cache.clear()
    cache.set("recovered", record())
    assert cache.get("recovered")
    assert (cache.cache_dir / ".gitignore").read_text().startswith("*")


def test_sqlite_lock_wait_obeys_operation_budget_and_rolls_back(tmp_path, monkeypatch):
    import core.llm.cache as cache_module
    from types import SimpleNamespace
    cache = DiskCache(tmp_path)
    cache.set("old", record())
    writer = cache._connect(timeout_s=0)
    locker = sqlite3.connect(cache.path)
    locker.execute("BEGIN IMMEDIATE")
    monkeypatch.setattr(cache, "_connect", lambda **kw: writer)
    now = [0.0]
    def tick(seconds):
        now[0] += seconds
    monkeypatch.setattr(cache_module, "time", SimpleNamespace(monotonic=lambda: now[0], sleep=tick))
    try:
        with pytest.raises(TimeoutError, match="deadline"):
            cache.set("new", record(), remaining_s=lambda: .025 - now[0])
        assert now[0] <= .025
    finally:
        locker.rollback()
        locker.close()
    check = DiskCache(tmp_path)
    assert check.get("new") is None and check.get("old") == record()


def test_quota_skip_still_runs_terminal_guard(tmp_path):
    cache = DiskCache(tmp_path, quota_bytes=1)
    calls = []
    def terminal():
        calls.append(1)
        if len(calls) == 2:
            raise RuntimeError("cancelled")
    with pytest.raises(RuntimeError, match="cancelled"):
        cache.set("new", record(), before_commit=terminal)
    assert not cache.path.exists()


@pytest.mark.parametrize("terminal", ["cancelled", "total_deadline_exceeded"])
def test_set_internal_postcommit_guard_survives_locked_cleanup(tmp_path, monkeypatch, terminal):
    cache = DiskCache(tmp_path)
    cache.set("unrelated", record("keep"))
    original = cache._connect
    lockers = []
    committed = [False]
    terminal_error = RuntimeError(terminal)
    class Connection:
        def __init__(self, conn):
            self.conn = conn
        def __getattr__(self, name):
            return getattr(self.conn, name)
        def commit(self):
            self.conn.commit()
            committed[0] = True
            locker = sqlite3.connect(cache.path, timeout=0)
            locker.execute("BEGIN IMMEDIATE")
            lockers.append(locker)
    def connect(**kwargs):
        conn = original(**kwargs)
        return Connection(conn) if kwargs.get("create") else conn
    monkeypatch.setattr(cache, "_connect", connect)
    def guard():
        if committed[0]:
            raise terminal_error
    import time
    started = time.perf_counter()
    try:
        with pytest.raises(RuntimeError) as caught:
            cache.set("failed", record(), before_commit=guard,
                      remaining_s=lambda: 0 if committed[0] and terminal == "total_deadline_exceeded" else 1)
        assert caught.value is terminal_error
        assert time.perf_counter() - started < 1
        fresh = DiskCache(tmp_path)
        assert fresh.get("failed") is None and fresh.get("unrelated") == record("keep")
        with sqlite3.connect(cache.path) as conn:
            row = conn.execute("SELECT write_id,completed FROM records WHERE key='failed'").fetchone()
        assert row[1] == 0
        from core.llm.cache import CacheWrite
        pending = CacheWrite("failed", row[0])
        assert not fresh.discard_write(pending)
    finally:
        for locker in lockers:
            locker.rollback()
            locker.close()
    assert fresh.get("failed") is None
    assert fresh.discard_write(pending)
    assert fresh.get("unrelated") == record("keep")


def test_old_pending_write_cannot_invalidate_same_payload_replacement(tmp_path):
    cache = DiskCache(tmp_path)
    cache.set("unrelated", record("keep"))
    payload = record("identical")
    old = cache.set("same-key", payload, defer_completion=True)
    locker = sqlite3.connect(cache.path, timeout=0)
    locker.execute("BEGIN IMMEDIATE")
    try:
        assert not cache.discard_write(old)
        assert cache.get("same-key") is None
    finally:
        locker.rollback()
        locker.close()
    newer = DiskCache(tmp_path)
    new = newer.set("same-key", payload)
    assert old.write_id != new.write_id
    assert cache.discard_write(old)
    assert not cache.complete_write(old)
    assert newer.get("same-key") == payload
    assert newer.get("unrelated") == record("keep")


def test_publication_contention_leaves_pending_not_replayable(tmp_path):
    cache = DiskCache(tmp_path)
    write = cache.set("pending", record(), defer_completion=True)
    locker = sqlite3.connect(cache.path, timeout=0)
    locker.execute("BEGIN IMMEDIATE")
    try:
        assert not cache.complete_write(write)
        assert DiskCache(tmp_path).get("pending") is None
    finally:
        locker.rollback()
        locker.close()
    assert cache.discard_write(write)
    assert cache.get("pending") is None


def test_v3_records_are_not_imported_as_completed_v4(tmp_path):
    legacy = tmp_path / "llm-v3" / "generation"
    legacy.mkdir(parents=True)
    (legacy / "cache.sqlite3").write_bytes(b"retained old cache")
    cache = DiskCache(tmp_path)
    assert cache.SCHEMA == 4 and cache.get("old") is None
    cache.set("new", record())
    cache.clear()
    assert (legacy / "cache.sqlite3").read_bytes() == b"retained old cache"
