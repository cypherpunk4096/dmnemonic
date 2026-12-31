# dmnemonic — Algorand keys in the dmnemonic and demonic tongues
# Copyright (C) 2026 Professor Codephreak and the cypherpunk4096 contributors
# SPDX-License-Identifier: MIT
# Backend component, MIT licensed; see LICENSE-MIT.
"""The command line: phrases and shards on stdin, the warning when they come as arguments, the self-test gate,
what bind says when it cannot confirm, and the wallet commands.
Run: python3 -m unittest discover tests"""
import contextlib, io, json, os, secrets, stat, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import dmnemonic as d

A0, A1 = d.VECTORS["accounts"]


def run(argv, stdin="", typed=()):
    """Run the CLI with `stdin` piped in and `typed` as the answers to hidden prompts. Returns (code, out, err)."""
    answers = list(typed)
    def fake_getpass(prompt=""):
        if not answers: raise EOFError
        return answers.pop(0)
    out, err, old_in, old_gp = io.StringIO(), io.StringIO(), sys.stdin, d.getpass.getpass
    sys.stdin, d.getpass.getpass = io.StringIO(stdin), fake_getpass
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = d.main(argv)
    finally:
        sys.stdin, d.getpass.getpass = old_in, old_gp
    return code, out.getvalue(), err.getvalue()


class PhraseOnStdin(unittest.TestCase):
    def test_reveal_reads_stdin_and_says_nothing_on_stderr(self):
        for argv in (["reveal"], ["reveal", "-"]):
            code, out, err = run(argv, A0["dmnemonic"] + "\n")
            self.assertEqual((code, err), (0, "")); self.assertIn(A0["address"], out)

    def test_phrase_as_argument_still_works_but_warns(self):
        code, out, err = run(["reveal"] + A0["dmnemonic"].split())
        self.assertEqual(code, 0); self.assertIn(A0["address"], out)
        self.assertIn("warning: the phrase was given as an argument", err); self.assertIn("process list", err)
        self.assertNotIn("warning", out)
        for argv in (["translate", "--oneline"], ["split", "-k", "2", "-n", "3"]):
            self.assertIn("given as an argument", run(argv + A0["dmnemonic"].split())[2])

    def test_no_phrase_is_an_error_not_a_crash(self):
        code, out, err = run(["reveal"], "")
        self.assertEqual(code, 1); self.assertIn("no phrase given", err)

    def test_the_tool_reads_its_own_numbered_output(self):
        code, numbered, _ = run(["translate", "--to", "hellfire"], A0["dmnemonic"])
        self.assertEqual(code, 0); self.assertIn("  1. ", numbered)
        code, out, err = run(["reveal"], numbered)
        self.assertEqual((code, err), (0, "")); self.assertIn(A0["address"], out)
        code, back, _ = run(["translate", "--to", "dmnemonic", "--oneline"], numbered)
        self.assertEqual(back.strip(), A0["dmnemonic"])

    def test_old_form_is_named_as_such(self):
        code, out, err = run(["reveal"], d.VECTORS["hellfire"]["old22"])
        self.assertEqual(code, 0); self.assertIn(A0["address"], out); self.assertIn("8-bit check only", out)
        self.assertNotIn("8-bit check", run(["reveal"], d.VECTORS["hellfire"]["phrases"][0])[1])

    def test_split_then_bind_through_stdin(self):
        code, out, err = run(["split", "-k", "2", "-n", "3"], A1["demonic"])
        self.assertEqual((code, err), (0, "")); self.assertIn(A1["address"], out); self.assertIn("Write this down", out)
        # the whole of split's output piped to bind: its heading and "— shard —" lines are passed over
        shard_lines = [l for l in out.splitlines() if len(l.split()) == 26]
        self.assertEqual(len(shard_lines), 3)
        block = "\n".join(l for l in out.splitlines() if l.startswith("—") or len(l.split()) == 26)
        self.assertEqual(block.count("— shard"), 3)
        code, bound, err = run(["bind", "--tongue", "demonic"], block)
        self.assertEqual((code, err), (0, "")); self.assertIn(A1["address"], bound)
        self.assertIn("the extra shards agree", bound); self.assertNotIn("NOT CONFIRMED", bound)
        self.assertEqual(d.decode(bound.split("\n\n")[-1])[0].hex(), A1["seed"])

    def test_bind_with_exactly_k_says_it_is_not_confirmed(self):
        shards = [" ".join(d.encode(y, d.GRIMOIRE, h)) for h, y in d.coven_split(bytes.fromhex(A1["seed"]), 2, 3)]
        code, out, err = run(["bind"], "\n".join(shards[:2]) + "\n")
        self.assertEqual((code, err), (0, "")); self.assertIn(A1["address"], out)
        self.assertIn("NOT CONFIRMED", out); self.assertIn("exactly 2 shards", out)
        self.assertIn("Compare the address above with the one written down when the key was split", out)
        code, out, err = run(["bind"] + shards[:2])
        self.assertEqual(code, 0); self.assertIn("the shards was given as an argument", err)

    def test_bind_refuses_two_shards_with_one_number(self):
        a = [" ".join(d.encode(y, d.GRIMOIRE, h)) for h, y in d.coven_split(secrets.token_bytes(32), 2, 3)]
        b = [" ".join(d.encode(y, d.GRIMOIRE, h)) for h, y in d.coven_split(secrets.token_bytes(32), 2, 3)]
        code, out, err = run(["bind"], "\n".join([a[0], b[0], a[1]]))
        self.assertEqual((code, out), (1, "")); self.assertIn("both say they are number 1", err)
        self.assertEqual(run(["bind"], "\n\n")[0], 1)

    def test_summon_takes_the_incantation_unseen(self):
        code, out, err = run(["summon", "--incantation", "-"], "some words\n")
        self.assertEqual((code, err), (0, "")); self.assertIn("summoned", out)
        self.assertIn("--incantation was given as an argument", run(["summon", "--incantation", "words"])[2])


