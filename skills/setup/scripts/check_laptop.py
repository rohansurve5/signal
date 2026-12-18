#!/usr/bin/env python3
"""Signal setup: read-only laptop check for Flutter + Android.

Checks the laptop and writes setup-check.json (+ setup-check.js for the screen) into --out.
READ-ONLY: it never installs, deletes, changes PATH or settings, accepts a licence, or uses sudo.
Its only writes are the result files and the screen copy in --out.
The licence check runs licences.py in list mode: it shows each pending licence and answers "n" to
every "Accept? (y/N)" prompt, so nothing is accepted. Accepting is a separate step (licences.py accept)
that runs only after the student's click on the card.

macOS: tested. Windows: written but NOT TESTED (every Windows row says so).
Python standard library only, Python 3.9+.
"""

import argparse
import datetime
import glob
import json
import os
import platform
import plistlib
import re
import shutil
import subprocess
import sys

GB = 1024 ** 3
DISK_ANDROID_GB = 16  # Android: "Studio & Emulator: 16GB of free space" (developer.android.com/studio/install)
DISK_STUDIO_GB = 8    # Android: "Studio: 8 GB of free space" (same page): a real phone, no emulator
DISK_FLUTTER_GB = 4   # Flutter SDK after its first run: 4.0 GB measured (3.50.1, Apple chip, 2026-11-20)
DISK_ZIP_GB = 2       # the Flutter zip while installing (2.1 GB); deleted after a good install
DISK_NEED_GB = DISK_ANDROID_GB + DISK_FLUTTER_GB + DISK_ZIP_GB  # 22: emulator, or not asked yet


def disk_need(phone):
    """(GB needed, Android part) for the student's answer: 'yes' = real phone, 'no' = emulator, None = not asked."""
    android = DISK_STUDIO_GB if phone == "yes" else DISK_ANDROID_GB
    return android + DISK_FLUTTER_GB + DISK_ZIP_GB, android


def load_choices(out_dir):
    try:
        with open(os.path.join(out_dir, "choices.json"), encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def save_choice(out_dir, key, value):
    data = load_choices(out_dir)
    data[key] = value
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "choices.json"), "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
RAM_MIN_GB = 8     # Android Studio minimum
RAM_GOOD_GB = 16   # Studio + emulator
MAC_MIN = (13, 0)  # Claude Code needs macOS 13+ (code.claude.com/docs/en/setup)
WIN_MIN_BUILD = 17763  # Windows 10 1809, Claude Code minimum

IS_MAC = sys.platform == "darwin"
IS_WIN = sys.platform.startswith("win")
TESTED = not IS_WIN  # Windows checks are written but not tested yet

# Words that must never appear in a command this script runs (checked by the tests too).
FORBIDDEN = ("sudo", "rm", "del", "rmdir", "install", "uninstall", "setx", "accept", "--update")


def run(cmd, timeout=60, env=None):
    """Run a read-only command. Returns (exit code, stdout+stderr text) or (None, reason)."""
    for word in cmd:
        if os.path.basename(str(word)).lower() in FORBIDDEN:
            raise RuntimeError(f"refusing to run a changing command: {cmd}")
    try:
        p = subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           timeout=timeout, env=env, text=True, errors="replace")
        return p.returncode, p.stdout
    except FileNotFoundError:
        return None, "not found"
    except subprocess.TimeoutExpired:
        return None, "timeout"
    except OSError as e:
        return None, str(e)


def row(rid, label, status, version, reason, detail=""):
    return {"id": rid, "label": label, "status": status, "version": version or "",
            "reason": reason, "detail": detail, "tested": TESTED}


def home():
    return os.path.expanduser("~")


def read_props(path, key):
    """Value of key=value in a .properties / release file, or ''."""
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                k, _, v = line.partition("=")
                if k.strip() == key:
                    return v.strip().strip('"')
    except OSError:
        pass
    return ""


def version_key(name):
    return [int(x) for x in re.findall(r"\d+", name)] or [0]


# ---------- gate ----------

