"""The repo is a plugin marketplace that lists this plugin, and the README one-message install matches it."""
from __future__ import annotations

import json
import os
import re
import subprocess
import unittest

from helpers import ROOT

PLUGIN_DIR = os.path.join(ROOT, ".claude-plugin")


class Marketplace(unittest.TestCase):
    def setUp(self):
        with open(os.path.join(PLUGIN_DIR, "marketplace.json"), encoding="utf-8") as fh:
            self.market = json.load(fh)
        with open(os.path.join(PLUGIN_DIR, "plugin.json"), encoding="utf-8") as fh:
            self.plugin = json.load(fh)

    def test_has_name_owner_and_plugins(self):
        for key in ("name", "owner", "plugins"):
            self.assertIn(key, self.market)
        self.assertTrue(self.market["owner"].get("name"))
        self.assertRegex(self.market["name"], r"^[a-z0-9]+(-[a-z0-9]+)*$")

    def test_lists_this_plugin_from_the_repo_root(self):
        entries = [p for p in self.market["plugins"] if p["name"] == self.plugin["name"]]
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["source"], "./")

    def test_no_second_version_to_drift(self):
        # plugin.json is the one place the version lives (the validator ties it to the CHANGELOG).
        for p in self.market["plugins"]:
            self.assertNotIn("version", p)

    def readme_message(self):
        with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as fh:
            readme = fh.read()
        m = re.search(r"## Install\n.*?```\n(Set up my laptop with Signal\..*?)```", readme, re.S)
        self.assertIsNotNone(m, "README ## Install has no one-message block")
        return m.group(1)

    def test_readme_message_adds_this_repo_as_the_marketplace(self):
        repo = re.search(r"claude plugin marketplace add (\S+)", self.readme_message())
        self.assertIsNotNone(repo)
        # The public repo is named after the marketplace (<owner>/<marketplace name>).
        self.assertEqual(repo.group(1).split("/")[-1], self.market["name"])
        out = subprocess.run(["git", "-C", ROOT, "remote", "get-url", "origin"], capture_output=True, text=True)
        # A clone of the public repo must match it exactly. The private backup repo has another name: skip there.
        if out.returncode == 0 and "github.com" in out.stdout and re.sub(r"(\.git)?/?$", "", out.stdout.strip()).endswith("/" + self.market["name"]):
            remote = re.sub(r"(\.git)?\s*$", "", out.stdout.split("github.com", 1)[1].lstrip(":/"))
            self.assertEqual(repo.group(1), remote)

    def test_readme_message_installs_this_plugin_from_this_marketplace(self):
        plugin_id = f"{self.plugin['name']}@{self.market['name']}"
        msg = self.readme_message()
        self.assertIn(f"claude plugin install {plugin_id}\n", msg)
        self.assertIn(f'"installPath" of {plugin_id}.', msg)
        self.assertIn("skills/setup/SKILL.md", msg)
        self.assertTrue(os.path.isfile(os.path.join(ROOT, "skills", "setup", "SKILL.md")))


if __name__ == "__main__":
    unittest.main()
