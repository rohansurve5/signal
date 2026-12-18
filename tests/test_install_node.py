"""Tests for skills/setup/scripts/install_node.py, in a fake home only.

A tiny fake Node release (.tar.gz + index.json + SHASUMS256.txt, served as file:// URLs) stands in for
the real download. Every test uses a temporary HOME and a clean PATH: the real ~/.zprofile, ~/develop
and Node are never touched, and the real installer never runs.
"""

import hashlib
import io
import json
import os
import platform
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SCRIPT = os.path.join(ROOT, "skills", "setup", "scripts", "install_node.py")
CHECK = os.path.join(ROOT, "skills", "setup", "scripts", "check_laptop.py")
VER = "v26.9.9"
FAKE_NODE = f"#!/bin/sh\necho '{VER}'\n"


def make_dist(folder, good_sha=True, evil=False):
    """Fake nodejs.org/dist: index.json, <ver>/SHASUMS256.txt and <ver>/node-<ver>-darwin-<arch>.tar.gz."""
    arch = "arm64" if platform.machine() == "arm64" else "x64"
    top = f"node-{VER}-darwin-{arch}"
    os.makedirs(os.path.join(folder, VER))
    tpath = os.path.join(folder, VER, top + ".tar.gz")
    with tarfile.open(tpath, "w:gz") as tf:
        data = FAKE_NODE.encode()
        info = tarfile.TarInfo(f"{top}/bin/node")
        info.size, info.mode = len(data), 0o755
        tf.addfile(info, io.BytesIO(data))
        if evil:
            bad = tarfile.TarInfo(f"{top}/../../escape.txt")
            bad.size = 1
            tf.addfile(bad, io.BytesIO(b"x"))
    sha = hashlib.sha256(open(tpath, "rb").read()).hexdigest() if good_sha else "0" * 64
    with open(os.path.join(folder, VER, "SHASUMS256.txt"), "w") as fh:
        fh.write(f"{'1' * 64}  node-{VER}.pkg\n{sha}  {top}.tar.gz\n")
    with open(os.path.join(folder, "index.json"), "w") as fh:
        json.dump([{"version": "v27.0.0", "lts": False, "files": [f"osx-{arch}-tar"]},
                   {"version": VER, "lts": "Fake", "files": [f"osx-{arch}-tar", "osx-x64-pkg"]}], fh)
    return "file://" + folder


