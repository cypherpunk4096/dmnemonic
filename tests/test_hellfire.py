# dmnemonic — Algorand keys in the dmnemonic and demonic tongues
# Copyright (C) 2026 Professor Codephreak and the cypherpunk4096 contributors
# SPDX-License-Identifier: MIT
# Backend component, MIT licensed; see LICENSE-MIT.
"""Run: python3 -m unittest discover tests"""
import os, random, secrets, sys, tempfile, unittest
ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
import dmnemonic as d
import hellfire as h


class Hellfire(unittest.TestCase):
    def test_wordlist_is_fixed_and_apart(self):
        self.assertEqual(len(d.HELL_ROOTS), 64); self.assertEqual(len(d.HELL_ENDINGS), 64)
        self.assertEqual(len(set(d.HELLFIRE_WORDS)), 4096); self.assertEqual(d.HELLFIRE.bits, 12)
        self.assertEqual(d.lexicon_id(d.HELLFIRE_WORDS), d.HELLFIRE_ID)
        self.assertFalse(set(d.HELLFIRE_WORDS) & (set(d.ALGORAND_WORDS) | set(d.GRIMOIRE_WORDS)))
        self.assertTrue(all(w.isascii() and w.isalpha() and w.islower() for w in d.HELLFIRE_WORDS))
        self.assertTrue(all("(" in g or "texts" in g for _, g in d.HELL_ROOTS), "every root names its source")

    def test_same_key_in_every_tongue(self):
        for _ in range(50):
            seed = secrets.token_bytes(32)
            fire = d.encode(seed, d.HELLFIRE)
            self.assertEqual(len(fire), 22)
            payload, header, lex = d.decode(" ".join(fire))
            self.assertEqual(payload, seed); self.assertIsNone(header); self.assertIs(lex, d.HELLFIRE)
            self.assertEqual(d.encode(payload, d.ALGORAND), d.encode(seed, d.ALGORAND))
            self.assertEqual(d.decode(" ".join(d.encode(seed, d.GRIMOIRE)))[0], seed)

    def test_every_single_wrong_word_is_caught_or_is_another_key(self):
        # 8 bits of checksum: a changed word passes 1 time in 256, and then it is plainly another key
        seed = secrets.token_bytes(32); fire = d.encode(seed, d.HELLFIRE); passed = 0
        for i in range(22):
            for step in (1, 77, 2048):
                bad = list(fire); bad[i] = d.HELLFIRE_WORDS[(d.HELLFIRE.lookup(fire[i]) + step) % 4096]
                try:
                    self.assertNotEqual(d.decode(" ".join(bad))[0], seed); passed += 1
                except d.PhraseError:
                    pass
        self.assertLess(passed, 6)
        with self.assertRaises(d.PhraseError): d.decode(" ".join(fire + fire[:3]))   # 25 hellfire words are not a phrase

    def test_algorand_post_quantum_master_phrase_in_hellfire(self):
        # Algorand's Falcon-1024 account is made from 32 bytes of master entropy. Hellfire writes those same bytes:
        # read back, they give Algorand's own 25-word phrase and the Falcon seed of go-algorand's test vector.
        q = d.VECTORS["quantum"]; entropy = bytes.fromhex(q["entropy"])
        fire = d.encode(entropy, d.HELLFIRE)
        self.assertEqual(len(fire), 22)
        back = d.decode(" ".join(fire))[0]
        self.assertEqual(back, entropy)
        self.assertEqual(" ".join(d.encode(back, d.ALGORAND)), q["dmnemonic"])
        self.assertEqual(d.pq_falcon_seed(back).hex(), q["falcon_seed"])

    def test_a_wrong_word_is_caught(self):
        fire = d.encode(secrets.token_bytes(32), d.HELLFIRE)
        fire[3] = d.HELLFIRE_WORDS[(d.HELLFIRE.lookup(fire[3]) + 1) % 4096]
        with self.assertRaises(d.PhraseError): d.decode(" ".join(fire))
        with self.assertRaises(d.PhraseError): d.decode(" ".join(fire[:3] + ["gehennawater"] + fire[4:]))

    def test_coven_shards_in_hellfire(self):
        seed = secrets.token_bytes(32)
        shards = [" ".join(d.encode(y, d.HELLFIRE, hd)) for hd, y in d.coven_split(seed, 3, 5)]
        self.assertTrue(all(len(s.split()) == 23 for s in shards))
        back = [d.decode(s) for s in random.sample(shards, 3)]
        self.assertEqual(d.coven_bind([(hd, y) for y, hd, _ in back]), seed)


class Corpus(unittest.TestCase):
    def corpus(self, n=9000, salt=""):
        rnd = random.Random(7)
        words = ["".join(rnd.choice("abcdefghijklmnoprstuvw") for _ in range(rnd.randint(5, 9))) for _ in range(n)]
        return " ".join(w for i, w in enumerate(words) for _ in range(1 + i % 5)) + " " + salt

    def test_same_books_same_wordlist_in_any_order(self):
        a, b = self.corpus(), "Ünïcödé Wörds and CAPITALS and numb3rs are handled; abandon ability able."
        w1, _ = h.build([a, b]); w2, _ = h.build([b, a])
        self.assertEqual(w1, w2); self.assertEqual(len(set(w1)), 4096); self.assertEqual(w1, sorted(w1))
        self.assertEqual(len({w[:4] for w in w1}), 4096, "told apart by the first four letters")
        self.assertFalse(set(w1) & set(d.ALGORAND_WORDS))
        self.assertNotEqual(d.lexicon_id(w1), d.lexicon_id(h.build([a + " zzzzcommon" * 99999])[0]))

    def test_dictionary_keeps_only_its_words(self):
        text = self.corpus(); allowed = set(h.words_of(text)[::2])
        words, _ = h.build([text], dictionary=allowed)
        self.assertTrue(set(words) <= allowed)

    def test_made_loaded_and_read_back(self):
        with tempfile.TemporaryDirectory() as t:
            book, out = os.path.join(t, "book.txt"), os.path.join(t, "my.lexicon")
            open(book, "w").write(self.corpus())
            self.assertEqual(h.main(["-o", out, book]), 0)
            before = list(d.TONGUES)
            try:
                lex = d.load_lexicon(out)
                seed = secrets.token_bytes(32); phrase = d.encode(seed, lex)
                payload, _, found = d.decode(" ".join(phrase))
                self.assertEqual(payload, seed); self.assertIs(found, lex); self.assertEqual(len(phrase), 22)
                self.assertEqual(h.main(["-o", out + "2", "--size", "2048", book]), 0)
            finally:
                d.TONGUES[:] = before; d.LEXICONS.pop("corpus", None)
            open(book, "w").write("too few words here")
            self.assertEqual(h.main(["-o", out, book]), 1)


if __name__ == "__main__":
    unittest.main()
