# dmnemonic — Algorand keys in the dmnemonic and demonic tongues
# Copyright (C) 2026 Professor Codephreak and the cypherpunk4096 contributors
# SPDX-License-Identifier: MIT
# Backend component, MIT licensed; see LICENSE-MIT.
"""The wallet file ("dmnemonic-wallet" version 1) and the plain-Python AES-256-GCM under it.
Run: python3 -m unittest discover tests"""
import copy, json, os, secrets, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import dmnemonic as d

V = d.VECTORS["wallet"]
SEED = bytes.fromhex(V["seed"])
LOW = d.WALLET_ROUNDS_MIN       # the fewest rounds the format takes: keeps the suite quick


class AesGcm(unittest.TestCase):
    G = d.VECTORS["aes_256_gcm"]

    def test_gcm_specification_cases_13_and_16(self):
        self.assertEqual(d.aesgcm_seal(bytes(32), bytes(12), b"").hex(), self.G["case13_tag"])
        c = {k: bytes.fromhex(v) for k, v in self.G["case16"].items()}
        self.assertEqual(d.aesgcm_seal(c["key"], c["nonce"], c["plain"], c["aad"]), c["sealed"])
        self.assertEqual(d.aesgcm_open(c["key"], c["nonce"], c["sealed"], c["aad"]), c["plain"])

    def test_any_change_is_refused(self):
        c = {k: bytes.fromhex(v) for k, v in self.G["case16"].items()}
        flip = lambda b, i: b[:i] + bytes([b[i] ^ 1]) + b[i + 1:]
        for i in (0, 17, len(c["sealed"]) - 17, len(c["sealed"]) - 1):
            with self.assertRaises(ValueError): d.aesgcm_open(c["key"], c["nonce"], flip(c["sealed"], i), c["aad"])
        with self.assertRaises(ValueError): d.aesgcm_open(c["key"], c["nonce"], c["sealed"], flip(c["aad"], 3))
        with self.assertRaises(ValueError): d.aesgcm_open(flip(c["key"], 0), c["nonce"], c["sealed"], c["aad"])
        with self.assertRaises(ValueError): d.aesgcm_open(c["key"], flip(c["nonce"], 0), c["sealed"], c["aad"])
        with self.assertRaises(ValueError): d.aesgcm_open(c["key"], c["nonce"], c["sealed"][:15], c["aad"])
        with self.assertRaises(ValueError): d.aesgcm_seal(c["key"][:16], c["nonce"], b"")

    def test_round_trip_of_odd_lengths(self):
        key, nonce = secrets.token_bytes(32), secrets.token_bytes(12)
        for n in (0, 1, 15, 16, 17, 32, 47):
            plain, aad = secrets.token_bytes(n), secrets.token_bytes(n)
            self.assertEqual(d.aesgcm_open(key, nonce, d.aesgcm_seal(key, nonce, plain, aad), aad), plain)


