"""Draw ships at the rarely used outer berths. python -m saudi.draw_outer"""
import matplotlib.pyplot as plt

from saudi.draw_zones import (BERTHS, OUT, brighten, crop, darkest_level, draw_outline,
                              read_colors, read_saved_images)

SHIPS_SEEN = [  # found by eye in the 2023 and 2024 images
    ("north_outer_1", "2023-01-24"),
    ("north_outer_1", "2023-09-11"),
    ("north_outer_1", "2024-06-17"),
    ("north_outer_1", "2024-08-01"),
    ("north_outer_1", "2024-08-31"),
    ("north_outer_1", "2024-10-25"),
    ("north_outer_4", "2024-05-13"),
    ("north_outer_4", "2024-08-11"),
]


def show_crop(axis, date, columns, rows, contrast_range):
    colors = crop(read_colors("yanbu", date), columns, rows)
    dark = darkest_level(colors, 5)
    left, right = columns
    top, bottom = rows
    axis.imshow(brighten(colors, dark, contrast_range),
                extent=(left, right, bottom, top), interpolation="nearest")
    axis.axis("off")


def draw_ships_seen():
    figure, axes = plt.subplots(2, 4, figsize=(18, 7))
    for axis, (name, date) in zip(axes.flat, SHIPS_SEEN):
        show_crop(axis, date, columns=(110, 295), rows=(172, 285), contrast_range=2000)
        draw_outline(axis, BERTHS[name])
        axis.set_title(f"{name}  {date}")
    figure.tight_layout()
    figure.savefig(OUT / "outer_berth_ships.png", dpi=80)


def draw_north_outer_3():
    """Draw this berth on every 2023 and 2024 date, to show that no ship was missed."""
    dates = read_saved_images("yanbu")["date"]
    dates = dates[dates < "2025"]
    figure, axes = plt.subplots(10, 14, figsize=(24, 14))
    for axis in axes.flat:
        axis.axis("off")
    for axis, date in zip(axes.flat, dates):
        # A lower contrast range makes even a dark ship stand out.
        show_crop(axis, date, columns=(196, 246), rows=(225, 262), contrast_range=900)
        axis.set_title(date, fontsize=9, pad=2)
    figure.subplots_adjust(left=0, bottom=0, right=1, top=0.98, wspace=0.02, hspace=0.12)
    figure.savefig(OUT / "north_outer_3_every_date.png", dpi=75)


if __name__ == "__main__":
    draw_ships_seen()
    draw_north_outer_3()