def check_os():
    if IS_MAC:
        ver = platform.mac_ver()[0]
        parts = tuple(int(x) for x in (ver.split(".") + ["0"])[:2]) if ver else (0, 0)
        if parts >= MAC_MIN:
            return row("os", "Operating system", "ok", f"macOS {ver}", "macOS चालेल.")
        return row("os", "Operating system", "missing", f"macOS {ver}",
                   "macOS 13 किंवा नवीन लागतो. आधी macOS update करा.")
    if IS_WIN:  # NOT TESTED
        build = int((platform.version().split(".") + ["0", "0", "0"])[2] or 0)
        name = f"Windows {platform.release()} (build {build})"
        if build >= WIN_MIN_BUILD:
            return row("os", "Operating system", "ok", name, "Windows चालेल.")
        return row("os", "Operating system", "missing", name, "Windows 10 (1809) किंवा नवीन लागतो.")
    return row("os", "Operating system", "missing", platform.system(), "हा कोर्स Mac आणि Windows साठी आहे.")


def check_cpu():
    m = platform.machine().lower()
    if IS_WIN:  # NOT TESTED
        arch = os.environ.get("PROCESSOR_ARCHITECTURE", m).lower()
        if "arm" in arch:
            return row("cpu", "Processor", "missing", "ARM64",
                       "Android Studio ARM Windows वर चालत नाही. दुसरा लॅपटॉप लागेल.")
        return row("cpu", "Processor", "ok", "x64", "प्रोसेसर चालेल.")
    if m == "arm64":
        return row("cpu", "Processor", "ok", "Apple chip (arm64)", "प्रोसेसर चालेल.")
    return row("cpu", "Processor", "warning", "Intel (x86_64)",
               "Intel Mac चालेल, पण Flutter पुढे फक्त Apple chip ला support करणार आहे.")


def check_disk(owner, phone=None):
    free = shutil.disk_usage(home()).free / GB
    ver = f"{int(free)} GB मोकळी"  # rounded down, like `df -g`: never overstate free space
    need, android = disk_need(phone)
    how = {"yes": " phone", "no": " emulator"}.get(phone, "")
    parts = f"Android{how} {android} + Flutter {DISK_FLUTTER_GB} + download {DISK_ZIP_GB}"
    hint = "" if phone else f" Android phone असेल तर {disk_need('yes')[0]} GB पुरे."
    if free >= need:
        out = row("disk", "Free disk space", "ok", ver, f"पुरेशी जागा आहे ({need} GB लागते: {parts}).")
    elif owner:
        out = row("disk", "Free disk space", "warning", ver,
                  f"{need} GB लागते ({parts}). शिक्षकाचा Mac आहे म्हणून फक्त सूचना, थांबत नाही.{hint}")
    else:
        out = row("disk", "Free disk space", "missing", ver,
                  f"किमान {need} GB मोकळी जागा लागते ({parts}). आधी जागा मोकळी करा.{hint}")
    out["need"] = need
    return out


def total_ram():
    if IS_MAC:
        code, out = run(["sysctl", "-n", "hw.memsize"], timeout=10)
        return int(out.strip()) if code == 0 and out.strip().isdigit() else 0
    if IS_WIN:  # NOT TESTED
        import ctypes

        class MemStatus(ctypes.Structure):
            _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                        ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                        ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                        ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                        ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
        st = MemStatus()
        st.dwLength = ctypes.sizeof(MemStatus)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st))
        return st.ullTotalPhys
    return 0


def check_ram():
    gb = int(total_ram() / GB)
    ver = f"{gb} GB"
    if gb >= RAM_GOOD_GB:
        return row("ram", "Memory (RAM)", "ok", ver, "RAM पुरेशी आहे.")
    if gb >= RAM_MIN_GB:
        return row("ram", "Memory (RAM)", "warning", ver,
                   "चालेल, पण virtual phone हळू चालेल (16 GB चांगली).")
    return row("ram", "Memory (RAM)", "missing", ver, "किमान 8 GB RAM लागते.")


# ---------- tools ----------

def check_git():
    if IS_MAC:
        # Don't run `git` first: on a fresh Mac it opens the install dialog.
        code, _ = run(["xcode-select", "-p"], timeout=10)
        if code != 0:
            return row("git", "Git", "missing", "", "Git नाही. Apple ची एक छोटी खिडकी येईल, तिथे Install दाबा.")
    git = shutil.which("git")
    if not git:
        return row("git", "Git", "missing", "", "Git नाही. पुढच्या स्टेपमध्ये install करू.")
    code, out = run([git, "--version"], timeout=20)
    m = re.search(r"git version (\S+)", out or "")
    if code == 0 and m:
        return row("git", "Git", "ok", m.group(1), "Git आहे.")
    return row("git", "Git", "warning", "", "Git सापडला पण चालला नाही.", out.strip()[:200])


