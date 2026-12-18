"""detect_project.py: one test per fixture type, plus edge cases built in temp folders."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest

from helpers import FIXTURES, ROOT, load, write

detect = load("skills/signal-core/scripts/detect_project.py", "detect_project")
SCRIPT = os.path.join(ROOT, "skills", "signal-core", "scripts", "detect_project.py")


def run(name):
    return detect.decide(os.path.join(FIXTURES, name))


def comp(result, kind):
    return next(c for c in result["components"] if c["kind"] == kind)


class FixtureTypes(unittest.TestCase):
    def test_flutter_app(self):
        r = run("flutter-app")
        self.assertEqual(r["type"], "flutter")
        self.assertFalse(r["ask_owner"])
        d = comp(r, "flutter")["details"]
        self.assertEqual(d["state_management"], ["riverpod"])
        self.assertEqual(d["navigation"], ["go_router"])
        self.assertIn("drift", d["storage"])
        self.assertEqual(d["monetisation"], ["admob"])
        self.assertTrue(d["localisation"])
        self.assertEqual(d["version"], "1.2.0+5")

    def test_flutter_android_folder_is_not_a_separate_native_app(self):
        kinds = [c["kind"] for c in run("flutter-app")["components"]]
        self.assertNotIn("android-native", kinds)

    def test_flutter_plus_server_is_mixed_and_asks(self):
        r = run("flutter-web-mixed")
        self.assertEqual(r["type"], "mixed")
        self.assertTrue(r["ask_owner"])
        self.assertEqual(sorted(c["path"] for c in r["components"]), ["app", "server"])
        self.assertEqual(comp(r, "flutter")["details"]["state_management"], ["bloc"])
        self.assertEqual(comp(r, "web")["details"]["frameworks"], ["express"])
        self.assertIn("vercel", comp(r, "web")["details"]["deploy"])

    def test_nextjs(self):
        r = run("nextjs")
        self.assertEqual(r["type"], "web")
        d = comp(r, "web")["details"]
        self.assertIn("nextjs", d["frameworks"])
        self.assertEqual(d["framework_versions"]["nextjs"], "15.5.0")
        self.assertEqual(sorted(d["database"]), ["drizzle", "neon"])
        self.assertEqual(d["auth"], ["authjs"])
        self.assertEqual(d["package_manager"], "pnpm")
        self.assertEqual(d["language"], "typescript")
        self.assertIn("playwright", d["testing"])

    def test_fastapi(self):
        r = run("fastapi")
        self.assertEqual(r["type"], "web")
        d = comp(r, "web")["details"]
        self.assertEqual(d["frameworks"], ["fastapi"])
        self.assertEqual(d["package_manager"], "uv")
        self.assertEqual(d["testing"], ["pytest"])
        self.assertEqual(d["database"], ["postgres"])

    def test_hono_workers(self):
        r = run("hono-workers")
        self.assertEqual(r["type"], "web")
        d = comp(r, "web")["details"]
        self.assertEqual(d["frameworks"], ["hono"])
        self.assertEqual(d["deploy"], ["cloudflare-workers"])

    def test_kotlin_android(self):
        r = run("kotlin-android")
        self.assertEqual(r["type"], "android-native")
        d = comp(r, "android-native")["details"]
        self.assertEqual((d["language"], d["ui"]), ("kotlin", "compose"))
        self.assertEqual((d["minSdk"], d["targetSdk"]), (26, 36))
        self.assertEqual(len(r["components"]), 1, "app/ module must not count twice")

    def test_empty_folder(self):
        r = run("empty")  # holds only a hidden .gitkeep
        self.assertEqual(r["type"], "empty")
        self.assertTrue(r["ask_owner"])

    def test_conflicting_signals_in_one_folder(self):
        r = run("conflicting")
        self.assertEqual(r["type"], "unclear")
        self.assertIn("conflicting", r["reason"])
        self.assertTrue(r["ask_owner"])
        self.assertTrue(r["questions"])


class EdgeCases(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def test_truly_empty_temp_folder(self):
        self.assertEqual(detect.decide(self.dir)["type"], "empty")

    def test_files_without_manifest_is_unclear(self):
        write(self.dir, "notes.txt", "hello")
        r = detect.decide(self.dir)
        self.assertEqual(r["type"], "unclear")
        self.assertIn("no known project manifest", r["reason"])

    def test_broken_package_json_is_unclear(self):
        write(self.dir, "package.json", "{ not json")
        self.assertEqual(detect.decide(self.dir)["type"], "unclear")

    def test_node_without_framework_is_unclear(self):
        write(self.dir, "package.json", json.dumps({"name": "x", "dependencies": {"lodash": "1"}}))
        r = detect.decide(self.dir)
        self.assertEqual(r["type"], "unclear")
        self.assertIn("no recognised app framework", r["reason"])

    def test_python_without_framework_is_unclear(self):
        write(self.dir, "requirements.txt", "requests==2.32\n")
        self.assertEqual(detect.decide(self.dir)["type"], "unclear")

    def test_tooling_package_json_next_to_flutter_stays_flutter(self):
        write(self.dir, "pubspec.yaml", "name: a\ndependencies:\n  flutter:\n    sdk: flutter\n")
        write(self.dir, "package.json", json.dumps({"devDependencies": {"prettier": "3"}}))
        self.assertEqual(detect.decide(self.dir)["type"], "flutter")

    def test_dart_cli_package_is_not_flutter(self):
        write(self.dir, "pubspec.yaml", "name: tool\ndependencies:\n  args: ^2.0.0\n")
        self.assertEqual(detect.decide(self.dir)["type"], "unclear")

    def test_melos_workspace_of_flutter_packages(self):
        write(self.dir, "pubspec.yaml", "name: ws\nworkspace:\n  - packages/a\n")
        write(self.dir, "melos.yaml", "name: ws\n")
        for p in ("packages/a", "packages/b"):
            write(self.dir, p + "/pubspec.yaml", "name: x\ndependencies:\n  flutter:\n    sdk: flutter\n")
        r = detect.decide(self.dir)
        self.assertEqual(r["type"], "flutter")
        self.assertEqual(len([c for c in r["components"] if c["kind"] == "flutter"]), 2)

    def test_node_modules_and_hidden_dirs_are_ignored(self):
        write(self.dir, "package.json", json.dumps({"dependencies": {"next": "15", "react": "19"}}))
        write(self.dir, "node_modules/x/pubspec.yaml", "dependencies:\n  flutter:\n    sdk: flutter\n")
        write(self.dir, ".dart_tool/pubspec.yaml", "dependencies:\n  flutter:\n    sdk: flutter\n")
        self.assertEqual(detect.decide(self.dir)["type"], "web")


class ClaudeApps(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def test_fixture_app_with_declaration(self):
        r = detect.decide(os.path.join(FIXTURES, "claude-apps", "good"))
        self.assertEqual(r["type"], "claude-app")
        self.assertFalse(r["ask_owner"])
        d = comp(r, "claude-app")["details"]
        self.assertEqual(d["pages"], ["app.html"])
        self.assertEqual(d["declaration"], "capabilities.json")
        self.assertIn("mcp", d["capabilities"])
        self.assertTrue(d["desktop"])
        self.assertIn("claude-app", r["stack"])

    def test_single_page_without_declaration(self):
        write(self.dir, "tracker.html", '<script>const db = await claude.use("db");</script>')
        r = detect.decide(self.dir)
        self.assertEqual(r["type"], "claude-app")
        d = comp(r, "claude-app")["details"]
        self.assertIsNone(d["declaration"])
        self.assertEqual(d["capabilities"], ["db"])
        self.assertFalse(d["desktop"])

    def test_plain_html_is_not_a_claude_app(self):
        write(self.dir, "index.html", "<p>Hello</p><script>console.log('claude')</script>")
        self.assertEqual(detect.decide(self.dir)["type"], "unclear")

    def test_claude_use_only_in_an_html_comment_does_not_count(self):
        write(self.dir, "notes.html", '<!-- later: claude.use("db") --><p>Notes</p>')
        self.assertEqual(detect.decide(self.dir)["type"], "unclear")

    def test_claude_app_next_to_a_web_app_in_one_folder_is_a_conflict(self):
        write(self.dir, "package.json", json.dumps({"dependencies": {"next": "15", "react": "19"}}))
        write(self.dir, "app.html", '<script>claude.use("sample")</script>')
        r = detect.decide(self.dir)
        self.assertEqual(r["type"], "unclear")
        self.assertIn("claude-app", r["reason"])

    def test_claude_app_folder_beside_a_flutter_app_is_mixed(self):
        write(self.dir, "mobile/pubspec.yaml", "name: a\ndependencies:\n  flutter:\n    sdk: flutter\n")
        write(self.dir, "artifact/app.html", '<script>claude.use("db")</script>')
        r = detect.decide(self.dir)
        self.assertEqual(r["type"], "mixed")
        self.assertTrue(r["ask_owner"])


class CommandLine(unittest.TestCase):
    def test_prints_json_and_exit_codes(self):
        out = subprocess.run([sys.executable, SCRIPT, os.path.join(FIXTURES, "nextjs")],
                             capture_output=True, text=True)
        self.assertEqual(out.returncode, 0)
        self.assertEqual(json.loads(out.stdout)["type"], "web")
        bad = subprocess.run([sys.executable, SCRIPT, os.path.join(FIXTURES, "missing-folder")],
                             capture_output=True, text=True)
        self.assertEqual(bad.returncode, 2)


if __name__ == "__main__":
    unittest.main()
