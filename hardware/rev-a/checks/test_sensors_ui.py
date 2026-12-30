# SPDX-FileCopyrightText: 2026 Stefan Kremer
# SPDX-License-Identifier: CERN-OHL-S-2.0
import unittest
import re
import xml.etree.ElementTree as ET

import netlist
from netlist import refs, nets_of, net_of, ohms, fields, value

# Expected pin -> net from parts.md (None = no-connect flag, nothing attached).
# U2 BMI270: BMI270 DS p.135 (Table 22) and p.137 (I2C, no secondary interface).
U2_PINS = {"1": "GND", "2": None, "3": None, "4": "IMU_INT1", "5": "V3V0", "6": "GND",
           "7": "GND", "8": "V3V0", "9": None, "10": None, "11": None, "12": "V3V0",
           "13": "I2C_SCL", "14": "I2C_SDA"}
# U8 TPS22916CN: SLVSDO5F p.3.
U8_PINS = {"A1": "OLED_VBAT", "A2": "VBAT", "B1": "GND", "B2": "OLED_PWR_EN"}
# OLED flex pin -> net (ER-OLED0.96-1 datasheet p.8 pin table; I2C strapping p.9-10,
# SSD1306 Rev 1.1 p.14-15; external parts ER-OLED0.96-1 p.12).
FLEX_PINS = {1: "GND", 2: "OLED_C2P", 3: "OLED_C2N", 4: "OLED_C1P", 5: "OLED_C1N",
             6: "OLED_VBAT", 7: None, 8: "GND", 9: "V3V0", 10: "GND", 11: "V3V0",
             12: "GND", 13: "GND", 14: "OLED_RES", 15: "GND", 16: "GND", 17: "GND",
             18: "I2C_SCL", 19: "I2C_SDA", 20: "I2C_SDA", 21: "GND", 22: "GND",
             23: "GND", 24: "GND", 25: "GND", 26: "OLED_IREF", 27: "OLED_VCOMH",
             28: "OLED_VCC", 29: "GND", 30: "GND"}
# Orientation assumption, in this one place: the flex folds 180 deg behind the panel
# into J1 on the front copper, so J1 pad k meets flex pin 31 - k (parts.md J1 sketch,
# constraint 17). An unfolded flex would be pad k = flex pin k.
J1_PINS = {str(k): FLEX_PINS[31 - k] for k in range(1, 31)}
J1_PINS["MP"] = "GND"


def _net(ref, pin):
    n = net_of(ref, pin)
    return None if n is None or n.startswith("unconnected-") else n


def resistors_on(net):
    return {r for r in refs(net) if r.startswith("R")}


def farads(ref):
    """Capacitance from a value such as "100n", "4.7u 25V", "10u 25V"."""
    m = re.match(r"\s*(\d+(?:\.\d+)?)\s*([pnuµ])", value(ref))
    if not m:
        raise ValueError(f"{ref}: cannot read value {value(ref)!r}")
    return float(m.group(1)) * {"p": 1e-12, "n": 1e-9, "u": 1e-6, "µ": 1e-6}[m.group(2)]


def parts_by_sheet():
    """Reference -> sheet path ("/sensors_ui/") of every placed part, from the netlist."""
    netlist.load()  # makes sure the netlist has been exported
    root = ET.parse(netlist.NETLIST).getroot()
    return {c.get("ref"): c.find("sheetpath").get("names") for c in root.iter("comp")}


def caps_between(a, b):
    return {c for c in refs(a) & refs(b) if c.startswith("C") and nets_of(c) == {a, b}}


