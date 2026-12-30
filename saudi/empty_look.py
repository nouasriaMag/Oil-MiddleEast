"""Learn how each berth looks when it is empty. python -m saudi.empty_look"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from scipy.ndimage import binary_dilation

from saudi.berths import BERTHS, berth_masks, read_berth, window_edges
from saudi.download import CLOUD_CLASSES
from saudi.draw_zones import brighten, draw_outline, read_saved_images

LOOKS = Path("data/empty_looks.npz")
PICTURE = Path("reports/empty_looks.png")
MAX_CLOUD_AROUND = 0.05
FEWEST_IMAGES = 15


def find_open_water(all_bands, around):
    """Remove the jetty, land and reefs from the area around the berth."""
    typical_red = np.median(all_bands[:, 0], axis=0)
    water_level = np.percentile(typical_red, 10)
    not_water = binary_dilation(typical_red > water_level + 250)
    return around & ~not_water


def cloud_share(scl, water):
    return np.isin(scl[water], CLOUD_CLASSES).mean()


def subtract_water(bands, water):
    """Set the brightness of the surrounding water to zero in every band."""
    level = np.median(bands[:, water], axis=1)
    return bands - level[:, None, None]


def typical_spread(values, axis):
    """Measure how much values vary, without being fooled by a few extreme ones."""
    middle = np.median(values, axis=axis, keepdims=True)
    # 1.48 turns this measure into the size of a standard deviation.
    return 1.48 * np.median(np.abs(values - middle), axis=axis)


def choose_empty_images(images, zone):
    """Find the images that look most like an empty berth."""
    # Ships are usually brighter than water, so darker values show the empty berth.
    look = np.percentile(images, 20, axis=0)
    for _ in range(3):
        change = np.abs(images - look).max(axis=1)
        changed_share = (change[:, zone] > 300).mean(axis=1)
        limit = max(0.12, np.sort(changed_share)[FEWEST_IMAGES - 1])
        chosen = images[changed_share <= limit]
        look = np.median(chosen, axis=0)
    return chosen


def learn_empty_look(images, berth):
    """Learn the empty look from a list of (color bands, cloud mask) pairs."""
    zone, around = berth_masks(berth)
    all_bands = np.stack([bands for bands, _ in images])
    water = find_open_water(all_bands, around)
    clear = [subtract_water(bands, water) for bands, scl in images
             if cloud_share(scl, water) < MAX_CLOUD_AROUND]
    empty = choose_empty_images(np.stack(clear), zone)
    return {
        "look": np.median(empty, axis=0),
        "spread": typical_spread(empty, axis=0),
        "water": water,
        "clear_images": len(clear),
        "empty_images": len(empty),
    }


def learn_all():
    """Learn all 15 berths from 2023 and 2024 images."""
    looks = {}
    for name, berth in BERTHS.items():
        dates = read_saved_images(berth["area"])["date"]
        dates = dates[dates < "2025"]
        images = [read_berth(name, date) for date in dates]
        looks[name] = learn_empty_look(images, berth)
        print(f"{name}: learned from {looks[name]['empty_images']} of "
              f"{looks[name]['clear_images']} clear images")
    return looks


def save_looks(looks):
    arrays = {f"{name}/{key}": value for name, look in looks.items()
              for key, value in look.items()}
    np.savez_compressed(LOOKS, **arrays)


def load_looks():
    looks = {name: {} for name in BERTHS}
    with np.load(LOOKS) as file:
        for key in file.files:
            name, part = key.split("/")
            looks[name][part] = file[key]
    return looks


def draw_looks(looks):
    figure, axes = plt.subplots(3, 5, figsize=(22, 14))
    for number, (axis, name) in enumerate(zip(axes.flat, BERTHS), start=1):
        left, right, top, bottom = window_edges(BERTHS[name])
        colors = brighten(looks[name]["look"][:3], 0, 1000)
        axis.imshow(colors, extent=(left - 0.5, right + 0.5, bottom + 0.5, top - 0.5),
                    interpolation="nearest")
        draw_outline(axis, BERTHS[name])
        axis.set_title(f"{number}. {name}", fontsize=16)
        axis.axis("off")
    figure.suptitle("Learned empty look. No blue box should contain a ship.", fontsize=22)
    figure.tight_layout()
    figure.savefig(PICTURE, dpi=65)


def main():
    looks = learn_all()
    save_looks(looks)
    draw_looks(looks)
    print(PICTURE)


if __name__ == "__main__":
    main()
