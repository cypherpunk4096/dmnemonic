# Summon

The ceremony for creating a key you will put real value behind. Each step exists because skipping it
has cost someone funds. For practice and testnet you can skip straight to [step 4](#4-summon).

## What you need

- A computer you can take offline. A laptop booted from a live USB (Tails, or an Ubuntu live
  session) is ideal, because it leaves nothing behind.
- This repository on a USB stick, or just `dmnemonic.html` and `dmnemonic.py`.
- Paper and a pen. For a coven, one sheet per keeper. Metal plates are better for long-term storage.
- For a post-quantum account: the built `tools/pqaddr` helper, or a machine with `algokey`.

## 1. Check what you are about to run

On a connected machine, fetch the repository and hash the two built files:

```sh
git clone https://github.com/cypherpunk4096/dmnemonic && cd dmnemonic
sha256sum dmnemonic.html dist/demonic-creator.html
cat dist/SHA256SUMS                 # the build's own record
```

**What this shows, and what it does not.** The files and the list come from the same clone. If they agree, the
copy is not damaged. It says nothing about whether the copy was changed on purpose: whoever changes the page in a
repository or a mirror changes the list beside it too. To catch that, the hash has to reach you by a second road
that the same attacker would also have to control:

- Read `dist/SHA256SUMS` on github.com from a different device on a different network (a phone on mobile data),
  and compare the first and last eight characters by eye with what `sha256sum` printed.
- Or make a second clone on another machine and network and compare the two.
- A signed release tag would be the strongest check (`git tag -v <tag>`). **This repository has no signed tag
  or release note yet** (2026-12-31), so that check is not available today.

Take `dmnemonic.html` from the clone, not from a website. A file saved from a hosted page can differ from the
repository's: on 2026-12-31 the `dmnemonic.html` offered at dmnemonic.pythai.net was built with that site's
address in it and did not have the repository's hash, while the copy at deltaverse.pythai.net/dmnemonic did. If
a saved file does not match the hash in the repository, do not use it for keys; you cannot tell a site build
from a changed file by looking.

Read `dmnemonic.py` and the `<script>` blocks in `dmnemonic.html` if you can. They are short and
have no dependencies. Then copy the files to the USB stick.

## 2. Go dark

Disconnect the network: unplug the cable, switch off Wi-Fi in hardware if you can, and close the
other programs. The page's status bar shows **network: offline** when the browser agrees. The
standalone file's Content-Security-Policy already blocks every network request, so being offline is
a second wall, not the first.

## 3. Let the tool test itself

```sh
./dmnemonic.py selftest
```

Or open `dmnemonic.html` and look for **self-test passed**. The test checks the arithmetic against
stored vectors: RFC 8032 Ed25519, algosdk's mnemonic and address, go-algorand's post-quantum
vector, the grimoire, hellfire, and this project's own coven vector. If anything fails, the tool refuses to
create keys. Stop there: the copy you have is damaged or modified.

A passing self-test shows the arithmetic is right. It does not show the file is the one in the repository: a
changed page can pass its own test. That is what step 1 is for.

## 4. Summon

Choose the reading **before** you summon, because it decides how the phrase may ever be used:

| you want | page | CLI |
|---|---|---|
| an ordinary Algorand account (Pera, Defly, goal) | Make a new key | `./dmnemonic.py summon --gloss` |
| a post-quantum Falcon-1024 account | Make a new key · More choices · Quantum-resistant | `./dmnemonic.py summon --quantum --gloss` |

An **incantation** is optional. Any text you type is hashed into the system randomness. It can add
entropy but never replace it, so a memorable phrase is safe to add and useless on its own.

The page shows dots in place of the words. When nobody can see your screen, press and hold **Press and hold to reveal** for about a second. The words stay visible for the time you chose (one minute unless you change it under How it works), then hide again. To copy one word at a time, press and hold just that word: it shows only while your finger or mouse button is down. Switching to another tab or minimising the window blurs everything at once. A window that stays visible behind or beside another one may not blur until the countdown ends, so tap **Press and hold to reveal** again to hide the words before you turn away.

For this ceremony, write the words by hand. Do not use **Copy**: the page can clear the clipboard only when the browser lets it, and says so when it cannot.

## 5. Write

Write the phrase by hand in the tongue you will keep. Number every word.

- **dmnemonic** is what wallets read.
- **demonic** is easier to remember and means nothing to a casual finder, but you will need this
  tool (or a printed copy of the grimoire, `./dmnemonic.py lexicon --gloss`) to turn it back into
  dmnemonic.

The last word is the checksum. Copy it like any other word.

For a post-quantum phrase, write **`PQ · Falcon-1024 · f1`** at the top of the sheet. It must never
go into an ordinary wallet ([QUANTUM.md §1.4](QUANTUM.md#14-the-one-rule-never-cross-the-readings)).

## 6. Seal

On the page, hide the words and choose **I wrote them down** and complete the **Check** step: it asks for three randomly chosen words,
which you type from your paper copy. With the CLI, run `reveal` on your written copy:

```sh
./dmnemonic.py reveal            # add --pq for a post-quantum phrase
```

Type the words from your paper when it asks. The phrase is read from standard input and the typing is hidden, so
it does not show on screen, in the process list or in shell history. (Giving the words as arguments still works
and prints a warning.)

The address it prints must match the one shown at summoning. If it does not, your paper is wrong.
Fix it now, while the original is still on screen.

## 7. Form a coven (optional, recommended for large sums)

A single sheet of paper is a single point of failure: fire, flood, theft, or one careless heir. A
coven of *n* keepers, any *k* of whom can restore the key, removes it.

```sh
./dmnemonic.py split -k 3 -n 5 --tongue demonic     # the phrase is read from stdin; add --pq for a post-quantum phrase
```

- Check that the address printed above the shards matches your account.
- **Write that address on every shard sheet.** It is public, and it is the only thing a keeper can later compare
  a bind with.
- Give each shard to a different keeper, kept in a different place.
- 3-of-5 survives the loss of two shards and the betrayal of any two keepers.
- Shards say nothing about the key until *k* of them meet. A keeper can safely hold one.
- Destroy the original full phrase only after you have **tested a bind** (step 9).

## 8. Banish

Turn **Shred** on under How it works (it is off by default), then choose **Clear page**, or **Finish and clear the page** at the last step. It fills the key bytes the page holds
with zeros and clears every field, and it runs on its own after 5 idle minutes. With Shred on, the page first
overwrites the key buffers and the input boxes, using your own processor. Neither can reach strings the browser
has already copied internally, such as the text that was on screen. So close the browser as well. If you booted
a live system, shut it down: powering off is what clears memory.

If you used **Copy** at any point, copy something harmless now. The idle clear cannot clear the clipboard.

Never photograph the phrase, type it into a connected device, or store it in a password manager
that syncs.

**A wallet file is optional and is not a replacement for paper.** The page can seal the key under a password
into `<address>.dmnemonic-wallet.json` on your own disk ([WALLET.md](WALLET.md)). It is a convenience copy: it can
be stolen and guessed at offline for as long as the attacker likes, and it is exactly as strong as its password.
If you make one, do it before Banish, keep it on offline media, and still keep the paper or the coven.

## 9. Test the recovery

Before the account holds anything you cannot afford to lose:

1. Gather *k* shards, or the full phrase, on the offline machine.
2. Bind or reveal them and confirm the address:
   ```sh
   ./dmnemonic.py bind            # asks for one shard at a time; an empty line ends; --pq for post-quantum
   ```
   With exactly *k* shards the tool says the result is **unconfirmed**: it has nothing to cross-check them with.
   The address must equal the one written on the shard sheets. If it does not, a shard is from another coven
   or was miscopied; do not fund the address it shows.
3. Send a small amount to the address, then confirm you can move it out again.

## 10. Use the account

- **Ordinary account.** Translate to dmnemonic if you kept demonic, then import it into a wallet:
  ```sh
  ./dmnemonic.py translate --to dmnemonic --oneline <demonic words…>
  ```
- **Post-quantum account.** Use only PQ tooling. Get the address with `./dmnemonic.py reveal --pq`
  (with `tools/pqaddr` built), or with Algorand's own tool:
  ```sh
  algokey pq import -S f1 -m "<25 dmnemonic words>" -k pq.key
  algokey pq info -k pq.key
  ```
  Sign with `algokey pq sign -k pq.key -t <txn file> -o <signed file>`. These forms were read from go-algorand's
  source at v5.0.3-stable and v5.1.2-stable and not run against a binary here; newer releases call the group
  `algokey salted` and keep `pq` as another name for it ([QUANTUM.md §1.3](QUANTUM.md#13-what-dmnemonic-does)).
  `algokey` takes the phrase as an argument, so run it only on the offline machine.

Whatever you do, the phrase and the shards are the key. Anyone holding the phrase, or *k* shards,
holds the account.
