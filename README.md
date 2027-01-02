# ⛧ dmnemonic

**Algorand keys, kept as words.** dmnemonic creates Algorand accounts, ordinary ed25519 and
native post-quantum Falcon-1024, and writes each one as:

- a **dmnemonic**: the standard 25-word Algorand phrase that every wallet reads, which can be split
  into a k-of-n **coven** so no single keeper holds the key; and
- a **demonic** phrase: the same key in a 2,048-word grimoire built from Old Irish, Welsh and Gaulish
  roots fused with Enochian, Goetic, Kabbalistic and alchemical names.
- a **hellfire** phrase: the same key again in 25 words with a 44-bit checksum, from a list of 4,096 built from the names sacred
  texts give the place of the dead and its fire. And `tools/hellfire.py` makes further tongues from any books you supply.
  See [docs/HELLFIRE.md](docs/HELLFIRE.md)
- a **luv** phrase: the same 25 numbers as the wallet phrase, in 2,048 words of abundance and sharing
  (`shambabloom`, "the farm · bloom"). See [docs/LUV.md](docs/LUV.md)

```
dmnemonic   crisp          sheriff        solution       ten              remove      …
demonic     cernunloch     aetherfinn     thelemator     rubedovash       azothlir    …
            horned one ·   fifth element  will ·         the reddening ·  universal
            lake           · bright       tower          invocatory       solvent · sea
```

The two phrases are the same 25 numbers. Translate a demonic phrase back and Pera, Defly, `goal` and
algosdk import the same account. Nothing about the key changes, only the words used to remember it.
(The example is the RFC 8032 test key. Never put funds on a published key.)

Live pages, both for learning and testnet (make real keys from the local file, offline):

- **https://dmnemonic.pythai.net/** is the page's own site, served from [`ops/`](ops/README.md). Its front page
  carries the project logo, three pictures on a card that turns, loaded from that same server.
- **https://deltaverse.pythai.net/dmnemonic** is a landing page ([`ops/landing.html`](ops/landing.html)) that opens the
  first address after three seconds. The file to save is https://dmnemonic.pythai.net/dmnemonic.html, the same bytes as
  `dmnemonic.html` in this repository.

Both answered on 2027-01-02. A hosted page is only as good as its server on that day: see
[docs/SUMMON.md](docs/SUMMON.md), step 1, before trusting either with anything.

---

## Contents

