"""Templates: required sections exist, the git-safety guard blocks the right commands, the pre-push gate works."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

from helpers import SKILL, load, write

guard = load("skills/signal-core/templates/hooks/git_safety_guard.py", "git_safety_guard")
T = os.path.join(SKILL, "templates")


def text(name):
    with open(os.path.join(T, name), encoding="utf-8") as fh:
        return fh.read()


class TextTemplates(unittest.TestCase):
    def test_signal_report_has_every_section_in_order(self):
        body = text("signal-report.md")
        sections = ["What you can do now", "Claims", "Changed files", "Phone settings changed",
                    "Waiting on you", "Risks", "Next step proposed"]
        positions = [body.find("### " + s) for s in sections]
        self.assertNotIn(-1, positions, dict(zip(sections, positions)))
        self.assertEqual(positions, sorted(positions))
        for risk in ("Unpushed commits", "Skipped", "Silenced", "Scope"):
            self.assertIn(risk, body)
        self.assertIn("Proven", body)
        self.assertIn("Not proven", body)

    def test_decisions_columns(self):
        self.assertRegex(text("DECISIONS.md"), r"\|\s*ID\s*\|\s*Decision\s*\|\s*Date\s*\|\s*Reason\s*\|\s*Revisit if\s*\|")
        self.assertIn("D-001", text("DECISIONS.md"))

    def test_scope_card_fields(self):
        body = text("scope-card.md")
        for field in ("Goal", "Files", "Modules touched", "Behaviour change", "Data and schema", "Risks",
                      "How it will be proven", "OK to go ahead?"):
            self.assertIn(field, body)

    def test_claude_md_template_is_short_and_has_no_status(self):
        body = text("CLAUDE.md")
        self.assertLessEqual(body.count("\n"), 150)
        for heading in ("## Rules", "## Map", "## Commands", "## Definition of done", "## Links"):
            self.assertIn(heading, body)
        self.assertNotRegex(body, r"(?im)^#+ .*\bstatus\b")
        self.assertIn("./verify", body)

    def test_settings_template_is_valid_json_and_points_at_the_guard(self):
        cfg = json.loads(text("hooks/claude-settings.git-safety.json"))
        hook = cfg["hooks"]["PreToolUse"][0]
        self.assertEqual(hook["matcher"], "Bash")
        self.assertIn("git_safety_guard.py", hook["hooks"][0]["command"])


class GitSafetyGuard(unittest.TestCase):
    BLOCKED = [
        "git push --force", "git push -f origin main", "git push --force-with-lease", "git push origin +main",
        "git -C app push --force", "git reset --hard HEAD~1", "git reset --hard", "git clean -fd", "git clean -xf",
        "git checkout -- .", "git checkout .", "git restore .", "git branch -D feature", "git commit --no-verify -m x",
        "git push --no-verify", "git commit -nm wip", "git stash drop", "git stash clear", "git reflog expire --all",
        "npm test && git push -f",
    ]
    ALLOWED = [
        "git push", "git push origin main", "git push -u origin feature", "git status", "git reset HEAD file.txt",
        "git reset --soft HEAD~1", "git checkout -b new-branch", "git checkout main", "git restore --staged .",
        "git restore lib/a.dart", "git branch -d merged", "git commit -m 'Fix the total'", "git clean -n",
        "git stash", "git stash pop", "git log --oneline", "echo 'git push --force is banned' > notes.txt && cat notes.txt",
    ]

    def test_blocks_dangerous_commands(self):
        for cmd in self.BLOCKED:
            self.assertIsNotNone(guard.verdict(cmd), cmd)

    def test_allows_normal_commands(self):
        allowed = [c for c in self.ALLOWED if not c.startswith("echo")]
        for cmd in allowed:
            self.assertIsNone(guard.verdict(cmd), cmd)

    def run_hook(self, payload):
        script = os.path.join(T, "hooks", "git_safety_guard.py")
        return subprocess.run([sys.executable, script], input=payload, capture_output=True, text=True)

    def test_hook_protocol(self):
        bad = self.run_hook(json.dumps({"tool_name": "Bash", "tool_input": {"command": "git push --force"}}))
        self.assertEqual(bad.returncode, 2)
        self.assertIn("blocked", bad.stderr)
        ok = self.run_hook(json.dumps({"tool_name": "Bash", "tool_input": {"command": "git status"}}))
        self.assertEqual(ok.returncode, 0)
        other_tool = self.run_hook(json.dumps({"tool_name": "Edit", "tool_input": {"file_path": "x"}}))
        self.assertEqual(other_tool.returncode, 0)
        garbage = self.run_hook("not json")
        self.assertEqual(garbage.returncode, 0)


class PrePushGate(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = self.tmp.name
        subprocess.run(["git", "init", "-q", self.repo], check=True)
        self.hook = os.path.join(self.repo, ".githooks", "pre-push")
        os.makedirs(os.path.dirname(self.hook))
        shutil.copy(os.path.join(T, "pre-push"), self.hook)
        os.chmod(self.hook, 0o755)

    def tearDown(self):
        self.tmp.cleanup()

    def verify(self, exit_code):
        path = write(self.repo, "verify", f"#!/bin/sh\necho checking\nexit {exit_code}\n")
        os.chmod(path, 0o755)

    def run_gate(self):
        return subprocess.run([self.hook], cwd=self.repo, capture_output=True, text=True)

    def test_template_is_executable_shell(self):
        self.assertTrue(os.access(os.path.join(T, "pre-push"), os.X_OK))
        self.assertTrue(text("pre-push").startswith("#!/bin/sh"))

    def test_blocks_when_verify_fails(self):
        self.verify(1)
        r = self.run_gate()
        self.assertEqual(r.returncode, 1)
        self.assertIn("push blocked", r.stdout)

    def test_allows_when_verify_passes(self):
        self.verify(0)
        r = self.run_gate()
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("verify passed", r.stdout)

    def test_blocks_when_verify_is_missing(self):
        r = self.run_gate()
        self.assertEqual(r.returncode, 1)
        self.assertIn("no executable ./verify", r.stdout)


if __name__ == "__main__":
    unittest.main()
