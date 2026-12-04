import random
import threading
import time

from txnengine import (Database, Isolation, InsufficientFunds,
                       TransactionAborted, total, withdraw)


def scripted(mode: Isolation) -> None:
    print(f"\n=== {mode.value} ===")
    db = Database({"X": 100, "Y": 100}, mode)
    t1, t2 = db.begin(), db.begin()
    x1, y1 = t1.read("X"), t1.read("Y")
    x2, y2 = t2.read("X"), t2.read("Y")
    print(f"T1 reads X={x1} Y={y1}; T2 reads X={x2} Y={y2}")
    t1.write("X", x1 - 150)   # both see 200 >= 150, so both proceed
    t2.write("Y", y2 - 150)
    for name, t in (("T1", t1), ("T2", t2)):
        try:
            t.commit()
            print(f"{name} COMMIT")
        except TransactionAborted as e:
            print(f"{name} ABORT: {e}")
    s = total(db)
    print(f"final {db.latest()}  X+Y={s}  ->", "CORRUPTED" if s < 0 else "ok")


def stress(mode: Isolation, trials: int = 400) -> None:
    violations = aborts = 0
    for _ in range(trials):
        db = Database({"X": 100, "Y": 100}, mode)
        jitter = lambda: time.sleep(random.uniform(0, 0.0005))

        def worker(account, amount):
            try:
                db.run(lambda tx: withdraw(tx, account, amount, jitter))
            except InsufficientFunds:
                pass  # correctly refused

        ts = [threading.Thread(target=worker, args=("X", 150)),
              threading.Thread(target=worker, args=("Y", 150))]
        [t.start() for t in ts]
        [t.join() for t in ts]
        violations += total(db) < 0
        aborts += db.stats["aborts"]
    print(f"{mode.value:14} corrupted {violations:4}/{trials}   aborts {aborts}")


if __name__ == "__main__":
    for m in Isolation:
        scripted(m)
    print("\n--- threaded stress test (retries enabled) ---")
    for m in Isolation:
        stress(m)