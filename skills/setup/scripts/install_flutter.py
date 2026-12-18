#!/usr/bin/env python3
"""Signal setup: install Flutter (macOS) into ~/develop/flutter and add it to PATH (decision D6).

Steps: download the official stable zip from Flutter's own release list (resumes after a cut, 6 tries:
downloads.py) → check its SHA-256 →
unzip into ~/develop → add ONE marked block to the shell settings file (backup first, never twice) →
run `flutter --version` once (the first run downloads more and can take minutes) → re-run the check.

  python3 install_flutter.py            install
  python3 install_flutter.py --undo     remove the PATH block (restore the backup). ~/develop/flutter
                                        is left alone: the student removes it in Finder if wanted.

Never: sudo, a password, Homebrew, overwriting ~/develop/flutter, deleting anything except a broken
download this script itself made. macOS only (Windows not built yet).
Progress goes into setup-check.json / setup-check.js ("install") so the screen shows it.
Python standard library only.
"""

import argparse
import datetime
import json
import os
import platform
import shutil
import subprocess
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import downloads  # sibling script: resumable download, retries, log

RELEASES = os.environ.get("SIGNAL_FLUTTER_RELEASES",
                          "https://storage.googleapis.com/flutter_infra_release/releases/releases_macos.json")
START = "# >>> Signal setup: Flutter PATH >>>"
END = "# <<< Signal setup: Flutter PATH <<<"
LINE = 'export PATH="$HOME/develop/flutter/bin:$PATH"'  # docs.flutter.dev/install/manual (zsh, ~/.zprofile)
HERE = os.path.dirname(os.path.abspath(__file__))

OK, STOP, FAILED, EXISTS = 0, 2, 3, 4


def home():
    return os.path.expanduser("~")


def out_dir():
    return os.path.join(home(), "signal-setup")


UNDO_COPY = "install_flutter.py"  # copied into ~/signal-setup at install time: a path that never changes


def block():
    # Points at the copy in ~/signal-setup, not the plugin's versioned folder (that moves on update).
    return f"{START}\n# Added by Signal setup. Undo: python3 ~/signal-setup/{UNDO_COPY} --undo\n{LINE}\n{END}\n"


def copy_for_undo():
    """Put this script in ~/signal-setup so the undo line in the PATH block always works."""
    os.makedirs(out_dir(), exist_ok=True)
    dest = os.path.join(out_dir(), UNDO_COPY)
    if os.path.abspath(__file__) != os.path.abspath(dest):
        shutil.copyfile(os.path.abspath(__file__), dest)
    return dest


# ---------- screen status ----------

def status(stage, message, percent=None, error=False, tool="flutter"):
    """Write install progress into setup-check.json/js so the screen can show it."""
    d = out_dir()
    os.makedirs(d, exist_ok=True)
    path = os.path.join(d, "setup-check.json")
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        data = {"schema": 1, "rows": [], "counts": {}}
    data["install"] = {"tool": tool, "stage": stage, "message": message, "percent": percent,
                       "error": error, "at": datetime.datetime.now().astimezone().isoformat(timespec="seconds")}
    text = json.dumps(data, ensure_ascii=False, indent=2)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text + "\n")
    with open(os.path.join(d, "setup-check.js"), "w", encoding="utf-8") as fh:
        fh.write("// Written by check_laptop.py / install_flutter.py.\nwindow.SIGNAL_SETUP = " + text + ";\n")
    print(f"[{stage}] {message}" + (f" {percent}%" if percent is not None else ""), flush=True)


def stop(code, stage, message):
    status(stage, message, error=True)
    return code


# ---------- shell file ----------

def shell_file():
    """(path, shell name) for the student's login shell, or (None, name)."""
    sh = os.path.basename(os.environ.get("SHELL", "/bin/zsh")) or "zsh"
    if sh == "zsh":
        return os.path.join(home(), ".zprofile"), sh  # what the Flutter docs use on macOS
    if sh == "bash":
        return os.path.join(home(), ".bash_profile"), sh  # Not verified on docs.flutter.dev for macOS
    return None, sh


def state_path():
    return os.path.join(out_dir(), "flutter-install.json")


def add_path_block(rc):
    """Add the block once. Backup first. Returns 'added' or 'already'."""
    existed = os.path.exists(rc)
    old = ""
    if existed:
        with open(rc, encoding="utf-8", errors="surrogateescape") as fh:
            old = fh.read()
    if START in old:
        return "already"
    backup = rc + ".signal-backup"
    if existed and not os.path.exists(backup):
        shutil.copy2(rc, backup)
    add = ("" if old == "" or old.endswith("\n") else "\n") + ("\n" if old else "") + block()
    with open(rc, "a", encoding="utf-8", errors="surrogateescape") as fh:
        fh.write(add)
    os.makedirs(out_dir(), exist_ok=True)
    with open(state_path(), "w", encoding="utf-8") as fh:
        json.dump({"rc": rc, "existed": existed, "backup": backup if existed else None, "added": add}, fh, indent=2)
    return "added"


def remove_path_block(rc=None):
    """Undo: put the shell file back exactly as it was. Returns a short result string."""
    st = {}
    try:
        with open(state_path(), encoding="utf-8") as fh:
            st = json.load(fh)
    except (OSError, ValueError):
        pass
    rc = rc or st.get("rc") or shell_file()[0]
    if not rc or not os.path.exists(rc):
        return "no file"
    with open(rc, encoding="utf-8", errors="surrogateescape") as fh:
        cur = fh.read()
    if START not in cur:
        return "no block"
    added = st.get("added")
    if added and cur.endswith(added):  # nothing changed after us: exact restore
        rest = cur[: -len(added)]
    else:  # the student edited the file later: cut only our marked lines
        a, b = cur.index(START), cur.index(END) + len(END)
        rest = cur[:a].rstrip("\n") + ("\n" if cur[:a].strip() else "") + cur[b:].lstrip("\n")
    # If Signal created the file, it is left empty (never deleted): an empty file changes nothing.
    with open(rc, "w", encoding="utf-8", errors="surrogateescape") as fh:
        fh.write(rest)
    return "restored"