class SensorsUi(unittest.TestCase):
    def test_i2c_bus(self):
        for net in ("I2C_SDA", "I2C_SCL"):
            self.assertLessEqual({"U1", "U2", "J1"}, refs(net), net)
            pullups = resistors_on(net) & refs("V3V0")
            self.assertEqual(1, len(pullups), f"{net} needs exactly one pull-up")
            r = pullups.pop()
            self.assertEqual({net, "V3V0"}, nets_of(r))
            self.assertTrue(2.2e3 <= ohms(r) <= 8.2e3, f"{r}: 400 kHz pull-up out of range")

    def test_imu(self):
        self.assertLessEqual({"U1", "U2"}, refs("IMU_INT1"))
        self.assertIn("V3V0", nets_of("U2"))
        for pin, net in U2_PINS.items():
            self.assertEqual(net, _net("U2", pin), f"U2 pin {pin}")
        # 100 nF at VDD and at VDDIO (BMI270 DS p.136)
        self.assertGreaterEqual(len(caps_between("V3V0", "GND") & {"C26", "C27"}), 2)

    def test_buttons_active_low(self):  # Review Focus 2, adapted (R16/R17 serve U6, Task 3)
        for sw, net in (("SW1", "BTN_LEFT"), ("SW2", "BTN_MID"), ("SW3", "BTN_RIGHT")):
            self.assertEqual({net, "GND"}, nets_of(sw))
            # Alps SKRAALE010: terminals 1-2 one contact, 3-4 the other (sheet p.3)
            self.assertEqual([net, net, "GND", "GND"], [_net(sw, p) for p in "1234"], sw)
            rs = resistors_on(net)
            if net == "BTN_MID":
                self.assertFalse(rs, "BTN_MID: U1's internal pull-up, no external resistor")
                continue
            self.assertEqual(1, len(rs), f"{net}: exactly one resistor (the U6 pull-up)")
            r = rs.pop()
            self.assertEqual({net, "V3V0"}, nets_of(r), f"{r} must be a pull-up to V3V0")
            self.assertGreaterEqual(ohms(r), 100e3)

    def test_led(self):
        self.assertIn("U1", refs("LED_STATUS"))
        self.assertEqual("GND", _net("D1", "1"), "D1 cathode to GND")  # Device:LED 1 = K
        anode = _net("D1", "2")
        series = resistors_on(anode)
        self.assertEqual(1, len(series))
        r = series.pop()
        self.assertEqual({anode, "LED_STATUS"}, nets_of(r))
        self.assertTrue(270 <= ohms(r) <= 680, f"{r}: LED current out of the 2-5 mA window")

    def test_oled_supply(self):
        for pin, net in U8_PINS.items():
            self.assertEqual(net, _net("U8", pin), f"U8 ball {pin}")
        self.assertNotIn("VBAT", nets_of("J1"), "panel VBAT only through U8")
        self.assertIn("V3V0", nets_of("J1"))
        self.assertLessEqual({"U1", "J1"}, refs("OLED_RES"))
        self.assertLessEqual({"U1", "U8"}, refs("OLED_PWR_EN"))
        self.assertEqual({"VBAT", "GND"}, nets_of("C28"), "U8 input capacitor (SLVSDO5F p.18)")

    def test_oled_reset_pulled_down(self):
        # RES# held low (panel in reset) while U1 is unflashed, in reset or its pin floats
        pulldowns = [r for r in resistors_on("OLED_RES") if nets_of(r) == {"OLED_RES", "GND"}]
        self.assertEqual(1, len(pulldowns), "OLED_RES needs exactly one pull-down to GND")
        self.assertGreaterEqual(ohms(pulldowns[0]), 1e6)
        self.assertFalse(resistors_on("OLED_RES") & refs("V3V0"), "no pull-up on OLED_RES")

    def test_oled_connector(self):
        for pin, net in J1_PINS.items():
            self.assertEqual(net, _net("J1", pin), f"J1 pad {pin}")
        self.assertTrue(caps_between("OLED_C1P", "OLED_C1N"))
        self.assertTrue(caps_between("OLED_C2P", "OLED_C2N"))
        for net in ("OLED_VBAT", "OLED_VCC", "OLED_VCOMH"):
            self.assertTrue(caps_between(net, "GND"), net)
        # Values chosen for effective capacitance under DC bias (parts.md constraint 19):
        # VCC (7.5 V) 4.7 uF 25 V -> about 1.7 uF; VCOMH (about 6 V) 10 uF 25 V -> about 3.9 uF.
        # Exact values on each net, so a swap of the two capacitors fails.
        for net, nominal in (("OLED_VCC", 4.7e-6), ("OLED_VCOMH", 10e-6)):
            caps = caps_between(net, "GND")
            self.assertEqual(1, len(caps), net)
            c = caps.pop()
            self.assertAlmostEqual(nominal, farads(c), delta=1e-9, msg=f"{net}: {c}")
            self.assertIn("25V", value(c), f"{c}: rated voltage for the DC-bias margin")
        iref = [r for r in resistors_on("OLED_IREF") if nets_of(r) == {"OLED_IREF", "GND"}]
        self.assertEqual(1, len(iref))
        # IREF <= 12.5 uA at VCC 7.5 V max: R >= (7.5 - 2.5) V / 12.5 uA (SSD1306 app note p.63)
        self.assertGreaterEqual(ohms(iref[0]), 400e3)

    def test_test_points(self):
        self.assertEqual({"I2C_SDA"}, nets_of("TP4"))
        self.assertEqual({"I2C_SCL"}, nets_of("TP5"))

    def test_lcsc_fields(self):
        sheet = parts_by_sheet()
        mine = sorted(r for r, p in sheet.items() if p == "/sensors_ui/")
        self.assertIn("J1", mine)
        for ref in mine:
            lcsc = fields(ref).get("LCSC", "")
            if ref.startswith("TP"):  # bare pads, excluded from BOM
                self.assertEqual("none (bare pad, excluded from BOM)", lcsc, ref)
            else:
                self.assertRegex(lcsc, r"^C\d+$", ref)

    def test_every_part_has_a_footprint(self):
        for ref in parts_by_sheet():
            self.assertTrue(fields(ref).get("Footprint", "").strip(), f"{ref}: no footprint")
