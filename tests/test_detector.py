import unittest

import numpy as np

from saudi.berths import berth_masks, window_shape
from saudi.detector import classify_berth
from saudi.empty_look import learn_empty_look

WATER = 6
HIGH_CLOUD = 9
BERTH = {
    "corners": [[99.5, 99.5], [139.5, 99.5], [139.5, 111.5], [99.5, 111.5]],
    "shortest_ship_m": 120,
}

# Rows and columns inside the small image. The zone is rows 18-29, columns 18-57.
SHIP = (slice(20, 26), slice(25, 50))  # 250 m long and 60 m wide
SMALL_BOAT = (slice(22, 24), slice(35, 38))
OUTSIDE = (slice(36, 42), slice(25, 50))


def make_image(seed, roughness=15):
    """Make water with a jetty: four color bands and the cloud mask."""
    random = np.random.default_rng(seed)
    rows, columns = window_shape(BERTH)
    bands = random.normal(400, roughness, (4, rows, columns))
    bands[:, 14:18, :] = 2000  # the jetty runs along the top of the zone
    bands[:, 18:20, 36:40] = 1500  # the loading platform is inside the zone
    scl = np.full((rows, columns), WATER)
    return bands, scl


def make_empty_look(ship_share=0.0):
    """Learn from 40 images, some of them with a ship at the berth."""
    images = []
    for seed in range(40):
        bands, scl = make_image(seed)
        if seed < 40 * ship_share:
            bands[0][SHIP] = 1500
        images.append((bands, scl))
    return learn_empty_look(images, BERTH)


class TestDetector(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.look = make_empty_look()

    def setUp(self):
        self.bands, self.scl = make_image(seed=100)

    def assert_answer(self, expected):
        self.assertEqual(classify_berth(self.bands, self.scl, BERTH, self.look), expected)

    def test_empty_berth(self):
        self.assert_answer("empty")

    def test_bright_ship(self):
        self.bands[0][SHIP] = 1500
        self.assert_answer("occupied")

    def test_dark_ship(self):
        self.bands[:, *SHIP] = 100
        self.assert_answer("occupied")

    def test_jetty_only_in_a_hazy_image(self):
        self.bands += 300
        self.assert_answer("empty")

    def test_cloud(self):
        self.bands[:] = 4000
        self.scl[:] = HIGH_CLOUD
        self.assert_answer("unknown")

    def test_glare(self):
        self.bands, self.scl = make_image(seed=101, roughness=150)
        for start in range(20, 55, 8):  # bright streaks across the zone
            self.bands[:, 18:30, start:start + 2] += 700
        self.assert_answer("empty")

    def test_small_boat(self):
        self.bands[:, *SMALL_BOAT] = 1500
        self.assert_answer("empty")

    def test_ship_outside_the_zone(self):
        self.bands[0][OUTSIDE] = 1500
        self.assert_answer("empty")

    def test_bright_ship_labelled_as_cloud(self):
        self.bands[:, *SHIP] = 3000
        self.scl[18:30, 23:52] = HIGH_CLOUD
        self.assert_answer("occupied")

    def test_ship_labelled_as_cloud_with_cloud_around_it(self):
        self.bands[:, *SHIP] = 3000
        self.scl[:, :50] = HIGH_CLOUD
        self.assert_answer("unknown")

    def test_ship_is_not_learned_at_a_busy_berth(self):
        self.look = make_empty_look(ship_share=0.6)
        self.assert_answer("empty")
        self.bands[0][SHIP] = 1500
        self.assert_answer("occupied")


class TestWaterAroundTheBerth(unittest.TestCase):
    def test_there_is_a_gap_of_four_pixels(self):
        zone, around = berth_masks(BERTH)
        middle_column = 40
        self.assertTrue(zone[29, middle_column])
        self.assertFalse(around[30:34, middle_column].any())
        self.assertTrue(around[34, middle_column])


if __name__ == "__main__":
    unittest.main()
