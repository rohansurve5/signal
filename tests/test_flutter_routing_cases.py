"""routing-cases-flutter.md stays consistent with signal-flutter: real files, full coverage, and the rules it promises."""
from __future__ import annotations

import os
import re
import unittest

from helpers import ROOT

FLUTTER = os.path.join(ROOT, "skills", "signal-flutter")
CASES = os.path.join(ROOT, "tests", "routing-cases-flutter.md")
MODES = {"Quick fix", "Build step", "Debug", "Release", "Audit"}
RELEASE_SET = {"android-build-and-signing", "play-store-release", "crash-reporting", "auth-and-security"}
AUTH_TOPIC = re.compile(r"sign-in|sign in|login|OTP|token|PIN\b|password|secure storage|backup|secret|keystore|signing", re.I)
ANDROID_ONLY = {"android-build-and-signing", "play-store-release", "phone-testing"}


def rows():
    with open(CASES, encoding="utf-8") as fh:
        lines = [l for l in fh if re.match(r"^\|\s*\d+\s*\|", l)]
    out = []
    for line in lines:
        num, prompt, detected, mode, refs, rule = [c.strip() for c in line.strip().strip("|").split("|")]
        names = set() if refs in ("—", "-", "") else {r.strip() for r in refs.split(",")}
        out.append({"n": int(num), "prompt": prompt, "detected": detected, "mode": mode, "refs": names, "rule": rule})
    return out


