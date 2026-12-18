"""Dashboard template + data file: offline-only page, valid data, and the update script."""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

from helpers import ROOT, SKILL, load

ud = load("skills/signal-core/scripts/update_dashboard.py", "update_dashboard")
TEMPLATE_HTML = os.path.join(SKILL, "templates", "dashboard.html")
TEMPLATE_DATA = os.path.join(SKILL, "templates", "signal-data.js")
SCRIPT = os.path.join(SKILL, "scripts", "update_dashboard.py")

FORMATTER_STYLE = """// comment
window.SIGNAL_DATA = {
  schema: 1,
  project: 'Demo: "quoted", with commas, and colons: here',
  updated: "2026-11-08T09:00:00+05:30",
  journey: { stages: [ { name: "Idea", state: "done" }, ], },
  now: ["it's fine", ], /* block comment */
  flag: true, nothing: null, big: -1.5e3,
};
"""


def git(repo, *args):
    return subprocess.run(["git", "-C", repo, *args], check=True, capture_output=True, text=True).stdout


class TemplatePage(unittest.TestCase):
    def setUp(self):
        with open(TEMPLATE_HTML, encoding="utf-8") as fh:
            self.html = fh.read()

    def test_no_network_needed(self):
        self.assertIsNone(re.search(r"(src|href)\s*=\s*[\"']?(https?:)?//", self.html), "external src/href")
        self.assertIsNone(re.search(r"url\(\s*[\"']?https?:", self.html), "external CSS url()")
        self.assertNotIn("@import", self.html)
        self.assertNotIn("fetch(", self.html)

    def test_reads_the_side_data_file(self):
        self.assertRegex(self.html, r"<script src=\"signal-data\.js\"></script>")

    def test_has_every_required_section(self):
        for section in ("journey", "now", "next", "waiting", "features", "store", "alerts", "decisions", "questions"):
            self.assertIn(f'id="{section}"', self.html, section)
        for label in ("Proven", "Claude says", "Planned", "Play Store readiness", "Waiting on you"):
            self.assertIn(label, self.html)

    def test_text_is_inserted_safely(self):
        self.assertNotIn("innerHTML", self.html)


class DataFiles(unittest.TestCase):
    def test_template_and_dogfood_data_are_valid(self):
        for path in (TEMPLATE_DATA, os.path.join(ROOT, "signal", "signal-data.js")):
            self.assertEqual(ud.problems(ud.load(path)), [], path)

    def test_formatter_rewritten_file_still_loads(self):
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as fh:
            fh.write(FORMATTER_STYLE)
        try:
            d = ud.load(fh.name)
        finally:
            os.unlink(fh.name)
        self.assertEqual(d["project"], 'Demo: "quoted", with commas, and colons: here')
        self.assertEqual(d["now"], ["it's fine"])
        self.assertEqual((d["flag"], d["nothing"], d["big"]), (True, None, -1500.0))

    def test_problems_are_caught(self):
        d = ud.load(TEMPLATE_DATA)
        d["journey"]["stages"][0], d["journey"]["stages"][1] = d["journey"]["stages"][1], d["journey"]["stages"][0]
        d["journey"]["stages"][2]["state"] = "current"
        d["features"].append({"name": "x", "status": "done", "proof": ""})
        d["features"].append({"name": "y", "status": "proven", "proof": ""})
        d["playStore"].append({"item": "z", "state": "maybe"})
        text = " | ".join(ud.problems(d))
        for expected in ("must be, in order", "only one journey stage", "bad status 'done'",
                         "'proven' but has no proof", "bad state 'maybe'"):
            self.assertIn(expected, text)

    def test_missing_keys(self):
        self.assertIn("missing key 'features'", ud.problems({"schema": 1}))


