"""Run the detector on the 2023 and 2024 images. python -m saudi.run_detector"""
import pandas as pd

from saudi.berths import BERTHS, read_berth
from saudi.detector import classify_berth
from saudi.draw_zones import read_saved_images
from saudi.empty_look import load_looks

ANSWERS = "data/answers_2023_2024.csv"


def main():
    looks = load_looks()
    answers = []
    for name, berth in BERTHS.items():
        dates = read_saved_images(berth["area"])["date"]
        for date in dates[dates < "2025"]:
            bands, scl = read_berth(name, date)
            answer = classify_berth(bands, scl, berth, looks[name])
            answers.append({"berth": name, "date": date, "answer": answer})
    pd.DataFrame(answers).to_csv(ANSWERS, index=False)
    # The answers are not printed, so that they cannot influence the labels.
    print(f"{len(answers)} answers saved to {ANSWERS}")


if __name__ == "__main__":
    main()