def login_shell_flutter():
    """Where a NEW Terminal finds flutter (reads the login shell's settings, e.g. ~/.zprofile), or ''."""
    if IS_WIN:
        return ""
    sh = os.environ.get("SHELL", "/bin/zsh")
    if os.path.basename(sh) not in ("zsh", "bash") or not os.path.exists(sh):
        return ""
    cmd = [sh, "-l", "-c", "command -v flutter"]
    if os.environ.get("SIGNAL_TEST_NO_GLOBAL_RCS") and os.path.basename(sh) == "zsh":
        # TEST ONLY: skip /etc startup files (e.g. a Homebrew flutter on every login PATH) so a fake
        # home looks like a clean student Mac. Students never set this; their real login PATH counts.
        cmd = [sh, "-o", "no_global_rcs", "-l", "-c", "command -v flutter"]
    code, out = run(cmd, timeout=30)
    path = (out or "").strip().splitlines()[-1:] if code == 0 else []
    return path[0] if path and os.path.isabs(path[0]) else ""


def flutter_root():
    found = shutil.which("flutter") or login_shell_flutter()
    if found:
        return os.path.dirname(os.path.dirname(os.path.realpath(found)))
    guess = os.path.join(home(), "develop", "flutter")
    exe = os.path.join(guess, "bin", "flutter.bat" if IS_WIN else "flutter")
    return guess if os.path.exists(exe) else ""


def check_flutter():
    root = flutter_root()
    if not root:
        return row("flutter", "Flutter SDK", "missing", "", "Flutter नाही. मी स्वतः install करेन, तुम्हाला काही करायचं नाही.")
    on_path = bool(shutil.which("flutter") or login_shell_flutter())
    ver = ""
    try:  # read the version file; running flutter could download its own tools on first run
        with open(os.path.join(root, "bin", "cache", "flutter.version.json"), encoding="utf-8") as fh:
            d = json.load(fh)
        ver = f"{d.get('frameworkVersion', '')} · {d.get('channel', '')}".strip(" ·")
    except (OSError, ValueError):
        try:
            with open(os.path.join(root, "version"), encoding="utf-8") as fh:
                ver = fh.read().strip()
        except OSError:
            pass
    if IS_WIN and not os.path.exists(os.path.join(root, "bin", "flutter.bat")):  # NOT TESTED
        return row("flutter", "Flutter SDK", "missing", ver,
                   "flutter.bat गायब आहे (antivirus ने काढला असेल).", root)
    if not ver:
        return row("flutter", "Flutter SDK", "warning", "?", "Flutter आहे पण अजून एकदाही चालवलेलं नाही.", root)
    if not on_path:
        return row("flutter", "Flutter SDK", "warning", ver, "Flutter आहे, पण PATH मध्ये नाही.", root)
    return row("flutter", "Flutter SDK", "ok", ver, "Flutter आहे.", root)


def studio_home():
    """Android Studio install folder, or ''."""
    if IS_MAC:
        # TEST ONLY: SIGNAL_TEST_APPS_DIR makes a fake home look at its own Applications folder instead of
        # the real /Applications (system-wide). Students never set it.
        bases = [os.environ["SIGNAL_TEST_APPS_DIR"]] if os.environ.get("SIGNAL_TEST_APPS_DIR") else \
            ["/Applications", os.path.join(home(), "Applications")]
        for base in bases:
            app = os.path.join(base, "Android Studio.app")
            if os.path.isdir(app):
                return app
    if IS_WIN:  # NOT TESTED
        for base in (os.environ.get("ProgramFiles", r"C:\Program Files"), os.environ.get("LOCALAPPDATA", "")):
            d = os.path.join(base, "Android", "Android Studio")
            if base and os.path.exists(os.path.join(d, "bin", "studio64.exe")):
                return d
    return ""


