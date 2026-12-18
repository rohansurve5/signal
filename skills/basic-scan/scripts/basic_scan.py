#!/usr/bin/env python3
"""Signal basic scan: the free check for an app project. Read-only: it never changes the project.

Four checks, each PASS, FAIL or SKIP (with the reason):
  1. flutter analyze      (Flutter projects; SKIP if not Flutter or Flutter is not installed)
  2. flutter test         (Flutter projects; FAIL if there is no test/ folder)
  3. quality bar          (signal-core's check_diff.py since the upstream branch; SKIP if not a git repo)
  4. secrets and privacy  (keys, tokens, private keys, passwords in URLs, key files that must never be committed)
Findings name the file, line and rule, never the matched text.

Usage: python3 basic_scan.py [project root] [--json]     Exit 0 = no FAIL, 1 = at least one FAIL.
Python standard library only.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
CHECK_DIFF = os.path.join(PLUGIN_ROOT, "skills", "signal-core", "scripts", "check_diff.py")

SKIP_DIRS = {".git", "build", ".dart_tool", "node_modules", ".gradle", ".idea", "Pods", ".venv", "__pycache__"}
# Firebase config files hold a public client key by design: not a secret.
PUBLIC_KEY_FILES = {"google-services.json", "GoogleService-Info.plist", "firebase_options.dart"}
PATTERNS = [
    ("API key or token", re.compile(r"sk-(ant-)?[A-Za-z0-9_-]{20,}|gh[pousr]_[A-Za-z0-9]{30,}|AKIA[0-9A-Z]{16}"
                                    r"|AIza[0-9A-Za-z_-]{35}|xox[abprs]-[A-Za-z0-9-]{10,}")),
    ("private key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("database URL with password", re.compile(r"(postgres(ql)?|mysql|mongodb(\+srv)?)://[^:/\s]+:[^@\s]+@")),
    ("secret assignment", re.compile(r"(?i)(api[_-]?key|secret|token|passw(or)?d)[\"']?\s*[:=]\s*[\"']"
                                     r"[A-Za-z0-9_\-./+=]{16,}[\"']")),
]
RISKY_FILE = re.compile(r"(^|/)(\.env(\.[A-Za-z0-9_-]+)?|key\.properties|[^/]+\.(jks|keystore|p12|pem))$")
SAFE_FILE = re.compile(r"(^|/)\.env\.(example|sample|template)$")


def run(cmd, cwd, timeout=900):
    try:
        p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
        return p.returncode, (p.stdout or "") + (p.stderr or "")
    except (OSError, subprocess.TimeoutExpired) as exc:
        return 1, str(exc)


def is_git(root):
    return run(["git", "rev-parse", "--is-inside-work-tree"], root, 30)[0] == 0


def project_files(root):
    if is_git(root):
        code, out = run(["git", "ls-files", "--cached", "--others", "--exclude-standard"], root, 60)
        if code == 0:
            return sorted(f for f in out.splitlines() if f and not (set(f.split("/")) & SKIP_DIRS))
    found = []
    for base, dirs, names in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for n in names:
            found.append(os.path.relpath(os.path.join(base, n), root).replace(os.sep, "/"))
    return sorted(found)


def secret_findings(root, files):
    """(file, line, rule) for every hit. Line 0 = the file itself should not be in the project."""
    out = []
    for rel in files:
        if RISKY_FILE.search(rel) and not SAFE_FILE.search(rel):
            out.append((rel, 0, "key or secrets file in the project"))
            continue
        if os.path.basename(rel) in PUBLIC_KEY_FILES:
            continue
        try:
            with open(os.path.join(root, rel), encoding="utf-8") as fh:
                text = fh.read()
        except (UnicodeDecodeError, OSError):
            continue
        for no, line in enumerate(text.splitlines(), 1):
            for label, rx in PATTERNS:
                if rx.search(line):
                    out.append((rel, no, label))
    return out


def check(name, status, detail):
    return {"check": name, "status": status, "detail": detail}


def last_lines(text, n=12):
    return "\n".join(text.strip().splitlines()[-n:])


def flutter_checks(root, flutter):
    if not os.path.exists(os.path.join(root, "pubspec.yaml")):
        reason = "not a Flutter project (no pubspec.yaml)"
        return [check("flutter analyze", "SKIP", reason), check("flutter test", "SKIP", reason)]
    if not flutter:
        reason = "Flutter is not installed. Run /signal:setup first"
        return [check("flutter analyze", "SKIP", reason), check("flutter test", "SKIP", reason)]
    code, out = run([flutter, "analyze"], root)
    results = [check("flutter analyze", "PASS" if code == 0 else "FAIL", last_lines(out, 3 if code == 0 else 12))]
    if not os.path.isdir(os.path.join(root, "test")):
        results.append(check("flutter test", "FAIL", "no test/ folder: the app has no tests"))
    else:
        code, out = run([flutter, "test"], root)
        results.append(check("flutter test", "PASS" if code == 0 else "FAIL", last_lines(out, 3 if code == 0 else 12)))
    return results


def quality_check(root):
    if not is_git(root):
        return check("quality bar", "SKIP", "not a git repository")
    code, out = run([sys.executable, CHECK_DIFF, "--base", "auto"], root, 120)
    return check("quality bar", "PASS" if code == 0 else "FAIL", last_lines(out, 3 if code == 0 else 12))


def privacy_check(root):
    hits = secret_findings(root, project_files(root))
    if not hits:
        return check("secrets and privacy", "PASS", "no keys, tokens or key files found")
    lines = [f"{f}:{n}: {rule}" if n else f"{f}: {rule}" for f, n, rule in hits[:30]]
    more = f"\n... and {len(hits) - 30} more" if len(hits) > 30 else ""
    return check("secrets and privacy", "FAIL", "\n".join(lines) + more)


def scan(root, flutter=None):
    root = os.path.abspath(root)
    results = flutter_checks(root, flutter) + [quality_check(root), privacy_check(root)]
    verdict = "FAILED" if any(r["status"] == "FAIL" for r in results) else "PASSED"
    return {"root": root, "verdict": verdict, "checks": results}


def main(argv=None):
    ap = argparse.ArgumentParser(description="Signal basic scan (read-only)")
    ap.add_argument("root", nargs="?", default=".")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    r = scan(a.root, shutil.which("flutter"))
    if a.json:
        print(json.dumps(r, indent=2, ensure_ascii=False))
    else:
        print(f"Signal basic scan: {r['root']}")
        for c in r["checks"]:
            print(f"  {c['status']:<4}  {c['check']}")
            for line in c["detail"].splitlines():
                print(f"        {line}")
        print(f"basic scan: {r['verdict']}")
    return 0 if r["verdict"] == "PASSED" else 1


if __name__ == "__main__":
    sys.exit(main())
