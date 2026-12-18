#!/usr/bin/env python3
"""Signal setup: install Android Studio on a Mac, one step at a time.

  install --student-accepted-terms   ONLY after the student clicked accept on the terms card
                                     and said yes in chat. Downloads the official .dmg for the Mac's chip
                                     from developer.android.com/studio, checks its SHA-256 (from the same
                                     page), copies "Android Studio.app" into Applications, verifies the
                                     app's code signature, then deletes the .dmg.
  open-wizard                        opens Android Studio so its Setup Wizard starts (the student clicks).
  after-wizard                       after the wizard: adds the official command-line tools if missing
                                     (checksum from the same page), then re-checks.

Never: sudo, a password, overwriting an existing Android Studio, deleting anything except a download
this script made (a broken one, or a good one after a good install). macOS only. Python stdlib only.
"""

import argparse
import glob
import html
import os
import platform
import re
import shutil
import subprocess
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import downloads  # sibling script: resumable download, retries, log
from lang import T  # sibling script: the student's language (mr / hi / en)
import install_flutter as common  # sibling script: status(), out_dir(), remove_own()

PAGE = os.environ.get("SIGNAL_STUDIO_PAGE", "https://developer.android.com/studio")
TERMS = "https://developer.android.com/studio/terms"
APP = "Android Studio.app"
OK, STOP, FAILED, EXISTS, REFUSED, NOT_YET = 0, 2, 3, 4, 5, 6


def status(stage, message, percent=None, error=False):
    common.status(stage, message, percent, error, tool="studio")


def stop(code, message):
    status("error", message, error=True)
    return code


def arch():
    return "arm" if platform.machine() == "arm64" else "intel"


def parse_page(text):
    """{filename: (url, sha256)} for the Mac .dmg files and Mac command-line tools on the download page."""
    urls = {os.path.basename(u): u for u in re.findall(r'(?:https|file)://[^"\'\s<>]+\.(?:dmg|zip)', text)}
    flat = html.unescape(re.sub(r"<[^>]+>", " | ", text))
    found = {}
    pat = r"(android-studio-[\w.-]+?-mac(?:_arm)?\.dmg|commandlinetools-mac_(?:arm64|x86_64)-\d+_latest\.zip)" \
          r"[\s|]+[\d.]+\s*[GM]B[\s|]+([0-9a-f]{64})"
    for name, sha in re.findall(pat, flat):
        if name in urls and name not in found:
            found[name] = (urls[name], sha)
    return found


def pick(found, kind):
    """kind 'dmg' or 'cmdline' → (name, url, sha) for this Mac's chip."""
    for name, (url, sha) in found.items():
        if kind == "dmg" and name.endswith(".dmg") and (name.endswith("_arm.dmg") == (arch() == "arm")):
            return name, url, sha
        if kind == "cmdline" and name.startswith("commandlinetools-mac_") and \
                (("arm64" in name) == (arch() == "arm")):
            return name, url, sha
    raise LookupError(f"no {kind} for this Mac on the download page")


def fetch_page():
    with urllib.request.urlopen(PAGE, timeout=60) as r:
        return r.read().decode("utf-8", errors="replace")


def get_file(name, url, want, label):
    """Resumable download into ~/signal-setup/downloads with retries, SHA-256 and a log (downloads.py)."""
    dest = os.path.join(common.out_dir(), "downloads", name)
    return downloads.fetch(url, dest, want, out_dir=common.out_dir(), label=label, tool="studio", status=status)


def download_problem(problem, what, name):
    if problem == "checksum":
        return T("Download केलेली file खराब आहे (checksum जुळत नाही). नंतर पुन्हा प्रयत्न करा.",
                 "Download की हुई file खराब है (checksum मैच नहीं हो रहा). थोड़ी देर बाद फिर से try कीजिए.",
                 "The downloaded file is broken (checksum does not match). Please try again later.")
    return downloads.fail_message(what, os.path.join(common.out_dir(), "downloads", name))


def apps_dirs(given):
    if given:
        return [given]
    return ["/Applications", os.path.join(common.home(), "Applications")]


def installed_app(given=None):
    for d in apps_dirs(given):
        p = os.path.join(d, APP)
        if os.path.exists(p):
            return p
    return ""


def run(cmd, timeout=600):
    return subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          text=True, timeout=timeout)


