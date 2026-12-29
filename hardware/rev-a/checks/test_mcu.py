# SPDX-FileCopyrightText: 2026 Stefan Kremer
# SPDX-License-Identifier: CERN-OHL-S-2.0
import unittest
import xml.etree.ElementTree as ET
from netlist import NETLIST, refs, nets_of, net_of, ohms

SIGNALS = ["QI_PG","CHG_STAT","VBAT_SENSE","VBAT_SENSE_EN","I2C_SDA","I2C_SCL","IMU_INT1",
           "BTN_LEFT","BTN_MID","BTN_RIGHT","LED_STATUS","MOTOR_EN","PIEZO_PWM",
           "QSPI_CS","QSPI_CLK","QSPI_IO0","QSPI_IO1","QSPI_IO2","QSPI_IO3",
           "OLED_PWR_EN","OLED_RES"]

# U1 module pad -> net, as recorded in parts.md "## Pin assignment"
PIN_ASSIGNMENT = {
    "28": "V3V0", "30": "V3V0", "32": "GND",
    "17": "XL1", "18": "XL2", "40": "NRESET", "51": "SWDIO", "53": "SWDCLK",
    "41": "QSPI_CS", "42": "QSPI_CLK", "43": "QSPI_IO0", "45": "QSPI_IO1",
    "46": "QSPI_IO2", "47": "QSPI_IO3",
    "16": "I2C_SCL", "19": "I2C_SDA", "22": "IMU_INT1",
    "48": "PIEZO_PWM", "49": "MOTOR_EN", "37": "LED_STATUS",
    "39": "OLED_PWR_EN", "36": "OLED_RES",
    "3": "BTN_LEFT", "4": "BTN_MID", "6": "BTN_RIGHT",
    "8": "VBAT_SENSE_EN", "10": "VBAT_SENSE", "12": "QI_PG", "14": "CHG_STAT",
}

# Pad -> net from parts.md (J3: TC2030-CTX p.1; U6: SBVS211B p.3; U7: MX25R6435F p.8).
# None = pad left unconnected.
PAD_NETS = {
    "J3": {"1": "V3V0", "2": "SWDIO", "3": "NRESET", "4": "SWDCLK", "5": "GND", "6": None},
    "U6": {"1": "NRESET", "2": "GND", "3": "BTN_LEFT", "4": "V3V0", "5": "GND", "6": "BTN_RIGHT"},
    "U7": {"1": "QSPI_CS", "2": "QSPI_IO1", "3": "QSPI_IO2", "4": "GND", "5": "QSPI_IO0",
           "6": "QSPI_CLK", "7": "QSPI_IO3", "8": "V3V0", "9": "GND"},
}


def _net(ref, pad):
    n = net_of(ref, pad)
    return None if n is None or n.startswith("unconnected-") else n


class Mcu(unittest.TestCase):
    def test_module_has_every_signal(self):
        for net in SIGNALS:
            self.assertIn("U1", refs(net), net)
    def test_supply(self):
        self.assertIn("V3V0", nets_of("U1"))
        self.assertNotIn("VBAT", nets_of("U1"))
    def test_swd_on_tag_connect(self):
        for net in ("SWDIO", "SWDCLK", "NRESET", "V3V0", "GND"):
            self.assertLessEqual({"U1", "J3"}, refs(net), net)
    def test_reset_needs_two_buttons(self):              # Review Focus 5
        self.assertLessEqual({"U6", "U1"}, refs("NRESET"))
        self.assertIn("U6", refs("BTN_LEFT"))
        self.assertIn("U6", refs("BTN_RIGHT"))
        self.assertNotIn("U6", refs("BTN_MID"))
        self.assertFalse({r for r in refs("NRESET") if r.startswith("SW")})
    def test_flash_optional(self):                       # Review Focus 3
        self.assertIn("U7", refs("QSPI_CS"))
        pullups = {r for r in refs("QSPI_CS") if r.startswith("R")} & refs("V3V0")
        self.assertTrue(pullups, "QSPI_CS needs a pull-up to V3V0")
    def test_references_unique_across_sheets(self):
        refs("GND")  # makes sure build/netlist.xml is exported
        seen = [c.get("ref") for c in ET.parse(NETLIST).getroot().iter("comp")]
        dups = sorted({r for r in seen if seen.count(r) > 1})
        self.assertFalse(dups, f"reference designators used twice: {dups}")
    def test_pin_assignment_matches_parts_md(self):
        for pad, net in PIN_ASSIGNMENT.items():
            self.assertEqual(net, net_of("U1", pad), f"U1 pad {pad}")
    def test_pad_nets_match_datasheets(self):
        for ref, pads in PAD_NETS.items():
            for pad, net in pads.items():
                self.assertEqual(net, _net(ref, pad), f"{ref} pad {pad}")
    def test_flash_reset_pin_pulled_up(self):
        # RESET#/SIO3 loses its internal pull-up once connected (MX25R6435F p.8)
        pullups = {r for r in refs("QSPI_IO3") if r.startswith("R")
                   and nets_of(r) == {"QSPI_IO3", "V3V0"}}
        self.assertEqual(1, len(pullups), "QSPI_IO3 needs exactly one pull-up to V3V0")
        self.assertGreaterEqual(ohms(pullups.pop()), 100e3)
