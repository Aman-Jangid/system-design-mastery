"""Challenges for chapter 27. Run with:  python challenges.py

These tests fail until you build the features they describe. Edit indexes.py.
Hints are in the README's "Challenges" section.

Challenge 1 - Deleting from files you can't edit.
    Add LSMTree.delete(key). Afterwards get(key) returns the default, even when older values of
    the key sit in files on disk, and even after those files are merged. Deleting a key that was
    never there is not an error, and a deleted key can be put again.

Challenge 2 - A range from many files.
    Add LSMTree.range(low, high): the same contract as BTree.range, so every (key, value) with
    low <= key < high, in key order, each key once with its newest value. Read only the pages
    that can hold the range, and count them with self.pool.read.
"""

from __future__ import annotations

import random
import unittest

import indexes as ix


def lsm(memtable_size: int = 10) -> ix.LSMTree:
    return ix.LSMTree(ix.BufferPool(8), 4, memtable_size, fanout=3)


class Challenge1Delete(unittest.TestCase):
    def test_a_deleted_key_is_gone_from_memory_and_from_disk(self) -> None:
        tree = lsm()
        for key in range(25):  # keys 0 to 19 are in files, 20 to 24 still in memory
            tree.put(key, "old")
        for key in (3, 22, 999):
            tree.delete(key)
            self.assertEqual(tree.get(key, "gone"), "gone")
        self.assertEqual(tree.get(4), "old")

    def test_a_deleted_key_stays_deleted_through_flushes_and_merges(self) -> None:
        rng = random.Random(1)
        model, tree = {}, lsm(memtable_size=5)
        for step in range(600):
            key = rng.randrange(40)
            if rng.random() < 0.4:
                model.pop(key, None)
                tree.delete(key)
            else:
                model[key] = step
                tree.put(key, step)
            probe = rng.randrange(40)
            self.assertEqual(tree.get(probe, "gone"), model.get(probe, "gone"))


class Challenge2Range(unittest.TestCase):
    def test_a_range_matches_the_btree(self) -> None:
        rng = random.Random(2)
        tree, expected = lsm(), ix.BTree(ix.BufferPool(8), 4)
        for step in range(500):
            key = rng.randrange(200)
            tree.put(key, step)
            expected.put(key, step)
        for low, high in ((0, 200), (50, 60), (-5, 3), (190, 999), (60, 50), (7, 7)):
            with self.subTest(low=low, high=high):
                self.assertEqual(list(tree.range(low, high)), list(expected.range(low, high)))

    def test_a_short_range_reads_few_pages(self) -> None:
        tree = ix.LSMTree(ix.BufferPool(1), 10, 1000, fanout=3)
        for key in range(1000):
            tree.put(key, key)
        before = tree.pool.reads
        self.assertEqual([key for key, _ in tree.range(500, 510)], list(range(500, 510)))
        self.assertIn(tree.pool.reads - before, (1, 2))  # 1 file of 100 pages, 10 keys to a page


if __name__ == "__main__":
    unittest.main()
