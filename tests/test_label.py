import unittest

import pandas as pd

from saudi.label import SEEN, choose_images


class TestChosenImages(unittest.TestCase):
    def setUp(self):
        self.images = choose_images()

    def test_half_are_from_2025(self):
        from_2025 = self.images["date"] >= "2025"
        self.assertEqual(from_2025.sum(), 100)
        self.assertEqual(len(self.images), 200)

    def test_no_image_is_chosen_twice(self):
        self.assertFalse(self.images.duplicated().any())

    def test_no_image_was_already_seen(self):
        seen = pd.read_csv(SEEN)
        self.assertEqual(len(self.images.merge(seen, on=["berth", "date"])), 0)

    def test_the_choice_is_always_the_same(self):
        self.assertTrue(self.images.equals(choose_images()))


if __name__ == "__main__":
    unittest.main()