def install(accepted, apps_dir=None):
    if not accepted:
        print("Refusing: the student has not accepted the Android Studio terms on the card "
              "(--student-accepted-terms missing). Nothing was run.")
        return REFUSED
    if platform.system() != "Darwin":
        return stop(STOP, T("Android Studio install अजून फक्त Mac वर आहे.", "Android Studio install अभी सिर्फ़ Mac पर है.",
                          "Android Studio install works only on a Mac for now."))
    have = installed_app(apps_dir)
    if have:
        return stop(EXISTS, T(f"Android Studio आधीच आहे ({have}). मी त्याला हात लावणार नाही.",
                            f"Android Studio पहले से है ({have}). मैं उसे हाथ नहीं लगाऊँगा.",
                            f"Android Studio is already there ({have}). I won't touch it."))
    # /Applications if this user can write there (no password); else ~/Applications (also no password).
    target_dir = apps_dir or ("/Applications" if os.access("/Applications", os.W_OK)
                              else os.path.join(common.home(), "Applications"))
    target = os.path.join(target_dir, APP)

    status("download", T("Android Studio download करतोय…", "Android Studio download कर रहा हूँ…", "Downloading Android Studio…"), 0)
    try:
        name, url, want = pick(parse_page(fetch_page()), "dmg")
    except (OSError, LookupError) as e:
        return stop(FAILED, T(f"Android Studio चं download page मिळालं नाही (इंटरनेट?). {e}",
                            f"Android Studio का download page नहीं मिला (इंटरनेट?). {e}",
                            f"Could not open the Android Studio download page (internet?). {e}"))
    dmg, problem = get_file(name, url, want, T("Android Studio download करतोय…", "Android Studio download कर रहा हूँ…", "Downloading Android Studio…"))
    if not dmg:
        return stop(FAILED, download_problem(problem, "Android Studio", name))

    where = os.path.basename(target_dir)
    status("copy", T(f"Android Studio {where} मध्ये copy करतोय… Mac ने password किंवा click "
                     "मागितलं तर ते तुम्ही स्वतः करा. Claude password कधीच टाकणार नाही.",
                     f"Android Studio {where} में copy कर रहा हूँ… Mac password या click माँगे "
                     "तो वो आप खुद कीजिए. Claude password कभी नहीं डालेगा.",
                     f"Copying Android Studio into {where}… If the Mac asks for a password or a click, "
                     "do it yourself. Claude never types your password."))
    mnt = os.path.join(common.out_dir(), f"mnt-{os.getpid()}")
    os.makedirs(mnt, exist_ok=True)
    att = run(["/usr/bin/hdiutil", "attach", "-nobrowse", "-readonly", "-noautoopen", "-mountpoint", mnt, dmg])
    if att.returncode != 0:
        os.rmdir(mnt)  # the empty folder this script made
        return stop(FAILED, T("Download केलेली file उघडता आली नाही. ", "Download की हुई file खुल नहीं पाई. ",
                            "Could not open the downloaded file. ") + att.stdout[-200:])
    try:
        src = os.path.join(mnt, APP)
        if not os.path.isdir(src):
            apps = glob.glob(os.path.join(mnt, "*.app"))
            src = apps[0] if apps else ""
        if not src:
            return stop(FAILED, T("Download मध्ये Android Studio.app सापडलं नाही.", "Download में Android Studio.app नहीं मिला.",
                                "Android Studio.app was not in the download."))
        os.makedirs(target_dir, exist_ok=True)
        cp = run(["/usr/bin/ditto", src, target], timeout=1800)
        if cp.returncode != 0:
            return stop(FAILED, T("Copy नीट झालं नाही. ", "Copy ठीक से नहीं हुआ. ", "Copy did not work. ") + cp.stdout[-200:])
    finally:
        run(["/usr/bin/hdiutil", "detach", mnt], timeout=120)
        if os.path.isdir(mnt) and not os.listdir(mnt):
            os.rmdir(mnt)  # the empty folder this script made

    status("verify", T("Android Studio नीट copy झालं का ते तपासतोय (code signature)…",
                        "Android Studio ठीक से copy हुआ या नहीं, check कर रहा हूँ (code signature)…",
                        "Checking that Android Studio copied correctly (code signature)…"))
    sig = run(["/usr/bin/codesign", "--verify", "--deep", "--strict", target], timeout=1800)
    if sig.returncode != 0:
        return stop(FAILED, T("Android Studio चा code signature जुळत नाही. शिक्षकांना विचारा. ",
                            "Android Studio का code signature मैच नहीं हो रहा. शिक्षक से पूछिए. ",
                            "Android Studio's code signature does not match. Ask your teacher. ") + sig.stdout[-200:])

    common.remove_own(dmg)  # good install: the ~1.5 GB .dmg is no longer needed
    status("wizard", T("Android Studio install झालं. आता Setup Wizard: screen वरचं card पाहा, एका वेळी एक click.",
                        "Android Studio install हो गया. अब Setup Wizard: screen पर card देखिए, एक बार में एक click.",
                        "Android Studio is installed. Now the Setup Wizard: look at the card on the screen, "
                        "one click at a time."))
    print(f"Installed: {target}")
    return OK


