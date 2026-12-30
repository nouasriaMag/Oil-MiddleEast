"""Test D: does berth activity help to forecast the Brent price?"""
import numpy as np
import pandas as pd

from saudi.monthly import compare_errors

FORECAST_DAY = 5
PRICE_DELAY = pd.Timedelta(days=8)  # FRED can publish prices about a week late


def load_prices():
    prices = pd.read_csv("data/raw/brent.csv", parse_dates=["date"]).dropna()
    return prices.set_index("date")["brent_usd"]


def forecast_date(prices, month):
    """Find the first day with a price on or after the 5th."""
    fifth = month.to_timestamp() + pd.Timedelta(days=FORECAST_DAY - 1)
    return prices.index[prices.index >= fifth][0]


def make_forecast_table(activity, prices, first_month, last_month):
    """List what was known on each forecast date, and the price one month later."""
    lines = []
    for month in pd.period_range(first_month, last_month, freq="M"):
        date = forecast_date(prices, month)
        target_date = forecast_date(prices, month + 1)
        known_price = prices[prices.index <= date - PRICE_DELAY].iloc[-1]
        change = activity[str(month - 1)] - activity[str(month - 2)]
        lines.append({
            "month": str(month),
            "date": date,
            "activity_change": change,
            "known_price": known_price,
            "target_date": target_date,
            "target": prices[target_date],
        })
    return pd.DataFrame(lines)


def forecast_one(table, forecast):
    """Forecast one price, learning only from targets that were already published."""
    past = table[table["target_date"] <= forecast["date"] - PRICE_DELAY]
    middle = past["activity_change"].mean()
    spread = past["activity_change"].std()
    standard_input = (past["activity_change"] - middle) / spread
    price_change = past["target"] / past["known_price"] - 1
    slope, start = np.polyfit(standard_input, price_change, 1)
    new_input = (forecast["activity_change"] - middle) / spread
    return forecast["known_price"] * (1 + start + slope * new_input)


def run_brent_test(activity, prices, first_test_month, last_test_month):
    """Compare the forecasts with "no change"."""
    # Activity starts in January 2023, so the first change is known in March.
    table = make_forecast_table(activity, prices, "2023-03", last_test_month)
    tests = table[table["month"] >= first_test_month]
    predictions = np.array([forecast_one(table, forecast) for _, forecast in tests.iterrows()])
    known = tests["known_price"].to_numpy()
    truth = tests["target"].to_numpy()
    result = compare_errors(predictions, known, truth)
    result["table"] = [
        {"month": month, "truth": float(target), "prediction": float(prediction),
         "baseline": float(price)}
        for month, target, prediction, price in zip(tests["month"], truth, predictions, known)]
    return result
