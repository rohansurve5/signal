"""The 3-branch rule: setup_branches.py on fixture repos, and branch-guard on real pushes to a bare remote.

GitHub is never called: a fake `gh` on PATH keeps its state in a JSON file and logs every call.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import textwrap
import unittest

from helpers import ROOT, SKILL, write

SCRIPT = os.path.join(SKILL, "scripts", "setup_branches.py")
TEMPLATES = os.path.join(SKILL, "templates")
IDENTITY = {"GIT_AUTHOR_NAME": "Test", "GIT_AUTHOR_EMAIL": "test@example.com",
            "GIT_COMMITTER_NAME": "Test", "GIT_COMMITTER_EMAIL": "test@example.com"}

FAKE_GH = textwrap.dedent('''\
    #!{python}
    import json, os, sys
    state_path = os.environ["FAKE_GH_STATE"]
    state = json.load(open(state_path))
    args = sys.argv[1:]
    with open(state_path + ".log", "a") as log:
        log.write(" ".join(args) + "\\n")
    def save():
        json.dump(state, open(state_path, "w"))
    if args[:2] == ["auth", "status"]:
        sys.exit(0 if state["signed_in"] else 1)
    if args[:2] == ["repo", "view"]:
        print(json.dumps({{"nameWithOwner": "student/app", "visibility": state["visibility"],
                          "defaultBranchRef": {{"name": state["default"]}}}}))
        sys.exit(0)
    if args[:2] == ["repo", "edit"]:
        state["default"] = args[args.index("--default-branch") + 1]; save(); sys.exit(0)
    if args[0] == "api":
        path = [a for a in args[1:] if a.startswith("repos/")][0]
        branch = path.split("/")[4]
        if "PUT" in args:
            if state["visibility"] != "PUBLIC":
                print("Upgrade to GitHub Pro or make this repository public", file=sys.stderr); sys.exit(1)
            body = json.loads(sys.stdin.read())
            state["protected"][branch] = {{
                "enforce_admins": {{"enabled": body["enforce_admins"]}},
                "allow_force_pushes": {{"enabled": body["allow_force_pushes"]}},
                "allow_deletions": {{"enabled": body["allow_deletions"]}},
                "required_linear_history": {{"enabled": body.get("required_linear_history", False)}}}}
            if body["required_pull_request_reviews"] is not None:
                state["protected"][branch]["required_pull_request_reviews"] = body["required_pull_request_reviews"]
            save(); sys.exit(0)
        if branch in state["protected"]:
            print(json.dumps(state["protected"][branch])); sys.exit(0)
        print("Branch not protected", file=sys.stderr); sys.exit(1)
    sys.exit(2)
''').format(python=sys.executable)


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


class BranchRule(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = self.tmp.name
        self.repo = os.path.join(base, "app")
        self.remote = os.path.join(base, "remote.git")
        self.bin = os.path.join(base, "bin")
        os.makedirs(self.repo)
        os.makedirs(self.bin)
        subprocess.run(["git", "init", "-q", "--bare", self.remote], check=True)
        self.state = os.path.join(base, "gh.json")
        self.gh_state(signed_in=True, visibility="PUBLIC", default="main", protected={})
        gh = write(self.bin, "gh", FAKE_GH)
        os.chmod(gh, 0o755)
        self.env = dict(os.environ, **IDENTITY, FAKE_GH_STATE=self.state,
                        PATH=self.bin + os.pathsep + os.environ.get("PATH", ""),
                        GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.path.join(base, "gitconfig"))

    def tearDown(self):
        self.tmp.cleanup()

    # ---- helpers
    def gh_state(self, **values):
        with open(self.state, "w") as fh:
            json.dump(values, fh)

    def gh_log(self):
        path = self.state + ".log"
        return read(path).splitlines() if os.path.exists(path) else []

    def git(self, *args, check=True):
        r = subprocess.run(["git", *args], cwd=self.repo, env=self.env, capture_output=True, text=True)
        if check and r.returncode != 0:
            self.fail(f"git {' '.join(args)} failed:\n{r.stdout}{r.stderr}")
        return r

    def setup(self, *extra):
        return subprocess.run([sys.executable, SCRIPT, self.repo, *extra], env=self.env,
                              capture_output=True, text=True)

    def commit(self, name, text="x\n"):
        write(self.repo, name, text)
        self.git("add", name)
        self.git("commit", "-q", "-m", f"Add {name}")
        return self.git("rev-parse", "HEAD").stdout.strip()

    def remote_sha(self, branch):
        r = subprocess.run(["git", "rev-parse", "-q", "--verify", f"refs/heads/{branch}"], cwd=self.remote,
                           capture_output=True, text=True)
        return r.stdout.strip()

    def snapshot(self):
        refs = self.git("for-each-ref", "--format=%(refname) %(objectname)").stdout
        remote = subprocess.run(["git", "for-each-ref"], cwd=self.remote, capture_output=True, text=True).stdout
        hooks = {n: read(os.path.join(self.repo, ".githooks", n))
                 for n in sorted(os.listdir(os.path.join(self.repo, ".githooks")))}
        config = self.git("config", "--local", "--list").stdout
        return refs, remote, hooks, config, read(self.state)

    def ready_repo(self):
        self.git("init", "-q")
        self.git("remote", "add", "origin", self.remote)
        r = self.setup()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r

    # ---- setup
    def test_new_folder_gets_three_branches_on_github_with_development_default(self):
        r = self.setup()  # not even a git repo yet, and no remote
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("No GitHub repo yet", r.stdout)
        self.git("remote", "add", "origin", self.remote)
        r = self.setup()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(self.git("branch", "--show-current").stdout.strip(), "development")
        tip = self.git("rev-parse", "development").stdout.strip()
        for b in ("development", "uat", "production"):
            self.assertEqual(self.remote_sha(b), tip, b)
            self.assertEqual(self.git("config", f"branch.{b}.remote").stdout.strip(), "origin")
        self.assertEqual(self.git("config", "core.hooksPath").stdout.strip(), ".githooks")
        self.assertTrue(os.access(os.path.join(self.repo, ".githooks", "branch-guard"), os.X_OK))
        self.assertIn("branch-guard", read(os.path.join(self.repo, ".githooks", "pre-push")))
        state = json.loads(read(self.state))
        self.assertEqual(state["default"], "development")

    def test_repo_with_main_keeps_main_and_branches_from_it(self):
        self.git("init", "-q", "-b", "main")
        main_tip = self.commit("README.md")
        self.git("remote", "add", "origin", self.remote)
        self.git("push", "-q", "origin", "main")
        r = self.setup()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("Made branch development from main", r.stdout)
        for b in ("main", "development", "uat", "production"):
            self.assertEqual(self.git("rev-parse", b).stdout.strip(), main_tip, b)
        self.assertEqual(self.remote_sha("main"), main_tip)
        self.assertEqual(self.git("branch", "--show-current").stdout.strip(), "development")

    def test_running_twice_changes_nothing(self):
        self.git("init", "-q", "-b", "main")
        self.commit("README.md")
        self.git("remote", "add", "origin", self.remote)
        self.assertEqual(self.setup().returncode, 0)
        before, calls = self.snapshot(), len(self.gh_log())
        r = self.setup()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("already set up, nothing changed", r.stdout)
        self.assertEqual(self.snapshot(), before)
        writes = [c for c in self.gh_log()[calls:] if "PUT" in c or c.startswith("repo edit")]
        self.assertEqual(writes, [])

    def test_existing_pre_push_gets_the_guard_call_once(self):
        os.makedirs(os.path.join(self.repo, ".githooks"))
        with open(os.path.join(TEMPLATES, "pre-push")) as fh:
            signal_hook = fh.read()
        write(self.repo, ".githooks/pre-push", "#!/bin/sh\necho my own checks\nexit 0\n")
        r = self.ready_repo()
        self.assertIn("now runs the branch guard first", r.stdout)
        hook = read(os.path.join(self.repo, ".githooks", "pre-push"))
        self.assertEqual(hook.count('"$(dirname "$0")/branch-guard" "$@"'), 1)
        self.assertTrue(hook.startswith("#!/bin/sh\n") and hook.rstrip().endswith("exit 0"))
        self.setup()
        self.assertEqual(read(os.path.join(self.repo, ".githooks", "pre-push")), hook)
        self.assertIn("branch-guard", signal_hook, "Signal's own pre-push template must call the guard")

    def test_public_repo_gets_github_protection_on_uat_and_production(self):
        r = self.ready_repo()
        state = json.loads(read(self.state))
        self.assertEqual(sorted(state["protected"]), ["production", "uat"])
        for b in ("uat", "production"):
            self.assertFalse(state["protected"][b]["allow_force_pushes"]["enabled"])
            self.assertFalse(state["protected"][b]["allow_deletions"]["enabled"])
            self.assertTrue(state["protected"][b]["required_linear_history"]["enabled"], "no merge commits")
            # Rules hold for the admin too (GitHub let an exempt admin make a merge commit), and a
            # required PR would stop the owner's fast-forward push, so none is required.
            self.assertTrue(state["protected"][b]["enforce_admins"]["enabled"], "admins too")
            self.assertNotIn("required_pull_request_reviews", state["protected"][b])
        self.assertNotIn("development", state["protected"])
        self.assertIn("GitHub protection is on for production", r.stdout)

    def test_old_protection_without_linear_history_is_upgraded(self):
        old = {"enforce_admins": {"enabled": False},
               "allow_force_pushes": {"enabled": False}, "allow_deletions": {"enabled": False},
               "required_pull_request_reviews": {"required_approving_review_count": 0},
               "required_linear_history": {"enabled": False}}
        self.gh_state(signed_in=True, visibility="PUBLIC", default="development",
                      protected={"uat": old, "production": old})
        r = self.ready_repo()
        state = json.loads(read(self.state))
        for b in ("uat", "production"):
            self.assertTrue(state["protected"][b]["required_linear_history"]["enabled"], b)
            self.assertTrue(state["protected"][b]["enforce_admins"]["enabled"], b)
            self.assertNotIn("required_pull_request_reviews", state["protected"][b])
        self.assertIn("GitHub protection is on for uat", r.stdout)

    def test_private_repo_skips_github_protection_with_one_line(self):
        self.gh_state(signed_in=True, visibility="PRIVATE", default="main", protected={})
        r = self.ready_repo()
        self.assertIn("Local guard is on. GitHub protection needs a public repo or GitHub Pro.", r.stdout)
        self.assertEqual(json.loads(read(self.state))["protected"], {})
        self.assertFalse([c for c in self.gh_log() if "protection" in c])
        self.assertNotRegex(r.stdout.lower(), r"\b(pay|upgrade|buy)\b")
        self.assertEqual(json.loads(read(self.state))["default"], "development")

    def test_without_gh_sign_in_it_gives_one_simple_step(self):
        self.gh_state(signed_in=False, visibility="PUBLIC", default="main", protected={})
        r = self.ready_repo()
        self.assertIn("Settings → Default branch → choose development", r.stdout)
        self.assertEqual(json.loads(read(self.state))["default"], "main")

    # ---- the guard on real pushes
    def test_blocks_a_push_to_production_that_is_not_on_uat(self):
        self.ready_repo()
        before = self.remote_sha("production")
        new = self.commit("feature.txt")
        self.git("push", "-q", "origin", "development")
        r = self.git("push", "origin", "development:production", check=False)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("Signal: push blocked. production only takes work that is already on uat.", r.stdout + r.stderr)
        self.assertEqual(self.remote_sha("production"), before)
        self.assertNotEqual(before, new)

    def test_blocks_a_push_to_uat_that_is_not_on_development(self):
        self.ready_repo()
        self.git("checkout", "-q", "uat")
        self.commit("hotfix.txt")
        r = self.git("push", "origin", "uat", check=False)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("uat only takes work that is already on development", r.stdout + r.stderr)

    def test_allows_production_after_the_work_is_on_uat(self):
        self.ready_repo()
        new = self.commit("feature.txt")
        self.git("push", "-q", "origin", "development")
        for branch, source in (("uat", "development"), ("production", "uat")):
            self.git("checkout", "-q", branch)
            self.git("merge", "-q", "--ff-only", source)
            r = self.git("push", "origin", branch, check=False)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertEqual(self.remote_sha(branch), new)

    def test_blocks_force_push_and_delete_of_protected_branches(self):
        self.ready_repo()
        old = self.git("rev-parse", "HEAD").stdout.strip()
        self.commit("feature.txt")
        self.git("push", "-q", "origin", "development")
        self.git("push", "-q", "origin", "development:uat")
        r = self.git("push", "--force", "origin", f"{old}:refs/heads/uat", check=False)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("This would overwrite uat (a force push)", r.stdout + r.stderr)
        for b in ("uat", "production"):
            r = self.git("push", "origin", f":{b}", check=False)
            self.assertNotEqual(r.returncode, 0, b)
            self.assertIn(f"{b} can't be deleted", r.stdout + r.stderr)
            self.assertTrue(self.remote_sha(b))

    def test_development_and_other_branches_push_freely(self):
        self.ready_repo()
        self.commit("a.txt")
        self.assertEqual(self.git("push", "origin", "development", check=False).returncode, 0)
        self.git("checkout", "-q", "-b", "try-idea")
        self.commit("b.txt")
        self.assertEqual(self.git("push", "origin", "try-idea", check=False).returncode, 0)


class Wiring(unittest.TestCase):
    def test_signal_core_names_the_rule_and_this_repo_keeps_its_own_branches(self):
        with open(os.path.join(SKILL, "SKILL.md")) as fh:
            self.assertIn("`references/branching.md`", fh.read())
        with open(os.path.join(SKILL, "references", "branching.md")) as fh:
            body = fh.read()
        for word in ("development", "uat", "production", "scripts/setup_branches.py", "templates/hooks/branch-guard"):
            self.assertIn(word, body)
        self.assertFalse(os.path.exists(os.path.join(ROOT, ".githooks", "branch-guard")))

    def test_guard_messages_are_short(self):
        with open(os.path.join(TEMPLATES, "hooks", "branch-guard")) as fh:
            for line in fh:
                if line.strip().startswith(("block ", '"Push it')):
                    self.assertLess(len(line.strip()), 120, line)


if __name__ == "__main__":
    unittest.main()
