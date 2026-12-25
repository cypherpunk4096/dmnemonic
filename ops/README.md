# dmnemonic.pythai.net

The page, served as it is: `index.html` is `dmnemonic.html` built for this address, beside `dmnemonic.html` (the
same file, to save), `og-dmnemonic.png` and `SHA256SUMS.txt`. Static files on the PYTHAI server; Apache site
`dmnemonic.pythai.net.conf`, certificate by certbot.

```bash
DMNEMONIC_SITE=https://dmnemonic.pythai.net/ DMNEMONIC_OG=https://dmnemonic.pythai.net/og-dmnemonic.png python3 build.py
# copy dmnemonic.html as index.html and dmnemonic.html, with assets/og-dmnemonic.png, to /var/www/dmnemonic/
python3 build.py          # then build again without the two, so the file in the repository is the usual one
```

For real funds, save the file and open it on a machine that is offline. A page fetched from a server is only as
good as that server on that day; `SHA256SUMS.txt` is there to compare a saved copy with.
