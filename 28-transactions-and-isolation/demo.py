"""Demo: sell one seat twice, then count how often each isolation level gets it wrong.

SIMULATION: transactions take turns in one process, in an order the demo chooses, so every
timing can be tried and repeated. Every number comes from running them in transactions.py.
"""

from __future__ import annotations

import random
from collections.abc import Generator
from typing import Any

from transactions import Database, Isolation, Program, Rollback, Transaction, count_wrong, run

SEATS = 10
BOOKED = 9  # seats sold before the demo starts
CUSTOMERS = 500  # in part 3, each with two accounts
OPENING = 250  # in each account
PAYMENTS = 5_000
AT_ONCE = 20  # payments running at the same time
LEVELS = {level.name.lower().replace("_", " "): level for level in Isolation}
Steps = Generator[None, None, Any]  # a yield marks a moment when another transaction may run


def book_seat(name: str, log: list[str]) -> Program:
    def program(txn: Transaction) -> Steps:
        taken = len(txn.scan("seat:"))
        log.append(f"{name} counts {taken} of {SEATS} seats taken")
        yield
        if taken < SEATS:
            txn.put(f"seat:{name}", "booked")
        yield
        return taken < SEATS
    return program


def show_credit_then_cancel(txn: Transaction) -> Steps:
    txn.put("ada", 1_000_000)
    yield
    raise Rollback


def read_balance(txn: Transaction) -> Steps:
    balance = txn.get("ada")
    yield
    return balance


def transfer(txn: Transaction) -> Steps:
    txn.put("ada", txn.get("ada") - 30)
    yield
    txn.put("ben", txn.get("ben") + 30)
    yield


def audit(txn: Transaction) -> Steps:
    total = txn.get("ada")
    yield
    total += txn.get("ben")
    yield
    return total


def deposit(txn: Transaction) -> Steps:
    balance = txn.get("ada")
    yield
    txn.put("ada", balance + 50)
    yield


def leave_shift(doctor: str, other: str) -> Program:
    def program(txn: Transaction) -> Steps:
        other_is_on_call = txn.get(other)
        yield
        if other_is_on_call:
            txn.put(doctor, False)
        yield
    return program


def pay(customer: int, account: str, amount: int) -> Program:
    """One account may go below zero, as long as the customer's two accounts together don't."""
    def program(txn: Transaction) -> Steps:
        balances = {name: txn.get(f"{customer}:{name}") for name in ("current", "savings")}
        yield
        if sum(balances.values()) < amount:
            return 0
        txn.put(f"{customer}:{account}", balances[account] - amount)
        yield
        return amount
    return program


def many_payments(level: Isolation) -> tuple[int, int, int]:
    """(customers overdrawn, money paid out but never taken from an account, retries)."""
    rng = random.Random(28)
    db = Database({f"{customer}:{name}": OPENING for customer in range(CUSTOMERS)
                   for name in ("current", "savings")})
    opening, paid, retries = sum(db.state().values()), 0, 0
    for _ in range(PAYMENTS // AT_ONCE):
        batch = [pay(rng.randrange(CUSTOMERS), rng.choice(("current", "savings")),
                     rng.randrange(10, 100)) for _ in range(AT_ONCE)]
        schedule = [i for i in range(AT_ONCE) for _ in range(3)]  # a payment has 3 steps
        rng.shuffle(schedule)
        outcome = run(db, batch, level, schedule)
        paid += sum(outcome.reports)
        retries += outcome.retries
    end = db.state()
    overdrawn = sum(end[f"{c}:current"] + end[f"{c}:savings"] < 0 for c in range(CUSTOMERS))
    return overdrawn, paid - (opening - sum(end.values())), retries


def main() -> None:
    print("SIMULATION: transactions take turns in one process, in an order the demo chooses\n")

    flight = {f"seat:{n}": "booked" for n in range(BOOKED)}
    print(f"[1/3] {SEATS - BOOKED} seat left of {SEATS}. Ada and Ben book at the same time")
    for level in (Isolation.SNAPSHOT, Isolation.SERIALIZABLE):
        log: list[str] = []
        outcome = run(Database(flight), [book_seat("ada", log), book_seat("ben", log)], level,
                      [0, 1, 0, 1, 0, 1])
        print(f"      {level.name.lower()}")
        for line in log:
            print(f"        {line}")
        sold = [name for name, ok in zip(("Ada", "Ben"), outcome.reports) if ok]
        print(f"        told 'you're booked': {' and '.join(sold)}. "
              f"Seats sold: {len(outcome.state)} of {SEATS}")
    print()

    accounts = {"ada": 100, "ben": 100}
    cases = {
        "dirty read": (accounts, show_credit_then_cancel, read_balance),
        "read skew": (accounts, transfer, audit),
        "lost update": (accounts, deposit, deposit),
        "write skew": ({"ada": True, "ben": True}, leave_shift("ada", "ben"),
                       leave_shift("ben", "ada")),
        "phantom": (flight, book_seat("ada", []), book_seat("ben", [])),
    }
    print("[2/3] Two transactions, every order their steps can mix in: how many end wrong?")
    print(f"      {'':<19}{'read':>14}{'read':>14}")
    print(f"      {'':<13}{'orders':>6}" + "".join(f"{name.split()[-1]:>14}" for name in LEVELS))
    wrong = dict.fromkeys(LEVELS, 0)
    for name, (data, first, second) in cases.items():
        counts = [count_wrong(data, first, second, level) for level in LEVELS.values()]
        print(f"      {name:<13}{counts[0][1]:>6}" + "".join(f"{bad:>14}" for bad, _ in counts))
        for level_name, (bad, _) in zip(LEVELS, counts):
            wrong[level_name] += bad
    print()

    print(f"[3/3] {PAYMENTS:,} payments by {CUSTOMERS} customers, {AT_ONCE} at a time")
    print(f"      {'':<18}{'overdrawn':>11}{'money missing':>16}{'retries':>10}")
    for name, level in LEVELS.items():
        overdrawn, missing, retries = many_payments(level)
        print(f"      {name:<18}{overdrawn:>11}{missing:>16,}{retries:>10}")
    print()

    orders = sum(count_wrong(*case, Isolation.SERIALIZABLE)[1] for case in cases.values())
    print(f"RESULT: of {orders} orders, read committed (the default in PostgreSQL and Oracle)")
    print(f"        got {wrong['read committed']} wrong and snapshot {wrong['snapshot']}. "
          f"Serializable got {wrong['serializable']} wrong, and paid for it by")
    print(f"        running {retries} of {PAYMENTS:,} payments again.")


if __name__ == "__main__":
    main()
