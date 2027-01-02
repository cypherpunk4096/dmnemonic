# The wallet file

A wallet file keeps **one key sealed under a password**, as a small JSON file on your own disk. The page
(`dmnemonic.html`) and the Python tool (`dmnemonic.py`) write the same file and open each other's. Nothing is
uploaded, nothing is kept in browser storage, and opening a file needs no network.

It is a convenience copy. It does not replace the written phrase or the coven: read
[what it does not protect against](#what-it-does-not-protect-against) before you make one.

Format name `dmnemonic-wallet`, version 1, added 2026-12-31. The code is the reference: `src/wallet.js` for the
page, the wallet section of `dmnemonic.py` for the tool, and the `wallet` entry of
[`vectors.json`](../vectors.json) for a fixed file both must produce and open. If this document and the code
disagree, the code and its vector decide, and this document should be corrected.

## Making and opening one

**On the page.** After a key is on the page, choose to save a wallet file, type a password of at least 12
characters, and the browser hands you `<address>.dmnemonic-wallet.json` to save. To open one, choose the file and
type the password. The page reads the file from your disk; it sends nothing anywhere.

**On the command line.**

```sh
./dmnemonic.py wallet seal                         # phrase from stdin, password typed twice, unseen
./dmnemonic.py wallet seal --pq                    # the phrase is a post-quantum master phrase
./dmnemonic.py wallet seal --out /media/usb        # write into another folder (it must exist)
./dmnemonic.py wallet open <file>                  # checks the password, prints the address
./dmnemonic.py wallet open --show-phrase <file>    # also prints the phrase (--tongue, --oneline)
```

- `seal` never writes over a file. If a file of that name is already there it stops.
- The file is made readable by its owner only (mode 0600), then read back and opened with the same password
  before the tool says it was written.
- `open` prints the phrase only when asked with `--show-phrase`. Anyone who sees the words holds the key.
- `--rounds N` sets the PBKDF2 round count for `seal`, from 100,000 to 20,000,000. The default is 600,000.
- There is no way to recover a lost password. No one can reset it.

## The file, field by field

```json
{
 "format": "dmnemonic-wallet",
 "version": 1,
 "kind": "algorand-ed25519",
 "address": "25NJQAMCWEFLPVKL73J4SZAHHIHOC4XT3KTCGJNPAINGR5YHKENMEF5QTE",
 "kdf": {
  "name": "PBKDF2",
  "hash": "SHA-512",
  "iterations": 600000,
  "salt": "<16 bytes, base64>"
 },
 "cipher": {
  "name": "AES-256-GCM",
  "nonce": "<12 bytes, base64>"
 },
 "sealed": "<48 bytes, base64>"
}
```

| field | value | meaning |
|---|---|---|
| `format` | `"dmnemonic-wallet"` | names the format. Anything else is refused. |
| `version` | `1` | the format version. A reader refuses a version it does not know. |
| `kind` | `"algorand-ed25519"` or `"algorand-falcon1024-master"` | how the 32 bytes inside are to be read: as an ordinary Algorand account seed, or as a post-quantum master phrase (Falcon-1024, scheme `f1`). The file records the reading so the two are not crossed ([QUANTUM.md §1.4](QUANTUM.md#14-the-one-rule-never-cross-the-readings)). |
| `address` | text | **In clear.** For `algorand-ed25519`, the 58-character Algorand address. For `algorand-falcon1024-master`, `pq-` followed by the 16-hex-digit seed id (the first 8 bytes of SHA-512/256 of the Falcon seed), because neither the page nor this file runs Falcon key generation. It names the file and is checked after opening. |
| `kdf.name`, `kdf.hash` | `"PBKDF2"`, `"SHA-512"` | the password is stretched with PBKDF2-HMAC-SHA-512. |
| `kdf.iterations` | whole number, default `600000` | the round count. A reader accepts 100,000 to 20,000,000 and refuses anything else, so an edited file cannot ask for one round or for a count that would hang the machine. |
| `kdf.salt` | 16 random bytes, base64 | fresh for every file, from the system's random source. |
| `cipher.name` | `"AES-256-GCM"` | the seal. |
| `cipher.nonce` | 12 random bytes, base64 | fresh for every file. A file is sealed once under its own salt, so a key and nonce pair is never used twice. |
| `sealed` | 48 bytes, base64 | the 32-byte key encrypted (32 bytes), followed by the 16-byte GCM tag. |

Base64 is the standard alphabet with padding. A field of the wrong length or with other characters is refused.

**How the seal is made.**

```
pw    = UTF-8( NFKC(password) )                         at least 12 characters
key   = PBKDF2-HMAC-SHA-512(pw, salt, iterations, 32 bytes)
aad   = format | version | kind | address | kdf.name | kdf.hash | kdf.iterations | kdf.salt | cipher.name | cipher.nonce
        the ten values as text, joined by "|", as UTF-8 (salt and nonce in their base64 form)
sealed = AES-256-GCM(key, nonce, plaintext = the 32-byte key, associated data = aad)   ciphertext ‖ 16-byte tag
```

**How it is opened.** The reader checks the labels and lengths, derives the key, and decrypts. Then it derives
the address (or seed id) from the 32 bytes it got and compares it with `address`. It reports success only if
both the GCM tag and that comparison hold.

Because every label is part of the associated data, a file whose `kind`, `address`, round count, salt or nonce
was edited does not open, even with the right password. An attacker cannot, for example, relabel a post-quantum
master file as an ordinary account, or lower the round count of a file that exists.

## What it protects against

- **Someone who gets the file and not the password**, if the password is strong. They must guess passwords, and
  each guess costs 600,000 rounds of HMAC-SHA-512.
- **A changed file.** Any edit to the sealed bytes or to a label is caught by the GCM tag. A file that opens
  gives the key that was sealed.
- **A wrong password taken for a right one.** A wrong password fails the tag; it never yields a different key
  that looks valid.
- **Mixing up which key a file holds.** The address is in the name and is re-derived from the key on opening.
- **Crossing the two readings.** The kind is sealed in with the key.

## What it does not protect against

- **A weak password.** This is the main limit. The file is exactly as strong as its password and no stronger.
  PBKDF2 slows each guess; it does not make a guessable password unguessable. PBKDF2 is also **not memory-hard**:
  an attacker with graphics cards or purpose-built chips tries guesses far faster than your laptop does, and
  600,000 rounds only shifts that by a constant. Use a long passphrase of random words, not something you could
  be asked to remember under another name. Twelve characters is the floor the tools enforce, not a recommendation.
- **Offline guessing for ever.** Once someone has a copy of the file they can keep it and guess at it for years,
  on any hardware that exists then. Paper in a drawer has no such property. Changing the password later makes a
  new file; it does not reach copies of the old one.
- **A quantum computer, beyond what symmetric cryptography gives.** A password seal is classical work. It is not
  post-quantum cryptography and this document does not call it that. Grover's search would square-root the
  work of a key search, which leaves AES-256 at about 128 bits, and it speeds up password guessing in the same
  way. So a file of a Falcon-1024 master phrase is protected by its password, classically, and not by Falcon.
- **Privacy of which account it is.** The address is in the file and in its name, in clear. Anyone who sees the
  file knows which account to watch. For an ed25519 account the address is also the public key. (A post-quantum
  master file shows only a seed id, which does not reveal the Falcon address without the key.)
- **A machine that is already compromised.** Software that can read your keystrokes, your screen or the page's
  memory gets the password or the key at the moment you type or open it. The seal protects the file at rest,
  nothing more.
- **Leftovers in memory.** The page fills its key buffers with zeros on **Clear page**, and with **Shred** on it
  overwrites buffers and input boxes first. A browser cannot overwrite strings it has already copied internally,
  and the password you typed was such a string. The Python tool cannot wipe Python strings either. Close the
  browser or the terminal when you are done; on a live system, shut down.
- **A lost password or a lost file.** There is no recovery and no second copy unless you made one.
- **Timing side channels in the Python tool.** The page uses the browser's own WebCrypto for PBKDF2 and AES-GCM.
  The Python tool uses `hashlib` for PBKDF2 and an AES-256-GCM written out in plain Python, so that nothing has
  to be installed. That code is slow and **not constant-time**. It seals one 32-byte key on your own machine and
  answers no one over a network, which is why that is accepted here; do not lift it into a server.
- **Bugs.** **This code is not audited.** It is self-tested: the Python AES-256-GCM against test cases 13 and 16
  of the GCM specification (McGrew and Viega), and both implementations against one fixed wallet file in
  `vectors.json`, which each must produce byte for byte from its parts, open, and refuse when one letter of the
  address is changed. That shows the two agree with each other and with the published test cases. It does not
  show the design or the code is free of faults.

## If the browser cannot do it

The page needs the browser's WebCrypto (`crypto.subtle`). Browsers offer it over HTTPS and, as far as is known
here, to a page opened from disk; that was not tried in every browser. If a browser withholds it, the page says so and cannot seal or open a wallet file; the rest of the page
works as before. Use the Python tool, which needs only the standard library.

## Advice

- Keep the written phrase, or the coven. The wallet file is a second copy, not the only one.
- Keep the file on offline media, not in cloud storage or email.
- Test it: open the file once with the password before you rely on it, and check the address.
- For a post-quantum master phrase, never open the file's phrase into an ordinary wallet.
