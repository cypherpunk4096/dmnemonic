# dmnemonic — Algorand keys in the dmnemonic and demonic tongues
# Copyright (C) 2026 Professor Codephreak and the cypherpunk4096 contributors
# SPDX-License-Identifier: MIT
# Backend component, MIT licensed; see LICENSE-MIT.
"""Run: python3 -m unittest discover tests   (algosdk cross-checks skip if it is not installed)"""
import base64, json, os, random, secrets, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import dmnemonic as d

try:
    from algosdk import account, mnemonic
except ImportError:
    mnemonic = None


class KnownAnswers(unittest.TestCase):
    """Without these the suite is green with no known-answer check at all when algosdk is absent:
    every other phrase test is a round trip through the same code."""

    def test_self_test_passes(self):
        self.assertEqual(d.self_test(), [])

    def test_vectors_json_is_the_embedded_copy(self):
        # dmnemonic.py stays one file, so it carries its own copy; the page is built from that copy;
        # vectors.json is the public record. The three must not drift.
        with open(os.path.join(os.path.dirname(__file__), "..", "vectors.json"), encoding="utf-8") as f:
            self.assertEqual(json.load(f), d.VECTORS)

    def test_fixed_accounts(self):
        for v in d.VECTORS["accounts"]:
            seed = bytes.fromhex(v["seed"]); pub = d.ed25519_public_key(seed)
            self.assertEqual((pub.hex(), d.algorand_address(pub)), (v["pub"], v["address"]))
            self.assertEqual(" ".join(d.encode(seed, d.ALGORAND)), v["dmnemonic"])
            self.assertEqual(" ".join(d.encode(seed, d.GRIMOIRE)), v["demonic"])
            self.assertEqual(d.decode(v["dmnemonic"])[0], seed); self.assertEqual(d.decode(v["demonic"])[0], seed)

    def test_a_broken_engine_fails_the_self_test(self):
        words = d.GRIMOIRE.words
        try:
            d.GRIMOIRE.words = words[1:] + words[:1]
            self.assertTrue(d.self_test())
        finally:
            d.GRIMOIRE.words = words
        self.assertEqual(d.self_test(), [])


class Lexicons(unittest.TestCase):
    def test_sizes_and_disjoint(self):
        self.assertEqual(len(set(d.GRIMOIRE_WORDS)), 2048)
        self.assertFalse(set(d.GRIMOIRE_WORDS) & set(d.ALGORAND_WORDS))


class Phrases(unittest.TestCase):
    def test_roundtrip_both_tongues(self):
        seed = secrets.token_bytes(32)
        for lex in (d.ALGORAND, d.GRIMOIRE):
            words = d.encode(seed, lex)
            self.assertEqual(len(words), 25)
            self.assertEqual(d.decode(" ".join(words))[0], seed)

    def test_legacy_lengths_rejected(self):
        with self.assertRaises(d.PhraseError):
            d.decode(" ".join(d.encode(secrets.token_bytes(48), d.GRIMOIRE)))

    def test_bad_checksum(self):
        words = d.encode(secrets.token_bytes(32), d.GRIMOIRE)
        words[3] = d.GRIMOIRE_WORDS[(d.GRIMOIRE.lookup(words[3]) + 1) % 2048]
        with self.assertRaises(d.PhraseError):
            d.decode(" ".join(words))

    def test_numbered_layout_reads_back(self):
        # the tool prints "  1. word" lines; it must read its own output, as the page does
        seed = secrets.token_bytes(32)
        for lex in (d.ALGORAND, d.GRIMOIRE, d.HELLFIRE):
            words = d.encode(seed, lex)
            self.assertEqual(d.decode(d.render(words, lex))[0], seed)
            self.assertEqual(d.decode(", ".join(words).upper())[0], seed)
        h, y = d.coven_split(seed, 2, 3)[1]
        self.assertEqual(tuple(d.decode(d.render(d.encode(y, d.GRIMOIRE, h), d.GRIMOIRE)))[:2], (y, h))

    def test_decode_still_unpacks_as_three(self):
        dec = d.decode(" ".join(d.encode(secrets.token_bytes(32), d.ALGORAND)))
        payload, header, lex = dec
        self.assertEqual(len(dec), 3); self.assertIsNone(header); self.assertIs(lex, d.ALGORAND); self.assertFalse(dec.legacy)

    @unittest.skipIf(mnemonic is None, "algosdk not installed")
    def test_matches_algosdk(self):
        for _ in range(100):
            seed = secrets.token_bytes(32)
            sk = base64.b64encode(seed + d.ed25519_public_key(seed)).decode()
            self.assertEqual(" ".join(d.encode(seed, d.ALGORAND)), mnemonic.from_private_key(sk))
            self.assertEqual(d.algorand_address(d.ed25519_public_key(seed)), account.address_from_private_key(sk))


