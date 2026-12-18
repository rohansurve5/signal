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

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lang  # sibling: the student's language (mr / hi / en)
from lang import T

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
            return row("os", "Operating system", "ok", f"macOS {ver}", T("macOS चालेल.", "macOS चलेगा.", "macOS is fine."))
        return row("os", "Operating system", "missing", f"macOS {ver}",
                   T("macOS 13 किंवा नवीन लागतो. आधी macOS update करा.", "macOS 13 या नया चाहिए. पहले macOS update करें.", "Needs macOS 13 or newer. Update macOS first."))
    if IS_WIN:  # NOT TESTED
        build = int((platform.version().split(".") + ["0", "0", "0"])[2] or 0)
        name = f"Windows {platform.release()} (build {build})"
        if build >= WIN_MIN_BUILD:
            return row("os", "Operating system", "ok", name, T("Windows चालेल.", "Windows चलेगा.", "Windows is fine."))
        return row("os", "Operating system", "missing", name, T("Windows 10 (1809) किंवा नवीन लागतो.", "Windows 10 (1809) या नया चाहिए.", "Needs Windows 10 (1809) or newer."))
    return row("os", "Operating system", "missing", platform.system(), T("हा कोर्स Mac आणि Windows साठी आहे.", "यह कोर्स Mac और Windows के लिए है.", "This course is for Mac and Windows."))


def check_cpu():
    m = platform.machine().lower()
    if IS_WIN:  # NOT TESTED
        arch = os.environ.get("PROCESSOR_ARCHITECTURE", m).lower()
        if "arm" in arch:
            return row("cpu", "Processor", "missing", "ARM64",
                       T("Android Studio ARM Windows वर चालत नाही. दुसरा लॅपटॉप लागेल.", "Android Studio ARM Windows पर नहीं चलता. दूसरा लैपटॉप चाहिए.", "Android Studio does not run on ARM Windows. You need another laptop."))
        return row("cpu", "Processor", "ok", "x64", T("प्रोसेसर चालेल.", "प्रोसेसर चलेगा.", "Processor is fine."))
    if m == "arm64":
        return row("cpu", "Processor", "ok", "Apple chip (arm64)", T("प्रोसेसर चालेल.", "प्रोसेसर चलेगा.", "Processor is fine."))
    return row("cpu", "Processor", "warning", "Intel (x86_64)",
               T("Intel Mac चालेल, पण Flutter पुढे फक्त Apple chip ला support करणार आहे.", "Intel Mac चलेगा, पर आगे Flutter सिर्फ Apple chip को support करेगा.", "An Intel Mac works, but Flutter will later support only Apple chips."))


def check_disk(owner, phone=None):
    free = shutil.disk_usage(home()).free / GB
    ver = T(f"{int(free)} GB मोकळी", f"{int(free)} GB खाली", f"{int(free)} GB free")  # rounded down, like `df -g`: never overstate free space
    need, android = disk_need(phone)
    how = {"yes": " phone", "no": " emulator"}.get(phone, "")
    parts = f"Android{how} {android} + Flutter {DISK_FLUTTER_GB} + download {DISK_ZIP_GB}"
    hint = "" if phone else T(f" Android phone असेल तर {disk_need('yes')[0]} GB पुरे.", f" Android phone हो तो {disk_need('yes')[0]} GB काफी है.", f" With an Android phone, {disk_need('yes')[0]} GB is enough.")
    if free >= need:
        out = row("disk", "Free disk space", "ok", ver, T(f"पुरेशी जागा आहे ({need} GB लागते: {parts}).", f"काफी जगह है ({need} GB चाहिए: {parts}).", f"Enough space ({need} GB needed: {parts})."))
    elif owner:
        out = row("disk", "Free disk space", "warning", ver,
                  T(f"{need} GB लागते ({parts}). शिक्षकाचा Mac आहे म्हणून फक्त सूचना, थांबत नाही.{hint}", f"{need} GB चाहिए ({parts}). शिक्षक का Mac है इसलिए सिर्फ सूचना, रुकेगा नहीं.{hint}", f"{need} GB needed ({parts}). This is the teacher's Mac, so only a note, setup goes on.{hint}"))
    else:
        out = row("disk", "Free disk space", "missing", ver,
                  T(f"किमान {need} GB मोकळी जागा लागते ({parts}). आधी जागा मोकळी करा.{hint}", f"कम से कम {need} GB खाली जगह चाहिए ({parts}). पहले जगह खाली करें.{hint}", f"Needs at least {need} GB free ({parts}). Free up space first.{hint}"))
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
        return row("ram", "Memory (RAM)", "ok", ver, T("RAM पुरेशी आहे.", "RAM काफी है.", "Enough RAM."))
    if gb >= RAM_MIN_GB:
        return row("ram", "Memory (RAM)", "warning", ver,
                   T("चालेल, पण virtual phone हळू चालेल (16 GB चांगली).", "चलेगा, पर virtual phone धीरे चलेगा (16 GB अच्छा है).", "Works, but the virtual phone will be slow (16 GB is better)."))
    return row("ram", "Memory (RAM)", "missing", ver, T("किमान 8 GB RAM लागते.", "कम से कम 8 GB RAM चाहिए.", "Needs at least 8 GB RAM."))


