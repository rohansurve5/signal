"""Tests for skills/setup/scripts/install_studio.py, in a fake home with a fake Applications folder.

A tiny fake "Android Studio.app" (ad-hoc signed, so `codesign --verify` passes) is packed into a real
.dmg with hdiutil, and a fake download page lists it with its SHA-256. The real /Applications, the real
Android Studio and the real SDK are never touched.
"""

import hashlib
import json
import os
import platform
import plistlib
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SCRIPT = os.path.join(ROOT, "skills", "setup", "scripts", "install_studio.py")
CHECK = os.path.join(ROOT, "skills", "setup", "scripts", "check_laptop.py")


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def make_app(folder):
    app = os.path.join(folder, "src", "Android Studio.app")
    os.makedirs(os.path.join(app, "Contents", "MacOS"))
    with open(os.path.join(app, "Contents", "Info.plist"), "wb") as fh:
        plistlib.dump({"CFBundleIdentifier": "test.signal.fakestudio", "CFBundleExecutable": "studio",
                       "CFBundleShortVersionString": "9.9", "CFBundlePackageType": "APPL"}, fh)
    exe = os.path.join(app, "Contents", "MacOS", "studio")
    with open(exe, "w") as fh:
        fh.write("#!/bin/sh\nexit 0\n")
    os.chmod(exe, 0o755)
    subprocess.run(["/usr/bin/codesign", "--force", "--sign", "-", app], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return os.path.dirname(app)


def make_dmg(folder):
    src = make_app(folder)
    dmg = os.path.join(folder, "android-studio-test-mac_arm.dmg")
    subprocess.run(["/usr/bin/hdiutil", "create", "-quiet", "-srcfolder", src, "-volname", "Android Studio",
                    "-format", "UDZO", "-ov", dmg], check=True)
    shutil.copyfile(dmg, os.path.join(folder, "android-studio-test-mac.dmg"))
    return dmg


def make_cmdline_zip(folder):
    z = os.path.join(folder, "commandlinetools-mac_arm64-1_latest.zip")
    with zipfile.ZipFile(z, "w") as zf:
        info = zipfile.ZipInfo("cmdline-tools/bin/sdkmanager")
        info.external_attr = (0o755 << 16)
        zf.writestr(info, "#!/bin/sh\nexit 0\n")
        zf.writestr("cmdline-tools/source.properties", "Pkg.Revision=99.0\n")
    shutil.copyfile(z, os.path.join(folder, "commandlinetools-mac_x86_64-1_latest.zip"))
    return z


def make_page(folder, dmg_sha=None, zip_sha=None):
    """A page shaped like developer.android.com/studio: link, size, then SHA-256 in a table row."""
    rows = []
    for name, size, s in (("android-studio-test-mac.dmg", "1.5 GB", dmg_sha),
                          ("android-studio-test-mac_arm.dmg", "1.5 GB", dmg_sha),
                          ("commandlinetools-mac_x86_64-1_latest.zip", "156.3 MB", zip_sha),
                          ("commandlinetools-mac_arm64-1_latest.zip", "156.1 MB", zip_sha)):
        url = "file://" + os.path.join(folder, name)
        rows.append(f'<tr><td><a href="{url}">{name}</a></td><td>{size}</td><td>{s or "0" * 64}</td></tr>')
    page = os.path.join(folder, "studio.html")
    with open(page, "w") as fh:
        fh.write("<html><table>" + "".join(rows) + "</table></html>")
    return "file://" + page


@unittest.skipUnless(platform.system() == "Darwin", "Android Studio install is macOS only")  # reason: hdiutil/codesign are macOS tools
class FakeStudio(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="signal-studio-")
        self.home = os.path.join(self.tmp, "home")
        self.apps = os.path.join(self.tmp, "Applications")
        self.rel = os.path.join(self.tmp, "release")
        for d in (self.home, self.apps, self.rel):
            os.makedirs(d)

    def tearDown(self):
        shutil.rmtree(self.tmp)  # the test's own temp folder only

    def env(self, page, lang="mr"):
        # SIGNAL_LANG fixes the student's language, so the real ~/signal-setup/choices.json never matters.
        return {"HOME": self.home, "PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "SHELL": "/bin/sh",
                "LANG": "en_US.UTF-8", "SIGNAL_STUDIO_PAGE": page, "SIGNAL_TEST_APPS_DIR": self.apps,
                "SIGNAL_LANG": lang}

    def run_step(self, page, *args, lang="mr"):
        return subprocess.run([sys.executable, SCRIPT, *args, "--apps-dir", self.apps], env=self.env(page, lang),
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=600)

    def downloads(self):
        d = os.path.join(self.home, "signal-setup", "downloads")
        return sorted(os.listdir(d)) if os.path.isdir(d) else []

    def state(self):
        with open(os.path.join(self.home, "signal-setup", "setup-check.json"), encoding="utf-8") as fh:
            return json.load(fh)

    def test_no_terms_click_runs_nothing(self):
        p = self.run_step("file:///nowhere", "install")
        self.assertEqual(p.returncode, 5, p.stdout)
        self.assertIn("Nothing was run", p.stdout)
        self.assertEqual(os.listdir(self.apps), [])
        self.assertFalse(os.path.exists(os.path.join(self.home, "signal-setup")))

    def test_install_copies_verifies_and_removes_dmg(self):
        dmg = make_dmg(self.rel)
        p = self.run_step(make_page(self.rel, dmg_sha=sha(dmg)), "install", "--student-accepted-terms")
        self.assertEqual(p.returncode, 0, p.stdout)
        app = os.path.join(self.apps, "Android Studio.app")
        v = subprocess.run(["/usr/bin/codesign", "--verify", "--deep", "--strict", app])
        self.assertEqual(v.returncode, 0)
        self.assertEqual(self.downloads(), [])  # the .dmg is gone after a good install
        self.assertEqual(self.state()["install"]["stage"], "wizard")
        left = [x for x in os.listdir(os.path.join(self.home, "signal-setup")) if x.startswith("mnt-")]
        self.assertEqual(left, [])  # mounted and detached cleanly
        # The checker sees the new app (fake Applications only).
        c = subprocess.run([sys.executable, CHECK, "--out", os.path.join(self.tmp, "chk"), "--no-screen"],
                           env=self.env(""), stdout=subprocess.PIPE, text=True, timeout=600)
        self.assertRegex(c.stdout, r"✓ Android Studio\s+9\.9")

    def test_existing_app_is_not_touched(self):
        os.makedirs(os.path.join(self.apps, "Android Studio.app", "mine"))
        p = self.run_step("file:///nowhere", "install", "--student-accepted-terms")
        self.assertEqual(p.returncode, 4, p.stdout)
        self.assertEqual(os.listdir(os.path.join(self.apps, "Android Studio.app")), ["mine"])

    def test_message_in_the_students_language(self):
        os.makedirs(os.path.join(self.apps, "Android Studio.app"))  # already there: stops before any download
        for lang, words in (("mr", "Android Studio आधीच आहे"), ("hi", "Android Studio पहले से है"),
                            ("en", "Android Studio is already there")):
            p = self.run_step("file:///nowhere", "install", "--student-accepted-terms", lang=lang)
            self.assertEqual(p.returncode, 4, p.stdout)
            self.assertIn(words, p.stdout)

    def test_checksum_mismatch_stops_and_removes_only_the_download(self):
        make_dmg(self.rel)
        p = self.run_step(make_page(self.rel, dmg_sha="f" * 64), "install", "--student-accepted-terms")
        self.assertEqual(p.returncode, 3, p.stdout)
        self.assertIn("checksum जुळत नाही", p.stdout)
        self.assertEqual(self.downloads(), [])
        self.assertEqual(os.listdir(self.apps), [])
        self.assertTrue(os.path.exists(os.path.join(self.rel, "android-studio-test-mac_arm.dmg")))

    def test_after_wizard_waits_for_the_sdk(self):
        p = self.run_step("file:///nowhere", "after-wizard")
        self.assertEqual(p.returncode, 6, p.stdout)
        self.assertIn("Setup Wizard", p.stdout)

    def test_after_wizard_adds_cmdline_tools(self):
        sdk = os.path.join(self.home, "Library", "Android", "sdk")
        os.makedirs(os.path.join(sdk, "platforms", "android-36"))
        os.makedirs(os.path.join(sdk, "platform-tools"))
        z = make_cmdline_zip(self.rel)
        p = self.run_step(make_page(self.rel, zip_sha=sha(z)), "after-wizard")
        self.assertEqual(p.returncode, 0, p.stdout)
        self.assertTrue(os.access(os.path.join(sdk, "cmdline-tools", "latest", "bin", "sdkmanager"), os.X_OK))
        self.assertEqual(os.listdir(os.path.join(sdk, "cmdline-tools")), ["latest"])  # no temp folder left
        self.assertEqual(self.downloads(), [])
        rows = {r["id"]: r for r in self.state()["rows"]}
        self.assertEqual((rows["sdk"]["status"], rows["cmdline"]["status"]), ("ok", "ok"))
        self.assertEqual(rows["cmdline"]["version"], "99.0")
        self.assertEqual(self.state()["install"]["stage"], "done")

    def test_after_wizard_never_overwrites_an_odd_cmdline_folder(self):
        sdk = os.path.join(self.home, "Library", "Android", "sdk")
        os.makedirs(os.path.join(sdk, "platforms", "android-36"))
        os.makedirs(os.path.join(sdk, "cmdline-tools", "latest", "mine"))
        p = self.run_step("file:///nowhere", "after-wizard")
        self.assertEqual(p.returncode, 4, p.stdout)
        self.assertEqual(os.listdir(os.path.join(sdk, "cmdline-tools", "latest")), ["mine"])


class Parse(unittest.TestCase):
    def test_parse_real_shape(self):
        sys.path.insert(0, os.path.dirname(SCRIPT))
        import install_studio as s
        html = ('<td><a href="https://x/y/android-studio-a-mac_arm.dmg">android-studio-a-mac_arm.dmg</a></td>'
                '<td>1.5 GB</td><td>' + "a" * 64 + '</td>'
                '<td><a href="https://x/y/android-studio-a-mac.dmg">android-studio-a-mac.dmg</a></td>'
                '<td>1.5 GB</td><td>' + "b" * 64 + '</td>')
        found = s.parse_page(html)
        self.assertEqual(found["android-studio-a-mac_arm.dmg"], ("https://x/y/android-studio-a-mac_arm.dmg", "a" * 64))
        self.assertEqual(found["android-studio-a-mac.dmg"][1], "b" * 64)


if __name__ == "__main__":
    unittest.main()
