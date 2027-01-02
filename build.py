#!/usr/bin/env python3
# dmnemonic — Algorand keys in the dmnemonic and demonic tongues
# Copyright (C) 2026 Professor Codephreak and the cypherpunk4096 contributors
# SPDX-License-Identifier: MIT
# Backend component, MIT licensed; see LICENSE-MIT.
"""Assemble the page from src/ into its forms.

  dmnemonic.html               standalone document with a no-network CSP (use this offline)
  dist/demonic-creator.html    fragment for publishing as a claude.ai Artifact
  dist/SHA256SUMS              the hashes of those two; check with: sha256sum -c dist/SHA256SUMS
  ~/DeltaVerse/pages/dmnemonic.html   standalone copy inside the DeltaVerse site, only with --deltaverse

These files are the same bytes whatever the environment holds: the addresses in them are the defaults below.
The site folder (DMNEMONIC_SITE_OUT) is the only output that follows DMNEMONIC_ORIGIN, DMNEMONIC_SITE and
DMNEMONIC_OG, and only in its index.html; the dmnemonic.html in that folder is the repository's file.
"""
import argparse, base64, hashlib, html, json, os, pathlib, re, sys, urllib.parse

ROOT = pathlib.Path(__file__).resolve().parent
DEFAULT_ORIGIN = "https://deltaverse.pythai.net"
SEO_TITLE = "dmnemonic Creator: Algorand seed phrases and post-quantum keys"
ARTIFACT_TITLE = "<title>dmnemonic Creator</title>"
LOGO_MARK = "<!--@@LOGO@@-->"      # the site's front page gets the flip deck here; the saved page keeps its drawn mark
JS_MARK = '<script>document.documentElement.classList.add("js")</script>'
CSP_MARK = "@@CSP_SCRIPT@@"
FREE = 107520 - 1024            # Turbo's free size for one signed item, less room for its envelope

HELP = """\
environment (all optional):
  DMNEMONIC_SITE_OUT  a folder to write the site into: index.html with the flip deck, dmnemonic.html (the
                      repository's file, byte for byte), the pictures, the share cards and SHA256SUMS.txt.
                      A file over %d bytes is named; it is no problem for a website.
  DMNEMONIC_PERMAWEB  set to 1 to stop the build at such a file: over that size an upload to Arweave is paid
  DMNEMONIC_ORIGIN    the site the folder's index.html belongs to (default %s)
  DMNEMONIC_SITE      that page's own address (default <origin>/dmnemonic)
  DMNEMONIC_OG        the address of its share picture (default <origin>/gfx/og-dmnemonic.png)

The three address variables change the folder's index.html and nothing else, so they are refused without
DMNEMONIC_SITE_OUT. dmnemonic.html, dist/ and the --deltaverse copy never depend on the environment.

limits: the build reads and writes UTF-8 whatever the locale says. It checks that every marker in src/ is
filled exactly as often as expected; it does not run the page. tests/ and a browser do that.
""" % (FREE, DEFAULT_ORIGIN)


def die(msg):
    sys.exit(f"build.py: {msg}")


def read(path):
    """A source file as text. Always UTF-8: the locale has no say in what the page is."""
    try:
        return path.read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError) as e:
        die(f"cannot read {path}: {e}")


def fill(text, mark, value, what, times=1):
    """Put value in place of mark. The mark must be there exactly `times` times (None: at least once),
    so a marker that was renamed or dropped in src/ stops the build where it used to pass in silence."""
    n = text.count(mark)
    if n == 0 or (times is not None and n != times):
        die(f"{what}: expected {mark!r} {'at least once' if times is None else f'{times} time(s)'}, found it {n} time(s)")
    return text.replace(mark, value)


def js_json(obj):
    """JSON that is safe inside a <script>: no '</' and no '<!--' can end or confuse the element.
    Written without the spaces after , and : (the same values, fewer bytes)."""
    return json.dumps(obj, separators=(",", ":")).replace("</", "<\\/").replace("<!--", "<\\!--")


