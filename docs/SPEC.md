# dmnemonic format specification

Format version 1. `dmnemonic.py` and `dmnemonic.html` both implement it, and both check themselves
against [`vectors.json`](../vectors.json): the page at every load, the Python tool before every command that
makes or reads a key and whenever `selftest` is run.

Sections 1 to 4 are the eleven-bit format, shared with Algorand. Section 5 is the twelve-bit format of the
hellfire tongue. The wallet file, a separate format, is in [WALLET.md](WALLET.md).

## 1. Packing (identical to Algorand)

`to11(bytes)` reads bytes in order into a little-endian bit buffer and emits 11-bit groups, low bits
first. A trailing partial group is emitted zero-padded at the top. `from11` is the inverse. When
decoding, any byte beyond the payload length must be zero.

`checksum(data) = to11(SHA-512/256(data)[0:2])[0]`

This matches `algosdk/mnemonic.py` and go-algorand's `crypto/passphrase`.

## 2. Tongues

| tongue | word for 11-bit index *i* |
|---|---|
| dmnemonic | `BIP39_ENGLISH[i]`, the list Algorand uses |
| demonic | `ROOTS[i >> 5] + SUFFIXES[i & 31]`: 64 roots × 32 endings, in the order given in `dmnemonic.py` |
| luv | `LUV_ROOTS[i >> 5] + LUV_ENDINGS[i & 31]`: 64 roots × 32 endings ([LUV.md](LUV.md)) |
| hellfire | `HELL_ROOTS[i >> 6] + HELL_ENDINGS[i & 63]` for a 12-bit index *i*: 64 roots × 64 endings (§5) |

The lists share no words, so a decoder detects the tongue from the words themselves. A decoder
accepts any unique prefix of at least 4 letters (dmnemonic) or 6 letters (demonic, luv, hellfire). Words are
separated by white space; a decoder may also accept the numbered layout the tools print (`1. crisp`), by
dropping the numbers.

## 3. Phrases

| words | layout | payload |
|---|---|---|
| 25 | `to11(entropy)` (24 words) + `checksum(entropy)` | 32 bytes |
| 26 | `header` + `to11(y)` (24 words) + `checksum(le16(header) ‖ y)` | a coven shard of 32 bytes |

A 25-word phrase carries 32 bytes and nothing else. The phrase does not record what the bytes are
for. Two readings are defined:

- **ed25519 account.** The 32 bytes are the Ed25519 seed (RFC 8032).
  `address = base32_nopad(pub ‖ SHA-512/256(pub)[-4:])` with `pub = Ed25519(seed)`.
