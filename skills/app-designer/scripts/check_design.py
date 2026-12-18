#!/usr/bin/env python3
"""Check the Flutter DESIGN.md and screens.md written by the app-designer skill.

Reads <app folder>/design/DESIGN.md and <app folder>/design/screens.md.

Checks:
  front        front matter exists and says `platform: flutter`
  attribution  a design taken from getdesign.md keeps its analyzedBy, source and license lines and the
               "Third-party analysis, not affiliated with ..." comment
  brand        the analysed brand's name appears nowhere except those attribution lines
  colors       every theme in `themes` has all colorScheme roles as #RRGGBB, and text on each colour
               reaches 4.5:1 (WCAG 2.x)
  type         the textTheme styles exist as `size/weight/height`; body text is 14 sp or more
  font         a family, an OFL or Apache-2.0 licence, and `rupee: yes`
  layout       spacing and radius are numbers; touch.min is 48 or more
  screens      (with --plan) one screens.md row per [MVP] screen, each naming empty, loading and error
  place        the app folder is not a plugin (nothing from getdesign.md is stored in a plugin)
Usage:
  python3 check_design.py <app folder> [--plan <plan.md>]     Exit 0 = PASSED.
"""
from __future__ import annotations

import argparse
import os
import re
import sys

ROLES = ["primary", "onPrimary", "secondary", "onSecondary", "surface", "onSurface", "onSurfaceVariant",
         "outline", "outlineVariant", "error", "onError"]
PAIRS = [("onPrimary", "primary"), ("onSecondary", "secondary"), ("onSurface", "surface"),
         ("onSurfaceVariant", "surface"), ("onError", "error")]
STYLES = ["displaySmall", "headlineMedium", "titleLarge", "titleMedium", "bodyLarge", "bodyMedium", "labelLarge"]
LICENSE_LINE = "getdesign.md License — https://getdesign.md/license"
COMMENT = re.compile(r"^#\s*Third-party analysis, not affiliated with ([^.]+)\.", re.M)
HEX = re.compile(r"^#[0-9A-Fa-f]{6}$")
STYLE = re.compile(r"^(\d+(?:\.\d+)?)/(\d00)/(\d+(?:\.\d+)?)$")
MVP_LINE = re.compile(r"^\s*[-*]\s+\[MVP\]\s+`([a-z0-9]+(?:-[a-z0-9]+)+)`")


def scalar(v):
    v = v.strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
        return v[1:-1]
    if v.startswith("[") and v.endswith("]"):
        return [scalar(x) for x in v[1:-1].split(",") if x.strip()]
    if v.startswith("{") and v.endswith("}"):
        return {k.strip(): scalar(x) for k, x in (p.split(":", 1) for p in v[1:-1].split(",") if ":" in p)}
    return v


def strip_comment(line):
    """Drop a trailing ` # comment` that is not inside quotes."""
    quote = None
    for i, ch in enumerate(line):
        if ch in "\"'":
            quote = None if quote == ch else (quote or ch)
        elif ch == "#" and quote is None and (i == 0 or line[i - 1] == " "):
            return line[:i].rstrip()
    return line


def parse_front(text):
    """A small YAML subset: nested maps by indent, scalars, [lists] and {maps}. Returns (dict, body)."""
    if not text.startswith("---\n"):
        return None, text
    end = text.find("\n---", 4)
    if end < 0:
        return None, text
    root, stack = {}, [(-1, None)]
    stack[0] = (-1, root)
    for raw in text[4:end].splitlines():
        line = strip_comment(raw)
        if not line.strip() or ":" not in line:
            continue
        indent = len(line) - len(line.lstrip())
        key, _, val = line.strip().partition(":")
        while stack[-1][0] >= indent:
            stack.pop()
        parent = stack[-1][1]
        if val.strip():
            parent[key] = scalar(val)
        else:
            parent[key] = {}
            stack.append((indent, parent[key]))
    return root, text[end + 4:]


