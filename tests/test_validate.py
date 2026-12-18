"""tools/validate.py and tools/privacy_scan.py: the real repo passes, and every check fails on a broken copy."""
from __future__ import annotations

import json
import os
import shutil
import tempfile
import unittest

from helpers import ROOT, load, write

validate = load("tools/validate.py", "validate")
privacy = load("tools/privacy_scan.py", "privacy_scan")


def all_problems(root):
    return [p for _, problems in validate.run(root) for p in problems]


class RealRepo(unittest.TestCase):
    def test_this_repo_passes(self):
        self.assertEqual(all_problems(ROOT), [])

    def test_privacy_scan_is_clean(self):
        self.assertEqual(privacy.scan(ROOT), [])


class BrokenCopy(unittest.TestCase):
    """Copy the repo (without git, private docs and the gitignored .scratch/ folder of real app files), break one
    thing, expect that check to fail."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = os.path.join(self.tmp.name, "repo")
        shutil.copytree(ROOT, self.root, ignore=shutil.ignore_patterns(".git", "__pycache__", "docs", "HANDOFF.md", ".scratch"))
        self.skill = os.path.join(self.root, "skills", "signal-core")
        self.assertEqual(all_problems(self.root), [], "the clean copy must pass first")

    def tearDown(self):
        self.tmp.cleanup()

    def edit(self, rel, old, new):
        path = os.path.join(self.root, rel)
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        self.assertIn(old, text)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text.replace(old, new, 1))

    def expect(self, fragment):
        problems = all_problems(self.root)
        self.assertTrue(any(fragment in p for p in problems), f"expected '{fragment}' in {problems}")

    def test_name_must_match_folder(self):
        self.edit("skills/signal-core/SKILL.md", "name: signal-core", "name: signal-cor")
        self.expect("must match folder")

    def test_description_limit(self):
        self.edit("skills/signal-core/SKILL.md", "description: ", "description: " + "x" * 200)
        self.expect("keep <= 200")

    def test_unknown_frontmatter_field(self):
        self.edit("skills/signal-core/SKILL.md", "license: MIT", "license: MIT\nfavourite: blue")
        self.expect("frontmatter fields not allowed")

    def test_skill_line_limit(self):
        self.edit("skills/signal-core/SKILL.md", "## Hard rules", "\n" * 300 + "## Hard rules")
        self.expect("keep under 300")

    def test_missing_referenced_file(self):
        os.remove(os.path.join(self.skill, "references", "debugging.md"))
        self.expect("names missing file references/debugging.md")

    def test_orphan_reference(self):
        write(self.skill, "references/unused.md", "# nobody links here\n")
        self.expect("references/unused.md is never named in SKILL.md")

    def test_orphan_template(self):
        write(self.skill, "templates/stray.txt", "x\n")
        self.expect("templates/stray.txt is never named")

    def test_reference_line_limit(self):
        write(self.skill, "references/debugging.md", "line\n" * 201)
        self.expect("references/debugging.md has 201 lines")

    def test_claude_template_status_section(self):
        self.edit("skills/signal-core/templates/CLAUDE.md", "## Map", "## Current status\n\n## Map")
        self.expect("must not have a status section")

    def test_repo_claude_md_must_not_sit_at_the_plugin_root(self):
        shutil.move(os.path.join(self.root, ".claude", "CLAUDE.md"), os.path.join(self.root, "CLAUDE.md"))
        self.expect("CLAUDE.md at the plugin root")

    def test_repo_claude_md_status_section(self):
        self.edit(".claude/CLAUDE.md", "## Map", "## Current status\n\n## Map")
        self.expect(".claude/CLAUDE.md must not have a status section")

    def test_dashboard_must_stay_offline(self):
        self.edit("skills/signal-core/templates/dashboard.html", "<title>",
                  '<script src="https://cdn.example.com/x.js"></script><title>')
        self.expect("must not load anything from the network")

    def test_dogfood_dashboard_must_match_template(self):
        self.edit("signal/dashboard.html", "<title>", "<title>changed ")
        self.expect("differs from the template")

    def test_bad_dashboard_data(self):
        self.edit("signal/signal-data.js", '"schema": 1', '"schema": 2')
        self.expect("schema must be 1")

    def test_plugin_version_must_match_changelog(self):
        with open(os.path.join(self.root, ".claude-plugin", "plugin.json"), encoding="utf-8") as fh:
            current = json.load(fh)["version"]
        self.edit(".claude-plugin/plugin.json", f'"version": "{current}"', '"version": "9.9.9"')
        self.expect(f"CHANGELOG top version ({current}) != plugin.json (9.9.9)")

    def test_plugin_name(self):
        self.edit(".claude-plugin/plugin.json", '"name": "signal"', '"name": "signal-x"')
        self.expect("plugin name must be")

    def test_junk_file(self):
        write(self.root, "skills/.DS_Store", "x")
        self.expect("junk file")

    def test_hook_must_be_executable(self):
        os.chmod(os.path.join(self.root, "verify"), 0o644)
        self.expect("verify must be executable")

    def test_skill_template_script_must_be_executable(self):
        os.chmod(os.path.join(self.root, "skills", "signal-flutter", "templates", "release.sh"), 0o644)
        self.expect("skills/signal-flutter/templates/release.sh must be executable")

    def test_flutter_orphan_reference(self):
        write(os.path.join(self.root, "skills", "signal-flutter"), "references/unused.md", "# nobody\n")
        self.expect("signal-flutter: references/unused.md is never named in SKILL.md")

    def test_flutter_missing_template(self):
        os.remove(os.path.join(self.root, "skills", "signal-flutter", "templates", "build_stamp.dart"))
        self.expect("names missing file templates/build_stamp.dart")

    def test_repo_hook_must_match_template(self):
        self.edit(".githooks/pre-push", "Signal pre-push gate", "Edited gate")
        self.expect("differs from templates/pre-push")


class PrivacyPatterns(unittest.TestCase):
    """Private strings are assembled at run time so this file itself stays clean."""

    def scan_one(self, name, content):
        with tempfile.TemporaryDirectory() as tmp:
            write(tmp, name, content)
            return [label for _, _, label in privacy.scan(tmp)]

    def test_home_path(self):
        self.assertIn("home folder path", self.scan_one("a.md", "see /Us" + "ers/someone/app/x"))
        self.assertNotIn("home folder path", self.scan_one("b.md", "copy in /Us" + "ers/Shared/signal"))
        self.assertIn("home folder path", self.scan_one("c.md", "see /Us" + "ers/Sharedx/app/x"))

    def test_email_but_example_domain_is_fine(self):
        self.assertIn("email address", self.scan_one("a.md", "mail me: someone" + "@" + "mailhost.io"))
        self.assertEqual(self.scan_one("b.md", "test" + "@" + "example.com"), [])
        self.assertEqual(self.scan_one("c.md", "user" + "@" + "db.example.com"), [])

    def test_escaped_newline_before_a_decorator_is_not_an_email(self):
        # reason: the skip decorator below is test data for the privacy scan, not a skipped test
        self.assertEqual(self.scan_one("t.py", 'x = "import a\\n\\n' + '@' + 'pytest.mark.skip"'), [])

    def test_phone_numbers(self):
        self.assertIn("phone number", self.scan_one("a.md", "call +91 " + "98765" + " 43210"))
        self.assertIn("phone number", self.scan_one("b.md", "call " + "98765" + "43210 now"))

    def test_keys_and_db_urls(self):
        self.assertIn("API key or token", self.scan_one("a.py", "k = '" + "sk-" + "a" * 30 + "'"))
        self.assertIn("private key", self.scan_one("b.pem", "-----BEGIN " + "RSA PRIVATE KEY-----"))
        self.assertIn("database URL with password",
                      self.scan_one("c.env", "DATABASE_URL=postgres" + "://user:hunter2@db.example.com/x"))

    def test_hashed_private_term(self):
        term = "fire" + "panel"
        self.assertIn("private term", self.scan_one("a.md", "built for " + term))

    def test_public_identity_only_in_owner_files(self):
        who = "".join(["ro", "han"]) + " " + "".join(["su", "rve"])
        self.assertIn("private term", self.scan_one("notes.md", "by " + who))
        self.assertEqual(self.scan_one("README.md", "Made by " + who), [])

    def test_clean_text(self):
        self.assertEqual(self.scan_one("a.md", "Build step 3: offline invoices. Version 1.2.0+5."), [])


if __name__ == "__main__":
    unittest.main()
