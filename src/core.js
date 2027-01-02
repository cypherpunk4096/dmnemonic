/*
 * dmnemonic — Algorand keys in the dmnemonic and demonic tongues
 * Copyright (C) 2026 Professor Codephreak and the cypherpunk4096 contributors
 * SPDX-License-Identifier: GPL-3.0-or-later
 *
 * This program is free software: you can redistribute it and/or modify it under
 * the terms of the GNU General Public License as published by the Free Software
 * Foundation, either version 3 of the License, or (at your option) any later
 * version. It is distributed WITHOUT ANY WARRANTY; see LICENSE-GPL-3.0.
 * Client-side component, GPL-3.0-or-later.
 */
"use strict";
// ---- dmnemonic core: bit-identical to dmnemonic.py and algosdk ----

// SHA-512 family. Round constants and IV are derived from prime roots at load.
const M64 = (1n << 64n) - 1n;
function primes(n) { const p = []; for (let i = 2; p.length < n; i++) if (p.every(q => i % q)) p.push(i); return p; }
function iroot(v, k) { // floor(v^(1/k)) for BigInt
  let x = 1n << BigInt(Math.ceil(v.toString(2).length / k));
  for (;;) { const y = ((BigInt(k) - 1n) * x + v / x ** BigInt(k - 1)) / BigInt(k); if (y >= x) return x; x = y; }
}
const PR = primes(80);
const K512 = PR.map(p => iroot(BigInt(p) << 192n, 3) & M64);
const IV512 = PR.slice(0, 8).map(p => iroot(BigInt(p) << 128n, 2) & M64);
const rotr = (x, n) => ((x >> n) | (x << (64n - n))) & M64;

function sha512core(msg, iv) {
  const len = msg.length, padLen = ((len + 17 + 127) >> 7) << 7;
  const b = new Uint8Array(padLen); b.set(msg); b[len] = 0x80;
  let bits = BigInt(len) * 8n;
  for (let i = 0; i < 16; i++) { b[padLen - 1 - i] = Number(bits & 255n); bits >>= 8n; }
  const H = iv.slice(), W = new Array(80);
  for (let off = 0; off < padLen; off += 128) {
    for (let t = 0; t < 16; t++) { let w = 0n; for (let j = 0; j < 8; j++) w = (w << 8n) | BigInt(b[off + t * 8 + j]); W[t] = w; }
    for (let t = 16; t < 80; t++) {
      const s0 = rotr(W[t - 15], 1n) ^ rotr(W[t - 15], 8n) ^ (W[t - 15] >> 7n);
      const s1 = rotr(W[t - 2], 19n) ^ rotr(W[t - 2], 61n) ^ (W[t - 2] >> 6n);
      W[t] = (W[t - 16] + s0 + W[t - 7] + s1) & M64;
    }
    let [a, bb, c, d, e, f, g, h] = H;
    for (let t = 0; t < 80; t++) {
      const S1 = rotr(e, 14n) ^ rotr(e, 18n) ^ rotr(e, 41n), ch = (e & f) ^ (~e & M64 & g);
      const T1 = (h + S1 + ch + K512[t] + W[t]) & M64;
      const S0 = rotr(a, 28n) ^ rotr(a, 34n) ^ rotr(a, 39n), maj = (a & bb) ^ (a & c) ^ (bb & c);
      h = g; g = f; f = e; e = (d + T1) & M64; d = c; c = bb; bb = a; a = (T1 + S0 + maj) & M64;
    }
    [a, bb, c, d, e, f, g, h].forEach((v, i) => { H[i] = (H[i] + v) & M64; });
  }
  const out = new Uint8Array(64);
  H.forEach((v, i) => { for (let j = 0; j < 8; j++) out[i * 8 + j] = Number((v >> BigInt(56 - 8 * j)) & 255n); });
  b.fill(0);  // the padded copy of the message; the word schedule (BigInt) cannot be cleared
  return out;
}
const sha512 = m => sha512core(m, IV512);
// SHA-512/t IV generation (FIPS 180-4 §5.3.6): hash "SHA-512/256" under IV512 ^ a5a5…
const IV512_256 = (() => {
  const d = sha512core(new TextEncoder().encode("SHA-512/256"), IV512.map(v => v ^ 0xa5a5a5a5a5a5a5a5n));
  return Array.from({ length: 8 }, (_, i) => d.slice(i * 8, i * 8 + 8).reduce((a, x) => (a << 8n) | BigInt(x), 0n));
})();
const sha512_256 = m => sha512core(m, IV512_256).slice(0, 32);

