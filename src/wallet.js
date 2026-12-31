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
// ---- wallet file: the key sealed under a password, written to the user's own disk, opened again with no network ----
// Format "dmnemonic-wallet" version 1, the twin of the wallet code in dmnemonic.py (the two write and open the same file).
// PBKDF2-HMAC-SHA-512 (600,000 rounds, 16-byte salt) makes a 256-bit key; AES-256-GCM (12-byte nonce) seals the
// 32-byte seed. The kind, the address and the KDF settings are bound in as associated data, so a file whose label
// was edited does not open. The password never leaves this page. The file is named <address>.dmnemonic-wallet.json.
// Limits, stated openly: a password seal is classical work. AES-256 keeps about 128 bits against Grover's search,
// and a weak password is weak either way: the file is only as strong as the password. PBKDF2 is not memory-hard.
// This file comes after core.js in the same script: it uses describe, randomBytes, hex, unhex and VECTORS from there.
const WALLET_FORMAT = "dmnemonic-wallet", WALLET_VERSION = 1, WALLET_ROUNDS = 600000;
const WALLET_ROUNDS_MIN = 100000, WALLET_ROUNDS_MAX = 20000000, WALLET_PASSWORD_MIN = 12;
const WALLET_KINDS = new Map([["algorand-ed25519", false], ["algorand-falcon1024-master", true]]);  // kind -> is a PQ master phrase
const walletB64 = b => btoa(String.fromCharCode(...b));
// Strict base64 of a known length: the same text is refused or read alike here and in dmnemonic.py.
function walletUnB64(s, nbytes, what) {
  if (typeof s !== "string" || !/^(?:[A-Za-z0-9+/]{4})*(?:[A-Za-z0-9+/]{2}==|[A-Za-z0-9+/]{3}=)?$/.test(s)) throw new Error(`this wallet file's ${what} is not base64`);
  const raw = Uint8Array.from(atob(s), c => c.charCodeAt(0));
  if (raw.length !== nbytes) throw new Error(`this wallet file's ${what} is ${raw.length} bytes, where the format has ${nbytes}`);
  return raw;
}
const walletAad = w => new TextEncoder().encode([w.format, w.version, w.kind, w.address, w.kdf.name, w.kdf.hash, w.kdf.iterations, w.kdf.salt, w.cipher.name, w.cipher.nonce].join("|"));
// The name a wallet file carries: the Algorand address, or for a PQ master phrase "pq-" and its seed id
// (the Falcon address needs key generation, which this page does not run).
const walletAddress = (seed, pq) => { const d = describe(seed, pq); return pq ? "pq-" + d.seedId : d.address; };
const walletName = w => `${w.address}.dmnemonic-wallet.json`;
const walletRoundsOk = r => Number.isInteger(r) && r >= WALLET_ROUNDS_MIN && r <= WALLET_ROUNDS_MAX;
async function walletKey(password, salt, rounds) {
  if (!globalThis.crypto || !crypto.subtle) throw new Error("this browser gives the page no WebCrypto here, so it cannot seal or open a wallet file");
  const pw = new TextEncoder().encode(password.normalize("NFKC"));
  try {
    const base = await crypto.subtle.importKey("raw", pw, "PBKDF2", false, ["deriveKey"]);
    return await crypto.subtle.deriveKey({ name: "PBKDF2", hash: "SHA-512", salt, iterations: rounds }, base, { name: "AES-GCM", length: 256 }, false, ["encrypt", "decrypt"]);
  } finally { pw.fill(0); }
}
/** seed: 32 bytes (Uint8Array). pq: a Falcon-1024 master phrase, whose file is named by its seed id.
 *  opts.salt, opts.nonce and opts.rounds are for test vectors; normal use draws salt and nonce from the CSPRNG.
 *  Returns the wallet object; JSON.stringify(w, null, 1) is the file's text and walletName(w) its name. */
