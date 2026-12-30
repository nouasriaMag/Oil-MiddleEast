"""Decide whether a berth is occupied, empty or unknown."""
import numpy as np
from scipy.ndimage import binary_closing, label

from saudi.berths import berth_masks, distances_along_and_across, METERS_PER_PIXEL
from saudi.download import CLOUD_CLASSES
from saudi.empty_look import cloud_share, subtract_water, typical_spread

# These two settings were tuned on the 2023 and 2024 labels, then frozen before the 2025 test.
CLOUD_LIMIT = 0.20
CHANGE_LIMIT = 6

VISIBLE_SHARE = 0.95
WIDEST_SHIP_M = 125
DIM_SHIP_FACTOR = 0.6
SOLID_SHARE = 0.6
SMALLEST_NOISE = 40  # stops very calm water from making tiny changes look large


def measure_change(bands, look):
    """Compare a berth with its empty look, in units of noise."""
    difference = subtract_water(bands, look["water"]) - look["look"]
    roughness_today = typical_spread(difference[:, look["water"]], axis=1)
    noise = np.maximum(look["spread"], roughness_today[:, None, None])
    noise = np.maximum(noise, SMALLEST_NOISE)
    # The absolute value finds dark ships as well as bright ones.
    return np.abs(difference / noise).max(axis=0)


def find_largest_patch(changed):
    """Keep only the largest group of touching pixels."""
    joined = binary_closing(changed)
    patches, _ = label(joined, structure=np.ones((3, 3)))
    sizes = np.bincount(patches.ravel())
    sizes[0] = 0  # patch 0 is the background
    return (patches == sizes.argmax()) & joined


def measure_patch(patch, berth):
    """Return the length and width in meters, and how solid the patch is."""
    if not patch.any():
        return 0, 0, 0
    along, across = distances_along_and_across(berth)
    length = np.ptp(along[patch]) + METERS_PER_PIXEL
    width = np.ptp(across[patch]) + METERS_PER_PIXEL
    area = patch.sum() * METERS_PER_PIXEL ** 2
    return length, width, area / (length * width)


def has_ship(change, zone, berth, change_limit):
    """Look for a ship-sized patch, then for a dimmer but solid one."""
    strong = find_largest_patch((change > change_limit) & zone)
    length, width, _ = measure_patch(strong, berth)
    if length >= berth["shortest_ship_m"] and width <= WIDEST_SHIP_M:
        return True
    dim = find_largest_patch((change > change_limit * DIM_SHIP_FACTOR) & zone)
    length, width, solid = measure_patch(dim, berth)
    return (length >= berth["shortest_ship_m"] and width <= WIDEST_SHIP_M
            and solid >= SOLID_SHARE)


def classify_berth(bands, scl, berth, look,
                   cloud_limit=CLOUD_LIMIT, change_limit=CHANGE_LIMIT):
    """Answer occupied, empty or unknown for one berth in one image."""
    zone, _ = berth_masks(berth)
    ship = has_ship(measure_change(bands, look), zone, berth, change_limit)

    hidden = np.isin(scl, CLOUD_CLASSES) | (bands == 0).all(axis=0)
    zone_is_visible = 1 - hidden[zone].mean() >= VISIBLE_SHARE
    clear_around = cloud_share(scl, look["water"]) < cloud_limit
    # The cloud mask often labels bright ships as cloud, so a ship in clear water counts.
    if not zone_is_visible and not (ship and clear_around):
        return "unknown"
    return "occupied" if ship else "empty"
