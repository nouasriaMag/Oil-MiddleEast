"""Step 2: download every usable crop of a port. python -m saudi.download yanbu"""
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio

from saudi.dates import check_date
from saudi.images import PORTS, find_images, read_crop

BANDS = ["red", "green", "blue", "nir", "scl"]
CLOUD_CLASSES = [3, 8, 9, 10]  # shadow, medium cloud, high cloud, thin cirrus
MAX_HIDDEN = 0.95
EMPTY_BAND = 0.99
EXCLUDED_DATES = ["2024-02-08"]  # over-corrected: the sea has the lowest value everywhere


def missing_percent(image):
    return image.properties["s2:nodata_pixel_percentage"]


def keep_one_per_date(images):
    """Keep the fullest image of each date, because all of them show the same ships."""
    chosen = {}
    for image in images:
        day = image.datetime.strftime("%Y-%m-%d")
        check_date(day)
        if day not in chosen or missing_percent(image) < missing_percent(chosen[day]):
            chosen[day] = image
    return chosen


def read_band(image, band, bbox, shape=None):
    return read_crop(image.assets[band].href, bbox, shape)


def measure_hidden(colors, scl):
    """Return the cloudy share and the missing share of a crop."""
    cloud_share = np.isin(scl, CLOUD_CLASSES).mean()
    colors = np.stack(colors)
    missing_share = (colors == 0).all(axis=0).mean()
    zeros_per_band = (colors == 0).mean(axis=(1, 2))
    if zeros_per_band.max() > EMPTY_BAND:
        missing_share = 1.0

    return round(float(cloud_share), 3), round(float(missing_share), 3)


def save_crop(path, bands, crs, transform):
    height, width = bands[0].shape
    unfinished = path.with_suffix(".part")
    with rasterio.open(unfinished, "w", driver="GTiff", count=len(bands), dtype="uint16",
                       height=height, width=width, crs=crs, transform=transform,
                       compress="deflate", predictor=2) as file:
        file.write(np.stack(bands).astype("uint16"))
        file.descriptions = BANDS
    unfinished.rename(path)


def download_crop(image, bbox, path):
    """Save one crop unless it is hopeless, and return its status and hidden shares."""
    already_saved = path.exists()
    if already_saved:
        with rasterio.open(path) as file:
            red, green, blue, nir, scl = file.read()
    else:
        red, crs, transform = read_band(image, "red", bbox)
        green, _, _ = read_band(image, "green", bbox, red.shape)
        blue, _, _ = read_band(image, "blue", bbox, red.shape)
        nir, _, _ = read_band(image, "nir", bbox, red.shape)
        scl, _, _ = read_band(image, "scl", bbox, red.shape)

    cloud_share, missing_share = measure_hidden([red, green, blue, nir], scl)
    if cloud_share + missing_share > MAX_HIDDEN:
        return "skipped", cloud_share, missing_share

    if not already_saved:
        save_crop(path, [red, green, blue, nir, scl], crs, transform)
    return "saved", cloud_share, missing_share


def process_image(port, day, image):
    """Download one image and return its line for the log."""
    path = Path("data/images") / port / f"{day}.tif"
    try:
        status, cloud_share, missing_share = download_crop(image, PORTS[port]["bbox"], path)
    except Exception as error:
        status, cloud_share, missing_share = f"failed: {error}", None, None
    if day in EXCLUDED_DATES:
        status = "excluded"
    return {
        "date": day,
        "item": image.id,
        "baseline": image.properties["s2:processing_baseline"],
        "offset_applied": image.properties["earthsearch:boa_offset_applied"],
        "cloud": cloud_share,
        "missing": missing_share,
        "status": status,
    }


def print_summary(log):
    short_status = log["status"].str.split(":").str[0]
    print(short_status.value_counts().to_dict())
    saved_months = log.loc[log["status"] == "saved", "date"].str[:7]
    saved_per_month = saved_months.value_counts()
    print("saved per month: min", saved_per_month.min(), "over", len(saved_per_month), "months")


def main(port):
    folder = Path("data/images") / port
    folder.mkdir(parents=True, exist_ok=True)
    images = keep_one_per_date(find_images(port))
    with ThreadPoolExecutor(24) as pool:
        downloads = [pool.submit(process_image, port, day, image)
                     for day, image in images.items()]
    log = pd.DataFrame([download.result() for download in downloads])
    log.to_csv(f"data/images_{port}.csv", index=False)
    print_summary(log)
    if log["status"].str.startswith("failed").any():
        sys.exit("Some downloads failed: run this command again")


if __name__ == "__main__":
    main(sys.argv[1])
