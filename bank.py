from __future__ import annotations

from .engine import Transaction


class InsufficientFunds(Exception):
    pass


def withdraw(tx: Transaction, account: str, amount: int, pause=None) -> None:
    """Check the *combined* balance, then debit one account.
    `pause` is an optional callable run between the check and the write,
    used to widen the race window in stress tests."""
    x, y = tx.read("X"), tx.read("Y")
    if x + y < amount:
        raise InsufficientFunds(f"combined balance {x + y} < {amount}")
    if pause:
        pause()
    tx.write(account, (x if account == "X" else y) - amount)


def total(db) -> int:
    v = db.latest()
    return v["X"] + v["Y"]