"""routing-cases.md stays consistent with the skill: real files, full coverage, and each mode's must-load files."""
from __future__ import annotations

import os
import re
import unittest

from helpers import ROOT, SKILL

CASES = os.path.join(ROOT, "tests", "routing-cases.md")
MODES = {"Quick fix", "Build step", "Debug", "Release", "Audit", "Stop: ask owner", "Planner"}
MUST_LOAD = {
    "Quick fix": {"always-on", "quality-bar", "proof-gate"},
    "Build step": {"always-on", "git-safety", "proof-gate"},
    "Debug": {"always-on", "debugging", "quality-bar", "proof-gate"},
    "Release": {"release-basics", "monitoring", "human-steps", "git-safety", "proof-gate"},
    "Audit": {"project-detection", "quality-bar", "proof-gate"},
    "Stop: ask owner": {"project-detection"},
    "Planner": set(),
}
# Other Signal skills a case may require by name.
SKILLS = {d for d in os.listdir(os.path.join(ROOT, "skills")) if d != "signal-core"}
WORKING = ("Quick fix", "Build step", "Debug", "Release", "Audit")
RISKY = re.compile(r"payment|webhook|sign-in|login|column|table|subscription|invoice.*note", re.I)


def rows():
    with open(CASES, encoding="utf-8") as fh:
        lines = [l for l in fh if re.match(r"^\|\s*\d+\s*\|", l)]
    out = []
    for line in lines:
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        num, prompt, project, mode, refs = cells
        names = set() if refs in ("—", "-", "") else {r.strip() for r in refs.split(",")}
        out.append({"n": int(num), "prompt": prompt, "project": project, "mode": mode, "refs": names})
    return out


class RoutingCases(unittest.TestCase):
    def setUp(self):
        self.rows = rows()
        self.refs = {f[:-3] for f in os.listdir(os.path.join(SKILL, "references")) if f.endswith(".md")}

    def test_cases_are_numbered_in_order(self):
        self.assertGreaterEqual(len(self.rows), 20)
        self.assertEqual([r["n"] for r in self.rows], list(range(1, len(self.rows) + 1)))

    def test_modes_are_known_and_all_used(self):
        used = {r["mode"] for r in self.rows}
        self.assertTrue(used <= MODES, used - MODES)
        self.assertEqual(used, MODES)

    def test_every_named_reference_exists(self):
        for r in self.rows:
            self.assertTrue(r["refs"] <= self.refs | SKILLS, (r["n"], r["refs"] - self.refs - SKILLS))

    def test_every_reference_is_exercised(self):
        used = set().union(*(r["refs"] for r in self.rows))
        self.assertEqual(self.refs - used, set(), "references never routed to")

    def test_each_mode_loads_its_required_files(self):
        for r in self.rows:
            missing = MUST_LOAD[r["mode"]] - r["refs"]
            self.assertEqual(missing, set(), (r["n"], r["mode"], missing))

    def test_working_modes_load_the_base_set(self):
        base = {"always-on", "quality-bar", "proof-gate"}
        for r in self.rows:
            if r["mode"] in ("Quick fix", "Build step", "Debug", "Release", "Audit"):
                self.assertEqual(base - r["refs"], set(), (r["n"], r["mode"]))

    def test_risky_edits_get_fresh_eyes(self):
        for r in self.rows:
            if r["mode"] in ("Build step", "Debug") and RISKY.search(r["prompt"]):
                self.assertIn("fresh-eyes", r["refs"], (r["n"], r["prompt"]))

    def test_unclear_and_empty_projects_stop_unless_the_plan_is_in_the_prompt(self):
        for r in self.rows:
            plan_given = r["project"] == "empty" and re.search(r"plan.*\(pasted", r["prompt"], re.I)
            if r["project"] in ("unclear", "empty") and not plan_given:
                self.assertEqual(r["mode"], "Stop: ask owner", r["n"])
            if plan_given:
                self.assertEqual(r["mode"], "Build step", r["n"])
        self.assertTrue(any(r["project"] == "empty" and r["mode"] == "Build step" for r in self.rows))

    def test_a_pasted_plan_is_the_planners_plan(self):
        with open(os.path.join(SKILL, "SKILL.md"), encoding="utf-8") as fh:
            flat = " ".join(fh.read().split())
        self.assertIn("When the owner's prompt contains the plan, it is the Planner's plan.", flat)
        self.assertIn('with no "DRAFT" label', flat)

    def test_a_full_pasted_scope_is_the_yes(self):
        with open(os.path.join(SKILL, "SKILL.md"), encoding="utf-8") as fh:
            flat = " ".join(fh.read().split())
        with open(os.path.join(SKILL, "references", "scope-card.md"), encoding="utf-8") as fh:
            card = " ".join(fh.read().split())
        self.assertIn("If the pasted step lists the full scope, that is the yes", flat)
        self.assertIn("ask again only for anything beyond it", flat)
        self.assertIn("When the pasted step already lists the full scope, that is the yes.", card)
        scoped = [r for r in self.rows if re.search(r"\bScope:", r["prompt"])]
        self.assertTrue(scoped)
        for r in scoped:
            self.assertIn("scope-card", r["refs"], r["n"])

    def test_report_states_the_live_unpushed_count(self):
        with open(os.path.join(SKILL, "SKILL.md"), encoding="utf-8") as fh:
            flat = " ".join(fh.read().split())
        self.assertIn("The report states the live count from git", flat)
        self.assertIn("Commit the data file **on its own**", flat)

    def test_claude_apps_use_core_rules_only(self):
        # The public plugin ships no Claude-app security skill: no case may require one.
        claude = [r for r in self.rows if r["project"] == "claude-app"]
        self.assertGreaterEqual(len({r["mode"] for r in claude}), 5)
        for r in self.rows:
            self.assertNotIn("artifact-secure", r["refs"], r["n"])
        with open(os.path.join(SKILL, "SKILL.md"), encoding="utf-8") as fh:
            flat = " ".join(fh.read().split())
        self.assertIn("| `claude-app` |", flat)
        self.assertIn("This plugin has no Claude-app security check", flat)
        self.assertNotIn("artifact-secure", flat)

    def test_cases_match_the_router_table(self):
        with open(os.path.join(SKILL, "SKILL.md"), encoding="utf-8") as fh:
            skill = fh.read()
        for mode in ("Quick fix", "Build step", "Debug", "Release", "Audit"):
            self.assertIn(f"**{mode}**", skill, mode)


if __name__ == "__main__":
    unittest.main()
