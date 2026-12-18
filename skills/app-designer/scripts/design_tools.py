#!/usr/bin/env python3
"""Run-time helpers for the app-designer skill. Python standard library only.

  list                          Print the getdesign.md catalog: one `<ref> - <look>` line per free file.
                                Needs Node (runs `npx -y getdesign@latest list`).
  get <ref> <app folder>        Download one DESIGN.md into <app folder>/design/source-DESIGN.md and make
                                sure its analyzedBy, source and license lines and the attribution comment
                                are in the front matter.
  font "<Family>" <app folder>  Find the family in Google Fonts (ofl/ or apache/), download its licence
                                and its upright .ttf files into <app folder>/assets/fonts/<dir>/.
  rupee <font.ttf | folder>     Does the font draw the rupee sign (U+20B9)? Reads the font's cmap table.
                                A folder (e.g. assets/fonts/inter) checks every .ttf in it: no file name
                                to type (variable fonts have [ ] in their names, which zsh would expand).

Nothing from getdesign.md is ever stored in the Signal plugin: `get` and `font` refuse a target inside it.
Exit 0 = done, 1 = a check failed, 2 = could not run.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import urllib.error
import urllib.request

SITE = "https://getdesign.md"
LICENSE_LINE = 'license: "getdesign.md License — https://getdesign.md/license"'
COMMENT_START = "# Third-party analysis, not affiliated with"
REF = re.compile(r"^[a-z0-9][a-z0-9.-]{0,60}$")
RUPEE = 0x20B9
UA = {"User-Agent": "signal-app-designer"}
PLUGIN_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))


def fetch(url, timeout=30):
    """GET a URL. Returns (status, content type, body bytes); status 0 on a network error."""
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as res:
            return res.status, res.headers.get("Content-Type", ""), res.read()
    except urllib.error.HTTPError as err:
        return err.code, err.headers.get("Content-Type", "") if err.headers else "", b""
    except (urllib.error.URLError, OSError):
        return 0, "", b""


def inside_plugin(folder):
    """True when `folder` is this plugin, sits inside it, or is any Claude Code plugin root."""
    real = os.path.realpath(folder)
    root = os.path.realpath(PLUGIN_ROOT)
    if real == root or real.startswith(root + os.sep):
        return True
    return os.path.isfile(os.path.join(real, ".claude-plugin", "plugin.json"))


def brand_of(text, ref):
    """The brand a getdesign file analyses, from its `name:` line (e.g. `X Analysis`), else from the ref."""
    m = re.search(r"^name:\s*['\"]?(.+?)['\"]?\s*$", text, re.M)
    name = m.group(1) if m else ""
    name = re.sub(r"[\s-]*(design[\s-]*)?analysis$", "", name, flags=re.I).strip()
    return name or ref.split(".")[0].capitalize()


def ensure_attribution(text, ref):
    """Return (text, added). Adds the licence's attribution lines when the front matter lacks them."""
    if not text.startswith("---\n"):
        raise ValueError("not a DESIGN.md: no front matter")
    end = text.find("\n---", 4)
    front = text[4:end] if end > 0 else ""
    if re.search(r"^analyzedBy:", front, re.M):
        return text, False
    block = "\n".join([
        "analyzedBy: getdesign.md",
        f'source: "{SITE}/design-md/{ref}"',
        LICENSE_LINE,
        f"{COMMENT_START} {brand_of(text, ref)}. Keep the analyzedBy, source and license lines when "
        "copying or sharing this file.",
    ])
    return "---\n" + block + "\n" + text[4:], True


def cmd_list():
    npx = shutil.which("npx")
    if not npx:
        print("Node is not installed, so the catalog cannot be listed here.")
        print(f"Open {SITE} in the browser, pick a free DESIGN.md, and give its name (the last part of its URL).")
        return 2
    run = subprocess.run([npx, "-y", "getdesign@latest", "list"], capture_output=True, text=True, timeout=300)
    lines = [ln for ln in run.stdout.splitlines() if re.match(r"^[a-z0-9][a-z0-9.-]* - ", ln)]
    if run.returncode != 0 or not lines:
        print("getdesign list failed:", (run.stderr or run.stdout).strip()[:400])
        return 2
    print("\n".join(lines))
    print(f"({len(lines)} files)")
    return 0


def cmd_get(ref, app, force=False):
    if not REF.match(ref):
        print(f"bad name '{ref}': use the name from the list, e.g. 'example' or 'example.app'")
        return 2
    if not os.path.isdir(app):
        print(f"no such folder: {app}")
        return 2
    if inside_plugin(app):
        print("refused: the target is inside a plugin. Designs go into the owner's app folder only.")
        return 2
    target = os.path.join(app, "design", "source-DESIGN.md")
    if os.path.exists(target) and not force:
        print(f"{target} already exists. Add --force to replace it.")
        return 2
    status, ctype, body = fetch(f"{SITE}/design-md/{ref}/DESIGN.md")
    if status != 200 or not ctype.startswith("text/markdown"):
        print(f"'{ref}' is not a free DESIGN.md on getdesign.md (HTTP {status}, {ctype or 'no type'}).")
        return 1
    try:
        text, added = ensure_attribution(body.decode("utf-8"), ref)
    except ValueError as err:
        print(f"'{ref}': {err}")
        return 1
    os.makedirs(os.path.dirname(target), exist_ok=True)
    with open(target, "w", encoding="utf-8") as fh:
        fh.write(text)
    print(f"saved {target} ({len(text.splitlines())} lines)")
    print(f"brand analysed: {brand_of(text, ref)} (third-party analysis, not that brand's own system)")
    print("attribution lines:", "added (the download had none)" if added else "kept as downloaded")
    return 0