@unittest.skipUnless(platform.system() == "Darwin", "Node install is macOS only for now")  # reason: installer is macOS-only (Windows not built yet)
class FakeHome(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="signal-nodehome-")
        self.home = os.path.join(self.tmp, "home")
        self.dist = os.path.join(self.tmp, "dist")
        os.makedirs(self.home)
        os.makedirs(self.dist)

    def tearDown(self):
        shutil.rmtree(self.tmp)  # the test's own temp folder only

    def env(self, dist="", lang="en"):
        return {"HOME": self.home, "PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "SHELL": "/bin/zsh",
                "LANG": "en_US.UTF-8", "SIGNAL_NODE_DIST": dist, "SIGNAL_LANG": lang,
                "SIGNAL_TEST_NO_GLOBAL_RCS": "1"}

    def run_script(self, *args, **kw):
        return subprocess.run([sys.executable, *args], env=self.env(**kw), stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, text=True, timeout=300)

    def zprofile(self):
        p = os.path.join(self.home, ".zprofile")
        return open(p).read() if os.path.exists(p) else None

    def node_row(self):
        data = json.load(open(os.path.join(self.home, "signal-setup", "setup-check.json"), encoding="utf-8"))
        return [r for r in data["rows"] if r["id"] == "node"][0], data

    def test_missing_then_install_then_ok_then_undo(self):
        with open(os.path.join(self.home, ".zprofile"), "w") as fh:
            fh.write("# my settings\n")
        before = self.zprofile()
        # 1. The check with a PATH that has no node: the row is ✗, in Hindi.
        c = self.run_script(CHECK, "--no-screen", "--out", os.path.join(self.home, "signal-setup"), lang="hi")
        self.assertEqual(c.returncode, 0, c.stdout)
        row, data = self.node_row()
        self.assertEqual(row["status"], "missing")
        self.assertIn("Node नहीं है", row["reason"])
        self.assertEqual(data["lang"], "hi")
        # 2. Install from the fake dist (newest LTS only, never the non-LTS v27).
        p = self.run_script(SCRIPT, dist=make_dist(self.dist))
        self.assertEqual(p.returncode, 0, p.stdout)
        node = os.path.join(self.home, "develop", "node", "bin", "node")
        self.assertTrue(os.access(node, os.X_OK))
        self.assertEqual(self.zprofile().count("Signal setup: Node PATH >>>"), 1)
        self.assertEqual([f for f in os.listdir(os.path.join(self.home, "signal-setup", "downloads"))], [])
        sh = subprocess.run(["/bin/zsh", "-o", "no_global_rcs", "-l", "-c", "command -v node"], env=self.env(),
                            stdout=subprocess.PIPE, text=True)
        self.assertEqual(sh.stdout.strip().splitlines()[-1], node)
        # 3. The re-check found it: ✓ with its version; the screen shows stage done.
        row, data = self.node_row()
        self.assertEqual((row["status"], row["version"]), ("ok", VER))
        self.assertEqual((data["install"]["tool"], data["install"]["stage"]), ("node", "done"))
        # 4. Again: stops, never overwrites.
        self.assertEqual(self.run_script(SCRIPT, dist=make_dist(self.tmp + "/dist2")).returncode, 4)
        # 5. Undo from the copy in ~/signal-setup, as the PATH block says.
        u = self.run_script(os.path.join(self.home, "signal-setup", "install_node.py"), "--undo")
        self.assertEqual(u.returncode, 0, u.stdout)
        self.assertEqual(self.zprofile(), before)
        self.assertTrue(os.path.exists(node))

    def test_checksum_mismatch_stops(self):
        p = self.run_script(SCRIPT, dist=make_dist(self.dist, good_sha=False))
        self.assertEqual(p.returncode, 3, p.stdout)
        self.assertFalse(os.path.exists(os.path.join(self.home, "develop", "node")))
        self.assertIsNone(self.zprofile())

    def test_archive_that_leaves_its_folder_is_refused(self):
        p = self.run_script(SCRIPT, dist=make_dist(self.dist, evil=True))
        self.assertEqual(p.returncode, 3, p.stdout)
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "escape.txt")))
        self.assertFalse(os.path.exists(os.path.join(self.home, "develop", "node")))

    def test_marathi_stop_message(self):
        os.makedirs(os.path.join(self.home, "develop", "node"))
        p = self.run_script(SCRIPT, dist=make_dist(self.dist), lang="mr")
        self.assertEqual(p.returncode, 4, p.stdout)
        self.assertIn("आधीच आहे", p.stdout)


class NodeRow(unittest.TestCase):
    """The check with a fake PATH: no node → ✗; an old node → !; a new one → ✓. Nothing is installed."""

    def run_check(self, node_script=None, lang="en"):
        with tempfile.TemporaryDirectory() as tmp:
            bindir = os.path.join(tmp, "bin")
            os.makedirs(bindir)
            if node_script:
                with open(os.path.join(bindir, "node"), "w") as fh:
                    fh.write(node_script)
                os.chmod(os.path.join(bindir, "node"), 0o755)
            env = {"HOME": tmp, "PATH": bindir + ":/usr/bin:/bin", "SHELL": "/bin/sh", "LANG": "en_US.UTF-8",
                   "SIGNAL_LANG": lang}
            out = os.path.join(tmp, "out")
            p = subprocess.run([sys.executable, CHECK, "--no-screen", "--out", out], env=env,
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=300)
            self.assertEqual(p.returncode, 0, p.stdout)
            rows = json.load(open(os.path.join(out, "setup-check.json"), encoding="utf-8"))["rows"]
            ids = [r["id"] for r in rows]
            self.assertEqual(ids.index("node"), ids.index("flutter") + 1)  # right after Flutter
            return [r for r in rows if r["id"] == "node"][0]

    def test_missing(self):
        r = self.run_check(None, lang="mr")
        self.assertEqual(r["status"], "missing")
        self.assertIn("Node नाही", r["reason"])

    def test_too_old_is_a_warning(self):
        r = self.run_check("#!/bin/sh\necho v16.20.2\n")
        self.assertEqual((r["status"], r["version"]), ("warning", "v16.20.2"))
        self.assertIn("too old", r["reason"])

    def test_new_enough_is_ok(self):
        r = self.run_check("#!/bin/sh\necho v22.11.0\n")
        self.assertEqual((r["status"], r["version"]), ("ok", "v22.11.0"))


if __name__ == "__main__":
    unittest.main()