- [Why](#why)
- [Quick start](#quick-start)
- [How a mnemonic is made](#how-a-mnemonic-is-made)
- [The two tongues](#the-two-tongues)
- [The coven](#the-coven)
- [The wallet file](#the-wallet-file)
- [Quantum](#quantum)
- [Safeguards](#safeguards)
- [Repository layout](#repository-layout)
- [Documentation](#documentation)
- [Check status](#check-status)
- [License](#license)

## Why

A seed phrase has three jobs: be copied correctly, be remembered or stored safely, and survive the
person who wrote it. Standard phrases do the first job well and leave the other two to the user.

- **Memory.** `cernunloch aetherfinn thelemator` is a sequence of images: the horned one at the lake,
  the bright fifth element, the tower of will. People have memorised myth for millennia; few memorise
  `crisp sheriff solution`. The demonic tongue turns the phrase into something a memory palace can hold.
- **Custody.** A single sheet of paper is a single point of failure. The coven spreads the key across
  keepers so that any *k* restore it and fewer learn nothing.
- **The quantum horizon.** Algorand accounts have been ed25519, which a large quantum computer would
  break. Since consensus v42, Algorand has native **Falcon-1024** accounts. dmnemonic creates
  their master phrases, shards them, and derives their addresses with Algorand's own Falcon code.

## Quick start

**In a browser:** open `dmnemonic.html` from disk, check that **self-test passed** is shown, and
choose **Make a new key**. The page has eight themes: hellfire (the default), luv, brain, cypherpunk, algofi, terminal, paper
and ice. The hellfire and luv themes open with their own words and the others with demonic; a switch beside the
phrase changes the words alone.

**On the command line** (Python 3.8+, standard library only):

```sh
git clone https://github.com/cypherpunk4096/dmnemonic && cd dmnemonic
./dmnemonic.py selftest                           # known-answer tests
./dmnemonic.py summon --gloss                     # a new account, both tongues, with meanings
./dmnemonic.py translate --to dmnemonic           # demonic → wallet words; the phrase is read from stdin
./dmnemonic.py split -k 3 -n 5                    # form a 3-of-5 coven; the phrase is read from stdin
./dmnemonic.py bind                               # restore: one shard per line on stdin, an empty line ends
./dmnemonic.py wallet seal                        # seal a key under a password into a wallet file
./dmnemonic.py wallet open <file>                 # open it again
```

Commands that take a secret (`reveal`, `translate`, `split`, `bind`, `wallet seal`) read it from **standard
input**: type or paste it when asked (on a terminal the typing is hidden), or pipe it in. A phrase given as an
argument still works, with a warning, because arguments are visible in the process list and are kept in shell
history.

**Post-quantum** (needs Go and a C compiler for the address helper):

```sh
(cd tools/pqaddr && go build -o pqaddr .)
./dmnemonic.py summon --quantum --gloss
```

Full reference: [docs/USAGE.md](docs/USAGE.md). The ceremony for real funds:
[docs/SUMMON.md](docs/SUMMON.md).

## How a mnemonic is made

A key is a large random number. Mnemonics make it copyable by cutting it into 11-bit pieces and
replacing each piece with one of 2,048 (2¹¹) words.

**BIP-39** (Bitcoin, Ethereum) takes 128–256 bits of entropy, appends a few SHA-256 checksum bits and
encodes them as 12–24 words. The phrase is then stretched with PBKDF2-HMAC-SHA512 (2,048 rounds, salt
`"mnemonic"` + optional passphrase) into a 64-byte seed, from which BIP-32/44 derive a tree of keys.

**Algorand** keeps the wordlist and drops everything else. The phrase *is* the key:

```
seed     = 32 random bytes                                   256 bits
words    = seed as 11-bit numbers, little-endian             24 words (264 bits; the top 8 are zero)
checksum = SHA-512/256(seed)[0:2], low 11 bits               word 25
pub      = Ed25519(seed)                                     RFC 8032
address  = base32( pub ‖ SHA-512/256(pub)[-4:] )             58 characters
```

There is no passphrase, no stretching and no derivation tree. That directness is what makes the
demonic tongue possible: a new wordlist over the same numbers is a perfect translation.

## The two tongues

| | dmnemonic | demonic |
|---|---|---|
| wordlist | BIP-39 English (Algorand's) | the grimoire: 64 roots × 32 endings |
| word for index *i* | `english[i]` | `ROOTS[i >> 5] + ENDINGS[i & 31]` |
| read by wallets | yes | no: translate first |
| prefixes accepted | 4+ letters | 6+ letters |
| example | `crisp` | `cernunloch`, "the horned one · lake" |

The 64 **roots** are Irish, Welsh and Gaulish names (druid, the mound-folk, the ogham alphabet, the
fire-feasts, the Morrígan, the Dagda, Manannán, Cernunnos…) and names from the Enochian of Dee and
Kelley, the *Ars Goetia*, Kabbalah and alchemy (zorge, madriax, Abraxas, AGLA, azoth, nigredo, the
qliphoth, Paimon, Vassago, Bael…). The 32 **endings** are mostly Irish words (*mór* great, *dún*
fortress, *lir* sea, *carn* cairn, *loch* lake) plus invented invocatory endings. The full tables,
sources and meanings are in [docs/LORE.md](docs/LORE.md).

[Hellfire](docs/HELLFIRE.md) and [luv](docs/LUV.md) have their own pages.

The grimoire adds no cryptographic strength. A demonic phrase is exactly as strong as its dmnemonic
twin.

## The coven

The *decentralized* in dmnemonic. Shamir's secret sharing over GF(2⁸) splits the 32-byte key into *n*
shards (n ≤ 15), any *k* of which reconstruct it. With fewer than *k*, every possible key is equally
likely, so the secrecy does not depend on computational limits and quantum computers do not affect it.

- Each shard is **26 words**: a header word (format version, threshold, shard number) and a 25-word body. In
  dmnemonic and demonic the body is 24 share words and one checksum word. In hellfire it is 256 share bits and a
  44-bit checksum packed into 25 twelve-bit words, so there is no single checksum word
  ([docs/SPEC.md](docs/SPEC.md) §4 and §5).
- Shards can be written in any tongue and bound in any order and any mix of tongues.
- Supplying more than *k* shards triggers a consistency check that catches shards from different covens.
- **With exactly *k* shards there is nothing to check against.** Shards from two different splits, each with a
  good checksum, then bind to a wrong key without an error. The page and the CLI say the result is
  **unconfirmed** in that case. Compare the address with the one written down when the coven was formed, or add
  one more shard.

## The wallet file

A second way to keep a key, beside paper: the page and the CLI can seal the 32-byte key under a password and
write it to your own disk as `<address>.dmnemonic-wallet.json`. It opens again in the page or the CLI with no
network.

- The password is stretched with PBKDF2-HMAC-SHA-512, 600,000 rounds, into an AES-256-GCM key.
- The file names the address in clear. Nothing is uploaded and nothing is kept in browser storage: the browser
  hands you a file to save.
- **Limits.** A password seal is classical work and is only as strong as the password: a weak password is weak
  whatever the cipher. AES-256 keeps about 128 bits against Grover's search. This code is not audited. A wallet
  file is a copy of the key that can be stolen and attacked offline, which paper in a drawer cannot.

The format, field by field, and what it does and does not protect against: [docs/WALLET.md](docs/WALLET.md).

## Quantum

Algorand consensus **v42** enables native post-quantum accounts signed with **Falcon-1024**, scheme tag `f1`
(go-algorand PR #6639). Mainnet and testnet both reported v43 on 2026-12-31, which carries the v42 setting
forward. The backup is a 25-word phrase over 256 bits of master entropy:

```
falcon_seed = SHA-512/256("PQK" ‖ "f1" ‖ entropy)
pk, sk      = Falcon-1024 deterministic keygen(falcon_seed)
address     = SHA-512/256("PQA" ‖ "f1" ‖ salt ‖ pk)     salt: lowest value that is not an Ed25519 point
```

dmnemonic creates these master phrases in both tongues, shards them, and computes the Falcon seed.
The small Go helper `tools/pqaddr` links Algorand's own Falcon library to derive the address. It
reproduces go-algorand's test vector exactly (`ZEJ4BLG3…QTARXU` for entropy `01…20`). Algorand's own tool
gives the same address: `algokey pq import -S f1 -m "<25 dmnemonic words>" -k pq.key`, then
`algokey pq info -k pq.key` (the full form and the versions it was read against are in
[docs/QUANTUM.md](docs/QUANTUM.md) §1.3).

> **Never import a post-quantum master phrase into an ordinary wallet.** The same 32 bytes are a
> valid ed25519 seed, and an Algorand ed25519 address *is* its public key. Once that address is shown,
> shared or funded (it does not need to sign anything), an ed25519 key made from your master phrase is
> public, and a quantum attacker could sign for that ed25519 account. The phrase would also sit in
> software that does not treat it as a post-quantum secret. What this does and does not expose is set
> out in [docs/QUANTUM.md](docs/QUANTUM.md) §1.4.

[docs/QUANTUM.md](docs/QUANTUM.md) covers the practical side in full. It also contains a
doctoral-level technical survey of Falcon: its lineage from GGH through GPV and NTRU trapdoors to
fast Fourier sampling, the construction, Algorand's deterministic profile, implementation hazards,
and references.

## Safeguards

| safeguard | where |
|---|---|
| Known-answer self-test (RFC 8032 Ed25519, SHA-512/256, stored algosdk mnemonic and address vectors, grimoire, hellfire, PQ seed, AES-256-GCM and the wallet file, and this project's own coven vectors) runs at page load and before every CLI command that touches a key. Any failure stops the tool from creating or reading keys. The coven has no outside reference implementation behind it: algosdk has no Shamir sharing. | page, CLI |
| Randomness only from the OS or browser CSPRNG. An incantation, or your mouse movement, is hashed into it and never replaces it. A [brain wallet](docs/BRAIN.md) is the exception: its key comes from your phrase. | both |
| No network: the standalone page's Content-Security-Policy is `default-src 'none'`, it loads nothing from any host and uses no library. The hosted front page at dmnemonic.pythai.net is the one exception: it loads its three pictures from its own server. | page |
| Hidden words are not in the page: dots stand in their place, and the words are worked out from the key only while shown. Revealing takes a **press and hold** and lasts for a countdown (30 s, 1 or 2 minutes). Holding one word shows that word alone. A change of tab or window hides everything. **Limit:** malware, a camera, or an extension reading the page while the words are shown still sees them. A **Check** step checks three random words against your paper copy. | page |
| **Clear page** fills the key buffers the page holds with zeros and clears the page, and also runs after 5 idle minutes. | page |
| **Shred**, a switch that is off by default. When on, the page overwrites key buffers and input boxes before clearing them, using your own processor. **Limit:** a browser cannot overwrite strings it has already copied internally (text that was in an input box, on screen, or on the clipboard), so Shred lowers what is left in memory and does not promise none. Closing the browser, or shutting down a live system, is the stronger step. | page |
| Clipboard: after a **Copy** the page tries to clear the clipboard 30 s later. A browser only allows that while the page is focused and, in Firefox and Safari, shortly after a click or key press, so the page clears the copy only when the browser lets it and **says so when it cannot**. Then clear it yourself: copy something else. The idle clear cannot clear the clipboard. Clipboard history tools keep their own copies in any case. | page |
| Secrets are read from standard input, not from arguments, so they stay out of the process list and shell history. An argument still works and prints a warning. | CLI |
| The wallet file is sealed with a password (PBKDF2-HMAC-SHA-512, 600,000 rounds; AES-256-GCM) and written only to your own disk. See its limits in [docs/WALLET.md](docs/WALLET.md). | page, CLI |
| Inputs disable autocomplete and spellcheck, since some browsers send spellcheck text off-device. | page |
| PQ entropy is passed to the helper on stdin, never in argv. The helper never prints the private key. | `tools/pqaddr` |
| Status chips show self-test, network and local-versus-hosted state. | page |
| Mobile layout: 44 px touch targets, 16 px inputs (no iOS zoom), a top bar that stays in view, one full-width button for each step. | page |

## Repository layout

```
dmnemonic.py            CLI and translator (Python, standard library only)
dmnemonic.html          standalone offline page (built)
src/core.js             browser engine: SHA-512/256, Ed25519, packing, coven, self-test
src/ui.html             page markup, styles and UI logic
src/brain.js            the brain wallet (docs/BRAIN.md)
src/head.html           theme colour and favicon; search and sharing data is on the landing page only
src/flipdeck.html       the logo on the hosted front page: three pictures on a card that turns (a reusable template)
assets/                 favicon, Apple touch icon, sharing card and their renderer
assets/hero/            the three flip-deck pictures, the share picture, and hero.json naming them
build.py                assembles src/ into dmnemonic.html and dist/, and the site folder for ops/
dist/                   page fragment for hosting, and SHA256SUMS
tools/pqaddr/           Go helper: PQ master entropy → Algorand Falcon-1024 address
tools/hellfire.py       makes a 4,096-word tongue from books you supply
ops/                    how dmnemonic.pythai.net is served: two Apache sites and their README
vectors.json            test vectors shared by every implementation
tests/                  unit tests (python3 -m unittest discover tests)
docs/                   SPEC, USAGE, SUMMON, WALLET, QUANTUM, HELLFIRE, LUV, LORE
LICENSE*                dual license: GPL-3.0-or-later (client side), MIT (backend)
```

## Documentation

| document | contents |
|---|---|
| [docs/SUMMON.md](docs/SUMMON.md) | the ceremony: check the file, go offline, self-test, summon, write, seal, coven, banish, test recovery |
| [docs/USAGE.md](docs/USAGE.md) | the commands and their options, the web page, building, tests |
| [docs/WALLET.md](docs/WALLET.md) | the wallet file: its format field by field, what it protects against and what it does not |
| [docs/HELLFIRE.md](docs/HELLFIRE.md) | the third tongue of 4,096 words, and tongues made from books with `tools/hellfire.py` |
| [docs/LUV.md](docs/LUV.md) | the luv tongue: its 64 roots and 32 endings, and what it is not |
| [docs/BRAIN.md](docs/BRAIN.md) | The brain wallet: its rule, its dangers, and movement as randomness |
| [docs/QUANTUM.md](docs/QUANTUM.md) | Algorand PQ accounts in practice, and a technical survey of Falcon with references |
| [docs/LORE.md](docs/LORE.md) | how mnemonics came to be, the two tongues, all 64 roots and 32 endings with sources, the coven, the sigil |
| [docs/SPEC.md](docs/SPEC.md) | the format, precise enough to implement, with test vectors |
| [ops/README.md](ops/README.md) | how dmnemonic.pythai.net is built and served, and the same folder on the permaweb |

## Check status

What has been checked, by what, and what you can run again yourself. Nothing here is an audit.

- **dmnemonic phrase and address against algosdk.** `tests/test_dmnemonic.py` re-derives 100 random keys with
  **algosdk** and compares. That test is skipped when algosdk is not installed. Without it, the check is the
  stored algosdk and RFC 8032 vectors in `vectors.json`, which the self-test reads every time.
- **PQ address against go-algorand.** `tools/pqaddr` re-derives the address in go-algorand's own `algokey` test
  (`ZEJ4BLG3…QTARXU`). The test and the self-test line are skipped when the helper is not built; the Falcon seed
  for the same vector is always checked.
- **The browser engine against the Python engine.** Both are self-tested against the same `vectors.json`, which
  `build.py` writes into the page. `tests/test_twins_js.py` runs the page's engine (`src/core.js` and
  `src/wallet.js`) under node beside `dmnemonic.py` on random keys: phrases in every tongue, shards and binds
  in both directions, and wallet files sealed by one and opened by the other. That test is skipped when node is
  not installed, and it runs the engine outside a browser, so it does not show how any one browser behaves.
- **The coven** is checked against this project's own fixed-coefficient vector and by round trips. There is no
  outside reference implementation for it.
- **The wallet file.** The page and the Python tool each seal and open one fixed file from `vectors.json`, and
  the Python tool's inline AES-256-GCM is self-tested against test cases 13 and 16 of the GCM specification.
  That shows the two agree; it is not a review of the design. See [docs/WALLET.md](docs/WALLET.md).
- **Not externally audited.** Read the code (it is short) and follow [SUMMON.md](docs/SUMMON.md) for
  anything of value.

Requirements: Python ≥ 3.8 built against OpenSSL with SHA-512/256 (standard on current Linux and
macOS); any modern browser; Go ≥ 1.24 and a C compiler for `tools/pqaddr`.

## License

dmnemonic is **dual-licensed by component**:

| component | files | license |
|---|---|---|
| **client side**: the browser encryption engine and page | `src/core.js`, `src/ui.html`, `src/flipdeck.html`, `dmnemonic.html`, `dist/` | [GPL-3.0-or-later](LICENSE-GPL-3.0) |
| **backend**: the CLI and translator, the PQ helper, the corpus tool, build, tests, vectors, docs | `dmnemonic.py`, `tools/pqaddr/`, `tools/hellfire.py`, `build.py`, `assets/render.py`, `tests/`, `vectors.json`, `docs/` | [MIT](LICENSE-MIT) |

Each file in the table names its license in an `SPDX-License-Identifier` line, and that line is what decides.
**Not yet named anywhere:** `src/head.html`, `assets/favicon.svg` and `assets/og.html` carry no SPDX line (the
first two are built into the page, so they travel with the client side); the pictures in `assets/` and
`assets/hero/`, and the files in `ops/`, are not listed in `LICENSE`. Ask before reusing those. Anyone who ships a modified
version of the page that creates keys in people's browsers must publish their changes under the GPL,
so users can always inspect the code that handles their keys. The backend stays permissive, so
wallets and services can embed it.

Copyright (C) 2026 Professor Codephreak and the cypherpunk4096 contributors. Both licenses come
WITHOUT ANY WARRANTY.

Third-party material: the BIP-39 English wordlist embedded in `dmnemonic.py` is reused from the
BIP-39 specification, as every Algorand SDK does. The Falcon library that `tools/pqaddr` links at
build time (`github.com/algorand/falcon`, © 2017–2020 Falcon Project) is MIT-licensed. The helper also
links `filippo.io/edwards25519` (BSD-3-Clause), which it uses to test whether an address is a curve point.
Both are fetched by Go, not vendored here.
