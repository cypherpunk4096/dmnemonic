# Usage

dmnemonic comes in two forms that share one format ([SPEC.md](SPEC.md)) and one set of test vectors:

- **`dmnemonic.py`**: a command-line tool and translator. Python 3.8+ standard library only.
- **`dmnemonic.html`**: a single offline web page. Open it from disk in any modern browser.

Both work without a network. A third piece, **`tools/pqaddr`**, is an optional Go helper that turns
a post-quantum master phrase into its Algorand address ([QUANTUM.md](QUANTUM.md)).

## Install

```sh
git clone https://github.com/cypherpunk4096/dmnemonic
cd dmnemonic
./dmnemonic.py selftest
```

Nothing to install. To use the post-quantum address helper (needs Go ≥ 1.24 and a C compiler):

```sh
(cd tools/pqaddr && go build -o pqaddr .)
./dmnemonic.py selftest     # now also checks go-algorand's PQ vector
```

The CLI finds the helper at `tools/pqaddr/pqaddr`, on your `PATH`, or at `$DMNEMONIC_PQADDR`.

## The command line

```
dmnemonic [--lexicon FILE] {summon, reveal, translate, split, bind, wallet, selftest, lexicon}
```

Every command except `selftest` and `lexicon` runs the self-test first and refuses to touch a key if it fails.

**Secrets are read from standard input.** `reveal`, `translate`, `split`, `bind` and `wallet seal` take the
phrase or the shards from stdin: run the command, then type or paste when asked, or pipe the words in.

```sh
./dmnemonic.py reveal                      # asks for the phrase; what you type is not shown
./dmnemonic.py reveal < phrase.txt         # or reads it from a file or a pipe
```

- On a terminal the prompt hides your typing, so the words do not stay on screen or in the scroll-back. You
  cannot see a typing mistake either: a wrong word is caught by the checksum and named in the error.
- Numbers, full stops and commas are ignored, so the numbered list that `summon` prints can be given back as it is.
- A phrase given as arguments (`./dmnemonic.py reveal crisp sheriff …`) still works, and prints a warning.
  Arguments can be read by any user of the machine in the process list while the command runs, and the shell
  writes them to its history file. Use the argument form only for published test keys, as the examples below do.
- The output is not hidden: `translate`, `split`, `bind` and `summon` print secret words. Clear the terminal when
  you are done.

One global option comes before the command: `--lexicon FILE` loads a wordlist made by `tools/hellfire.py` and
makes the `corpus` tongue available ([HELLFIRE.md](HELLFIRE.md)).

The tongues: `dmnemonic` (Algorand's words, what wallets read), `demonic` (the grimoire), `hellfire` (4,096
words, 25 to a phrase, a 44-bit checksum), `luv` (2,048 words of abundance and sharing, [LUV.md](LUV.md)) and `corpus` (your own wordlist, with `--lexicon`).

### summon: create a new key

```sh
./dmnemonic.py summon                       # ordinary Algorand account, both tongues
./dmnemonic.py summon --gloss               # add the meaning of each demonic word
./dmnemonic.py summon --tongue demonic      # print one tongue: dmnemonic | demonic | hellfire | luv | corpus
./dmnemonic.py summon --tongue all          # all three built-in tongues; the default, both, is dmnemonic and demonic
./dmnemonic.py summon --quantum             # post-quantum Falcon-1024 master phrase
./dmnemonic.py summon --incantation -       # mix extra text into the randomness; typed unseen
./dmnemonic.py summon --incantation "…"     # the same as an argument: it then shows in the process list and history
```

Output: the kind of key, its address (or, for `--quantum`, its seed id and, with the helper, its PQ
address), then the 25 numbered words in each tongue. In dmnemonic and demonic the 25th word is the checksum.
In hellfire the checksum is 44 bits: the last three words and the low eight bits of the word before them.

### reveal: check a phrase and show its address

```sh
./dmnemonic.py reveal                       # the phrase is read from stdin
./dmnemonic.py reveal --pq                  # read it as a post-quantum master phrase
```

Any tongue works. The tongue is detected from the words. Unique prefixes are accepted (4+
letters for dmnemonic, 6+ for demonic), and mistakes get a suggestion (shown here with the published RFC 8032
test key given as arguments):