class FlutterRoutingCases(unittest.TestCase):
    def setUp(self):
        self.rows = rows()
        self.refs = {f[:-3] for f in os.listdir(os.path.join(FLUTTER, "references")) if f.endswith(".md")}
        with open(os.path.join(FLUTTER, "SKILL.md"), encoding="utf-8") as fh:
            self.skill = fh.read()

    def test_cases_are_numbered_in_order(self):
        self.assertGreaterEqual(len(self.rows), 20)
        self.assertEqual([r["n"] for r in self.rows], list(range(1, len(self.rows) + 1)))

    def test_modes_are_core_modes_and_all_used(self):
        used = {r["mode"] for r in self.rows}
        self.assertEqual(used, MODES)

    def test_every_named_reference_exists(self):
        for r in self.rows:
            self.assertTrue(r["refs"] <= self.refs, (r["n"], r["refs"] - self.refs))

    def test_every_reference_is_exercised(self):
        used = set().union(*(r["refs"] for r in self.rows))
        self.assertEqual(self.refs - used, set(), "references never routed to")

    def test_every_case_states_a_rule(self):
        for r in self.rows:
            self.assertTrue(len(r["rule"]) > 10, r["n"])

    def test_flutter_releases_load_the_release_set(self):
        for r in self.rows:
            if r["mode"] == "Release" and r["detected"].startswith("flutter"):
                self.assertEqual(RELEASE_SET - r["refs"], set(), r["n"])

    def test_kotlin_apps_only_get_android_files(self):
        kotlin = [r for r in self.rows if r["detected"].startswith("android-native")]
        self.assertGreaterEqual(len(kotlin), 2)
        for r in kotlin:
            self.assertTrue(r["refs"] <= ANDROID_ONLY, (r["n"], r["refs"] - ANDROID_ONLY))
            if r["mode"] == "Release":
                self.assertEqual({"android-build-and-signing", "play-store-release"} - r["refs"], set(), r["n"])

    def test_flutter_build_and_debug_load_testing(self):
        for r in self.rows:
            if r["mode"] in ("Build step", "Debug") and r["detected"].startswith("flutter"):
                self.assertIn("testing", r["refs"], r["n"])

    def test_schema_changes_load_storage(self):
        for r in self.rows:
            if re.search(r"column|schema|migration|table\b", r["prompt"], re.I):
                self.assertIn("offline-and-storage", r["refs"], r["n"])

    def test_crash_reporting_comes_with_data_safety(self):
        for r in self.rows:
            if r["mode"] == "Build step" and re.search(r"crash report", r["prompt"], re.I):
                self.assertEqual({"crash-reporting", "play-store-release"} - r["refs"], set(), r["n"])

    def test_readonly_audit_never_edits(self):
        for r in self.rows:
            if re.search(r"don't change|read-only", r["prompt"], re.I):
                self.assertEqual(r["mode"], "Audit", r["n"])

    def test_auth_loads_on_release_or_for_auth_storage_secrets_only(self):
        for r in self.rows:
            if "auth-and-security" in r["refs"] and r["mode"] not in ("Release", "Audit"):
                self.assertRegex(r["prompt"], AUTH_TOPIC, r["n"])

    def test_notification_tasks_load_the_notifications_reference(self):
        hits = [r for r in self.rows if re.search(r"notification|push|alarm|background job", r["prompt"], re.I)]
        self.assertGreaterEqual(len(hits), 1)
        for r in hits:
            self.assertIn("notifications-and-background", r["refs"], r["n"])

    def test_router_has_one_loading_rule(self):
        flat = " ".join(self.skill.split())
        self.assertNotIn("one to three", flat)
        self.assertIn("every row below that matches the task, and only those", flat)
        self.assertIn("There is no count limit", flat)

    def test_auth_row_states_when_it_loads(self):
        flat = " ".join(self.skill.split())
        self.assertIn("**every Flutter Release** (the security pass). Otherwise only when", flat)

    def test_closed_test_is_treated_as_per_app(self):
        with open(os.path.join(FLUTTER, "references", "play-store-release.md"), encoding="utf-8") as fh:
            body = " ".join(fh.read().split())
        self.assertIn("**Rule: treat it as per app, to be safe.**", body)
        self.assertIn("per app is **Not verified**", body)

    def test_new_code_uses_current_apis_over_rule_one(self):
        flat = " ".join(self.skill.split())
        self.assertIn("New code uses current APIs; old code stays unless the owner asks.", flat)
        self.assertIn("hard rule 1 below wins for new code", flat)

    def test_golden_lock_needs_a_yes_in_chat_recorded_in_the_commit(self):
        with open(os.path.join(FLUTTER, "references", "testing.md"), encoding="utf-8") as fh:
            testing = " ".join(fh.read().split())
        flat = " ".join(self.skill.split())
        for text in (flat, testing):
            self.assertIn("explicit \"yes\" in the chat", text)
            self.assertIn("commit message records it", text.replace("**", ""))
        self.assertNotIn("approval flag", flat)
        case10 = [r for r in self.rows if r["n"] == 10][0]
        self.assertIn('"yes" in chat', case10["rule"])

    def test_detection_reruns_after_the_app_is_created(self):
        with open(os.path.join(ROOT, "skills", "signal-core", "SKILL.md"), encoding="utf-8") as fh:
            core = " ".join(fh.read().split())
        self.assertIn("Re-run detection right after the app is created", core)
        self.assertIn("Re-run core's detection right after the app is created", " ".join(self.skill.split()))

    def test_kotlin_apps_get_only_three_templates(self):
        flat = " ".join(self.skill.split())
        self.assertIn("A Kotlin app gets only three templates", flat)
        for name in ("signal_release_guard.gradle", "release.sh", "pre-push"):
            self.assertTrue(os.path.exists(os.path.join(FLUTTER, "templates", name)), name)
        part = flat.split("A Kotlin app gets only three templates", 1)[1].split("Not proven", 1)[0]
        self.assertIn("No `analysis_options.yaml`, `verify` or `build_stamp.dart`", part)

    def test_setup_step_creates_the_upload_key(self):
        flat = " ".join(self.skill.split())
        self.assertIn("The setup step's scope card lists creating the upload key outside the repo", flat)
        with open(os.path.join(FLUTTER, "references", "android-build-and-signing.md"), encoding="utf-8") as fh:
            signing = " ".join(fh.read().split())
        self.assertIn("On a new app, the setup step creates the upload key", signing)
        self.assertIn("`./verify` can't pass on day 1", signing)
        for r in self.rows:
            if re.search(r"upload key", r["prompt"], re.I):
                self.assertIn("android-build-and-signing", r["refs"], r["n"])

    def test_real_phone_for_phone_checks_and_releases(self):
        flat = " ".join(self.skill.split())
        self.assertIn("An emulator is fine for setup and UI steps. A real phone is required for phone checks "
                      "and before any release", flat.replace("**", ""))
        with open(os.path.join(FLUTTER, "references", "phone-testing.md"), encoding="utf-8") as fh:
            phone = " ".join(fh.read().split())
        self.assertIn("Don't report an emulator run as the phone check.", phone)
        emu = [r for r in self.rows if re.search(r"emulator", r["prompt"], re.I)]
        self.assertGreaterEqual(len(emu), 2)
        for r in emu:
            if r["mode"] == "Release":
                self.assertRegex(r["rule"], r"real phone.*ask", r["n"])

    def test_routine_first_run_needs_no_phone_testing(self):
        flat = " ".join(self.skill.split())
        self.assertIn("or a **routine first run** of a new app on the emulator", flat)
        for r in self.rows:
            if re.search(r"run the app on the emulator|first run", r["prompt"], re.I):
                self.assertNotIn("phone-testing", r["refs"], r["n"])

    def test_router_states_the_rules_these_cases_rely_on(self):
        for phrase in ("Rule #1: follow the app you are in", "**Never migrate**", "No legacy APIs in new code",
                       "same step", "Test logins never send a real OTP", "No Kotlin coding guide",
                       "Send for review", "report any phone setting change in the same message"):
            self.assertTrue(phrase in " ".join(self.skill.split()), phrase)


if __name__ == "__main__":
    unittest.main()
