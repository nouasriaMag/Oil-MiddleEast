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

# These settings make it faster to read a small part of a large online image.
os.environ["GDAL_DISABLE_READDIR_ON_OPEN"] = "EMPTY_DIR"
os.environ["GDAL_INGESTED_BYTES_AT_OPEN"] = "32768"
os.environ["GDAL_HTTP_MERGE_CONSECUTIVE_RANGES"] = "YES"
os.environ["GDAL_HTTP_TIMEOUT"] = "60"
os.environ["GDAL_HTTP_MAX_RETRY"] = "3"


def find_images(port):
    """List a port's images in the study period, oldest first."""
    catalog = Client.open(EARTH_SEARCH)
    results = catalog.search(
        collections=["sentinel-2-l2a"],
        bbox=PORTS[port]["bbox"],
        datetime=f"{START}T00:00:00Z/{END}T23:59:59Z",
        query={"grid:code": {"eq": PORTS[port]["tile"]}},
        limit=100,
    )
    return sorted(results.items(), key=lambda image: image.datetime)


def read_crop(url, bbox, shape=None):
    """Read one band inside bbox, resized to shape if one is given."""
    with rasterio.open(url) as band:
        # The bbox is in degrees, but the image is measured in metres.
        bounds = transform_bounds("EPSG:4326", band.crs, *bbox)
        window = from_bounds(*bounds, band.transform)
        window = window.round_offsets().round_lengths()
        pixels = band.read(1, window=window, out_shape=shape, resampling=Resampling.nearest)
        return pixels, band.crs, band.window_transform(window)
