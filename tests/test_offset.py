import unittest

import numpy as np

from saudi.check_offset import needs_correction


class TestOffset(unittest.TestCase):
    def test_missing_offset_is_found(self):
        self.assertTrue(needs_correction(np.array([1010, 990, 1040, 1000])))

    def test_normal_haze_is_not_a_missing_offset(self):
        self.assertFalse(needs_correction(np.array([114, 220, 358, 40])))

    def test_one_bright_band_is_not_enough(self):
        self.assertFalse(needs_correction(np.array([1000, 1000, 1000, 20])))


if __name__ == "__main__":
    unittest.main()