class UpdateScript(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = os.path.join(self.tmp.name, "app")
        os.makedirs(os.path.join(self.repo, "signal"))
        git(self.repo, "init", "-q")
        git(self.repo, "config", "user.email", "test@example.com")
        git(self.repo, "config", "user.name", "Test")
        self.data = os.path.join(self.repo, "signal", "signal-data.js")
        shutil.copy(TEMPLATE_DATA, self.data)
        with open(os.path.join(self.repo, "README.md"), "w") as fh:
            fh.write("app")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "one")

    def tearDown(self):
        self.tmp.cleanup()

    def run_script(self, *args):
        return subprocess.run([sys.executable, SCRIPT, self.data, *args], capture_output=True, text=True)

    def test_records_check_and_flags_missing_remote(self):
        r = self.run_script("--check", "passed", "--summary", "12 tests passed")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        d = ud.load(self.data)
        self.assertEqual(d["alerts"]["lastFullCheck"]["result"], "passed")
        self.assertEqual(d["alerts"]["lastFullCheck"]["summary"], "12 tests passed")
        self.assertEqual(d["alerts"]["remote"], "none")
        self.assertEqual(d["alerts"]["unpushedCommits"], 1)
        self.assertEqual(d["alerts"]["uncommittedFiles"], 0)  # read before the script saves the data file
        self.assertEqual(ud.problems(d), [])

    def test_counts_uncommitted_files(self):
        with open(os.path.join(self.repo, "new.txt"), "w") as fh:
            fh.write("x")
        self.assertEqual(self.run_script("--git-only").returncode, 0)
        self.assertEqual(ud.load(self.data)["alerts"]["uncommittedFiles"], 1)

    def test_counts_commits_not_on_the_remote(self):
        bare = os.path.join(self.tmp.name, "remote.git")
        subprocess.run(["git", "init", "-q", "--bare", bare], check=True)
        git(self.repo, "remote", "add", "origin", bare)
        git(self.repo, "push", "-q", "-u", "origin", "HEAD")
        with open(os.path.join(self.repo, "a.txt"), "w") as fh:
            fh.write("a")
        git(self.repo, "add", "a.txt")
        git(self.repo, "commit", "-q", "-m", "two")
        self.assertEqual(self.run_script("--git-only").returncode, 0)
        d = ud.load(self.data)
        self.assertEqual(d["alerts"]["unpushedCommits"], 1)
        self.assertTrue(d["alerts"]["remote"].startswith("origin/"))

    def test_own_data_commit_does_not_make_the_count_stale(self):
        # Push the work, refresh, commit only the data file: the recorded count must still be right.
        bare = os.path.join(self.tmp.name, "remote.git")
        subprocess.run(["git", "init", "-q", "--bare", bare], check=True)
        git(self.repo, "remote", "add", "origin", bare)
        git(self.repo, "push", "-q", "-u", "origin", "HEAD")
        self.assertEqual(self.run_script("--git-only").returncode, 0)
        git(self.repo, "commit", "-q", "-am", "dashboard")
        self.assertEqual(self.run_script("--git-only").returncode, 0)
        self.assertEqual(ud.load(self.data)["alerts"]["unpushedCommits"], 0)
        # Real work is still counted, even when the data file rides along in the same commit.
        with open(os.path.join(self.repo, "b.txt"), "w") as fh:
            fh.write("b")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "work and data")
        self.assertEqual(self.run_script("--git-only").returncode, 0)
        self.assertEqual(ud.load(self.data)["alerts"]["unpushedCommits"], 1)

    def test_data_file_does_not_count_as_uncommitted(self):
        with open(self.data, "a", encoding="utf-8") as fh:
            fh.write("\n")
        self.assertEqual(self.run_script("--git-only").returncode, 0)
        self.assertEqual(ud.load(self.data)["alerts"]["uncommittedFiles"], 0)

    def test_saved_file_matches_the_template_format(self):
        # The template is in exactly the form the script writes, and formatters are told to skip it.
        with open(TEMPLATE_DATA, encoding="utf-8") as fh:
            template = fh.read()
        self.assertEqual(self.run_script("--validate").returncode, 0)
        out = os.path.join(self.tmp.name, "out.js")
        ud.save(out, ud.load(TEMPLATE_DATA))
        with open(out, encoding="utf-8") as fh:
            self.assertEqual(fh.read(), template)
        header = template.split("window.SIGNAL_DATA", 1)[0]
        self.assertNotIn("{", header)
        self.assertNotIn("}", header)
        self.assertTrue(header.rstrip("\n").endswith("// prettier-ignore"))

    def test_validate_flag_fails_on_bad_data(self):
        with open(self.data, "w") as fh:
            fh.write('window.SIGNAL_DATA = {"schema": 1};\n')
        r = self.run_script("--validate")
        self.assertEqual(r.returncode, 1)
        self.assertIn("PROBLEMS", r.stdout)


if __name__ == "__main__":
    unittest.main()
