#!/usr/bin/env python3
"""Scan Signal's files for private data before anything is committed or pushed.

Two kinds of checks:
1. Private terms (names of the owner's private apps, repos and clients), stored only as SHA-256
   hashes, so this repo never holds them in plain text. Every 1-, 2- and 3-word sequence in a
   file is hashed and compared (idea taken from an earlier privacy scan of the owner's).
2. Patterns: home-folder paths, email addresses, phone numbers, API keys, private keys and
   database URLs with passwords.

The owner's public name and handle are allowed only in the public owner files (README,
CHANGELOG, plugin and marketplace manifests). LICENSE is skipped: the copyright holder's name belongs there.
Findings are printed as file + line + rule, never the matched text.

Usage: python3 tools/privacy_scan.py [--root DIR]     Exit 0 = clean, 1 = something found.
"""
from __future__ import annotations

import argparse
import hashlib
import os
import re
import subprocess
import sys

DENY = {
    "a2b2aefc32999dbc", "aaf50ab9a2af9be5", "8dcc06f7fd3280a0", "5a67070a88e826b8", "e2f73efd14e3a231",
    "3e00c88afd1e49a7", "bd7a4abe0be37c88", "d68b0d66303b2238", "6c117caef5cedfe1", "f05665fef79c3cd3",
    "8d7426730a131f8f", "c75afa86f18a4f6f", "a8e5224ecd002e43", "ef7582cd472ebf12", "88a3c79dcc9d0bfb",
    "9cd3fb25b0959c37", "8e5b55db9afdc4c1", "46505d0da06dc4ef", "8e62be434ac06469", "bcc4bd3251f87dfc",
    "939f2169e684b4b5", "d7f6314a4cc5224b", "d77c2bc898e3fb79",
    # public identity (allowed only in OWNER_FILES)
    "b72db39b6e5ec0f8", "1f60dde634ad3452", "9c832df5392ed47f",
}
PUBLIC_IDENTITY = {"b72db39b6e5ec0f8", "1f60dde634ad3452", "9c832df5392ed47f"}
OWNER_FILES = {"README.md", "CHANGELOG.md", ".claude-plugin/plugin.json", ".claude-plugin/marketplace.json"}
SKIP_FILES = {"LICENSE", "tools/privacy_scan.py"}
ALLOWED_EMAIL_DOMAINS = {"example.com", "example.org", "example.net", "test.com", "anthropic.com"}

PATTERNS = [
    # /Users/Shared is macOS's public shared folder, not a person's home: allowed (setup test copy).
    ("home folder path", re.compile(r"/Users/(?!Shared/)[A-Za-z0-9._-]+/|/home/[A-Za-z0-9._-]+/|[A-Za-z]:\\Users\\|~/Documents/")),
    ("phone number", re.compile(r"(?<![\w.])\+\d{1,3}[ -]?\d{2,5}[ -]?\d{3,5}[ -]?\d{3,5}(?![\w.])"
                                r"|(?<![\w.])[6-9]\d{9}(?![\w.])")),
    ("API key or token", re.compile(r"sk-(ant-)?[A-Za-z0-9_-]{20,}|gh[pousr]_[A-Za-z0-9]{30,}|AKIA[0-9A-Z]{16}"
                                    r"|AIza[0-9A-Za-z_-]{35}|xox[abprs]-[A-Za-z0-9-]{10,}")),
    ("private key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("database URL with password", re.compile(r"(postgres(ql)?|mysql|mongodb(\+srv)?)://[^:/\s]+:[^@\s]+@")),
    ("secret assignment", re.compile(r"(?i)(api[_-]?key|secret|token|passw(or)?d)[\"']?\s*[:=]\s*[\"']"
                                     r"[A-Za-z0-9_\-./+=]{16,}[\"']")),
]
EMAIL = re.compile(r"(?<![\w\\.%+-])[A-Za-z0-9._%+-]+@([A-Za-z0-9-]+\.)+[A-Za-z]{2,}")


def h(s):
    return hashlib.sha256(s.encode()).hexdigest()[:16]


def term_hits(text, allow=frozenset()):
    """Return line numbers holding a denied 1-3 word sequence."""
    lines = []
    for no, line in enumerate(text.splitlines(), 1):
        words = re.findall(r"[a-z0-9]+", line.lower())
        for n in (1, 2, 3):
            if any(h(" ".join(words[i:i + n])) in DENY - allow for i in range(len(words) - n + 1)):
                lines.append(no)
                break
    return lines


def pattern_hits(text):
    found = []
    for no, line in enumerate(text.splitlines(), 1):
        for label, rx in PATTERNS:
            if rx.search(line):
                found.append((no, label))
        for m in EMAIL.finditer(line):
            domain = m.group(0).split("@", 1)[1].lower()
            if not any(domain == d or domain.endswith("." + d) for d in ALLOWED_EMAIL_DOMAINS):
                found.append((no, "email address"))
    return found


def candidate_files(root):
    """Files git would publish: tracked + untracked-but-not-ignored. Ignored files never leave the machine."""
    out = subprocess.run(["git", "-C", root, "ls-files", "-co", "--exclude-standard"],
                         capture_output=True, text=True)
    if out.returncode == 0:
        return sorted(set(p for p in out.stdout.splitlines() if os.path.isfile(os.path.join(root, p))))
    files = []
    for base, dirs, names in os.walk(root):
        dirs[:] = [d for d in dirs if d not in (".git", "__pycache__", ".venv")]
        files += [os.path.relpath(os.path.join(base, n), root) for n in names]
    return sorted(files)


def scan(root):
    findings = []
    for rel in candidate_files(root):
        rel = rel.replace(os.sep, "/")
        if rel in SKIP_FILES:
            continue
        with open(os.path.join(root, rel), "rb") as fh:
            raw = fh.read()
        if b"\0" in raw[:4096]:
            continue  # binary
        text = raw.decode("utf-8", errors="ignore")
        allow = PUBLIC_IDENTITY if rel in OWNER_FILES else frozenset()
        findings += [(rel, no, "private term") for no in term_hits(text, allow)]
        findings += [(rel, no, label) for no, label in pattern_hits(text)]
    return findings


def main(argv=None):
    ap = argparse.ArgumentParser(description="Signal privacy scan")
    ap.add_argument("--root", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    args = ap.parse_args(argv)
    findings = scan(args.root)
    if findings:
        print(f"Privacy scan: FOUND {len(findings)} problem(s) (matched text is not shown):")
        for rel, no, label in findings:
            print(f"  {rel}:{no}: {label}")
        return 1
    print(f"Privacy scan: clean ({len(candidate_files(args.root))} files)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
