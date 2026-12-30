"""Find Sentinel-2 images and read only the crop around a port."""
import json
import os
from pathlib import Path

import rasterio
from pystac_client import Client
from rasterio.enums import Resampling
from rasterio.warp import transform_bounds
from rasterio.windows import from_bounds

from saudi.dates import END, START

EARTH_SEARCH = "https://earth-search.aws.element84.com/v1"
PORTS = json.loads(Path("config/ports.json").read_text())
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
                  GDAL_INGESTED_BYTES_AT_OPEN="32768",
                  GDAL_HTTP_MERGE_CONSECUTIVE_RANGES="YES", GDAL_HTTP_TIMEOUT="60", GDAL_HTTP_MAX_RETRY="3")


def search(port):
    settings = PORTS[port]
    found = Client.open(EARTH_SEARCH).search(
        collections=["sentinel-2-l2a"], bbox=settings["bbox"],
        datetime=f"{START}T00:00:00Z/{END}T23:59:59Z",
        query={"grid:code": {"eq": settings["tile"]}}, limit=100)
    return sorted(found.items(), key=lambda item: item.datetime)


def read_crop(url, bbox, shape=None):
    with rasterio.open(url) as src:
        bounds = transform_bounds("EPSG:4326", src.crs, *bbox)
        window = from_bounds(*bounds, src.transform).round_offsets().round_lengths()
        pixels = src.read(1, window=window, out_shape=shape, resampling=Resampling.nearest)
        return pixels, src.crs, src.window_transform(window)
