"""Turn berth answers into monthly activity and test it against official figures."""
import numpy as np
import pandas as pd

from saudi.scoring import average_error

BOOTSTRAP_ROUNDS = 10000


def monthly_activity(answers, berths):
    """Calculate the share of occupied readings per month, and its possible range."""
    chosen = answers[answers["berth"].isin(berths)]
    counts = pd.crosstab(chosen["date"].str[:7], chosen["answer"])
    counts = counts.reindex(columns=["occupied", "empty", "unknown"], fill_value=0)
    known = counts["occupied"] + counts["empty"]
    readings = known + counts["unknown"]
    return pd.DataFrame({
        "activity": counts["occupied"] / known,
        "lowest": counts["occupied"] / readings,
        "highest": (counts["occupied"] + counts["unknown"]) / readings,
        "known": known,
        "unknown": counts["unknown"],
    })


def fit_and_predict(activity, truth, fit_months, test_months):
    """Fit a straight line on some months and use it to predict others."""
    slope, start = np.polyfit(activity[fit_months], truth[fit_months], 1)
    return start + slope * activity[test_months]


def same_as_last_month(truth, test_months):
    return truth.sort_index().shift(1)[test_months]


def correlation_with_interval(first, second):
    """Give the correlation and its 95% interval (Fisher's method)."""
    correlation = np.corrcoef(first, second)[0, 1]
    middle = np.arctanh(correlation)
    spread = 1.96 / np.sqrt(len(first) - 3)
    low, high = np.tanh([middle - spread, middle + spread])
    return {"correlation": float(correlation), "interval": [float(low), float(high)]}


def error_difference_interval(predictions, baseline, truth):
    """Give a 95% interval for the model's average error minus the baseline's."""
    difference = np.abs(predictions - truth) - np.abs(baseline - truth)
    difference = np.asarray(difference)
    random = np.random.default_rng(0)
    samples = random.choice(difference, (BOOTSTRAP_ROUNDS, len(difference)))
    low, high = np.percentile(samples.mean(axis=1), [2.5, 97.5])
    return [float(low), float(high)]


def compare_errors(predictions, baseline, truth):
    """Compare a model with its baseline. The model passes if its error is lower."""
    model_error = average_error(predictions, truth)
    baseline_error = average_error(baseline, truth)
    return {
        "months": len(truth),
        "model_error": model_error,
        "baseline_error": baseline_error,
        "difference_interval": error_difference_interval(predictions, baseline, truth),
        "passed": model_error < baseline_error,
    }


def run_monthly_test(activity_table, truth, fit_months, test_months):
    """Run test B or C."""
    activity = activity_table["activity"]
    all_months = fit_months + test_months
    predictions = fit_and_predict(activity, truth, fit_months, test_months)
    baseline = same_as_last_month(truth, test_months)
    result = compare_errors(predictions, baseline, truth[test_months])
    result["correlation_all"] = correlation_with_interval(activity[all_months], truth[all_months])
    result["correlation_test"] = correlation_with_interval(
        activity[test_months], truth[test_months])
    for end in ["lowest", "highest"]:
        other = fit_and_predict(activity_table[end], truth, fit_months, test_months)
        result[f"model_error_{end}"] = average_error(other, truth[test_months])
        result[f"correlation_{end}"] = correlation_with_interval(
            activity_table.loc[all_months, end], truth[all_months])
    result["table"] = [
        {"month": month, "truth": float(truth[month]),
         "prediction": float(predictions[month]), "baseline": float(baseline[month])}
        for month in test_months]
    return result
