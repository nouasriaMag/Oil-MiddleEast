import json
import unittest
from pathlib import Path

ZONES = json.loads(Path("config/yanbu.json").read_text())


class TestZones(unittest.TestCase):
    def test_cargo_is_valid_and_has_a_source(self):
        for name, zone in ZONES.items():
            with self.subTest(name):
                self.assertIn(zone["cargo"], ["crude", "products", "unknown"])
                self.assertEqual(zone["cargo"] == "unknown", zone["cargo_source"] is None)


if __name__ == "__main__":
    unittest.main()
