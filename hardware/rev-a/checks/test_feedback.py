# SPDX-FileCopyrightText: 2026 Stefan Kremer
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Feedback sheet (motor, piezo) and schematic sign-off: ERC, flags, BOM."""
import csv
import pathlib
import re
import subprocess
import unittest
import xml.etree.ElementTree as ET

import netlist
from netlist import refs, nets_of, net_of, ohms, fields, attributes, components

PROJECT = pathlib.Path(__file__).resolve().parent.parent
BOM = PROJECT / "out" / "bom.csv"

# Spare positions (Qi tuning: C3, C5; U3 ILIM/FOD calibration: R3, R5).
DNP = {"C3", "C5", "R3", "R5"}
# On the board, nothing assembled: Tag-Connect pads, wire pads, bare test pads.
NOT_ASSEMBLED = {"J3", "J4", "J5", "J6", "J7", "TP1", "TP2", "TP3", "TP4", "TP5"}


def bom_rows():
    with BOM.open(newline="") as f:
        return list(csv.DictReader(f))


def row_refs(row):
    return [r.strip() for r in row["Reference"].split(",") if r.strip()]


class Feedback(unittest.TestCase):
    def test_motor_low_side_switch(self):
        self.assertEqual({"VBAT", "MOTOR_N"}, nets_of("J5"))
        self.assertLessEqual({"Q1", "D2", "J5"}, refs("MOTOR_N"))
        self.assertIn("VBAT", nets_of("D2"))
        self.assertLessEqual({"U1", "Q1"}, refs("MOTOR_EN"))
        pulldown = {r for r in refs("MOTOR_EN") if r.startswith("R")} & refs("GND")
        self.assertTrue(pulldown, "motor must stay off while the MCU pin floats")

    def test_motor_pins_match_datasheets(self):
        # Q1 PMZB290UNE2 p.2: 1 G, 2 S, 3 D; D2 PMEG3002AEL p.2: 1 cathode, 2 anode.
        self.assertEqual("MOTOR_EN", net_of("Q1", "1"))
        self.assertEqual("GND", net_of("Q1", "2"))
        self.assertEqual("MOTOR_N", net_of("Q1", "3"))
        self.assertEqual("VBAT", net_of("D2", "1"))
        self.assertEqual("MOTOR_N", net_of("D2", "2"))
        self.assertEqual(("PMZB290UNE2", "C547294", "Package_TO_SOT_SMD:SOT-883"),
                         (fields("Q1")["Value"], fields("Q1")["LCSC"], fields("Q1")["Footprint"]))
        self.assertEqual(("PMEG3002AEL", "C478015", "Diode_SMD:D_SOD-882"),
                         (fields("D2")["Value"], fields("D2")["LCSC"], fields("D2")["Footprint"]))

    def test_motor_gate(self):
        # gate net: module pin, FET gate and exactly one pull-down, nothing to a supply
        self.assertEqual({"U1", "Q1"}, {r for r in refs("MOTOR_EN") if not r.startswith("R")})
        pulldowns = [r for r in refs("MOTOR_EN") if r.startswith("R")]
        self.assertEqual(1, len(pulldowns))
        self.assertEqual({"MOTOR_EN", "GND"}, nets_of(pulldowns[0]))
        self.assertGreaterEqual(ohms(pulldowns[0]), 10e3)

    def test_piezo(self):
        self.assertIn("GND", nets_of("J6"))
        self.assertIn("U1", refs("PIEZO_PWM"))

    def test_piezo_drive_and_protection(self):
        self.assertEqual("PIEZO_DRV", net_of("J6", "1"))
        self.assertEqual("GND", net_of("J6", "2"))
        series = [r for r in refs("PIEZO_PWM") if r.startswith("R")]
        self.assertEqual(1, len(series), "one series resistor from the pin")
        self.assertEqual({"PIEZO_PWM", "PIEZO_DRV"}, nets_of(series[0]))
        self.assertEqual({"U1", series[0]}, refs("PIEZO_PWM"), "nothing else on the MCU pin")
        # peak pin current into a discharged disc stays inside IOH,HDH min 6 mA (nRF52840 PS p.156)
        self.assertGreaterEqual(ohms(series[0]), 3.0 / 6e-3)
        bleed = [r for r in refs("PIEZO_DRV") if r.startswith("R") and nets_of(r) == {"PIEZO_DRV", "GND"}]
        self.assertEqual(1, len(bleed), "bleed resistor across the disc")
        # rail clamp on the piezo side of the series resistor: series Schottky pair
        # BAS40-04T (DS30265 p.1, SOT523): pin 1 anode of diode A, pin 2 cathode of
        # diode B, pin 3 common (cathode A / anode B)
        self.assertEqual("GND", net_of("D4", "1"))
        self.assertEqual("V3V0", net_of("D4", "2"))
        self.assertEqual("PIEZO_DRV", net_of("D4", "3"))
        self.assertEqual(("BAS40-04T", "C134358", "Package_TO_SOT_SMD:SOT-523"),
                         (fields("D4")["Value"], fields("D4")["LCSC"], fields("D4")["Footprint"]))
        # nothing else clamps or loads the drive node
        self.assertEqual({"J6", "D4", series[0], bleed[0]}, refs("PIEZO_DRV"))
        self.assertNotIn("D3", components(), "PESD3V3S1UL clamp removed (review: VBR above the pin limit)")

    def test_lcsc_fields(self):
        for ref in ("Q1", "D2", "D4") + tuple(r for r in refs("MOTOR_EN") | refs("PIEZO_DRV")
                                              | refs("MOTOR_N") if r[0] in "RC"):
            self.assertRegex(fields(ref).get("LCSC", ""), r"^C\d+$", ref)
        for ref in ("J5", "J6"):
            self.assertEqual("none (wire pads, excluded from BOM)", fields(ref)["LCSC"], ref)
            self.assertEqual("swim-pacer:WirePads_1x02_2.0x3.0mm_P3.5mm", fields(ref)["Footprint"], ref)


class SignOff(unittest.TestCase):
    def test_erc_clean(self):
        (PROJECT / "build").mkdir(exist_ok=True)
        res = subprocess.run(
            [netlist.KCLI, "sch", "erc", "--severity-all", "--exit-code-violations",
             "-o", str(PROJECT / "build" / "erc.rpt"), str(netlist.ROOT_SCH)],
            capture_output=True, text=True)
        report = (PROJECT / "build" / "erc.rpt").read_text()
        self.assertEqual(0, res.returncode, report)
        self.assertIn("ERC messages: 0  Errors 0  Warnings 0", report)

    def test_no_unannotated_references(self):
        self.assertFalse([r for r in components() if "?" in r])

    def test_flags(self):
        def having(attr):
            return {r for r in components() if attr in attributes(r)}
        self.assertEqual(DNP, having("dnp"))
        self.assertEqual(DNP | NOT_ASSEMBLED, having("exclude_from_bom"))
        self.assertEqual(DNP | NOT_ASSEMBLED, having("exclude_from_pos_files"))
        self.assertEqual(set(), having("exclude_from_board"))

    def test_dnp_is_an_attribute_only(self):
        # the old hidden "DNP" text fields duplicated the attribute; removed in the review fixes
        for ref in sorted(DNP):
            self.assertNotIn("DNP", fields(ref), ref)

    def test_title_blocks(self):
        netlist.load()
        sheets = ET.parse(netlist.NETLIST).getroot().find("design").findall("sheet")
        names = {"/": "root", "/power/": "power", "/mcu/": "mcu",
                 "/sensors_ui/": "sensors_ui", "/feedback/": "feedback"}
        self.assertEqual(sorted(names), sorted(s.get("name") for s in sheets))
        for s in sheets:
            tb = s.find("title_block")
            comments = {c.get("number"): c.get("value") for c in tb.findall("comment")}
            self.assertEqual(("Swim Pacer Rev A", "A", "2026-12-30", "", "CERN-OHL-S-2.0", names[s.get("name")]),
                             (tb.findtext("title"), tb.findtext("rev"), tb.findtext("date"),
                              tb.findtext("company") or "", comments["1"], comments["2"]), s.get("name"))

    def test_bom_is_orderable(self):
        rows = bom_rows()
        self.assertTrue(rows)
        for row in rows:
            self.assertTrue(row["LCSC"].strip(), f"{row['Reference']} has no LCSC number or 'consigned'")
            self.assertRegex(row["LCSC"].strip(), r"^(C\d+|consigned)$", row["Reference"])

    def test_one_row_per_lcsc_number(self):
        numbers = [row["LCSC"].strip() for row in bom_rows()]
        self.assertEqual(sorted(set(numbers)), sorted(numbers),
                         "an LCSC number on two rows: unify the Value text")

    def test_bom_matches_fitted_parts(self):
        rows = bom_rows()
        listed = [r for row in rows for r in row_refs(row)]
        self.assertFalse((DNP | NOT_ASSEMBLED) & set(listed), "DNP or excluded part in the BOM")
        fitted = {r for r in components() if not ({"dnp", "exclude_from_bom"} & attributes(r))}
        self.assertEqual(sorted(fitted), sorted(listed), "every fitted part exactly once")
        for row in rows:
            self.assertEqual(len(row_refs(row)), int(row["Qty"]), row["Reference"])
            for ref in row_refs(row):
                f = fields(ref)
                self.assertEqual((f["Value"], f["Footprint"], f["LCSC"]),
                                 (row["Value"], row["Footprint"], row["LCSC"]), ref)


if __name__ == "__main__":
    unittest.main()
