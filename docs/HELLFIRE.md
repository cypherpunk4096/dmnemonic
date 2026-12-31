# Hellfire: a third tongue, and tongues made from books

dmnemonic writes one key in more than one tongue. The **dmnemonic** phrase is Algorand's own 25 words. The
**demonic** phrase is the same key in the grimoire. **Hellfire** is a third tongue for the same key, of 4,096
words and 25 to a phrase, and `tools/hellfire.py` makes further 4,096-word tongues from any books you give it.

Added 2026-12-24. The Python tool (`dmnemonic.py`) and the page (`dmnemonic.html`) both speak hellfire, and the
page's self-test checks that it writes the same phrases as the Python tool. Tongues made from books
(`tools/hellfire.py`) are in the Python tool only.

## What hellfire is

4,096 words: **64 roots × 64 endings**. That is 2¹², twelve bits a word, where Algorand's list and the grimoire
have 2,048 (eleven bits).

- **The roots** are names of the place of the dead, its fire, its keepers and its rivers, as the sacred texts of
  many traditions name them. Each root carries its source, and `--gloss` prints it.
- **The endings** are 64 plain dictionary words of fire, from ash, brand, char, cinder and ember to wildfire,
  comet, meteor and obsidian. `lexicon --tongue hellfire --gloss` prints them all.

A word is a root and an ending: `gehennaember`, `narakaforge`, `devnullash`.

| tradition | roots |
|---|---|
| Hebrew Bible, New Testament, 1 Enoch | gehenna, sheol, hades, tartarus, abaddon, tophet, hinnom, apollyon, abyssos, theion, gophrit, seraph, molech, azazel, rephaim, dudael |
| Quran | jahannam, saqar, hutama, laza, sair, jahim, hawiya, zaqqum, malik, zabaniya, iblis, sijjin, barzakh |
| Vedas, Puranas, Pali Canon, Buddhist sutras | naraka, avici, raurava, tamisra, kumbhi, yama, agni, patala, niraya, tapana, mara, preta, vaitar |
| Avesta and Zoroastrian texts | duzakh, druj, ahriman, atar, chinvat |
| Egypt and Mesopotamia | duat, ammit, apep, irkalla, kur, eresh, nergal |
| China, Japan, the Maya, the Aztecs, the Norse | diyu, yomi, jigoku, xibalba, mictlan, niflhel, muspell, nastrond, surtr |
| [blessed_are_the_bytes](https://github.com/Professor-Codephreak/blessed_are_the_bytes) (CC0) | devnull: "They went down alive into /dev/null" (The Book of Digital Numbers) |

**What this list is not.** It is not every sacred text of the world, and it is not every word of any of them:
it is 64 names, chosen by hand, spelled in plain a–z and sometimes shortened (`vaitar` for Vaitarani, `eresh`
for Ereshkigal, `kumbhi` for Kumbhipaka). The chapter-and-verse in each gloss was written from memory of the
texts and has not been checked line by line against editions; treat a reference as a pointer, and correct it
here if it is off. Many traditions are missing. The names are used as words; no doctrine is claimed.

## The 4,096-word phrase

A tongue of 4,096 words writes a key in **25 words**, as Algorand's phrase does: the 256 bits of the key, then a
**44-bit checksum** (the first 44 bits of SHA-512/256 over the same bytes the Algorand phrase checks), 300 bits
read twelve at a time from the top. A coven shard carries its header as one more word in front: 26.

- **It is our format.** No Algorand wallet reads a hellfire phrase. `translate --to dmnemonic` turns it into the
  25 words every wallet reads, and back.
- **The checksum is far longer** than the Algorand phrase's 11 bits. A wrong or misplaced word gets past 11 bits
  once in 2,048 times; past 44, less than once in seventeen trillion.
- **The first form is still read.** For an hour on 2026-12-24 a hellfire phrase was 22 words with an 8-bit
  checksum (23 for a shard). The tool and the page read those and write the 25-word form. An 8-bit checksum
  lets one wrong phrase in 256 through, so write an old phrase again in the 25-word form and check its address.
- **The exact packing**, bit by bit, is in [SPEC.md](SPEC.md) §5.

## 4,096 words and quantum compliance

The larger list is the 2¹² of cypherpunk4096, and it leaves room for a much longer checksum. **It does not make a key any safer
against a quantum computer, and nothing here claims that it does.** A wordlist is only a way of writing down
bits: 25 words of twelve bits and 25 words of eleven hold the same 256-bit key. What a quantum computer
threatens is the signature a key makes on-chain (Ed25519), and the answer to that is a post-quantum signature
scheme: see [QUANTUM.md](QUANTUM.md), the Falcon-1024 master phrase, which hellfire can write as it writes any
other 32 bytes.

## Why 25 words, and Algorand's post-quantum standard

**The count is arithmetic.** A key is 256 bits. Algorand's list has 2,048 words, 11 bits each: 24 words hold the
key and a 25th the checksum. Hellfire has 4,096 words, 12 bits each: the key alone would fit in 22. It is written
in 25 so that it is the length of an Algorand phrase, and the 44 bits the extra words give are all checksum.
Neither count changes the key: it is the same 256 bits.

**Algorand's post-quantum accounts** (Falcon-1024, scheme `f1`; [QUANTUM.md](QUANTUM.md)) are made from 32 bytes
of master entropy, backed up as a 25-word phrase in Algorand's own wordlist. The standard is in what is done with
those 32 bytes: the Falcon seed, the key and the address derived from them. It says nothing of other wordlists,
and `algokey pq import` reads only the 25-word phrase in Algorand's words (the full command, with the `-S f1`
and `-k` flags it needs, is in [QUANTUM.md](QUANTUM.md) §1.3).

