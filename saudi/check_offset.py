"""Check images whose brightness offset is marked as not applied. python -m saudi.check_offset"""
import numpy as np
import pandas as pd
import rasterio

BANDS = ["red", "green", "blue", "nir"]
WATER = {"yanbu": (slice(600, 725), slice(0, 300)),  # open sea: rows, columns
         "muajjiz": (slice(325, 445), slice(0, 100))}


def water_level(area, date):
    """Darkest 1% of the open sea. A median would be fooled by clouds."""
    with rasterio.open(f"data/images/{area}/{date}.tif") as src:
        pixels = src.read([1, 2, 3, 4]).astype(float)
    return np.percentile(pixels[:, *WATER[area]], 1, axis=(1, 2))


def needs_correction(difference):
    """A missing offset adds 1000 to every band, so 500 is halfway."""
    return bool(np.min(difference) > 500)


def compare(area, neighbours=4):
    """Water brightness of each flagged image minus its nearest unflagged clear dates."""
    log = pd.read_csv(f"data/images_{area}.csv").query("status == 'saved'")
    days = pd.to_datetime(log["date"])
    clear = log[log["offset_applied"] & (log["cloud"] < 0.1)]
    rows = []
    for index, image in log[~log["offset_applied"].astype(bool)].iterrows():
        gap = (days[clear.index] - days[index]).abs().sort_values()
        near = clear.loc[gap.index[:neighbours], "date"]
        difference = (water_level(area, image["date"])
                      - np.median([water_level(area, d) for d in near], axis=0))
        rows.append({"area": area, "date": image["date"], "cloud": image["cloud"],
                     **dict(zip(BANDS, difference.round())),
                     "correct": needs_correction(difference)})
    return pd.DataFrame(rows)


if __name__ == "__main__":
    print(pd.concat([compare("yanbu"), compare("muajjiz")]).to_string(index=False))
