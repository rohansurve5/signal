#!/usr/bin/env python3
"""Signal setup: the last step. A virtual phone (emulator) for students without an Android phone.

  emulator    Finds the system image for this Mac's chip and the installed Android platform from
              `sdkmanager --list` (no guessed names), installs it with the emulator, creates ONE virtual
              phone named student_phone (never overwrites one), starts it once and waits until Android
              has fully started (sys.boot_completed = 1). Measures the real disk used.

The phone path needs no script: check_laptop.py --phone yes reads `adb devices -l` (Phone connected row).
Licences must already be accepted (the licence card); this script never answers "y" to anything.
Never: sudo, a password, deleting or overwriting a virtual phone. macOS tested; Windows not built.
"""

import argparse
import glob
import os
import platform
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import check_laptop as cl  # sibling script
import downloads  # sibling script: TRIES, waits(), log()
import install_flutter as common  # sibling script: status()

AVD = "student_phone"
PORT = os.environ.get("SIGNAL_EMULATOR_PORT", "5580")  # an even console port; emulator-5580 in adb
TAGS = ("google_apis_playstore", "google_apis", "default")  # preferred first
OK, STOP, FAILED, LICENCE = 0, 2, 3, 7


def status(stage, message, percent=None, error=False):
    common.status(stage, message, percent, error, tool="emulator")


def stop(code, message):
    status("error", message, error=True)
    return code


def abi():
    return "arm64-v8a" if platform.machine() == "arm64" else "x86_64"


def installed_platforms(sdk):
    names = [os.path.basename(p) for p in glob.glob(os.path.join(sdk, "platforms", "android-*"))]
    return sorted((n.replace("android-", "") for n in names), key=cl.version_key, reverse=True)


def find_image(listing, apis, want_abi):
    """First image in `sdkmanager --list` for the newest installed platform that has one.
    Only exact platform names (android-36, not android-36-ext19), preferred tag first."""
    names = set(re.findall(r"(system-images;android-[\w.-]+;[\w-]+;[\w-]+)", listing))
    for api in apis:
        for tag in TAGS:
            name = f"system-images;android-{api};{tag};{want_abi}"
            if name in names:
                return name
    return ""


def tools(sdk):
    latest = os.path.join(sdk, "cmdline-tools", "latest", "bin")
    return {"sdkmanager": os.path.join(latest, "sdkmanager"), "avdmanager": os.path.join(latest, "avdmanager"),
            "emulator": os.path.join(sdk, "emulator", "emulator"), "adb": os.path.join(sdk, "platform-tools", "adb")}


def env_for(sdk):
    jh, _ = cl.java_home()
    # Always say where virtual phones live. avdmanager (Java) takes the home folder from the macOS user
    # record, not $HOME; without this it once wrote into a different ~/.android than the checker reads
    # (found 2026-11-20 in a fake-home test). For a student both are the same folder.
    avd = cl.avd_home()
    e = dict(os.environ, ANDROID_HOME=sdk, ANDROID_AVD_HOME=avd,
             ANDROID_USER_HOME=os.environ.get("ANDROID_USER_HOME") or os.path.dirname(avd),
             ANDROID_EMULATOR_HOME=os.environ.get("ANDROID_EMULATOR_HOME") or os.path.dirname(avd))
    if jh:
        e["JAVA_HOME"] = jh
    return e


def sdkmanager_install(sm, sdk, packages, env, attempt=1):
    """Install with progress on the screen. stdin is empty: a licence prompt fails instead of being answered."""
    p = subprocess.Popen([sm, f"--sdk_root={sdk}", "--install", *packages], stdin=subprocess.DEVNULL,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env)
    buf, last = "", -1
    while True:
        ch = p.stdout.read(1)
        if not ch:
            break
        buf += ch.decode("utf-8", errors="replace")
        if ch in (b"\r", b"\n"):
            m = re.findall(r"(\d+)%", buf[-120:])
            if m and int(m[-1]) != last:
                last = int(m[-1])
                status("download", f"Virtual phone चं image download करतोय (2–3 GB, try {attempt} of {downloads.TRIES})…", last)
    p.wait()
    return p.returncode, buf


LICENCE_PROMPT = r"licen[sc]es? (?:have )?not been accepted|Accept\? \(y/N\)"


def install_with_retries(sm, sdk, packages, env, sleep=time.sleep):
    """sdkmanager is Google's tool: it does its own downloading, so we cannot resume its bytes. We retry
    it (downloads.TRIES tries, downloads.WAITS waits) and log each failure. A licence prompt is never retried."""
    with downloads.keep_awake():  # the Mac stays awake only while sdkmanager downloads
        return retry_sdkmanager(sm, sdk, packages, env, sleep)


def retry_sdkmanager(sm, sdk, packages, env, sleep):
    pause = downloads.waits()
    code, out = 1, ""
    for attempt in range(1, downloads.TRIES + 1):
        code, out = sdkmanager_install(sm, sdk, packages, env, attempt)
        if code == 0 or re.search(LICENCE_PROMPT, out):
            return code, out
        tail = " | ".join(l.strip() for l in out.splitlines()[-3:] if l.strip())[-300:]
        downloads.log(common.out_dir(), "emulator", "sdkmanager",
                      f"try {attempt} of {downloads.TRIES} stopped: exit {code}; last lines: {tail}")
        if attempt < downloads.TRIES:
            wait = pause[min(attempt - 1, len(pause) - 1)]
            status("wait", f"इंटरनेट तुटलं. {wait} सेकंदांनी पुन्हा सुरू करतो (try {attempt + 1} of {downloads.TRIES})…")
            sleep(wait)
    return code, out


