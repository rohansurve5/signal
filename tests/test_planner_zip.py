"""tools/build_planner_zip.py: the committed Planner ZIP is current, folder-rooted, and each rule fails on bad input."""
from __future__ import annotations

import io
import os
import shutil
import tempfile
import unittest
import zipfile

from helpers import ROOT, load, write

zipper = load("tools/build_planner_zip.py", "build_planner_zip")
GOOD = '---\nname: "signal-planner"\ndescription: "Plan an app."\n---\n\n# Planner\n'


class RealRepo(unittest.TestCase):
    def test_committed_zip_matches_the_source_folder(self):
        self.assertEqual(zipper.main(["--root", ROOT, "--check"]), 0)

    def test_zip_has_the_skill_folder_at_its_top(self):
        with zipfile.ZipFile(os.path.join(ROOT, "planner", "signal-planner.zip")) as zf:
            names = zf.namelist()
        self.assertIn("signal-planner/SKILL.md", names)
        self.assertTrue(all(n.startswith("signal-planner/") for n in names))

    def test_planner_skill_has_no_problems(self):
        self.assertEqual(zipper.problems(os.path.join(ROOT, "planner", "signal-planner")), [])


class BadInput(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.skill = os.path.join(self.tmp, "planner", "signal-planner")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_missing_skill_file(self):
        os.makedirs(self.skill)
        self.assertIn("SKILL.md is missing", " ".join(zipper.problems(self.skill)))
        self.assertEqual(zipper.main(["--root", self.tmp]), 2)

    def test_no_frontmatter(self):
        write(self.skill, "SKILL.md", "# Planner\n")
        self.assertIn("no frontmatter", " ".join(zipper.problems(self.skill)))

    def test_name_must_match_folder(self):
        write(self.skill, "SKILL.md", GOOD.replace('"signal-planner"', '"planner"'))
        self.assertIn("not the folder name", " ".join(zipper.problems(self.skill)))

    def test_folder_name_must_be_lowercase_hyphen(self):
        bad = os.path.join(self.tmp, "Signal_Planner")
        write(bad, "SKILL.md", GOOD.replace('"signal-planner"', '"Signal_Planner"'))
        self.assertIn("lowercase", " ".join(zipper.problems(bad)))

    def test_description_limits(self):
        write(self.skill, "SKILL.md", GOOD.replace('"Plan an app."', '""'))
        self.assertIn("0 characters", " ".join(zipper.problems(self.skill)))
        write(self.skill, "SKILL.md", GOOD.replace("Plan an app.", "x" * 201))
        self.assertIn("201 characters", " ".join(zipper.problems(self.skill)))
        write(self.skill, "SKILL.md", GOOD.replace("Plan an app.", "x" * 200))
        self.assertEqual(zipper.problems(self.skill), [])

    def test_missing_or_stale_zip_fails_check(self):
        write(self.skill, "SKILL.md", GOOD)
        self.assertEqual(zipper.main(["--root", self.tmp, "--check"]), 1)
        self.assertEqual(zipper.main(["--root", self.tmp]), 0)
        self.assertEqual(zipper.main(["--root", self.tmp, "--check"]), 0)
        write(self.skill, "SKILL.md", GOOD + "More.\n")
        self.assertEqual(zipper.main(["--root", self.tmp, "--check"]), 1)

    def test_junk_files_are_left_out(self):
        write(self.skill, "SKILL.md", GOOD)
        write(self.skill, ".DS_Store", "junk")
        names = zipfile.ZipFile(io.BytesIO(zipper.build_bytes(self.skill))).namelist()
        self.assertEqual(names, ["signal-planner/SKILL.md"])


if __name__ == "__main__":
    unittest.main()