# ---------- tools ----------

def check_git():
    if IS_MAC:
        # Don't run `git` first: on a fresh Mac it opens the install dialog.
        code, _ = run(["xcode-select", "-p"], timeout=10)
        if code != 0:
            return row("git", "Git", "missing", "", T("Git नाही. Apple ची एक छोटी खिडकी येईल, तिथे Install दाबा.", "Git नहीं है. Apple की एक छोटी window आएगी, वहाँ Install दबाएँ.", "Git is missing. A small Apple window will open: click Install there."))
    git = shutil.which("git")
    if not git:
        return row("git", "Git", "missing", "", T("Git नाही. पुढच्या स्टेपमध्ये install करू.", "Git नहीं है. अगली स्टेप में install करेंगे.", "Git is missing. We install it in the next step."))
    code, out = run([git, "--version"], timeout=20)
    m = re.search(r"git version (\S+)", out or "")
    if code == 0 and m:
        return row("git", "Git", "ok", m.group(1), T("Git आहे.", "Git है.", "Git is there."))
    return row("git", "Git", "warning", "", T("Git सापडला पण चालला नाही.", "Git मिला पर चला नहीं.", "Git was found but did not run."), out.strip()[:200])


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
        return row("flutter", "Flutter SDK", "missing", "", T("Flutter नाही. मी स्वतः install करेन, तुम्हाला काही करायचं नाही.", "Flutter नहीं है. मैं खुद install करूँगा, आपको कुछ नहीं करना.", "Flutter is missing. I will install it myself; you don't have to do anything."))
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
                   T("flutter.bat गायब आहे (antivirus ने काढला असेल).", "flutter.bat गायब है (शायद antivirus ने हटाया).", "flutter.bat is missing (an antivirus may have removed it)."), root)
    if not ver:
        return row("flutter", "Flutter SDK", "warning", "?", T("Flutter आहे पण अजून एकदाही चालवलेलं नाही.", "Flutter है पर अभी तक एक बार भी चलाया नहीं.", "Flutter is there but has never run yet."), root)
    if not on_path:
        return row("flutter", "Flutter SDK", "warning", ver, T("Flutter आहे, पण PATH मध्ये नाही.", "Flutter है, पर PATH में नहीं.", "Flutter is there, but not on PATH."), root)
    return row("flutter", "Flutter SDK", "ok", ver, T("Flutter आहे.", "Flutter है.", "Flutter is there."), root)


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


NODE_MIN = 18  # getdesign (the design list in /signal:design) needs Node 18+ (its package.json "engines")