```
$ ./dmnemonic.py reveal cernunloch aetherfinn thelemator rubedovash azothlir babalonmor dagdahael tuathrin imbasrin goetiapra imbolcquor annwnroth zacarrin sluacor albedoyth cernunquor manannbal umbrazael brigidgoth machator machamor paimoncarn dreoifael draoizael vassagogal
✗ unknown demonic word(s): 'dreoifael' (did you mean 'draoifael'?)
```

A 26-word coven shard is recognised and reported as a shard.

### translate: convert between tongues

```sh
./dmnemonic.py translate                    # to the other tongue; the phrase is read from stdin
./dmnemonic.py translate --to dmnemonic     # explicit target: dmnemonic | demonic | hellfire | luv | corpus
./dmnemonic.py translate --gloss            # with meanings
./dmnemonic.py translate --oneline          # one line, ready to paste into a wallet
```

Shards translate too: the header word is kept, so a shard stays a shard.

Example, using the RFC 8032 test key (never use a published key for funds):

```
$ ./dmnemonic.py translate --oneline cernunloch aetherfinn thelemator rubedovash azothlir babalonmor dagdahael tuathrin imbasrin goetiapra imbolcquor annwnroth zacarrin sluacor albedoyth cernunquor manannbal umbrazael brigidgoth machator machamor paimoncarn draoifael draoizael vassagogal
crisp sheriff solution ten remove object chair enhance future rather biology era myth image swap crash coffee scatter buffalo depart day twist advance about unfair
```

### split: form a coven

```sh
./dmnemonic.py split -k 3 -n 5                    # 3-of-5, in the phrase's own tongue; the phrase is read from stdin
./dmnemonic.py split -k 2 -n 3 --tongue demonic   # choose the shard tongue: dmnemonic | demonic | hellfire | luv | corpus
./dmnemonic.py split --pq -k 3 -n 5               # show the PQ identity above the shards
```

Limits: 2 ≤ k ≤ n ≤ 15. The defaults are `-k 3 -n 5`. Each shard is 26 words. **Write down the address printed
above the shards and keep it with each shard**: it is the only thing a later bind of exactly *k* shards can be
compared with.

### bind: restore from shards

```sh
./dmnemonic.py bind                         # asks for one shard at a time, unseen; an empty line ends
./dmnemonic.py bind < shards.txt            # or one shard per line from a file or a pipe
./dmnemonic.py bind --tongue demonic --gloss
./dmnemonic.py bind --pq
./dmnemonic.py bind "<shard>" "<shard>" "<shard>"     # older form, each shard one quoted argument; warns
```

Shards can be in different tongues and in any order. `--tongue` chooses the tongue the restored phrase is
printed in (default dmnemonic).

- **More than *k* shards:** the extra ones are cross-checked, so shards from two different covens are detected
  rather than producing a wrong key.
- **Exactly *k* shards:** there is nothing to cross-check. If the shards come from two different splits, each
  with a good checksum, the result is a wrong key and no error. `bind` therefore says the result is
  **unconfirmed** when exactly *k* shards were given (it prints `NOT CONFIRMED` above the address, and a note). Compare the address it prints with the address recorded
  when the coven was formed, or give one more shard.

### wallet: seal a key in a password-protected file

```sh
./dmnemonic.py wallet seal                  # phrase from stdin, password typed twice unseen; writes <address>.dmnemonic-wallet.json
./dmnemonic.py wallet seal --pq             # the phrase is a post-quantum master phrase; the file is named pq-<seed id>
./dmnemonic.py wallet seal --out DIR        # write into DIR (it must exist) instead of the current folder
./dmnemonic.py wallet seal --rounds N       # PBKDF2 rounds, 100,000 to 20,000,000 (default 600,000)
./dmnemonic.py wallet open <file>           # asks for the password; prints the kind and the address
./dmnemonic.py wallet open --show-phrase <file>           # also prints the phrase
./dmnemonic.py wallet open --show-phrase --tongue demonic --oneline <file>
```

The key is sealed with PBKDF2-HMAC-SHA-512 (600,000 rounds) and AES-256-GCM. The password must be at least 12
characters. `seal` never writes over a file, makes the file readable by its owner only, and opens it again with
the same password before saying it was written. `open` shows the phrase only with `--show-phrase`. Files written
by the page open in the CLI and the other way round. A lost password cannot be recovered. Format, limits and
what it does not protect against: [WALLET.md](WALLET.md).

