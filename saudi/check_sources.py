"""Step 1: test every source and print what it has. python -m saudi.check_sources"""
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

from saudi import images, sources

RAW = Path("data/raw")
MONTHS = [str(m) for m in pd.period_range("2023-01", "2025-12", freq="M")]


def describe(table, value):
    good = set(table.loc[table[value].notna(), "month"])
    missing = [m for m in MONTHS if m not in good]
    return f"{len(MONTHS) - len(missing)} of 36 months, missing: {missing or 'none'}"


def check_images():
    items = images.find_images("yanbu")
    table = pd.DataFrame({
        "month": [i.datetime.strftime("%Y-%m") for i in items],
        "date": [i.datetime.strftime("%Y-%m-%d") for i in items],
        "cloud": [i.properties["eo:cloud_cover"] for i in items]})
    dates = table.drop_duplicates("date")
    per_month = dates.groupby("month").size().reindex(MONTHS, fill_value=0)
    clearest = items[int(table["cloud"].idxmin())]
    crop = images.read_crop(clearest.assets["red"].href, images.PORTS["yanbu"]["bbox"])[0]
    return "\n".join([
        f"{len(items)} images on {len(dates)} dates, "
        f"{dates['date'].min()} to {dates['date'].max()}",
        f"dates per month: min {per_month.min()}, median {per_month.median():.0f}, "
        f"max {per_month.max()}",
        f"tile cloud below 20%: {(dates['cloud'] < 20).sum()} dates "
        "(whole tile, not the port)",
        f"crop test: {crop.shape[0]} x {crop.shape[1]} pixels, "
        f"{(crop == 0).mean():.1%} missing"])


def check_portwatch():
    table = sources.get_tanker_calls(images.PORTS["yanbu"]["portwatch_id"])
    table.to_csv(RAW / "portwatch_yanbu.csv", index=False)
    days = [pd.Period(m).days_in_month for m in table["month"]]
    calls = table["tanker_calls"]
    return (f"{describe(table, 'tanker_calls')}\n"
            f"months with missing days: {(table['days'] != days).sum()}\n"
            f"tanker calls per month: {calls.min()} to {calls.max()}, "
            f"mean {calls.mean():.1f}")


def check_jodi():
    with ThreadPoolExecutor(3) as pool:
        table = pd.concat(pool.map(sources.get_crude_exports, [2023, 2024, 2025]), ignore_index=True)
    table.to_csv(RAW / "jodi_saudi.csv", index=False)
    exports = table["exports_kbd"]
    codes = table["assessment_code"].value_counts().to_dict()
    return (f"{describe(table, 'exports_kbd')}\n"
            f"exports: {exports.min():.0f} to {exports.max():.0f} thousand barrels/day\n"
            f"JODI assessment codes: {codes}")


def check_brent():
    table = sources.get_brent_prices()
    table.to_csv(RAW / "brent.csv", index=False)
    table["month"] = table["date"].str[:7]
    price = table["brent_usd"]
    return (f"{describe(table, 'brent_usd')}\n"
            f"{price.notna().sum()} daily prices, {price.isna().sum()} blank days, "
            f"{price.min():.2f} to {price.max():.2f} dollars")


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    checks = {"Sentinel-2 (Yanbu)": check_images, "PortWatch (Yanbu)": check_portwatch,
              "JODI (Saudi Arabia)": check_jodi, "FRED Brent": check_brent}
    failed = False
    with ThreadPoolExecutor(4) as pool:
        jobs = {name: pool.submit(check) for name, check in checks.items()}
        for name, job in jobs.items():
            try:
                print(f"\n{name}: OK\n{job.result()}")
            except Exception as error:
                failed = True
                print(f"\n{name}: FAILED\n{error!r}")
    sys.exit(failed)


if __name__ == "__main__":
    main()