// Lexicons
const GRIMOIRE_WORDS = ROOTS.flatMap(([r]) => SUFFIXES.map(([s]) => r + s));
const gloss = i => `${ROOTS[i >> 5][1]} · ${SUFFIXES[i & 31][1]}`;
// Hellfire: 64 roots x 64 endings = 4096 words, 12 bits a word. See docs/HELLFIRE.md.
const HELLFIRE_WORDS = HELL_ROOTS.flatMap(([r]) => HELL_ENDINGS.map(([s]) => r + s));
const hellGloss = i => `${HELL_ROOTS[i >> 6][1]} · ${HELL_ENDINGS[i & 63][1]}`;
// LUV: 64 roots x 32 endings = 2048 words over the wallet phrase's own numbers. See docs/LUV.md.
const LUV_WORDS = LUV_ROOTS.flatMap(([r]) => LUV_ENDINGS.map(([s]) => r + s));
const luvGloss = i => `${LUV_ROOTS[i >> 5][1]} · ${LUV_ENDINGS[i & 31][1]}`;
function makeLexicon(name, words, prefixMin) {
  const index = new Map(words.map((w, i) => [w, i])), counts = new Map();
  for (const w of words) for (let n = prefixMin; n < w.length; n++) counts.set(w.slice(0, n), (counts.get(w.slice(0, n)) || 0) + 1);
  words.forEach((w, i) => { for (let n = prefixMin; n < w.length; n++) { const p = w.slice(0, n); if (counts.get(p) === 1 && !index.has(p)) index.set(p, i); } });
  return { name, words, bits: words.length === 4096 ? 12 : 11, lookup: w => index.get(w), suggest: w => words.reduce((b, c) => lev(w, c) < lev(w, b) ? c : b) };
}
function lev(a, b) {
  let prev = Array.from({ length: b.length + 1 }, (_, i) => i);
  for (let i = 1; i <= a.length; i++) {
    const cur = [i];
    for (let j = 1; j <= b.length; j++) cur.push(Math.min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (a[i - 1] !== b[j - 1])));
    prev = cur;
  }
  return prev[b.length];
}
const ALGORAND = makeLexicon("dmnemonic", ALGORAND_WORDS, 4);
const GRIMOIRE = makeLexicon("demonic", GRIMOIRE_WORDS, 6);
const HELLFIRE = makeLexicon("hellfire", HELLFIRE_WORDS, 6);
const LUV = makeLexicon("luv", LUV_WORDS, 6);
const TONGUES = [ALGORAND, GRIMOIRE, HELLFIRE, LUV];
const glossOf = (lex, i) => (lex === HELLFIRE ? hellGloss : lex === LUV ? luvGloss : gloss)(i);