def check_studio():
    app = studio_home()
    if not app:
        return row("studio", "Android Studio", "missing", "",
                   "Android Studio नाही. एक-दोन बटनं तुम्हाला दाबावी लागतील.")
    ver = ""
    if IS_MAC:
        try:
            with open(os.path.join(app, "Contents", "Info.plist"), "rb") as fh:
                ver = plistlib.load(fh).get("CFBundleShortVersionString", "")
        except (OSError, ValueError):
            pass
    else:  # NOT TESTED
        try:
            with open(os.path.join(app, "product-info.json"), encoding="utf-8") as fh:
                ver = json.load(fh).get("version", "")
        except (OSError, ValueError):
            pass
    return row("studio", "Android Studio", "ok", ver, "Android Studio आहे.", app)


def sdk_home():
    for key in ("ANDROID_HOME", "ANDROID_SDK_ROOT"):
        v = os.environ.get(key)
        if v and os.path.isdir(v):
            return v
    if IS_MAC:
        d = os.path.join(home(), "Library", "Android", "sdk")
    elif IS_WIN:  # NOT TESTED
        d = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Android", "Sdk")
    else:
        d = os.path.join(home(), "Android", "Sdk")
    return d if os.path.isdir(d) else ""


def check_sdk():
    sdk = sdk_home()
    if not sdk:
        return row("sdk", "Android SDK", "missing", "", "Android SDK नाही. Android Studio पहिल्यांदा उघडल्यावर येईल.")
    plats = sorted((os.path.basename(p) for p in glob.glob(os.path.join(sdk, "platforms", "android-*"))), key=version_key)
    tools = os.path.isdir(os.path.join(sdk, "platform-tools"))
    if not plats:
        return row("sdk", "Android SDK", "missing", "", "SDK फोल्डर आहे पण Android platform नाही.", sdk)
    ver = plats[-1].replace("android-", "API ")
    if not tools:
        return row("sdk", "Android SDK", "warning", ver, "SDK आहे, पण platform-tools नाही.", sdk)
    return row("sdk", "Android SDK", "ok", ver, "Android SDK आहे.", sdk)


def sdkmanager_path(sdk):
    name = "sdkmanager.bat" if IS_WIN else "sdkmanager"
    return os.path.join(sdk, "cmdline-tools", "latest", "bin", name) if sdk else ""


def check_cmdline():
    sdk = sdk_home()
    if not sdk:
        return row("cmdline", "Command-line Tools", "missing", "", "आधी Android SDK लागेल.")
    sm = sdkmanager_path(sdk)
    if os.path.exists(sm):
        ver = read_props(os.path.join(sdk, "cmdline-tools", "latest", "source.properties"), "Pkg.Revision")
        return row("cmdline", "Command-line Tools", "ok", ver, "Command-line Tools आहेत.")
    others = glob.glob(os.path.join(sdk, "cmdline-tools", "*", "bin"))
    if others:
        return row("cmdline", "Command-line Tools", "warning", "",
                   "Command-line Tools आहेत पण 'latest' फोल्डरमध्ये नाहीत.")
    return row("cmdline", "Command-line Tools", "missing", "", "Command-line Tools नाहीत. मी स्वतः install करेन.")


def java_home():
    app = studio_home()
    if app:
        jbr = os.path.join(app, "Contents", "jbr", "Contents", "Home") if IS_MAC else os.path.join(app, "jbr")
        if os.path.isfile(os.path.join(jbr, "release")):
            return jbr, "Android Studio सोबतचा"
    jh = os.environ.get("JAVA_HOME", "")
    if jh and os.path.isfile(os.path.join(jh, "release")):
        return jh, "JAVA_HOME"
    return "", ""


def check_java():
    jh, src = java_home()
    if not jh:
        return row("java", "Java", "missing", "", "Java नाही. Android Studio सोबत आपोआप येतो.")
    ver = read_props(os.path.join(jh, "release"), "JAVA_VERSION")
    return row("java", "Java", "ok", ver, f"Java आहे ({src}).", jh)


def parse_licences(text):
    """('ok'|'missing'|'unknown', 'accepted/total' or '')."""
    if re.search(r"All SDK package licenses accepted", text or ""):
        return "ok", ""
    m = re.search(r"(\d+) of (\d+) SDK package licen[sc]es? not accepted", text or "")
    if m:
        bad, total = int(m.group(1)), int(m.group(2))
        return "missing", f"{total - bad}/{total}"
    return "unknown", ""


