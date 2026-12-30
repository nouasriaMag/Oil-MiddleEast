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
MAX_BAD = 0.95  # skip only hopeless crops; each berth zone is checked later


def one_per_date(items):
    """Two images on one date show the same ships: keep the fuller one."""
    best = {}
    for item in items:
        day = str(check_date(item.datetime.strftime("%Y-%m-%d")))
        missing = item.properties.get("s2:nodata_pixel_percentage", 100)
        if day not in best or missing < best[day][0]:
            best[day] = (missing, item)
    return {day: item for day, (_, item) in sorted(best.items())}


def save(path, layers, crs, transform):
    partial = path.with_suffix(".part")
    with rasterio.open(partial, "w", driver="GTiff", count=len(layers), dtype="uint16",
                       height=layers[0].shape[0], width=layers[0].shape[1], crs=crs,
                       transform=transform, compress="deflate", predictor=2) as dst:
        dst.write(np.stack(layers).astype("uint16"))
        dst.descriptions = BANDS
    partial.rename(path)


def download(port, day, item):
    path = Path("data/images") / port / f"{day}.tif"
    bbox = PORTS[port]["bbox"]
    row = {"date": day, "item": item.id,
           "baseline": item.properties.get("s2:processing_baseline"),
           "offset_applied": item.properties.get("earthsearch:boa_offset_applied")}
    try:
        if path.exists():
            with rasterio.open(path) as src:
                red, scl = src.read(1), src.read(5)
        else:
            red, crs, transform = read_crop(item.assets["red"].href, bbox)
            scl = read_crop(item.assets["scl"].href, bbox, red.shape)[0]
        row["cloud"] = round(float(np.isin(scl, CLOUD_CLASSES).mean()), 3)
        row["missing"] = round(float((red == 0).mean()), 3)
        if row["cloud"] + row["missing"] > MAX_BAD:
            return row | {"status": "skipped"}
        if not path.exists():
            others = [read_crop(item.assets[b].href, bbox, red.shape)[0] for b in BANDS[1:4]]
            save(path, [red, *others, scl], crs, transform)
        return row | {"status": "saved"}
    except Exception as error:
        return row | {"status": f"failed: {error}"}


def main(port):
    (Path("data/images") / port).mkdir(parents=True, exist_ok=True)
    images = one_per_date(find_images(port))
    with ThreadPoolExecutor(24) as pool:
        rows = list(pool.map(lambda pair: download(port, *pair), images.items()))
    log = pd.DataFrame(rows)
    log.to_csv(f"data/images_{port}.csv", index=False)
    saved = log[log["status"] == "saved"]
    print(log["status"].str.split(":").str[0].value_counts().to_dict())
    print("saved per month: min", saved.groupby(saved["date"].str[:7]).size().min(),
          "over", saved["date"].str[:7].nunique(), "months")
    if log["status"].str.startswith("failed").any():
        sys.exit("Some downloads failed: run this command again")


if __name__ == "__main__":
    main(sys.argv[1])
