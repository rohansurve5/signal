"""Routing answer keys change only with a written reason in tests/answer-key-log.md.

Each routing-cases file has a fingerprint of its answer columns. The newest log row for that file must carry the
current fingerprint and a reason. Changing an answer without adding a row fails here.
"""
from __future__ import annotations

import hashlib
import os
import re
import unittest

from helpers import ROOT

LOG = os.path.join(ROOT, "tests", "answer-key-log.md")
# file -> indexes of the answer columns (0 = case number)
ANSWER_COLUMNS = {
    "routing-cases.md": (3, 4),
    "routing-cases-flutter.md": (3, 4, 5),
}


def fingerprint(name: str, text: str | None = None) -> str:
    if text is None:
        with open(os.path.join(ROOT, "tests", name), encoding="utf-8") as fh:
            text = fh.read()
    rows = [l for l in text.splitlines() if re.match(r"^\|\s*\d+\s*\|", l)]
    parts = []
    for line in rows:
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        answer = []
        for i in ANSWER_COLUMNS[name]:
            cell = " ".join(cells[i].split())
            if "," in cell and i == 4:
                cell = ",".join(sorted(x.strip() for x in cell.split(",")))
            answer.append(cell)
        parts.append(cells[0] + "|" + "|".join(answer))
    return hashlib.sha256("\n".join(parts).encode("utf-8")).hexdigest()[:16]


def log_rows():
    with open(LOG, encoding="utf-8") as fh:
        lines = [l for l in fh if l.startswith("| `")]
    out = []
    for line in lines:
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        out.append({"file": cells[0].strip("`"), "date": cells[1], "cases": cells[2], "reason": cells[3],
                    "key": cells[4].strip("`")})
    return out


class AnswerKeys(unittest.TestCase):
    def test_every_cases_file_is_logged(self):
        logged = {r["file"] for r in log_rows()}
        self.assertEqual(set(ANSWER_COLUMNS) - logged, set())

    def test_newest_row_matches_the_current_answers(self):
        rows = log_rows()
        for name in ANSWER_COLUMNS:
            newest = [r for r in rows if r["file"] == name][-1]
            self.assertEqual(newest["key"], fingerprint(name),
                             f"{name}: answers changed. Add a row to tests/answer-key-log.md with the cases, "
                             f"the reason and key {fingerprint(name)}")

    def test_every_row_has_a_written_reason(self):
        for r in log_rows():
            self.assertRegex(r["date"], r"^\d{4}-\d{2}-\d{2}$", r)
            self.assertTrue(r["cases"], r)
            self.assertGreaterEqual(len(r["reason"].split()), 6, r)

    def test_fingerprint_sees_a_changed_answer(self):
        # A changed answer must change the fingerprint (guards the test itself).
        name = "routing-cases-flutter.md"
        with open(os.path.join(ROOT, "tests", name), encoding="utf-8") as fh:
            original = fh.read()
        changed = original.replace("| Quick fix  |", "| Debug      |", 1)
        self.assertNotEqual(original, changed)
        self.assertNotEqual(fingerprint(name, original), fingerprint(name, changed))
        # Re-ordering a reference list is not an answer change.
        swapped = original.replace("testing, firebase, phone-testing", "phone-testing, testing, firebase", 1)
        self.assertNotEqual(original, swapped)
        self.assertEqual(fingerprint(name, original), fingerprint(name, swapped))


if __name__ == "__main__":
    unittest.main()
