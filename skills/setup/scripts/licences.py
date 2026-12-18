#!/usr/bin/env python3
"""Signal setup: list or accept the Android SDK licences, one prompt at a time.

  list    Read-only. Shows each licence that is not accepted yet and answers "n" to every
          "Accept? (y/N)" prompt, so nothing is accepted. Used by check_laptop.py.
  accept  Answers "y" ONLY when --student-accepted is given AND the licence id is in --ids AND
          that id was on the card (the pending list in setup-check.json). Every other prompt gets "n".
          Runs `flutter doctor --android-licenses` (falls back to sdkmanager --licenses).

The one "y" this script may send without consent is to "Review licenses ... (y/N)?", which only
shows the licence text; it never accepts anything.
Python standard library only. macOS tested; Windows not tested.
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time

# A prompt counts only if it is the last thing printed (spaces/tabs allowed, no newline after it) AND
# it comes after the last prompt we answered. Bug found 2026-11-20: with `\s*$`, a newline printed after
# the review prompt made it match twice, and the second "y" landed on "Accept?". Never loosen these.
REVIEW = re.compile(r"Review licen[sc]es? that ha(?:s|ve) not been accepted \(y/N\)\?[ \t]*$")
ACCEPT = re.compile(r"Accept\? \(y/N\):[ \t]*$")
LICENCE = re.compile(r"License ([A-Za-z0-9_.-]+):\s*\n-+\n")
ALL_OK = re.compile(r"All SDK package licen[sc]es accepted")
COUNT = re.compile(r"(\d+) of (\d+) SDK package licen[sc]es? not accepted")


def drive(cmd, allowed=(), consent=False, env=None, timeout=300):
    """Run a licence command and answer its prompts.

    Returns {"answers": [(id, "y"|"n")], "texts": {id: text}, "all_ok": bool, "count": (bad, total)|None,
             "output": str}. "y" goes only to ids in `allowed`, and only when consent is True.
    """
    allowed = set(allowed) if consent else set()
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env)
    buf, answers, texts = "", [], {}
    cur, cur_start = None, 0
    pos = 0  # everything before pos is answered: a prompt there can never be answered again
    deadline = time.time() + timeout
    while True:
        if time.time() > deadline:
            p.kill()
            raise TimeoutError("licence command took too long")
        ch = p.stdout.read(1)
        if not ch:
            break
        buf += ch.decode("utf-8", errors="replace").replace("\r", "\n")
        fresh = buf[pos:]
        m = LICENCE.search(buf, max(cur_start, pos))
        if m and m.group(1) != cur:
            cur, cur_start = m.group(1), m.end()
        if REVIEW.search(fresh):
            send(p, "y")  # only shows the licence text; accepts nothing
            pos = len(buf)
        elif ACCEPT.search(fresh):
            text = buf[cur_start:].rsplit("Accept?", 1)[0].strip()
            if cur:
                texts[cur] = text
            ans = "y" if (consent and cur in allowed) else "n"
            answers.append((cur, ans))
            send(p, ans)
            pos = len(buf)
            cur, cur_start = None, pos
    p.wait()
    count = COUNT.search(buf)
    return {"answers": answers, "texts": texts, "all_ok": bool(ALL_OK.search(buf)),
            "count": (int(count.group(1)), int(count.group(2))) if count else None, "output": buf}


def send(p, ans):
    try:
        p.stdin.write((ans + "\n").encode())
        p.stdin.flush()
    except (BrokenPipeError, OSError):
        pass


def _check_module():
    here = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, here)
    import check_laptop  # sibling script, imported at run time on purpose
    return check_laptop


def sdkmanager_cmd():
    cl = _check_module()
    sdk = cl.sdk_home()
    sm = cl.sdkmanager_path(sdk)
    jh, _ = cl.java_home()
    if not (sm and os.path.exists(sm) and jh):
        return None, None
    return [sm, "--licenses"], dict(os.environ, JAVA_HOME=jh)


def flutter_cmd():
    cl = _check_module()
    root = cl.flutter_root()
    exe = os.path.join(root, "bin", "flutter.bat" if cl.IS_WIN else "flutter") if root else ""
    if not (exe and os.path.exists(exe)):
        return None, None
    jh, _ = cl.java_home()
    env = dict(os.environ, JAVA_HOME=jh) if jh else None
    return [exe, "doctor", "--android-licenses"], env


def pending_from_results(path):
    """Licence ids shown on the card, from the last setup-check.json."""
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return []
    for r in data.get("rows", []):
        if r.get("id") == "licences":
            return [x["id"] for x in r.get("pending", [])]
    return []


def main(argv=None):
    ap = argparse.ArgumentParser(description="List or accept Android SDK licences (Signal setup).")
    ap.add_argument("mode", choices=("list", "accept"))
    ap.add_argument("--ids", default="", help="comma-separated licence ids the student accepted on the card")
    ap.add_argument("--student-accepted", action="store_true",
                    help="ONLY after the student clicked 'मी accept करतो' on the card and said हो in chat")
    ap.add_argument("--results", default=os.path.join(os.path.expanduser("~"), "signal-setup", "setup-check.json"))
    args = ap.parse_args(argv)

    if args.mode == "list":
        cmd, env = sdkmanager_cmd()
        if not cmd:
            print("sdkmanager or Java not found")
            return 2
        r = drive(cmd, consent=False, env=env)
        print(json.dumps({"all_ok": r["all_ok"], "count": r["count"], "pending": sorted(r["texts"])}))
        return 0

    ids = [i for i in (x.strip() for x in args.ids.split(",")) if i]
    if not args.student_accepted:
        print("Refusing: the student has not accepted on the card (--student-accepted missing). Nothing was run.")
        return 3
    if not ids:
        print("Refusing: no licence ids given. Nothing was run.")
        return 3
    pending = set(pending_from_results(args.results))
    extra = [i for i in ids if i not in pending]
    if extra:
        print(f"Refusing: not on the card the student saw: {', '.join(extra)}. Nothing was run.")
        return 3
    cmd, env = flutter_cmd()
    if not cmd:
        cmd, env = sdkmanager_cmd()
    if not cmd:
        print("flutter / sdkmanager not found. Nothing was run.")
        return 2
    r = drive(cmd, allowed=ids, consent=True, env=env)
    for lid, ans in r["answers"]:
        print(f"{lid}: {'accepted' if ans == 'y' else 'declined'}")
    print("All SDK package licenses accepted." if r["all_ok"] else "Done. Run the check again to see the row.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
