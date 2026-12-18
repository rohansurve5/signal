#!/usr/bin/env python3
"""Signal setup: big downloads that survive slow, broken internet.

Used by install_flutter.py (Flutter zip) and install_studio.py (Android Studio .dmg, Command-line Tools).

  Resume     The file grows in <name>.part. Each try asks the server for the rest only (HTTP Range),
             so a cut connection never starts again from 0%. If the server ignores Range, the log says
             so and that try starts from 0.
  Retries    TRIES tries, with waits of WAITS seconds between them. The screen shows
             "… 64% (try 2 of 6)".
  Rerun      <name>.part and <name>.part.json (which URL and SHA-256 it belongs to) stay on disk when
             every try fails, so running setup again tomorrow continues from the saved bytes.
  Checksum   After the last byte, SHA-256 must match the published one. If not: delete the part and
             start clean, once.
  Awake      On a Mac, `caffeinate -i -w <this process>` stops idle sleep only while a download runs. It
             ends with the download (or with this process if setup is closed). No setting is changed.
  Log        Every failure goes to ~/signal-setup/logs/downloads.log: the HTTP code or the real
             error, bytes so far, and the URL without its query string (no tokens, no home path).

Python standard library only.
"""

import contextlib
import datetime
import hashlib
import http.client
import json
import os
import platform
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lang import T  # sibling script: the student's language (mr / hi / en)

CAFFEINATE = "/usr/bin/caffeinate"
TRIES = 6
WAITS = (5, 15, 30, 60, 120)  # seconds before try 2, 3, 4, 5, 6
TIMEOUT = 60  # seconds with no data before a try counts as stopped
CHUNK = 256 * 1024


def waits():
    # TEST ONLY: SIGNAL_TEST_RETRY_WAITS="0,0,0,0,0" keeps the installer tests fast. Students never set it.
    raw = os.environ.get("SIGNAL_TEST_RETRY_WAITS")
    if raw:
        return tuple(int(x) for x in raw.split(","))
    return WAITS


class Stopped(Exception):
    """One try ended early. `detail` is the real reason, in English, for the log."""

    def __init__(self, detail):
        super().__init__(detail)
        self.detail = detail


def safe_url(url):
    """The URL for the log: scheme, host and path only (no user, password, query or fragment)."""
    p = urllib.parse.urlsplit(url)
    host = p.hostname or ""
    if p.port:
        host += f":{p.port}"
    return urllib.parse.urlunsplit((p.scheme, host, p.path, "", ""))


def log(out_dir, tool, name, message):
    d = os.path.join(out_dir, "logs")
    os.makedirs(d, exist_ok=True)
    now = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
    with open(os.path.join(d, "downloads.log"), "a", encoding="utf-8") as fh:
        fh.write(f"{now} [{tool}] {name}: {message}\n")


def describe(e):
    """The real error in plain English: HTTP code, connection reset, timeout…"""
    if isinstance(e, Stopped):
        return e.detail
    if isinstance(e, urllib.error.HTTPError):
        return f"HTTP {e.code} {e.reason}"
    if isinstance(e, ConnectionResetError):
        return "connection reset by the server"
    if isinstance(e, (socket.timeout, TimeoutError)):
        return f"no data for {TIMEOUT}s (timed out)"
    if isinstance(e, http.client.IncompleteRead):
        return "connection closed early"
    if isinstance(e, urllib.error.URLError):
        return f"cannot reach the server ({e.reason})"
    return f"{type(e).__name__}: {e}"


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def size(path):
    return os.path.getsize(path) if os.path.exists(path) else 0


def drop(*paths):
    """Delete this module's own download files (the .part and its .part.json). Nothing else."""
    for p in paths:
        if os.path.exists(p) and p.endswith((".part", ".part.json")):
            os.remove(p)