class SelfTestGate(unittest.TestCase):
    def test_no_key_command_runs_when_the_self_test_fails(self):
        real = d.self_test
        d.self_test = lambda: ["forced failure"]
        try:
            with tempfile.TemporaryDirectory() as t:
                path = os.path.join(t, "w.json"); open(path, "w").write(json.dumps(d.VECTORS["wallet"]["file"]))
                for argv, stdin in ((["reveal"], A0["dmnemonic"]), (["translate"], A0["dmnemonic"]), (["split"], A0["dmnemonic"]),
                                    (["bind"], "x"), (["summon"], ""), (["wallet", "seal", "--out", t], A0["dmnemonic"]),
                                    (["wallet", "open", path], "")):
                    code, out, err = run(argv, stdin, typed=["never asked"] * 2)
                    self.assertEqual((code, out), (2, ""), argv); self.assertIn("self-test failed: forced failure", err)
                self.assertEqual(os.listdir(t), ["w.json"])
            self.assertEqual(run(["lexicon", "--id"])[0], 0)      # prints a wordlist: no key is touched
            self.assertEqual(run(["selftest"])[0], 1)
        finally:
            d.self_test = real
        self.assertEqual(run(["selftest"])[0], 0)


class WalletCommands(unittest.TestCase):
    PW = "a long enough password"

    def test_seal_writes_the_file_named_by_the_address_and_open_reads_it(self):
        with tempfile.TemporaryDirectory() as t:
            code, out, err = run(["wallet", "seal", "--out", t, "--rounds", "100000"], A0["dmnemonic"], typed=[self.PW, self.PW])
            self.assertEqual(code, 0, err)
            path = os.path.join(t, A0["address"] + ".dmnemonic-wallet.json")
            self.assertEqual(os.listdir(t), [os.path.basename(path)]); self.assertIn(path, out)
            self.assertEqual(stat.S_IMODE(os.stat(path).st_mode) & 0o077, 0, "readable by its owner only")
            text = open(path, encoding="utf-8").read(); w = json.loads(text)
            self.assertEqual((w["format"], w["version"], w["address"], w["kdf"]["iterations"]), ("dmnemonic-wallet", 1, A0["address"], 100000))
            for secret in (A0["seed"], self.PW, A0["dmnemonic"].split()[0] + " " + A0["dmnemonic"].split()[1]):
                self.assertNotIn(secret, text); self.assertNotIn(secret, out); self.assertNotIn(secret, err)

            # it never writes over a file, and says so before asking for a password
            code, out, err = run(["wallet", "seal", "--out", t], A0["dmnemonic"], typed=[])
            self.assertEqual(code, 1); self.assertIn("already there", err); self.assertEqual(open(path, encoding="utf-8").read(), text)

            code, out, err = run(["wallet", "open", path], typed=[self.PW])
            self.assertEqual((code, err), (0, "")); self.assertIn(A0["address"], out)
            self.assertNotIn(A0["dmnemonic"].split()[0], out); self.assertIn("--show-phrase", out)
            code, out, err = run(["wallet", "open", path, "--show-phrase", "--oneline"], typed=[self.PW])
            self.assertEqual(code, 0); self.assertIn(A0["dmnemonic"], out)
            code, out, err = run(["wallet", "open", path, "--show-phrase", "--tongue", "demonic"], typed=[self.PW])
            self.assertEqual(d.decode(out.split("\n\n")[1])[0].hex(), A0["seed"])

            code, out, err = run(["wallet", "open", path, "--show-phrase"], typed=["the wrong password"])
            self.assertEqual((code, out), (1, "")); self.assertIn("does not open", err)

    def test_seal_into_the_current_folder(self):
        here = os.getcwd()
        with tempfile.TemporaryDirectory() as t:
            os.chdir(t)
            try:
                code, out, err = run(["wallet", "seal", "--rounds", "100000"], A1["demonic"], typed=[self.PW, self.PW])
            finally:
                os.chdir(here)
            self.assertEqual(code, 0, err); self.assertEqual(os.listdir(t), [A1["address"] + ".dmnemonic-wallet.json"])

    def test_seal_refusals_write_nothing(self):
        h, y = d.coven_split(secrets.token_bytes(32), 2, 2)[0]
        shard = " ".join(d.encode(y, d.GRIMOIRE, h))
        with tempfile.TemporaryDirectory() as t:
            for stdin, typed, why in ((A0["dmnemonic"], [self.PW, self.PW + "x"], "two passwords differ"),
                                      (A0["dmnemonic"], ["short", "short"], "at least 12 characters"),
                                      (A0["dmnemonic"], [], "nothing was typed"),
                                      (shard, [self.PW, self.PW], "coven shard"),
                                      ("not a phrase", [self.PW, self.PW], "words"),
                                      ("", [self.PW, self.PW], "no phrase given")):
                code, out, err = run(["wallet", "seal", "--out", t], stdin, typed=typed)
                self.assertEqual(code, 1, why); self.assertIn(why, err); self.assertEqual(os.listdir(t), [], why)
            code, out, err = run(["wallet", "seal", "--out", os.path.join(t, "missing")], A0["dmnemonic"], typed=[self.PW, self.PW])
            self.assertEqual(code, 1); self.assertIn("must be a folder that exists", err)
            code, out, err = run(["wallet", "seal", "--out", t, "--rounds", "5000"], A0["dmnemonic"], typed=[self.PW, self.PW])
            self.assertEqual(code, 1); self.assertEqual(os.listdir(t), [])

    def test_the_phrase_is_not_an_argument_of_wallet_seal(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            d.main(["wallet", "seal"] + A0["dmnemonic"].split())

    def test_open_of_the_fixed_file_and_of_junk(self):
        v = d.VECTORS["wallet"]
        with tempfile.TemporaryDirectory() as t:
            path = os.path.join(t, v["name"]); open(path, "w").write(json.dumps(v["file"]))
            code, out, err = run(["wallet", "open", path, "--show-phrase", "--oneline"], typed=[v["password"]])
            self.assertEqual(code, 0, err); self.assertIn(A0["address"], out); self.assertIn(A0["dmnemonic"], out)
            junk = os.path.join(t, "junk.json"); open(junk, "w").write("{}")
            self.assertEqual(run(["wallet", "open", junk], typed=["x" * 12])[0], 1)
            self.assertEqual(run(["wallet", "open", os.path.join(t, "absent.json")], typed=["x" * 12])[0], 1)


if __name__ == "__main__":
    unittest.main()
