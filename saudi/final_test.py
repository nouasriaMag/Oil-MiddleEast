"""Run tests A to D of docs/test_plan.md on 2025. python -m saudi.final_test"""
import json
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from saudi.berths import BERTHS
from saudi.brent import load_prices, run_brent_test
from saudi.detector import CHANGE_LIMIT, CLOUD_LIMIT
from saudi.monthly import monthly_activity, run_monthly_test
from saudi.run_detector import ANSWERS, classify_images
from saudi.scoring import average_error, score_detector

ANSWERS_2025 = Path("data/answers_2025.csv")
RESULTS = Path("reports/results.json")
CHART = Path("reports/final_test.png")
PASS_MARK = 0.80
FIT_MONTHS = [str(month) for month in pd.period_range("2023-01", "2024-12", freq="M")]
TEST_MONTHS = [str(month) for month in pd.period_range("2025-01", "2025-12", freq="M")]


def get_2025_answers():
    """Run the detector on 2025 once, and reuse the saved answers after that."""
    if not ANSWERS_2025.exists():
        classify_images("2025-01-01", "2025-12-31").to_csv(ANSWERS_2025, index=False)
    return pd.read_csv(ANSWERS_2025)


def score_2025_labels(answers_2025):
    labels = pd.read_csv("data/labels.csv")
    labels = labels[labels["date"] >= "2025"]
    both = labels.merge(answers_2025, on=["berth", "date"])
    score = score_detector(both["label"], both["answer"])
    score["labels"] = len(both)
    score["unclear"] = int((both["label"] == "unclear").sum())
    score["passed"] = (score["precision"]["share"] >= PASS_MARK
                       and score["recall_strict"]["share"] >= PASS_MARK)
    return score


def read_monthly(path, column):
    return pd.read_csv(path).set_index("month")[column]


def draw_chart(results, activities):
    """Draw activity over 36 months, and the 2025 predictions below it."""
    names = {"B": "tanker calls per month (PortWatch)",
             "C": "crude exports, thousand barrels per day (JODI)"}
    figure, axes = plt.subplots(2, 2, figsize=(15, 9))
    for column, (test, name) in enumerate(names.items()):
        activity = activities[test]
        months = FIT_MONTHS + TEST_MONTHS
        top = axes[0, column]
        top.fill_between(months, activity["lowest"], activity["highest"], alpha=0.25,
                         label="range from unknown readings")
        top.plot(months, activity["activity"], label="activity")
        top.axvline("2025-01", color="gray", linestyle=":")
        top.set(title=f"Test {test}: share of readings with a ship", ylim=(0, 1))
        top.set_xticks(months[::6])
        top.legend()
        table = pd.DataFrame(results[test]["table"])
        bottom = axes[1, column]
        bottom.plot(table["month"], table["truth"], color="black", label="official figure")
        bottom.plot(table["month"], table["prediction"], label="predicted from activity")
        bottom.plot(table["month"], table["baseline"], linestyle="--", label="same as last month")
        bottom.set_title(f"2025: {name}")
        bottom.set_xticks(table["month"][::3])
        bottom.legend()
    figure.tight_layout()
    figure.savefig(CHART, dpi=80)


def error_of_constant_average(truth):
    """Find the error of always predicting the 2023-2024 average."""
    average = truth[FIT_MONTHS].mean()
    return average_error([average] * len(TEST_MONTHS), truth[TEST_MONTHS])


def main():
    answers = pd.concat([pd.read_csv(ANSWERS), get_2025_answers()], ignore_index=True)
    yanbu = [name for name, berth in BERTHS.items() if berth["area"] == "yanbu"]
    crude = [name for name, berth in BERTHS.items() if berth["cargo"] == "crude"]
    activities = {"B": monthly_activity(answers, yanbu), "C": monthly_activity(answers, crude)}
    truths = {"B": read_monthly("data/raw/portwatch_yanbu.csv", "tanker_calls"),
              "C": read_monthly("data/raw/jodi_saudi.csv", "exports_kbd")}

    results = {
        "settings": {"cloud_limit": CLOUD_LIMIT, "change_limit": CHANGE_LIMIT},
        "A": score_2025_labels(answers[answers["date"] >= "2025"]),
        "B": run_monthly_test(activities["B"], truths["B"], FIT_MONTHS, TEST_MONTHS),
        "C": run_monthly_test(activities["C"], truths["C"], FIT_MONTHS, TEST_MONTHS),
        "D": run_brent_test(activities["C"]["activity"], load_prices(), "2025-01", "2025-11"),
    }
    for test in ["B", "C"]:
        table = activities[test].loc[TEST_MONTHS]
        results[test]["known_readings_2025"] = int(table["known"].sum())
        results[test]["unknown_readings_2025"] = int(table["unknown"].sum())
    # Added after the 2025 results were seen, so it does not decide any pass or fail.
    results["extra_check_not_in_plan"] = {
        "constant_average_error_B": error_of_constant_average(truths["B"]),
        "constant_average_error_C": error_of_constant_average(truths["C"]),
    }
    RESULTS.write_text(json.dumps(results, indent=2) + "\n")
    draw_chart(results, activities)
    for test in "ABCD":
        print(test, "PASS" if results[test]["passed"] else "FAIL")


if __name__ == "__main__":
    main()
