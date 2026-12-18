"""basic_scan.py (basic-scan skill): finds secrets without printing them, skips what it cannot run, and is read-only."""
from __future__ import annotations

import io
import os
import shutil
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout

from helpers import load, write

bs = load("skills/basic-scan/scripts/basic_scan.py", "basic_scan")

# Built from pieces so this test file never holds a real-looking key.
FAKE_GOOGLE_KEY = "AI" + "za" + "B" * 35
FAKE_PRIVATE_KEY = "-----BEGIN " + "RSA PRIVATE KEY-----"


def snapshot(root):
    out = {}
    for base, _, names in os.walk(root):
        for n in names:
            p = os.path.join(base, n)
            with open(p, "rb") as fh:
                out[os.path.relpath(p, root)] = fh.read()
    return out


class Secrets(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root)

    def test_clean_project_passes(self):
        write(self.root, "lib/main.dart", "void main() {}\n")
        self.assertEqual(bs.privacy_check(self.root)["status"], "PASS")

    def test_key_in_code_is_found_with_file_and_line_but_not_printed(self):
        write(self.root, "lib/api.dart", "// ok\nconst k = '" + FAKE_GOOGLE_KEY + "';\n")
        write(self.root, "server/key.txt", FAKE_PRIVATE_KEY + "\n")
        r = bs.privacy_check(self.root)
        self.assertEqual(r["status"], "FAIL")
        self.assertIn("lib/api.dart:2: API key or token", r["detail"])
        self.assertIn("server/key.txt:1: private key", r["detail"])
        self.assertNotIn(FAKE_GOOGLE_KEY, r["detail"])

    def test_key_files_are_flagged_but_env_example_is_fine(self):
        for rel in ("android/key.properties", "android/app/upload.jks", ".env", ".env.production"):
            write(self.root, rel, "x\n")
        write(self.root, ".env.example", "API_KEY=\n")
        hits = {f for f, _, _ in bs.secret_findings(self.root, bs.project_files(self.root))}
        self.assertEqual(hits, {"android/key.properties", "android/app/upload.jks", ".env", ".env.production"})

    def test_firebase_config_is_not_a_secret(self):
        write(self.root, "android/app/google-services.json", '{"current_key": "' + FAKE_GOOGLE_KEY + '"}\n')
        self.assertEqual(bs.privacy_check(self.root)["status"], "PASS")

    def test_build_folders_are_skipped(self):
        write(self.root, "build/out.txt", FAKE_PRIVATE_KEY + "\n")
        write(self.root, ".dart_tool/x.txt", FAKE_PRIVATE_KEY + "\n")
        self.assertEqual(bs.privacy_check(self.root)["status"], "PASS")

    def test_gitignored_files_are_not_scanned_in_a_git_repo(self):
        if not shutil.which("git"):
            self.skipTest("git not installed")
        subprocess.run(["git", "init", "-q", self.root], check=True)
        write(self.root, ".gitignore", "secret.txt\n")
        write(self.root, "secret.txt", FAKE_PRIVATE_KEY + "\n")
        self.assertEqual(bs.privacy_check(self.root)["status"], "PASS")


class Checks(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root)

    def test_not_flutter_skips_both_flutter_checks(self):
        r = bs.flutter_checks(self.root, "/usr/bin/flutter")
        self.assertEqual([c["status"] for c in r], ["SKIP", "SKIP"])
        self.assertIn("not a Flutter project", r[0]["detail"])

    def test_flutter_missing_points_to_setup(self):
        write(self.root, "pubspec.yaml", "name: x\n")
        r = bs.flutter_checks(self.root, None)
        self.assertEqual([c["status"] for c in r], ["SKIP", "SKIP"])
        self.assertIn("/signal:setup", r[0]["detail"])

    def test_not_git_skips_quality_bar(self):
        self.assertEqual(bs.quality_check(self.root)["status"], "SKIP")

    def test_verdict_fails_on_any_fail_and_scan_is_read_only(self):
        write(self.root, "a.txt", FAKE_PRIVATE_KEY + "\n")
        before = snapshot(self.root)
        r = bs.scan(self.root, None)
        self.assertEqual(r["verdict"], "FAILED")
        self.assertEqual(snapshot(self.root), before)
        with redirect_stdout(io.StringIO()) as out:
            code = bs.main([self.root])
        self.assertEqual(code, 1)
        self.assertIn("basic scan: FAILED", out.getvalue())

    def test_clean_folder_passes_with_skips(self):
        write(self.root, "notes.md", "hello\n")
        r = bs.scan(self.root, None)
        self.assertEqual(r["verdict"], "PASSED")
        self.assertEqual({c["status"] for c in r["checks"]}, {"SKIP", "PASS"})


if __name__ == "__main__":
    unittest.main()
