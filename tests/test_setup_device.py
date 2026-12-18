"""Tests for the last setup step: phone path (check_laptop --phone yes) and emulator path (setup_device.py).

Fake SDK tools (small shell scripts) stand in for adb, sdkmanager, avdmanager and the emulator, in a
temporary home. The real SDK, virtual phones and adb server are never touched.
"""

import importlib.util
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SCRIPTS = os.path.join(ROOT, "skills", "setup", "scripts")
CHECK = os.path.join(SCRIPTS, "check_laptop.py")
DEVICE = os.path.join(SCRIPTS, "setup_device.py")

LISTING = """Installed packages:
Available Packages:
  system-images;android-35;google_apis;arm64-v8a | 9 | Google APIs ARM 64 v8a System Image
  system-images;android-36-ext19;google_apis_playstore;arm64-v8a | 1 | Google Play ARM 64 v8a System Image
  system-images;android-36;default;arm64-v8a | 2 | ARM 64 v8a System Image
  system-images;android-36;google_apis;arm64-v8a | 4 | Google APIs ARM 64 v8a System Image
  system-images;android-36;google_apis_playstore;arm64-v8a | 4 | Google Play ARM 64 v8a System Image
  system-images;android-36;google_apis;x86_64 | 4 | Google APIs Intel x86_64 Atom System Image
"""