Hellfire keeps to it in the one way a tongue can: it writes **the same 32 bytes**, exactly. A hellfire phrase of
a post-quantum master key reads back to Algorand's own 25 words and to the Falcon seed of go-algorand's test
vector, and a test holds it to that. `summon --quantum --tongue hellfire` and the page's Quantum mode both write
it. To use the key on Algorand, translate to the dmnemonic and give that to `algokey`.

## It adds no strength, and it is fixed

- A hellfire phrase is **exactly as strong** as its dmnemonic phrase: both are the same 256 bits. Whoever holds
  either holds the key.
- **The wordlist is fixed for good.** Its SHA-256 is pinned in `dmnemonic.py` (`HELLFIRE_ID`), and the tool will
  not start if the list ever differs:
  `661d30ed9304cad079971e4ed4b5bbe95605894dbe4303b14f4443bc5f71db93`
  (The first list, of 2,048 words, was published for under an hour on 2026-12-24 as `2d2dbca8…` and is replaced
  by this one. A 25-word hellfire phrase made in that hour is not read by this version.)
- Its words are apart from Algorand's and the grimoire's, so a phrase's tongue is known from its words.
- Keep the dmnemonic phrase as the master copy. It is the one every Algorand wallet reads.

```bash
python3 dmnemonic.py summon --tongue all --gloss          # one key in all three tongues
python3 dmnemonic.py translate --to hellfire <phrase...>  # any tongue to hellfire
python3 dmnemonic.py translate --to dmnemonic <phrase...> # and back
python3 dmnemonic.py split --tongue hellfire -k 3 -n 5 <phrase...>   # coven shards in hellfire
python3 dmnemonic.py lexicon --tongue hellfire --gloss    # the 4,096 words and their sources
python3 dmnemonic.py lexicon --tongue hellfire --id       # the SHA-256 that names the list
```

## Tongues made from books

`tools/hellfire.py` makes a 4,096-word tongue from a **corpus**: any plain-text books you supply. Bibles,
the Quran, the Gita, the Dhammapada, a dictionary, your own writing: the tool ships none of them and fetches
nothing. Use texts you have the right to use; many modern translations are in copyright.

```bash
tools/hellfire.py -o my.lexicon kjv.txt quran.txt gita.txt
tools/hellfire.py -o my.lexicon --dictionary /usr/share/dict/words kjv.txt quran.txt   # dictionary words only
python3 dmnemonic.py --lexicon my.lexicon translate --to corpus <phrase...>
python3 dmnemonic.py --lexicon my.lexicon reveal <corpus phrase...>
```

How the words are chosen, all of it fixed so the list can be made again:

1. Every run of letters is a word. Accents are dropped and capitals lowered; only a–z words are kept.
2. Kept: 4 to 10 letters, in the dictionary if one is given, and not a word of a built-in tongue.
3. No two words alike in their first four letters, so a word is told from its start, as in BIP-39. Of two that
   clash, the commoner is kept.
4. The 4,096 commonest are taken (ties go to the alphabet) and written in alphabetical order.
   `--size 2048` makes an eleven-bit tongue, packed as Algorand's phrase is.

The same books give the same list, in any order, on any machine. The list is named by its SHA-256, printed by
the tool and written in the file.

**The one hard rule.** A phrase in a corpus tongue can only be read with that exact wordlist. Keep the lexicon
file with the phrase, or the exact books and options to make it again. A different edition of a book is a
different list. Lose the list and the corpus phrase is unreadable, which is why the dmnemonic phrase stays the
master copy.

**More books, more words to choose from.** Adding books widens what the 4,096 are drawn from, and you can make
as many tongues as you like, one per corpus. The books must hold enough different words: 4,096 that differ in
their first four letters. The system dictionary alone gives them; one short book may not.

## Tests

`python3 -m unittest discover tests`: the hellfire list is fixed and apart from the others; fifty random keys
read the same in every tongue, 25 words in hellfire; every wrong word is caught; the first 22-word form is still read; coven shards bind in hellfire; the same books give the
same list in any order; a dictionary keeps only its words; a made lexicon is loaded and read back.