def saved_part(part, meta, url, want):
    """Bytes we may continue from: only if the saved part belongs to this exact file."""
    if not os.path.exists(part):
        return 0
    try:
        with open(meta, encoding="utf-8") as fh:
            m = json.load(fh)
    except (OSError, ValueError):
        m = {}
    if m.get("url") != url or m.get("sha256") != want:
        drop(part, meta)  # a part from another version or unknown origin: never mix bytes
        return 0
    return size(part)


def one_try(url, part, start, on_progress, opener):
    """Fetch from byte `start` into part. Returns total size (or 0 if unknown). Raises on a cut."""
    headers = {"Range": f"bytes={start}-"} if start else {}
    try:
        r = opener(urllib.request.Request(url, headers=headers), timeout=TIMEOUT)
    except urllib.error.HTTPError as e:
        if e.code == 416 and start:  # nothing left to send: the part is already complete
            return start
        raise
    with r:
        code = r.getcode()
        total = int(r.headers.get("Content-Length") or 0)
        mode = "ab" if start else "wb"  # from 0: never append to an old part
        resumed = False
        if start and code == 206:
            crange = r.headers.get("Content-Range", "")
            if not crange.startswith(f"bytes {start}-"):
                raise Stopped(f"server sent the wrong piece ({crange!r} for a request from byte {start})")
            whole = crange.rsplit("/", 1)[-1]
            total = int(whole) if whole.isdigit() else (start + total if total else 0)
            resumed = True
        elif start:
            mode = "wb"  # the server ignored Range and sent the whole file: start this try from 0
            start = 0
        done = start
        with open(part, mode) as fh:
            on_progress(done, total, resumed, code)
            while True:
                chunk = r.read(CHUNK)
                if not chunk:
                    break
                fh.write(chunk)
                done += len(chunk)
                on_progress(done, total, resumed, code)
    if total and done < total:
        raise Stopped(f"connection closed early at {done} of {total} bytes")
    return total