def login_shell_which(tool):
    """Where a NEW Terminal finds `tool` (login shell settings, e.g. ~/.zprofile), or ''."""
    if IS_WIN:
        return ""
    sh = os.environ.get("SHELL", "/bin/zsh")
    if os.path.basename(sh) not in ("zsh", "bash") or not os.path.exists(sh):
        return ""
    cmd = [sh, "-l", "-c", f"command -v {tool}"]
    if os.environ.get("SIGNAL_TEST_NO_GLOBAL_RCS") and os.path.basename(sh) == "zsh":
        cmd = [sh, "-o", "no_global_rcs", "-l", "-c", f"command -v {tool}"]  # TEST ONLY, as for flutter
    code, out = run(cmd, timeout=30)
    path = (out or "").strip().splitlines()[-1:] if code == 0 else []
    return path[0] if path and os.path.isabs(path[0]) else ""


def check_node():
    """Node.js: /signal:design lists the free design files with `npx getdesign@latest list`."""
    on_path = shutil.which("node") or login_shell_which("node")
    exe = on_path or os.path.join(home(), "develop", "node", "bin", "node.exe" if IS_WIN else "node")
    if not os.path.exists(exe):
        return row("node", "Node.js", "missing", "",
                   T("Node नाही. Design ची list दाखवायला लागतो. मी स्वतः install करेन.",
                     "Node नहीं है. Design की list दिखाने के लिए चाहिए. मैं खुद install करूँगा.",
                     "Node is missing. The design list needs it. I will install it myself."))
    code, out = run([exe, "--version"], timeout=20)
    m = re.match(r"v(\d+)\.(\d+)\.(\d+)", (out or "").strip()) if code == 0 else None
    if not m:
        return row("node", "Node.js", "warning", "",
                   T("Node सापडला पण चालला नाही.", "Node मिला पर चला नहीं.", "Node was found but did not run."), exe)
    ver = m.group(0)
    if int(m.group(1)) < NODE_MIN:
        return row("node", "Node.js", "warning", ver,
                   T(f"Node जुना आहे. {NODE_MIN} किंवा नवीन लागतो.", f"Node पुराना है. {NODE_MIN} या नया चाहिए.",
                     f"Node is too old. Needs {NODE_MIN} or newer."), exe)
    if not on_path:
        return row("node", "Node.js", "warning", ver,
                   T("Node आहे, पण PATH मध्ये नाही.", "Node है, पर PATH में नहीं.", "Node is there, but not on PATH."), exe)
    return row("node", "Node.js", "ok", ver, T("Node आहे.", "Node है.", "Node is there."), exe)


def check_studio():
    app = studio_home()
    if not app:
        return row("studio", "Android Studio", "missing", "",
                   T("Android Studio नाही. एक-दोन बटनं तुम्हाला दाबावी लागतील.", "Android Studio नहीं है. एक-दो बटन आपको दबाने होंगे.", "Android Studio is missing. You will click one or two buttons."))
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
    return row("studio", "Android Studio", "ok", ver, T("Android Studio आहे.", "Android Studio है.", "Android Studio is there."), app)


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
        return row("sdk", "Android SDK", "missing", "", T("Android SDK नाही. Android Studio पहिल्यांदा उघडल्यावर येईल.", "Android SDK नहीं है. Android Studio पहली बार खोलने पर आएगा.", "Android SDK is missing. It comes when Android Studio opens the first time."))
    plats = sorted((os.path.basename(p) for p in glob.glob(os.path.join(sdk, "platforms", "android-*"))), key=version_key)
    tools = os.path.isdir(os.path.join(sdk, "platform-tools"))
    if not plats:
        return row("sdk", "Android SDK", "missing", "", T("SDK फोल्डर आहे पण Android platform नाही.", "SDK folder है पर Android platform नहीं.", "The SDK folder is there but has no Android platform."), sdk)
    ver = plats[-1].replace("android-", "API ")
    if not tools:
        return row("sdk", "Android SDK", "warning", ver, T("SDK आहे, पण platform-tools नाही.", "SDK है, पर platform-tools नहीं.", "The SDK is there, but platform-tools is missing."), sdk)
    return row("sdk", "Android SDK", "ok", ver, T("Android SDK आहे.", "Android SDK है.", "Android SDK is there."), sdk)