def check_licences():
    sdk = sdk_home()
    sm = sdkmanager_path(sdk)
    jh, _ = java_home()
    if not (sm and os.path.exists(sm) and jh):
        return row("licences", "Android licences", "missing", "", "आधी Command-line Tools आणि Java लागतील.")
    env = dict(os.environ, JAVA_HOME=jh)  # only for this one read-only command
    # List mode: shows each pending licence and answers "n" to every Accept prompt (see licences.py).
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import licences  # sibling script
    try:
        r = licences.drive([sm, "--licenses"], consent=False, env=env, timeout=180)
    except (OSError, TimeoutError) as e:
        return row("licences", "Android licences", "warning", "", "Licences तपासता आल्या नाहीत (इंटरनेट?).", repr(e)[:200])
    state, frac = parse_licences(r["output"])
    if state == "ok":
        return row("licences", "Android licences", "ok", "सर्व accept", "सगळ्या licences accept केल्या आहेत.")
    if state == "missing":
        out = row("licences", "Android licences", "missing", f"{frac} accept",
                  "काही licences अजून accept केलेल्या नाहीत. Screen वरच्या card वर 'मी accept करतो' दाबा.")
        out["pending"] = [{"id": lid, "text": text} for lid, text in sorted(r["texts"].items())]
        return out
    return row("licences", "Android licences", "warning", "", "Licences तपासता आल्या नाहीत (इंटरनेट?).",
               r["output"][-200:])


PHONE = None  # the student's answer ("yes" = real Android phone), set by check_all()
SKIP_REASON = "Android phone वापरणार: emulator ची गरज नाही."


def check_accel():
    if PHONE == "yes":
        return row("accel", "Emulator acceleration", "skip", "", SKIP_REASON)
    sdk = sdk_home()
    exe = os.path.join(sdk, "emulator", "emulator.exe" if IS_WIN else "emulator") if sdk else ""
    if not (exe and os.path.exists(exe)):
        return row("accel", "Emulator acceleration", "missing", "", "Emulator अजून नाही. मी स्वतः install करेन.")
    ver = read_props(os.path.join(sdk, "emulator", "source.properties"), "Pkg.Revision")
    code, out = run([exe, "-accel-check"], timeout=60)
    lines = [l.strip() for l in (out or "").splitlines() if l.strip()]
    how = next((l for l in lines if re.search(r"Hypervisor|WHPX|AEHD|KVM", l)), "")
    if code == 0:
        return row("accel", "Emulator acceleration", "ok", how or f"emulator {ver}", "Virtual phone वेगात चालेल.")
    if IS_WIN:  # NOT TESTED
        return row("accel", "Emulator acceleration", "missing", f"emulator {ver}",
                   "'Windows Hypervisor Platform' चालू नाही. तुम्हाला 3 क्लिक आणि restart करावा लागेल.",
                   " | ".join(lines)[:200])
    return row("accel", "Emulator acceleration", "missing", f"emulator {ver}", "Virtual phone ला वेग मिळत नाही.",
               " | ".join(lines)[:200])


def avd_home():
    if os.environ.get("ANDROID_AVD_HOME"):
        return os.environ["ANDROID_AVD_HOME"]
    user = os.environ.get("ANDROID_USER_HOME") or os.path.join(home(), ".android")
    return os.path.join(user, "avd")


def check_avd():
    if PHONE == "yes":
        return row("avd", "Virtual phone", "skip", "", SKIP_REASON)
    names = sorted(os.path.splitext(os.path.basename(p))[0] for p in glob.glob(os.path.join(avd_home(), "*.ini")))
    if not names:
        return row("avd", "Virtual phone", "missing", "", "Virtual phone नाही. मी स्वतः बनवेन.")
    shown = ", ".join(names[:3]) + (f" +{len(names) - 3}" if len(names) > 3 else "")
    return row("avd", "Virtual phone", "ok", shown, "Virtual phone तयार आहे.")


