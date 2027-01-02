# dmnemonic — Algorand keys in the dmnemonic and demonic tongues
# Copyright (C) 2026 Professor Codephreak and the cypherpunk4096 contributors
# SPDX-License-Identifier: MIT
# Backend component, MIT licensed; see LICENSE-MIT.
"""The LUV tongue. Run: python3 -m unittest discover tests"""
import os, secrets, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import dmnemonic as d


class Luv(unittest.TestCase):
    def test_wordlist_is_fixed_and_apart(self):
        self.assertEqual((len(d.LUV_ROOTS), len(d.LUV_ENDINGS), len(set(d.LUV_WORDS))), (64, 32, 2048))
        self.assertEqual(d.lexicon_id(d.LUV_WORDS), d.LUV_ID); self.assertEqual(d.LUV.bits, 11)
        self.assertFalse(set(d.LUV_WORDS) & (set(d.ALGORAND_WORDS) | set(d.GRIMOIRE_WORDS) | set(d.HELLFIRE_WORDS)))
        self.assertTrue(all(w.isascii() and w.isalpha() and w.islower() for w in d.LUV_WORDS))

    def test_no_short_form_belongs_to_two_tongues(self):
        for other in (d.ALGORAND, d.GRIMOIRE, d.HELLFIRE):
            self.assertFalse(set(d.LUV.index) & set(other.index), other.name)

    def test_no_two_words_are_one_changed_letter_apart(self):
        seen = {}
        for w in d.LUV_WORDS:
            for i in range(len(w)):
                self.assertEqual(seen.setdefault((i, w[:i], w[i + 1:]), w), w)

    def test_same_numbers_as_the_wallet_phrase(self):
        for _ in range(50):
            seed = secrets.token_bytes(32); luv, std = d.encode(seed, d.LUV), d.encode(seed, d.ALGORAND)
            self.assertEqual([d.LUV.lookup(w) for w in luv], [d.ALGORAND.lookup(w) for w in std])
            self.assertEqual(tuple(d.decode(" ".join(luv))), (seed, None, d.LUV))

    def test_a_coven_of_mixed_tongues_binds(self):
        seed = secrets.token_bytes(32); t = (d.LUV, d.HELLFIRE, d.GRIMOIRE)
        back = [d.decode(" ".join(d.encode(y, t[i], h))) for i, (h, y) in enumerate(d.coven_split(seed, 3, 3))]
        self.assertEqual(bytes(d.coven_bind([(h, y) for y, h, _ in back])), seed)


if __name__ == "__main__":
    unittest.main()
