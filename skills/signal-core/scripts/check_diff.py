#!/usr/bin/env python3
"""Check a git diff against Signal's quality bar before anything is reported as done.

Finds, in ADDED lines unless noted:
  violations (exit 1)
    - lint/type suppressions with no written reason (ts-ignore, eslint-disable, `as any`, noqa, ...)
    - skipped or focused tests (.skip, xit, .only, skip:, @Ignore, pytest.mark.skip, ...)
    - test files deleted, or a test file losing more assertion lines than it gains
    - a coverage/quality threshold changed to a lower number
    - lint config rules switched off with no written reason
  warnings (listed, exit 0)
    - stub markers (TODO, FIXME, UnimplementedError, NotImplementedError, "not implemented")
A suppression or skip is allowed when the same added line, or the added line just above it,
contains "reason:" (or, for eslint, a "-- explanation"). Allowed items are still listed so the
owner sees every one of them.

Usage:
  python3 check_diff.py                 # uncommitted changes vs HEAD
  python3 check_diff.py --base main     # everything since main, including uncommitted work
  python3 check_diff.py --base auto     # since the upstream branch, or the whole history if none
  python3 check_diff.py --diff-file x.diff
  python3 check_diff.py --exclude 'tools/*.py'   (repeatable; for files that define these patterns)
Python standard library only.
"""
from __future__ import annotations

import argparse
import fnmatch
import re
import subprocess
import sys

EMPTY_TREE = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"
CODE_EXT = (".dart", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".py", ".kt", ".kts", ".java",
            ".swift", ".go", ".rb", ".php", ".cs", ".rs", ".vue", ".svelte")
TS_EXT = (".ts", ".tsx")
TEST_PATH = re.compile(
    r"(^|/)(test|tests|__tests__|integration_test|e2e|spec|androidTest|testing)/"
    r"|_test\.(dart|py|go)$|\.(test|spec)\.[jt]sx?$|(^|/)test_[^/]+\.py$|Tests?\.(kt|java|swift)$")
LINT_CONFIG = re.compile(r"(^|/)(analysis_options\.yaml|\.eslintrc[^/]*|eslint\.config\.[a-z]+|ruff\.toml|"
                         r"\.ruff\.toml|detekt\.yml|lint\.xml|\.swiftlint\.yml|biome\.jsonc?)$")

SUPPRESSIONS = [
    ("ts-ignore", re.compile(r"@ts-(ignore|nocheck|expect-error)")),
    ("eslint-disable", re.compile(r"eslint-disable")),
    ("noqa / type: ignore", re.compile(r"#\s*(noqa|type:\s*ignore|pyright:\s*ignore|pylint:\s*disable)")),
    ("dart ignore", re.compile(r"//\s*ignore(_for_file)?\s*:")),
    ("kotlin/java suppress", re.compile(r"@Suppress(Lint|Warnings)?\s*\(")),
    ("coverage ignore", re.compile(r"pragma:\s*no cover|istanbul ignore|c8 ignore|coverage:ignore")),
    ("swiftlint/nolint", re.compile(r"swiftlint:disable|//\s*nolint")),
]
TS_ANY = ("TypeScript any", re.compile(r"\bas\s+any\b|:\s*any\b|<any>|any\[\]"))
SKIPS = re.compile(
    r"\.(skip|only)\s*\(|\b(xit|xdescribe|xtest)\s*\(|\bskip\s*:\s*(true|['\"])|@(Skip|Ignore|Disabled)\b"
    r"|pytest\.mark\.(skip|xfail)|unittest\.skip|@skip\b|\btest\.todo\s*\(")
ASSERTION = re.compile(r"\bexpect(Later)?\s*\(|\bassert\w*\b|\bverify\s*\(|assertThat|XCTAssert|\.should\b")
THRESHOLD_KEY = re.compile(r"(threshold|fail[_-]under|min[_-]?coverage|coverage)", re.I)
LINT_OFF = re.compile(r":\s*(false|ignore|off|info)\b|[\"']off[\"']|\b0\s*[,\]]|severity\s*:\s*(info|ignore)", re.I)
STUBS = re.compile(r"\b(TODO|FIXME|XXX|HACK)\b|UnimplementedError|NotImplementedError|(?i:not implemented)")
REASON = re.compile(r"reason\s*:", re.I)
ESLINT_REASON = re.compile(r"eslint-disable[^\n]*\s--\s+\S")


def parse(diff_text):
    """Yield file records: {path, deleted, added:[(lineno,text)], removed:[text], hunks:[[(sign,text)]]}."""
    files, cur = [], None
    for line in diff_text.splitlines():
        if line.startswith("diff --git "):
            cur = {"path": None, "deleted": False, "added": [], "removed": [], "hunks": []}
            files.append(cur)
            m = re.match(r"diff --git a/(.+?) b/(.+)$", line)
            if m:
                cur["path"] = m.group(2)
        elif cur is None:
            continue
        elif line.startswith("deleted file mode"):
            cur["deleted"] = True
        elif line.startswith("--- "):
            if line[4:].startswith("a/") and cur["deleted"]:
                cur["path"] = line[6:]
        elif line.startswith("+++ "):
            if line[4:].startswith("b/"):
                cur["path"] = line[6:]
        elif line.startswith("@@"):
            m = re.search(r"\+(\d+)", line)
            cur["next"] = int(m.group(1)) if m else 0
            cur["hunks"].append([])
        elif line.startswith("+"):
            cur["added"].append((cur.get("next", 0), line[1:]))
            cur["next"] = cur.get("next", 0) + 1
            if cur["hunks"]:
                cur["hunks"][-1].append(("+", line[1:]))
        elif line.startswith("-"):
            cur["removed"].append(line[1:])
            if cur["hunks"]:
                cur["hunks"][-1].append(("-", line[1:]))
        elif line.startswith(" "):
            cur["next"] = cur.get("next", 0) + 1
    return files