# ---- the squeeze: fewer bytes, the same program ---------------------------------------------------------------
# The site folder has a size limit for each file (FREE), and the page with the flip deck is over it as written.
# So the scripts lose their full-line // comments, blank lines and leading indentation, and the style blocks lose
# their /* */ comments and runs of whitespace. Nothing inside a string, a template literal or a regular expression
# is touched, and the /* */ notices in the scripts (copyright and licence) stay. The rule is "when unsure, leave
# it": a script line is changed only if the scanner below is sure the line starts in plain code, and the first
# thing it cannot read makes it leave the rest of that script as it was written.
# Limit, stated openly: the scanner is a small reader of JavaScript, not a parser. It is right for the code in
# src/ today, which tests/test_twins_js.py (the engine under Node) and the page's own self-test in a browser show
# for each build; it has not been shown right for every program that could be written.
_RE_BEFORE = set("(,=:[!&|?{};+-*%<>~^")
_RE_WORDS = {"return", "typeof", "case", "in", "of", "delete", "void", "throw", "new", "else", "do", "instanceof", "yield", "await"}


def squeeze_js(src):
    if "\r" in src or "\u2028" in src or "\u2029" in src:
        return src
    lines, out = src.split("\n"), []
    stack = [["code", 0]]        # ["code", open braces] or ["tpl"]; more than one entry means inside a template literal
    block = False                # inside /* */
    prev = ""                    # the last thing read in code that was not blank: one character, or a whole word
    for at, line in enumerate(lines):
        plain = stack[-1][0] == "code" and not block
        kept = line
        if plain:
            kept = line.lstrip(" \t")
            if kept == "" or kept.startswith("//"):
                continue         # a blank line or a comment line in plain code: it holds no token and changes no state
        i, n, sure = 0, len(line), True
        while i < n:
            c, top = line[i], stack[-1]
            if block:
                j = line.find("*/", i)
                if j < 0:
                    break
                block, i = False, j + 2
            elif top[0] == "tpl":
                if c == "\\":
                    i += 2
                elif c == "`":
                    stack.pop(); prev = "`"; i += 1
                elif c == "$" and line[i + 1:i + 2] == "{":
                    stack.append(["code", 0]); prev = "{"; i += 2
                else:
                    i += 1
            elif c in " \t":
                i += 1
            elif c == "/" and line[i + 1:i + 2] == "/":
                break
            elif c == "/" and line[i + 1:i + 2] == "*":
                block, i = True, i + 2
            elif c in "'\"":
                j = i + 1
                while j < n and line[j] != c:
                    j += 2 if line[j] == "\\" else 1
                if j >= n:
                    sure = False; break          # a string that does not end on its line
                prev, i = c, j + 1
            elif c == "`":
                stack.append(["tpl"]); i += 1
            elif c == "/" and (prev == "" or prev in _RE_BEFORE or prev in _RE_WORDS):
                j, cls = i + 1, False            # a regular expression: ends at a / outside [...]
                while j < n and (cls or line[j] != "/"):
                    if line[j] == "\\":
                        j += 1
                    elif line[j] == "[":
                        cls = True
                    elif line[j] == "]":
                        cls = False
                    j += 1
                if j >= n:
                    sure = False; break
                prev, i = ")", j + 1             # what follows a regular expression is read as after a value
            elif c == "{":
                top[1] += 1; prev = c; i += 1
            elif c == "}":
                if top[1] == 0:
                    if len(stack) == 1:
                        sure = False; break      # a closing brace with nothing open
                    stack.pop()                  # the end of ${ ... }: back in the template's text
                else:
                    top[1] -= 1
                prev = c; i += 1
            elif c.isalnum() or c in "_$" or ord(c) > 127:
                j = i + 1
                while j < n and (line[j].isalnum() or line[j] in "_$" or ord(line[j]) > 127):
                    j += 1
                prev, i = line[i:j], j
            else:
                prev = c; i += 1
        if not sure:
            return "\n".join(out + lines[at:])   # unsure from here on: the rest stays as written
        out.append(kept)
    if block or len(stack) != 1 or stack[0][1] != 0:
        return src                               # the reading did not come out even: trust none of it
    return "\n".join(out)


