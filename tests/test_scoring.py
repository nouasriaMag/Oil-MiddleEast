import unittest

from saudi.scoring import average_error, f1_score, score_detector, wilson_interval


class TestScoring(unittest.TestCase):
    def setUp(self):
        labels = ["occupied"] * 5 + ["empty"] * 4 + ["unclear"]
        answers = ["occupied"] * 3 + ["empty", "unknown"] + ["occupied"] + ["empty"] * 3
        self.score = score_detector(labels, answers + ["occupied"])

    def test_precision_ignores_unclear_labels(self):
        self.assertEqual(self.score["precision"]["share"], 3 / 4)

    def test_strict_recall_counts_unknown_ships_as_missed(self):
        self.assertEqual(self.score["recall_strict"]["share"], 3 / 5)

    def test_other_recall_leaves_unknown_ships_out(self):
        self.assertEqual(self.score["recall_without_unknowns"]["share"], 3 / 4)

    def test_unknown_rates(self):
        self.assertEqual(self.score["ships_unknown"]["share"], 1 / 5)
        self.assertEqual(self.score["empty_unknown"]["share"], 0)

    def test_f1(self):
        self.assertAlmostEqual(f1_score(self.score), 2 * 0.75 * 0.6 / 1.35)

    def test_wilson_interval_matches_a_known_example(self):
        low, high = wilson_interval(8, 10)
        self.assertAlmostEqual(low, 0.490, places=3)
        self.assertAlmostEqual(high, 0.943, places=3)

    def test_average_error(self):
        self.assertEqual(average_error([1, 5], [2, 2]), 2)


if __name__ == "__main__":
    unittest.main()
