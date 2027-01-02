# dmnemonic — Algorand keys in the dmnemonic and demonic tongues
# Copyright (C) 2026 Professor Codephreak and the cypherpunk4096 contributors
# SPDX-License-Identifier: MIT
# Backend component, MIT licensed; see LICENSE-MIT.
"""The page's engine (src/core.js + src/wallet.js) against dmnemonic.py, byte for byte, under Node.
Random keys go both ways: phrases in every tongue, coven shards and binds, wallet files sealed and opened.
Skipped when node is not installed. Nothing is fetched and no package is used.

Run: python3 -m unittest discover tests
  DMN_TWIN_ENGINE=FILE   use this script text for the engine in place of one put together from src/
                         (for example the engine cut out of a built dmnemonic.html)
  DMN_TWIN_KEYS=N        how many random keys (default 50)
  DMN_TWIN_WALLETS=N     how many of them also go through the wallet file (default 4; each costs key derivations)"""
import json, os, pathlib, secrets, shutil, subprocess, sys, tempfile, unittest
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import dmnemonic as d

NODE = shutil.which("node")
ROUNDS = d.WALLET_ROUNDS_MIN

DRIVER = r"""
;(async () => {
  const fs = require("node:fs"), inp = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
  const T = { dmnemonic: ALGORAND, demonic: GRIMOIRE, hellfire: HELLFIRE, luv: LUV }, out = { selfTest: selfTest(), walletSelfTest: await walletSelfTest(), brainSelfTest: await brainSelfTest(), brain: [], cases: [] };
  const refuses = f => { try { f(); return false; } catch (e) { return e.message; } };
  for (const [p, s, n] of inp.brain) out.brain.push(hex(await brainSeed(p, s, { N: n })));
  out.brainWeak = []; for (const p of inp.weak) try { await brainSeed(p, "", { N: 16 }); out.brainWeak.push(false); } catch (e) { out.brainWeak.push(true); }
  out.suggest = [GRIMOIRE, HELLFIRE, LUV].map(l => brainSuggest(l, new Uint8Array(64).fill(7)));
  for (const c of inp.cases) {
    const seed = unhex(c.seed), r = { phrases: {}, read: {}, shards: {}, numbered: {} };
    for (const [name, lex] of Object.entries(T)) {
      r.phrases[name] = encode(seed, lex).join(" ");
      const back = decode(c.phrases[name]); r.read[name] = [hex(back.payload), back.header, back.lex.name, back.legacy];
      r.numbered[name] = hex(decode(c.numbered[name]).payload);
      r.shards[name] = covenSplit(seed, c.k, c.n, c.coeffs.map(unhex)).map(s => encode(s.y, lex, s.header).join(" "));
    }
    const py = c.shards.hellfire.map(t => { const x = decode(t); return { header: x.header, y: x.payload }; });
    const exact = covenBind(c.pick.map(i => py[i])), all = covenBind(py);
    r.bind = [hex(exact), exact.unconfirmed, hex(all), all.unconfirmed];
    const mine = covenSplit(seed, c.k, c.n);       // this side's own random coefficients, for the other side to bind
    r.ownShards = mine.map(s => encode(s.y, GRIMOIRE, s.header).join(" "));
    r.mixed = refuses(() => covenBind(c.mixed.map(t => { const x = decode(t); return { header: x.header, y: x.payload }; })));
    r.address = describe(seed, false).address; r.seedId = describe(seed, true).seedId;
    if (c.wallet) {
      const w = c.wallet;
      r.sealed = await walletSeal(seed, w.pq, w.password, { salt: unhex(w.salt), nonce: unhex(w.nonce), rounds: w.rounds });
      const o = await walletOpen(JSON.stringify(w.file), w.password); r.opened = [hex(o.seed), o.pq, o.address];
      r.own = await walletSeal(seed, w.pq, w.password, { rounds: w.rounds });      // this side's own salt and nonce
      r.name = walletName(r.own);
      r.refused = [];
      for (const [f, pw] of [[w.file, w.password + "x"], [{ ...w.file, address: (w.file.address[0] === "A" ? "B" : "A") + w.file.address.slice(1) }, w.password],
                             [{ ...w.file, kdf: { ...w.file.kdf, iterations: w.rounds + 1 } }, w.password]]) {
        try { await walletOpen(f, pw); r.refused.push(false); } catch (e) { r.refused.push(e.message); }
      }
    }
    out.cases.push(r);
  }
  fs.writeFileSync(process.argv[3], JSON.stringify(out));
})().catch(e => { console.error(e); process.exit(1); });
"""


