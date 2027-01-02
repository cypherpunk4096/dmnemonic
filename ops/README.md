# dmnemonic.pythai.net

The page, served as it is. `index.html` is the page with the logo, three pictures on a card that turns; `dmnemonic.html` is the
plain page with no pictures, the file to save and carry offline. Beside them are the three pictures, the share cards
`og-dmnemonic.png` and `share.jpg`, and `SHA256SUMS.txt`. The two HTML files are different files with different hashes: that is expected. Static files
on the PYTHAI server, two Apache sites in this folder, certificate by certbot.

| file here | port | what it does |
|---|---|---|
| `dmnemonic.pythai.net.conf` | 80 | serves no page: one permanent redirect to `https://dmnemonic.pythai.net/` |
| `dmnemonic.pythai.net-le-ssl.conf` | 443 | serves the folder, with the headers below |

Both files are safe to install as they are. The redirect is written in the port-80 file itself, so putting the
repository's copy back on the server does not open the page over plain HTTP. They need `mod_ssl`, `mod_headers`
and `mod_alias`; run Apache's own configuration test before reloading.

Headers on the HTTPS site:

- `Strict-Transport-Security: max-age=63072000; includeSubDomains`. Two years, for this name and names under it
  (it does not reach other pythai.net names). After one visit a browser will not ask for the page over HTTP again.
  **Limit:** the very first visit from a bare name or an `http://` link still passes through the redirect, and
  someone on the path can change that one answer. A bookmark to the `https://` address, or the saved file, avoids it.
- `Content-Security-Policy`: `default-src 'none'`, inline script and style only, `img-src 'self' data:`, no form
  target, no base, no framing. `index.html` loads its three pictures from this server and nothing else.
  **Limit:** a content policy does not stop a page from navigating away, so it is not a defence against a changed
  page; HTTPS and the saved, hash-checked file are.
- `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`, `X-Frame-Options: DENY`.

```bash
DMNEMONIC_SITE=https://dmnemonic.pythai.net/ DMNEMONIC_OG=https://dmnemonic.pythai.net/og-dmnemonic.png \
  DMNEMONIC_SITE_OUT=/tmp/dmnemonic-site python3 build.py     # the folder: 8 files
# copy the folder's files to /var/www/dmnemonic/
python3 build.py          # then build again without them, so the file in the repository is the usual one
git status --short dmnemonic.html dist/     # must print nothing: the tracked page is unchanged
sha256sum /tmp/dmnemonic-site/dmnemonic.html dmnemonic.html    # compare the two; see below
```

**The file to save must be the repository's file.** A visitor who saves `dmnemonic.html` from the site should be
able to compare it with the hash published in the repository (`dist/SHA256SUMS`). So before copying the folder,
compare the two hashes printed by the last line above. If they are the same, publish. If they differ, the build
wrote the site's address into the saved file: copy the repository's `dmnemonic.html` over the folder's one and make
`SHA256SUMS.txt` again (`cd /tmp/dmnemonic-site && sha256sum * > SHA256SUMS.txt` after removing the old one),
so that there is one `dmnemonic.html` in the world and one hash for it. `index.html` is a different file and has
its own line in `SHA256SUMS.txt`.

**Known limits of the share data** (they affect link previews and crawlers, not keys): built as above, `index.html`
still names DELTAVERSE as its site in the share and search data, because those lines follow `DMNEMONIC_ORIGIN`.
That is decided in `build.py` and `src/head.html`, not here.

The folder holds `index.html` (the page with the flip deck of three pictures, `src/flipdeck.html`), the three
pictures, `share.jpg`, `dmnemonic.html` (the plain page, no pictures: the file to save and carry offline) and
`SHA256SUMS.txt`. The site's header lets the page load pictures from its own address only (`img-src 'self' data:`).
So `index.html` does make three requests, all to this server, for its pictures; the saved `dmnemonic.html` makes none.

## The same folder on the permaweb, under a name minted at overlord_overlord.ar.io

The two HTML files are over Turbo's free size (106,496 bytes) since 2027-01-02, so uploading them is paid. Set
`DMNEMONIC_PERMAWEB=1` to have the build stop at a file over that size. Build it with
`DMNEMONIC_SITE=https://dmnemonic_overlord.ar.io/` (and `DMNEMONIC_OG` to match), then at
<https://overlord_overlord.ar.io/?edit=dmnemonic>: sign in with the wallet (one signature), mint the name
`dmnemonic` under **overlord** if it is not yours yet, choose the folder, publish. The page then opens at
`https://dmnemonic_overlord.ar.io/`. Publishing is permanent, and minting and pointing a name are the wallet
owner's own acts: no script here signs for them.

**Air gap.** The wallet that signs in to mint is an online wallet. A seed made with this page for funds is made on
a machine that is offline and stays offline, from the saved `dmnemonic.html`; it is never typed into a website.

For real funds, save the file and open it on a machine that is offline. A page fetched from a server is only as
good as that server on that day. `SHA256SUMS.txt` on the same server can show a damaged download; it cannot show a
changed one, because whoever changed the page could change the list too. Compare the saved file with the hash in
the repository instead ([docs/SUMMON.md](../docs/SUMMON.md), step 1).

## The address `/dmnemonic` and the landing page

- `https://dmnemonic.pythai.net/dmnemonic` is the page itself: the `Alias` line in the SSL config points it at
  `dmnemonic.html`. The root, `index.html`, is the same page with the logo.
- **Never copy `dmnemonic.html` over `index.html`.** That was done on 2026-12-31 because the page with the pictures was
  over the permaweb's free size, and the logo vanished from the site. A website has no such limit.
- `ops/landing.html` is the landing page that sits at `https://deltaverse.pythai.net/dmnemonic`. It carries the
  description, the share card and the three pictures, counts down three seconds and then opens the dapp. "Enter now"
  goes at once, "Stay here" stops the count. With scripts off it still moves on after three seconds.
