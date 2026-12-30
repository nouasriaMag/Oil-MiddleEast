"""Label 200 random berth images by hand. python -m saudi.label"""
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from saudi.berths import BERTHS, read_berth, window_edges
from saudi.draw_zones import brighten, darkest_level, draw_outline, read_saved_images

SEEN = Path("data/already_seen.csv")
LABELS = Path("data/labels.csv")
IMAGES_PER_PERIOD = 100
SEED = 2026  # fixed, so the same 200 images are chosen every time
KEYS = {"o": "occupied", "e": "empty", "u": "unclear"}
HELP = "o = occupied     e = empty     u = unclear     b = go back     q = save and quit"


def list_unseen():
    """List every berth and date that nobody has looked at yet."""
    pairs = [(name, date) for name, berth in BERTHS.items()
             for date in read_saved_images(berth["area"])["date"]]
    seen = pd.read_csv(SEEN)
    seen_pairs = set(zip(seen["berth"], seen["date"]))
    unseen = [pair for pair in pairs if pair not in seen_pairs]
    return pd.DataFrame(unseen, columns=["berth", "date"])


def choose_images():
    """Choose 100 images from 2023-2024 and 100 from 2025, in mixed order."""
    unseen = list_unseen()
    is_2025 = unseen["date"] >= "2025"
    early = unseen[~is_2025].sample(IMAGES_PER_PERIOD, random_state=SEED)
    late = unseen[is_2025].sample(IMAGES_PER_PERIOD, random_state=SEED)
    mixed = pd.concat([early, late]).sample(frac=1, random_state=SEED)
    return mixed.reset_index(drop=True)


def load_labels():
    if LABELS.exists():
        return list(pd.read_csv(LABELS)["label"])
    return []


def save_labels(images, labels):
    done = images.head(len(labels)).copy()
    done["label"] = labels
    done.to_csv(LABELS, index=False)


def show_image(figure, axes, images, labels):
    """Show the next image twice: with normal and with strong contrast."""
    if len(labels) == len(images):
        plt.close(figure)
        return
    name, date = images.loc[len(labels), ["berth", "date"]]
    left, right, top, bottom = window_edges(BERTHS[name])
    bands, _ = read_berth(name, date)
    dark = darkest_level(bands[:3], 5)
    for axis, contrast_range in zip(axes, [2000, 700]):
        axis.clear()
        axis.imshow(brighten(bands[:3], dark, contrast_range), interpolation="nearest",
                    extent=(left - 0.5, right + 0.5, bottom + 0.5, top - 0.5))
        draw_outline(axis, BERTHS[name])
        axis.axis("off")
    # The berth name and date stay hidden, so they cannot influence the label.
    figure.suptitle(f"Image {len(labels) + 1} of {len(images)}\n{HELP}", fontsize=14)
    figure.canvas.draw_idle()


def start_labelling():
    images = choose_images()
    labels = load_labels()
    figure, axes = plt.subplots(1, 2, figsize=(15, 8))
    # matplotlib uses some of the same keys for zooming, so its shortcuts are turned off.
    figure.canvas.mpl_disconnect(figure.canvas.manager.key_press_handler_id)

    def on_key(event):
        if event.key == "q":
            plt.close(figure)
            return
        if event.key in KEYS:
            labels.append(KEYS[event.key])
        elif event.key == "b" and labels:
            labels.pop()
        else:
            return
        save_labels(images, labels)
        show_image(figure, axes, images, labels)

    figure.canvas.mpl_connect("key_press_event", on_key)
    show_image(figure, axes, images, labels)
    plt.show()
    print(f"{len(labels)} of {len(images)} images labelled, saved in {LABELS}")


if __name__ == "__main__":
    start_labelling()
