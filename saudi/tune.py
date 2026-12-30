"""Compare detector settings on the 2023-2024 labels. python -m saudi.tune"""
import pandas as pd

from saudi.berths import BERTHS, read_berth
from saudi.detector import classify_berth
from saudi.empty_look import load_looks
from saudi.scoring import f1_score, score_detector

CLOUD_LIMITS = [0.10, 0.20, 0.30, 0.50]
CHANGE_LIMITS = [3, 4, 5, 6, 7]


def main():
    labels = pd.read_csv("data/labels.csv")
    labels = labels[labels["date"] < "2025"]
    looks = load_looks()
    images = [read_berth(name, date) for name, date in zip(labels["berth"], labels["date"])]

    results = []
    for cloud_limit in CLOUD_LIMITS:
        for change_limit in CHANGE_LIMITS:
            answers = [classify_berth(bands, scl, BERTHS[name], looks[name],
                                      cloud_limit, change_limit)
                       for name, (bands, scl) in zip(labels["berth"], images)]
            score = score_detector(labels["label"], answers)
            results.append({
                "cloud_limit": cloud_limit,
                "change_limit": change_limit,
                "f1": round(f1_score(score), 4),
                "precision": round(score["precision"]["share"], 3),
                "recall_strict": round(score["recall_strict"]["share"], 3),
                "recall_without_unknowns": round(score["recall_without_unknowns"]["share"], 3),
                "ships_unknown": score["ships_unknown"]["successes"],
                "empty_unknown": score["empty_unknown"]["successes"],
            })
    table = pd.DataFrame(results)
    table["distance_from_5"] = (table["change_limit"] - 5).abs()
    table = table.sort_values(["f1", "cloud_limit", "distance_from_5"],
                              ascending=[False, True, True])
    table = table.drop(columns="distance_from_5")
    table.to_csv("data/tuning.csv", index=False)
    print(table.to_string(index=False))


if __name__ == "__main__":
    main()
