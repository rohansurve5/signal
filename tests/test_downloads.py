"""skills/setup/scripts/downloads.py: big downloads resume after a cut, retry, survive a rerun and log the real error.

A fake slow server on 127.0.0.1 cuts the connection at chosen bytes (e.g. 30% and 70%). It can also ignore
Range (no resume) or answer with an HTTP error. Nothing here touches the internet or the real home folder.
"""
from __future__ import annotations

import contextlib
import hashlib
import http.server
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from unittest import mock

from helpers import ROOT, load

downloads = load("skills/setup/scripts/downloads.py", "downloads")
setup_device = load("skills/setup/scripts/setup_device.py", "setup_device")
INSTALL_FLUTTER = os.path.join(ROOT, "skills", "setup", "scripts", "install_flutter.py")
SIZE = 1024 * 1024


def at(pct):
    """The first byte that is `pct`% of the file (rounded up, so the screen shows exactly pct)."""
    return -(-SIZE * pct // 100)


AT30, AT70, AT40 = at(30), at(70), at(40)


class FakeServer:
    """Serves one file. cuts: byte offsets; each is used once, the first time a reply crosses it."""

    def __init__(self, data, cuts=(), ranges=True, errors=(), port=0):
        self.data, self.cuts, self.ranges, self.errors = data, list(cuts), ranges, list(errors)
        self.asked = []  # the Range start each request asked for (None = from 0)
        self.sent = 0  # file bytes actually written to the network
        outer = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                rng = self.headers.get("Range")
                start = int(rng.split("=")[1].split("-")[0]) if rng else 0
                outer.asked.append(start if rng else None)
                if outer.errors:
                    self.send_error(outer.errors.pop(0))
                    return
                if not outer.ranges:
                    start = 0
                if start >= len(outer.data):
                    self.send_response(416)
                    self.send_header("Content-Range", f"bytes */{len(outer.data)}")
                    self.end_headers()
                    return
                self.send_response(206 if (rng and outer.ranges) else 200)
                if rng and outer.ranges:
                    self.send_header("Content-Range", f"bytes {start}-{len(outer.data) - 1}/{len(outer.data)}")
                self.send_header("Content-Length", str(len(outer.data) - start))
                self.end_headers()
                cut = next((c for c in outer.cuts if start < c < len(outer.data)), None)
                end = cut if cut is not None else len(outer.data)
                self.wfile.write(outer.data[start:end])
                self.wfile.flush()
                outer.sent += end - start
                if cut is not None:
                    outer.cuts.remove(cut)
                    self.close_connection = True  # the reply stops short of Content-Length

            def finish(self):
                try:
                    super().finish()
                except OSError:
                    pass

        self.httpd = http.server.ThreadingHTTPServer(("127.0.0.1", port), Handler)
        self.httpd.handle_error = lambda *a: None
        self.url = f"http://127.0.0.1:{self.httpd.server_port}/flutter_fake.zip"
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    def close(self):
        self.httpd.shutdown()
        self.httpd.server_close()


NO_PROXY = urllib.request.build_opener(urllib.request.ProxyHandler({})).open


class Resume(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="signal-dl-")
        self.out = os.path.join(self.tmp, "signal-setup")
        self.dest = os.path.join(self.out, "downloads", "flutter_fake.zip")
        self.data = os.urandom(SIZE)
        self.sha = hashlib.sha256(self.data).hexdigest()
        self.screen, self.slept, self.servers = [], [], []
        lang = sys.modules["lang"]  # loaded by downloads.py; Marathi here, never the real choices.json
        lang.set_lang("mr")
        self.addCleanup(lang.set_lang, None)

    def tearDown(self):
        for s in self.servers:
            s.close()
        shutil.rmtree(self.tmp)

    def server(self, **kw):
        s = FakeServer(self.data, **kw)
        self.servers.append(s)
        return s

    def fetch(self, server, want=None, url=None):
        return downloads.fetch(url or server.url, self.dest, want or self.sha, out_dir=self.out,
                               label="Flutter download करतोय…", tool="flutter", opener=NO_PROXY,
                               status=lambda stage, msg, pct=None: self.screen.append((stage, msg, pct)),
                               sleep=self.slept.append)

    def log(self):
        with open(os.path.join(self.out, "logs", "downloads.log"), encoding="utf-8") as fh:
            return fh.read()

    def saved(self):
        with open(self.dest, "rb") as fh:
            return fh.read()

    def assert_resumes(self):
        """Cut at 30% and 70%: three tries, each asking only for the rest. Bytes never restart."""
        s = self.server(cuts=[AT30, AT70])
        self.assertEqual(self.fetch(s), (self.dest, None))
        self.assertEqual(s.asked, [None, AT30, AT70])
        self.assertEqual(s.sent, SIZE)  # every byte crossed the network exactly once
        self.assertEqual(self.saved(), self.data)

    def test_resumes_after_cuts_at_30_and_70_percent(self):
        self.assert_resumes()
        self.assertEqual(self.slept, [5, 15])
        msgs = [m for _, m, _ in self.screen]
        self.assertIn("Flutter download करतोय… (try 2 of 6)", msgs)
        self.assertIn("Flutter download करतोय… (try 3 of 6)", msgs)
        pcts = [p for st, m, p in self.screen if st == "download" and "try 2 of 6" in m]
        self.assertEqual(pcts[0], 30)  # try 2 starts at 30%, not 0%
        self.assertFalse(os.path.exists(self.dest + ".part"))
        self.assertFalse(os.path.exists(self.dest + ".part.json"))

    def test_succeeds_on_the_last_try_with_growing_waits(self):
        cuts = [at(p) for p in (10, 25, 45, 60, 85)]
        s = self.server(cuts=cuts)
        self.assertEqual(self.fetch(s), (self.dest, None))
        self.assertEqual(s.asked, [None] + cuts)
        self.assertEqual(self.slept, [5, 15, 30, 60, 120])
        self.assertEqual(self.saved(), self.data)

    def test_all_tries_fail_keeps_the_part_and_says_what_to_do(self):
        cuts = [at(p) for p in (5, 10, 20, 30, 50, 64)]
        s = self.server(cuts=cuts)
        self.assertEqual(self.fetch(s), (None, "download"))
        self.assertEqual(os.path.getsize(self.dest + ".part"), cuts[-1])
        self.assertFalse(os.path.exists(self.dest))
        msg = downloads.fail_message("Flutter", self.dest)
        self.assertIn("(64% download झालं आहे)", msg)
        self.assertIn("6 वेळा try", msg)
        for words in ("Wi-Fi check करा", "mobile hotspot", "setup पुन्हा run करा", "तिथूनच पुढे सुरू होईल"):
            self.assertIn(words, msg)
        self.assertIn("gave up after 6 tries", self.log())

    def test_fail_message_in_hindi_and_english(self):
        lang = sys.modules["lang"]
        lang.set_lang("hi")
        hi = downloads.fail_message("Flutter", self.dest)
        self.assertIn("Flutter का download 6 बार try करने के बाद भी पूरा नहीं हुआ", hi)
        self.assertIn("Wi-Fi check कीजिए या mobile hotspot लगाइए", hi)
        lang.set_lang("en")
        en = downloads.fail_message("Flutter", self.dest)
        self.assertIn("the Flutter download did not finish after 6 tries", en)
        self.assertNotRegex(en, "[\u0900-\u097f]")  # no Devanagari in English

    def test_part_survives_a_rerun_tomorrow(self):
        first = self.server(cuts=[at(p) for p in (5, 10, 20, 30, 50, 70)])
        self.assertEqual(self.fetch(first), (None, "download"))
        first.close()
        self.servers.remove(first)
        # Everything was closed. A new run (new server process, same URL) continues from the saved bytes.
        again = self.server(port=first.httpd.server_port)
        self.assertEqual(self.fetch(again), (self.dest, None))
        self.assertEqual(again.asked, [AT70])
        self.assertEqual(again.sent, SIZE - AT70)
        self.assertEqual(self.saved(), self.data)

    def test_part_from_another_file_is_never_mixed_in(self):
        os.makedirs(os.path.dirname(self.dest))
        with open(self.dest + ".part", "wb") as fh:
            fh.write(b"x" * AT40)
        with open(self.dest + ".part.json", "w") as fh:
            json.dump({"url": "http://127.0.0.1/old_version.zip", "sha256": "1" * 64}, fh)
        s = self.server()
        self.assertEqual(self.fetch(s), (self.dest, None))
        self.assertEqual(s.asked, [None])
        self.assertEqual(self.saved(), self.data)

    def test_wrong_checksum_restarts_clean_once(self):
        s = self.server()
        os.makedirs(os.path.dirname(self.dest))
        with open(self.dest + ".part", "wb") as fh:
            fh.write(b"\0" * AT40)  # a damaged saved part for the right file
        with open(self.dest + ".part.json", "w") as fh:
            json.dump({"url": s.url, "sha256": self.sha}, fh)
        self.assertEqual(self.fetch(s), (self.dest, None))
        self.assertEqual(s.asked, [AT40, None])  # resumed, checksum failed, then one clean download
        self.assertEqual(self.saved(), self.data)
        self.assertIn("checksum does not match", self.log())

    def test_checksum_wrong_twice_gives_up_and_deletes_the_part(self):
        s = self.server()
        self.assertEqual(self.fetch(s, want="0" * 64), (None, "checksum"))
        self.assertEqual(s.asked, [None, None])  # exactly one clean restart
        self.assertEqual(os.listdir(os.path.dirname(self.dest)), [])

    def test_server_without_resume_falls_back_to_a_restart(self):
        s = self.server(cuts=[AT30, AT70], ranges=False)
        self.assertEqual(self.fetch(s), (self.dest, None))
        self.assertEqual(s.asked, [None, AT30, AT70])  # we asked for the rest…
        self.assertEqual(s.sent, AT30 + AT70 + SIZE)  # …but got the file from 0 each time
        self.assertEqual(self.saved(), self.data)
        self.assertIn("server does not support resume", self.log())

    def test_log_has_the_real_error_and_no_secrets(self):
        s = self.server(cuts=[AT30], errors=[503])
        url = s.url + "?token=SECRET123"
        self.assertEqual(self.fetch(s, url=url), (self.dest, None))
        log = self.log()
        self.assertIn("try 1 of 6 stopped: HTTP 503", log)
        self.assertIn(f"try 2 of 6 stopped: connection closed early at {AT30} of {SIZE} bytes; {AT30} bytes saved", log)
        self.assertIn(f"try 3 of 6: continuing from byte {AT30}", log)
        self.assertIn("url=http://127.0.0.1:", log)
        self.assertIn("/flutter_fake.zip", log)
        self.assertNotIn("SECRET123", log)
        self.assertNotIn(self.tmp, log)  # no home-folder paths

    def test_the_tests_catch_a_downloader_that_restarts_from_zero(self):
        # Swap in a non-resuming downloader: it throws the saved part away before every try.
        def forget(part, meta, url, want):
            downloads.drop(part)
            return 0

        with mock.patch.object(downloads, "saved_part", forget):
            with self.assertRaises(AssertionError):
                self.assert_resumes()

    def test_real_errors_are_named_plainly(self):
        d = downloads.describe
        self.assertEqual(d(ConnectionResetError(54, "Connection reset by peer")), "connection reset by the server")
        self.assertEqual(d(socket.timeout("timed out")), "no data for 60s (timed out)")
        self.assertEqual(d(urllib.error.HTTPError("u", 404, "Not Found", None, None)), "HTTP 404 Not Found")
        self.assertIn("cannot reach the server", d(urllib.error.URLError("nodename nor servname provided")))

    def test_safe_url(self):
        self.assertEqual(downloads.safe_url("https://u:p@files.example.com:8443/a/b.zip?sig=1#x"),
                         "https://files.example.com:8443/a/b.zip")


class InstallerEndToEnd(unittest.TestCase):
    """install_flutter.py as a student runs it, against the cutting server (fake home, no waits)."""

    def test_flutter_install_resumes_through_cuts(self):
        sys.path.insert(0, os.path.join(ROOT, "tests"))
        from test_install_flutter import make_release  # a tiny fake Flutter zip + release list
        tmp = tempfile.mkdtemp(prefix="signal-dl-e2e-")
        try:
            home, rel = os.path.join(tmp, "home"), os.path.join(tmp, "rel")
            os.makedirs(home)
            os.makedirs(rel)
            rpath = make_release(rel)[len("file://"):]
            with open(rpath) as fh:
                info = json.load(fh)
            with open(os.path.join(rel, info["releases"][0]["archive"]), "rb") as fh:
                data = fh.read()
            server = FakeServer(data, cuts=[len(data) * 30 // 100, len(data) * 70 // 100])
            try:
                info["base_url"] = server.url.rsplit("/", 1)[0]
                with open(rpath, "w") as fh:
                    json.dump(info, fh)
                env = {"HOME": home, "PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "SHELL": "/bin/zsh",
                       "LANG": "en_US.UTF-8", "SIGNAL_FLUTTER_RELEASES": "file://" + rpath,
                       "SIGNAL_TEST_RETRY_WAITS": "0,0,0,0,0", "NO_PROXY": "*"}
                p = subprocess.run([sys.executable, INSTALL_FLUTTER], env=env, stdout=subprocess.PIPE,
                                   stderr=subprocess.STDOUT, text=True, timeout=300)
            finally:
                server.close()
            self.assertEqual(p.returncode, 0, p.stdout)
            self.assertEqual(len(server.asked), 3)
            self.assertEqual(server.sent, len(data))
            self.assertIn("(try 3 of 6)", p.stdout)
            self.assertTrue(os.path.exists(os.path.join(home, "develop", "flutter", "bin", "flutter")))
            with open(os.path.join(home, "signal-setup", "logs", "downloads.log"), encoding="utf-8") as fh:
                self.assertIn("continuing from byte", fh.read())
        finally:
            shutil.rmtree(tmp)


class VirtualPhoneRetries(unittest.TestCase):
    """sdkmanager downloads the image itself: we cannot resume it, but we retry and log."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="signal-sdk-")
        self.env = mock.patch.dict(os.environ, {"HOME": self.tmp})
        self.env.start()

    def tearDown(self):
        self.env.stop()
        shutil.rmtree(self.tmp)

    def run_with(self, results):
        calls, slept = [], []

        def fake(sm, sdk, packages, env, attempt=1):
            calls.append(attempt)
            return results.pop(0)

        with mock.patch.object(setup_device, "sdkmanager_install", fake):
            out = setup_device.install_with_retries("sdkmanager", "sdk", ["image"], {}, sleep=slept.append)
        return out, calls, slept

    def test_retries_then_succeeds_and_logs(self):
        out, calls, slept = self.run_with([(1, "Error: Connection reset"), (1, "timeout"), (0, "done")])
        self.assertEqual(out, (0, "done"))
        self.assertEqual((calls, slept), ([1, 2, 3], [5, 15]))
        with open(os.path.join(self.tmp, "signal-setup", "logs", "downloads.log"), encoding="utf-8") as fh:
            self.assertIn("exit 1; last lines: Error: Connection reset", fh.read())

    def test_licence_prompt_is_never_retried(self):
        out, calls, _ = self.run_with([(1, "Accept? (y/N)")])
        self.assertEqual(calls, [1])


def caffeinate_for(pid):
    """PIDs of caffeinate processes tied to `pid` (pgrep, read-only)."""
    out = subprocess.run(["/usr/bin/pgrep", "-f", f"caffeinate -i -w {pid}$"], stdout=subprocess.PIPE, text=True).stdout
    return [int(x) for x in out.split()]


@unittest.skipUnless(sys.platform == "darwin", "caffeinate is macOS only")  # reason: keep-awake uses macOS caffeinate
class KeepAwake(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="signal-awake-")
        self.data = os.urandom(SIZE)
        self.server = FakeServer(self.data, cuts=[AT30])

    def tearDown(self):
        self.server.close()
        shutil.rmtree(self.tmp)

    def test_awake_only_while_the_download_runs(self):
        seen = []
        out = os.path.join(self.tmp, "signal-setup")
        self.assertEqual(caffeinate_for(os.getpid()), [])
        res = downloads.fetch(self.server.url, os.path.join(out, "downloads", "f.zip"),
                              hashlib.sha256(self.data).hexdigest(), out_dir=out, label="x", tool="t",
                              opener=NO_PROXY, sleep=lambda s: None,
                              status=lambda *a, **k: seen.append(len(caffeinate_for(os.getpid()))))
        self.assertEqual(res[1], None)
        self.assertTrue(seen and all(n == 1 for n in seen), seen)  # one caffeinate, during every step
        self.assertEqual(caffeinate_for(os.getpid()), [])  # gone as soon as the download ended

    def test_tied_to_this_process_with_no_settings_flags(self):
        with downloads.keep_awake() as proc:
            self.assertEqual(proc.args, ["/usr/bin/caffeinate", "-i", "-w", str(os.getpid())])
        self.assertIsNotNone(proc.poll())

    def test_ends_by_itself_if_setup_is_killed(self):
        child = subprocess.Popen([sys.executable, "-c",
                                  "import sys, time; sys.path.insert(0, sys.argv[1]); import downloads\n"
                                  "with downloads.keep_awake() as p:\n print(p.pid, flush=True); time.sleep(60)",
                                  os.path.join(ROOT, "skills", "setup", "scripts")],
                                 stdout=subprocess.PIPE, text=True)
        cpid = int(child.stdout.readline())
        self.assertEqual(caffeinate_for(child.pid), [cpid])
        child.kill()  # like closing the Terminal mid-download: no cleanup code runs
        child.wait()
        for _ in range(50):
            if not caffeinate_for(child.pid):
                break
            threading.Event().wait(0.1)
        self.assertEqual(caffeinate_for(child.pid), [])

    def test_not_a_mac_runs_nothing(self):
        with mock.patch.object(downloads.platform, "system", lambda: "Linux"):
            with downloads.keep_awake() as proc:
                self.assertIsNone(proc)

    def test_virtual_phone_retries_stay_awake(self):
        entered = []

        @contextlib.contextmanager
        def fake_awake():
            entered.append(True)
            yield None

        with mock.patch.object(setup_device.downloads, "keep_awake", fake_awake), \
                mock.patch.object(setup_device, "retry_sdkmanager", lambda *a: (0, "done")):
            self.assertEqual(setup_device.install_with_retries("sm", "sdk", [], {}), (0, "done"))
        self.assertEqual(entered, [True])


class NeverChanges(unittest.TestCase):
    def test_no_sudo_brew_or_broad_delete(self):
        with open(os.path.join(ROOT, "skills", "setup", "scripts", "downloads.py"), encoding="utf-8") as fh:
            src = fh.read()
        for bad in ('"sudo"', '"brew"', "rmtree", "shell=True", "rm -rf", "getpass"):
            self.assertNotIn(bad, src, bad)


if __name__ == "__main__":
    unittest.main()