PHONE_FIX = ("Phone दिसत नाही. (1) दुसरी cable वापरा (फक्त charging ची cable चालत नाही). (2) Phone unlock करा, "
             "'Allow USB debugging' आलं तर Allow दाबा. (3) USB debugging चालू आहे का ते पाहा.")


def parse_adb(text):
    """adb devices -l → (status, version, reason). Emulators are ignored: this row is about a real phone."""
    phones = []
    for line in (text or "").splitlines():
        parts = line.split()
        if len(parts) < 2 or line.startswith("List of devices") or parts[0].startswith("emulator-"):
            continue
        model = next((p.split(":", 1)[1] for p in parts[2:] if p.startswith("model:")), parts[0])
        phones.append((parts[1], model.replace("_", " ")))
    good = [m for s, m in phones if s == "device"]
    if good:
        return "ok", good[0], "Phone जोडलेला आहे ✓"
    if any(s == "unauthorized" for s, _ in phones):
        return "missing", "Allow बाकी", "Phone वर 'Allow USB debugging?' आलं आहे: 'Always allow' वर tick करा आणि Allow दाबा."
    return "missing", "", PHONE_FIX


def check_phone():
    """Only on the phone path. Reads `adb devices -l` (read-only)."""
    sdk = sdk_home()
    adb = os.path.join(sdk, "platform-tools", "adb.exe" if IS_WIN else "adb") if sdk else ""
    if not (adb and os.path.exists(adb)):
        return row("phone", "Phone connected", "missing", "", "आधी Android SDK (platform-tools) लागेल.")
    code, out = run([adb, "devices", "-l"], timeout=30)
    status, ver, reason = parse_adb(out if code == 0 else "")
    return row("phone", "Phone connected", status, ver, reason)


def check_signal():
    claude = shutil.which("claude")
    if not claude:
        return row("signal", "Signal", "missing", "", "Claude Code सापडला नाही.")
    code, out = run([claude, "plugin", "list", "--json"], timeout=60)
    try:
        plugins = json.loads(out) if code == 0 else []
    except ValueError:
        plugins = []
    mine = [p for p in plugins if str(p.get("id", "")).startswith("signal@")]
    if not mine:
        return row("signal", "Signal", "missing", "", "Signal install केलेलं नाही.")
    on = [p for p in mine if p.get("enabled")]
    p = (on or mine)[0]
    if not on:
        return row("signal", "Signal", "warning", p.get("version", ""), "Signal आहे पण बंद (disabled) आहे.")
    return row("signal", "Signal", "ok", p.get("version", ""), "Signal आहे.")


CHECKS = [check_os, check_cpu, None, check_ram, check_git, check_flutter, check_studio, check_sdk,
          check_cmdline, check_licences, check_java, check_accel, check_avd, "phone", check_signal]


def check_all(owner=False, phone=None, doctor=False):
    global PHONE
    PHONE = phone
    rows = []
    for fn in CHECKS:
        if fn is None:
            rows.append(check_disk(owner, phone))
            continue
        if fn == "phone":
            if phone == "yes":
                rows.append(check_phone())
            continue
        try:
            rows.append(fn())
        except Exception as e:  # one broken check must not hide the others
            name = fn.__name__.replace("check_", "")
            rows.append(row(name, name, "warning", "", "हे तपासता आलं नाही.", repr(e)[:200]))
    counts = {s: sum(1 for r in rows if r["status"] == s) for s in ("ok", "warning", "missing", "skip")}
    return {
        "schema": 1,
        "checkedOn": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "os": "mac" if IS_MAC else "windows" if IS_WIN else sys.platform,
        "tested": TESTED,
        "owner": owner,
        "phone": phone,
        "ask": [] if phone else ["phone"],  # the screen shows the phone card until the student answers
        "counts": counts,
        "ready": is_ready(rows, phone),
        "rows": rows,
        "doctor": flutter_doctor_lines() if doctor else [],
    }


def is_ready(rows, phone):
    """Ready = nothing ✗ AND the device row for the student's path is ✓: "Phone connected" on the phone
    path, "Virtual phone" otherwise. flutter doctor's "Connected device" line is never used (it also
    counts macOS and Chrome as devices)."""
    by_id = {r["id"]: r for r in rows}
    device = by_id.get("phone" if phone == "yes" else "avd")
    return all(r["status"] != "missing" for r in rows) and bool(device) and device["status"] == "ok"


