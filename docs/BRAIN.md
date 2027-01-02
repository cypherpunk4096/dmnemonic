# The brain wallet

The **brain** theme opens **Use a phrase from memory**: a key worked out from a phrase, each time, and stored nowhere.
The same phrase and detail give the same Algorand account in the page and in `dmnemonic.py brain`.

```
text(s) = NFKD(s), A-Z to a-z, runs of space, tab and line ends to one space, ends trimmed, UTF-8
seed    = scrypt(text(phrase), "dmnemonic/brain/v1" 00 text(detail), N = 2^17, r = 8, p = 1, 32 bytes)
```

Known answers are under `brain` in `vectors.json`. The rule is fixed: a change would open different accounts, so it
would need a new version name. After opening, the 25 wallet words are shown like those of any other key.

## Why brain wallets are dangerous

The early ones were one SHA-256 of a sentence. People chose lyrics, quotes and jokes, programs tried them all, and the
accounts were emptied. So here:

- **The page offers to pick the words.** Eight random words: 88 bits from luv or demonic, 96 from hellfire.
- **Each guess is slow.** scrypt takes 128 MB and a second or more on an ordinary computer. It slows guessing. It does not
  save a phrase that someone can think of.
- **Fewer than 8 words, or more than one repeat, is refused.** That is a floor. A famous sentence of nine words
  passes it and is still lost: no program can tell that you did not make a phrase up.
- **A personal detail** makes one guess serve one person instead of everybody. Forget it and the account is gone.

Keep one copy on paper. Memory fails, and one wrong letter opens a different, empty account without any warning:
compare the address. For real funds an ordinary summoned key, with 256 random bits, is stronger.

## Movement as randomness

Paper-wallet pages asked the reader to move the mouse. What we read in bitaddress.org's source: it waits for about 200 to 455
points, XORs the clock and x times y into a 256-byte pool, runs the pool through ARC4, and prints the pool and a dot
for each point on the page. Current code also XORs in the browser's generator. Older pages built on the same library
could fall back on `Math.random`, which is the fault known as Randstorm.

This page keeps the idea and drops the faults. The browser's secure generator always makes the key and there is no
fallback. Position and time of each movement are hashed with SHA-512 into 64 bytes, and those are hashed in with the
random bytes. Nothing of it is drawn, printed or kept, it is wiped after use, and no strength is claimed for it.
