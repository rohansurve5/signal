"""check_plan.py (app-planner): a good plan passes, and each rule fails on a plan that breaks it."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest

from helpers import ROOT, load, write

cp = load("skills/app-planner/scripts/check_plan.py", "check_plan")
SCRIPT = os.path.join(ROOT, "skills", "app-planner", "scripts", "check_plan.py")
REGISTRY = {"kit-passcode", "kit-history", "kit-settings"}


def plan(mvp=16, later=4, title="# App Plan: Demo Book (a simple cash book)", asked=None, tabs=5):
    """A small valid plan: `mvp` screens marked [MVP] and `later` roadmap screens."""
    m = [f"demo-core-s{i}" for i in range(mvp)]
    r = [f"demo-later-s{i}" for i in range(later)]
    tabs = m[:tabs]
    lines = [title, "", "**Product concept.** A demo.", "", "## Recipe facts", "- Market: test", "",
             "## Open questions", "- OPEN: languages", ""] + ([f"**Screens asked for:** {asked}", ""] if asked is not None else []) + [ "## Design system", "**Source:** DESIGN.md", "",
             "## Bottom-nav tab map", "", "| Tab | Icon | Shell |", "|---|---|---|"]
    lines += [f"| T{i} | dot | `{s}` |" for i, s in enumerate(tabs)]
    lines += ["", "## Phase 0: Scaffold", "", "No slugs.", "", "## Phase 1: Core", ""]
    lines += [f"- [MVP] `{s}` — Screen {s} — does one thing. States: empty, loading, error." for s in m]
    lines += ["", "*Running total: x.*", "", "## Phase 2: Later", ""]
    lines += [f"- `{s}` — Screen {s} — later thing." for s in r]
    lines += ["", "## MVP", ""] + [f"{i + 1}. `{s}` — Screen" for i, s in enumerate(m)]
    lines += ["", "## Roadmap", ""] + (["### Roadmap Phase 2 — Later things", "Why later: not needed to launch.",
              "- " + ", ".join(f"`{s}`" for s in r)] if r else ["None."]) + ["", "## Modules needed", "",
              "| Screen | Modules | Kit screen | Covers UI? | Notes |", "|---|---|---|---|---|"]
    lines += [f"| `{m[0]}` | PIN, biometric | `kit-passcode` | Partly | restyle |"] if m else []
    lines += [f"| `{s}` | CRUD, offline | — | No | new |" for s in m[1:]]
    lines += ["", "## Asset notes", "- painted", "", f"**Total: {mvp + later} screens across 2 phases. MVP: {mvp} screens.**"]
    return "\n".join(lines) + "\n"


class CheckPlan(unittest.TestCase):
    def problems(self, text, registry=REGISTRY):
        return cp.check(text, registry)[0]

    def expect(self, text, fragment, registry=REGISTRY):
        found = self.problems(text, registry)
        self.assertTrue(any(fragment in p for p in found), f"expected '{fragment}' in {found}")

    def test_good_plan_passes(self):
        self.assertEqual(self.problems(plan()), [])

    def test_mvp_too_small(self):
        self.expect(plan(mvp=14), "mvp: 14 screens")

    def test_mvp_too_big(self):
        self.expect(plan(mvp=26), "mvp: 26 screens")

    def test_invented_kit_slug(self):
        self.expect(plan().replace("`kit-passcode`", "`kit-made-up`"), "`kit-made-up` is not in the registry")

    def test_kit_slug_without_registry(self):
        self.expect(plan(), "no --registry to prove it", registry=None)

    def test_unknown_module(self):
        self.expect(plan().replace("PIN, biometric", "PIN, telepathy"), "unknown module")

    def test_mvp_screen_missing_from_modules(self):
        text = plan().replace("| `demo-core-s3` | CRUD, offline | — | No | new |\n", "")
        self.expect(text, "one row per MVP screen")

    def test_no_kit_must_be_no(self):
        text = plan().replace("| `demo-core-s3` | CRUD, offline | — | No |", "| `demo-core-s3` | CRUD, offline | — | Yes |")
        self.expect(text, "Covers UI must be No")

    def test_later_screen_missing_from_roadmap(self):
        self.expect(plan().replace(", `demo-later-s3`", ""), "missing from the roadmap")

    def test_mvp_screen_in_roadmap(self):
        self.expect(plan().replace("`demo-later-s3`", "`demo-later-s3`, `demo-core-s1`"), "MVP screens also in the roadmap")

    def test_roadmap_needs_why_later(self):
        self.expect(plan().replace("Why later: not needed to launch.", "Because."), "no 'Why later:' line")

    def test_mvp_list_must_match_marks(self):
        self.expect(plan().replace("1. `demo-core-s0` — Screen", "1. Screen"), "MVP list does not match")

    def test_four_tabs_pass(self):
        self.assertEqual(self.problems(plan(tabs=4)), [])

    def test_two_tabs_fail(self):
        self.expect(plan(tabs=2), "tab map has 2 rows (need 3-5)")

    def test_six_tabs_fail(self):
        self.expect(plan(tabs=6), "tab map has 6 rows")

    # The count the owner asked for in the brief replaces 15-25.
    def test_eight_screen_brief_passes(self):
        self.assertEqual(self.problems(plan(mvp=8, later=3, asked=8, tabs=4)), [])

    def test_eight_screen_brief_with_no_later_screens_passes(self):
        self.assertEqual(self.problems(plan(mvp=8, later=0, asked=8, tabs=4)), [])

    def test_eight_screens_without_a_brief_count_fail(self):
        self.expect(plan(mvp=8, later=3, tabs=4), "mvp: 8 screens marked [MVP] (need 15-25")

    def test_brief_count_mismatch_fails(self):
        self.expect(plan(mvp=9, later=2, asked=8, tabs=4), "9 screens marked [MVP] but the brief asked for 8")

    def test_cli_count_disagrees_with_plan_fails(self):
        found = cp.check(plan(mvp=8, later=0, asked=8, tabs=4), REGISTRY, screens_arg=10)[0]
        self.assertTrue(any("the brief asked for 10 screens but the plan says 8" in p for p in found), found)

    def test_cli_count_alone_is_used(self):
        self.assertEqual(cp.check(plan(mvp=8, later=0, tabs=4), REGISTRY, screens_arg=8)[0], [])

    def test_zero_screens_fail(self):
        found = self.problems(plan(mvp=0, later=0, asked=8, tabs=0))
        self.assertTrue(any("plan lists 0 screens" in p for p in found), found)
        self.assertTrue(any("0 screens marked [MVP] but the brief asked for 8" in p for p in found), found)

    def test_one_screen_brief_needs_no_tabs(self):
        self.assertEqual(self.problems(plan(mvp=1, later=0, asked=1, tabs=0)), [])

    def test_mvp_screen_without_states_fails(self):
        text = plan().replace("demo-core-s2 — does one thing. States: empty, loading, error.",
                              "demo-core-s2 — does one thing.")
        self.expect(text, "`demo-core-s2` spec does not name its empty, loading, error state(s)")

    def test_mvp_screen_missing_one_state_fails(self):
        text = plan().replace("demo-core-s2 — does one thing. States: empty, loading, error.",
                              "demo-core-s2 — does one thing. States: empty, error.")
        self.expect(text, "`demo-core-s2` spec does not name its loading state(s)")

    def test_bad_screen_line(self):
        self.expect(plan().replace("— Screen demo-core-s2 — does one thing.", ": no dashes"), "bad line format")

    def test_duplicate_slug(self):
        self.expect(plan().replace("`demo-later-s0` — Screen", "`demo-later-s1` — Screen"), "duplicate slugs")

    def test_getdesign_command_fails(self):
        self.expect(plan().replace("**Source:** DESIGN.md", "npx getdesign@latest add stripe"), "getdesign command")

    def test_open_design_section_passes(self):
        self.assertEqual(self.problems(plan().replace("**Source:** DESIGN.md", "OPEN — set by /signal:design")), [])

    def test_empty_design_section_fails(self):
        self.expect(plan().replace("**Source:** DESIGN.md", "Tokens later."), "needs a **Source:** line")

    def test_open_design_section_with_a_hex_fails(self):
        self.expect(plan().replace("**Source:** DESIGN.md", "OPEN — set by /signal:design\n- brand `#123ABC`"),
                    "OPEN but has a hex colour")

    def test_full_screen_intent_fails(self):
        self.expect(plan().replace("- painted", "- Request USE_FULL_SCREEN_INTENT for reminders"), "USE_FULL_SCREEN_INTENT")

    def test_full_screen_intent_ban_is_fine(self):
        self.assertEqual(self.problems(plan().replace("- painted", "- No USE_FULL_SCREEN_INTENT.")), [])

    def test_use_exact_alarm_fails(self):
        self.expect(plan().replace("- painted", "- Reminders use USE_EXACT_ALARM."), "requests USE_EXACT_ALARM")
        self.assertEqual(self.problems(plan().replace("- painted", "- Never USE_EXACT_ALARM.")), [])

    def test_schedule_exact_alarm_needs_reason_screen(self):
        text = plan().replace("- painted", "- Medicine reminders use SCHEDULE_EXACT_ALARM when the user grants it.")
        self.expect(text, "SCHEDULE_EXACT_ALARM needs the user's grant and an in-app reason screen")
        with_screen = text.replace("`demo-later-s0` — Screen demo-later-s0 — later thing.",
                                   "`demo-later-s0` — Exact Reminders — why we ask, then the user grants "
                                   "SCHEDULE_EXACT_ALARM in system settings; inexact if they say no.")
        self.assertEqual(self.problems(with_screen), [])

    def test_backup_is_a_module(self):
        self.assertEqual(self.problems(plan().replace("PIN, biometric", "backup, offline")), [])

    def test_health_app_needs_declaration(self):
        text = plan(title="# App Plan: Demo Steps (a fitness tracker)")
        self.expect(text, "Health apps declaration")
        self.assertEqual(self.problems(text.replace("- painted", "- Fill in the Health apps declaration.")), [])

    def test_tally_must_match(self):
        self.expect(plan().replace("**Total: 20 screens", "**Total: 21 screens"), "tally: says 21")

    def test_missing_section(self):
        self.expect(plan().replace("## Asset notes", "## Assets"), "missing '## Asset notes'")


class Cli(unittest.TestCase):
    def test_cli_exit_codes_and_list_slugs(self):
        with tempfile.TemporaryDirectory() as tmp:
            reg = write(tmp, "registry.json", json.dumps({"screens": [{"slug": s} for s in sorted(REGISTRY)]}))
            good = write(tmp, "good.md", plan())
            bad = write(tmp, "bad.md", plan(mvp=10))
            run = lambda *a: subprocess.run([sys.executable, SCRIPT, *a], capture_output=True, text=True)
            ok = run(good, "--registry", reg)
            self.assertEqual(ok.returncode, 0, ok.stdout)
            self.assertIn("check_plan: PASSED", ok.stdout)
            self.assertEqual(run(bad, "--registry", reg).returncode, 1)
            self.assertEqual(run("--list-slugs", reg).stdout.split(), sorted(REGISTRY))
            eight = write(tmp, "eight.md", plan(mvp=8, later=3, tabs=4))
            res = run(eight, "--registry", reg, "--screens", "8")
            self.assertEqual(res.returncode, 0, res.stdout)
            self.assertIn("8 MVP (asked for 8)", res.stdout)
            self.assertEqual(run(eight, "--registry", reg, "--screens", "9").returncode, 1)


if __name__ == "__main__":
    unittest.main()
