"""No file from getdesign.md, or made from one, may live in this plugin (getdesign.md licence §3: no
redistribution, no public repository). The app-designer skill downloads such files at run time into the
owner's app folder only. This test fails the gate if one is ever committed here."""
from __future__ import annotations

import os
import re
import tempfile
import unittest

from helpers import ROOT, write

SKIP_DIRS = {".git", "__pycache__", "node_modules"}
TEXT_EXT = {".md", ".markdown", ".txt", ".yaml", ".yml", ".json", ".html", ".css", ".dart", ".py", ".js"}


def derived(path):
    """Why a file looks like a getdesign.md DESIGN.md (or a conversion of one), else None."""
    if os.path.basename(path) in ("DESIGN.md", "source-DESIGN.md"):
        return "a file named DESIGN.md"
    if os.path.splitext(path)[1].lower() not in TEXT_EXT:
        return None
    try:
        with open(path, encoding="utf-8") as fh:
            head = fh.read(4000)
    except (UnicodeDecodeError, OSError):
        return None
    if not head.startswith("---\n"):
        return None
    front = head.split("\n---", 1)[0]
    if re.search(r"^analyzedBy:", front, re.M):
        return "front matter has analyzedBy:"
    if re.search(r"^source:\s*['\"]?https://getdesign\.md/", front, re.M):
        return "front matter has a getdesign.md source:"
    if re.search(r"^version:\s*alpha\s*$", front, re.M) and re.search(r"^(colors|typography):", front, re.M):
        return "front matter has the DESIGN.md token layout"
    return None


def scan(root):
    found = []
    for base, dirs, names in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for name in names:
            path = os.path.join(base, name)
            why = derived(path)
            if why:
                found.append(f"{os.path.relpath(path, root)}: {why}")
    return found


class NoGetdesignFiles(unittest.TestCase):
    def test_plugin_holds_no_getdesign_file(self):
        self.assertEqual(scan(ROOT), [], "remove these: getdesign.md files are downloaded at run time only")

    def test_scan_catches_each_kind(self):
        with tempfile.TemporaryDirectory() as tmp:
            write(tmp, "a/DESIGN.md", "anything")
            write(tmp, "b/look.md", "---\nanalyzedBy: getdesign.md\n---\n")
            write(tmp, "c/look.md", '---\nsource: "https://getdesign.md/design-md/x"\n---\n')
            write(tmp, "d/look.md", "---\nversion: alpha\nname: X\ncolors:\n  primary: \"#000000\"\n---\n")
            write(tmp, "e/SKILL.md", "---\nname: ok\ndescription: fine\n---\n")
            found = scan(tmp)
        self.assertEqual(len(found), 4, found)
        self.assertFalse(any(f.startswith("e/") for f in found))


if __name__ == "__main__":
    unittest.main()
