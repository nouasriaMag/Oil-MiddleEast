import unittest

import numpy as np

from saudi.download import measure_hidden

WATER = 6
HIGH_CLOUD = 9


def make_bands(brightness=500):
    """Make red, green, blue and nir bands of 10 by 10 pixels."""
    return [np.full((10, 10), brightness) for _ in range(4)]


class TestMeasureHidden(unittest.TestCase):
    def setUp(self):
        self.scl = np.full((10, 10), WATER)

    def test_normal_image(self):
        self.scl[:2] = HIGH_CLOUD
        cloud_share, missing_share = measure_hidden(make_bands(), self.scl)
        self.assertEqual(cloud_share, 0.2)
        self.assertEqual(missing_share, 0.0)

    def test_empty_blue_band_makes_the_whole_image_missing(self):
        red, green, blue, nir = make_bands()
        blue[:] = 0
        _, missing_share = measure_hidden([red, green, blue, nir], self.scl)
        self.assertEqual(missing_share, 1.0)

    def test_dark_water_with_zeros_only_in_nir_is_not_missing(self):
        red, green, blue, nir = make_bands(brightness=30)
        nir[:6] = 0
        _, missing_share = measure_hidden([red, green, blue, nir], self.scl)
        self.assertEqual(missing_share, 0.0)

    def test_partly_missing_image(self):
        bands = make_bands()
        for band in bands:
            band[:3] = 0
        _, missing_share = measure_hidden(bands, self.scl)
        self.assertEqual(missing_share, 0.3)


if __name__ == "__main__":
    unittest.main()