// Algorand 11-bit little-endian packing
function to11(data) {
  let buf = 0, bits = 0; const out = [];
  for (const b of data) { buf |= b << bits; bits += 8; if (bits >= 11) { out.push(buf & 2047); buf >>>= 11; bits -= 11; } }
  if (bits) out.push(buf & 2047);
  return out;
}
function from11(nums) {
  let buf = 0, bits = 0; const out = [];
  for (const n of nums) { buf |= n << bits; bits += 11; while (bits >= 8) { out.push(buf & 255); buf >>>= 8; bits -= 8; } }
  if (bits) out.push(buf & 255);
  return Uint8Array.from(out);
}
const cat = (...a) => { const o = new Uint8Array(a.reduce((n, x) => n + x.length, 0)); let i = 0; for (const x of a) { o.set(x, i); i += x.length; } return o; };
const hdrBytes = h => h == null ? new Uint8Array(0) : Uint8Array.of(h & 255, h >> 8);
const checksumIndex = d => to11(sha512_256(d).slice(0, 2))[0];
const KINDS = { 25: [32, false], 26: [32, true] };  // a phrase (ed25519 seed or PQ master), or a coven shard
const SEAL_VERSION = 1;
// A coven shard's header word: version (1) in the top bits, threshold - 1 in the middle four, the shard's number in
// the low four. covenSplit never writes number 0 or threshold 1, and number 0 would let one shard dictate the whole
// bound key, so both are refused wherever a shard is read. Called by decode and by covenBind.
function checkHeader(header) {
  if (header == null) return;
  if (!Number.isInteger(header) || header >> 8 !== SEAL_VERSION) throw new Error("this shard has a seal version this tool does not read");
  if ((header & 15) < 1 || ((header >> 4) & 15) < 1) throw new Error("not a coven shard: its first word gives no shard number or no threshold");
}

// The 4096-word phrase: 25 words, as Algorand's is. The 256 bits of the key, then a 44-bit checksum (the first 44
// bits of SHA-512/256 over the bytes the Algorand phrase checks): 300 bits, read 12 at a time from the top. A coven
// shard has its header as one more word in front: 26. No Algorand wallet reads it; it translates to the dmnemonic.
// For one hour on 2026-12-24 the phrase was 22 words with an 8-bit checksum (23 for a shard): those are still read.
const KINDS12 = { 25: false, 26: true }, KINDS12_OLD = { 22: false, 23: true };
const big = bytes => { let n = 0n; for (const b of bytes) n = (n << 8n) | BigInt(b); return n; };
const check44 = d => big(sha512_256(d).slice(0, 6)) >> 4n;
function encode12(payload, lex, header) {
  if (payload.length !== 32) throw new Error("the 4096-word phrase holds 32 bytes");
  const n = (big(payload) << 44n) | check44(cat(hdrBytes(header), payload));
  const nums = header == null ? [] : [header];
  for (let i = 24; i >= 0; i--) nums.push(Number((n >> BigInt(12 * i)) & 4095n));
  return nums.map(x => lex.words[x]);
}
function decode12(words, lex) {
  const old = words.length in KINDS12_OLD, nums = words.map(w => lex.lookup(w)), header = (old ? KINDS12_OLD : KINDS12)[words.length] ? nums.shift() : null;
  let n = 0n; for (const x of nums) n = (n << 12n) | BigInt(x);
  let key = old ? n >> 8n : n >> 44n; const chk = old ? n & 255n : n & ((1n << 44n) - 1n);
  const payload = new Uint8Array(32); for (let i = 31; i >= 0; i--) { payload[i] = Number(key & 255n); key >>= 8n; }
  const data = cat(hdrBytes(header), payload);
  if (chk !== (old ? BigInt(sha512_256(data)[0]) : check44(data))) throw new Error("checksum failed — a word is wrong or out of order");
  checkHeader(header);
  // legacy: the old 22/23-word form, which has an 8-bit check only (a wrong word passes about once in 256).
  // The caller must say so, and ask for the address to be compared and the phrase rewritten as 25 words.
  return { payload, header, lex, legacy: old };
}
function encode(payload, lex, header = null) {
  if (lex.bits === 12) return encode12(payload, lex, header);
  const nums = (header == null ? [] : [header]).concat(to11(payload));
  return nums.map(n => lex.words[n]).concat(lex.words[checksumIndex(cat(hdrBytes(header), payload))]);
}
function decode(phrase) {
  const words = phrase.toLowerCase().replace(/[,\d.]+/g, " ").split(/\s+/).filter(Boolean);
  if (!KINDS[words.length] && !(words.length in KINDS12_OLD)) throw new Error(`${words.length} words. Expected 25 (a phrase) or 26 (a coven shard).`);
  let lex = TONGUES.find(l => words.every(w => l.lookup(w) !== undefined));
  if (!lex) {
    const best = TONGUES.reduce((a, b) => words.filter(w => b.lookup(w) !== undefined).length > words.filter(w => a.lookup(w) !== undefined).length ? b : a);
    const bad = words.filter(w => best.lookup(w) === undefined);
    throw new Error(`unknown ${best.name} word(s): ` + bad.map(w => `“${w}” (did you mean “${best.suggest(w)}”?)`).join(", "));
  }
  if (lex.bits === 12) return decode12(words, lex);
  if (!KINDS[words.length]) throw new Error(`${words.length} words. A ${lex.name} phrase has 25, a shard 26.`);
  const [nbytes, hasHeader] = KINDS[words.length];
  const nums = words.map(w => lex.lookup(w));
  const header = hasHeader ? nums.shift() : null, chk = nums.pop();
  const raw = from11(nums), payload = raw.slice(0, nbytes);
  if (raw.slice(nbytes).some(x => x)) throw new Error("checksum failed (non-zero padding bits)");
  if (checksumIndex(cat(hdrBytes(header), payload)) !== chk) throw new Error("checksum failed — a word is wrong or out of order");
  checkHeader(header);
  return { payload, header, lex, legacy: false };
}