def luminance(hex_):
    out = []
    for i in (1, 3, 5):
        c = int(hex_[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * out[0] + 0.7152 * out[1] + 0.0722 * out[2]


def contrast(a, b):
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def is_int(v):
    return isinstance(v, str) and v.isdigit()


def check(design, screens=None, plan=None, app=None):
    problems = []
    front, body = parse_front(design)
    if front is None:
        return ["front: no front matter (--- ... ---) at the top of DESIGN.md"]
    if front.get("platform") != "flutter":
        problems.append("front: `platform: flutter` is missing")

    from_getdesign = "getdesign.md" in str(front.get("source", "")) or "analyzedBy" in front
    brand = None
    m = COMMENT.search(design.split("\n---", 1)[0])
    if from_getdesign:
        if front.get("analyzedBy") != "getdesign.md":
            problems.append("attribution: `analyzedBy: getdesign.md` is missing")
        if not str(front.get("source", "")).startswith("https://getdesign.md/design-md/"):
            problems.append("attribution: `source:` must be the file's getdesign.md page")
        if front.get("license") != LICENSE_LINE:
            problems.append("attribution: `license:` line is missing or changed")
        if not m:
            problems.append("attribution: the 'Third-party analysis, not affiliated with ...' comment is missing")
    if m:
        brand = m.group(1).strip()
        word = re.compile(r"\b" + re.escape(brand) + r"\b", re.I)
        kept = [ln for ln in design.splitlines()
                if not (ln.startswith("source:") or ln.startswith("analyzedBy:") or COMMENT.match(ln))]
        if any(word.search(ln) for ln in kept):
            problems.append(f"brand: '{brand}' appears outside the attribution lines; call it 'the source file'")
        if screens and word.search(screens):
            problems.append(f"brand: '{brand}' appears in screens.md")

    themes = front.get("themes") if isinstance(front.get("themes"), list) else []
    if not themes:
        problems.append("colors: `themes: [light]` or `themes: [light, dark]` is missing")
    scheme = front.get("colorScheme") if isinstance(front.get("colorScheme"), dict) else {}
    for theme in themes:
        roles = scheme.get(theme) if isinstance(scheme.get(theme), dict) else {}
        missing = [r for r in ROLES if not HEX.match(str(roles.get(r, "")))]
        if missing:
            problems.append(f"colors: {theme} needs #RRGGBB for {', '.join(missing)}")
            continue
        for fg, bg in PAIRS:
            ratio = contrast(roles[fg], roles[bg])
            if ratio < 4.5:
                problems.append(f"colors: {theme} {fg} on {bg} is {ratio:.2f}:1 (needs 4.5:1)")

    tt = front.get("textTheme") if isinstance(front.get("textTheme"), dict) else {}
    for s in STYLES:
        mm = STYLE.match(str(tt.get(s, "")))
        if not mm:
            problems.append(f"type: textTheme.{s} must be size/weight/height, e.g. 16/400/1.5")
        elif s.startswith("body") and float(mm.group(1)) < 14:
            problems.append(f"type: {s} is {mm.group(1)} sp (body text needs 14 sp or more)")

    font = front.get("font") if isinstance(front.get("font"), dict) else {}
    if not font.get("family"):
        problems.append("font: `family` is missing")
    if font.get("licence") not in ("OFL", "Apache-2.0"):
        problems.append("font: licence must be OFL or Apache-2.0 (a paid font: use the file's free substitute)")
    if font.get("rupee") != "yes":
        problems.append("font: `rupee: yes` is missing (prove the font draws ₹ with design_tools.py rupee)")

    spacing = front.get("spacing")
    if not isinstance(spacing, list) or not spacing or not all(is_int(x) for x in spacing):
        problems.append("layout: spacing must be a list of numbers, e.g. [4, 8, 12, 16, 24, 32]")
    radius = front.get("radius")
    if not isinstance(radius, dict) or not radius or not all(is_int(v) for v in radius.values()):
        problems.append("layout: radius must be a map of numbers, e.g. {sm: 6, md: 12, lg: 16}")
    touch = front.get("touch") if isinstance(front.get("touch"), dict) else {}
    if not is_int(touch.get("min")) or int(touch["min"]) < 48:
        problems.append("layout: touch.min must be 48 or more (dp)")

    if plan is not None:
        mvp = [mm.group(1) for mm in map(MVP_LINE.match, plan.splitlines()) if mm]
        rows = {}
        for ln in (screens or "").splitlines():
            cells = [c.strip() for c in ln.strip().strip("|").split("|")]
            sm = re.match(r"^`([a-z0-9-]+)`$", cells[0]) if ln.startswith("|") else None
            if sm:
                rows[sm.group(1)] = " ".join(cells).lower()
        if not mvp:
            problems.append("screens: the plan marks no [MVP] screens")
        for slug in mvp:
            if slug not in rows:
                problems.append(f"screens: no row for MVP screen `{slug}`")
            elif not all(w in rows[slug] for w in ("empty", "loading", "error")):
                problems.append(f"screens: `{slug}` must name its empty, loading and error states")
        extra = sorted(set(rows) - set(mvp))
        if extra:
            problems.append(f"screens: rows for screens that are not [MVP]: {extra}")

    if app is not None and os.path.isfile(os.path.join(app, ".claude-plugin", "plugin.json")):
        problems.append("place: this folder is a plugin; designs live only in the owner's app folder")
    return problems


def main(argv=None):
    ap = argparse.ArgumentParser(description="Check an app-designer DESIGN.md and screens.md")
    ap.add_argument("app")
    ap.add_argument("--plan")
    args = ap.parse_args(argv)
    path = os.path.join(args.app, "design", "DESIGN.md")
    if not os.path.isfile(path):
        print(f"check_design: FAILED (no {path})")
        return 1
    with open(path, encoding="utf-8") as fh:
        design = fh.read()
    spath = os.path.join(args.app, "design", "screens.md")
    screens = open(spath, encoding="utf-8").read() if os.path.isfile(spath) else None
    plan = open(args.plan, encoding="utf-8").read() if args.plan else None
    problems = check(design, screens, plan, args.app)
    for p in problems:
        print(f"  FAIL {p}")
    print("check_design: PASSED" if not problems else f"check_design: FAILED ({len(problems)} problem(s))")
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