def engine_from_src():
    """The engine as build.py puts it together: the word data, then core.js with the vectors in, then wallet.js."""
    data = "const ROOTS=%s;\nconst SUFFIXES=%s;\nconst ALGORAND_WORDS=%s.split(' ');\nconst HELL_ROOTS=%s;\nconst HELL_ENDINGS=%s;\nconst LUV_ROOTS=%s;\nconst LUV_ENDINGS=%s;\n" % (
        json.dumps(d.ROOTS), json.dumps(d.SUFFIXES), json.dumps(" ".join(d.ALGORAND_WORDS)), json.dumps(d.HELL_ROOTS), json.dumps(d.HELL_ENDINGS),
        json.dumps(d.LUV_ROOTS), json.dumps(d.LUV_ENDINGS))
    core = (ROOT / "src/core.js").read_text(encoding="utf-8")
    assert core.count("/*@@VECTORS@@*/") == 1
    return data + core.replace("/*@@VECTORS@@*/", json.dumps(d.VECTORS)) + "\n" + (ROOT / "src/wallet.js").read_text(encoding="utf-8") + "\n" + (ROOT / "src/brain.js").read_text(encoding="utf-8")


def numbered(words):
    return "\n".join(f"{i:>3}. {w}" for i, w in enumerate(words, 1))


