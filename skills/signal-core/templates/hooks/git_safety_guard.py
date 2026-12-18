#!/usr/bin/env python3
"""Signal git-safety guard: a Claude Code PreToolUse hook that blocks git commands which destroy work.

Template only: install per project, with the owner's yes, never globally:
  mkdir -p .claude/hooks && cp <signal-core>/templates/hooks/git_safety_guard.py .claude/hooks/
  then merge templates/hooks/claude-settings.git-safety.json into the project's .claude/settings.json

Claude Code sends the tool call as JSON on stdin. Exit 2 blocks the call, and stderr tells Claude why.
Exit 0 lets it run. If the owner really needs one of these commands, they run it themselves in a terminal.
Python standard library only.
"""
from __future__ import annotations

import json
import re
import sys

GIT = r"\bgit(?:\s+-[cC]\s+\S+)*\s+"
RULES = [
    (GIT + r"push\b[^;&|]*(\s--force(-with-lease)?\b|\s-[a-zA-Z]*f\b|\s\+[^\s]+)", "force push rewrites remote history"),
    (GIT + r"reset\b[^;&|]*\s--hard\b", "reset --hard throws away uncommitted work"),
    (GIT + r"clean\b[^;&|]*\s-[a-zA-Z]*[fx]", "git clean deletes untracked files"),
    (GIT + r"checkout\s+(--\s+)?\.(\s|$|;|&)", "checkout . discards all local changes"),
    (GIT + r"restore\b(?![^;&|]*--staged)[^;&|]*\s\.(\s|$|;|&)", "restore . discards all local changes"),
    (GIT + r"branch\b[^;&|]*\s-D\b", "branch -D deletes unmerged work"),
    (GIT + r"(commit|push|merge|rebase)\b[^;&|]*--no-verify\b", "--no-verify skips the Signal gate"),
    (GIT + r"commit\b[^;&|]*\s-[a-zA-Z]*n[a-zA-Z]*\b", "commit -n skips the Signal gate"),
    (GIT + r"stash\s+(drop|clear)\b", "deletes saved work"),
    (GIT + r"reflog\s+expire\b", "removes the safety net for lost commits"),
]


def verdict(command):
    """Return the reason a command is blocked, or None if it is allowed."""
    text = " ".join(command.split())
    for pattern, reason in RULES:
        if re.search(pattern, text):
            return reason
    return None


def main():
    try:
        call = json.load(sys.stdin)
    except ValueError:
        return 0  # not our business: never block on a hook input we can't read
    if call.get("tool_name") != "Bash":
        return 0
    command = (call.get("tool_input") or {}).get("command", "")
    reason = verdict(command)
    if reason:
        sys.stderr.write(f"Signal git-safety: blocked ({reason}). Command: {command}\n"
                         "Ask the owner. If it is really needed, they run it themselves.\n")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