def squeeze_css(src):
    out, i, n = [], 0, len(src)
    while i < n:
        c = src[i]
        if c in "'\"":
            j = i + 1
            while j < n and src[j] != c:
                if src[j] == "\n":
                    return src
                j += 2 if src[j] == "\\" else 1
            if j >= n:
                return src                       # a string that does not end: leave the whole block alone
            out.append(src[i:j + 1]); i = j + 1
        elif c == "/" and src[i + 1:i + 2] == "*":
            j = src.find("*/", i + 2)
            if j < 0:
                return src
            if out and out[-1] != " ":
                out.append(" ")                  # a comment separates tokens, so a space stands in for it
            i = j + 2
        elif c in " \t\n\r\f":
            if out and out[-1] != " ":
                out.append(" ")                  # a run of whitespace outside a string becomes one space
            i += 1
        else:
            out.append(c); i += 1
    return "".join(out)


_SCRIPT = re.compile(r"<script>(.*?)</script>", re.S)       # only the bare tag: JSON blocks carry a type and are left alone
_STYLE = re.compile(r"<style>(.*?)</style>", re.S)


def squeeze(doc):
    doc = _SCRIPT.sub(lambda m: "<script>" + squeeze_js(m.group(1)) + "</script>", doc)
    return _STYLE.sub(lambda m: "<style>" + squeeze_css_strings_safe(m.group(1)) + "</style>", doc)


def squeeze_css_strings_safe(css):
    """squeeze_css, kept only if every quoted string of the block is still there, in order and unchanged."""
    strings = lambda s: re.findall(r"\"(?:[^\"\\\n]|\\.)*\"|'(?:[^'\\\n]|\\.)*'", re.sub(r"/\*.*?\*/", "", s, flags=re.S))
    small = squeeze_css(css)
    return small if strings(small) == strings(css) else css


# ---- the content policy: scripts by hash --------------------------------------------------------------------
_ANY_SCRIPT = re.compile(r"<script\b([^>]*)>(.*?)</script>", re.S | re.I)
_DATA_TYPES = ("application/json", "application/ld+json")


def script_hashes(doc):
    """'sha256-...' for each inline script the browser will run, in page order. Data blocks are not run."""
    out = []
    for attrs, body in _ANY_SCRIPT.findall(doc):
        kind = re.search(r"""\btype\s*=\s*["']?([^"'\s>]+)""", attrs, re.I)
        if kind and kind.group(1).lower() in _DATA_TYPES:
            continue
        if kind or attrs.strip():
            die(f"a <script{attrs}> in the page is neither a plain inline script nor a JSON block; the policy has no rule for it")
        h = "'sha256-" + base64.b64encode(hashlib.sha256(body.encode("utf-8")).digest()).decode() + "'"
        if h not in out:
            out.append(h)
    return out


def seal_policy(doc, what):
    """Fill the page's script-src with the hashes of its own scripts, so nothing else can run as script.
    With hashes in force an inline handler (onclick="...") or a javascript: link would silently do nothing,
    so the build refuses a page that has one."""
    outside = _ANY_SCRIPT.sub("", doc)
    bad = re.search(r"""<[a-zA-Z][^<>]*\son[a-z]+\s*=|(?:href|src|action)\s*=\s*["']?\s*javascript:""", outside, re.I)
    if bad:
        die(f"{what}: inline handler or javascript: link near {bad.group(0)[:80]!r}; the hash policy would block it. Use addEventListener in the script.")
    return fill(doc, CSP_MARK, " ".join(script_hashes(doc)), f"{what} policy")


# ---- inputs -------------------------------------------------------------------------------------------------
_URL = re.compile(r"https?://[A-Za-z0-9.-]+(?::[0-9]{1,5})?(?:/[A-Za-z0-9._~/%+-]*)?")