// Ed25519 public key (RFC 8032)
const P = (1n << 255n) - 19n;
const mod = a => ((a % P) + P) % P;
const powm = (b, e) => { let r = 1n; b = mod(b); while (e) { if (e & 1n) r = r * b % P; b = b * b % P; e >>= 1n; } return r; };
const D = mod(-121665n * powm(121666n, P - 2n));
const BX = 15112221349535400772501151409588531511454012693041857206046113283949847762202n;
const BY = 46316835694926478169428394003475163141307993866256225615783033603165251855960n;
function ptAdd([x1, y1, z1, t1], [x2, y2, z2, t2]) {
  const a = mod((y1 - x1) * (y2 - x2)), b = mod((y1 + x1) * (y2 + x2));
  const c = mod(t1 * 2n * D * t2), d = mod(z1 * 2n * z2);
  const e = b - a, f = d - c, g = d + c, h = b + a;
  return [mod(e * f), mod(g * h), mod(f * g), mod(e * h)];
}
function ed25519PublicKey(seed) {
  const h = sha512(seed);
  let a = 0n; for (let i = 31; i >= 0; i--) a = (a << 8n) | BigInt(h[i]);
  a &= (1n << 254n) - 8n; a |= 1n << 254n;
  let r = [0n, 1n, 1n, 0n], p = [BX, BY, 1n, mod(BX * BY)];
  while (a) { if (a & 1n) r = ptAdd(r, p); p = ptAdd(p, p); a >>= 1n; }
  const zi = powm(r[2], P - 2n), x = mod(r[0] * zi);
  let y = mod(r[1] * zi) | ((x & 1n) << 255n);
  const out = new Uint8Array(32); for (let i = 0; i < 32; i++) { out[i] = Number(y & 255n); y >>= 8n; }
  return out;
}
function base32(bytes) {
  const A = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567"; let bits = 0, v = 0, s = "";
  for (const b of bytes) { v = (v << 8) | b; bits += 8; while (bits >= 5) { s += A[(v >>> (bits - 5)) & 31]; bits -= 5; } }
  if (bits) s += A[(v << (5 - bits)) & 31];
  return s;
}
const algorandAddress = pub => base32(cat(pub, sha512_256(pub).slice(-4)));
const hex = b => Array.from(b, x => x.toString(16).padStart(2, "0")).join("");
// Algorand native post-quantum accounts (go-algorand #6639, consensus v42):
// the Falcon-1024 seed is SHA-512/256("PQK" || "f1" || entropy). The PQ address
// needs Falcon key generation, which this page does not run (see docs/QUANTUM.md).
const pqFalconSeed = entropy => sha512_256(cat(new TextEncoder().encode("PQKf1"), entropy));
function describe(payload, pq = false) {
  if (!pq) { const pub = ed25519PublicKey(payload); return { kind: "Algorand account (ed25519)", address: algorandAddress(pub), pub }; }
  const id = sha512_256(pqFalconSeed(payload)).slice(0, 8);
  return { kind: "Algorand PQ account (Falcon-1024, scheme f1)", seedId: hex(id), pub: id };
}