async function walletSeal(seed, pq, password, opts = {}) {
  if (!(seed instanceof Uint8Array) || seed.length !== 32) throw new Error("a wallet file holds one 32-byte key");
  if (typeof password !== "string" || [...password].length < WALLET_PASSWORD_MIN) throw new Error(`the password needs at least ${WALLET_PASSWORD_MIN} characters`);
  const salt = opts.salt || randomBytes(16), nonce = opts.nonce || randomBytes(12), rounds = opts.rounds == null ? WALLET_ROUNDS : opts.rounds;
  if (salt.length !== 16 || nonce.length !== 12) throw new Error("a wallet file has a 16-byte salt and a 12-byte nonce");
  if (!walletRoundsOk(rounds)) throw new Error(`rounds must be a whole number from ${WALLET_ROUNDS_MIN} to ${WALLET_ROUNDS_MAX}`);
  pq = !!pq;
  const w = { format: WALLET_FORMAT, version: WALLET_VERSION, kind: pq ? "algorand-falcon1024-master" : "algorand-ed25519",
    address: walletAddress(seed, pq),
    kdf: { name: "PBKDF2", hash: "SHA-512", iterations: rounds, salt: walletB64(salt) },
    cipher: { name: "AES-256-GCM", nonce: walletB64(nonce) }, sealed: "" };
  const key = await walletKey(password, salt, rounds);
  w.sealed = walletB64(new Uint8Array(await crypto.subtle.encrypt({ name: "AES-GCM", iv: nonce, additionalData: walletAad(w), tagLength: 128 }, key, seed)));
  return w;
}
/** text: the file's JSON text, or the object already parsed. Returns { seed, pq, address }.
 *  Throws on a wrong password, an edited file, or a key that does not give the address the file names. */
async function walletOpen(text, password) {
  let w; try { w = typeof text === "string" ? JSON.parse(text) : text; } catch (e) { throw new Error("this is not a wallet file"); }
  if (!w || typeof w !== "object" || w.format !== WALLET_FORMAT) throw new Error("this is not a dmnemonic wallet file");
  if (w.version !== WALLET_VERSION) throw new Error("this wallet file is version " + w.version + ", which this page does not read");
  if (!w.kdf || w.kdf.name !== "PBKDF2" || w.kdf.hash !== "SHA-512" || !w.cipher || w.cipher.name !== "AES-256-GCM") throw new Error("this wallet file names a seal this page does not have");
  const rounds = w.kdf.iterations; if (!walletRoundsOk(rounds)) throw new Error("this wallet file asks for an unreasonable number of rounds");
  if (!WALLET_KINDS.has(w.kind)) throw new Error("this wallet file holds a kind of key this page does not know");
  if (typeof w.address !== "string") throw new Error("this wallet file names no address");
  if (typeof password !== "string") throw new Error("the password must be text");
  const pq = WALLET_KINDS.get(w.kind);
  const salt = walletUnB64(w.kdf.salt, 16, "salt"), nonce = walletUnB64(w.cipher.nonce, 12, "nonce"), sealed = walletUnB64(w.sealed, 48, "sealed key");
  const key = await walletKey(password, salt, rounds); let seed;
  try { seed = new Uint8Array(await crypto.subtle.decrypt({ name: "AES-GCM", iv: nonce, additionalData: walletAad(w), tagLength: 128 }, key, sealed)); }
  catch (e) { throw new Error("it does not open: the password is wrong, or the file was changed"); }
  if (seed.length !== 32 || walletAddress(seed, pq) !== w.address) { seed.fill(0); throw new Error("the key inside does not give the address this file names"); }
  return { seed, pq, address: w.address };
}
/** Opens the fixed wallet file of vectors.json (the same one dmnemonic.py checks) and seals it again from its parts.
 *  Returns a list of failures, empty when good. It runs three key derivations of 100,000 rounds: well under a second. */
async function walletSelfTest() {
  const fails = [], ok = (name, cond) => { if (!cond) fails.push(name); };
  const refuses = async f => { try { await f(); return false; } catch (e) { return true; } };
  try {
    const v = VECTORS.wallet, f = v.file, seed = unhex(v.seed);
    const w = await walletSeal(seed, false, v.password, { salt: unhex(v.salt), nonce: unhex(v.nonce), rounds: v.rounds });
    ok("wallet seal", w.sealed === f.sealed && w.address === f.address && w.kind === f.kind && w.kdf.salt === f.kdf.salt && w.cipher.nonce === f.cipher.nonce
      && hex(walletAad(w)) === hex(walletAad(f)) && walletName(w) === v.name);
    const o = await walletOpen(JSON.stringify(f), v.password);
    ok("wallet open", hex(o.seed) === v.seed && o.pq === false && o.address === f.address);
    // the label is bound in: the same file with one letter of its address changed must not open
    ok("wallet refuses", await refuses(() => walletOpen({ ...f, address: "A" + f.address.slice(1) }, v.password)));
  } catch (e) { fails.push("wallet exception: " + e.message); }
  return fails;
}
