"""Challenges for chapter 28. Run with:  python challenges.py

These tests fail until you build the features they describe. Edit transactions.py.
Hints are in the README's "Challenges" section.

Challenge 1 - Protect one read.
    Add Transaction.get_for_update(key), like SQL's SELECT ... FOR UPDATE. It returns what get
    returns. From then on, at SNAPSHOT, the commit raises Conflict if another transaction changed
    that key since this one began, even if this one never writes it. Plain get stays as it is.

Challenge 2 - Throw away old versions.
    Add Database.vacuum(). It removes every version that no running transaction can still read and
    that isn't the newest of its key, and returns how many it removed.
"""

from __future__ import annotations

import unittest

from transactions import Conflict, Database, Isolation, count_wrong

SNAPSHOT = Isolation.SNAPSHOT


class Challenge1GetForUpdate(unittest.TestCase):
    def test_it_stops_write_skew_at_snapshot(self) -> None:
        def leave(doctor: str, other: str, protect: bool):
            def program(txn):
                on_call = txn.get_for_update(other) if protect else txn.get(other)
                yield
                if on_call:
                    txn.put(doctor, False)
                yield
            return program

        data = {"ada": True, "ben": True}
        for protect, expected in ((False, (18, 20)), (True, (0, 20))):
            with self.subTest(protect=protect):
                self.assertEqual(count_wrong(data, leave("ada", "ben", protect),
                                             leave("ben", "ada", protect), SNAPSHOT), expected)

    def test_it_ignores_changes_to_other_keys(self) -> None:
        db = Database({"a": 1, "b": 1})
        txn, other = db.begin(SNAPSHOT), db.begin(SNAPSHOT)
        self.assertEqual(txn.get_for_update("a"), 1)
        txn.get("b")
        txn.put("c", 1)
        other.put("b", 2)
        other.commit()
        txn.commit()
        self.assertEqual(db.state(), {"a": 1, "b": 2, "c": 1})

    def test_it_refuses_when_the_protected_key_changed(self) -> None:
        db = Database({"a": 1})
        txn, other = db.begin(SNAPSHOT), db.begin(SNAPSHOT)
        txn.get_for_update("a")
        txn.put("c", 1)
        other.put("a", 2)
        other.commit()
        self.assertRaises(Conflict, txn.commit)


class Challenge2Vacuum(unittest.TestCase):
    def write(self, db: Database, value: int) -> None:
        txn = db.begin(SNAPSHOT)
        txn.put("a", value)
        txn.commit()

    def test_it_keeps_only_the_newest_version_when_nothing_is_running(self) -> None:
        db = Database({"a": 0, "b": 0})
        for value in range(1, 6):
            self.write(db, value)
        self.assertEqual((db.vacuum(), db.state()), (5, {"a": 5, "b": 0}))
        self.assertEqual(db.vacuum(), 0)

    def test_it_keeps_what_each_running_snapshot_can_still_read(self) -> None:
        db = Database({"a": 0})
        self.write(db, 1)
        self.write(db, 2)
        early = db.begin(SNAPSHOT)
        self.write(db, 3)
        self.write(db, 4)
        late = db.begin(SNAPSHOT)
        self.write(db, 5)
        self.assertEqual(db.vacuum(), 3)  # 0 and 1 are too old; nobody can read 3 either
        self.assertEqual((early.get("a"), late.get("a"), db.state()), (2, 4, {"a": 5}))
        early.rollback()
        self.assertEqual((db.vacuum(), late.get("a")), (1, 4))


if __name__ == "__main__":
    unittest.main()
