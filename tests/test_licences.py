"""Tests for skills/setup/scripts/licences.py: no "y" ever reaches an "Accept?" prompt without the
student's accept click (--student-accepted + the id on the card).

A fake licence tool (written to a temp folder) prints the same prompts as sdkmanager and logs every
answer it gets. It also prints a stray newline right after the review prompt: that is the real-world
case that once made the driver answer the review prompt twice, so the second "y" accepted a licence.
Nothing on the system is touched.
"""

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SCRIPT = os.path.join(ROOT, "skills", "setup", "scripts", "licences.py")

FAKE = r'''
import sys, os
log = open(os.environ["FAKE_LOG"], "a")
def ask(prompt, kind, lid=""):
    sys.stdout.write(prompt); sys.stdout.flush()
    if os.environ.get("FAKE_STRAY"):
        sys.stdout.write("\n"); sys.stdout.flush()   # the stray newline seen on the real tool
    ans = sys.stdin.readline().strip() or "N"
    log.write(f"{kind}:{lid}:{ans}\n"); log.flush()
    return ans.lower() == "y"
ids = ["lic-a", "lic-b"]
print(f"{len(ids)} of 8 SDK package licenses not accepted.")
if ask("Review licenses that have not been accepted (y/N)? ", "review"):
    for n, lid in enumerate(ids, 1):
        sys.stdout.write(f"\n{n}/{len(ids)}: License {lid}:\n---------------------------------------\n")
        sys.stdout.write(f"Terms for {lid}. By clicking to accept you agree.\n---------------------------------------\n")
        ok = ask("Accept? (y/N): ", "accept", lid)
    print("\nAll SDK package licenses accepted" if False else "\nDone")
'''


def load():
    spec = importlib.util.spec_from_file_location("licences", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class Driver(unittest.TestCase):
    def setUp(self):
        self.m = load()
        self.tmp = tempfile.TemporaryDirectory()
        self.fake = os.path.join(self.tmp.name, "fake_sdkmanager.py")
        with open(self.fake, "w") as fh:
            fh.write(FAKE)
        self.log = os.path.join(self.tmp.name, "answers.log")

    def tearDown(self):
        self.tmp.cleanup()

    def answers(self):
        if not os.path.exists(self.log):
            return []
        with open(self.log) as fh:
            return [line.strip() for line in fh if line.strip()]

    def run_fake(self, stray, **kw):
        env = dict(os.environ, FAKE_LOG=self.log, **({"FAKE_STRAY": "1"} if stray else {}))
        return self.m.drive([sys.executable, self.fake], env=env, timeout=30, **kw)

    def accepted(self):
        return [a for a in self.answers() if a.startswith("accept:") and a.endswith(":y")]

    def test_list_mode_never_accepts_even_with_stray_newline(self):
        for stray in (False, True):
            open(self.log, "w").close()
            r = self.run_fake(stray)
            self.assertEqual(self.accepted(), [], f"stray={stray}: {self.answers()}")
            self.assertEqual(sorted(r["texts"]), ["lic-a", "lic-b"])
            self.assertIn("review::y", self.answers())

    def test_ids_without_consent_still_never_accept(self):
        self.run_fake(True, allowed=["lic-a", "lic-b"], consent=False)
        self.assertEqual(self.accepted(), [])

    def test_consent_accepts_only_the_ids_on_the_card(self):
        self.run_fake(True, allowed=["lic-a"], consent=True)
        self.assertEqual(self.accepted(), ["accept:lic-a:y"])
        self.assertIn("accept:lic-b:n", self.answers())

    def test_each_prompt_answered_once(self):
        self.run_fake(True)
        self.assertEqual(len(self.answers()), 3, self.answers())  # 1 review + 2 accept prompts


class Cli(unittest.TestCase):
    def run_cli(self, *args, results=None):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "setup-check.json")
            if results is not None:
                with open(path, "w", encoding="utf-8") as fh:
                    json.dump(results, fh)
            env = {"HOME": tmp, "PATH": "/usr/bin:/bin"}
            return subprocess.run([sys.executable, SCRIPT, *args, "--results", path], env=env,
                                  stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=60)

    CARD = {"rows": [{"id": "licences", "pending": [{"id": "lic-a"}]}]}

    def test_accept_without_click_runs_nothing(self):
        p = self.run_cli("accept", "--ids", "lic-a", results=self.CARD)
        self.assertEqual(p.returncode, 3)
        self.assertIn("Nothing was run", p.stdout)

    def test_accept_id_not_on_card_runs_nothing(self):
        p = self.run_cli("accept", "--student-accepted", "--ids", "lic-z", results=self.CARD)
        self.assertEqual(p.returncode, 3)
        self.assertIn("not on the card", p.stdout)

    def test_accept_without_ids_runs_nothing(self):
        p = self.run_cli("accept", "--student-accepted", results=self.CARD)
        self.assertEqual(p.returncode, 3)


if __name__ == "__main__":
    unittest.main()
