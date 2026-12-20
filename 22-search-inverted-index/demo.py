"""Demo: search 50,000 products with an inverted index, rank them, and autocomplete.

SIMULATION: the catalog is generated from word lists with a seeded generator; three extra
listings are written by hand to show how ranking can be gamed. Output is the same on every run.
Pass --seed N to see a different run, such as `python demo.py --seed 7`.
"""

from __future__ import annotations

import argparse
import random

from search import InvertedIndex, tokenize

PRODUCTS = 50_000
BRANDS = ["Altra", "Brooks", "Nordic", "Peak", "Summit", "Vanta", "Kestrel", "Orbit"]
COLORS = ["red", "blue", "black", "white", "green", "grey", "orange", "navy"]
TYPES = ["running shoes", "hiking boots", "rain jacket", "backpack", "trail running shoes",
         "socks", "water bottle", "headlamp", "tent", "sleeping bag"]
FEATURES = ["waterproof", "lightweight", "breathable", "insulated", "durable", "reflective",
            "packable", "cushioned", "recycled", "wide"]
QUERY = "waterproof trail running shoes"
SEED = 8  # the run shown in the README; --seed N picks another


def model_names(rng: random.Random, count: int) -> list[str]:
    """Made-up product model names (like "wavora"), so the vocabulary is realistically big."""
    syllables = ["ka", "lo", "ve", "ra", "zen", "tor", "mi", "wa", "pex", "dri", "sol", "nu"]
    names: set[str] = set()
    while len(names) < count:
        names.add("".join(rng.choice(syllables) for _ in range(rng.randint(2, 3))))
    return sorted(names)


def catalog(seed: int = SEED) -> list[str]:
    rng = random.Random(seed)
    models = model_names(rng, 1500)
    titles = []
    for _ in range(PRODUCTS):
        words = [rng.choice(BRANDS), rng.choice(models), rng.choice(COLORS),
                 *rng.sample(FEATURES, 2),
                 rng.choice(TYPES), "for", rng.choice(["men", "women", "kids"])]
        titles.append(" ".join(words))
    return titles


def main(seed: int = SEED) -> None:
    titles = catalog(seed)
    index = InvertedIndex()
    for doc_id, title in enumerate(titles):
        index.add(doc_id, title)
    print(f"SIMULATION: {PRODUCTS:,} generated product titles, e.g. '{titles[0]}'")
    print()

    rare = f"{tokenize(titles[0])[1]} shoes"  # a model name plus a common word
    print(f"[1/3] Find products containing every word. Reading all titles checks {PRODUCTS:,}.")
    print(f"      {'query':<34}{'postings checked':>17}{'found':>7}{'same as scan':>14}")
    for query in (QUERY, rare):
        found = index.search_all(query)
        words = set(tokenize(query))
        scanned = [d for d, t in enumerate(titles) if words <= set(tokenize(t))]
        examined = index.examined
        print(f"      {query:<34}{examined:>17,}{len(found):>7,}{str(found == scanned):>14}")
    print("      The cost depends on the RAREST word: common words have long lists.")
    print()

    stuffed = "shoes " * 15 + "cheap shoes best shoes"
    honest = "Kestrel waterproof trail running shoes with grippy soles"
    plain = "Orbit grey running shoes"
    for offset, text in enumerate((stuffed, honest, plain)):
        index.add(PRODUCTS + offset, text)
    names = {PRODUCTS: "keyword-stuffed listing", PRODUCTS + 1: "waterproof trail runner",
             PRODUCTS + 2: "plain running shoe"}
    query_words = set(tokenize(QUERY))
    naive = sorted(names, key=lambda d: -sum(index.term_counts[d][w] for w in query_words))
    ranked = [doc for doc, _ in index.bm25(QUERY, top=PRODUCTS) if doc in names]
    print("[2/3] Three new listings. Ranking them for the same query:")
    print(f"      {'position':<10}{'count matching words':<28}BM25")
    for position in range(3):
        print(f"      {position + 1:<10}{names[naive[position]]:<28}{names[ranked[position]]}")
    print()

    vocabulary = len(index.postings)
    print(f"[3/3] Typeahead over {vocabulary:,} distinct words, as the user types")
    for prefix in ("w", "wa", "wat"):
        suggestions = ", ".join(f"{w} ({n:,})" for w, n in index.complete(prefix, top=3))
        print(f"      '{prefix}' -> {suggestions}")
    print()
    print(f"RESULT: a query with a rare word checked {examined:,} postings instead of "
          f"{PRODUCTS:,} titles,")
    print("        with identical results.")
    print(f"        Counting matches put the {names[naive[0]]} first; BM25 put the")
    print(f"        {names[ranked[0]]} first.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Inverted index search, BM25 ranking, typeahead.")
    parser.add_argument("--seed", type=int, default=SEED,
                        help=f"random seed for the generated catalog (default {SEED})")
    main(parser.parse_args().seed)
