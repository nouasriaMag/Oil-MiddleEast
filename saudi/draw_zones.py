"""Step 3: draw the berth zones on six images. python -m saudi.draw_zones"""
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import rasterio

ZONES = json.loads(Path("config/yanbu.json").read_text())
OUT = Path("reports/zones")
VIEWS = {  # title: area, columns, rows
    "North jetties": ("yanbu", (100, 310), (140, 290)),
    "Middle jetty": ("yanbu", (370, 480), (285, 360)),
    "South jetty": ("yanbu", (695, 815), (450, 530)),
    "Al Muajjiz": ("muajjiz", (110, 250), (150, 270)),
}


def pick_dates():
    """The clearest date in six months of 2023 and 2024. 2025 is kept for the final test."""
    logs = [pd.read_csv(f"data/images_{area}.csv").query("status == 'saved'")
            for area in ["yanbu", "muajjiz"]]
    both = logs[0].merge(logs[1], on="date")
    both["cloud"] = both["cloud_x"] + both["cloud_y"]
    both["month"] = both["date"].str[:7]
    months = ["2023-02", "2023-06", "2023-10", "2024-03", "2024-07", "2024-11"]
    best = both.sort_values("cloud").drop_duplicates("month").set_index("month")
    return list(best.loc[months, "date"])


def load(area, date):
    with rasterio.open(f"data/images/{area}/{date}.tif") as src:
        return src.read([1, 2, 3]).astype(float)


def draw(date):
    images = {area: load(area, date) for area in ["yanbu", "muajjiz"]}
    figure, axes = plt.subplots(2, 2, figsize=(16, 12))
    for axis, (title, (area, columns, rows)) in zip(axes.flat, VIEWS.items()):
        pixels = images[area]
        part = pixels[:, rows[0]:rows[1], columns[0]:columns[1]]
        dark = np.percentile(part, 2, axis=(1, 2))[:, None, None]
        axis.imshow(np.clip((pixels - dark) / 2000, 0, 1).transpose(1, 2, 0),
                    interpolation="nearest")
        for name, zone in ZONES.items():
            if zone["area"] == area:
                axis.add_patch(plt.Polygon(zone["corners"], fill=False, color="cyan"))
                axis.annotate(name, zone["corners"][2], xytext=(0, -3),
                              textcoords="offset points", color="yellow", fontsize=8,
                              va="top", ha="center")
        axis.set(title=title, xlim=columns, ylim=rows[::-1])
    figure.suptitle(date)
    figure.tight_layout()
    figure.savefig(OUT / f"{date}.png", dpi=90)
    plt.close(figure)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for date in pick_dates():
        draw(date)
        print(OUT / f"{date}.png")


if __name__ == "__main__":
    main()