def sdkmanager_path(sdk):
    name = "sdkmanager.bat" if IS_WIN else "sdkmanager"
    return os.path.join(sdk, "cmdline-tools", "latest", "bin", name) if sdk else ""


def check_cmdline():
    sdk = sdk_home()
    if not sdk:
        return row("cmdline", "Command-line Tools", "missing", "", T("आधी Android SDK लागेल.", "पहले Android SDK चाहिए.", "Needs the Android SDK first."))
    sm = sdkmanager_path(sdk)
    if os.path.exists(sm):
        ver = read_props(os.path.join(sdk, "cmdline-tools", "latest", "source.properties"), "Pkg.Revision")
        return row("cmdline", "Command-line Tools", "ok", ver, T("Command-line Tools आहेत.", "Command-line Tools हैं.", "Command-line Tools are there."))
    others = glob.glob(os.path.join(sdk, "cmdline-tools", "*", "bin"))
    if others:
        return row("cmdline", "Command-line Tools", "warning", "",
                   T("Command-line Tools आहेत पण 'latest' फोल्डरमध्ये नाहीत.", "Command-line Tools हैं पर 'latest' folder में नहीं.", "Command-line Tools are there but not in the 'latest' folder."))
    return row("cmdline", "Command-line Tools", "missing", "", T("Command-line Tools नाहीत. मी स्वतः install करेन.", "Command-line Tools नहीं हैं. मैं खुद install करूँगा.", "Command-line Tools are missing. I will install them myself."))


def java_home():
    app = studio_home()
    if app:
        jbr = os.path.join(app, "Contents", "jbr", "Contents", "Home") if IS_MAC else os.path.join(app, "jbr")
        if os.path.isfile(os.path.join(jbr, "release")):
            return jbr, T("Android Studio सोबतचा", "Android Studio वाला", "bundled with Android Studio")
    jh = os.environ.get("JAVA_HOME", "")
    if jh and os.path.isfile(os.path.join(jh, "release")):
        return jh, "JAVA_HOME"
    return "", ""


def check_java():
    jh, src = java_home()
    if not jh:
        return row("java", "Java", "missing", "", T("Java नाही. Android Studio सोबत आपोआप येतो.", "Java नहीं है. Android Studio के साथ अपने-आप आता है.", "Java is missing. It comes with Android Studio."))
    ver = read_props(os.path.join(jh, "release"), "JAVA_VERSION")
    return row("java", "Java", "ok", ver, T(f"Java आहे ({src}).", f"Java है ({src}).", f"Java is there ({src})."), jh)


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
        return row("licences", "Android licences", "missing", "", T("आधी Command-line Tools आणि Java लागतील.", "पहले Command-line Tools और Java चाहिए.", "Needs Command-line Tools and Java first."))
    env = dict(os.environ, JAVA_HOME=jh)  # only for this one read-only command
    # List mode: shows each pending licence and answers "n" to every Accept prompt (see licences.py).
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import licences  # sibling script
    try:
        r = licences.drive([sm, "--licenses"], consent=False, env=env, timeout=180)
    except (OSError, TimeoutError) as e:
        return row("licences", "Android licences", "warning", "", T("Licences तपासता आल्या नाहीत (इंटरनेट?).", "Licences check नहीं हो पाईं (इंटरनेट?).", "Could not check the licences (internet?)."), repr(e)[:200])
    state, frac = parse_licences(r["output"])
    if state == "ok":
        return row("licences", "Android licences", "ok", T("सर्व accept", "सब accept", "all accepted"), T("सगळ्या licences accept केल्या आहेत.", "सारी licences accept हो गई हैं.", "All licences are accepted."))
    if state == "missing":
        out = row("licences", "Android licences", "missing", f"{frac} accept",
                  T("काही licences अजून accept केलेल्या नाहीत. Screen वरच्या card वर 'मी accept करतो' दाबा.", "कुछ licences अभी accept नहीं हुईं. Screen के card पर 'मैं accept करता हूँ' दबाएँ.", "Some licences are not accepted yet. Click 'I accept' on the card on the screen."))
        out["pending"] = [{"id": lid, "text": text} for lid, text in sorted(r["texts"].items())]
        return out
    return row("licences", "Android licences", "warning", "", T("Licences तपासता आल्या नाहीत (इंटरनेट?).", "Licences check नहीं हो पाईं (इंटरनेट?).", "Could not check the licences (internet?)."),
               r["output"][-200:])


