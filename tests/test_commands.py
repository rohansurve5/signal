"""The 4 commands exist, take $ARGUMENTS, and /signal:setup and /signal:design read their skill by path.

A command and a skill with the same name share one slash name, and the command wins: "use the setup skill"
from inside commands/setup.md loads the command again, never the skill (seen in a real run, 2026-12-18).
So setup.md must read the skill's SKILL.md by path.
"""
from __future__ import annotations

import os
import re
import unittest

from helpers import ROOT

COMMANDS = os.path.join(ROOT, "commands")


def read(name):
    with open(os.path.join(COMMANDS, name), encoding="utf-8") as fh:
        return fh.read()


class Commands(unittest.TestCase):
    def test_four_commands_with_description_and_arguments(self):
        self.assertEqual(sorted(f for f in os.listdir(COMMANDS) if f.endswith(".md")),
                         ["design.md", "scan.md", "setup.md", "start.md"])
        for name in ("design.md", "scan.md", "setup.md", "start.md"):
            text = read(name)
            self.assertRegex(text, r"^---\ndescription: .+\nargument-hint: .+\n---\n", name)
            self.assertIn("$ARGUMENTS", text, name)

    def test_setup_reads_the_skill_by_path(self):
        text = read("setup.md")
        self.assertIn("${CLAUDE_PLUGIN_ROOT}/skills/setup/SKILL.md", text)
        self.assertNotRegex(text, r"[Uu]se the `setup` skill")
        self.assertTrue(os.path.isfile(os.path.join(ROOT, "skills", "setup", "SKILL.md")))

    def test_no_other_command_shares_a_skill_name(self):
        skills = set(os.listdir(os.path.join(ROOT, "skills")))
        for name in ("scan", "start", "design"):
            self.assertNotIn(name, skills)

    def test_design_reads_the_skill_by_path(self):
        text = read("design.md")
        self.assertIn("${CLAUDE_PLUGIN_ROOT}/skills/app-designer/SKILL.md", text)
        self.assertTrue(os.path.isfile(os.path.join(ROOT, "skills", "app-designer", "SKILL.md")))

    def test_start_routes_and_waits_for_yes(self):
        flat = " ".join(read("start.md").split())
        for skill in ("`app-planner`", "`app-designer`", "`/signal:design`", "`signal-core`", "`signal-flutter`",
                      "`basic-scan`"):
            self.assertIn(skill, flat)
        self.assertIn("stop until the owner says yes", flat)
        self.assertIn("Never guess", flat)
        self.assertIn("plan → `/signal:design` → build", flat)
        self.assertTrue(re.search(r"<rough-message>\n\$ARGUMENTS\n</rough-message>", read("start.md")))


if __name__ == "__main__":
    unittest.main()


class EmulatorFallback(unittest.TestCase):
    """No phone connected: the build and UI steps use the emulator on their own (start it if off)."""

    def read(self, rel):
        with open(os.path.join(ROOT, rel), encoding="utf-8") as fh:
            return fh.read()

    def test_flutter_rule_says_use_the_emulator_without_asking(self):
        text = self.read("skills/signal-flutter/SKILL.md")
        self.assertIn("No phone connected", text)
        self.assertIn("use the emulator on your own", text)

    def test_phone_testing_has_the_start_steps(self):
        text = self.read("skills/signal-flutter/references/phone-testing.md")
        for step in ("flutter emulators --launch", "sys.boot_completed", "setup_device.py emulator",
                     "flutter run -d <serial>"):
            self.assertIn(step, text)
