"""Run the detector on the 2023 and 2024 images. python -m saudi.run_detector"""
import pandas as pd

from saudi.berths import BERTHS, read_berth
from saudi.detector import classify_berth
from saudi.draw_zones import read_saved_images
from saudi.empty_look import load_looks

ANSWERS = "data/answers_2023_2024.csv"


def classify_images(first_date, last_date):
    """Classify every berth on every saved date of a period."""
    looks = load_looks()
    answers = []
    for name, berth in BERTHS.items():
        dates = read_saved_images(berth["area"])["date"]
        for date in dates[(dates >= first_date) & (dates <= last_date)]:
            bands, scl = read_berth(name, date)
            answer = classify_berth(bands, scl, berth, looks[name])
            answers.append({"berth": name, "date": date, "answer": answer})
    return pd.DataFrame(answers)


def main():
    answers = classify_images("2023-01-01", "2024-12-31")
    answers.to_csv(ANSWERS, index=False)
    print(f"{len(answers)} answers saved to {ANSWERS}")


if __name__ == "__main__":
    main()