PHONE = None  # the student's answer ("yes" = real Android phone), set by check_all()
def skip_reason():
    return T("Android phone वापरणार: emulator ची गरज नाही.", "Android phone use करेंगे: emulator की ज़रूरत नहीं.", "Using an Android phone: no emulator needed.")


def check_accel():
    if PHONE == "yes":
        return row("accel", "Emulator acceleration", "skip", "", skip_reason())
    sdk = sdk_home()
    exe = os.path.join(sdk, "emulator", "emulator.exe" if IS_WIN else "emulator") if sdk else ""
    if not (exe and os.path.exists(exe)):
        return row("accel", "Emulator acceleration", "missing", "", T("Emulator अजून नाही. मी स्वतः install करेन.", "Emulator अभी नहीं है. मैं खुद install करूँगा.", "The emulator is not there yet. I will install it myself."))
    ver = read_props(os.path.join(sdk, "emulator", "source.properties"), "Pkg.Revision")
    code, out = run([exe, "-accel-check"], timeout=60)
    lines = [l.strip() for l in (out or "").splitlines() if l.strip()]
    how = next((l for l in lines if re.search(r"Hypervisor|WHPX|AEHD|KVM", l)), "")
    if code == 0:
        return row("accel", "Emulator acceleration", "ok", how or f"emulator {ver}", T("Virtual phone वेगात चालेल.", "Virtual phone तेज़ चलेगा.", "The virtual phone will run fast."))
    if IS_WIN:  # NOT TESTED
        return row("accel", "Emulator acceleration", "missing", f"emulator {ver}",
                   T("'Windows Hypervisor Platform' चालू नाही. तुम्हाला 3 क्लिक आणि restart करावा लागेल.", "'Windows Hypervisor Platform' चालू नहीं है. आपको 3 click और restart करना होगा.", "'Windows Hypervisor Platform' is off. You will need 3 clicks and a restart."),
                   " | ".join(lines)[:200])
    return row("accel", "Emulator acceleration", "missing", f"emulator {ver}", T("Virtual phone ला वेग मिळत नाही.", "Virtual phone को speed नहीं मिल रही.", "The virtual phone cannot run fast."),
               " | ".join(lines)[:200])


def avd_home():
    if os.environ.get("ANDROID_AVD_HOME"):
        return os.environ["ANDROID_AVD_HOME"]
    user = os.environ.get("ANDROID_USER_HOME") or os.path.join(home(), ".android")
    return os.path.join(user, "avd")


def check_avd():
    if PHONE == "yes":
        return row("avd", "Virtual phone", "skip", "", skip_reason())
    names = sorted(os.path.splitext(os.path.basename(p))[0] for p in glob.glob(os.path.join(avd_home(), "*.ini")))
    if not names:
        return row("avd", "Virtual phone", "missing", "", T("Virtual phone नाही. मी स्वतः बनवेन.", "Virtual phone नहीं है. मैं खुद बनाऊँगा.", "No virtual phone. I will make one myself."))
    shown = ", ".join(names[:3]) + (f" +{len(names) - 3}" if len(names) > 3 else "")
    return row("avd", "Virtual phone", "ok", shown, T("Virtual phone तयार आहे.", "Virtual phone तैयार है.", "The virtual phone is ready."))


