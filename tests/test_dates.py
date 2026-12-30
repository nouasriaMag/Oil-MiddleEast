import unittest
from datetime import date

from saudi.dates import check_date


class TestDates(unittest.TestCase):
    def test_first_and_last_day_are_allowed(self):
        self.assertEqual(check_date("2023-01-01"), date(2023, 1, 1))
        self.assertEqual(check_date("2025-12-31"), date(2025, 12, 31))

    def test_dates_outside_the_period_are_rejected(self):
        for date_text in ["2022-12-31", "2026-01-01"]:
            with self.assertRaises(ValueError):
                check_date(date_text)


if __name__ == "__main__":
    unittest.main()
