"""Score the detector and the monthly predictions."""
import numpy as np


def count_answers(labels, answers):
    """Count each combination of label and answer, leaving out unclear labels."""
    counts = {(label, answer): 0
              for label in ["occupied", "empty"]
              for answer in ["occupied", "empty", "unknown"]}
    for label, answer in zip(labels, answers):
        if label != "unclear":
            counts[label, answer] += 1
    return counts


def wilson_interval(successes, total):
    """Give the 95% interval of a share, which also works for small samples."""
    if total == 0:
        return None
    z = 1.96
    share = successes / total
    middle = share + z ** 2 / (2 * total)
    spread = z * np.sqrt(share * (1 - share) / total + z ** 2 / (4 * total ** 2))
    scale = 1 + z ** 2 / total
    return float((middle - spread) / scale), float((middle + spread) / scale)


def share_with_interval(successes, total):
    share = successes / total if total else None
    return {"successes": successes, "total": total, "share": share,
            "interval": wilson_interval(successes, total)}


def score_detector(labels, answers):
    """Calculate precision, both kinds of recall and the unknown rates."""
    counts = count_answers(labels, answers)
    found = counts["occupied", "occupied"]
    missed = counts["occupied", "empty"]
    unknown_ships = counts["occupied", "unknown"]
    false_alarms = counts["empty", "occupied"]
    unknown_empty = counts["empty", "unknown"]
    ships = found + missed + unknown_ships
    empty = false_alarms + counts["empty", "empty"] + unknown_empty
    return {
        "precision": share_with_interval(found, found + false_alarms),
        "recall_strict": share_with_interval(found, ships),
        "recall_without_unknowns": share_with_interval(found, found + missed),
        "ships_unknown": share_with_interval(unknown_ships, ships),
        "empty_unknown": share_with_interval(unknown_empty, empty),
        "confusion": {f"{label} / {answer}": count for (label, answer), count in counts.items()},
    }


def f1_score(score):
    """Combine precision and strict recall into one number."""
    precision = score["precision"]["share"] or 0
    recall = score["recall_strict"]["share"] or 0
    if precision + recall == 0:
        return 0
    return 2 * precision * recall / (precision + recall)


def average_error(predictions, truth):
    return float(np.mean(np.abs(np.asarray(predictions) - np.asarray(truth))))
