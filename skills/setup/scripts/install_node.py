#!/usr/bin/env python3
"""Signal setup: install Node.js (macOS) into ~/develop/node and add it to PATH, the same way as Flutter.

/signal:design lists the free design files with `npx getdesign@latest list`, which needs Node 18+.

Steps: read Node's own release list (nodejs.org/dist/index.json) and pick the newest LTS → download the
official .tar.gz for the Mac's chip (resumes after a cut: downloads.py) → check its SHA-256 against
the release's SHASUMS256.txt → unpack into ~/develop/node → add ONE marked block to the shell settings
file (backup first, never twice) → run `node --version` once → re-run the check.

  python3 install_node.py            install
  python3 install_node.py --undo     remove the PATH block (restore the shell file). ~/develop/node is
                                     left alone: the student removes it in Finder if wanted.

Never: sudo, a password, Homebrew, the .pkg installer, overwriting ~/develop/node, deleting anything
except files this script itself downloaded. macOS only (Windows not built yet).
Progress goes into setup-check.json / setup-check.js ("install", tool "node") so the screen shows it.
Python standard library only.
"""

import argparse
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tarfile
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import downloads  # sibling script: resumable download, retries, log
import install_flutter as fl  # sibling: screen status, shell file, home folder
from lang import T

DIST = os.environ.get("SIGNAL_NODE_DIST", "https://nodejs.org/dist")
START = "# >>> Signal setup: Node PATH >>>"
END = "# <<< Signal setup: Node PATH <<<"
LINE = 'export PATH="$HOME/develop/node/bin:$PATH"'
HERE = os.path.dirname(os.path.abspath(__file__))
UNDO_COPY = "install_node.py"
OK, STOP, FAILED, EXISTS = 0, 2, 3, 4


def block():
    return f"{START}\n# Added by Signal setup. Undo: python3 ~/signal-setup/{UNDO_COPY} --undo\n{LINE}\n{END}\n"


def status(stage, message, percent=None, error=False, tool="node"):
    fl.status(stage, message, percent, error, tool="node")


def stop(code, message):
    status("error", message, error=True)
    return code


def state_path():
    return os.path.join(fl.out_dir(), "node-install.json")


def copy_for_undo():
    """This script and its siblings in ~/signal-setup, so the undo line in the PATH block always works."""
    os.makedirs(fl.out_dir(), exist_ok=True)
    for name in (UNDO_COPY, "install_flutter.py", "downloads.py", "lang.py"):
        src, dest = os.path.join(HERE, name), os.path.join(fl.out_dir(), name)
        if os.path.abspath(src) != os.path.abspath(dest):
            shutil.copyfile(src, dest)


def add_path_block(rc):
    """Add the block once. Backup first. Returns 'added' or 'already'."""
    existed = os.path.exists(rc)
    old = ""
    if existed:
        with open(rc, encoding="utf-8", errors="surrogateescape") as fh:
            old = fh.read()
    if START in old:
        return "already"
    backup = rc + ".signal-node-backup"
    if existed and not os.path.exists(backup):
        shutil.copy2(rc, backup)
    add = ("" if old == "" or old.endswith("\n") else "\n") + ("\n" if old else "") + block()
    with open(rc, "a", encoding="utf-8", errors="surrogateescape") as fh:
        fh.write(add)
    os.makedirs(fl.out_dir(), exist_ok=True)
    with open(state_path(), "w", encoding="utf-8") as fh:
        json.dump({"rc": rc, "existed": existed, "backup": backup if existed else None, "added": add}, fh, indent=2)
    return "added"


def remove_path_block():
    st = {}
    try:
        with open(state_path(), encoding="utf-8") as fh:
            st = json.load(fh)
    except (OSError, ValueError):
        pass
    rc = st.get("rc") or fl.shell_file()[0]
    if not rc or not os.path.exists(rc):
        return "no file"
    with open(rc, encoding="utf-8", errors="surrogateescape") as fh:
        cur = fh.read()
    if START not in cur:
        return "no block"
    added = st.get("added")
    if added and cur.endswith(added):
        rest = cur[: -len(added)]
    else:
        a, b = cur.index(START), cur.index(END) + len(END)
        rest = cur[:a].rstrip("\n") + ("\n" if cur[:a].strip() else "") + cur[b:].lstrip("\n")
    with open(rc, "w", encoding="utf-8", errors="surrogateescape") as fh:
        fh.write(rest)
    return "restored"


def pick_release(opener=urllib.request.urlopen):
    """(url, sha256, version) of the newest LTS .tar.gz for this Mac's chip, from Node's own lists."""
    arch = "arm64" if platform.machine() == "arm64" else "x64"
    with opener(f"{DIST}/index.json", timeout=60) as r:
        releases = json.load(r)
    rel = next((x for x in releases if x.get("lts") and f"osx-{arch}-tar" in x.get("files", [])), None)
    if not rel:
        raise LookupError(f"no LTS release for darwin-{arch}")
    ver = rel["version"]
    name = f"node-{ver}-darwin-{arch}.tar.gz"
    with opener(f"{DIST}/{ver}/SHASUMS256.txt", timeout=60) as r:
        sums = r.read().decode("utf-8", "replace")
    m = re.search(r"^([0-9a-f]{64})\s+" + re.escape(name) + r"$", sums, re.M)
    if not m:
        raise LookupError(f"no checksum for {name}")
    return f"{DIST}/{ver}/{name}", m.group(1), ver


