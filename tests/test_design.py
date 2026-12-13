"""Check released source data for Rev C against firmware and connector maps."""
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
REV = ROOT / "rev-c"


class DesignTests(unittest.TestCase):
    def test_firmware_gpio_matches_wired_s3(self):
        pin_map = json.loads((REV / "esp32-gpio-map.json").read_text())
        header = (ROOT / "firmware/esp32/edith_pins.h").read_text()
        constants = dict(re.findall(r"constexpr int (\w+) = (\d+);", header))
        signals = {net: gpio for gpio, net in pin_map.items()}
        expected = {net: pin for net, pin in signals.items()
                    if net.startswith("CAM_") or net.startswith("WIFI_") and net != "WIFI_BOOT"}
        self.assertEqual(constants, expected)
        self.assertNotIn("26", pin_map)  # Embedded PSRAM chip select.

    def test_all_tmds_lanes_cross_one_series_resistor(self):
        netlist = json.loads((REV / "board-netlist.json").read_text())
        nets = {(p["ref"], p["pin"]): n["name"].lstrip("/")
                for n in netlist["nets"] for p in n["nodes"]}
        mapping = [
            (16, 9, "D0_P"), (17, 11, "D0_N"), (18, 12, "CK_P"), (19, 14, "CK_N"),
            (27, 3, "D2_P"), (28, 5, "D2_N"), (29, 6, "D1_P"), (31, 8, "D1_N"),
        ]
        for index, (qfn, hdmi, lane) in enumerate(mapping):
            resistor = f"R{110 + index}"
            self.assertEqual(nets["U1", str(qfn)], nets[resistor, "1"])
            self.assertEqual(nets["J102", str(hdmi)], nets[resistor, "2"])
            self.assertEqual(nets[resistor, "1"], f"HSTX_{lane}")
            self.assertEqual(nets[resistor, "2"], f"TMDS_{lane}")

    def test_cad_board_envelope_matches_placement(self):
        placement = json.loads((REV / "placement-report.json").read_text())
        cad = (ROOT / "mechanical/edith.scad").read_text()
        match = re.search(r"pcb = \[(\d+),(\d+),([\d.]+)\];", cad)
        self.assertIsNotNone(match)
        self.assertEqual([float(x) for x in match.groups()],
                         [*placement["outline_mm"], placement["thickness_mm"]])


if __name__ == "__main__":
    unittest.main()
