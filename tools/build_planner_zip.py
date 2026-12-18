#!/usr/bin/env python3
"""Build the Planner ZIP for Claude.ai from planner/signal-planner/.

Claude.ai wants the skill folder itself at the top of the ZIP (signal-planner/SKILL.md), never a
bare SKILL.md at the root. The folder name must equal the `name` in SKILL.md (lowercase letters,
numbers and hyphens, up to 64 characters). The description must be 1-200 characters: the docs
allow 1024, the help article 200, and we follow the stricter one.
Sources: https://claude.com/docs/skills/how-to and
https://support.claude.com/en/articles/12512198-how-to-create-custom-skills

The ZIP is byte-for-byte repeatable (fixed dates, sorted entries), so --check can prove the
committed ZIP matches the source folder.

Usage:
  python3 tools/build_planner_zip.py            write planner/signal-planner.zip
  python3 tools/build_planner_zip.py --check    exit 1 if the committed ZIP is missing or stale
Exit 0 = OK, 1 = stale ZIP, 2 = the skill folder breaks a rule.
"""
from __future__ import annotations

import argparse
import io
import os
import re
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = "signal-planner"
FIXED_DATE = (2026, 1, 1, 0, 0, 0)
DESCRIPTION_MAX = 200
JUNK = {".DS_Store", "__pycache__"}


def problems(skill_dir):
    """Rules Claude.ai applies to an uploaded skill. Returns a list of plain-English problems."""
    name = os.path.basename(os.path.normpath(skill_dir))
    path = os.path.join(skill_dir, "SKILL.md")
    if not os.path.isfile(path):
        return [f"{name}/SKILL.md is missing"]
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if not m:
        return ["SKILL.md has no frontmatter between --- lines"]
    fields = {}
    for line in m.group(1).splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            fields[key.strip()] = value.strip().strip('"').strip("'")
    found = []
    if fields.get("name") != name:
        found.append(f"name in SKILL.md ({fields.get('name')!r}) is not the folder name ({name!r})")
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name) or len(name) > 64:
        found.append(f"folder name {name!r} must be lowercase letters, numbers and hyphens, 64 max")
    desc = fields.get("description", "")
    if not 1 <= len(desc) <= DESCRIPTION_MAX:
        found.append(f"description is {len(desc)} characters (must be 1-{DESCRIPTION_MAX})")
    return found


def build_bytes(skill_dir):
    """The ZIP as bytes: every file under the skill folder, prefixed with the folder name."""
    name = os.path.basename(os.path.normpath(skill_dir))
    entries = []
    for base, dirs, files in os.walk(skill_dir):
        dirs[:] = sorted(d for d in dirs if d not in JUNK)
        for f in files:
            if f not in JUNK:
                full = os.path.join(base, f)
                entries.append((name + "/" + os.path.relpath(full, skill_dir).replace(os.sep, "/"), full))
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for arc, full in sorted(entries):
            info = zipfile.ZipInfo(arc, FIXED_DATE)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            with open(full, "rb") as fh:
                zf.writestr(info, fh.read())
    return buf.getvalue()


def main(argv=None):
    ap = argparse.ArgumentParser(description="Build the Signal Planner ZIP for Claude.ai")
    ap.add_argument("--root", default=ROOT)
    ap.add_argument("--check", action="store_true", help="only check that the committed ZIP is current")
    args = ap.parse_args(argv)
    skill_dir = os.path.join(args.root, "planner", SKILL)
    zip_path = os.path.join(args.root, "planner", SKILL + ".zip")
    found = problems(skill_dir)
    if found:
        for p in found:
            print(f"Planner ZIP: {p}")
        return 2
    data = build_bytes(skill_dir)
    if args.check:
        current = open(zip_path, "rb").read() if os.path.isfile(zip_path) else None
        if current != data:
            print("Planner ZIP: planner/signal-planner.zip is missing or out of date. "
                  "Run: python3 tools/build_planner_zip.py")
            return 1
        print("Planner ZIP: up to date")
        return 0
    with open(zip_path, "wb") as fh:
        fh.write(data)
    print(f"Planner ZIP: wrote planner/{SKILL}.zip ({len(data)} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
