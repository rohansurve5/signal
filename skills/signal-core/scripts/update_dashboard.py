#!/usr/bin/env python3
"""Read, check and refresh a Signal dashboard data file (signal/signal-data.js).

The dashboard (dashboard.html) loads this file with a plain <script> tag. That is the only way
a page opened from file:// can read local data without a server. The file holds one JSON
object assigned to window.SIGNAL_DATA.

Usage:
  python3 update_dashboard.py signal/signal-data.js --validate
  python3 update_dashboard.py signal/signal-data.js --check passed --summary "verify: 81 tests passed"
  python3 update_dashboard.py signal/signal-data.js --git-only
Each refresh also records git facts: unpushed commits, uncommitted files, branch and remote.
These are a snapshot from when the command ran; the dashboard shows that time.
The unpushed count leaves out commits that change only this data file, and the uncommitted
count leaves out the data file itself. Otherwise committing the
refreshed data would make its own count stale by one, every time (the "stale-count loop").
Python standard library only.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import subprocess
import sys

HEADER = ("// Signal dashboard data, read by dashboard.html. Update it with update_dashboard.py.\n"
          "// The data object below is JSON, written by that script. The prettier-ignore\n"
          "// line stops code formatters from rewriting it. If a formatter rewrites it anyway (unquoted\n"
          "// keys, single quotes, trailing commas), the script still reads it and writes JSON back.\n"
          "// prettier-ignore\n")
STAGES = ["Idea", "Plan", "Design", "Build", "Test", "Play Store"]
STAGE_STATES = {"done", "current", "todo", "n/a"}
FEATURE_STATES = {"proven", "claude-says", "planned"}
STORE_STATES = {"done", "todo", "blocked", "n/a"}
LIST_KEYS = ["now", "next", "waitingOnYou", "features", "playStore", "decisions", "openQuestions"]


def js_to_json(src):
    """Turn a JS object literal into JSON text. Code formatters (e.g. Prettier) rewrite this
    file: they unquote keys, may use single quotes, add trailing commas and comments.
    Walks the text once and respects strings, so text inside values is never touched."""
    out, i, n = [], 0, len(src)
    while i < n:
        c = src[i]
        if c in "\"'":
            j, buf = i + 1, []
            while j < n and src[j] != c:
                if src[j] == "\\" and j + 1 < n:
                    buf.append(src[j:j + 2])
                    j += 2
                    continue
                buf.append(src[j])
                j += 1
            body = "".join(buf)
            if c == "'":
                body = body.replace("\\'", "'").replace('"', '\\"')
            out.append('"' + body + '"')
            i = j + 1
        elif src.startswith("//", i):
            i = src.find("\n", i) if src.find("\n", i) != -1 else n
        elif src.startswith("/*", i):
            i = src.find("*/", i) + 2 if src.find("*/", i) != -1 else n
        elif c.isalpha() or c in "_$":
            j = i
            while j < n and (src[j].isalnum() or src[j] in "_$"):
                j += 1
            word = src[i:j]
            out.append(word if word in ("true", "false", "null") else '"' + word + '"')
            i = j
        elif c.isdigit() or c == "-":
            j = i + 1
            while j < n and (src[j].isdigit() or src[j] in ".eE+-"):
                j += 1
            out.append(src[i:j])
            i = j
        elif c == ",":
            j = i + 1
            while j < n and src[j] in " \t\r\n":
                j += 1
            if j < n and src[j] in "}]":
                i += 1  # trailing comma
                continue
            out.append(c)
            i += 1
        else:
            out.append(c)
            i += 1
    return "".join(out)


def load(path):
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    marker = text.find("window.SIGNAL_DATA")
    start, end = text.find("{", marker), text.rfind("}")
    if marker < 0 or start < 0 or end < start:
        raise ValueError("no 'window.SIGNAL_DATA = {...};' found")
    body = text[start:end + 1]
    try:
        return json.loads(body)
    except ValueError:
        return json.loads(js_to_json(body))


def save(path, data):
    body = json.dumps(data, indent=2, ensure_ascii=False)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(HEADER + "window.SIGNAL_DATA = " + body + ";\n")


def problems(data):
    out = []
    for key in ["schema", "project", "updated", "journey", "alerts"] + LIST_KEYS:
        if key not in data:
            out.append(f"missing key '{key}'")
    if out:
        return out
    if data["schema"] != 1:
        out.append("schema must be 1")
    stages = data["journey"].get("stages", [])
    if [s.get("name") for s in stages] != STAGES:
        out.append("journey.stages must be, in order: " + " → ".join(STAGES))
    out += [f"journey stage '{s.get('name')}' has bad state '{s.get('state')}'"
            for s in stages if s.get("state") not in STAGE_STATES]
    if sum(1 for s in stages if s.get("state") == "current") > 1:
        out.append("only one journey stage can be 'current'")
    for key in LIST_KEYS:
        if not isinstance(data[key], list):
            out.append(f"'{key}' must be a list")
    for f in data["features"]:
        if f.get("status") not in FEATURE_STATES:
            out.append(f"feature '{f.get('name')}' has bad status '{f.get('status')}' "
                       f"(use proven, claude-says or planned)")
        if f.get("status") == "proven" and not f.get("proof"):
            out.append(f"feature '{f.get('name')}' is 'proven' but has no proof")
    for item in data["playStore"]:
        if item.get("state") not in STORE_STATES:
            out.append(f"play store item '{item.get('item')}' has bad state '{item.get('state')}'")
    alerts = data["alerts"]
    for key in ("unpushedCommits", "lastFullCheck", "other"):
        if key not in alerts:
            out.append(f"alerts.{key} missing")
    check = alerts.get("lastFullCheck") or {}
    if check and check.get("result") not in ("passed", "failed", "never"):
        out.append("alerts.lastFullCheck.result must be passed, failed or never")
    return out


def git_facts(repo, data_path=None):
    def run(*args):
        r = subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True)
        return r.returncode, r.stdout.strip()

    code, _ = run("rev-parse", "--git-dir")
    if code != 0:
        return {"remote": "not a git repo", "unpushedCommits": None, "uncommittedFiles": None, "branch": None}
    _, branch = run("rev-parse", "--abbrev-ref", "HEAD")
    _, status = run("status", "--porcelain")
    code_up, upstream = run("rev-parse", "--abbrev-ref", "@{u}")
    _, remotes = run("remote")
    if code_up == 0:
        _, shas = run("rev-list", "@{u}..HEAD")
        remote = upstream
    elif remotes:
        _, shas = run("rev-list", "HEAD", "--not", "--remotes")
        remote = remotes.splitlines()[0] + " (branch has no upstream)"
    else:
        code_c, shas = run("rev-list", "HEAD")
        shas = shas if code_c == 0 else ""
        remote = "none"
    data_rel = None
    if data_path:
        _, top = run("rev-parse", "--show-toplevel")
        data_rel = os.path.relpath(os.path.realpath(data_path), os.path.realpath(top)).replace(os.sep, "/")

    def counts(sha):
        _, names = run("diff-tree", "--no-commit-id", "--name-only", "-r", "--root", sha)
        return set(names.splitlines()) != {data_rel}  # a merge lists nothing, so it counts

    n = sum(1 for sha in shas.splitlines() if sha.strip() and counts(sha.strip()))
    return {"branch": branch, "remote": remote, "unpushedCommits": n,
            "uncommittedFiles": len([l for l in status.splitlines() if l.strip() and l.split(None, 1)[-1].strip('"') != data_rel])}


def now():
    return dt.datetime.now().astimezone().replace(microsecond=0).isoformat()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("data")
    ap.add_argument("--validate", action="store_true")
    ap.add_argument("--check", choices=["passed", "failed"])
    ap.add_argument("--summary", default="")
    ap.add_argument("--git-only", action="store_true")
    ap.add_argument("--repo", help="git folder to read (default: the folder above the data file)")
    args = ap.parse_args(argv)
    data = load(args.data)
    bad = problems(data)
    if args.validate:
        print("Dashboard data: OK" if not bad else "Dashboard data: PROBLEMS\n  - " + "\n  - ".join(bad))
        return 1 if bad else 0
    if bad:
        print("Dashboard data has problems; fix them first:\n  - " + "\n  - ".join(bad))
        return 1
    stamp = now()
    if args.check:
        data["alerts"]["lastFullCheck"] = {"when": stamp, "result": args.check, "summary": args.summary}
    repo = args.repo or os.path.dirname(os.path.dirname(os.path.abspath(args.data)))
    facts = git_facts(repo, args.data)
    data["alerts"].update(facts)
    data["alerts"]["gitFactsAt"] = stamp
    data["updated"] = stamp
    save(args.data, data)
    print(f"Dashboard data updated: unpushed={facts['unpushedCommits']} uncommitted={facts['uncommittedFiles']} "
          f"remote={facts['remote']}" + (f" check={args.check}" if args.check else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
