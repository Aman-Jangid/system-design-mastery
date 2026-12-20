"""Demo: what an index saves, what it costs to keep, and when a B-tree or an LSM tree is cheaper.

SIMULATION: the users are generated with a seeded generator, and disk pages are counted, not
really read or written. Every number comes from running the two trees in indexes.py.
"""

from __future__ import annotations

import random
from collections.abc import Iterable

from indexes import BTree, BufferPool, LSMTree

ROWS = 50_000  # users in the table
TABLE_PAGE = 50  # whole rows that fit in one page of the table
INDEX_PAGE = 100  # index entries that fit in one page: they're smaller than rows
POOL = 75  # pages of memory for the index
MEMTABLE = 1_000  # writes the LSM tree collects before writing a file
FANOUT = 4  # LSM files on one level before they're merged into one
LOOKUPS = 5_000
COUNTRIES = 20
WEEK = (100, 107)  # signup days 100 to 106


def build(index: BTree | LSMTree, keys: Iterable) -> BTree | LSMTree:
    for row, key in enumerate(keys):
        index.put(key, row)
    if isinstance(index, LSMTree):
        index.flush()
    index.pool.flush()
    return index


def btree(keys: Iterable) -> BTree:
    return build(BTree(BufferPool(POOL), INDEX_PAGE), keys)


def lsm(keys: Iterable, false_positive_rate: float | None = 0.01) -> LSMTree:
    return build(LSMTree(BufferPool(POOL), INDEX_PAGE, MEMTABLE, FANOUT, false_positive_rate), keys)


def reads_per_lookup(index: BTree | LSMTree, keys: list[int]) -> float:
    before = index.pool.reads
    for key in keys:
        index.get(key)
    return (index.pool.reads - before) / len(keys)


def range_cost(index: BTree, low: tuple, high: tuple, day_column: int) -> tuple[int, int]:
    """(pages read with nothing in memory yet, rows found) for signups in WEEK."""
    index.pool = BufferPool(POOL)
    found = sum(key[day_column] in range(*WEEK) for key, _ in index.range(low, high))
    return index.pool.reads, found


def main() -> None:
    rng = random.Random(27)
    random_ids = [2 * n for n in rng.sample(range(10**12), ROWS)]  # like UUIDv4: no order
    tree = btree(random_ids)

    table_pages = ROWS // TABLE_PAGE
    print(f"SIMULATION: {ROWS:,} generated users; disk pages are counted, not really read\n")
    print("[1/4] Find one user by ID, with nothing in memory yet")
    tree_writes, tree_pages = tree.pool.writes, tree.pages
    tree.pool = BufferPool(POOL)  # an empty pool: every page must come from disk
    tree.get(random_ids[123])
    with_index = tree.pool.reads + 1  # + 1: the index says which table page holds the row
    print(f"      no index: read the whole table            {table_pages:>7,} pages")
    print(f"      B-tree index: {tree.height} levels, then the row    {with_index:>7,} pages\n")

    increasing, lsm_random = btree(range(ROWS)), lsm(random_ids)
    # Building filters takes time but writes none of the pages counted here, so skip them.
    lsm_increasing = lsm(range(ROWS), false_positive_rate=None)
    print(f"[2/4] Build the index one insert at a time, with room for {POOL} pages in memory")
    print("      pages written to disk       random IDs   increasing IDs")
    print(f"      B-tree                    {tree_writes:>12,}{increasing.pool.writes:>17,}")
    print(f"      LSM tree                  {lsm_random.pool.writes:>12,}"
          f"{lsm_increasing.pool.writes:>17,}")
    print(f"      The B-tree has {tree_pages:,} pages. With random IDs, each was written "
          f"{tree_writes / tree_pages:.1f} times on average.\n")

    there = rng.sample(random_ids, LOOKUPS)
    missing = [key + 1 for key in there]  # real IDs are all even, so these are never there
    no_bloom = lsm(random_ids, false_positive_rate=None)
    print(f"[3/4] Then read: disk pages per lookup, {LOOKUPS:,} lookups of each kind")
    print(f"      {'':<32}{'ID exists':>10}{'ID missing':>13}")
    cost = {}
    for name, index in (("B-tree", tree), (f"LSM tree, {lsm_random.runs} files", lsm_random),
                        ("LSM tree, no Bloom filters", no_bloom)):
        cost[name] = reads_per_lookup(index, there), reads_per_lookup(index, missing)
        print(f"      {name:<32}{cost[name][0]:>10.2f}{cost[name][1]:>13.2f}")
    print()

    users = [(f"C{rng.randrange(COUNTRIES):02}", rng.randrange(365), row) for row in range(ROWS)]
    by_country = btree(users)
    by_day = btree((day, country, row) for country, day, row in users)
    print("[4/4] Column order: who signed up in one week? (index pages read)")
    one = range_cost(by_country, ("C07", WEEK[0]), ("C07", WEEK[1]), 1)
    wrong = range_cost(by_country, ("C",), ("D",), 1)  # every country is C and a number
    right = range_cost(by_day, (WEEK[0],), (WEEK[1],), 0)
    for question, (pages, found) in (("index (country, day): week in one country", one),
                                     ("index (country, day): week in any country", wrong),
                                     ("index (day, country): week in any country", right)):
        print(f"      {question:<44}{pages:>5,} pages{found:>7,} users")
    print()

    print(f"RESULT: an index found one row in {with_index} pages instead of {table_pages:,}.")
    print(f"        Random IDs made the B-tree write {tree_writes / increasing.pool.writes:.1f}x "
          "as many pages as increasing IDs, and")
    print(f"        {tree_writes / lsm_random.pool.writes:.1f}x as many as an LSM tree. "
          f"The same week cost {right[0]} or {wrong[0]:,} index pages,")
    print("        depending only on which column the index puts first.")


if __name__ == "__main__":
    main()