class WalletFile(unittest.TestCase):
    def test_fixed_vector_seals_to_exactly_the_recorded_text(self):
        # "sealed" was written by a browser's WebCrypto; this code must give the same bytes
        w = d.wallet_seal(SEED, False, V["password"], bytes.fromhex(V["salt"]), bytes.fromhex(V["nonce"]), V["rounds"])
        self.assertEqual(w["sealed"], "jl++wNSgffTiGF3VeEW1hN8PnAYvywsxB/YElaR0Faye8xjhCx5FyjzfwZBlWD6J")
        self.assertEqual(w, V["file"])
        self.assertEqual(list(w), ["format", "version", "kind", "address", "kdf", "cipher", "sealed"])
        self.assertEqual(d.wallet_name(w), V["name"])
        self.assertEqual(V["name"], d.VECTORS["accounts"][0]["address"] + ".dmnemonic-wallet.json")

    def test_fixed_vector_opens_to_the_seed(self):
        for form in (V["file"], json.dumps(V["file"]), json.dumps(V["file"], indent=1).encode()):
            self.assertEqual(d.wallet_open(form, V["password"]), (SEED, False, V["file"]["address"]))

    def test_wrong_password_is_refused(self):
        for pw in (V["password"] + " ", V["password"][:-1], V["password"].upper(), ""):
            with self.assertRaisesRegex(d.WalletError, "does not open"): d.wallet_open(V["file"], pw)

    def test_edited_address_is_refused(self):
        other = d.VECTORS["accounts"][1]["address"]
        for address in (other, "A" + V["file"]["address"][1:]):
            with self.assertRaisesRegex(d.WalletError, "does not open"): d.wallet_open(dict(V["file"], address=address), V["password"])

    def test_lowered_rounds_are_refused(self):
        # under the floor: refused before any work
        low = copy.deepcopy(V["file"]); low["kdf"]["iterations"] = LOW - 1
        with self.assertRaisesRegex(d.WalletError, "unreasonable number of rounds"): d.wallet_open(low, V["password"])
        # a file sealed with more rounds, then edited down to the floor: the rounds are bound in, so it does not open
        w = d.wallet_seal(SEED, False, V["password"], rounds=LOW * 2)
        self.assertEqual(d.wallet_open(w, V["password"])[0], SEED)
        w["kdf"]["iterations"] = LOW
        with self.assertRaisesRegex(d.WalletError, "does not open"): d.wallet_open(w, V["password"])
        for bad in (0, -1, 10 ** 9, "100000", None, True, 100000.5):
            w["kdf"]["iterations"] = bad
            with self.assertRaises(d.WalletError, msg=repr(bad)): d.wallet_open(w, V["password"])

    def test_every_other_edit_is_refused(self):
        def edited(path, value):
            w = copy.deepcopy(V["file"]); node = w
            for key in path[:-1]: node = node[key]
            node[path[-1]] = value
            return w
        swap = lambda s: ("B" if s[0] == "A" else "A") + s[1:]
        f = V["file"]
        for path, value in ((("kind",), "algorand-falcon1024-master"), (("kdf", "salt"), swap(f["kdf"]["salt"])),
                            (("cipher", "nonce"), swap(f["cipher"]["nonce"])), (("sealed",), swap(f["sealed"])),
                            (("sealed",), f["sealed"][:-4]), (("sealed",), f["sealed"] + "AAAA"), (("sealed",), "not base64!"),
                            (("kdf", "salt"), "AAAA"), (("cipher", "nonce"), ""), (("version",), 2), (("format",), "other"),
                            (("kind",), "bitcoin"), (("kdf", "hash"), "SHA-256"), (("kdf", "name"), "scrypt"),
                            (("cipher", "name"), "AES-128-GCM"), (("address",), 7), (("kdf",), None), (("cipher",), [])):
            with self.assertRaises(d.WalletError, msg=f"{path} = {value!r}"): d.wallet_open(edited(path, value), V["password"])
        for junk in ("", "{", "[]", "null", "7", '"text"', b"\xff\xfe"):
            with self.assertRaises(d.WalletError, msg=repr(junk)): d.wallet_open(junk, V["password"])

    def test_a_whole_number_written_as_1_0_reads_as_the_page_reads_it(self):
        text = json.dumps(V["file"]).replace('"version": 1,', '"version": 1.0,').replace("100000", "100000.0")
        self.assertIn("1.0", text); self.assertIn("100000.0", text)
        self.assertEqual(d.wallet_open(text, V["password"])[0], SEED)

    def test_random_seal_and_open(self):
        seed, pw = secrets.token_bytes(32), "correct horse battery staple"
        a, b = d.wallet_seal(seed, False, pw, rounds=LOW), d.wallet_seal(seed, False, pw, rounds=LOW)
        self.assertNotEqual(a["kdf"]["salt"], b["kdf"]["salt"]); self.assertNotEqual(a["cipher"]["nonce"], b["cipher"]["nonce"])
        self.assertNotEqual(a["sealed"], b["sealed"])
        self.assertEqual(d.wallet_seal(seed, False, pw)["kdf"]["iterations"], 600000)
        self.assertEqual(d.wallet_open(a, pw), (seed, False, d.algorand_address(d.ed25519_public_key(seed))))
        self.assertNotIn(seed.hex(), json.dumps(a)); self.assertNotIn(pw, json.dumps(a))

    def test_post_quantum_master_phrase(self):
        seed, pw = bytes.fromhex(d.VECTORS["quantum"]["entropy"]), "correct horse battery staple"
        w = d.wallet_seal(seed, True, pw, rounds=LOW)
        self.assertEqual(w["kind"], "algorand-falcon1024-master")
        self.assertEqual(w["address"], "pq-" + d.sha512_256(d.pq_falcon_seed(seed))[:8].hex())
        self.assertEqual(d.wallet_open(w, pw), (seed, True, w["address"]))
        # the same key relabelled as an ed25519 account does not open, even with its right ed25519 address
        relabelled = dict(w, kind="algorand-ed25519", address=d.algorand_address(d.ed25519_public_key(seed)))
        with self.assertRaises(d.WalletError): d.wallet_open(relabelled, pw)

    def test_what_seal_refuses(self):
        good = "a password long enough"
        for seed, pw, kw in ((SEED[:31], good, {}), (SEED, "short", {}), (SEED, "elevenchars", {}), (SEED, None, {}),
                             (SEED, good, {"rounds": LOW - 1}), (SEED, good, {"rounds": 2.5}), (SEED, good, {"salt": bytes(8)}),
                             (SEED, good, {"nonce": bytes(16)}), ("00" * 32, good, {})):
            with self.assertRaises(d.WalletError, msg=f"{pw!r} {kw}"): d.wallet_seal(seed, False, pw, **kw)
        self.assertEqual(len("twelve chars"), 12)
        d.wallet_seal(SEED, False, "twelve chars", rounds=LOW)

    def test_password_is_normalised_as_the_page_does(self):
        # NFKC: the same password typed as composed or as decomposed letters opens the file
        w = d.wallet_seal(SEED, False, "pässwörd-of-enough-length", rounds=LOW)
        self.assertEqual(d.wallet_open(w, "pa\u0308sswo\u0308rd-of-enough-length")[0], SEED)


if __name__ == "__main__":
    unittest.main()