def phone_fix():
    return T("Phone दिसत नाही. (1) दुसरी cable वापरा (फक्त charging ची cable चालत नाही). (2) Phone unlock करा, "
             "'Allow USB debugging' आलं तर Allow दाबा. (3) USB debugging चालू आहे का ते पाहा.",
             "Phone नहीं दिख रहा. (1) दूसरी cable लगाएँ (सिर्फ charging वाली cable नहीं चलती). (2) Phone unlock करें, "
             "'Allow USB debugging' आए तो Allow दबाएँ. (3) देखें कि USB debugging चालू है.",
             "The phone is not showing. (1) Try another cable (a charge-only cable does not work). (2) Unlock "
             "the phone; if 'Allow USB debugging' shows, tap Allow. (3) Check that USB debugging is on.")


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
        return "ok", good[0], T("Phone जोडलेला आहे ✓", "Phone जुड़ा हुआ है ✓", "Phone connected ✓")
    if any(s == "unauthorized" for s, _ in phones):
        return "missing", T("Allow बाकी", "Allow बाकी", "Allow pending"), T("Phone वर 'Allow USB debugging?' आलं आहे: 'Always allow' वर tick करा आणि Allow दाबा.", "Phone पर 'Allow USB debugging?' आया है: 'Always allow' पर tick करें और Allow दबाएँ.", "The phone shows 'Allow USB debugging?': tick 'Always allow' and tap Allow.")
    return "missing", "", phone_fix()


def check_phone():
    """Only on the phone path. Reads `adb devices -l` (read-only)."""
    sdk = sdk_home()
    adb = os.path.join(sdk, "platform-tools", "adb.exe" if IS_WIN else "adb") if sdk else ""
    if not (adb and os.path.exists(adb)):
        return row("phone", "Phone connected", "missing", "", T("आधी Android SDK (platform-tools) लागेल.", "पहले Android SDK (platform-tools) चाहिए.", "Needs the Android SDK (platform-tools) first."))
    code, out = run([adb, "devices", "-l"], timeout=30)
    status, ver, reason = parse_adb(out if code == 0 else "")
    return row("phone", "Phone connected", status, ver, reason)


def check_signal():
    claude = shutil.which("claude")
    if not claude:
        return row("signal", "Signal", "missing", "", T("Claude Code सापडला नाही.", "Claude Code नहीं मिला.", "Claude Code was not found."))
    code, out = run([claude, "plugin", "list", "--json"], timeout=60)
    try:
        plugins = json.loads(out) if code == 0 else []
    except ValueError:
        plugins = []
    mine = [p for p in plugins if str(p.get("id", "")).startswith("signal@")]
    if not mine:
        return row("signal", "Signal", "missing", "", T("Signal install केलेलं नाही.", "Signal install नहीं है.", "Signal is not installed."))
    on = [p for p in mine if p.get("enabled")]
    p = (on or mine)[0]
    if not on:
        return row("signal", "Signal", "warning", p.get("version", ""), T("Signal आहे पण बंद (disabled) आहे.", "Signal है पर बंद (disabled) है.", "Signal is there but turned off (disabled)."))
    return row("signal", "Signal", "ok", p.get("version", ""), T("Signal आहे.", "Signal है.", "Signal is there."))


CHECKS = [check_os, check_cpu, None, check_ram, check_git, check_flutter, check_node, check_studio, check_sdk,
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
            rows.append(row(name, name, "warning", "", T("हे तपासता आलं नाही.", "यह check नहीं हो पाया.", "Could not check this."), repr(e)[:200]))
    counts = {s: sum(1 for r in rows if r["status"] == s) for s in ("ok", "warning", "missing", "skip")}
    return {
        "schema": 1,
        "checkedOn": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "os": "mac" if IS_MAC else "windows" if IS_WIN else sys.platform,
        "tested": TESTED,
        "owner": owner,
        "lang": lang.current(),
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
    ap.add_argument("--lang", choices=lang.LANGS,
                    help="the language the student writes in: mr, hi or en (saved for later scripts and the screen)")
    args = ap.parse_args(argv)
    if args.lang:
        save_choice(args.out, "lang", args.lang)
    lang.set_lang(args.lang or lang.current(args.out))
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
