"""Step 3: draw the berth zones on six images. python -m saudi.draw_zones"""
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import rasterio

BERTHS = json.loads(Path("config/yanbu.json").read_text())
OUT = Path("reports/zones")
MONTHS = ["2023-02", "2023-06", "2023-10", "2024-03", "2024-07", "2024-11"]
VIEWS = {
    "North jetties": {"area": "yanbu", "columns": (100, 310), "rows": (140, 290)},
    "Middle jetty": {"area": "yanbu", "columns": (370, 480), "rows": (285, 360)},
    "South jetty": {"area": "yanbu", "columns": (695, 815), "rows": (450, 530)},
    "Al Muajjiz": {"area": "muajjiz", "columns": (110, 250), "rows": (150, 270)},
}


def read_saved_images(area):
    log = pd.read_csv(f"data/images_{area}.csv")
    return log[log["status"] == "saved"]


def pick_clearest_dates():
    """Pick the clearest date in each of the six months."""
    # MONTHS has no 2025 dates, because 2025 is kept for the final test.
    both_areas = read_saved_images("yanbu").merge(
        read_saved_images("muajjiz"), on="date", suffixes=("_yanbu", "_muajjiz"))
    both_areas["cloud"] = both_areas["cloud_yanbu"] + both_areas["cloud_muajjiz"]
    both_areas["month"] = both_areas["date"].str[:7]
    clearest_first = both_areas.sort_values("cloud")
    clearest = clearest_first.drop_duplicates("month").set_index("month")
    return list(clearest.loc[MONTHS, "date"])


def read_colors(area, date):
    with rasterio.open(f"data/images/{area}/{date}.tif") as file:
        return file.read([1, 2, 3]).astype(float)


def crop(colors, columns, rows):
    return colors[:, rows[0]:rows[1], columns[0]:columns[1]]


def darkest_level(colors, percent):
    """Find a dark value for each color, to be shown as black."""
    return np.percentile(colors, percent, axis=(1, 2), keepdims=True)


def brighten(colors, dark, contrast_range):
    """Stretch the colors so that ships are easy to see on dark water."""
    stretched = (colors - dark) / contrast_range
    stretched = np.clip(stretched, 0, 1)
    # rasterio puts the color first, but matplotlib expects it last.
    return stretched.transpose(1, 2, 0)


def draw_outline(axis, berth):
    axis.add_patch(plt.Polygon(berth["corners"], fill=False, color="cyan"))


def draw_name(axis, name, berth):
    # The name goes below the zone so that it never covers a ship.
    axis.annotate(name, berth["corners"][2], xytext=(0, -3), textcoords="offset points",
                  color="yellow", fontsize=8, va="top", ha="center")


def draw_view(axis, title, colors):
    """Draw one jetty with the zones of its berths."""
    view = VIEWS[title]
    dark = darkest_level(crop(colors, view["columns"], view["rows"]), 2)
    axis.imshow(brighten(colors, dark, 2000), interpolation="nearest")
    for name, berth in BERTHS.items():
        if berth["area"] == view["area"]:
            draw_outline(axis, berth)
            draw_name(axis, name, berth)
    top, bottom = view["rows"]
    axis.set(title=title, xlim=view["columns"], ylim=(bottom, top))


def draw_date(date):
    """Draw all four views of one date and save the figure."""
    colors = {"yanbu": read_colors("yanbu", date), "muajjiz": read_colors("muajjiz", date)}
    figure, axes = plt.subplots(2, 2, figsize=(16, 12))
    for axis, title in zip(axes.flat, VIEWS):
        area = VIEWS[title]["area"]
        draw_view(axis, title, colors[area])
    figure.suptitle(date)
    figure.tight_layout()
    path = OUT / f"{date}.png"
    figure.savefig(path, dpi=90)
    plt.close(figure)
    print(path)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for date in pick_clearest_dates():
        draw_date(date)


if __name__ == "__main__":
    main()
