"""Download Sentinel-2 crops of the port of Arzew: python arzew/get_images.py 2023 2024"""
import json
import os
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
from rasterio.enums import Resampling
from rasterio.warp import transform_bounds
from rasterio.windows import from_bounds

SEARCH = "https://earth-search.aws.element84.com/v1/search"
PORT = (-0.35, 35.77, -0.20, 35.90)  # west, south, east, north
BANDS = ["red", "green", "blue", "nir", "scl"]
CLOUD_CLASSES = [3, 8, 9, 10]  # shadow, medium cloud, high cloud, cirrus
MAX_CLOUD = 0.95  # skip only hopeless images; berths are checked later
OUT = Path("data/images")
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_VERSION="2",
                  GDAL_HTTP_MERGE_CONSECUTIVE_RANGES="YES", GDAL_INGESTED_BYTES_AT_OPEN="32768",
                  GDAL_HTTP_TIMEOUT="90", GDAL_HTTP_MAX_RETRY="3", GDAL_HTTP_RETRY_DELAY="2")


def search(year):
    body = {
        "collections": ["sentinel-2-l2a"],
        "bbox": PORT,
        "datetime": f"{year}-01-01T00:00:00Z/{year}-12-31T23:59:59Z",
        "query": {"grid:code": {"eq": "MGRS-30SYE"}},
        "limit": 200,
    }
    items = []
    while body:
        request = urllib.request.Request(
            SEARCH, json.dumps(body).encode(), {"Content-Type": "application/json"})
        with urllib.request.urlopen(request, timeout=60) as response:
            page = json.load(response)
        items += page["features"]
        links = [x for x in page["links"] if x["rel"] == "next"]
        body = links[0]["body"] if links and page["features"] else None
    return items


def one_per_date(items):
    """Two passes minutes apart show the same ships: keep the fuller one."""
    best = {}
    for item in items:
        date = item["properties"]["datetime"][:10]
        missing = item["properties"]["s2:nodata_pixel_percentage"]
        if date not in best or missing < best[date]["properties"]["s2:nodata_pixel_percentage"]:
            best[date] = item
    return best


def read_crop(url, shape=None):
    with rasterio.open(url) as src:
        bounds = transform_bounds("EPSG:4326", src.crs, *PORT)
        window = from_bounds(*bounds, src.transform).round_offsets().round_lengths()
        pixels = src.read(1, window=window, out_shape=shape, resampling=Resampling.nearest)
        return pixels, src.crs, src.window_transform(window)


def download(date, item):
    path = OUT / f"{date}.tif"
    row = {"date": date, "item": item["id"], "time": item["properties"]["datetime"][11:19]}
    try:
        if path.exists():
            with rasterio.open(path) as src:
                red, scl = src.read(1), src.read(5)
        else:
            red, crs, transform = read_crop(item["assets"]["red"]["href"])
            scl = read_crop(item["assets"]["scl"]["href"], red.shape)[0]
        row["cloud"] = round(float(np.isin(scl, CLOUD_CLASSES).mean()), 3)
        row["missing"] = round(float((red == 0).mean()), 3)
        if row["cloud"] > MAX_CLOUD or row["missing"] > MAX_CLOUD:
            return row | {"status": "skipped"}
        if not path.exists():
            others = [read_crop(item["assets"][b]["href"], red.shape)[0] for b in BANDS[1:4]]
            partial = path.with_suffix(".part")
            with rasterio.open(partial, "w", driver="GTiff", count=5, dtype="uint16",
                               height=red.shape[0], width=red.shape[1], crs=crs,
                               transform=transform, compress="deflate", predictor=2) as dst:
                dst.write(np.stack([red, *others, scl]).astype("uint16"))
                dst.descriptions = BANDS
            partial.rename(path)
        return row | {"status": "saved"}
    except Exception as error:
        return row | {"status": f"failed: {error}"}


def main(years, limit=None):
    OUT.mkdir(parents=True, exist_ok=True)
    for year in years:
        images = sorted(one_per_date(search(year)).items())[:limit]
        with ThreadPoolExecutor(8) as pool:
            rows = list(pool.map(lambda pair: download(*pair), images))
        log = pd.DataFrame(rows)
        log.to_csv(f"data/images_{year}.csv", index=False)
        print(year, log["status"].str.split(":").str[0].value_counts().to_dict())


if __name__ == "__main__":
    main(sys.argv[1:])
