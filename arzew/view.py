"""Show one image and read pixel coordinates: python arzew/view.py 2024-07-25"""
import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import rasterio

BERTHS = Path("berths.json")


def load_colors(date):
    with rasterio.open(f"data/images/{date}.tif") as src:
        pixels = src.read([1, 2, 3])
    return np.clip(pixels.transpose(1, 2, 0) / 2500, 0, 1)


def show(date):
    figure, axes = plt.subplots(figsize=(12, 10))
    axes.imshow(load_colors(date), interpolation="nearest")
    axes.set_title(f"{date}   click: add corner   u: undo   n: print zone and start next")
    zones = json.loads(BERTHS.read_text()) if BERTHS.exists() else {}
    for name, corners in zones.items():
        axes.add_patch(plt.Polygon(corners, fill=False, color="yellow"))
        axes.annotate(name, corners[0], color="yellow")
    axes.set_autoscale_on(False)
    line, = axes.plot([], [], "c.-")
    corners = []

    def redraw():
        line.set_data([c[0] for c in corners], [c[1] for c in corners])
        figure.canvas.draw_idle()

    def click(event):
        if event.inaxes is axes and event.button == 1 and not axes.get_navigate_mode():
            corners.append([round(event.xdata), round(event.ydata)])
            print("column, row:", corners[-1], flush=True)
            redraw()

    def key(event):
        if event.key == "u" and corners:
            corners.pop()
        elif event.key == "n" and corners:
            print(f'"NAME": {json.dumps(corners)},', flush=True)
            corners.clear()
        redraw()

    figure.canvas.mpl_connect("button_press_event", click)
    figure.canvas.mpl_connect("key_press_event", key)
    return figure


if __name__ == "__main__":
    show(sys.argv[1])
    plt.show()