# ---------- download ----------

def pick_release():
    with urllib.request.urlopen(RELEASES, timeout=60) as r:
        data = json.load(r)
    stable = data["current_release"]["stable"]
    arch = "arm64" if platform.machine() == "arm64" else "x64"
    for rel in data["releases"]:
        if rel["hash"] == stable and rel.get("dart_sdk_arch", "x64") == arch:
            return data["base_url"] + "/" + rel["archive"], rel["sha256"], rel["version"]
    raise LookupError(f"no stable release for {arch}")


def remove_own(path):
    """Delete a file this script downloaded (after a good install). Nothing else."""
    for p in (path, path + ".part"):
        if os.path.exists(p) and os.path.dirname(os.path.abspath(p)) == os.path.join(out_dir(), "downloads"):
            os.remove(p)


def get_zip(url, want):
    """Resumable download with retries and a log (downloads.py). Returns (path, problem)."""
    dest = os.path.join(out_dir(), "downloads", url.rsplit("/", 1)[-1])
    return downloads.fetch(url, dest, want, out_dir=out_dir(), label="Flutter download करतोय…",
                           tool="flutter", status=status)


# ---------- install ----------

def install():
    h = home()
    if platform.system() != "Darwin":
        return stop(STOP, "error", "Flutter install अजून फक्त Mac वर आहे. Windows नंतर येईल.")
    if " " in h:
        return stop(STOP, "error", f"तुमच्या user folder च्या नावात space आहे ({h}). Flutter ला space असलेला "
                                   "path चालत नाही. शिक्षकांना विचारा.")
    target = os.path.join(h, "develop", "flutter")
    if os.path.lexists(target):
        return stop(EXISTS, "error", f"{target} आधीच आहे. मी त्याला हात लावणार नाही. काय करायचं ते सांगा.")
    rc, sh = shell_file()
    if not rc:
        return stop(STOP, "error", f"तुमचा shell ({sh}) अजून support नाही. शिक्षकांना विचारा.")

    status("download", "Flutter download करतोय…", 0)
    try:
        url, want, version = pick_release()
    except (OSError, ValueError, LookupError) as e:
        return stop(FAILED, "error", f"Flutter ची release list मिळाली नाही (इंटरनेट?). {e}")
    zpath, problem = get_zip(url, want)
    if not zpath:
        msg = ("Download केलेली file खराब आहे (checksum जुळत नाही). नंतर पुन्हा प्रयत्न करा."
               if problem == "checksum" else
               downloads.fail_message("Flutter", os.path.join(out_dir(), "downloads", url.rsplit("/", 1)[-1])))
        return stop(FAILED, "error", msg)

    status("unzip", "Unzip करतोय…")
    os.makedirs(os.path.dirname(target), exist_ok=True)
    p = subprocess.run(["/usr/bin/unzip", "-q", "-n", zpath, "-d", os.path.dirname(target)],
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    exe = os.path.join(target, "bin", "flutter")
    if p.returncode != 0 or not os.path.exists(exe):
        return stop(FAILED, "error", "Unzip नीट झालं नाही. " + (p.stdout or "")[-200:])

    status("path", f"PATH मध्ये Flutter जोडतोय ({os.path.basename(rc)})…")
    copy_for_undo()
    added = add_path_block(rc)

    status("firstrun", "Flutter पहिल्यांदा चालवतोय. थोडा वेळ लागेल…")
    env = dict(os.environ, PATH=os.path.join(target, "bin") + os.pathsep + os.environ.get("PATH", ""))
    try:
        fr = subprocess.run([exe, "--version"], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True, env=env, timeout=1800)
        first = (fr.stdout or "").strip().splitlines()
    except subprocess.TimeoutExpired:
        return stop(FAILED, "error", "Flutter चा पहिला run 30 मिनिटांत संपला नाही. पुन्हा चालवा.")
    if fr.returncode != 0:
        return stop(FAILED, "error", "Flutter चा पहिला run नीट झाला नाही. " + "\n".join(first[-3:])[-200:])

    # Checksum was OK and `flutter --version` works: only now remove the downloaded zip (~2 GB).
    remove_own(zpath)

    # Re-check (the Flutter row reads PATH the way a new Terminal does).
    subprocess.run([sys.executable, os.path.join(HERE, "check_laptop.py"), "--out", out_dir()] +
                   (["--owner"] if os.environ.get("SIGNAL_OWNER") else []),
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    status("done", f"Flutter {version} install झालं. नवीन Terminal मध्ये flutter चालेल.", 100)
    print("\n".join(first[:2]))
    print(f"PATH block: {added} in {rc}")
    return OK


def main(argv=None):
    ap = argparse.ArgumentParser(description="Install Flutter for Signal setup (macOS).")
    ap.add_argument("--undo", action="store_true", help="remove the PATH block (restore the shell file)")
    args = ap.parse_args(argv)
    if args.undo:
        res = remove_path_block()
        print(f"PATH block: {res}. ~/develop/flutter is untouched: remove it in Finder if you don't want it.")
        return OK
    return install()


if __name__ == "__main__":
    sys.exit(main())