def env_url(name, default):
    v = os.environ.get(name)
    if v is None:
        return default
    if not _URL.fullmatch(v):
        die(f"{name}={v!r} is not a plain http(s) address (letters, digits and . _ ~ / % + - only): it is written into the page as it is")
    return v


def engine_text():
    sys.path.insert(0, str(ROOT))
    import dmnemonic as d
    # A table row whose meaning is the word itself is sent as the word alone; plain() puts the pair back.
    pairs = lambda rows: js_json("|".join(w if w == g else f"{w}={g}" for w, g in rows)) + ".split('|').map(plain)"
    for rows in (d.ROOTS, d.SUFFIXES, d.HELL_ROOTS, d.HELL_ENDINGS, d.LUV_ROOTS, d.LUV_ENDINGS):
        if any("|" in w + g or "=" in w + g for w, g in rows):
            die("a word table holds '|' or '=', which the page uses to separate its rows")
    data = "const plain=r=>{const[w,g]=r.split('=');return[w,g||w]};\n" + "".join(f"const {n}={v};\n" for n, v in (
        ("ROOTS", pairs(d.ROOTS)), ("SUFFIXES", pairs(d.SUFFIXES)), ("ALGORAND_WORDS", js_json(" ".join(d.ALGORAND_WORDS)) + ".split(' ')"),
        ("HELL_ROOTS", pairs(d.HELL_ROOTS)), ("HELL_ENDINGS", pairs(d.HELL_ENDINGS)),
        ("LUV_ROOTS", pairs(d.LUV_ROOTS)), ("LUV_ENDINGS", pairs(d.LUV_ENDINGS))))
    core = fill(read(ROOT / "src/core.js"), "/*@@VECTORS@@*/", js_json(d.VECTORS), "src/core.js")
    # wallet.js comes after core.js in the same script: it uses describe, randomBytes, hex, unhex and VECTORS from there
    engine = squeeze_js(data + core + "\n" + read(ROOT / "src/wallet.js"))
    if "</script" in engine.lower() or "/*@@" in engine:
        die("the engine holds '</script' or an unfilled marker")
    return engine


def build_fragment():
    """dist/demonic-creator.html: the page without the document skeleton. Returns it with its engine's short hash."""
    engine = engine_text()
    version = hashlib.sha256(engine.encode("utf-8")).hexdigest()[:12]      # names the engine's bytes as they are in the page
    ui = read(ROOT / "src/ui.html")
    for mark in ("/*@@CORE@@*/", "/*@@BUILD@@*/", ARTIFACT_TITLE, JS_MARK, LOGO_MARK):
        if ui.count(mark) != 1:
            die(f"src/ui.html: expected {mark!r} once, found it {ui.count(mark)} time(s)")
    ui = squeeze(ui)                                                       # before the engine goes in: it is squeezed already
    ui = fill(ui, "/*@@BUILD@@*/", f"engine {version}", "src/ui.html")
    ui = fill(ui, "/*@@CORE@@*/", engine, "src/ui.html")
    for mark in (ARTIFACT_TITLE, JS_MARK):
        if ui.count(mark) != 1:
            die(f"the built page: expected {mark!r} once, found it {ui.count(mark)} time(s)")
    if "/*@@" in ui:
        die("src/ui.html: a /*@@...@@*/ marker is left unfilled")
    return ui, version


def seo_head(site, origin, og_image):
    """src/head.html with its addresses filled in. Used by the standalone page only."""
    seo = read(ROOT / "src/head.html")
    favicon = read(ROOT / "assets/favicon.svg").replace("\n", "").replace('"', "'")
    must = {"@@SITE@@": site, "@@OG_IMAGE@@": og_image,
            "@@FAVICON_SVG@@": "data:image/svg+xml," + urllib.parse.quote(favicon, safe=" /:=';,")}
    may = {"@@ORIGIN@@": lambda: origin,      # not in head.html today; filled if a later head uses them
           "@@APPLE_ICON@@": lambda: "data:image/png;base64," + base64.b64encode((ROOT / "assets/apple-touch-icon.png").read_bytes()).decode()}
    for k, v in must.items():
        seo = fill(seo, k, v, "src/head.html", times=None)
    for k, v in may.items():
        if k in seo:
            seo = seo.replace(k, v())
    left = sorted(set(re.findall(r"@@[A-Z_]+@@", seo)))
    if left or "@@" in seo:
        die(f"src/head.html: marker(s) the build has no value for: {', '.join(left) or '@@'}")
    return seo