// Coven: Shamir over GF(256)
const EXP = new Uint8Array(512), LOG = new Uint8Array(256);
for (let i = 0, x = 1; i < 255; i++) { EXP[i] = x; LOG[x] = i; x ^= (x << 1) ^ (x & 0x80 ? 0x11b : 0); x &= 255; }
for (let i = 255; i < 512; i++) EXP[i] = EXP[i - 255];
const gmul = (a, b) => a && b ? EXP[LOG[a] + LOG[b]] : 0;
const gdiv = (a, b) => a ? EXP[LOG[a] - LOG[b] + 255] : 0;
const randomBytes = n => crypto.getRandomValues(new Uint8Array(n));

// `coeffs` is only for test vectors; normal use draws them from the CSPRNG.
function covenSplit(secret, k, n, coeffs = null) {
  k = Number(k); n = Number(n);
  if (!Number.isInteger(k) || !Number.isInteger(n) || !(2 <= k && k <= n && n <= 15)) throw new Error("need whole numbers with 2 ≤ threshold ≤ shards ≤ 15");
  const own = !coeffs;
  coeffs = coeffs || Array.from({ length: k - 1 }, () => randomBytes(secret.length));
  if (coeffs.length !== k - 1 || coeffs.some(c => c.length !== secret.length)) throw new Error("a threshold of k needs k - 1 coefficient rows, each as long as the secret");
  const shards = [];
  for (let x = 1; x <= n; x++) {
    const y = Uint8Array.from(secret, (s, i) => { let acc = 0; for (let c = coeffs.length - 1; c >= 0; c--) acc = gmul(acc ^ coeffs[c][i], x); return acc ^ s; });
    shards.push({ header: (SEAL_VERSION << 8) | ((k - 1) << 4) | x, y });
  }
  // The coefficients with any one shard give the secret, so the ones drawn here are overwritten (best effort in a browser).
  if (own) coeffs.forEach(c => c.fill(0));
  return shards;
}
// Returns the secret as a Uint8Array that carries one more property, `unconfirmed`.
// unconfirmed === true: exactly k distinct shards were given, so nothing checks that they come from one split.
//   Shards of two different splits then give 32 bytes that are no one's key, with no error. The caller must say
//   that the address has to be compared with the one written down at split time.
// unconfirmed === false: more than k were given and every extra shard agrees with the first k.
// (The flag is a property of the returned array only: a .slice() copy does not carry it.)
function covenBind(shards) {
  if (!shards.length) throw new Error("no shards given");
  for (const s of shards) { if (s.header == null) throw new Error("not a shard: it has no header word"); checkHeader(s.header); }
  const ks = new Set(shards.map(s => (s.header >> 4) & 15));
  if (ks.size !== 1) throw new Error("shards come from covens with different thresholds");
  if (shards.some(s => s.y.length !== shards[0].y.length)) throw new Error("shards are of different lengths");
  const k = [...ks][0] + 1, xs = new Map();
  for (const s of shards) {
    const x = s.header & 15, had = xs.get(x);
    // the same shard given twice counts once; two different shards with one number cannot be from one coven
    if (had && hex(had) !== hex(s.y)) throw new Error(`two different shards both say they are number ${x} — they are not from the same coven`);
    if (!had) xs.set(x, s.y);
  }
  if (xs.size < k) throw new Error(`this coven needs ${k} distinct shards, got ${xs.size}`);
  const pts = [...xs.entries()].sort((a, b) => a[0] - b[0]), base = pts.slice(0, k);
  // the value at x0 of the polynomial through the first k shards: x0 = 0 is the secret
  const at = x0 => Uint8Array.from(base[0][1], (_, i) => base.reduce((acc, [xj, yj], j) => {
    let num = 1, den = 1;
    base.forEach(([xm], m) => { if (m !== j) { num = gmul(num, x0 ^ xm); den = gmul(den, xj ^ xm); } });
    return acc ^ gmul(yj[i], gdiv(num, den));
  }, 0));
  for (const [x, y] of pts.slice(k)) {
    const want = at(x), same = hex(want) === hex(y); want.fill(0);
    if (!same) throw new Error("surplus shards disagree — they are not from the same coven");
  }
  const secret = at(0);
  secret.unconfirmed = pts.length === k;
  return secret;
}
function gatherEntropy(n, incantation, moves) {      // moves: 64 bytes hashed from pointer movement, or nothing
  const raw = randomBytes(n), enc = new TextEncoder();
  if (!incantation && !moves) return raw;
  // Extra input is hashed into the browser's randomness; it can never weaken it.
  const mix = cat(raw, enc.encode(incantation ? "\0incantation\0" + incantation : ""), enc.encode(moves ? "\0movement\0" : ""), moves || new Uint8Array(0)), out = sha512(mix).slice(0, n);
  raw.fill(0); mix.fill(0);
  return out;
}

