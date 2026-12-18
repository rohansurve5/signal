"""Tests for skills/setup/scripts/install_flutter.py, in a fake home only.

A tiny fake Flutter release (zip + release list, served as file:// URLs) stands in for the real
2 GB download. Every test uses a temporary HOME and a clean PATH: the real ~/.zprofile, ~/develop and
Flutter are never touched.
"""

import hashlib
import importlib.util
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SCRIPT = os.path.join(ROOT, "skills", "setup", "scripts", "install_flutter.py")
FAKE_FLUTTER = "#!/bin/sh\necho 'Flutter 9.9.9 • channel stable • fake'\n"
BROKEN_FLUTTER = "#!/bin/sh\necho 'first run failed'\nexit 1\n"


def load():
    spec = importlib.util.spec_from_file_location("install_flutter", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def make_release(folder, good_sha=True, script=FAKE_FLUTTER):
    """Fake release: flutter/bin/flutter + version file, and a releases JSON pointing at it."""
    zpath = os.path.join(folder, "flutter_macos_fake-stable.zip")
    with zipfile.ZipFile(zpath, "w") as z:
        info = zipfile.ZipInfo("flutter/bin/flutter")
        info.external_attr = (0o755 << 16)
        z.writestr(info, script)
        z.writestr("flutter/bin/cache/flutter.version.json",
                   json.dumps({"frameworkVersion": "9.9.9", "channel": "stable"}))
    sha = hashlib.sha256(open(zpath, "rb").read()).hexdigest() if good_sha else "0" * 64
    arch = "arm64" if platform.machine() == "arm64" else "x64"
    rel = {"base_url": "file://" + folder, "current_release": {"stable": "h1"},
           "releases": [{"hash": "h1", "channel": "stable", "version": "9.9.9", "dart_sdk_arch": arch,
                         "archive": os.path.basename(zpath), "sha256": sha}]}
    rpath = os.path.join(folder, "releases_macos.json")
    with open(rpath, "w") as fh:
        json.dump(rel, fh)
    return "file://" + rpath


@unittest.skipUnless(platform.system() == "Darwin", "Flutter install is macOS only for now")  # reason: installer is macOS-only (Windows not built yet)
class FakeHome(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="signal-fakehome-")
        self.home = os.path.join(self.tmp, "home")
        self.rel = os.path.join(self.tmp, "release")
        os.makedirs(self.home)
        os.makedirs(self.rel)

    def tearDown(self):
        shutil.rmtree(self.tmp)  # the test's own temp folder only

    def env(self, releases, home=None, lang="mr"):
        # SIGNAL_LANG fixes the student's language, so the real ~/signal-setup/choices.json never matters.
        return {"HOME": home or self.home, "PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "SHELL": "/bin/zsh",
                "LANG": "en_US.UTF-8", "SIGNAL_FLUTTER_RELEASES": releases, "SIGNAL_LANG": lang}

    def run_install(self, releases, *args, home=None, lang="mr"):
        return subprocess.run([sys.executable, SCRIPT, *args], env=self.env(releases, home, lang),
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=300)

    def zprofile(self):
        p = os.path.join(self.home, ".zprofile")
        return open(p).read() if os.path.exists(p) else None

    def test_full_flow_then_again_then_undo(self):
        with open(os.path.join(self.home, ".zprofile"), "w") as fh:
            fh.write("# my settings\nexport A=1\n")
        before = self.zprofile()
        p = self.run_install(make_release(self.rel))
        self.assertEqual(p.returncode, 0, p.stdout)
        flutter = os.path.join(self.home, "develop", "flutter", "bin", "flutter")
        self.assertTrue(os.access(flutter, os.X_OK))
        self.assertEqual(self.zprofile().count("Signal setup: Flutter PATH >>>"), 1)
        self.assertTrue(os.path.exists(os.path.join(self.home, ".zprofile.signal-backup")))
        # Good install: the downloaded zip is gone; the undo copy is in ~/signal-setup and the block points there.
        self.assertEqual(os.listdir(os.path.join(self.home, "signal-setup", "downloads")), [])
        copy = os.path.join(self.home, "signal-setup", "install_flutter.py")
        self.assertTrue(os.path.exists(copy))
        self.assertIn("Undo: python3 ~/signal-setup/install_flutter.py --undo", self.zprofile())
        # A fresh login shell in the fake home finds THIS flutter first.
        sh = subprocess.run(["/bin/zsh", "-l", "-c", "command -v flutter"], env=self.env(""),
                            stdout=subprocess.PIPE, text=True)
        self.assertEqual(sh.stdout.strip().splitlines()[-1], flutter)
        # The screen data: Flutter row ✓, install stage done.
        data = json.load(open(os.path.join(self.home, "signal-setup", "setup-check.json"), encoding="utf-8"))
        row = [r for r in data["rows"] if r["id"] == "flutter"][0]
        self.assertEqual((row["status"], row["version"]), ("ok", "9.9.9 · stable"))
        self.assertEqual(data["install"]["stage"], "done")
        # Again: ~/develop/flutter exists → stops, block still once.
        p2 = self.run_install(make_release(self.rel))
        self.assertEqual(p2.returncode, 4, p2.stdout)
        self.assertEqual(self.zprofile().count("Signal setup: Flutter PATH >>>"), 1)
        # Undo: file back exactly as before; Flutter folder left alone.
        u = subprocess.run([sys.executable, copy, "--undo"], env=self.env(""), stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, text=True, timeout=60)  # the copy, as the block says
        self.assertEqual(u.returncode, 0, u.stdout)
        self.assertEqual(self.zprofile(), before)
        self.assertTrue(os.path.exists(flutter))

    def test_checksum_mismatch_stops_and_removes_only_the_download(self):
        mine = os.path.join(self.home, "signal-setup", "downloads", "keep-me.txt")
        os.makedirs(os.path.dirname(mine))
        open(mine, "w").write("not ours to delete")
        p = self.run_install(make_release(self.rel, good_sha=False))
        self.assertEqual(p.returncode, 3, p.stdout)
        self.assertIn("checksum जुळत नाही", p.stdout)
        self.assertEqual(os.listdir(os.path.dirname(mine)), ["keep-me.txt"])
        self.assertTrue(os.path.exists(os.path.join(self.rel, "flutter_macos_fake-stable.zip")))
        self.assertFalse(os.path.exists(os.path.join(self.home, "develop")))
        self.assertIsNone(self.zprofile())

    def test_message_in_the_students_language(self):
        os.makedirs(os.path.join(self.home, "develop", "flutter"))  # already there: stops before any download
        for lang, words in (("mr", "आधीच आहे"), ("hi", "पहले से है. मैं उसे हाथ नहीं लगाऊँगा"),
                            ("en", "is already there. I won't touch it")):
            p = self.run_install("file:///nowhere", lang=lang)
            self.assertEqual(p.returncode, 4, p.stdout)
            self.assertIn(words, p.stdout)

    def test_zip_kept_when_first_run_fails(self):
        p = self.run_install(make_release(self.rel, script=BROKEN_FLUTTER))
        self.assertEqual(p.returncode, 3, p.stdout)
        self.assertIn("पहिला run नीट झाला नाही", p.stdout)
        self.assertEqual(os.listdir(os.path.join(self.home, "signal-setup", "downloads")),
                         ["flutter_macos_fake-stable.zip"])

    def test_space_in_home_stops(self):
        spaced = os.path.join(self.tmp, "my home")
        os.makedirs(spaced)
        p = self.run_install(make_release(self.rel), home=spaced)
        self.assertEqual(p.returncode, 2, p.stdout)
        self.assertIn("space", p.stdout)
        # Only the status file (Apple's Python also writes its own cache under Library/ on every run).
        self.assertEqual(sorted(x for x in os.listdir(spaced) if x != "Library"), ["signal-setup"])

    def test_existing_flutter_folder_is_not_touched(self):
        target = os.path.join(self.home, "develop", "flutter")
        os.makedirs(target)
        open(os.path.join(target, "mine.txt"), "w").write("x")
        p = self.run_install(make_release(self.rel))
        self.assertEqual(p.returncode, 4, p.stdout)
        self.assertEqual(os.listdir(target), ["mine.txt"])
        self.assertIsNone(self.zprofile())


class Block(unittest.TestCase):
    def setUp(self):
        self.m = load()
        self.tmp = tempfile.mkdtemp(prefix="signal-block-")
        self.old = os.environ.get("HOME")
        os.environ["HOME"] = self.tmp
        self.rc = os.path.join(self.tmp, ".zprofile")

    def tearDown(self):
        os.environ["HOME"] = self.old
        shutil.rmtree(self.tmp)

    def test_added_only_once(self):
        self.assertEqual(self.m.add_path_block(self.rc), "added")
        self.assertEqual(self.m.add_path_block(self.rc), "already")
        text = open(self.rc).read()
        self.assertEqual(text.count(self.m.START), 1)
        self.assertEqual(text.count(self.m.LINE), 1)

    def test_undo_restores_exactly(self):
        for original in ("export A=1\n", "export A=1", "\n\n# x\n", ""):
            with open(self.rc, "w") as fh:
                fh.write(original)
            for f in (self.rc + ".signal-backup", os.path.join(self.tmp, "signal-setup", "flutter-install.json")):
                if os.path.exists(f):
                    os.remove(f)  # test cleanup of its own files
            self.m.add_path_block(self.rc)
            self.assertEqual(self.m.remove_path_block(), "restored")
            self.assertEqual(open(self.rc).read(), original, repr(original))

    def test_undo_when_file_was_new_leaves_it_empty(self):
        self.m.add_path_block(self.rc)
        self.m.remove_path_block()
        self.assertEqual(open(self.rc).read(), "")

    def test_undo_after_student_edit_keeps_their_lines(self):
        with open(self.rc, "w") as fh:
            fh.write("export A=1\n")
        self.m.add_path_block(self.rc)
        with open(self.rc, "a") as fh:
            fh.write("export B=2\n")
        self.m.remove_path_block()
        self.assertEqual(open(self.rc).read(), "export A=1\nexport B=2\n")


class NeverChanges(unittest.TestCase):
    def test_no_sudo_brew_or_broad_delete(self):
        src = open(SCRIPT, encoding="utf-8").read()
        for bad in ('"sudo"', '"brew"', "rmtree", "shell=True", "rm -rf", "getpass"):
            self.assertNotIn(bad, src, bad)
        self.assertEqual(src.count("os.remove("), 1)  # only remove_own(): the broken download


if __name__ == "__main__":
    unittest.main()