### selftest

Runs the known-answer tests and reports which passed. It exits non-zero on failure.

### lexicon

```sh
./dmnemonic.py lexicon                       # the 2,048 demonic words, one per line, index order
./dmnemonic.py lexicon --gloss               # with index and meaning; print this as an offline translation table
./dmnemonic.py lexicon --tongue hellfire     # the 4,096 hellfire words (also: demonic, luv, corpus)
./dmnemonic.py lexicon --tongue hellfire --id    # only the SHA-256 that names the wordlist
```

### tools/hellfire.py: a tongue from books

```sh
tools/hellfire.py -o my.lexicon book1.txt book2.txt
./dmnemonic.py --lexicon my.lexicon translate --to corpus
```

Options (`--dictionary`, `--size`, `--min`, `--max`, `--prefix`) and the one hard rule, keep the wordlist with
the phrase, are in [HELLFIRE.md](HELLFIRE.md).

## The web page

Open `dmnemonic.html` from disk. It loads nothing from any host and uses no library. Six tabs:

| tab | what it does |
|---|---|
| **Summon** | Choose *Account* (ed25519) or *Quantum* (Falcon-1024), optionally add an incantation, and choose **Summon**. Shows the sigil, the address or seed id, the wallet words, the same key in the chosen tongue, and the **Seal** check, which takes words of any tongue. |
| **Address & translate** | Paste a phrase or shard in any tongue. Shows its identity and the tongues. Tick *post-quantum master phrase* to read it as PQ. |
| **Coven** | Split a phrase into k-of-n shards in any tongue, or paste shards (one per line) to bind them. With exactly *k* shards the page marks the result **unconfirmed**: compare the address with the one recorded at the split. |
| **Lore** | How mnemonics are made, the tongues, quantum mode, and the safeguards. |
| **Words** | Browse and search every word of hellfire, luv or demonic. Luv and demonic words are shown with the wallet word they stand for; hellfire words do not pair one to one. |

Controls on every tab. The reveal, Banish and Shred controls appear once there is a key or a typed secret on the page:

- **Hold to reveal**: words are blurred by default. Press and hold the button (or hold Space or Enter on it) for about a second to show them. A countdown runs for the time set in **for** (15, 30 or 60 s), then they blur again. Tap the button during the countdown to hide them at once.
- **Peek**: press and hold a single word or shard to see just that one while you hold it.
- Switching tabs or minimising the window blurs everything again at once. A window that only loses focus and stays visible (beside another window, on a second screen) may stay revealed until the countdown ends: hide the words yourself before you look away.
- **Banish all**: fills the key bytes with zeros and clears the page. It also runs after 5 idle minutes.
- **Shred**: a switch, off by default. When it is on, the page overwrites key buffers and the input boxes before it clears them, using your own processor (nothing is sent anywhere). Limit: a browser cannot overwrite strings it has already copied internally, such as text that was typed, shown or copied, so some of it can stay in memory until the browser is closed. Shred makes less of it stay; it does not make none.
- **Copy** buttons put text on the clipboard. The page tries to clear it 30 seconds later, and clears it only when the browser lets it: the page must still be focused, and Firefox and Safari also want a recent click or key press. When it cannot clear the clipboard the page says so; copy something else to push the phrase out. The idle Banish cannot clear the clipboard. A clipboard manager keeps its own history whatever the page does.
- **Theme**: seven themes. **hellfire** is the default; **luv**, **cypherpunk**, **algofi**, **terminal**, **paper** and **ice** are the others. The theme also picks the tongue shown first: hellfire and luv show their own words, the rest show demonic. A theme changes nothing about the key.
- **Tongue switch** (hellfire, luv, demonic): changes the words without changing the theme. It never lifts the blur.

### The wallet file

When a key is on the page, the page can seal it under a password and hand you a file to save,
`<address>.dmnemonic-wallet.json`. To open one, choose the file and type the password; the page reads it from
your disk and makes no request. Nothing is uploaded and nothing is kept in browser storage. The password must be
at least 12 characters; sealing and opening each take a moment because of the 600,000 rounds. See
[WALLET.md](WALLET.md) for the format and the limits, the first of which is that a weak password makes a weak file.

