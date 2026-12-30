"""Step 1: test every source and print what it has. python -m saudi.check_sources"""
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

from saudi import images, sources

RAW = Path("data/raw")
MONTHS = [str(month) for month in pd.period_range("2023-01", "2025-12", freq="M")]


def describe_months(table, column):
    """Say how many months have a value, and which ones do not."""
    has_value = table[column].notna()
    months_found = set(table.loc[has_value, "month"])
    missing = [month for month in MONTHS if month not in months_found]
    found = len(MONTHS) - len(missing)
    return f"{found} of {len(MONTHS)} months, missing: {missing or 'none'}"


def list_dates(port_images):
    """Make a table with one line per date and the cloud share of its tile."""
    table = pd.DataFrame({
        "date": [image.datetime.strftime("%Y-%m-%d") for image in port_images],
        "cloud": [image.properties["eo:cloud_cover"] for image in port_images],
    })
    return table.drop_duplicates("date")


def count_dates_per_month(dates):
    months = dates["date"].str[:7]
    # reindex adds the months that have no image, with a count of 0.
    return months.value_counts().reindex(MONTHS, fill_value=0)


def read_clearest_crop(port_images):
    clearest = min(port_images, key=lambda image: image.properties["eo:cloud_cover"])
    pixels, _, _ = images.read_crop(clearest.assets["red"].href, images.PORTS["yanbu"]["bbox"])
    return pixels


def check_images():
    yanbu_images = images.find_images("yanbu")
    dates = list_dates(yanbu_images)
    per_month = count_dates_per_month(dates)
    clear_dates = (dates["cloud"] < 20).sum()
    crop = read_clearest_crop(yanbu_images)
    height, width = crop.shape
    missing_share = (crop == 0).mean()
    lines = [
        f"{len(yanbu_images)} images on {len(dates)} dates, "
        f"{dates['date'].min()} to {dates['date'].max()}",
        f"dates per month: min {per_month.min()}, median {per_month.median():.0f}, "
        f"max {per_month.max()}",
        f"tile cloud below 20%: {clear_dates} dates (whole tile, not the port)",
        f"crop test: {height} x {width} pixels, {missing_share:.1%} missing",
    ]
    return "\n".join(lines)


def check_portwatch():
    table = sources.get_tanker_calls(images.PORTS["yanbu"]["portwatch_id"])
    table.to_csv(RAW / "portwatch_yanbu.csv", index=False)
    days_expected = [pd.Period(month).days_in_month for month in table["month"]]
    incomplete_months = (table["days"] != days_expected).sum()
    calls = table["tanker_calls"]
    lines = [
        describe_months(table, "tanker_calls"),
        f"months with missing days: {incomplete_months}",
        f"tanker calls per month: {calls.min()} to {calls.max()}, mean {calls.mean():.1f}",
    ]
    return "\n".join(lines)


def check_jodi():
    with ThreadPoolExecutor(3) as pool:
        years = list(pool.map(sources.get_crude_exports, [2023, 2024, 2025]))
    table = pd.concat(years, ignore_index=True)
    table.to_csv(RAW / "jodi_saudi.csv", index=False)
    exports = table["exports_kbd"]
    codes = table["assessment_code"].value_counts().to_dict()
    lines = [
        describe_months(table, "exports_kbd"),
        f"exports: {exports.min():.0f} to {exports.max():.0f} thousand barrels/day",
        f"JODI assessment codes: {codes}",
    ]
    return "\n".join(lines)


def check_brent():
    table = sources.get_brent_prices()
    table.to_csv(RAW / "brent.csv", index=False)
    table["month"] = table["date"].str[:7]
    price = table["brent_usd"]
    lines = [
        describe_months(table, "brent_usd"),
        f"{price.notna().sum()} daily prices, {price.isna().sum()} blank days, "
        f"{price.min():.2f} to {price.max():.2f} dollars",
    ]
    return "\n".join(lines)


CHECKS = {
    "Sentinel-2 (Yanbu)": check_images,
    "PortWatch (Yanbu)": check_portwatch,
    "JODI (Saudi Arabia)": check_jodi,
    "FRED Brent": check_brent,
}


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    any_failed = False
    with ThreadPoolExecutor(4) as pool:
        running = {name: pool.submit(check) for name, check in CHECKS.items()}
    for name, check in running.items():
        # One broken source must not hide the results of the others.
        try:
            print(f"\n{name}: OK\n{check.result()}")
        except Exception as error:
            any_failed = True
            print(f"\n{name}: FAILED\n{error!r}")
    sys.exit(any_failed)


if __name__ == "__main__":
    main()
