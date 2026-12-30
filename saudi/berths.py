"""Find the zone, the water around it and the direction of a berth."""
import json
from pathlib import Path as FilePath

import numpy as np
import rasterio
from matplotlib.path import Path
from rasterio.windows import Window
from scipy.ndimage import distance_transform_edt

BERTHS = json.loads(FilePath("config/yanbu.json").read_text())
METERS_PER_PIXEL = 10
MARGIN = 18  # pixels read around the zone
GAP = 4  # two pixels of the cloud mask, so a bright ship is not counted as cloud around itself
AROUND = 14


def window_edges(berth):
    """Return the first and last column and row of the small image around a berth."""
    corners = np.array(berth["corners"])
    left, top = np.ceil(corners.min(axis=0)).astype(int) - MARGIN
    right, bottom = np.floor(corners.max(axis=0)).astype(int) + MARGIN
    return left, right, top, bottom


def window_shape(berth):
    left, right, top, bottom = window_edges(berth)
    return bottom - top + 1, right - left + 1


def pixel_positions(berth):
    """Return the row and column of every pixel, counted in the full image."""
    left, _, top, _ = window_edges(berth)
    rows, columns = np.indices(window_shape(berth))
    return rows + top, columns + left


def berth_masks(berth):
    """Mark the zone, and the area from 40 to 140 m outside it."""
    rows, columns = pixel_positions(berth)
    points = np.column_stack([columns.ravel(), rows.ravel()])
    zone = Path(berth["corners"]).contains_points(points).reshape(rows.shape)
    distance = distance_transform_edt(~zone)
    around = (distance > GAP) & (distance <= AROUND)
    return zone, around


def distances_along_and_across(berth):
    """Measure each pixel's position along the berth and across it, in meters."""
    rows, columns = pixel_positions(berth)
    start, end = np.array(berth["corners"][0]), np.array(berth["corners"][1])
    along_x, along_y = (end - start) / np.linalg.norm(end - start)
    along = columns * along_x + rows * along_y
    across = rows * along_x - columns * along_y
    return along * METERS_PER_PIXEL, across * METERS_PER_PIXEL


def read_berth(name, date):
    """Read the four color bands and the cloud mask around one berth."""
    berth = BERTHS[name]
    left, _, top, _ = window_edges(berth)
    height, width = window_shape(berth)
    with rasterio.open(f"data/images/{berth['area']}/{date}.tif") as file:
        pixels = file.read(window=Window(left, top, width, height))
    return pixels[:4].astype(float), pixels[4]
