# The luv tongue

2,048 words of abundance and sharing for the same Algorand key. Added 2027-01-02. The Python tool and the page both
speak it, and their self-tests hold the same fixed phrases.

```
dmnemonic   crisp        sheriff        solution       ten            remove
luv         karibukiss   timelessdawn   infinitehome   givinghaven    radiantjewel
            welcome ·    timeless ·     infinite ·     giving ·       radiant ·
            kiss         dawn           home           haven          jewel
```

(The example is the RFC 8032 test key. Never put funds on a published key.)

## How it works

Word *i* is `LUV_ROOTS[i >> 5] + LUV_ENDINGS[i & 31]`: 64 roots × 32 endings = 2,048 words, 11 bits a word. A luv phrase
is the same 25 numbers as the wallet phrase, checksum word included, so each turns into the other with no loss.

- No luv word is a word of another tongue, so a reader knows the tongue from the words.
- No two luv words differ by one changed letter.
- The first 6 letters or more are enough where they name one word only.
- The list is fixed. Its id, the SHA-256 of its words one a line, is `425d859608bfa0fe4be68ef0fca66b78f08b6954d3fc0f7625c69c676954942e`.
  The program stops if the list changes.

## What it is not

- **Not read by wallets.** Translate it back first: `./dmnemonic.py translate --to dmnemonic`, or the page.
- **Not an Ethereum phrase.** It writes Algorand keys. The LUV token is on other chains, and a 12 or 24 word Ethereum
  phrase is a different format that this tool does not make.
- **Not stronger.** It is another spelling of the same 256 bits and no quantum step.
- **Not yours if someone else has seen it.** Collect your own words, made on your own machine.

```sh
./dmnemonic.py summon --tongue luv --gloss
./dmnemonic.py lexicon --tongue luv --gloss      # the whole table, to print
```

## Endings

`luv`, `heart`, `bloom`, `seed`, `root`, `rain`, `river`, `well`, `spring`, `song`, `dance`, `light`, `dawn`, `gold`, `pearl`, `jewel`, `crown`, `gift`, `feast`, `bread`, `wine`, `hand`, `home`, `haven`, `path`, `bridge`, `circle`, `promise`, `vow`, `kiss`, `wish`, `field`

## Roots

The Swahili and Nguni meanings have not been checked by a speaker.

| root | meaning |
|---|---|
| `shamba` | the farm (Swahili) |
| `upendo` | love (Swahili) |
| `furaha` | joy (Swahili) |
| `asante` | thanks (Swahili) |
| `baraka` | blessing (Swahili) |
| `neema` | grace (Swahili) |
| `amani` | peace (Swahili) |
| `rafiki` | friend (Swahili) |
| `pamoja` | together (Swahili) |
| `zawadi` | gift (Swahili) |
| `mavuno` | harvest (Swahili) |
| `utajiri` | riches (Swahili) |
| `karibu` | welcome (Swahili) |
| `tumaini` | hope (Swahili) |
| `jamii` | community (Swahili) |
| `ubuntu` | I am because we are (Nguni) |
| `harambee` | pulling together (Swahili) |
| `abundant` | abundant |
| `bounty` | bounty |
| `plenty` | plenty |
| `lavish` | lavish |
| `treasure` | treasure |
| `fortune` | fortune |
| `prosper` | prosper |
| `flourish` | flourish |
| `overflow` | overflow |
| `cornucopia` | horn of plenty |
| `granary` | the full store |
| `orchard` | orchard |
| `meadow` | meadow |
| `nectar` | nectar |
| `honey` | honey |
| `blossom` | blossom |
| `petal` | petal |
| `sonnet` | sonnet |
| `serenade` | serenade |
| `cherish` | cherish |
| `adore` | adore |
| `beloved` | beloved |
| `darling` | darling |
| `sweet` | sweet |
| `embrace` | embrace |
| `kindred` | kindred |
| `devoted` | devoted |
| `tender` | tender |
| `radiant` | radiant |
| `sunrise` | sunrise |
| `rainbow` | rainbow |
| `starlit` | starlit |
| `timeless` | timeless |
| `eternal` | eternal |
| `infinite` | infinite |
| `jubilee` | jubilee |
| `grateful` | grateful |
| `generous` | generous |
| `giving` | giving |
| `sharing` | sharing |
| `caring` | caring |
| `reflect` | reflect |
| `gesture` | the gesture |
| `droplet` | droplet |
| `cascade` | cascade |
| `collect` | collect |
| `precious` | precious |