def safe_members(tf, top):
    """Only regular files, folders and links that stay inside the one top folder."""
    for mem in tf.getmembers():
        parts = mem.name.split("/")
        if parts[0] != top or ".." in parts or mem.name.startswith("/"):
            raise ValueError(f"unexpected path in the archive: {mem.name}")
        if mem.islnk() or mem.issym():
            target = os.path.normpath(os.path.join(os.path.dirname(mem.name), mem.linkname))
            if target.split("/")[0] != top:
                raise ValueError(f"link leaves the folder: {mem.name}")
        yield mem


def install():
    h = fl.home()
    if platform.system() != "Darwin":
        return stop(STOP, T("Node install अजून फक्त Mac वर आहे. Windows नंतर येईल.",
                            "Node install अभी सिर्फ Mac पर है. Windows बाद में आएगा.",
                            "Node install works only on a Mac for now. Windows comes later."))
    target = os.path.join(h, "develop", "node")
    if os.path.lexists(target):
        return stop(EXISTS, T(f"{target} आधीच आहे. मी त्याला हात लावणार नाही. काय करायचं ते सांगा.",
                              f"{target} पहले से है. मैं उसे नहीं छेड़ूँगा. बताइए क्या करना है.",
                              f"{target} is already there. I will not touch it. Tell me what to do."))
    rc, sh = fl.shell_file()
    if not rc:
        return stop(STOP, T(f"तुमचा shell ({sh}) अजून support नाही. शिक्षकांना विचारा.",
                            f"आपका shell ({sh}) अभी support नहीं है. शिक्षक से पूछिए.",
                            f"Your shell ({sh}) is not supported yet. Ask your teacher."))

    label = T("Node download करतोय…", "Node download कर रहा हूँ…", "Downloading Node…")
    status("download", label, 0)
    try:
        url, want, version = pick_release()
    except (OSError, ValueError, LookupError) as e:
        return stop(FAILED, T(f"Node ची release list मिळाली नाही (इंटरनेट?). {e}",
                              f"Node की release list नहीं मिली (इंटरनेट?). {e}",
                              f"Could not get Node's release list (internet?). {e}"))
    dest = os.path.join(fl.out_dir(), "downloads", url.rsplit("/", 1)[-1])
    path, problem = downloads.fetch(url, dest, want, out_dir=fl.out_dir(), label=label, tool="node", status=status)
    if not path:
        return stop(FAILED, T("Download केलेली file खराब आहे (checksum जुळत नाही). नंतर पुन्हा try करा.",
                              "Download की हुई file खराब है (checksum मेल नहीं खाता). बाद में फिर try करें.",
                              "The downloaded file is broken (checksum does not match). Try again later.")
                    if problem == "checksum" else downloads.fail_message("Node", dest))

    status("unzip", T("Unzip करतोय…", "Unzip कर रहा हूँ…", "Unpacking…"))
    top = os.path.basename(dest)[: -len(".tar.gz")]
    develop = os.path.dirname(target)
    os.makedirs(develop, exist_ok=True)
    tmp = os.path.join(develop, top)
    if os.path.lexists(tmp):
        return stop(EXISTS, T(f"{tmp} आधीच आहे. मी त्याला हात लावणार नाही.",
                              f"{tmp} पहले से है. मैं उसे नहीं छेड़ूँगा.",
                              f"{tmp} is already there. I will not touch it."))
    try:
        with tarfile.open(path, "r:gz") as tf:
            tf.extractall(develop, members=list(safe_members(tf, top)))
        os.rename(tmp, target)
    except (OSError, tarfile.TarError, ValueError) as e:
        return stop(FAILED, T(f"Unzip नीट झालं नाही. {e}", f"Unzip ठीक से नहीं हुआ. {e}", f"Unpacking failed. {e}"))
    exe = os.path.join(target, "bin", "node")

    status("path", T(f"PATH मध्ये Node जोडतोय ({os.path.basename(rc)})…",
                     f"PATH में Node जोड़ रहा हूँ ({os.path.basename(rc)})…",
                     f"Adding Node to PATH ({os.path.basename(rc)})…"))
    copy_for_undo()
    added = add_path_block(rc)

    p = subprocess.run([exe, "--version"], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, text=True, timeout=60)
    if p.returncode != 0:
        return stop(FAILED, T("Node चालला नाही. ", "Node नहीं चला. ", "Node did not run. ") + (p.stdout or "")[-200:])
    for f in (dest, dest + ".part", dest + ".part.json"):  # only our own download
        if os.path.exists(f):
            os.remove(f)

    subprocess.run([sys.executable, os.path.join(HERE, "check_laptop.py"), "--out", fl.out_dir()] +
                   (["--owner"] if os.environ.get("SIGNAL_OWNER") else []),
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    status("done", T(f"Node {version} install झालं. नवीन Terminal मध्ये node चालेल.",
                     f"Node {version} install हो गया. नए Terminal में node चलेगा.",
                     f"Node {version} is installed. It works in a new Terminal."), 100)
    print(p.stdout.strip())
    print(f"PATH block: {added} in {rc}")
    return OK


def main(argv=None):
    ap = argparse.ArgumentParser(description="Install Node.js for Signal setup (macOS).")
    ap.add_argument("--undo", action="store_true", help="remove the PATH block (restore the shell file)")
    args = ap.parse_args(argv)
    if args.undo:
        print(f"PATH block: {remove_path_block()}. ~/develop/node is untouched: remove it in Finder if you don't want it.")
        return OK
    return install()


if __name__ == "__main__":
    sys.exit(main())
