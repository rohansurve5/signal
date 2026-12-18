"""Tests for skills/setup/scripts/check_laptop.py.

Run: ./verify (or python3 -m unittest tests.test_check_laptop)
Nothing on the system is changed: fake cases use a temporary HOME and a PATH without flutter,
only inside the child process.
"""

import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SCRIPT = os.path.join(ROOT, "skills", "setup", "scripts", "check_laptop.py")
SCREEN = os.path.join(ROOT, "skills", "setup", "templates", "setup-screen.html")


def load():
    spec = importlib.util.spec_from_file_location("check_laptop", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run_fake(extra_env=None):
    """Run the script with an empty HOME and a PATH with no flutter / claude. Returns the JSON."""
    with tempfile.TemporaryDirectory() as tmp:
        # SHELL=/bin/sh: no login-shell lookup (a real Mac may have Homebrew flutter on every login PATH)
        env = {"HOME": tmp, "PATH": "/usr/bin:/bin", "LANG": "en_US.UTF-8", "SHELL": "/bin/sh"}
        env.update(extra_env or {})
        out = os.path.join(tmp, "out")
        p = subprocess.run([sys.executable, SCRIPT, "--out", out, "--no-screen"], env=env,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=300)
        assert p.returncode == 0, p.stdout
        with open(os.path.join(out, "setup-check.json"), encoding="utf-8") as fh:
            return {r["id"]: r for r in json.load(fh)["rows"]}, p.stdout


class FakeMissing(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows, cls.printed = run_fake()

    def test_flutter_missing_with_marathi_reason(self):
        r = self.rows["flutter"]
        self.assertEqual(r["status"], "missing")
        self.assertEqual(r["reason"], "Flutter नाही. मी स्वतः install करेन, तुम्हाला काही करायचं नाही.")
        self.assertIn("✗ Flutter SDK", self.printed)

    def test_sdk_rows_missing_in_empty_home(self):
        for rid in ("sdk", "cmdline", "licences", "accel", "avd", "signal"):
            self.assertEqual(self.rows[rid]["status"], "missing", rid)

    def test_every_row_has_status_version_reason(self):
        self.assertEqual(len(self.rows), 14)
        for r in self.rows.values():
            self.assertIn(r["status"], ("ok", "warning", "missing"))
            self.assertIn("version", r)
            self.assertTrue(re.search(r"[ऀ-ॿ]", r["reason"]), f"reason not Marathi: {r}")


class Units(unittest.TestCase):
    def setUp(self):
        self.m = load()

    def test_licences_parse(self):
        self.assertEqual(self.m.parse_licences("All SDK package licenses accepted."), ("ok", ""))
        self.assertEqual(self.m.parse_licences("1 of 8 SDK package license not accepted."), ("missing", "7/8"))
        self.assertEqual(self.m.parse_licences("3 of 7 SDK package licenses not accepted."), ("missing", "4/7"))
        self.assertEqual(self.m.parse_licences("Warning: no network"), ("unknown", ""))

    def test_refuses_changing_commands(self):
        for bad in (["sudo", "ls"], ["/bin/rm", "-rf", "x"], ["brew", "install", "x"], ["setx", "PATH", "x"]):
            with self.assertRaises(RuntimeError, msg=bad):
                self.m.run(bad)

    def test_disk_gate_owner_is_warning_student_is_missing(self):
        old = self.m.disk_need
        self.m.disk_need = lambda phone: (10 ** 9, 10 ** 9)  # more than any disk
        try:
            self.assertEqual(self.m.check_disk(owner=True)["status"], "warning")
            self.assertEqual(self.m.check_disk(owner=False)["status"], "missing")
        finally:
            self.m.disk_need = old


class PhoneGate(unittest.TestCase):
    def setUp(self):
        self.m = load()

    def test_need_by_answer(self):
        self.assertEqual(self.m.disk_need("yes"), (14, 8))   # real phone: Android 8 + Flutter 4 + download 2
        self.assertEqual(self.m.disk_need("no"), (22, 16))   # emulator: Android 16 + 4 + 2
        self.assertEqual(self.m.disk_need(None), (22, 16))   # not asked yet: the safe number

    def test_row_shows_the_right_number(self):
        old = self.m.shutil.disk_usage
        self.m.shutil.disk_usage = lambda p: type("U", (), {"free": 18 * self.m.GB})()
        try:
            yes, no = self.m.check_disk(False, "yes"), self.m.check_disk(False, "no")
            ask = self.m.check_disk(False, None)
        finally:
            self.m.shutil.disk_usage = old
        self.assertEqual((yes["status"], yes["need"]), ("ok", 14))
        self.assertIn("14 GB", yes["reason"])
        self.assertEqual((no["status"], no["need"]), ("missing", 22))
        self.assertIn("22 GB", no["reason"])
        self.assertIn("phone असेल तर 14 GB", ask["reason"])

    def test_answer_is_saved_and_reused(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = {"HOME": tmp, "PATH": "/usr/bin:/bin", "LANG": "en_US.UTF-8", "SHELL": "/bin/sh"}
            out = os.path.join(tmp, "out")
            def run(*a):
                subprocess.run([sys.executable, SCRIPT, "--out", out, "--no-screen", *a], env=env,
                               stdout=subprocess.DEVNULL, timeout=300, check=True)
                return json.load(open(os.path.join(out, "setup-check.json"), encoding="utf-8"))
            first = run()
            self.assertEqual((first["phone"], first["ask"]), (None, ["phone"]))
            run("--phone", "yes")
            again = run()
            self.assertEqual((again["phone"], again["ask"]), ("yes", []))
            self.assertEqual([r for r in again["rows"] if r["id"] == "disk"][0]["need"], 14)


class NeverChanges(unittest.TestCase):
    def test_source_has_no_changing_calls(self):
        with open(SCRIPT, encoding="utf-8") as fh:
            src = fh.read()
        for bad in ("rmtree", "os.remove", "os.unlink", "os.rename", "putenv", "os.environ[\"PATH\"] =",
                    "winreg", "| sudo", "shell=True"):
            self.assertNotIn(bad, src, bad)

    def test_screen_reads_script_not_fetch(self):
        with open(SCREEN, encoding="utf-8") as fh:
            html = fh.read()
        self.assertIn("setup-check.js", html)
        self.assertNotIn("fetch(", html)


if __name__ == "__main__":
    unittest.main()