def flutter_doctor_lines():
    """The Flutter / Android lines of `flutter doctor` for the final screen (read-only)."""
    root = flutter_root()
    exe = os.path.join(root, "bin", "flutter.bat" if IS_WIN else "flutter") if root else ""
    if not (exe and os.path.exists(exe)):
        return []
    code, out = run([exe, "doctor"], timeout=600)
    return doctor_lines(out)


def doctor_lines(out):
    """Keep only the Flutter, Android toolchain and Connected device sections (with their own sub-lines)."""
    keep, section = [], False
    for line in (out or "").splitlines():
        s = line.strip()
        if re.match(r"\[.\] ", s):  # a section header like "[✓] Flutter (...)"
            section = bool(re.match(r"\[.\] (Flutter|Android toolchain|Connected device)", s))
            if section:
                keep.append(s)
        elif section and line.startswith("    ") and s:
            keep.append(s)
    return keep[:8]


def write_out(result, out_dir, screen):
    os.makedirs(out_dir, exist_ok=True)
    # Licence texts go to their own files; the card links to them ("पूर्ण text वाचा").
    for r in result["rows"]:
        for item in r.get("pending", []):
            if "text" in item:
                safe = re.sub(r"[^A-Za-z0-9_.-]", "_", item["id"])
                rel = f"licences/{safe}.txt"
                os.makedirs(os.path.join(out_dir, "licences"), exist_ok=True)
                with open(os.path.join(out_dir, rel), "w", encoding="utf-8") as fh:
                    fh.write(item.pop("text") + "\n")
                item["file"] = rel
    text = json.dumps(result, ensure_ascii=False, indent=2)
    with open(os.path.join(out_dir, "setup-check.json"), "w", encoding="utf-8") as fh:
        fh.write(text + "\n")
    # file:// pages can't fetch JSON, but they can load a script: the screen reads this copy.
    with open(os.path.join(out_dir, "setup-check.js"), "w", encoding="utf-8") as fh:
        fh.write("// Written by check_laptop.py. Same data as setup-check.json.\nwindow.SIGNAL_SETUP = " + text + ";\n")
    if screen:
        shutil.copyfile(screen, os.path.join(out_dir, "setup-screen.html"))
    return os.path.join(out_dir, "setup-screen.html")


def open_screen(path):
    if IS_MAC:
        run(["open", path], timeout=20)
    elif IS_WIN:  # NOT TESTED
        os.startfile(path)  # only opens the page


def main(argv=None):
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser(description="Read-only laptop check for Signal setup.")
    ap.add_argument("--out", default=os.path.join(home(), "signal-setup"), help="folder for results + screen")
    ap.add_argument("--owner", action="store_true", help="course owner's laptop: low disk is a warning, not a stop")
    ap.add_argument("--open", action="store_true", help="open the screen in the browser")
    ap.add_argument("--no-screen", action="store_true", help="write results only")
    ap.add_argument("--doctor", action="store_true", help="also run flutter doctor for the final screen")
    ap.add_argument("--phone", choices=("yes", "no"),
                    help="the student's answer to 'तुमच्याकडे Android phone आहे का?' (saved for later checks)")
    args = ap.parse_args(argv)
    screen = None if args.no_screen else os.path.join(os.path.dirname(here), "templates", "setup-screen.html")
    if args.phone:
        save_choice(args.out, "phone", args.phone)
    phone = load_choices(args.out).get("phone")
    result = check_all(owner=args.owner, phone=phone if phone in ("yes", "no") else None, doctor=args.doctor)
    page = write_out(result, args.out, screen)
    for r in result["rows"]:
        mark = {"ok": "✓", "warning": "!", "missing": "✗", "skip": "–"}[r["status"]]
        print(f"{mark} {r['label']:<24} {r['version']:<28} {r['reason']}")
    c = result["counts"]
    print(f"\n{c['ok']} ok · {c['warning']} warning · {c['missing']} missing · results: {args.out}")
    if not TESTED:
        print("NOTE: Windows checks are not tested yet.")
    if args.open and not args.no_screen:
        open_screen(page)
    return 0


if __name__ == "__main__":
    sys.exit(main())