@unittest.skipIf(NODE is None, "node is not installed")
class Twins(unittest.TestCase):
    def test_python_and_page_engine_agree_on_random_keys(self):
        keys, wallets = int(os.environ.get("DMN_TWIN_KEYS", "50")), int(os.environ.get("DMN_TWIN_WALLETS", "4"))
        src = os.environ.get("DMN_TWIN_ENGINE")
        engine = pathlib.Path(src).read_text(encoding="utf-8") if src else engine_from_src()
        if "function walletSeal" not in engine:          # a built page from before wallet.js was put into the build
            engine += "\n" + (ROOT / "src/wallet.js").read_text(encoding="utf-8")
        tongues = {"dmnemonic": d.ALGORAND, "demonic": d.GRIMOIRE, "hellfire": d.HELLFIRE, "luv": d.LUV}
        cases = []
        for i in range(keys):
            seed = secrets.token_bytes(32); k = 2 + secrets.randbelow(4); n = k + 1 + secrets.randbelow(15 - k)
            coeffs = [secrets.token_bytes(32) for _ in range(k - 1)]
            split = d.coven_split(seed, k, n, coeffs)
            stranger = d.coven_split(seed, k, n)       # a second split of the same key
            pick = sorted(secrets.SystemRandom().sample(range(n), k))
            c = {"seed": seed.hex(), "k": k, "n": n, "coeffs": [x.hex() for x in coeffs], "pick": pick,
                 "phrases": {t: " ".join(d.encode(seed, lex)) for t, lex in tongues.items()},
                 "numbered": {t: numbered(d.encode(seed, lex)) for t, lex in tongues.items()},
                 "shards": {t: [" ".join(d.encode(y, lex, h)) for h, y in split] for t, lex in tongues.items()},
                 "mixed": [" ".join(d.encode(y, d.GRIMOIRE, h)) for h, y in split[:k] + stranger[k:k + 1]]}
            if i < wallets:
                pq = bool(i % 2); pw = "pässwörd " + secrets.token_hex(8)
                salt, nonce = secrets.token_bytes(16), secrets.token_bytes(12)
                c["wallet"] = {"pq": pq, "password": pw, "salt": salt.hex(), "nonce": nonce.hex(), "rounds": ROUNDS,
                               "file": d.wallet_seal(seed, pq, pw, salt, nonce, ROUNDS)}
            cases.append(c)
        full = d.VECTORS["brain"]["full"]
        brain = [[full["phrase"], full["detail"], full["n"]], ["\u00c9t\u00e9 \u0130stanbul \uff26\uff35\uff2c\uff2c \u03a3\u03a3\u03a3 one two\tthree\r\nfour\u00a0five", " \u212b ", 1024]]
        brain += [[d.brain_suggest(lex), secrets.token_hex(4), 1024] for lex in (d.GRIMOIRE, d.HELLFIRE, d.LUV)]
        weak = ["", "correct horse battery staple", "one one one one one one one two", "to be or not to be that is", " a b c d e f g "]
        with tempfile.TemporaryDirectory() as t:
            t = pathlib.Path(t)
            (t / "engine.js").write_text(engine + DRIVER, encoding="utf-8")
            (t / "in.json").write_text(json.dumps({"cases": cases, "brain": brain, "weak": weak}), encoding="utf-8")
            run = subprocess.run([NODE, str(t / "engine.js"), str(t / "in.json"), str(t / "out.json")], capture_output=True, text=True, timeout=900)
            self.assertEqual(run.returncode, 0, run.stderr[-2000:])
            out = json.loads((t / "out.json").read_text(encoding="utf-8"))
        self.assertEqual(out["selfTest"], [], "the page engine's own self-test")
        self.assertEqual(out["walletSelfTest"], [], "the page engine's wallet self-test")
        self.assertEqual(out["brainSelfTest"], [])
        self.assertEqual(out["brain"], [d.brain_seed(*b).hex() for b in brain]); self.assertEqual(out["brain"][0], full["seed"])
        self.assertTrue(all(out["brainWeak"]))
        for w in weak:
            with self.assertRaises(d.PhraseError): d.brain_seed(w)
        for words, lex in zip(out["suggest"], (d.GRIMOIRE, d.HELLFIRE, d.LUV)):
            self.assertEqual((len(words.split()), set(words.split()) <= set(lex.words)), (8, True))
        self.assertEqual(len(out["cases"]), keys)
        for c, r in zip(cases, out["cases"]):
            seed = bytes.fromhex(c["seed"])
            self.assertEqual(r["phrases"], c["phrases"])                                   # the page writes what Python writes
            self.assertEqual(r["shards"], c["shards"])
            for t in tongues:                                                              # and each reads the other's
                self.assertEqual(r["read"][t], [c["seed"], None, t, False])
                self.assertEqual(r["numbered"][t], c["seed"])
                self.assertEqual(d.decode(r["phrases"][t])[0], seed)
            self.assertEqual(r["bind"], [c["seed"], True, c["seed"], False])               # the page binds Python's shards
            theirs = [d.decode(s) for s in r["ownShards"]]                                 # Python binds the page's shards
            exact = d.coven_bind([(theirs[i][1], theirs[i][0]) for i in c["pick"]])
            every = d.coven_bind([(h, y) for y, h, _ in theirs])
            self.assertEqual((exact, exact.unconfirmed, every, every.unconfirmed), (seed, True, seed, False))
            self.assertIn("not from the same coven", r["mixed"])
            with self.assertRaisesRegex(d.PhraseError, "not from the same coven"):
                d.coven_bind([(h, y) for y, h, _ in map(d.decode, c["mixed"])])
            self.assertEqual(r["address"], d.algorand_address(d.ed25519_public_key(seed)))
            self.assertEqual(r["seedId"], d.sha512_256(d.pq_falcon_seed(seed))[:8].hex())
            if "wallet" in c:
                w = c["wallet"]
                self.assertEqual(r["sealed"], w["file"])                                   # same salt and nonce: the same file
                self.assertEqual(r["opened"], [c["seed"], w["pq"], w["file"]["address"]])  # the page opens Python's file
                self.assertEqual(d.wallet_open(json.dumps(r["own"]), w["password"]), (seed, w["pq"], r["own"]["address"]))
                self.assertEqual(r["name"], d.wallet_name(r["own"]))
                self.assertTrue(all(r["refused"]), r["refused"])                           # wrong password, edited address, edited rounds
                other = ("B" if r["own"]["address"][0] == "A" else "A") + r["own"]["address"][1:]
                for edit, pw in ((dict(r["own"], address=other), w["password"]), (r["own"], w["password"] + "x")):
                    with self.assertRaises(d.WalletError): d.wallet_open(edit, pw)


if __name__ == "__main__":
    unittest.main()
