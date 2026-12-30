"""Draw ships at the rarely used outer berths. python -m saudi.draw_outer"""
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from saudi.draw_zones import BERTHS as ZONES, OUT, read_colors as load

SHIPS = {  # found by eye in the 2023 and 2024 images
    "north_outer_1": ["2023-01-24", "2023-09-11", "2024-06-17",
                      "2024-08-01", "2024-08-31", "2024-10-25"],
    "north_outer_4": ["2024-05-13", "2024-08-11"],
}


def show(axis, date, columns, rows, bright):
    part = load("yanbu", date)[:, rows[0]:rows[1], columns[0]:columns[1]]
    dark = np.percentile(part, 5, axis=(1, 2))[:, None, None]
    axis.imshow(np.clip((part - dark) / bright, 0, 1).transpose(1, 2, 0),
                extent=(columns[0], columns[1], rows[1], rows[0]), interpolation="nearest")
    axis.set_title(date, fontsize=9, pad=2)


def draw_ships():
    figure, axes = plt.subplots(2, 4, figsize=(18, 7))
    pairs = [(name, date) for name, dates in SHIPS.items() for date in dates]
    for axis, (name, date) in zip(axes.flat, pairs):
        show(axis, date, (110, 295), (172, 285), 2000)
        axis.add_patch(plt.Polygon(ZONES[name]["corners"], fill=False, color="cyan"))
        axis.set_title(f"{name}  {date}")
        axis.axis("off")
    figure.tight_layout()
    figure.savefig(OUT / "outer_berth_ships.png", dpi=80)


def draw_every_date(name="north_outer_3"):
    log = pd.read_csv("data/images_yanbu.csv")
    dates = log.query("status == 'saved' and date < '2025'")["date"]
    figure, axes = plt.subplots(10, 14, figsize=(24, 14))
    for axis in axes.flat:
        axis.axis("off")
    for axis, date in zip(axes.flat, dates):
        show(axis, date, (196, 246), (225, 262), 900)
    figure.subplots_adjust(0, 0, 1, 0.98, 0.02, 0.12)
    figure.savefig(OUT / f"{name}_every_date.png", dpi=75)


if __name__ == "__main__":
    draw_ships()
    draw_every_date()