def open_wizard(apps_dir=None):
    app = installed_app(apps_dir)
    if not app:
        return stop(STOP, T("Android Studio सापडलं नाही. आधी install करा.", "Android Studio नहीं मिला. पहले install कीजिए.",
                          "Android Studio not found. Install it first."))
    status("wizard", T("Android Studio उघडतोय. Setup Wizard: screen वरचं card पाहा, एका वेळी एक click.",
                        "Android Studio खोल रहा हूँ. Setup Wizard: screen पर card देखिए, एक बार में एक click.",
                        "Opening Android Studio. Setup Wizard: look at the card on the screen, one click at a time."))
    run(["/usr/bin/open", app], timeout=60)
    return OK


def after_wizard(owner=False):
    sys.path.insert(0, HERE)
    import check_laptop as cl  # sibling script
    sdk = cl.sdk_home()
    if not sdk or not glob.glob(os.path.join(sdk, "platforms", "android-*")):
        return stop(NOT_YET, T("Android SDK अजून आलं नाही. Setup Wizard मध्ये Finish दाबलं का? मग पुन्हा तपासू.",
                             "Android SDK अभी तक नहीं आया. Setup Wizard में Finish दबाया? फिर से check करेंगे.",
                             "The Android SDK is not there yet. Did you click Finish in the Setup Wizard? "
                             "Then we check again."))
    latest = os.path.join(sdk, "cmdline-tools", "latest")
    if not os.path.exists(os.path.join(latest, "bin", "sdkmanager")):
        if os.path.lexists(latest):
            return stop(EXISTS, T(f"{latest} आधीच आहे पण त्यात sdkmanager नाही. मी त्याला हात लावणार नाही.",
                                f"{latest} पहले से है पर उसमें sdkmanager नहीं है. मैं उसे हाथ नहीं लगाऊँगा.",
                                f"{latest} is already there but has no sdkmanager in it. I won't touch it."))
        status("cmdline", T("Command-line Tools download करतोय…", "Command-line Tools download कर रहा हूँ…",
                           "Downloading Command-line Tools…"), 0)
        try:
            name, url, want = pick(parse_page(fetch_page()), "cmdline")
        except (OSError, LookupError) as e:
            return stop(FAILED, T(f"Download page मिळालं नाही (इंटरनेट?). {e}", f"Download page नहीं मिला (इंटरनेट?). {e}",
                                f"Could not open the download page (internet?). {e}"))
        z, problem = get_file(name, url, want, T("Command-line Tools download करतोय…", "Command-line Tools download कर रहा हूँ…",
                                                "Downloading Command-line Tools…"))
        if not z:
            return stop(FAILED, download_problem(problem, "Command-line Tools", name))
        tmp = os.path.join(sdk, "cmdline-tools", f".signal-unzip-{os.getpid()}")
        os.makedirs(tmp)
        uz = run(["/usr/bin/unzip", "-q", "-n", z, "-d", tmp])
        inner = os.path.join(tmp, "cmdline-tools")
        if uz.returncode != 0 or not os.path.isdir(inner):
            return stop(FAILED, T("Command-line Tools unzip नीट झालं नाही.", "Command-line Tools का unzip ठीक से नहीं हुआ.",
                                "Command-line Tools unzip did not work."))
        os.rename(inner, latest)  # layout from developer.android.com/tools/sdkmanager: cmdline-tools/latest/
        os.rmdir(tmp)  # now empty: the folder this script made
        common.remove_own(z)
    run([sys.executable, os.path.join(HERE, "check_laptop.py"), "--out", common.out_dir()] +
        (["--owner"] if owner else []), timeout=600)
    status("done", T("Android Studio, SDK आणि Command-line Tools तयार ✓", "Android Studio, SDK और Command-line Tools तैयार ✓",
                      "Android Studio, SDK and Command-line Tools ready ✓"), 100)
    return OK


def main(argv=None):
    ap = argparse.ArgumentParser(description="Install Android Studio for Signal setup (macOS).")
    ap.add_argument("step", choices=("install", "open-wizard", "after-wizard"))
    ap.add_argument("--student-accepted-terms", action="store_true",
                    help="ONLY after the student clicked accept on the terms card and said yes in chat")
    ap.add_argument("--apps-dir", help="install into this folder instead of /Applications (tests only)")
    ap.add_argument("--owner", action="store_true")
    a = ap.parse_args(argv)
    if a.step == "install":
        return install(a.student_accepted_terms, a.apps_dir)
    if a.step == "open-wizard":
        return open_wizard(a.apps_dir)
    return after_wizard(a.owner)


if __name__ == "__main__":
    sys.exit(main())