The status chips show the self-test result, whether the browser is online, and whether this is the
local file or a hosted copy. Use the local file, offline, for real keys. Hosted copies are for
learning and testnet.

## Building the page

The page is assembled from `src/`:

```sh
./build.py
```

| output | purpose |
|---|---|
| `dmnemonic.html` | the standalone page, with a Content-Security-Policy that blocks all network access |
| `dist/demonic-creator.html` | the same page without the document skeleton, for hosts that add their own |
| `dist/SHA256SUMS` | hashes of both outputs |

`build.py` also copies the page into `~/DeltaVerse/pages/` if that directory exists. Run `./build.py --help`
first if your copy has it: older copies have no options at all and run a full build whatever argument they are
given, writing the three outputs above and that copy outside the repository.

Environment variables read by `build.py`:

| variable | default | what it sets |
|---|---|---|
| `DMNEMONIC_ORIGIN` | `https://deltaverse.pythai.net` | the site the page belongs to: canonical, Open Graph and JSON-LD URLs |
| `DMNEMONIC_SITE` | `<origin>/dmnemonic` | the page's own address, when it is not under the origin |
| `DMNEMONIC_OG` | `<origin>/gfx/og-dmnemonic.png` | the address of the share picture |
| `DMNEMONIC_SITE_OUT` | unset | a folder to write the site into: `index.html` with the flip deck, `dmnemonic.html`, the three pictures, the share cards `og-dmnemonic.png` and `share.jpg`, and `SHA256SUMS.txt` ([ops/README.md](../ops/README.md)) |
| `DMNEMONIC_PERMAWEB` | unset | set to `1` to stop the build when a file is over the permaweb's free size |

Changing the first three changes the bytes of `dmnemonic.html` and so its hash. Build once more with none of
them set before committing, so the tracked file and `dist/SHA256SUMS` stay the usual ones.

The standalone page also gets the search and sharing head from `src/head.html`: description,
canonical URL, Open Graph and Twitter cards, JSON-LD (`WebApplication`, `SoftwareSourceCode`,
`BreadcrumbList`), theme colours, the SVG favicon and the Apple touch icon (both inlined as data
URIs, which the page's CSP allows). URLs point at `https://deltaverse.pythai.net/dmnemonic` by
default: that is the canonical address written into the repository's `dmnemonic.html`. The page's own site,
`https://dmnemonic.pythai.net/`, is built with `DMNEMONIC_SITE` and names itself as canonical
([ops/README.md](../ops/README.md)). Set `DMNEMONIC_ORIGIN` to host it elsewhere:

```sh
DMNEMONIC_ORIGIN=https://example.org ./build.py
```

The sharing card is served separately, at `<origin>/gfx/og-dmnemonic.png`. Its sources are in
`assets/`: `favicon.svg`, `og.html`, and `render.py`, which re-renders `og-dmnemonic.png` and
`apple-touch-icon.png` (development only; it needs Playwright).

## Mobile

The page is laid out for phones from 360 px wide:

- tap targets are at least 44 px tall;
- inputs use 16 px text, so iOS does not zoom in on focus;
- the section tabs scroll sideways and stick to the top;
- **Hold to reveal**, the timer and **Banish all** sit in a bottom bar that clears the home indicator;
- words show in two columns.

## Tests

```sh
python3 -m unittest discover tests
```

The tests cover round trips in every tongue, checksum rejection, legacy-length rejection, the coven
(any *k* of *n*, too few shards, mixed covens when more than *k* shards are given), the PQ seed derivation,
the hellfire and luv lists and their phrases, wordlists made from books, the command line's stdin and argument forms, and
the wallet file (seal, open, and refusal of a wrong password or an edited file). Some tests are **skipped**
unless their outside piece is present, and the summary line says so: with `algosdk` installed 100 random keys
are compared against it; with `tools/pqaddr` built go-algorand's PQ address vector is re-derived; with `node`
installed `tests/test_twins_js.py` runs the page's engine beside the Python tool on random keys. A run that
reports skipped tests has not made the comparisons it skipped: `python3 -m unittest discover tests -v` names them.
