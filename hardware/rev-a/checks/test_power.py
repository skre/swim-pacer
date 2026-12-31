# SPDX-FileCopyrightText: 2026 Stefan Kremer
# SPDX-License-Identifier: CERN-OHL-S-2.0
import unittest
from netlist import refs, nets_of, net_of, ohms, fields


def resistors(net):
    return {r for r in refs(net) if r.startswith("R")}


class Power(unittest.TestCase):
    def test_qi_chain(self):
        self.assertIn("U3", refs("QI_AC1")); self.assertIn("U3", refs("QI_AC2"))
        self.assertEqual(2, len(nets_of("J4")), "coil pads: two distinct nets")
        self.assertNotIn("GND", nets_of("J4"))
        self.assertLessEqual({"U3", "U4", "TP2"}, refs("VQI_5V"))
        self.assertIn("U3", refs("QI_PG"))

    def test_charger(self):
        self.assertLessEqual({"U4", "J2", "TP1"}, refs("VBAT"))
        self.assertIn("U4", refs("CHG_STAT"))

    def test_ntc_is_only_the_external_sensor(self):      # Review Focus 1
        # U4 TS sees only the external NTC (J7) plus the datasheet's >= 200 kΩ
        # TS-to-GND resistor that makes a missing NTC read "too cold".
        self.assertEqual("NTC", net_of("U4", "B1"), "U4 TS ball on NTC")
        self.assertEqual({"NTC", "GND"}, nets_of("J7"))
        others = refs("NTC") - {"U4", "J7"}
        self.assertLessEqual({"U4", "J7"}, refs("NTC"))
        self.assertEqual(1, len(others), f"NTC net may hold only U4, J7, one resistor: {others}")
        (r,) = others
        self.assertTrue(r.startswith("R"), r)
        self.assertEqual({"NTC", "GND"}, nets_of(r), f"{r} must go from NTC to GND")
        self.assertGreaterEqual(ohms(r), 200e3, f"{r} too small: it would stand in for the NTC")
        # RTS max without entering TTDM (SLUSBV8C p.5): larger lets TS float
        # into TTDM with the NTC missing, which disables TS monitoring.
        self.assertLessEqual(ohms(r), 258e3, f"{r} too large: TS would enter TTDM without NTC")

    def test_ldo_fed_from_battery_only(self):            # Review Focus 4
        self.assertIn("VBAT", nets_of("U5"))
        self.assertNotIn("VQI_5V", nets_of("U5"))
        self.assertLessEqual({"U5", "TP3"}, refs("V3V0"))

    def test_battery_sense_is_switched(self):            # Review Focus 2
        # (a) the divider hangs behind high-side P-FET Q2, not on VBAT
        q2, q3 = fields("Q2"), fields("Q3")
        self.assertEqual("Transistor_FET:Q_PMOS_GSD", q2["LibId"], "Q2 must be a P-FET symbol")
        self.assertEqual(("PMZB1200UPE", "C547290"), (q2["Value"], q2["LCSC"]), "Q2 part")
        self.assertEqual("Transistor_FET:Q_NMOS_GSD", q3["LibId"], "Q3 must be an N-FET symbol")
        self.assertEqual(("PMZB290UNE2", "C547294"), (q3["Value"], q3["LCSC"]), "Q3 part")
        self.assertEqual("VBAT", net_of("Q2", "2"), "Q2 source on VBAT")
        drain = net_of("Q2", "3")
        self.assertNotIn(drain, (None, "VBAT", "GND", "VBAT_SENSE"))
        top = refs(drain) - {"Q2"}
        self.assertTrue(top and all(r.startswith("R") for r in top), f"Q2 drain node: {top}")
        for r in top:
            self.assertEqual({drain, "VBAT_SENSE"}, nets_of(r), f"{r} is not the divider top")
        self.assertTrue(any(nets_of(r) == {"VBAT_SENSE", "GND"} for r in resistors("VBAT_SENSE")),
                        "divider bottom resistor VBAT_SENSE-GND missing")
        self.assertFalse(resistors("VBAT") & refs("VBAT_SENSE"),
                         "divider must hang behind Q2, not directly on VBAT")
        # (b) VBAT_SENSE_EN controls Q2 through N-FET Q3 (Q3 pulls Q2's gate low)
        gate = net_of("Q2", "1")
        self.assertEqual(gate, net_of("Q3", "3"), "Q3 drain on Q2 gate")
        self.assertEqual("GND", net_of("Q3", "2"), "Q3 source on GND")
        self.assertEqual("VBAT_SENSE_EN", net_of("Q3", "1"), "Q3 gate on VBAT_SENSE_EN")
        en_rs = resistors("VBAT_SENSE_EN")
        self.assertTrue(en_rs and all(nets_of(r) == {"VBAT_SENSE_EN", "GND"} for r in en_rs),
                        "VBAT_SENSE_EN needs a pull-down (default off) and no pull-up")
        # (c) with VBAT_SENSE_EN low nothing resistive hangs on VBAT except the
        # gate pull-up, and that pull-up only feeds the off FETs' gate node
        self.assertEqual(1, len(resistors("VBAT")), f"resistors on VBAT: {resistors('VBAT')}")
        (pull_up,) = resistors("VBAT")
        self.assertEqual({"VBAT", gate}, nets_of(pull_up))
        self.assertEqual({"Q2", "Q3", pull_up}, refs(gate), "Q2 gate node holds more than Q2, Q3, pull-up")
        # Q3 off-state leakage (IDSS <= 1 uA, PMZB290UNE2 datasheet) flows
        # through the pull-up; the gate drop must stay well under Q2's
        # minimum |VGSth| of 0.45 V (PMZB1200UPE p.6). 100 kOhm -> 0.1 V.
        self.assertLessEqual(ohms(pull_up) * 1e-6, 0.1,
                             f"{pull_up} too weak: Q3 leakage could half-open Q2")


if __name__ == "__main__":
    unittest.main()