- **Post-quantum master phrase** (go-algorand #6639, consensus v42, scheme `f1` = Falcon-1024):
  ```
  falcon_seed = SHA-512/256("PQK" ‖ "f1" ‖ entropy)
  pk, sk      = falcon_det1024_keygen(SHAKE256(falcon_seed))
  salt        = least s in 0..255 such that SHA-512/256("PQA" ‖ "f1" ‖ s ‖ pk) is not a valid Ed25519 point encoding
  pq_address  = base32_nopad(A ‖ SHA-512/256(A)[-4:]),  A = SHA-512/256("PQA" ‖ "f1" ‖ salt ‖ pk)
  ```
  Tools show a *seed id*, `hex(SHA-512/256(falcon_seed)[0:8])`, which names the seed without revealing it.

The same 32 bytes must never be used under both readings. See [QUANTUM.md](QUANTUM.md) §1.4.

## 4. Coven (Shamir over GF(2⁸))

The field is GF(2⁸) with reduction polynomial `0x11B`. Each secret byte `s` gets its own polynomial
`f(x) = s + c₁x + … + c₍ₖ₋₁₎x^(k-1)` with uniformly random coefficient bytes. Shard `x`
(1 ≤ x ≤ n ≤ 15) holds `y = f(x)` for every byte. The 11-bit header word is
`version (3 bits, = 1) | k − 1 (4 bits) | x (4 bits)`, that is `header = (1 << 8) | ((k − 1) << 4) | x`.
A writer never emits `x = 0` (that point is the secret itself), `k = 1`, or a version other than 1, and a
reader should refuse a header that carries any of them. Binding uses Lagrange interpolation at 0.

Rules for binding:

- All shards must carry the same `k` and the same length.
- The same shard given twice counts once. Two shards with the same `x` and different contents cannot be from
  one coven, and binding fails.
- If **more than `k`** distinct shards are given, every extra shard must lie on the polynomial through the first
  `k`, or binding fails. That check catches shards mixed in from different covens.
- If **exactly `k`** distinct shards are given, no such check is possible. Any `k` points define a polynomial,
  so shards from two different splits, each with a good checksum, bind to 32 bytes that are nobody's key, with no
  error. An implementation must report such a result as **unconfirmed** and tell the user to compare the address
  with the one recorded when the coven was formed. The format (version 1) carries no value that would let the
  shards confirm the secret by themselves.

## 5. Hellfire: the twelve-bit format

Hellfire is a third tongue with 4,096 words, twelve bits a word. It is this project's own format: no Algorand
wallet reads it. It carries the same 32 bytes as the eleven-bit phrase and translates to it and back without
loss. The wordlist is named by the SHA-256 of its words in order, each followed by a newline,
`661d30ed9304cad079971e4ed4b5bbe95605894dbe4303b14f4443bc5f71db93`; the roots and endings are in
`dmnemonic.py` (`HELL_ROOTS`, `HELL_ENDINGS`) and described in [HELLFIRE.md](HELLFIRE.md).

| words | layout | payload |
|---|---|---|
| 25 | the 12-bit groups of `N` (below), most significant first | 32 bytes |
| 26 | `header` word + the same 25 words | a coven shard of 32 bytes |

```
chk_data = payload                           for a phrase
chk_data = le16(header) ‖ payload            for a shard (the header as two bytes, low byte first)
check44  = the first 44 bits of SHA-512/256(chk_data)
           = int_be(SHA-512/256(chk_data)[0:6]) >> 4
N        = (int_be(payload) << 44) | check44          a 300-bit number
word j   = WORDS[(N >> (12 · (24 − j))) & 4095]       for j = 0 … 24
```

Points an implementer must not miss:

- Bytes are read **big-endian** and groups are taken **from the top**, the opposite of the eleven-bit packing
  in §1.
- There is **no single checksum word**. The checksum is the low 44 bits of `N`: the last three words whole, and
  the low eight bits of the word before them. `chk_data` is the same bytes the eleven-bit checksum covers.
- A shard's header is the same value as in §4, written as one hellfire word (`WORDS[header]`; with version 1 the
  header is between 256 and 511). The 25 words after it carry the share bytes `y` in place of the payload.
- A reader refuses a phrase whose 44 bits do not match.

**The first form, still read, never written.** For about an hour on 2026-12-24 a hellfire phrase was 22 words
(23 for a shard): `N = (int_be(payload) << 8) | SHA-512/256(chk_data)[0]`, a 264-bit number in 22 twelve-bit
groups from the top, with the same optional header word in front. Its checksum is 8 bits, so one wrong phrase in
256 passes. A reader accepts these and should say that the phrase is in the old form and write it again in the
25-word form.

## 6. Test vectors (excerpt; the full set is in `vectors.json`)

**RFC 8032 test 1 seed** `9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60`

- pub `d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a`
- address `25NJQAMCWEFLPVKL73J4SZAHHIHOC4XT3KTCGJNPAINGR5YHKENMEF5QTE` (algosdk)
- dmnemonic `crisp sheriff solution ten remove object chair enhance future rather biology era myth image swap crash coffee scatter buffalo depart day twist advance about unfair` (algosdk)
- demonic `cernunloch aetherfinn thelemator rubedovash azothlir babalonmor dagdahael tuathrin imbasrin goetiapra imbolcquor annwnroth zacarrin sluacor albedoyth cernunquor manannbal umbrazael brigidgoth machator machamor paimoncarn draoifael draoizael vassagogal`
- luv `karibukiss timelessdawn infinitehome givinghaven radiantjewel belovedluv zawadipearl bountywine prosperwine tenderfeast neemabread plentybloom cherishwine orcharddance generouscircle karibubread utajirisong starlitseed rafikigold jamiihome jamiiluv reflectvow shambafield shambaseed gesturespring`
- hellfire `marawick hinnomblast marafurnace devnullcomet hawiyahearth hadescenser kumbhiember drujglare patalavapor ammitpitch apepember saqarglow apepwick nirayaincense molechhearth patalamagma barzakhcinder chinvatpitch gehennablast irkallavapor rauravacrackle sheolcrucible azazelroast tamisraember sheolblaze` (`check44` = `0x68377804050`)

**Coven of that seed**, k = 3, n = 5, coefficient bytes `c₁ = 20 21 … 3f`, `c₂ = 40 41 … 5f`:

