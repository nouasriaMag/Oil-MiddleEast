import unittest

import pandas as pd

from saudi.brent import PRICE_DELAY, forecast_one, make_forecast_table
from saudi.monthly import fit_and_predict, monthly_activity, same_as_last_month


class TestMonthlyActivity(unittest.TestCase):
    def test_unknown_readings_give_a_range(self):
        answers = pd.DataFrame({
            "berth": ["a"] * 4 + ["other"],
            "date": ["2023-01-04"] * 5,
            "answer": ["occupied", "empty", "empty", "unknown", "occupied"],
        })
        january = monthly_activity(answers, ["a"]).loc["2023-01"]
        self.assertAlmostEqual(january["activity"], 1 / 3)
        self.assertEqual(january["lowest"], 1 / 4)
        self.assertEqual(january["highest"], 2 / 4)

    def test_line_is_fitted_and_used(self):
        activity = pd.Series({"2023-01": 0.1, "2023-02": 0.2, "2023-03": 0.4})
        truth = pd.Series({"2023-01": 10, "2023-02": 20})
        prediction = fit_and_predict(activity, truth, ["2023-01", "2023-02"], ["2023-03"])
        self.assertAlmostEqual(prediction["2023-03"], 40)

    def test_baseline_is_the_month_before(self):
        truth = pd.Series({"2024-12": 5, "2025-01": 7})
        self.assertEqual(same_as_last_month(truth, ["2025-01"])["2025-01"], 5)


class TestBrentUsesOnlyThePast(unittest.TestCase):
    def setUp(self):
        days = pd.bdate_range("2023-01-02", "2024-12-31")
        self.prices = pd.Series(range(100, 100 + len(days)), index=days, dtype=float)
        months = [str(month) for month in pd.period_range("2023-01", "2024-12", freq="M")]
        self.activity = pd.Series([0.2 + 0.01 * (i * 7 % 5) for i in range(24)], index=months)

    def make_table(self):
        return make_forecast_table(self.activity, self.prices, "2023-03", "2024-10")

    def test_known_price_was_already_published(self):
        table = self.make_table()
        for _, line in table.iterrows():
            published = self.prices[self.prices.index <= line["date"] - PRICE_DELAY]
            self.assertEqual(line["known_price"], published.iloc[-1])

    def test_changing_the_future_does_not_change_a_forecast(self):
        table = self.make_table()
        chosen = table[table["month"] == "2024-03"].iloc[0]
        before = forecast_one(table, chosen)
        self.prices[self.prices.index > chosen["date"] - PRICE_DELAY] += 500
        self.activity[self.activity.index >= "2024-03"] += 0.5
        table = self.make_table()
        after = forecast_one(table, table[table["month"] == "2024-03"].iloc[0])
        self.assertAlmostEqual(before, after)


if __name__ == "__main__":
    unittest.main()
