# SPDX-FileCopyrightText: 2026 Stefan Kremer
# SPDX-License-Identifier: CERN-OHL-S-2.0
import re, unittest, pathlib
TEXT = (pathlib.Path(__file__).parent.parent / "parts.md").read_text()
REFS = ["U1","U2","U3","U4","U5","U6","U7","J1","J2","J3","SW1","D1","D2","D4","Q1","Q2"]
BACK = ["U2","U3","U4","U5","U6","U7","D2","D4","Q1","Q2"]

def section(ref):
    m = re.search(rf"^## {ref}\b.*?(?=^## |\Z)", TEXT, re.S | re.M)
    return m.group(0) if m else ""

class Parts(unittest.TestCase):
    def test_every_part_documented(self):
        for ref in REFS:
            s = section(ref)
            for key in ("Part:", "LCSC:", "Package:", "Height:", "Datasheet:"):
                self.assertIn(key, s, f"{ref} lacks {key}")
    def test_back_side_height(self):
        for ref in BACK:
            h = float(re.search(r"Height:\s*([\d.]+)", section(ref)).group(1))
            self.assertLessEqual(h, 1.0, ref)
    def test_open_questions_answered(self):
        for q in ("LF crystal on module:", "DC/DC inductors on module:", "U4 charge current range:",
                  "U3 package pitch:", "J1 pin count and pitch:", "SW1 actuation force:"):
            self.assertRegex(TEXT, re.escape(q) + r" \S", q)
