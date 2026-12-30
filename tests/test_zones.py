import json
import unittest
from pathlib import Path

BERTHS = json.loads(Path("config/yanbu.json").read_text())


class TestZones(unittest.TestCase):
    def test_cargo_is_valid_and_has_a_source(self):
        for name, berth in BERTHS.items():
            with self.subTest(name):
                self.assertIn(berth["cargo"], ["crude", "products", "unknown"])
                if berth["cargo"] == "unknown":
                    self.assertIsNone(berth["cargo_source"])
                else:
                    self.assertIsNotNone(berth["cargo_source"])


if __name__ == "__main__":
    unittest.main()
