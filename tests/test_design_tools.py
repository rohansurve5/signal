"""design_tools.py (app-designer): the rupee check reads real cmap formats, attribution is added and kept,
and nothing is ever written inside a plugin. No network is used here."""
from __future__ import annotations

import os
import struct
import tempfile
import unittest

from helpers import ROOT, load, write

dt = load("skills/app-designer/scripts/design_tools.py", "design_tools")


def font_with(subtable):
    """A minimal font file: an offset table, one `cmap` table record, and a cmap with one subtable."""
    cmap = struct.pack(">HHHHI", 0, 1, 3, 1, 12) + subtable
    head = struct.pack(">IHHHH", 0x00010000, 1, 16, 0, 0) + struct.pack(">4sIII", b"cmap", 0, 28, len(cmap))
    return head + cmap


def fmt4(start, glyph):
    """Format 4 with one segment mapping `start` to `glyph`, plus the required 0xFFFF end segment."""
    ends, starts = [start, 0xFFFF], [start, 0xFFFF]
    deltas = [glyph - start, 1]  # both fit a signed 16-bit delta for the code points used here
    body = (struct.pack(">7H", 4, 0, 0, 4, 4, 1, 0) + struct.pack(">2H", *ends) + b"\0\0"
            + struct.pack(">2H", *starts) + struct.pack(">2h", *deltas) + struct.pack(">2H", 0, 0))
    return body


def fmt12(start, end, glyph):
    return struct.pack(">HHIII", 12, 0, 28, 0, 1) + struct.pack(">III", start, end, glyph)


SOURCE = "---\nversion: alpha\nname: Exampleco Analysis\ncolors:\n  primary: \"#111111\"\n---\n\n## Overview\n"


class Rupee(unittest.TestCase):
    def check(self, data):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "f.ttf")
            with open(path, "wb") as fh:
                fh.write(data)
            return dt.has_codepoint(path, dt.RUPEE)

    def test_format4_with_rupee(self):
        self.assertTrue(self.check(font_with(fmt4(0x20B9, 5))))

    def test_format4_without_rupee(self):
        self.assertFalse(self.check(font_with(fmt4(0x0041, 5))))

    def test_format12_with_rupee(self):
        self.assertTrue(self.check(font_with(fmt12(0x2000, 0x20FF, 40))))

    def test_format12_without_rupee(self):
        self.assertFalse(self.check(font_with(fmt12(0x0020, 0x007E, 3))))

    def test_rupee_command_exit_codes(self):
        with tempfile.TemporaryDirectory() as tmp:
            yes, no = os.path.join(tmp, "yes.ttf"), os.path.join(tmp, "no.ttf")
            with open(yes, "wb") as fh:
                fh.write(font_with(fmt4(0x20B9, 7)))
            with open(no, "wb") as fh:
                fh.write(font_with(fmt4(0x0041, 7)))
            self.assertEqual(dt.main(["rupee", yes]), 0)
            self.assertEqual(dt.main(["rupee", no]), 1)
            self.assertEqual(dt.main(["rupee", os.path.join(tmp, "missing.ttf")]), 2)

    def test_rupee_on_a_folder_checks_every_font(self):
        with tempfile.TemporaryDirectory() as tmp:
            good = os.path.join(tmp, "good")
            os.makedirs(good)
            with open(os.path.join(good, "Inter[opsz,wght].ttf"), "wb") as fh:  # the bracketed name zsh trips on
                fh.write(font_with(fmt4(0x20B9, 7)))
            with open(os.path.join(good, "OFL.txt"), "w") as fh:
                fh.write("licence")
            self.assertEqual(dt.main(["rupee", good]), 0)
            with open(os.path.join(good, "Other-Regular.ttf"), "wb") as fh:  # one file without ₹: NO wins
                fh.write(font_with(fmt4(0x0041, 7)))
            self.assertEqual(dt.main(["rupee", good]), 1)
            empty = os.path.join(tmp, "empty")
            os.makedirs(empty)
            self.assertEqual(dt.main(["rupee", empty]), 2)


class Attribution(unittest.TestCase):
    def test_lines_are_added_when_missing(self):
        text, added = dt.ensure_attribution(SOURCE, "exampleco")
        self.assertTrue(added)
        front = text.split("\n---", 1)[0]
        self.assertIn("analyzedBy: getdesign.md", front)
        self.assertIn('source: "https://getdesign.md/design-md/exampleco"', front)
        self.assertIn(dt.LICENSE_LINE, front)
        self.assertIn("# Third-party analysis, not affiliated with Exampleco.", front)
        self.assertTrue(text.endswith("## Overview\n"))

    def test_lines_are_kept_when_present(self):
        once, _ = dt.ensure_attribution(SOURCE, "exampleco")
        twice, added = dt.ensure_attribution(once, "exampleco")
        self.assertFalse(added)
        self.assertEqual(once, twice)

    def test_brand_name_forms(self):
        self.assertEqual(dt.brand_of("name: Exampleco-design-analysis\n", "x"), "Exampleco")
        self.assertEqual(dt.brand_of("name: \"Example Co Analysis\"\n", "x"), "Example Co")
        self.assertEqual(dt.brand_of("no name here", "example.app"), "Example")

    def test_not_a_design_file(self):
        with self.assertRaises(ValueError):
            dt.ensure_attribution("<!DOCTYPE html>", "exampleco")


class Place(unittest.TestCase):
    def test_get_refuses_this_plugin(self):
        self.assertTrue(dt.inside_plugin(ROOT))
        self.assertTrue(dt.inside_plugin(os.path.join(ROOT, "skills")))
        self.assertEqual(dt.main(["get", "exampleco", ROOT]), 2)
        self.assertFalse(os.path.exists(os.path.join(ROOT, "design")))

    def test_get_refuses_any_plugin_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            write(tmp, ".claude-plugin/plugin.json", "{}")
            self.assertEqual(dt.main(["get", "exampleco", tmp]), 2)
            self.assertEqual(dt.main(["font", "Inter", tmp]), 2)

    def test_get_refuses_a_bad_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(dt.main(["get", "../etc", tmp]), 2)
            self.assertEqual(dt.main(["get", "Bad Name", tmp]), 2)

    def test_app_folder_is_not_a_plugin(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertFalse(dt.inside_plugin(tmp))


if __name__ == "__main__":
    unittest.main()
