"""Check images whose brightness offset is marked as not applied. python -m saudi.check_offset"""
import numpy as np
import pandas as pd
import rasterio

OPEN_SEA = {  # area: rows, columns
    "yanbu": (slice(600, 725), slice(0, 300)),
    "muajjiz": (slice(325, 445), slice(0, 100)),
}


def water_brightness(area, date):
    """Measure how bright the open sea is in red, green, blue and near infrared."""
    rows, columns = OPEN_SEA[area]
    with rasterio.open(f"data/images/{area}/{date}.tif") as file:
        bands = file.read([1, 2, 3, 4]).astype(float)
    # The darkest 1% is used because clouds would raise the average.
    return np.percentile(bands[:, rows, columns], 1, axis=(1, 2))


def nearest_dates(images, date):
    """Find the four images taken closest to a date."""
    days_apart = (pd.to_datetime(images["date"]) - pd.Timestamp(date)).abs()
    nearest = days_apart.sort_values().index[:4]
    return images.loc[nearest, "date"]


def needs_correction(difference):
    """Say whether every band is too bright by about 1000."""
    # A missing offset adds 1000 to every band, so 500 is halfway.
    return bool(np.min(difference) > 500)


def check_area(area):
    """Compare the water in each flagged image with the nearest normal images."""
    log = pd.read_csv(f"data/images_{area}.csv")
    saved = log[log["status"] == "saved"]
    flagged = saved[~saved["offset_applied"]]
    normal = saved[saved["offset_applied"] & (saved["cloud"] < 0.1)]

    results = []
    for _, image in flagged.iterrows():
        nearby_brightness = [water_brightness(area, date)
                             for date in nearest_dates(normal, image["date"])]
        usual_brightness = np.median(nearby_brightness, axis=0)
        difference = water_brightness(area, image["date"]) - usual_brightness
        red, green, blue, nir = difference.round()
        results.append({
            "area": area,
            "date": image["date"],
            "cloud": image["cloud"],
            "red": red,
            "green": green,
            "blue": blue,
            "nir": nir,
            "correct": needs_correction(difference),
        })
    return pd.DataFrame(results)


if __name__ == "__main__":
    both_areas = pd.concat([check_area("yanbu"), check_area("muajjiz")])
    print(both_areas.to_string(index=False))