def font_dir(family):
    return re.sub(r"[^a-z0-9]", "", family.lower())


def cmd_font(family, app):
    if inside_plugin(app):
        print("refused: fonts go into the owner's app folder only.")
        return 2
    d = font_dir(family)
    for lic_folder, lic_file, lic in (("ofl", "OFL.txt", "OFL"), ("apache", "LICENSE.txt", "Apache-2.0"),
                                      ("ufl", "UFL.txt", "UFL")):
        status, _, _ = fetch(f"https://raw.githubusercontent.com/google/fonts/main/{lic_folder}/{d}/{lic_file}")
        if status == 200:
            break
    else:
        print(f"NOT FOUND: '{family}' is not in Google Fonts. Treat it as paid: use the file's free substitute.")
        return 1
    if lic == "UFL":
        print(f"'{family}' uses the Ubuntu Font Licence, not OFL. Pick an OFL family instead.")
        return 1
    status, _, body = fetch(f"https://api.github.com/repos/google/fonts/contents/{lic_folder}/{d}")
    if status != 200:
        print(f"found '{family}' ({lic}) but could not list its files (HTTP {status}). Try again later.")
        return 2
    files = [f for f in json.loads(body) if f.get("name", "").endswith(".ttf") and "Italic" not in f["name"]]
    out = os.path.join(app, "assets", "fonts", d)
    os.makedirs(out, exist_ok=True)
    saved = []
    for f in [{"name": lic_file, "download_url":
               f"https://raw.githubusercontent.com/google/fonts/main/{lic_folder}/{d}/{lic_file}"}] + files[:12]:
        status, _, data = fetch(f["download_url"], timeout=60)
        if status == 200:
            with open(os.path.join(out, f["name"]), "wb") as fh:
                fh.write(data)
            saved.append(f["name"])
    print(f"FOUND '{family}' in Google Fonts, licence {lic}. Saved to {out}:")
    for name in saved:
        print("  " + name)
    if files and all("[" in f["name"] for f in files):
        print("NOTE: only a variable font. Set the weight with fontVariations: [FontVariation('wght', w)].")
    return 0


def has_codepoint(path, cp):
    """True when the font's cmap maps `cp` to a real glyph. Reads cmap formats 4 and 12."""
    with open(path, "rb") as fh:
        data = fh.read()
    (num,) = struct.unpack(">H", data[4:6])
    cmap = None
    for i in range(num):
        tag, _, off, _ = struct.unpack(">4sIII", data[12 + 16 * i:28 + 16 * i])
        if tag == b"cmap":
            cmap = off
    if cmap is None:
        raise ValueError("no cmap table")
    (count,) = struct.unpack(">H", data[cmap + 2:cmap + 4])
    for i in range(count):
        _, _, sub = struct.unpack(">HHI", data[cmap + 4 + 8 * i:cmap + 12 + 8 * i])
        so = cmap + sub
        (fmt,) = struct.unpack(">H", data[so:so + 2])
        if fmt == 4:
            (seg2,) = struct.unpack(">H", data[so + 6:so + 8])
            seg = seg2 // 2
            ends = struct.unpack(f">{seg}H", data[so + 14:so + 14 + seg2])
            starts = struct.unpack(f">{seg}H", data[so + 16 + seg2:so + 16 + 2 * seg2])
            deltas = struct.unpack(f">{seg}h", data[so + 16 + 2 * seg2:so + 16 + 3 * seg2])
            ro = so + 16 + 3 * seg2
            offsets = struct.unpack(f">{seg}H", data[ro:ro + seg2])
            for k in range(seg):
                if starts[k] <= cp <= ends[k]:
                    if offsets[k] == 0:
                        glyph = (cp + deltas[k]) & 0xFFFF
                    else:
                        at = ro + 2 * k + offsets[k] + 2 * (cp - starts[k])
                        (glyph,) = struct.unpack(">H", data[at:at + 2])
                        glyph = (glyph + deltas[k]) & 0xFFFF if glyph else 0
                    if glyph:
                        return True
                    break
        elif fmt == 12:
            (groups,) = struct.unpack(">I", data[so + 12:so + 16])
            for k in range(groups):
                start, end, glyph = struct.unpack(">III", data[so + 16 + 12 * k:so + 28 + 12 * k])
                if start <= cp <= end and glyph + cp - start:
                    return True
    return False


def cmd_rupee(path):
    if os.path.isdir(path):
        files = sorted(f for f in os.listdir(path) if f.lower().endswith((".ttf", ".otf")))
        if not files:
            print(f"no .ttf or .otf file in {path}")
            return 2
        codes = [cmd_rupee(os.path.join(path, f)) for f in files]
        return max(codes)
    try:
        ok = has_codepoint(path, RUPEE)
    except (OSError, ValueError, struct.error) as err:
        print(f"could not read {path}: {err}")
        return 2
    print(f"{os.path.basename(path)}: ₹ (U+20B9) {'YES' if ok else 'NO'}")
    return 0 if ok else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description="app-designer run-time helpers")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list")
    g = sub.add_parser("get")
    g.add_argument("ref")
    g.add_argument("app")
    g.add_argument("--force", action="store_true")
    f = sub.add_parser("font")
    f.add_argument("family")
    f.add_argument("app")
    r = sub.add_parser("rupee")
    r.add_argument("ttf")
    a = ap.parse_args(argv)
    if a.cmd == "list":
        return cmd_list()
    if a.cmd == "get":
        return cmd_get(a.ref, a.app, a.force)
    if a.cmd == "font":
        return cmd_font(a.family, a.app)
    return cmd_rupee(a.ttf)


if __name__ == "__main__":
    sys.exit(main())
