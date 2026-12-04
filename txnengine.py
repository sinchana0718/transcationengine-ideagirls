
from enum import Enum
import threading


# ---------------- EXCEPTIONS ----------------

class TransactionAborted(Exception):
    pass


class InsufficientFunds(Exception):
    pass


class SerializationFailure(TransactionAborted):
    pass


class WriteConflict(TransactionAborted):
    pass


class TransactionClosed(TransactionAborted):
    pass


# ---------------- ISOLATION LEVELS ----------------

class Isolation(Enum):
    READ_COMMITTED = "READ_COMMITTED"
    SNAPSHOT = "SNAPSHOT"
    SERIALIZABLE = "SERIALIZABLE"


# ---------------- DATABASE ----------------

class Database:

    def __init__(self, initial_data, isolation=Isolation.SNAPSHOT):
        self.isolation = isolation
        self.lock = threading.RLock()
        self.version = 0

        self.history = {
            key: [(0, value)]
            for key, value in initial_data.items()
        }

        self.stats = {"aborts": 0}

    def begin(self):
        with self.lock:
            return Transaction(self, self.version)

    def latest(self):
        with self.lock:
            return {
                key: versions[-1][1]
                for key, versions in self.history.items()
            }

    def run(self, operation, retries=20):
        attempts = 0

        while True:
            tx = self.begin()

            try:
                result = operation(tx)
                tx.commit()
                return result

            except (SerializationFailure, WriteConflict):
                tx.rollback()
                attempts += 1

                if attempts > retries:
                    raise

            except Exception:
                tx.rollback()
                raise


# ---------------- TRANSACTION ----------------

class Transaction:

    def __init__(self, db, snapshot):
        self.db = db
        self.snapshot = snapshot
        self.read_set = set()
        self.write_set = {}
        self.closed = False

    def _check_open(self):
        if self.closed:
            raise TransactionClosed("Transaction is already closed")

    def _read_version(self, key):
        versions = self.db.history.get(key)

        if not versions:
            raise KeyError(key)

        if self.db.isolation == Isolation.READ_COMMITTED:
            return versions[-1][1]

        for version, value in reversed(versions):
            if version <= self.snapshot:
                return value

        raise KeyError(key)

    def read(self, key):
        self._check_open()

        with self.db.lock:
            self.read_set.add(key)

            if key in self.write_set:
                return self.write_set[key]

            return self._read_version(key)

    def write(self, key, value):
        self._check_open()

        with self.db.lock:
            if key not in self.db.history:
                raise KeyError(key)

            self.write_set[key] = value

    def commit(self):
        self._check_open()

        with self.db.lock:

            isolation = self.db.isolation

            # SNAPSHOT and SERIALIZABLE validation
            if isolation in (
                Isolation.SNAPSHOT,
                Isolation.SERIALIZABLE
            ):

                check_set = set(self.write_set)

                if isolation == Isolation.SERIALIZABLE:
                    check_set.update(self.read_set)

                for key in check_set:
                    latest_version = self.db.history[key][-1][0]

                    if latest_version > self.snapshot:

                        self.db.stats["aborts"] += 1
                        self.closed = True

                        if isolation == Isolation.SERIALIZABLE:
                            raise SerializationFailure(
                                f"Concurrent modification detected: {key}"
                            )

                        raise WriteConflict(
                            f"Write conflict detected: {key}"
                        )

            # Atomically apply writes
            if self.write_set:
                self.db.version += 1
                commit_version = self.db.version

                for key, value in self.write_set.items():
                    self.db.history[key].append(
                        (commit_version, value)
                    )

            self.closed = True

    def rollback(self):
        self.closed = True
        self.write_set.clear()


# ---------------- HELPER FUNCTIONS ----------------

def total(db):
    return sum(db.latest().values())


def withdraw(tx, account, amount, jitter=None):

    if amount < 0:
        raise ValueError("Withdrawal amount cannot be negative")

    # Check total available money across all accounts
    available = sum(
        tx.read(key)
        for key in tx.db.history
    )

    if available < amount:
        raise InsufficientFunds(
            "Insufficient total account balance"
        )

    balance = tx.read(account)

    if jitter:
        jitter()

    tx.write(account, balance - amount)
