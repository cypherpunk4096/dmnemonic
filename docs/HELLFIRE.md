# Hellfire: a third tongue, and tongues made from books

dmnemonic writes one key in more than one tongue. The **dmnemonic** phrase is Algorand's own 25 words. The
**demonic** phrase is the same key in the grimoire. **Hellfire** is a third wordlist over the same numbers, and
`tools/hellfire.py` makes further wordlists from any books you give it.

Added 2026-12-24, in the Python tool (`dmnemonic.py`, `tools/hellfire.py`). **The page (`dmnemonic.html`) does
not speak hellfire yet.**

## What hellfire is

2,048 words: **64 roots × 32 endings**, the same shape as the grimoire.

- **The roots** are names of the place of the dead, its fire, its keepers and its rivers, as the sacred texts of
  many traditions name them. Each root carries its source, and `--gloss` prints it.
- **The endings** are plain dictionary words of fire: ash, brand, char, cinder, ember, flame, flare, forge, fume,
  glow, pyre, scorch, sear, smoke, spark, torch, blaze, burn, coal, kiln, soot, tinder, wick, flint, lava, magma,
  molten, singe, smolder, scald, furnace, inferno.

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

## It adds no strength, and it is fixed

- A hellfire phrase is **exactly as strong** as its dmnemonic phrase: both are the same 256 bits and the same
  checksum, word for word by number. Whoever holds either holds the key.
- **The wordlist is fixed for good.** Its SHA-256 is pinned in `dmnemonic.py` (`HELLFIRE_ID`), and the tool will
  not start if the list ever differs:
  `2d2dbca8a692f57b23c4fa2dc7f650243ca6f2ecfd85859b2317dfa280d0f086`
- Its words are apart from Algorand's and the grimoire's, so a phrase's tongue is known from its words.
- Keep the dmnemonic phrase as the master copy. It is the one every Algorand wallet reads.

```bash
python3 dmnemonic.py summon --tongue all --gloss          # one key in all three tongues
python3 dmnemonic.py translate --to hellfire <phrase...>  # any tongue to hellfire
python3 dmnemonic.py translate --to dmnemonic <phrase...> # and back
python3 dmnemonic.py split --tongue hellfire -k 3 -n 5 <phrase...>   # coven shards in hellfire
python3 dmnemonic.py lexicon --tongue hellfire --gloss    # the 2,048 words and their sources
python3 dmnemonic.py lexicon --tongue hellfire --id       # the SHA-256 that names the list
```

## Tongues made from books

`tools/hellfire.py` makes a 2,048-word tongue from a **corpus**: any plain-text books you supply. Bibles,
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
4. The 2,048 commonest are taken (ties go to the alphabet) and written in alphabetical order.

The same books give the same list, in any order, on any machine. The list is named by its SHA-256, printed by
the tool and written in the file.

**The one hard rule.** A phrase in a corpus tongue can only be read with that exact wordlist. Keep the lexicon
file with the phrase, or the exact books and options to make it again. A different edition of a book is a
different list. Lose the list and the corpus phrase is unreadable, which is why the dmnemonic phrase stays the
master copy.

**More books, more words to choose from; still 2,048 in a tongue.** Adding books widens what the 2,048 are
drawn from, and you can make as many tongues as you like, one per corpus. A single tongue stays at 2,048 words
because the phrase format is Algorand's: 11 bits a word, 25 words. A larger wordlist would mean a different
phrase format, which Algorand wallets could not read, and is not built.

## Tests

`python3 -m unittest discover tests`: the hellfire list is fixed and apart from the others; fifty random keys
read the same in every tongue; a wrong word is caught; coven shards bind in hellfire; the same books give the
same list in any order; a dictionary keeps only its words; a made lexicon is loaded and read back.
