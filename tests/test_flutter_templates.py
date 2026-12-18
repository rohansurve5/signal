"""signal-flutter templates: each check in verify, release.sh and pre-push fails on bad input.

These run without Flutter: `flutter` and `dart` are stub scripts on PATH. The real build and the
Gradle guard are proven on a throwaway app by tools/prove_flutter_templates.py (see CHANGELOG).
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
import unittest

from helpers import ROOT, write

T = os.path.join(ROOT, "skills", "signal-flutter", "templates")
SECRET_RX = re.compile(r"grep -E '(\(\^\|/\)\(key\\\.properties[^']+)'")


def text(name):
    with open(os.path.join(T, name), encoding="utf-8") as fh:
        return fh.read()


STUB = """#!/bin/sh
# Stub for tests. Fails when the subcommand is listed in $STUB_FAIL.
case " $STUB_FAIL " in *" $1 "*) echo "stub: $1 failed"; exit 1;; esac
[ "$1" = "analyze" ] && echo "No issues found! (ran in 0.1s)"
[ "$1" = "test" ] && echo "00:01 +3: All tests passed!"
[ "$1" = "build" ] && echo "Signal release guard: passed for 1 artifact(s)" && echo "Built build/app/outputs/bundle/release/app-release.aab (1.0MB)"
exit 0
"""


class Static(unittest.TestCase):
    def test_shell_syntax(self):
        for name, shell in (("verify", "sh"), ("pre-push", "sh"), ("release.sh", "bash")):
            r = subprocess.run([shell, "-n", os.path.join(T, name)], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, (name, r.stderr))

    def test_scripts_are_executable(self):
        for name in ("verify", "pre-push", "release.sh"):
            self.assertTrue(os.access(os.path.join(T, name), os.X_OK), name)

    def test_secret_file_pattern_is_the_same_everywhere(self):
        found = {n: SECRET_RX.search(text(n)) for n in ("verify", "pre-push", "release.sh")}
        for name, m in found.items():
            self.assertIsNotNone(m, name)
        self.assertEqual(len({m.group(1) for m in found.values()}), 1, "secret patterns drifted apart")

    def test_guard_stamps_match_the_dart_stamp(self):
        guard, stamp = text("signal_release_guard.gradle"), text("build_stamp.dart")
        for s in ("SIGNAL_STAMP_PRODUCTION", "SIGNAL_STAMP_SANDBOX"):
            self.assertIn(f'"{s}"', guard)
            self.assertIn(f"'{s}'", stamp)
        self.assertIn("defaultValue: 'sandbox'", stamp)
        self.assertIn("appEnv == 'production'", stamp)

    def test_guard_names_every_refusal(self):
        guard = text("signal_release_guard.gradle")
        for msg in ("release has no signing config", "signed with the debug key", "keystore file is missing",
                    "keystore is inside the repository", "build type is debuggable", "R8 is off for release",
                    "test ad ID is in the release build", "marker (debug-only code)", "build stamp is SANDBOX",
                    "no build stamp found", "artifact was deleted"):
            self.assertIn(msg, guard)
        self.assertIn("ca-app-pub-3940256099942544", guard)
        self.assertNotRegex(guard, r"(?i)skipGuard|signal\.guard\.off|allowTestAds", "no off switch")

    def test_builds_are_production(self):
        self.assertIn("--dart-define=APP_ENV=production", text("verify"))
        release = text("release.sh")
        self.assertIn("--obfuscate --split-debug-info=", release)
        self.assertIn("--dart-define=APP_ENV=production", release)

    def test_coverage_is_reported_not_gated(self):
        verify = text("verify")
        self.assertIn("--coverage", verify)
        self.assertIn("reported, not gated", verify)
        code = "\n".join(l for l in verify.splitlines() if not l.lstrip().startswith("#"))
        self.assertNotRegex(code, r"(?i)min[_-]?coverage|fail[_-]under|threshold")

    def test_analysis_options_is_strict(self):
        body = text("analysis_options.yaml")
        self.assertIn("include: package:flutter_lints/flutter.yaml", body)
        for key in ("strict-casts: true", "strict-inference: true", "strict-raw-types: true",
                    "unawaited_futures: error"):
            self.assertIn(key, body)
        rule_lines = [l for l in body.splitlines() if not l.strip().startswith("#")]
        self.assertFalse([l for l in rule_lines if re.search(r":\s*(false|ignore|info)\b", l)], "rules switched off")


class Sandbox(unittest.TestCase):
    """A temp git repo with stub flutter/dart on PATH."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = os.path.join(self.tmp.name, "app")
        self.bin = os.path.join(self.tmp.name, "bin")
        os.makedirs(self.repo)
        for tool in ("flutter", "dart"):
            os.chmod(write(self.bin, tool, STUB), 0o755)
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.email", "t@example.com")
        self.git("config", "user.name", "t")
        write(self.repo, "pubspec.yaml", "name: app\nversion: 1.2.0+7\n")
        write(self.repo, "lib/main.dart", "void main() {}\n")
        for name, dst in (("verify", "verify"), ("release.sh", "tool/release.sh"), ("pre-push", ".githooks/pre-push")):
            os.makedirs(os.path.dirname(os.path.join(self.repo, dst)) or self.repo, exist_ok=True)
            shutil.copy(os.path.join(T, name), os.path.join(self.repo, dst))
            os.chmod(os.path.join(self.repo, dst), 0o755)

    def tearDown(self):
        self.tmp.cleanup()

    def git(self, *args):
        return subprocess.run(["git", "-C", self.repo, *args], capture_output=True, text=True, check=True)

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-qm", "x")

    def run_script(self, cmd, fail=""):
        env = {**os.environ, "PATH": self.bin + os.pathsep + os.environ["PATH"], "STUB_FAIL": fail}
        return subprocess.run(cmd, cwd=self.repo, capture_output=True, text=True, env=env)

    # ---- verify
    def test_verify_passes_when_every_step_passes(self):
        self.commit()
        r = self.run_script(["./verify"])
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("verify: PASSED", r.stdout)
        self.assertIn("tests: 3 passed", r.stdout)
        self.assertIn("(reported, not gated)", r.stdout)

    def test_verify_fails_on_a_tracked_secret(self):
        for secret in ("android/key.properties", "upload.jks", ".env", "keys/firebase-service-account.json"):
            with self.subTest(secret=secret):
                write(self.repo, secret, "x\n")
                self.git("add", "-f", secret)
                r = self.run_script(["./verify"])
                self.assertEqual(r.returncode, 1, r.stdout)
                self.assertIn("FAIL  secrets", r.stdout)
                self.assertIn("NOT RUN  release build", r.stdout)
                self.git("rm", "-q", "--cached", secret)

    def test_verify_allows_an_example_env_file(self):
        write(self.repo, ".env.example", "KEY=\n")
        self.commit()
        self.assertEqual(self.run_script(["./verify"]).returncode, 0)

    def test_verify_fails_when_each_tool_step_fails(self):
        self.commit()
        for step, label in (("format", "FAIL  format"), ("analyze", "FAIL  analyze"), ("test", "FAIL  tests")):
            with self.subTest(step=step):
                r = self.run_script(["./verify"], fail=step)
                self.assertEqual(r.returncode, 1, r.stdout)
                self.assertIn(label, r.stdout)
                self.assertIn("NOT RUN  release build", r.stdout)

    def test_verify_fails_when_the_release_build_is_refused(self):
        self.commit()
        r = self.run_script(["./verify"], fail="build")
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("FAIL  release build", r.stdout)

    # ---- release.sh pre-flight
    def test_release_preflight_lists_every_problem(self):
        write(self.repo, "dirty.txt", "x\n")
        self.git("checkout", "-q", "-b", "feature")
        r = self.run_script(["bash", "tool/release.sh"])
        self.assertEqual(r.returncode, 1, r.stdout)
        for msg in ("working tree is not clean", "Releases are cut from main", "has no upstream",
                    "no release notes at docs/release/1.2.0+7.md", "release guard is not applied",
                    "no build stamp in lib/", "release/ is not gitignored", "BUILD REFUSED (pre-flight)",
                    "No artifact was produced"):
            self.assertIn(msg, r.stdout)

    def test_release_refuses_a_build_number_that_did_not_go_up(self):
        write(self.repo, "docs/release/1.1.0+7.md", "old\n")
        write(self.repo, "docs/release/1.2.0+7.md", "new\n")
        self.commit()
        r = self.run_script(["bash", "tool/release.sh"])
        self.assertIn("build number 7 is not higher than an earlier release (7)", r.stdout)

    def test_release_refuses_a_version_without_build_number(self):
        write(self.repo, "pubspec.yaml", "name: app\nversion: 1.2.0\n")
        self.commit()
        r = self.run_script(["bash", "tool/release.sh"])
        self.assertIn("is not x.y.z+N", r.stdout)

    def test_release_preflight_passes_on_a_ready_repo(self):
        remote = os.path.join(self.tmp.name, "remote.git")
        subprocess.run(["git", "init", "-q", "--bare", remote], check=True)
        write(self.repo, ".gitignore", "/release/\n")
        write(self.repo, "docs/release/1.2.0+7.md", "notes\n")
        write(self.repo, "lib/build_stamp.dart", "const s = 'SIGNAL_STAMP_PRODUCTION';\n")
        write(self.repo, "android/app/build.gradle.kts", 'apply(from = "signal_release_guard.gradle")\n')
        shutil.copy(os.path.join(T, "signal_release_guard.gradle"), os.path.join(self.repo, "android", "app"))
        self.commit()
        self.git("remote", "add", "origin", remote)
        self.git("-c", "core.hooksPath=/dev/null", "push", "-q", "-u", "origin", "main")
        # The stub build makes no AAB, so the run must stop right after the build, refusing.
        r = self.run_script(["bash", "tool/release.sh"])
        self.assertNotIn("BUILD REFUSED (pre-flight)", r.stdout, r.stdout)
        self.assertIn("ok commit", r.stdout)
        self.assertIn("ok build number 7 is higher than every earlier release (0)", r.stdout)
        self.assertIn("no AAB at", r.stdout)
        self.assertEqual(r.returncode, 1)

    # ---- pre-push
    def test_pre_push_blocks_a_tracked_secret(self):
        write(self.repo, "android/key.properties", "storePassword=x\n")
        self.git("add", "-f", "android/key.properties")
        r = self.run_script([".githooks/pre-push"])
        self.assertEqual(r.returncode, 1)
        self.assertIn("push blocked", r.stdout)
        self.assertIn("android/key.properties", r.stdout)
        self.assertNotIn("storePassword=x", r.stdout, "never print secret contents")

    def test_pre_push_follows_verify(self):
        self.commit()
        self.assertEqual(self.run_script([".githooks/pre-push"]).returncode, 0)
        r = self.run_script([".githooks/pre-push"], fail="analyze")
        self.assertEqual(r.returncode, 1)
        self.assertIn("push blocked, because ./verify failed", r.stdout)


if __name__ == "__main__":
    unittest.main()