@contextlib.contextmanager
def keep_awake():
    """macOS: no idle sleep while the block runs. -w ties caffeinate to this process: if setup is closed,
    caffeinate ends too. Yields the caffeinate process (or None when not on a Mac)."""
    proc = None
    if platform.system() == "Darwin" and os.path.exists(CAFFEINATE):
        try:
            proc = subprocess.Popen([CAFFEINATE, "-i", "-w", str(os.getpid())], stdin=subprocess.DEVNULL,
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except OSError:
            proc = None  # no keep-awake is better than no download
    try:
        yield proc
    finally:
        if proc and proc.poll() is None:
            proc.terminate()
            proc.wait(timeout=10)


def fetch(url, dest, want, **kw):
    """Download url to dest and check SHA-256, keeping the Mac awake. Returns (dest, None) or (None, problem).

    problem is "checksum" (the file was wrong twice) or "download" (every try failed). On "download"
    the part stays for the next run; fail_message() has the student's text.
    """
    with keep_awake():
        return fetch_awake(url, dest, want, **kw)


def fetch_awake(url, dest, want, *, out_dir, label, tool, status, opener=None, sleep=time.sleep):
    opener = opener or urllib.request.urlopen
    part, meta = dest + ".part", dest + ".part.json"
    name = os.path.basename(dest)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    if os.path.exists(dest):
        if sha256(dest) == want:
            return dest, None
        os.remove(dest)  # an old complete file that does not match: not usable
    pause = waits()
    clean_restart_left = 1
    state = {"pct": None, "warned": False, "total": None}
    attempt = 0
    while attempt < TRIES:
        attempt += 1
        start = saved_part(part, meta, url, want)
        state["pct"] = None  # show where each try starts, e.g. "30% (try 2 of 6)"
        if not os.path.exists(meta):
            with open(meta, "w", encoding="utf-8") as fh:
                json.dump({"url": url, "sha256": want}, fh)

        def progress(done, total, resumed, code):
            pct = int(done * 100 / total) if total else None
            if total and state.get("total") != total:
                state["total"] = total
                with open(meta, "w", encoding="utf-8") as fh:
                    json.dump({"url": url, "sha256": want, "total": total}, fh)
            if start and not resumed and not state["warned"]:
                state["warned"] = True
                log(out_dir, tool, name, f"server does not support resume (HTTP {code} for a Range request): "
                                         f"try {attempt} starts again from 0. url={safe_url(url)}")
            if pct is not None and pct != state["pct"]:
                state["pct"] = pct
                status("download", f"{label} (try {attempt} of {TRIES})", pct)

        if start:
            log(out_dir, tool, name, f"try {attempt} of {TRIES}: continuing from byte {start}")
        try:
            one_try(url, part, start, progress, opener)
        except (OSError, http.client.HTTPException, Stopped) as e:
            got = size(part)
            log(out_dir, tool, name, f"try {attempt} of {TRIES} stopped: {describe(e)}; "
                                     f"{got} bytes saved; url={safe_url(url)}")
            if attempt < TRIES:
                wait = pause[min(attempt - 1, len(pause) - 1)]
                status("wait", T(f"इंटरनेट तुटलं. {wait} सेकंदांनी पुढे सुरू करतो (try {attempt + 1} of {TRIES})…",
                                 f"इंटरनेट टूट गया. {wait} सेकंड बाद वहीं से आगे शुरू करता हूँ (try {attempt + 1} of {TRIES})…",
                                 f"The internet dropped. Continuing in {wait} seconds (try {attempt + 1} of {TRIES})…"),
                       state["pct"])
                sleep(wait)
            continue
        status("checksum", T("Download झालेली file बरोबर आहे का ते तपासतोय…",
                              "Download हुई file सही है या नहीं, check कर रहा हूँ…",
                              "Checking the downloaded file…"))
        got = sha256(part)
        if got == want:
            os.replace(part, dest)
            drop(meta)
            return dest, None
        log(out_dir, tool, name, f"checksum does not match after {size(part)} bytes "
                                 f"(want {want[:12]}…, got {got[:12]}…); url={safe_url(url)}")
        drop(part, meta)
        if not clean_restart_left:
            return None, "checksum"
        clean_restart_left -= 1
        state["pct"] = None
        status("download", T("File नीट आली नाही. पुन्हा पहिल्यापासून download करतोय…",
                              "File ठीक से नहीं आई. फिर से शुरू से download कर रहा हूँ…",
                              "The file did not come through right. Downloading again from the start…"), 0)
        attempt -= 1  # the clean restart gets its own try
    log(out_dir, tool, name, f"gave up after {TRIES} tries; {size(part)} bytes kept for the next run")
    return None, "download"


def saved_percent(dest):
    """How much of dest is saved in its .part, as a whole percent, or None if unknown."""
    try:
        with open(dest + ".part.json", encoding="utf-8") as fh:
            total = int(json.load(fh).get("total") or 0)
    except (OSError, ValueError):
        return None
    return int(size(dest + ".part") * 100 / total) if total else None


def fail_message(what, dest):
    """The student's text when every try failed (in the student's language, everyday words)."""
    pct = saved_percent(dest)
    done = T(f" ({pct}% download झालं आहे)", f" ({pct}% download हो चुका है)", f" ({pct}% downloaded)") if pct else ""
    return T(f"इंटरनेट सारखं तुटत होतं, म्हणून {what} चं download {TRIES} वेळा try करूनही पूर्ण झालं नाही{done}. "
             "Wi-Fi check करा किंवा mobile hotspot लावा, मग setup पुन्हा run करा. "
             "Download जिथे थांबलं तिथूनच पुढे सुरू होईल.",
             f"इंटरनेट बार-बार टूट रहा था, इसलिए {what} का download {TRIES} बार try करने के बाद भी पूरा नहीं हुआ{done}. "
             "Wi-Fi check कीजिए या mobile hotspot लगाइए, फिर setup दोबारा run कीजिए. "
             "Download जहाँ रुका था, वहीं से आगे शुरू होगा.",
             f"The internet kept dropping, so the {what} download did not finish after {TRIES} tries{done}. "
             "Check your Wi-Fi or turn on a mobile hotspot, then run setup again. "
             "The download will continue from where it stopped.")
