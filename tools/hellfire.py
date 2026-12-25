#!/usr/bin/env python3
# dmnemonic — Algorand keys in the dmnemonic and demonic tongues
# Copyright (C) 2026 Professor Codephreak and the cypherpunk4096 contributors
# SPDX-License-Identifier: MIT
# Backend component, MIT licensed; see LICENSE-MIT.
"""hellfire: make a 4096-word tongue from a corpus of books.

  tools/hellfire.py -o my.lexicon book1.txt book2.txt ...      the 4096 commonest words of the books
  tools/hellfire.py -o my.lexicon --dictionary /usr/share/dict/words bible.txt quran.txt gita.txt
  python3 dmnemonic.py --lexicon my.lexicon translate --to corpus <phrase...>

The books are yours to supply, as plain text (UTF-8). The same books give the same wordlist, in any order, on any
machine: the list is named by its SHA-256, printed here and written in the file. A phrase in a corpus tongue can
only be read back with that exact wordlist, so KEEP THE FILE (or the exact books) WITH THE PHRASE, and keep the
dmnemonic phrase as the master copy. A wordlist adds no strength: the key is the same 256 bits in any tongue.

How the words are chosen (all of it fixed, so the result can be made again):
  1. every run of letters is a word; accents are dropped, capitals lowered; only a-z words are kept
  2. kept: 4 to 10 letters (--min, --max), in the dictionary if one is given, not a word of a built-in tongue
  3. no word that another kept word begins with, and no two words alike in their first --prefix letters (default 4),
     so a word can be told from its first letters, as in BIP-39. Of two that clash, the commoner is kept
  4. the 4096 commonest are taken (--size 2048 for the 25-word Algorand shape) (ties go to the alphabet) and written in alphabetical order
"""
import argparse, collections, hashlib, os, re, sys, unicodedata

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import dmnemonic as d

SIZE = 4096


def words_of(text):
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c)).lower()
    return re.findall(r"[^\W\d_]+", text)


def build(texts, dictionary=None, lo=4, hi=10, prefix=4, size=SIZE):
    """texts: an iterable of strings. Returns (the words in alphabetical order, how many words were candidates)."""
    counts = collections.Counter()
    for t in texts:
        counts.update(w for w in words_of(t) if re.fullmatch(r"[a-z]+", w))
    taken = set(d.ALGORAND_WORDS) | set(d.GRIMOIRE_WORDS) | set(d.HELLFIRE_WORDS)
    ok = [w for w in counts if lo <= len(w) <= hi and w not in taken and (dictionary is None or w in dictionary)]
    ok.sort(key=lambda w: (-counts[w], w))
    chosen, heads = [], set()
    for w in ok:
        if w[:prefix] in heads:
            continue
        heads.add(w[:prefix])
        chosen.append(w)
        if len(chosen) == size:
            break
    return sorted(chosen), len(ok)


def main(argv=None):
    p = argparse.ArgumentParser(prog="hellfire", description=__doc__.split("\n\n")[0])
    p.add_argument("books", nargs="+", help="plain text files (UTF-8)")
    p.add_argument("-o", "--out", required=True, help="the wordlist to write")
    p.add_argument("--dictionary", help="keep only words in this file (one a line), e.g. /usr/share/dict/words")
    p.add_argument("--min", type=int, default=4)
    p.add_argument("--max", type=int, default=10)
    p.add_argument("--prefix", type=int, default=4, help="letters that must tell any two words apart")
    p.add_argument("--size", type=int, choices=[2048, 4096], default=SIZE, help="4096: 12 bits a word, 25 words with a 44-bit checksum. 2048: 11 bits, packed as Algorand's phrase")
    a = p.parse_args(argv)
    if not 1 <= a.prefix <= a.min:
        p.error("--prefix is from 1 to --min")
    dictionary = None
    if a.dictionary:
        dictionary = {w for line in open(a.dictionary, encoding="utf-8", errors="replace") for w in words_of(line)}
    texts = [open(b, encoding="utf-8", errors="replace").read() for b in sorted(a.books)]
    words, found = build(texts, dictionary, a.min, a.max, a.prefix, a.size)
    if len(words) < a.size:
        print(f"✗ the corpus gives {len(words)} usable words of {found} candidates; {a.size} are needed. Add books, or widen --min/--max.", file=sys.stderr)
        return 1
    ident = d.lexicon_id(words)
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(f"# hellfire corpus lexicon, {a.size} words. id sha256 {ident}\n")
        f.write(f"# made from {len(texts)} book(s); words {a.min}-{a.max} letters, told apart by their first {a.prefix}\n")
        f.write("\n".join(words) + "\n")
    print(f"{a.out}: {a.size} words of {found} candidates, from {len(texts)} book(s)\nid sha256 {ident}")
    print("Keep this file with any phrase written in it. The dmnemonic phrase stays the master copy.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