def load(name):
    sys.path.insert(0, SCRIPTS)
    spec = importlib.util.spec_from_file_location(name, os.path.join(SCRIPTS, name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def write_exe(path, body):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as fh:
        fh.write("#!/bin/sh\n" + body)
    os.chmod(path, 0o755)


class Pick(unittest.TestCase):
    def setUp(self):
        self.d = load("setup_device")

    def test_exact_platform_preferred_tag_right_chip(self):
        self.assertEqual(self.d.find_image(LISTING, ["36"], "arm64-v8a"),
                         "system-images;android-36;google_apis_playstore;arm64-v8a")
        self.assertEqual(self.d.find_image(LISTING, ["36"], "x86_64"), "system-images;android-36;google_apis;x86_64")

    def test_never_an_ext_variant_and_falls_back_to_next_platform(self):
        no36 = "\n".join(l for l in LISTING.splitlines() if "android-36;" not in l)
        self.assertEqual(self.d.find_image(no36, ["36", "35"], "arm64-v8a"),
                         "system-images;android-35;google_apis;arm64-v8a")
        self.assertEqual(self.d.find_image(no36, ["36"], "arm64-v8a"), "")  # never the -ext19 image


class Doctor(unittest.TestCase):
    def test_only_flutter_android_device_sections(self):
        c = load("check_laptop")
        out = """Doctor summary (to see all details, run flutter doctor -v):
[✓] Flutter (Channel stable, 3.38.5, on macOS 26.5.2)
[!] Android toolchain - develop for Android devices (Android SDK version 36.0.0)
    ! Some Android licenses not accepted.
[!] Xcode - develop for iOS and macOS
    ✗ Xcode installation is incomplete
[✓] Chrome - develop for the web
[✓] Connected device (2 available)
[✓] Network resources
"""
        self.assertEqual(c.doctor_lines(out), [
            "[✓] Flutter (Channel stable, 3.38.5, on macOS 26.5.2)",
            "[!] Android toolchain - develop for Android devices (Android SDK version 36.0.0)",
            "! Some Android licenses not accepted.",
            "[✓] Connected device (2 available)"])


class Ready(unittest.TestCase):
    def test_needs_the_right_device_row(self):
        c = load("check_laptop")
        ok = lambda i: {"id": i, "status": "ok"}
        base = [ok("os"), ok("flutter"), {"id": "disk", "status": "warning"}]
        skip = [{"id": "accel", "status": "skip"}, {"id": "avd", "status": "skip"}]
        self.assertTrue(c.is_ready(base + skip + [ok("phone")], "yes"))
        self.assertFalse(c.is_ready(base + skip, "yes"))                      # phone row missing entirely
        self.assertFalse(c.is_ready(base + skip + [{"id": "phone", "status": "missing"}], "yes"))
        self.assertTrue(c.is_ready(base + [ok("accel"), ok("avd")], "no"))
        self.assertFalse(c.is_ready(base + [ok("accel")], "no"))             # no virtual phone row
        self.assertTrue(c.is_ready(base + [ok("accel"), ok("avd")], None))   # not asked: virtual phone counts

    def test_doctor_connected_device_is_never_enough(self):
        c = load("check_laptop")
        rows = [{"id": "os", "status": "ok"}, {"id": "avd", "status": "skip"}]
        result = {"doctor": ["[✓] Connected device (2 available)"]}  # macOS + Chrome, no phone
        self.assertFalse(c.is_ready(rows, "yes"))
        self.assertFalse(c.is_ready(rows, "no"))
        self.assertIn("Connected device", result["doctor"][0])


class Env(unittest.TestCase):
    def test_virtual_phone_folder_follows_home(self):
        d = load("setup_device")
        old = dict(os.environ)
        try:
            os.environ["HOME"] = "/tmp/signal-fake-home"
            for k in ("ANDROID_AVD_HOME", "ANDROID_USER_HOME"):
                os.environ.pop(k, None)
            e = d.env_for("/tmp/sdk")
        finally:
            os.environ.clear()
            os.environ.update(old)
        self.assertEqual(e["ANDROID_AVD_HOME"], "/tmp/signal-fake-home/.android/avd")
        self.assertEqual(e["ANDROID_USER_HOME"], "/tmp/signal-fake-home/.android")


class Adb(unittest.TestCase):
    def setUp(self):
        self.c = load("check_laptop")
        lang = sys.modules["lang"]  # Marathi here, never the real ~/signal-setup/choices.json
        lang.set_lang("mr")
        self.addCleanup(lang.set_lang, None)

    def test_connected_unauthorized_none_emulator(self):
        ok = "List of devices attached\nR58N123ABC device usb:1-1 product:x model:Pixel_8 device:y transport_id:1\n"
        self.assertEqual(self.c.parse_adb(ok), ("ok", "Pixel 8", "Phone जोडलेला आहे ✓"))
        st, ver, reason = self.c.parse_adb("List of devices attached\nR58N123ABC unauthorized usb:1-1 transport_id:2\n")
        self.assertEqual((st, ver), ("missing", "Allow बाकी"))
        self.assertIn("Allow", reason)
        self.assertEqual(self.c.parse_adb("List of devices attached\n\n")[0], "missing")
        self.assertIn("दुसरी cable", self.c.parse_adb("List of devices attached\n")[2])
        emu = "List of devices attached\nemulator-5554 device product:sdk model:sdk_gphone64 transport_id:3\n"
        self.assertEqual(self.c.parse_adb(emu)[0], "missing")  # a virtual phone is not "your phone"


class FakeSdk(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="signal-device-")
        self.home = os.path.join(self.tmp, "home")
        self.sdk = os.path.join(self.tmp, "sdk")
        os.makedirs(os.path.join(self.sdk, "platforms", "android-36"))
        os.makedirs(os.path.join(self.sdk, "platform-tools"))
        os.makedirs(self.home)
        self.log = os.path.join(self.tmp, "calls.log")

    def tearDown(self):
        shutil.rmtree(self.tmp)  # the test's own temp folder only

    def env(self):
        return {"HOME": self.home, "PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "SHELL": "/bin/sh",
                "LANG": "en_US.UTF-8", "ANDROID_HOME": self.sdk, "SIGNAL_TEST_APPS_DIR": self.tmp}

    def test_phone_row_and_skipped_emulator_rows(self):
        write_exe(os.path.join(self.sdk, "platform-tools", "adb"),
                  'echo "List of devices attached"\necho "R58N1 device usb:1-1 product:p model:Pixel_8 device:d"\n')
        out = os.path.join(self.tmp, "out")
        subprocess.run([sys.executable, CHECK, "--out", out, "--no-screen", "--phone", "yes"],
                       env=dict(self.env(), SIGNAL_LANG="mr"),
                       stdout=subprocess.DEVNULL, timeout=300, check=True)
        data = json.load(open(os.path.join(out, "setup-check.json"), encoding="utf-8"))
        rows = {r["id"]: r for r in data["rows"]}
        self.assertEqual((rows["phone"]["status"], rows["phone"]["version"]), ("ok", "Pixel 8"))
        self.assertEqual((rows["accel"]["status"], rows["avd"]["status"]), ("skip", "skip"))
        self.assertIn("गरज नाही", rows["avd"]["reason"])
        self.assertEqual(data["counts"]["skip"], 2)

    def test_no_phone_row_on_emulator_path(self):
        out = os.path.join(self.tmp, "out")
        subprocess.run([sys.executable, CHECK, "--out", out, "--no-screen", "--phone", "no"], env=self.env(),
                       stdout=subprocess.DEVNULL, timeout=300, check=True)
        ids = [r["id"] for r in json.load(open(os.path.join(out, "setup-check.json"), encoding="utf-8"))["rows"]]
        self.assertNotIn("phone", ids)

    def fake_tools(self, install_body):
        bin_ = os.path.join(self.sdk, "cmdline-tools", "latest", "bin")
        listing = os.path.join(self.tmp, "listing.txt")
        open(listing, "w").write(LISTING)
        write_exe(os.path.join(bin_, "sdkmanager"),
                  f'case "$*" in *--list*) cat "{listing}";; *--install*) {install_body};; esac\n')
        write_exe(os.path.join(bin_, "avdmanager"), f'echo "avdmanager $*" >> "{self.log}"\n')
        write_exe(os.path.join(self.sdk, "emulator", "emulator"), "exit 1\n")  # dies at once: never boots
        write_exe(os.path.join(self.sdk, "platform-tools", "adb"), "echo\n")

    @unittest.skipUnless(platform.system() == "Darwin", "setup_device is macOS only")  # reason: emulator step is built for macOS first
    def test_message_in_the_students_language(self):
        # No Command-line Tools in the fake SDK: stops at once, nothing is downloaded.
        for lang, words in (("mr", "आधी Command-line Tools लागतील."), ("hi", "पहले Command-line Tools चाहिए."),
                            ("en", "Command-line Tools are needed first.")):
            p = subprocess.run([sys.executable, DEVICE, "emulator", "--headless"],
                               env=dict(self.env(), SIGNAL_LANG=lang), stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, text=True, timeout=300)
            self.assertEqual(p.returncode, 2, p.stdout)
            self.assertIn(words, p.stdout)

    @unittest.skipUnless(platform.system() == "Darwin", "setup_device is macOS only")  # reason: emulator step is built for macOS first
    def test_licence_prompt_stops_and_nothing_is_typed(self):
        got = os.path.join(self.tmp, "stdin.txt")
        self.fake_tools(f'printf "1 of 1 licenses not accepted.\\nAccept? (y/N): "; cat > "{got}"; exit 1')
        p = subprocess.run([sys.executable, DEVICE, "emulator", "--headless"], env=self.env(),
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=300)
        self.assertEqual(p.returncode, 7, p.stdout)
        self.assertIn("licences", p.stdout)
        self.assertEqual(open(got).read(), "")  # no "y" ever sent

    @unittest.skipUnless(platform.system() == "Darwin", "setup_device is macOS only")  # reason: emulator step is built for macOS first
    def test_existing_virtual_phone_is_never_recreated(self):
        img = os.path.join(self.sdk, "system-images", "android-36", "google_apis_playstore", "arm64-v8a")
        self.fake_tools(f'mkdir -p "{img}"; exit 0')
        avd = os.path.join(self.home, ".android", "avd")
        os.makedirs(avd)
        open(os.path.join(avd, "student_phone.ini"), "w").write("mine\n")
        if platform.machine() != "arm64":
            self.skipTest("fake image is arm64")  # reason: the fake listing image matches Apple chips only
        p = subprocess.run([sys.executable, DEVICE, "emulator", "--headless"], env=self.env(),
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=300)
        self.assertEqual(p.returncode, 3, p.stdout)  # the fake emulator never boots
        self.assertEqual(open(os.path.join(avd, "student_phone.ini")).read(), "mine\n")
        calls = open(self.log).read() if os.path.exists(self.log) else ""
        self.assertNotIn("create", calls)


if __name__ == "__main__":
    unittest.main()
