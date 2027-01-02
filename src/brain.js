// A brain wallet: the key is worked out from a phrase, every time, and kept nowhere. Same rule as dmnemonic.py:
//   seed = scrypt(phrase, "dmnemonic/brain/v1" 00 detail, N = 2^17, r = 8, p = 1, 32 bytes)
// Both texts: NFKD, A-Z to a-z, runs of space, tab and line ends to one space, ends trimmed, UTF-8.
// scrypt (RFC 7914) is slow and takes 128 MB for each guess; old brain wallets used one SHA-256 and were emptied by
// guessing. It slows a guesser down and no more: a phrase that somebody can think of is still lost.
const BRAIN_N = 1 << 17, BRAIN_WORDS = 8;
const brainText = s => s.normalize("NFKD").replace(/[A-Z]/g, c => c.toLowerCase()).replace(/[ \t\r\n]+/g, " ").replace(/^ | $/g, "");
async function scrypt(pass, salt, N, r, len, tick) {
  if (!globalThis.crypto || !crypto.subtle) throw new Error("this browser gives the page no WebCrypto here, so it cannot open a brain wallet");
  const base = await crypto.subtle.importKey("raw", pass, "PBKDF2", false, ["deriveBits"]);
  const pb = async (s, n) => new Uint8Array(await crypto.subtle.deriveBits({ name: "PBKDF2", hash: "SHA-256", salt: s, iterations: 1 }, base, n * 8));
  const W = 32 * r, b = await pb(salt, 4 * W), dv = new DataView(b.buffer);
  const V = new Uint32Array(W * N), X = new Uint32Array(W), Y = new Uint32Array(W), z = new Uint32Array(16), x = new Uint32Array(16);
  for (let i = 0; i < W; i++) X[i] = dv.getUint32(4 * i, true);
  const mix = () => {                                  // BlockMix with Salsa20/8, X to X
    for (let i = 0; i < 16; i++) z[i] = X[W - 16 + i];
    for (let k = 0; k < 2 * r; k++) {
      for (let i = 0; i < 16; i++) x[i] = z[i] ^= X[16 * k + i];
      let [a0, a1, a2, a3, a4, a5, a6, a7, a8, a9, a10, a11, a12, a13, a14, a15] = x, t;
      for (let i = 0; i < 4; i++) {
        t = a0 + a12 | 0; a4 ^= t << 7 | t >>> 25; t = a4 + a0 | 0; a8 ^= t << 9 | t >>> 23; t = a8 + a4 | 0; a12 ^= t << 13 | t >>> 19; t = a12 + a8 | 0; a0 ^= t << 18 | t >>> 14;
        t = a5 + a1 | 0; a9 ^= t << 7 | t >>> 25; t = a9 + a5 | 0; a13 ^= t << 9 | t >>> 23; t = a13 + a9 | 0; a1 ^= t << 13 | t >>> 19; t = a1 + a13 | 0; a5 ^= t << 18 | t >>> 14;
        t = a10 + a6 | 0; a14 ^= t << 7 | t >>> 25; t = a14 + a10 | 0; a2 ^= t << 9 | t >>> 23; t = a2 + a14 | 0; a6 ^= t << 13 | t >>> 19; t = a6 + a2 | 0; a10 ^= t << 18 | t >>> 14;
        t = a15 + a11 | 0; a3 ^= t << 7 | t >>> 25; t = a3 + a15 | 0; a7 ^= t << 9 | t >>> 23; t = a7 + a3 | 0; a11 ^= t << 13 | t >>> 19; t = a11 + a7 | 0; a15 ^= t << 18 | t >>> 14;
        t = a0 + a3 | 0; a1 ^= t << 7 | t >>> 25; t = a1 + a0 | 0; a2 ^= t << 9 | t >>> 23; t = a2 + a1 | 0; a3 ^= t << 13 | t >>> 19; t = a3 + a2 | 0; a0 ^= t << 18 | t >>> 14;
        t = a5 + a4 | 0; a6 ^= t << 7 | t >>> 25; t = a6 + a5 | 0; a7 ^= t << 9 | t >>> 23; t = a7 + a6 | 0; a4 ^= t << 13 | t >>> 19; t = a4 + a7 | 0; a5 ^= t << 18 | t >>> 14;
        t = a10 + a9 | 0; a11 ^= t << 7 | t >>> 25; t = a11 + a10 | 0; a8 ^= t << 9 | t >>> 23; t = a8 + a11 | 0; a9 ^= t << 13 | t >>> 19; t = a9 + a8 | 0; a10 ^= t << 18 | t >>> 14;
        t = a15 + a14 | 0; a12 ^= t << 7 | t >>> 25; t = a12 + a15 | 0; a13 ^= t << 9 | t >>> 23; t = a13 + a12 | 0; a14 ^= t << 13 | t >>> 19; t = a14 + a13 | 0; a15 ^= t << 18 | t >>> 14;
      }
      z[0] += a0; z[1] += a1; z[2] += a2; z[3] += a3; z[4] += a4; z[5] += a5; z[6] += a6; z[7] += a7;
      z[8] += a8; z[9] += a9; z[10] += a10; z[11] += a11; z[12] += a12; z[13] += a13; z[14] += a14; z[15] += a15;
      Y.set(z, (k & 1 ? r + (k >> 1) : k >> 1) * 16);
    }
    X.set(Y);
  };
  try {
    for (let i = 0; i < 2 * N; i++) {
      if (tick && !(i & 8191)) { tick(i / (2 * N)); await new Promise(f => setTimeout(f)); }   // lets the page breathe
      if (i < N) V.set(X, W * i);
      else { const j = W * (X[W - 16] & N - 1); for (let k = 0; k < W; k++) X[k] ^= V[j + k]; }
      mix();
    }
    for (let i = 0; i < W; i++) dv.setUint32(4 * i, X[i], true);
    return await pb(b, len);
  } finally { [V, X, Y, z, x, b].forEach(a => a.fill(0)); }
}
async function brainSeed(phrase, detail, opts = {}) {
  const t = brainText(phrase), w = t.split(" "), e = new TextEncoder();
  if (w.length < BRAIN_WORDS || new Set(w).size < BRAIN_WORDS - 1) throw new Error(`a brain phrase needs at least ${BRAIN_WORDS} words, nearly all different; this one is too easy to guess`);
  const p = e.encode(t);
  try { return await scrypt(p, e.encode("dmnemonic/brain/v1\0" + brainText(detail || "")), opts.N || BRAIN_N, 8, 32, opts.tick); } finally { p.fill(0); }
}
// Words for a brain phrase, drawn at random from one tongue: 11 or 12 bits each, every word equally likely.
function brainSuggest(lex, moves) {
  const b = gatherEntropy(32, "", moves), w = Array.from({ length: BRAIN_WORDS }, (_, i) => lex.words[(b[2 * i] << 8 | b[2 * i + 1]) & lex.words.length - 1]);
  b.fill(0); return new Set(w).size < BRAIN_WORDS ? brainSuggest(lex) : w.join(" ");
}
async function brainSelfTest() {
  try { const v = VECTORS.brain.quick; return hex(await brainSeed(v.phrase, v.detail, { N: v.n })) === v.seed ? [] : ["brain"]; } catch (e) { return ["brain exception: " + e.message]; }
}