def document(fragment, seo, deck=None):
    """The standalone document. With a deck (the site's index.html) the page may load pictures from its own address."""
    end = fragment.find("</style>")
    if end < 0:
        die("src/ui.html: no </style> to end the head at")
    end += len("</style>")
    head, body = fragment[:end], fragment[end:]
    # The artifact keeps its short name; the standalone page gets a search title and the SEO head.
    head = fill(head, ARTIFACT_TITLE, f"<title>{SEO_TITLE}</title>\n{seo}", "src/ui.html head")
    body = fill(body, LOGO_MARK, deck or "", "src/ui.html body")
    img = "'self' data:" if deck is not None else "data:"
    # script-src lists the hash of each script in this very file, so a script that is not one of them does not run.
    # style-src stays 'unsafe-inline': the page sets style attributes. Limit: a policy written in the file guards
    # the page as delivered; it cannot tell a changed file from the real one. The hash in dist/SHA256SUMS does that.
    doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src {CSP_MARK}; style-src 'unsafe-inline'; img-src {img}; form-action 'none'; base-uri 'none'">
<meta name="referrer" content="no-referrer">
{head}
</head>
<body>{body}</body>
</html>
"""
    return seal_policy(doc, "index.html" if deck is not None else "dmnemonic.html")


def flipdeck(pics):
    deck = read(ROOT / "src/flipdeck.html")
    cut = deck.find("-->")
    if cut < 0:
        die("src/flipdeck.html: no opening comment to cut off")
    deck = squeeze(deck[cut + 3:])                       # the template's own notes stay in the source
    for mark, value in (("/*@@FD_DATA@@*/", js_json(pics)), ("@@FD_SRC@@", html.escape(pics[0]["src"], quote=True)),
                        ("@@FD_ALT@@", html.escape(pics[0]["alt"], quote=True))):
        if "@@" in value:
            die(f"src/flipdeck.html: the value for {mark} holds '@@'")
        deck = fill(deck, mark, value, "src/flipdeck.html")
    if "@@" in deck:
        die("src/flipdeck.html: a marker is left unfilled")
    return deck


def write(path, data, check):
    """Write bytes, by way of a temporary file beside the target. Returns True when the file on disk differed."""
    old = path.read_bytes() if path.is_file() else None
    if old == data:
        return False
    if not check:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(path.name + ".tmp")
        tmp.write_bytes(data)
        os.replace(tmp, path)
    return True


def main():
    ap = argparse.ArgumentParser(prog="build.py", description=__doc__, epilog=HELP, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="build in memory, write nothing, and exit 1 if dmnemonic.html or dist/ on disk differ from the build")
    ap.add_argument("--deltaverse", action="store_true", help="also copy dmnemonic.html into ~/DeltaVerse/pages/ (outside this repository; never done unasked)")
    args = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")          # a path the terminal cannot show must not stop the build

    site_out = os.environ.get("DMNEMONIC_SITE_OUT")
    addressed = [k for k in ("DMNEMONIC_ORIGIN", "DMNEMONIC_SITE", "DMNEMONIC_OG") if k in os.environ]
    if addressed and not site_out:
        die(f"{', '.join(addressed)} set without DMNEMONIC_SITE_OUT. dmnemonic.html and dist/ always carry the default "
            "addresses, so that the file has one hash; the address variables shape the site folder's index.html only.")
    if site_out == "":
        die("DMNEMONIC_SITE_OUT is set but empty")

    fragment, version = build_fragment()
    # The repository's page: always the default addresses, so its hash does not depend on who built it or for where.
    standalone = document(fragment, seo_head(DEFAULT_ORIGIN + "/dmnemonic", DEFAULT_ORIGIN, DEFAULT_ORIGIN + "/gfx/og-dmnemonic.png"))
    outs = {"dmnemonic.html": standalone.encode("utf-8"), "dist/demonic-creator.html": fragment.replace(LOGO_MARK, "").encode("utf-8")}
    # Names in SHA256SUMS are paths from the repository's top, so "sha256sum -c dist/SHA256SUMS" run there checks both.
    outs["dist/SHA256SUMS"] = "".join(f"{hashlib.sha256(b).hexdigest()}  {n}\n" for n, b in outs.items()).encode()
    changed = [n for n, b in outs.items() if write(ROOT / n, b, args.check)]
    for n, b in outs.items():
        print(f"{'same   ' if n not in changed else 'differs' if args.check else 'wrote  '} {n:<26} {len(b):>7} bytes")
    if args.deltaverse and not args.check:
        dv = pathlib.Path.home() / "DeltaVerse/pages"
        if not dv.is_dir():
            die(f"--deltaverse: {dv} is not a folder")
        write(dv / "dmnemonic.html", outs["dmnemonic.html"], False)
        print(f"wrote   {dv / 'dmnemonic.html'}")
    print(f"engine {version}")

    # The page as a small dapp folder (DMNEMONIC_SITE_OUT names the folder): the same document with the flip deck of
    # pictures at its top (src/flipdeck.html, assets/hero/), the pictures beside it as files, and dmnemonic.html itself,
    # unchanged, as the file to save and to check against its hash. One folder serves a website (dmnemonic.pythai.net)
    # and the permaweb alike: every file is under Turbo's free size (107,520 bytes a signed item), so it can be
    # published to Arweave and opened under a name minted at overlord_overlord.ar.io (see ops/README.md).
    # The folder's index.html may load pictures from its own address and nothing else (img-src 'self' data:).
    if site_out and not args.check:
        out = pathlib.Path(site_out); out.mkdir(parents=True, exist_ok=True)
        origin = env_url("DMNEMONIC_ORIGIN", DEFAULT_ORIGIN)
        site, og = env_url("DMNEMONIC_SITE", origin + "/dmnemonic"), env_url("DMNEMONIC_OG", origin + "/gfx/og-dmnemonic.png")
        try:
            hero = json.loads(read(ROOT / "assets/hero/hero.json"))["images"]
            pics = [{"src": h["file"], "alt": h["alt"]} for h in hero]
        except (ValueError, KeyError, TypeError) as e:
            die(f"assets/hero/hero.json: {e!r}")
        if len(pics) < 1 or any(not re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9._-]*", p["src"]) or not isinstance(p["alt"], str) for p in pics):
            die("assets/hero/hero.json: each picture needs a plain file name (no folder) and an alt text")
        index = document(fragment, seo_head(site, origin, og), flipdeck(pics))
        files = {"index.html": index.encode("utf-8"),
                 "dmnemonic.html": outs["dmnemonic.html"]}       # the repository's file, so there is one hash for it
        for p in pics:
            files[p["src"]] = (ROOT / "assets/hero" / p["src"]).read_bytes()
        files["og-dmnemonic.png"] = (ROOT / "assets/og-dmnemonic.png").read_bytes()
        files["share.jpg"] = (ROOT / "assets/hero/share.jpg").read_bytes()
        files["SHA256SUMS.txt"] = "".join(f"{hashlib.sha256(b).hexdigest()}  {n}\n" for n, b in sorted(files.items())).encode()
        for n, b in files.items():
            write(out / n, b, False)
            print(f"  {n:<20} {len(b):>7} bytes" + ("" if len(b) <= FREE else "   OVER the free size"))
        over = [n for n, b in files.items() if len(b) > FREE]
        if over and os.environ.get("DMNEMONIC_PERMAWEB"):
            die(f"over the permaweb's free size ({FREE} bytes): {', '.join(over)}")
        print(f"wrote {out}: {len(files)} files, {sum(map(len, files.values()))} bytes")
    if args.check and changed:
        sys.exit(1)


if __name__ == "__main__":
    main()