- shard 1: `dagdanach fiachloch geismor lilitvash albedokiel fomorbal zorgemor dagdator nuadavash awenrin cernunseth dagdapra tuathpra awenpra ceocor albedoroth awenmael morriganbal dubhlir manannfinn fiachvex baelvex astarothcarn draoikiel draoimor thelemacor`
- shard 2: `dagdaroth babalonvex babalonkiel caoinquor vorsgtor nuadazor tuathpra annwnrin manannlir cernunsul caoincarn tetrahael baelseth paimonkiel fiachthar umbrator imbolcyth ogamvex vassagovex babalonxas nuadasul brigidmael mananntor ourobwyr draoizael belialkiel`
- shard 3: `dagdazael iadvex lughdrim nemetonpra gohovex paimonloch awenpra annwnfinn annwnfinn fiachsul qliphmael babalonlir lilithael nuadanach dagdathar umbrahael fomorxas sidhevex anamcor tetrawyr mananndun rubedotor badbtor ourobmor draoimor vorsgrin`
- shard 4: `dagdathar manannneth nigredoquor aglasul nemetonbal hekasdun lumennach qliphloch mananntor athamethar zacarneth samhainzael fiachpra nigredolir iadsul qliphwyr umbrafinn nemetonvex hekaswyr hekasnach vorsgbal azothpra fiachyth albedothar draoimor umbrasul`
- shard 5: `dagdadun morriganneth nemetonfael iadrin awenxas imbaszael abraxnach qliphdun annwnsul rubedothar beltanloch fiachroth macharoth imbolcbal gohosul qliphmor abraxlir filivex brigidrin sigilmor gohoxas fomorrin dagdayth albedocarn draoizael morriganhael`

**Post-quantum master phrase**: entropy `01 02 … 20`, taken from go-algorand `cmd/algokey/pq_test.go`,
`TestPQGenerateUsesMnemonicSizedEntropy`, at v5.0.3-stable. From v5.1 the same test, asserting the same address,
is `TestSaltedGenerateUsesMnemonicSizedEntropy` in `cmd/algokey/salted_test.go` (read at v5.1.2-stable and on
master, 2026-12-31).

- dmnemonic `dizzy army link gate asthma dragon expect arch pave deal always baby category age post bid actual good minimum script demand shy abstract ability move`
- demonic `dubhnach samhainmor zorgemael cailleachroth samhainmael dubhmael awenroth ogamwyr abraxfinn machanach sidhecarn beltangal dagdanach sidhevex tetradun imbolcmael draoivash caoinzael gohogal umbragoth machaneth aethercarn draoikiel draoinach zacarvex`
- falcon_seed `ff681836d409831e7a16231bfcf1fca8e0a27b17a2389ff76ce1a7232af4609a`
- pq_address `ZEJ4BLG3XWAUUZQGCEDJLYIC6D2NCWHRSX5DJMDPE54PXXR7G3PCQTARXU` (salt 5; asserted by go-algorand's own test)

## 7. Security properties and limits

- Entropy comes only from the OS or browser CSPRNG. An optional incantation is mixed in as
  `SHA-512(random ‖ 0x00 "incantation" 0x00 ‖ text)[0:32]` and cannot reduce it.
- Fewer than `k` shards give no information about the secret (Shamir 1979). The header reveals `k` and `x` by design.
- Shards carry no proof that they belong together. Exactly `k` shards bind without confirmation (§4).
- The coven is checked against this project's own vectors only. There is no outside reference implementation
  for this shard format.
- The demonic, luv and hellfire tongues add no security. They are encodings of the same 256 bits.
- The eleven-bit checksum is 11 bits: one wrong phrase in 2,048 passes it. Hellfire's is 44 bits.
- The browser's Ed25519 code uses BigInt arithmetic and is not constant-time. It only derives public
  keys and never signs.

## 8. Format history

- **2026-10-01, initial release.** A quantum mode wrote a 48-byte seed as 36 words (37 for shards),
  following the earlier 48-byte `FalconSeed`. go-algorand has since set `FalconSeedSize = 32` and
  defined native PQ accounts from 25-word master phrases, so that mode was withdrawn the same day.
  Decoders reject 36- and 37-word phrases.
- **2026-12-24, hellfire.** A third tongue of 4,096 words (§5). Its first form, 22 words with an 8-bit checksum,
  was replaced within the hour by the 25-word form with a 44-bit checksum; readers still accept the first form.
- **2026-12-31, wallet file.** A separate file format, `dmnemonic-wallet` version 1 ([WALLET.md](WALLET.md)). It
  changes nothing in the phrase or shard formats above.
- **2027-01-02, luv.** A tongue of 2,048 words over the same numbers as the wallet phrase (§2). It adds a wordlist and
  changes no format.
- **2027-01-02, brain v1.** A key derived from a phrase with scrypt ([BRAIN.md](BRAIN.md)). No phrase format changes.