class PostQuantum(unittest.TestCase):
    V = d.VECTORS["quantum"]

    def test_falcon_seed_domain(self):
        e = bytes.fromhex(self.V["entropy"])
        self.assertEqual(d.pq_falcon_seed(e), d.sha512_256(b"PQK" + b"f1" + e))
        self.assertNotEqual(d.pq_falcon_seed(e), e)

    @unittest.skipIf(d.pq_helper() is None, "tools/pqaddr not built")
    def test_go_algorand_vector(self):
        acct = d.pq_account(bytes.fromhex(self.V["entropy"]))
        self.assertEqual((acct["address"], acct["salt"]), (self.V["pq_address"], self.V["salt"]))


class Coven(unittest.TestCase):
    def test_any_k_of_n(self):
        seed = secrets.token_bytes(32)
        shards = d.coven_split(seed, 3, 5)
        for _ in range(10):
            self.assertEqual(d.coven_bind(random.sample(shards, 3)), seed)

    def test_too_few(self):
        with self.assertRaises(d.PhraseError):
            d.coven_bind(d.coven_split(secrets.token_bytes(32), 3, 5)[:2])

    def test_mixed_covens_detected(self):
        a = d.coven_split(secrets.token_bytes(32), 2, 3)
        b = d.coven_split(secrets.token_bytes(32), 2, 3)
        with self.assertRaises(d.PhraseError):
            d.coven_bind([a[0], a[1], b[2]])

    def test_shard_phrase_roundtrip(self):
        h, y = d.coven_split(secrets.token_bytes(32), 2, 2)[0]
        payload, header, _ = d.decode(" ".join(d.encode(y, d.GRIMOIRE, h)))
        self.assertEqual((header, payload), (h, y))

    def test_mixed_covens_detected_wherever_the_stranger_sits(self):
        # every surplus shard is checked against the curve, not only the last k
        a = d.coven_split(secrets.token_bytes(32), 2, 5)
        b = d.coven_split(secrets.token_bytes(32), 2, 5)
        for i in range(5):
            mixed = list(a); mixed[i] = b[i]
            with self.assertRaises(d.PhraseError, msg=f"stranger at {i + 1}"):
                d.coven_bind(mixed)

    def test_same_number_different_shards_refused_in_any_order(self):
        a = d.coven_split(secrets.token_bytes(32), 2, 3)
        b = d.coven_split(secrets.token_bytes(32), 2, 3)
        for shards in ([a[0], b[0], a[1]], [b[0], a[0], a[1]], [a[0], a[1], b[0]], [a[0], b[0], a[1], a[2]]):
            with self.assertRaisesRegex(d.PhraseError, "both say they are number 1"):
                d.coven_bind(shards)

    def test_same_shard_twice_counts_once(self):
        seed = secrets.token_bytes(32); a = d.coven_split(seed, 2, 3)
        self.assertEqual(d.coven_bind([a[0], a[0], a[1]]), seed)
        with self.assertRaisesRegex(d.PhraseError, "needs 2 distinct shards, got 1"):
            d.coven_bind([a[0], a[0]])

    def test_bad_headers_refused(self):
        seed = secrets.token_bytes(32); a = d.coven_split(seed, 3, 5)
        forged = (0x120, bytes([0x42]) * 32)          # number 0: its weight is 1, it would be the whole "key"
        for bad in (forged, (0x223, a[2][1]), (0x103, a[2][1]), (None, a[2][1]), (0x23, a[2][1])):
            with self.assertRaises(d.PhraseError, msg=str(bad[0])):
                d.coven_bind([a[0], a[1], bad])
        for header in (0x120, 0x223, 0x103, 0x23):
            with self.assertRaises(d.PhraseError, msg=hex(header)):
                d.decode(" ".join(d.encode(a[2][1], d.GRIMOIRE, header)))

    def test_empty_list_says_so(self):
        with self.assertRaisesRegex(d.PhraseError, "no shards given"):
            d.coven_bind([])

    def test_exactly_k_is_flagged_unconfirmed(self):
        seed = secrets.token_bytes(32); a = d.coven_split(seed, 3, 5)
        exact = d.coven_bind(a[:3]); more = d.coven_bind(a[:4])
        self.assertEqual((exact, more), (seed, seed))
        self.assertIsInstance(exact, bytes)
        self.assertTrue(exact.unconfirmed); self.assertFalse(more.unconfirmed)
        # the limit of format 1, stated: exactly k shards of two splits of one key bind to a wrong key with no error.
        # The flag is what lets the caller tell the user to compare the address.
        b = d.coven_split(seed, 3, 5)
        wrong = d.coven_bind([a[0], a[1], b[2]])
        self.assertNotEqual(wrong, seed); self.assertTrue(wrong.unconfirmed)

    def test_split_wants_whole_numbers(self):
        seed = secrets.token_bytes(32)
        for k, n in ((2.9, 3), ("2", 3), (2, "3"), (True, 3), (1, 3), (4, 3), (2, 16)):
            with self.assertRaises(d.PhraseError, msg=f"{k!r} of {n!r}"):
                d.coven_split(seed, k, n)
        with self.assertRaises(d.PhraseError):
            d.coven_split(seed, 3, 5, [bytes(32)])     # too few coefficient rows for the threshold



if __name__ == "__main__":
    unittest.main()
