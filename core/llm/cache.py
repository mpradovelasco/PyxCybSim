"""Opt-in plaintext cache, isolated from legacy JSON and transactionally bounded."""
from __future__ import annotations

import hashlib
import json
import math
import sqlite3
import time
import uuid
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class CacheRecord:
    provider: str
    model: str
    text: str
    meta: dict[str, Any]


@dataclass
class CacheWrite:
    """Identity of a committed but not yet replayable write."""
    key: str
    write_id: str
    invalidated: bool = False


class DiskCache:
    SCHEMA = 4

    def __init__(self, cache_dir: Path, *, ttl_s=86400.0, quota_bytes=32 * 1024 * 1024,
                 scope="generation", clock=time.time):
        if scope not in {"generation", "embedding", "index"}:
            raise ValueError("unknown cache scope")
        if not math.isfinite(ttl_s) or ttl_s <= 0 or type(quota_bytes) is not int or quota_bytes <= 0:
            raise ValueError("positive TTL and quota required")
        self.cache_dir = Path(cache_dir).absolute() / f"llm-v{self.SCHEMA}" / scope
        self.path = self.cache_dir / "cache.sqlite3"
        self.ttl_s, self.quota_bytes, self.clock = ttl_s, quota_bytes, clock
        self.diagnostics: list[str] = []

    @staticmethod
    def make_key(payload: dict[str, Any]) -> str:
        return hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False,
                                         separators=(",", ":"), allow_nan=False).encode()).hexdigest()

    def _connect(self, *, create=False, timeout_s=2.0):
        if self.cache_dir.resolve() != self.cache_dir or self.path.resolve() != self.path:
            raise OSError("linked cache location forbidden")
        if create:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            ignore = self.cache_dir / ".gitignore"
            if not ignore.exists():
                try:
                    with ignore.open("x", encoding="utf-8") as stream:
                        stream.write("*\n!.gitignore\n")
                except FileExistsError:
                    pass
        elif not self.path.is_file():
            return None
        conn = sqlite3.connect(self.path, timeout=timeout_s)
        try:
            version = conn.execute("PRAGMA user_version").fetchone()[0]
            if version not in (0, self.SCHEMA):
                raise sqlite3.DatabaseError("unknown cache schema")
            if version == 0:
                conn.execute("CREATE TABLE IF NOT EXISTS records (key TEXT PRIMARY KEY, created REAL NOT NULL, payload TEXT NOT NULL, size INTEGER NOT NULL, write_id TEXT NOT NULL, completed INTEGER NOT NULL DEFAULT 0)")
                conn.execute(f"PRAGMA user_version={self.SCHEMA}")
            return conn
        except BaseException:
            conn.close()
            raise

    def get(self, key: str) -> CacheRecord | None:
        conn = None
        try:
            conn = self._connect()
            if conn is None:
                return None
            row = conn.execute("SELECT created,payload FROM records WHERE key=? AND completed=1", (key,)).fetchone()
            if row is None or self.clock() - row[0] >= self.ttl_s or row[0] > self.clock():
                return None
            data = json.loads(row[1])
            if (set(data) != {"provider", "model", "text", "meta"}
                    or any(not isinstance(data[k], str) for k in ("provider", "model", "text"))
                    or not isinstance(data["meta"], dict)):
                raise ValueError("invalid cache record")
            return CacheRecord(**data)
        except (OSError, sqlite3.Error, ValueError, TypeError):
            self.diagnostics.append("cache_unavailable_or_corrupt")
            return None
        finally:
            if conn is not None:
                conn.close()

    def set(self, key: str, rec: CacheRecord, *, before_commit=None, remaining_s=None,
            defer_completion=False) -> CacheWrite | None:
        """Stage an invisible write; guarded callers defer publication until success."""
        def guard():
            if before_commit is not None:
                before_commit()
            if remaining_s is not None and remaining_s() <= 0:
                raise TimeoutError("cache operation deadline exceeded")

        conn = None
        committed = False
        write = CacheWrite(key, uuid.uuid4().hex)
        try:
            guard()
            payload = json.dumps(asdict(rec), ensure_ascii=False, allow_nan=False)
            size = len(payload.encode())
            if size > self.quota_bytes:
                self.diagnostics.append("cache_record_exceeds_quota")
                return None
            # Nonblocking SQLite plus short, guarded polling instead of its
            # independent two-second busy handler. Schema contention may skip caching.
            conn = self._connect(create=True, timeout_s=0.0)
            stop = time.monotonic() + 2.0
            while True:
                guard()
                try:
                    conn.execute("BEGIN IMMEDIATE")
                    break
                except sqlite3.OperationalError as exc:
                    if getattr(exc, "sqlite_errorcode", None) not in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
                        raise
                    left = min(stop - time.monotonic(), remaining_s() if remaining_s else 2.0)
                    if left <= 0:
                        guard()
                        raise
                    time.sleep(min(.01, left))
            guard()
            now = self.clock()
            conn.execute("DELETE FROM records WHERE created<=?", (now - self.ttl_s,))
            conn.execute("INSERT OR REPLACE INTO records VALUES (?,?,?,?,?,0)",
                         (key, now, payload, size, write.write_id))
            while conn.execute("SELECT COALESCE(SUM(size),0) FROM records").fetchone()[0] > self.quota_bytes:
                guard()
                conn.execute("DELETE FROM records WHERE key=(SELECT key FROM records ORDER BY created,key LIMIT 1)")
            guard()
            conn.commit()
            committed = True
        except (OSError, sqlite3.Error):
            self.diagnostics.append("cache_storage_unavailable")
        finally:
            try:
                guard()  # quota skip, suppressed error, rollback and successful commit
            except BaseException:
                if conn is not None and committed:
                    # The row is still pending: failed physical cleanup cannot
                    # make it replayable or supersede the terminal exception.
                    self.discard_write(write, remaining_s=remaining_s)
                raise
            finally:
                if conn is not None:
                    conn.close()  # uncommitted transaction rolls back on every failure
        if not committed:
            return None
        if not defer_completion:
            self.complete_write(write, remaining_s=remaining_s)
        return write

    def complete_write(self, write: CacheWrite, *, remaining_s=None) -> bool:
        """Best-effort publication AFTER the caller's terminal success decision.

        No cancellation check follows publication: that would revoke a completed
        outcome. Contention/exhausted budget skips caching, never operation success.
        """
        if write.invalidated:
            return False
        if remaining_s is not None and remaining_s() <= 0:
            self.diagnostics.append("cache_publication_budget_exhausted")
            return False
        conn = None
        try:
            conn = self._connect(timeout_s=0)
            if conn is None:
                return False
            with conn:
                changed = conn.execute("UPDATE records SET completed=1 WHERE key=? AND write_id=? AND completed=0",
                                       (write.key, write.write_id)).rowcount
                if remaining_s is not None and remaining_s() <= 0:
                    conn.rollback()
                    self.diagnostics.append("cache_publication_budget_exhausted")
                    return False
            return bool(changed)
        except (OSError, sqlite3.Error):
            self.diagnostics.append("cache_publication_deferred")
            return False
        finally:
            if conn is not None:
                conn.close()

    def clear(self) -> None:
        try:
            self._delete(None)
        except sqlite3.DatabaseError:
            # Explicit scoped clear may recover a corrupt file; an unknown
            # newer schema is preserved for the matching product version.
            connection = None
            try:
                connection = sqlite3.connect(self.path)
                version = connection.execute("PRAGMA user_version").fetchone()[0]
            except sqlite3.DatabaseError:
                version = self.SCHEMA
            finally:
                if connection is not None:
                    connection.close()
            if version not in (0, self.SCHEMA):
                raise ValueError("unknown cache schema retained") from None
            self.path.unlink(missing_ok=True)

    def clear_key(self, key: str) -> None:
        self._delete(key)

    def discard_write(self, write: CacheWrite, *, remaining_s=None) -> bool:
        """Best-effort physical deletion of an already non-replayable pending row."""
        write.invalidated = True
        conn = None
        try:
            if remaining_s is not None and remaining_s() <= 0:
                self.diagnostics.append("cache_cleanup_budget_exhausted")
                return False
            conn = self._connect(timeout_s=0)
            if conn is None:
                return True
            with conn:
                conn.execute("DELETE FROM records WHERE key=? AND write_id=? AND completed=0",
                             (write.key, write.write_id))
            return True
        except (OSError, sqlite3.Error):
            self.diagnostics.append("cache_cleanup_deferred")
            return False
        finally:
            if conn is not None:
                conn.close()

    def _delete(self, key):
        conn = self._connect()
        if conn is None:
            return
        try:
            with conn:
                conn.execute("PRAGMA secure_delete=ON")
                if key is None:
                    conn.execute("DELETE FROM records")
                else:
                    conn.execute("DELETE FROM records WHERE key=?", (key,))
            conn.execute("VACUUM")
        finally:
            conn.close()