// Known-answer tests. Vectors are shared with dmnemonic.py and SPEC.md; the
// ed25519 and Algorand values come from RFC 8032 and algosdk, not from this code.
const unhex = h => Uint8Array.from(h.match(/../g), x => parseInt(x, 16));
const VECTORS = /*@@VECTORS@@*/;
function selfTest() {
  const fails = [], ok = (name, cond) => { if (!cond) fails.push(name); };
  const abc = new TextEncoder().encode("abc");
  try {
    ok("SHA-512", hex(sha512(abc)).startsWith("ddaf35a193617aba"));
    ok("SHA-512/256", hex(sha512_256(abc)) === VECTORS.sha512_256_abc);
    for (const v of VECTORS.accounts) {
      const seed = unhex(v.seed), pub = ed25519PublicKey(seed);
      ok("Ed25519", hex(pub) === v.pub);
      ok("address", algorandAddress(pub) === v.address);
      ok("dmnemonic", encode(seed, ALGORAND).join(" ") === v.dmnemonic);
      ok("demonic", encode(seed, GRIMOIRE).join(" ") === v.demonic);
      ok("decode", hex(decode(v.demonic).payload) === v.seed);
    }
    // hellfire: fixed phrases from vectors.json, the same literals dmnemonic.py checks. A change to the 12-bit
    // packing made alike on both sides still fails here, because these were written down, not computed.
    const hf = VECTORS.hellfire;
    ok("hellfire list", new Set(HELLFIRE_WORDS).size === 4096 && hf.words === 4096 && HELLFIRE_WORDS[0] === hf.first && HELLFIRE_WORDS[4095] === hf.last
      && !HELLFIRE_WORDS.some(w => ALGORAND.lookup(w) !== undefined || GRIMOIRE.lookup(w) !== undefined));
    VECTORS.accounts.forEach((v, i) => {
      ok("hellfire", encode(unhex(v.seed), HELLFIRE).join(" ") === hf.phrases[i]);
      const back = decode(hf.phrases[i]); ok("hellfire decode", hex(back.payload) === v.seed && back.lex === HELLFIRE && back.header === null && back.legacy === false);
    });
    { const sh = decode(hf.shard.phrase); ok("hellfire shard", sh.header === hf.shard.header && hex(sh.payload) === hf.shard.payload && sh.legacy === false && encode(sh.payload, HELLFIRE, sh.header).join(" ") === hf.shard.phrase); }
    { const o = decode(hf.old22); ok("hellfire old 22-word form", hex(o.payload) === VECTORS.accounts[0].seed && o.header === null && o.legacy === true && o.lex === HELLFIRE); }
    { const o = decode(hf.old23); ok("hellfire old 23-word shard", hex(o.payload) === hf.shard.payload && o.header === hf.shard.header && o.legacy === true); }
    // luv: fixed phrases and one shard, the same literals dmnemonic.py checks
    const lv = VECTORS.luv, old = new Set([...ALGORAND_WORDS, ...GRIMOIRE_WORDS, ...HELLFIRE_WORDS]);
    ok("luv list", new Set(LUV_WORDS).size === 2048 && LUV_WORDS[0] === lv.first && LUV_WORDS[2047] === lv.last && !LUV_WORDS.some(w => old.has(w)));
    VECTORS.accounts.forEach((v, i) => { const b = decode(lv.phrases[i]); ok("luv", encode(unhex(v.seed), LUV).join(" ") === lv.phrases[i] && hex(b.payload) === v.seed && b.lex === LUV && b.header === null); });
    { const sh = decode(lv.shard.phrase); ok("luv shard", sh.header === lv.shard.header && hex(sh.payload) === lv.shard.payload); }
    ok("numbered layout", hex(decode(hf.phrases[0].split(" ").map((w, i) => `${i + 1}. ${w}`).join("\n")).payload) === VECTORS.accounts[0].seed);
    const refuses = f => { try { f(); return false; } catch (e) { return true; } };
    const c = VECTORS.coven, shards = covenSplit(unhex(c.seed), c.k, c.n, c.coeffs.map(unhex));
    ok("coven split", shards.every((s, i) => encode(s.y, GRIMOIRE, s.header).join(" ") === c.shards[i]));
    const read = t => { const d = decode(t); return { header: d.header, y: d.payload }; };
    const exact = covenBind(c.shards.slice(-c.k).map(read)), all = covenBind(c.shards.map(read));
    ok("coven bind", hex(exact) === c.seed && exact.unconfirmed === true && hex(all) === c.seed && all.unconfirmed === false);
    // what a bind must refuse: a shard numbered 0, an unknown version, two different shards with one number,
    // and a surplus shard that is not on the same curve
    const s1 = read(c.shards[0]), s2 = read(c.shards[1]), s3 = read(c.shards[2]), other = { header: s3.header, y: s3.y.map(b => b ^ 1) };
    ok("coven refuses", refuses(() => covenBind([s1, s2, { header: 0x120, y: s3.y }])) && refuses(() => covenBind([s1, s2, { header: 0x223, y: s3.y }]))
      && refuses(() => covenBind([s1, s2, s3, other])) && refuses(() => covenBind([s1, s2, other, read(c.shards[3])]))
      && refuses(() => covenBind([s1, s1, s2])) && refuses(() => covenBind([])) && refuses(() => covenSplit(unhex(c.seed), 2.9, 3))
      && refuses(() => decode(encode(s3.y, GRIMOIRE, 0x120).join(" "))) && refuses(() => decode(encode(s3.y, HELLFIRE, 3000).join(" "))));
    const q = VECTORS.quantum;
    ok("PQ phrase", hex(decode(q.demonic).payload) === q.entropy && encode(unhex(q.entropy), ALGORAND).join(" ") === q.dmnemonic);
    ok("PQ Falcon seed", hex(pqFalconSeed(unhex(q.entropy))) === q.falcon_seed);
    ok("lexicon", new Set(GRIMOIRE_WORDS).size === 2048 && !GRIMOIRE_WORDS.some(w => ALGORAND.lookup(w) !== undefined));
    const r1 = randomBytes(64), r2 = randomBytes(64);
    ok("CSPRNG", hex(r1) !== hex(r2) && new Set(r1).size > 16);
  } catch (e) { fails.push("exception: " + e.message); }
  return fails;
}
