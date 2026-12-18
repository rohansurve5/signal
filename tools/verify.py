#!/usr/bin/env python3
"""The one full check for this repo: validator (incl. privacy scan), all tests, and the quality bar on our own diff.

Run it as ./verify. The pre-push hook runs the same thing. Exit 0 only if every part passes.
"""
from __future__ import annotations

import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Files that define the quality-bar patterns as data; checking them would only find the patterns themselves.
PATTERN_FILES = ["skills/signal-core/scripts/check_diff.py", "tests/test_check_diff.py"]


def step(title, cmd):
    print(f"\n== {title}")
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    out = (r.stdout + r.stderr).rstrip()
    return r.returncode, out


def main():
    results = []

    code, out = step("Validator", [sys.executable, "tools/validate.py"])
    print(out)
    m = re.search(r"Validator: (\d+)/(\d+) checks passed", out)
    results.append(("validator", code == 0, f"{m.group(1)}/{m.group(2)} checks" if m else "no summary"))

    code, out = step("Tests", [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py"])
    ran = re.search(r"Ran (\d+) tests?", out)
    tail = out.splitlines()[-1] if out else ""
    print("\n".join(l for l in out.splitlines() if not re.fullmatch(r"[.sxEF]+", l)) or out)
    results.append(("tests", code == 0, f"{ran.group(1) if ran else '?'} run, {tail}"))

    excludes = [a for f in PATTERN_FILES for a in ("--exclude", f)]
    code, out = step("Quality bar (this repo's own diff)",
                     [sys.executable, "skills/signal-core/scripts/check_diff.py", "--base", "auto", *excludes])
    print(out)
    first = out.splitlines()[0] if out else ""
    results.append(("quality bar", code == 0, first.split(": ", 1)[-1]))

    ok = all(passed for _, passed, _ in results)
    print("\n== Summary")
    for name, passed, detail in results:
        print(f"  {'PASS' if passed else 'FAIL'}  {name}: {detail}")
    print("verify: PASSED" if ok else "verify: FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
