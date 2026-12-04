from __future__ import annotations

import random
import threading
import time
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Tuple


class Isolation(str, Enum):
    READ_COMMITTED = "read_committed"
    SNAPSHOT = "snapshot"
    SERIALIZABLE = "serializable"


class TransactionAborted(Exception):
    """Base class: the transaction was rolled back and may be retried."""


class WriteConflict(TransactionAborted):
    """Another transaction committed a write to the same key first."""


class SerializationFailure(TransactionAborted):
    """A value this transaction read was changed before it could commit."""


class TransactionClosed(Exception):
    """Operation attempted on a committed or aborted transaction."""


class Transaction:
    def __init__(self, db: "Database", start_ts: int):
        self._db = db
        self.start_ts = start_ts
        self.reads: Dict[str, int] = {}   # key -> commit ts of the version read
        self.writes: Dict[str, Any] = {}
        self.state = "active"

    def _check(self) -> None:
        if self.state != "active":
            raise TransactionClosed(f"transaction is {self.state}")

    def read(self, key: str) -> Any:
        self._check()
        if key in self.writes:
            return self.writes[key]
        value, ts = self._db._read_version(key, self.start_ts)
        self.reads.setdefault(key, ts)
        return value

    def write(self, key: str, value: Any) -> None:
        self._check()
        self.writes[key] = value

    def commit(self) -> int:
        self._check()
        return self._db._commit(self)

    def abort(self) -> None:
        if self.state == "active":
            self.state = "aborted"

    def __enter__(self) -> "Transaction":
        return self

    def __exit__(self, exc_type, exc, tb) -> bool:
        if exc_type is not None:
            self.abort()
            return False
        if self.state == "active":
            self.commit()
        return False


class Database:
    def __init__(self, initial: Optional[Dict[str, Any]] = None,
                 isolation: Isolation = Isolation.SERIALIZABLE):
        self.isolation = Isolation(isolation)
        self._lock = threading.Lock()
        self._clock = 0
        self._versions: Dict[str, List[Tuple[int, Any]]] = {
            k: [(0, v)] for k, v in (initial or {}).items()
        }
        self.stats = {"commits": 0, "aborts": 0}

    # ---- internals (called with or without the lock as noted) ----
    def _last_ts(self, key: str) -> int:
        vs = self._versions.get(key)
        return vs[-1][0] if vs else 0

    def _read_version(self, key: str, start_ts: int) -> Tuple[Any, int]:
        with self._lock:
            vs = self._versions.get(key)
            if not vs:
                return None, 0
            if self.isolation is Isolation.READ_COMMITTED:
                ts, val = vs[-1]
                return val, ts
            for ts, val in reversed(vs):
                if ts <= start_ts:
                    return val, ts
            return None, 0

    def _commit(self, tx: Transaction) -> int:
        with self._lock:  # validation and install are one atomic step
            if not tx.writes:  # read-only snapshot transactions never conflict
                tx.state = "committed"
                self.stats["commits"] += 1
                return tx.start_ts
            if self.isolation is not Isolation.READ_COMMITTED:
                for key in tx.writes:
                    if self._last_ts(key) > tx.start_ts:
                        return self._fail(tx, WriteConflict(
                            f"write-write conflict on {key!r} (first committer wins)"))
            if self.isolation is Isolation.SERIALIZABLE:
                for key, seen_ts in tx.reads.items():
                    if self._last_ts(key) != seen_ts:
                        return self._fail(tx, SerializationFailure(
                            f"read-write conflict: {key!r} changed after it was read"))
            self._clock += 1
            for key, val in tx.writes.items():
                self._versions.setdefault(key, []).append((self._clock, val))
            tx.state = "committed"
            self.stats["commits"] += 1
            return self._clock

    def _fail(self, tx: Transaction, exc: TransactionAborted):
        tx.state = "aborted"
        self.stats["aborts"] += 1
        raise exc

    # ---- public API ----
    def begin(self) -> Transaction:
        with self._lock:
            return Transaction(self, self._clock)

    def run(self, fn: Callable[[Transaction], Any], retries: int = 20) -> Any:
        """Run fn in a transaction, retrying on aborts with jittered backoff.
        Any other exception rolls back and propagates."""
        for attempt in range(retries):
            tx = self.begin()
            try:
                result = fn(tx)
                tx.commit()
                return result
            except TransactionAborted:
                tx.abort()
                time.sleep(random.uniform(0, 0.002) * (attempt + 1))
            except Exception:
                tx.abort()
                raise
        raise TransactionAborted(f"gave up after {retries} attempts")

    def latest(self) -> Dict[str, Any]:
        with self._lock:
            return {k: v[-1][1] for k, v in self._versions.items()}

    def history(self, key: str) -> List[Tuple[int, Any]]:
        with self._lock:
            return list(self._versions.get(key, []))