def has_reason(added, i):
    text = added[i][1]
    if REASON.search(text) or ESLINT_REASON.search(text):
        return True
    return i > 0 and added[i - 1][0] == added[i][0] - 1 and bool(REASON.search(added[i - 1][1]))


def first_number(text):
    m = re.search(r"(\d+(?:\.\d+)?)", text)
    return float(m.group(1)) if m else None


def key_of(text):
    return re.split(r"[:=]", text.strip(), maxsplit=1)[0].strip().strip("\"'").lower()


def check(diff_text, excludes=()):
    report = {"violations": [], "allowed": [], "warnings": []}

    def add(kind, path, lineno, what, text):
        report[kind].append({"file": path, "line": lineno, "what": what, "text": text.strip()[:120]})

    for f in parse(diff_text):
        path = f["path"] or "?"
        if any(fnmatch.fnmatch(path, g) for g in excludes):
            continue
        is_code = path.endswith(CODE_EXT)
        is_test = bool(TEST_PATH.search(path))
        if f["deleted"]:
            if is_test and is_code:
                add("violations", path, 0, "test file deleted", "")
            continue
        added = f["added"]
        for i, (lineno, text) in enumerate(added):
            if is_code:
                rules = list(SUPPRESSIONS) + ([TS_ANY] if path.endswith(TS_EXT) else [])
                for label, rx in rules:
                    if rx.search(text):
                        add("allowed" if has_reason(added, i) else "violations", path, lineno,
                            f"{label} added" + ("" if has_reason(added, i) else " with no written reason"), text)
                        break
                if SKIPS.search(text):
                    add("allowed" if has_reason(added, i) else "violations", path, lineno,
                        "test skipped or focused" + ("" if has_reason(added, i) else " with no written reason"), text)
                if STUBS.search(text):
                    add("warnings", path, lineno, "stub marker: finish it or report it as not done", text)
            if LINT_CONFIG.search(path) and LINT_OFF.search(text) and not text.strip().startswith("#"):
                add("allowed" if has_reason(added, i) else "violations", path, lineno,
                    "lint rule switched off" + ("" if has_reason(added, i) else " with no written reason"), text)
        if is_test and is_code:
            gone = sum(1 for t in f["removed"] if ASSERTION.search(t))
            new = sum(1 for _, t in added if ASSERTION.search(t))
            if gone > new:
                add("violations", path, 0, f"assertions removed ({gone} removed, {new} added)", "")
        for hunk in f["hunks"]:
            olds = [(key_of(t), first_number(t)) for s, t in hunk if s == "-" and THRESHOLD_KEY.search(t)]
            news = [(key_of(t), first_number(t), t) for s, t in hunk if s == "+" and THRESHOLD_KEY.search(t)]
            for k, n, t in news:
                for ok, on in olds:
                    if ok == k and n is not None and on is not None and n < on:
                        add("violations", path, 0, f"threshold lowered ({on:g} -> {n:g})", t)
    return report


def git_diff(base, repo="."):
    """Diff from base to the working tree, including new files git does not track yet."""
    def run(*args):
        return subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True)
    if base == "auto":
        up = run("rev-parse", "--abbrev-ref", "@{u}")
        base = up.stdout.strip() if up.returncode == 0 else EMPTY_TREE
    out = run("diff", "--no-color", "-U1", base)
    if out.returncode != 0:
        raise SystemExit(f"git diff failed: {out.stderr.strip()}")
    parts = [out.stdout]
    for path in run("ls-files", "--others", "--exclude-standard").stdout.splitlines():
        new = run("diff", "--no-color", "-U1", "--no-index", "--", "/dev/null", path)
        parts.append(new.stdout)  # exit code 1 just means "files differ"
    return "\n".join(parts), base


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--base", default="HEAD")
    ap.add_argument("--diff-file")
    ap.add_argument("--exclude", action="append", default=[])
    args = ap.parse_args(argv)
    if args.diff_file:
        with open(args.diff_file, encoding="utf-8") as fh:
            text, base = fh.read(), args.diff_file
    else:
        text, base = git_diff(args.base)
    r = check(text, args.exclude)
    label = "the whole history" if base == EMPTY_TREE else base
    print(f"Quality bar check (diff against {label}): {len(r['violations'])} violation(s), "
          f"{len(r['allowed'])} allowed with reason, {len(r['warnings'])} warning(s)")
    for kind, title in (("violations", "VIOLATION"), ("allowed", "ALLOWED (has reason)"), ("warnings", "WARNING")):
        for item in r[kind]:
            where = f"{item['file']}:{item['line']}" if item["line"] else item["file"]
            print(f"  {title}: {where}: {item['what']}" + (f"  | {item['text']}" if item["text"] else ""))
    return 1 if r["violations"] else 0


if __name__ == "__main__":
    sys.exit(main())