def disk_used(paths):
    total = 0
    for top in paths:
        for root, _, files in os.walk(top):
            for f in files:
                try:
                    total += os.lstat(os.path.join(root, f)).st_blocks * 512
                except OSError:
                    pass
    return total


def emulator(headless=False, stop_after=False, boot_timeout=900):
    if platform.system() != "Darwin":
        return stop(STOP, "Virtual phone अजून फक्त Mac वर तपासलं आहे.")
    sdk = cl.sdk_home()
    if not sdk:
        return stop(STOP, "आधी Android SDK लागेल (Android Studio Setup Wizard).")
    t = tools(sdk)
    if not os.path.exists(t["sdkmanager"]):
        return stop(STOP, "आधी Command-line Tools लागतील.")
    env = env_for(sdk)
    apis = installed_platforms(sdk)
    if not apis:
        return stop(STOP, "SDK मध्ये Android platform नाही. आधी Setup Wizard पूर्ण करा.")

    status("find", "तुमच्या Mac साठी योग्य virtual phone image शोधतोय…")
    p = subprocess.run([t["sdkmanager"], f"--sdk_root={sdk}", "--list"], stdin=subprocess.DEVNULL,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env, timeout=300)
    image = find_image(p.stdout, apis, abi())
    if not image:
        return stop(FAILED, f"Android {', '.join(apis)} साठी {abi()} image list मध्ये सापडलं नाही.")

    status("download", f"Virtual phone चं image download करतोय (2–3 GB): {image}", 0)
    code, out = install_with_retries(t["sdkmanager"], sdk, [image, "emulator", "platform-tools"], env)
    if re.search(LICENCE_PROMPT, out):
        return stop(LICENCE, "आधी Android licences accept करा (screen वरचं licences card).")
    img_dir = os.path.join(sdk, *image.split(";"))
    if code != 0 or not os.path.isdir(img_dir) or not os.path.exists(t["emulator"]):
        downloads.log(common.out_dir(), "emulator", "sdkmanager", f"install not complete: exit {code}; "
                      f"image folder {'found' if os.path.isdir(img_dir) else 'missing'}")
        return stop(FAILED, f"Virtual phone चं image {downloads.TRIES} वेळा try करूनही install झालं नाही. "
                            "Wi-Fi check करा किंवा mobile hotspot लावा, मग setup पुन्हा run करा.")

    ini = os.path.join(cl.avd_home(), AVD + ".ini")
    if os.path.exists(ini):
        status("create", f"{AVD} आधीच आहे: तोच वापरतो (बदलत नाही).")
    else:
        status("create", f"Virtual phone बनवतोय: {AVD}…")
        dev = subprocess.run([t["avdmanager"], "list", "device", "-c"], stdin=subprocess.DEVNULL,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env, timeout=120)
        have = set(dev.stdout.split())
        device = next((d for d in ("pixel_7", "pixel_6", "pixel_5", "pixel") if d in have), "")
        cmd = [t["avdmanager"], "create", "avd", "-n", AVD, "-k", image] + (["-d", device] if device else [])
        c = subprocess.run(cmd, input="no\n", stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                           env=env, timeout=300)  # "no" = no custom hardware profile
        if c.returncode != 0 or not os.path.exists(ini):
            return stop(FAILED, "Virtual phone बनवता आला नाही. " + c.stdout[-200:])

    status("boot", "Virtual phone पहिल्यांदा चालू करतोय. पूर्ण चालू होईपर्यंत थांबा (2–5 मिनिटं)…")
    log = open(os.path.join(common.out_dir(), "emulator.log"), "w")
    cmd = [t["emulator"], "-avd", AVD, "-port", PORT, "-no-snapshot-save", "-no-boot-anim"]
    if headless:
        cmd += ["-no-window", "-no-audio"]
    emu = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, env=env,
                           start_new_session=True)
    serial = f"emulator-{PORT}"
    start = time.time()
    booted = False
    while time.time() - start < boot_timeout and emu.poll() is None:
        b = subprocess.run([t["adb"], "-s", serial, "shell", "getprop", "sys.boot_completed"],
                           stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                           text=True, env=env, timeout=30)
        if b.stdout.strip() == "1":
            booted = True
            break
        status("boot", f"Virtual phone चालू होतोय… ({int(time.time() - start)} सेकंद)")
        time.sleep(5)
    secs = int(time.time() - start)
    if not booted:
        if emu.poll() is None:
            subprocess.run([t["adb"], "-s", serial, "emu", "kill"], env=env, timeout=60)
        return stop(FAILED, f"Virtual phone {secs} सेकंदात चालू झाला नाही. emulator.log पाहा.")

    used = disk_used([img_dir, os.path.join(sdk, "emulator"), os.path.join(cl.avd_home(), AVD + ".avd")])
    gb = used / 1024 ** 3
    print(f"booted in {secs}s; disk used by image + emulator + {AVD}: {gb:.1f} GB")
    if stop_after:
        subprocess.run([t["adb"], "-s", serial, "emu", "kill"], env=env, timeout=60)
        emu.wait(timeout=120)
    status("done", f"Virtual phone तयार ✓ ({AVD}, {secs} सेकंदात चालू झाला)", 100)
    return OK


def main(argv=None):
    ap = argparse.ArgumentParser(description="Virtual phone for Signal setup (macOS).")
    ap.add_argument("step", choices=("emulator",))
    ap.add_argument("--headless", action="store_true", help="no window (tests)")
    ap.add_argument("--stop-after", action="store_true", help="shut the virtual phone down after it started")
    a = ap.parse_args(argv)
    return emulator(headless=a.headless, stop_after=a.stop_after)


if __name__ == "__main__":
    sys.exit(main())
