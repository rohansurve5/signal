#!/usr/bin/env python3
"""Set up the 3-branch rule in a project repo: development -> uat -> production (references/branching.md).

  1. Makes the branches development, uat and production (from the current branch, so main stays as it is)
     and switches to development.
  2. Installs the local guard: <hooks>/branch-guard plus a call to it in <hooks>/pre-push.
  3. Pushes all 3 branches and makes development the default branch on GitHub (with gh, when signed in).
  4. Public repo: turns on GitHub branch protection for uat and production. Private: says the local guard
     is on and skips it. It never asks anyone to pay.

Safe to run again: it only adds what is missing, and never deletes, resets or force-pushes anything.
Usage: python3 setup_branches.py <project root> [--no-push]
Exit 0 = rule in place (some GitHub steps may be left for the owner, printed as one step).
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys

BRANCHES = ("development", "uat", "production")
PROTECTED = ("uat", "production")
GUARD_TEMPLATE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                              "templates", "hooks", "branch-guard")
HOOK_CALL = """# Branch rule (development -> uat -> production): runs when setup_branches.py installed branch-guard.
if [ -x "$(dirname "$0")/branch-guard" ]; then
  "$(dirname "$0")/branch-guard" "$@" || exit 1
fi
"""
PRIVATE_LINE = "Local guard is on. GitHub protection needs a public repo or GitHub Pro."
# Tested on a real public repo (0.4.7): with admins exempt, GitHub let the owner make a PR merge commit
# despite linear history, so the rules hold for admins too. No PR is required, because that would also
# block the owner's fast-forward push from the branch below. Force push and delete are blocked for all.
PROTECTION = {
    "required_status_checks": None,
    "enforce_admins": True,
    "required_pull_request_reviews": None,
    "restrictions": None,
    "allow_force_pushes": False,
    "allow_deletions": False,
    "required_linear_history": True,  # a pull request can't add a merge commit
}


class Stop(Exception):
    """A step the owner must do before the setup can go on."""


class Setup:
    def __init__(self, root):
        self.root = os.path.abspath(root)
        self.changes = []

    # ---- helpers
    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.root, capture_output=True, text=True)

    def say(self, text, changed=False):
        print(("✓ " if changed else "· ") + text)
        if changed:
            self.changes.append(text)

    def sha(self, ref):
        r = self.git("rev-parse", "-q", "--verify", f"{ref}^{{commit}}")
        return r.stdout.strip() if r.returncode == 0 else ""

    def remote(self):
        names = self.git("remote").stdout.split()
        if "origin" in names:
            return "origin"
        return names[0] if len(names) == 1 else ""

    # ---- 1. repo and branches
    def ensure_repo(self):
        top = self.git("rev-parse", "--show-toplevel")
        if top.returncode != 0:
            self.git("init", "-q")
            self.say("Started git in this folder.", True)
        elif os.path.realpath(top.stdout.strip()) != os.path.realpath(self.root):
            raise Stop(f"Stopped: this folder is inside another git repo ({top.stdout.strip()}). "
                             "Run this in the project's own top folder.")
        if not self.sha("HEAD"):
            self.git("symbolic-ref", "HEAD", "refs/heads/development")
            r = self.git("commit", "-q", "--allow-empty", "-m", "Start the project")
            if r.returncode != 0:
                raise Stop("Stopped: git doesn't know your name yet. One step: run\n"
                                 '  git config --global user.name "Your Name"\n'
                                 '  git config --global user.email "you@example.com"\n'
                                 "then run this again.")
            self.say("Made the first (empty) commit on development.", True)

    def ensure_branches(self, remote):
        if remote:
            fetched = self.git("fetch", "-q", remote)
            if fetched.returncode != 0:
                self.say(f"Couldn't fetch from {remote} (offline?). Using what this laptop has.")
        start = self.git("rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
        for name in BRANCHES:
            if self.sha(f"refs/heads/{name}"):
                self.say(f"Branch {name} is already here.")
                continue
            tracking = f"refs/remotes/{remote}/{name}" if remote else ""
            if tracking and self.sha(tracking):
                self.git("branch", "--track", name, f"{remote}/{name}")
                self.say(f"Made branch {name} from GitHub's {name}.", True)
                continue
            base = "HEAD" if name == "development" else "development"
            self.git("branch", name, base)
            self.say(f"Made branch {name} from {start if base == 'HEAD' else base}.", True)
        if start != "development":
            r = self.git("checkout", "-q", "development")
            if r.returncode == 0:
                self.say("Switched to development (your working branch).", True)
            else:
                self.say("Save or commit your work, then run: git checkout development")

    # ---- 2. local guard
    def hooks_dir(self):
        configured = self.git("config", "--get", "core.hooksPath").stdout.strip()
        if not configured:
            self.git("config", "core.hooksPath", ".githooks")
            self.say("Git now uses this project's .githooks folder.", True)
            configured = ".githooks"
        path = configured if os.path.isabs(configured) else os.path.join(self.root, configured)
        os.makedirs(path, exist_ok=True)
        return path

    def install_guard(self):
        hooks = self.hooks_dir()
        guard = os.path.join(hooks, "branch-guard")
        wanted = read(GUARD_TEMPLATE)
        current = read(guard) if os.path.exists(guard) else None
        if current != wanted:
            with open(guard, "w", encoding="utf-8") as fh:
                fh.write(wanted)
            self.say("Installed the branch guard.", True)
        else:
            self.say("Branch guard is already installed.")
        make_executable(guard)

        pre_push = os.path.join(hooks, "pre-push")
        if not os.path.exists(pre_push):
            with open(pre_push, "w", encoding="utf-8") as fh:
                fh.write("#!/bin/sh\n# Signal pre-push. Never bypass it with --no-verify.\n\n" + HOOK_CALL + "exit 0\n")
            self.say("Added a pre-push hook that runs the branch guard.", True)
        else:
            text = read(pre_push)
            if "branch-guard" in text:
                self.say("The pre-push hook already runs the branch guard.")
            else:
                first, _, rest = text.partition("\n")
                head, body = (first + "\n", rest) if first.startswith("#!") else ("#!/bin/sh\n", text)
                with open(pre_push, "w", encoding="utf-8") as fh:
                    fh.write(head + "\n" + HOOK_CALL + "\n" + body)
                self.say("The pre-push hook now runs the branch guard first.", True)
        make_executable(pre_push)

    # ---- 3. push
    def push(self, remote):
        if not remote:
            self.say("No GitHub repo yet. One step: make an empty repo on github.com, then run "
                     "git remote add origin <its URL>, and run this again.")
            return True
        todo = [b for b in BRANCHES
                if self.sha(f"refs/heads/{b}") != self.sha(f"refs/remotes/{remote}/{b}")
                or not self.git("config", "--get", f"branch.{b}.remote").stdout.strip()]
        if not todo:
            self.say(f"All 3 branches are already pushed to {remote}.")
            return True
        r = self.git("push", "-q", "-u", remote, *todo)
        if r.returncode != 0:
            print((r.stdout + r.stderr).rstrip())
            self.say("The push didn't go through. Fix what the message above says, then run this again.")
            return False
        self.say(f"Pushed {', '.join(todo)} to {remote}.", True)
        return True

    # ---- 4. GitHub settings
    def github(self):
        gh = shutil.which("gh")
        manual = "One step on github.com: open the repo → Settings → Default branch → choose development."
        if not gh or subprocess.run([gh, "auth", "status"], cwd=self.root, capture_output=True).returncode != 0:
            self.say(manual)
            return
        view = self.gh(gh, "repo", "view", "--json", "nameWithOwner,visibility,defaultBranchRef")
        if view.returncode != 0:
            self.say("This repo is not on GitHub, so the GitHub steps are skipped.")
            return
        info = json.loads(view.stdout)
        slug = info["nameWithOwner"]
        if (info.get("defaultBranchRef") or {}).get("name") == "development":
            self.say("development is already the default branch on GitHub.")
        elif self.gh(gh, "repo", "edit", slug, "--default-branch", "development").returncode == 0:
            self.say("development is now the default branch on GitHub.", True)
        else:
            self.say(manual)
        if str(info.get("visibility", "")).upper() != "PUBLIC":
            self.say(PRIVATE_LINE)
            return
        for name in PROTECTED:
            if self.protected(gh, slug, name):
                self.say(f"GitHub protection is already on for {name}.")
                continue
            r = self.gh(gh, "api", "-X", "PUT", f"repos/{slug}/branches/{name}/protection", "--input", "-",
                        stdin=json.dumps(PROTECTION))
            if r.returncode == 0:
                self.say(f"GitHub protection is on for {name} (no force push, no delete, no merge commits, admins too).", True)
            else:
                self.say(f"GitHub didn't turn on protection for {name}. The local guard is still on.")

    def gh(self, gh, *args, stdin=None):
        return subprocess.run([gh, *args], cwd=self.root, capture_output=True, text=True, input=stdin)

    def protected(self, gh, slug, name):
        r = self.gh(gh, "api", f"repos/{slug}/branches/{name}/protection")
        if r.returncode != 0:
            return False
        try:
            p = json.loads(r.stdout)
        except ValueError:
            return False
        return (not p.get("allow_force_pushes", {}).get("enabled", True)
                and not p.get("allow_deletions", {}).get("enabled", True)
                and p.get("required_linear_history", {}).get("enabled", False)
                and p.get("enforce_admins", {}).get("enabled", False)
                and "required_pull_request_reviews" not in p)


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def make_executable(path):
    mode = os.stat(path).st_mode
    if mode & 0o111 != 0o111:
        os.chmod(path, mode | 0o755)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Set up development -> uat -> production in a project repo")
    ap.add_argument("root")
    ap.add_argument("--no-push", action="store_true", help="set up branches and the guard only")
    args = ap.parse_args(argv)
    if not os.path.isdir(args.root):
        print(f"Stopped: {args.root} is not a folder.")
        return 2
    s = Setup(args.root)
    try:
        s.ensure_repo()
        remote = s.remote()
        s.ensure_branches(remote)
        s.install_guard()
        pushed = True
        if not args.no_push:
            pushed = s.push(remote)
            if pushed and remote:
                s.github()
    except Stop as stop:
        print(stop)
        return 3
    print(f"Branch rule: {len(s.changes)} change(s)." if s.changes else "Branch rule: already set up, nothing changed.")
    return 0 if pushed else 1


if __name__ == "__main__":
    sys.exit(main())
