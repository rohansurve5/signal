"""check_diff.py: each quality-bar rule must fire on a real git diff, and stay quiet on clean work."""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest

from helpers import ROOT, load, write

cd = load("skills/signal-core/scripts/check_diff.py", "check_diff")
SCRIPT = os.path.join(ROOT, "skills", "signal-core", "scripts", "check_diff.py")


def git(repo, *args):
    subprocess.run(["git", "-C", repo, *args], check=True, capture_output=True, text=True)


class Repo(unittest.TestCase):
    """Each test starts with a committed baseline, then edits files and checks `git diff HEAD`."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = self.tmp.name
        git(self.repo, "init", "-q")
        git(self.repo, "config", "user.email", "test@example.com")
        git(self.repo, "config", "user.name", "Test")
        write(self.repo, "lib/price.ts", "export function total(a: number) {\n  return a;\n}\n")
        write(self.repo, "test/price_test.dart",
              "void main() {\n  test('a', () {\n    expect(1, 1);\n    expect(2, 2);\n  });\n}\n")
        write(self.repo, "tests/test_calc.py", "def test_x():\n    assert 1 == 1\n")
        write(self.repo, "jest.config.js", "module.exports = {\n  coverageThreshold: 80,\n};\n")
        write(self.repo, "analysis_options.yaml", "linter:\n  rules:\n    avoid_print: true\n")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "baseline")

    def tearDown(self):
        self.tmp.cleanup()

    def diff(self):
        text, _ = cd.git_diff("HEAD", self.repo)
        return cd.check(text)

    def whats(self, kind="violations"):
        return [v["what"] for v in self.diff()[kind]]

    def test_clean_change_passes(self):
        write(self.repo, "lib/price.ts", "export function total(a: number, b: number) {\n  return a + b;\n}\n")
        r = self.diff()
        self.assertEqual(r["violations"], [])
        self.assertEqual(r["warnings"], [])

    def test_ts_ignore_without_reason(self):
        write(self.repo, "lib/price.ts", "// @ts-ignore\nexport function total(a) {\n  return a;\n}\n")
        self.assertTrue(any("ts-ignore" in w for w in self.whats()))

    def test_ts_ignore_with_reason_is_allowed_but_listed(self):
        write(self.repo, "lib/price.ts",
              "// reason: upstream types are wrong, issue 123\n// @ts-ignore\nexport const x = 1;\n")
        r = self.diff()
        self.assertEqual(r["violations"], [])
        self.assertEqual(len(r["allowed"]), 1)

    def test_as_any(self):
        write(self.repo, "lib/price.ts", "export const total = (a: unknown) => (a as any).value;\n")
        self.assertTrue(any("TypeScript any" in w for w in self.whats()))

    def test_eslint_disable_with_native_explanation(self):
        write(self.repo, "lib/price.ts",
              "// eslint-disable-next-line no-console -- startup banner is intended\nconsole.log(1);\n")
        self.assertEqual(self.whats(), [])

    def test_skipped_dart_test(self):
        write(self.repo, "test/price_test.dart",
              "void main() {\n  test('a', () {\n    expect(1, 1);\n    expect(2, 2);\n  }, skip: true);\n}\n")
        self.assertTrue(any("skipped" in w for w in self.whats()))

    def test_focused_js_test(self):
        write(self.repo, "lib/price.test.ts", "it.only('runs alone', () => { expect(1).toBe(1); });\n")
        self.assertTrue(any("skipped or focused" in w for w in self.whats()))

    def test_pytest_skip(self):
        write(self.repo, "tests/test_calc.py",
              "import pytest\n\n@pytest.mark.skip\ndef test_x():\n    assert 1 == 1\n")
        self.assertTrue(any("skipped" in w for w in self.whats()))

    def test_removed_assertions(self):
        write(self.repo, "test/price_test.dart", "void main() {\n  test('a', () {\n    expect(1, 1);\n  });\n}\n")
        self.assertTrue(any("assertions removed (1 removed, 0 added)" in w for w in self.whats()))

    def test_replacing_an_assertion_is_fine(self):
        write(self.repo, "test/price_test.dart",
              "void main() {\n  test('a', () {\n    expect(1, 1);\n    expect(3, 3);\n  });\n}\n")
        self.assertEqual(self.whats(), [])

    def test_deleted_test_file(self):
        os.remove(os.path.join(self.repo, "tests", "test_calc.py"))
        self.assertIn("test file deleted", self.whats())

    def test_lowered_threshold(self):
        write(self.repo, "jest.config.js", "module.exports = {\n  coverageThreshold: 60,\n};\n")
        self.assertTrue(any("threshold lowered (80 -> 60)" in w for w in self.whats()))

    def test_raised_threshold_is_fine(self):
        write(self.repo, "jest.config.js", "module.exports = {\n  coverageThreshold: 90,\n};\n")
        self.assertEqual(self.whats(), [])

    def test_lint_rule_switched_off(self):
        write(self.repo, "analysis_options.yaml", "linter:\n  rules:\n    avoid_print: false\n")
        self.assertTrue(any("lint rule switched off" in w for w in self.whats()))

    def test_stub_is_a_warning_not_a_violation(self):
        write(self.repo, "lib/price.ts", "export function total(a: number) {\n  throw new Error('not implemented');\n}\n")
        r = self.diff()
        self.assertEqual(r["violations"], [])
        self.assertEqual(len(r["warnings"]), 1)

    def test_lowercase_todo_as_data_is_not_a_stub(self):
        write(self.repo, "lib/states.ts", "export const STATES = ['done', 'todo'];\n")
        self.assertEqual(self.diff()["warnings"], [])

    def test_uppercase_todo_is_a_stub(self):
        write(self.repo, "lib/states.ts", "// TODO: real states\nexport const STATES = [];\n")
        self.assertEqual(len(self.diff()["warnings"]), 1)

    def test_python_noqa_and_dart_ignore(self):
        write(self.repo, "tests/test_calc.py", "import os  # noqa\n\ndef test_x():\n    assert 1 == 1\n")
        write(self.repo, "lib/a.dart", "// ignore: avoid_print\nvoid f() => print(1);\n")
        whats = self.whats()
        self.assertTrue(any("noqa" in w for w in whats))
        self.assertTrue(any("dart ignore" in w for w in whats))

    def test_exclude_glob(self):
        write(self.repo, "lib/price.ts", "// @ts-ignore\nexport const x = 1;\n")
        text, _ = cd.git_diff("HEAD", self.repo)
        self.assertEqual(cd.check(text, excludes=["lib/*"])["violations"], [])

    def test_command_line_exit_codes(self):
        ok = subprocess.run([sys.executable, SCRIPT], cwd=self.repo, capture_output=True, text=True)
        self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)
        write(self.repo, "lib/price.ts", "// @ts-nocheck\nexport const x = 1;\n")
        bad = subprocess.run([sys.executable, SCRIPT], cwd=self.repo, capture_output=True, text=True)
        self.assertEqual(bad.returncode, 1)
        self.assertIn("VIOLATION", bad.stdout)

    def test_new_untracked_file_is_checked(self):
        write(self.repo, "lib/brand_new.ts", "// @ts-ignore\nexport const y = 2;\n")
        self.assertTrue(any("ts-ignore" in w for w in self.whats()))

    def test_base_auto_without_upstream_checks_whole_history(self):
        out = subprocess.run([sys.executable, SCRIPT, "--base", "auto"], cwd=self.repo,
                             capture_output=True, text=True)
        self.assertIn("the whole history", out.stdout)
        self.assertEqual(out.returncode, 0, out.stdout)


if __name__ == "__main__":
    unittest.main()
