# Saudi crude exports from satellite images

This student project asks one question: can free satellite images show how much
crude oil Saudi Arabia exports each month? The plan is to count how often tankers
are at the berths and compare that with official figures.

**Status: in progress.** Data collection and berth zones are done for Yanbu.
A ship detector is written, but its accuracy has not been measured yet, so there
are no export estimates or results.

## Scope

- Ports: Yanbu, including the Al Muajjiz terminal to its south. Ras Tanura and
  Juaymah come later, only if Yanbu works.
- Period: 2023-01-01 to 2025-12-31. The code rejects any other date.
- The output is monthly totals only. The project does not track ships live,
  identify them or show where they are now.

## Data

| Source | Used for |
|---|---|
| Sentinel-2 L2A, from [Earth Search](https://earth-search.aws.element84.com/v1) | Images of the berths |
| [IMF PortWatch](https://portwatch.imf.org) | Monthly tanker calls per port |
| [JODI Oil](https://www.jodidata.org) | Official monthly crude exports |
| [FRED DCOILBRENTEU](https://fred.stlouisfed.org/series/DCOILBRENTEU) | Brent price |

Contains modified Copernicus Sentinel data 2023-2025. The code downloads the
images and tables. This repository stores only small example figures.

## How to run

You need Python 3.12 or newer. Run everything from the main folder.

    python -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt

| Command | What it does |
|---|---|
| `python -m saudi.check_sources` | Tests every source and prints what it has |
| `python -m saudi.download yanbu` | Downloads the Yanbu crops (about 1 GB) |
| `python -m saudi.download muajjiz` | Downloads the Al Muajjiz crops |
| `python -m saudi.check_offset` | Checks images with a suspicious brightness flag |
| `python -m saudi.draw_zones` | Draws the berth zones on six images |
| `python -m saudi.draw_outer` | Draws the rarely used outer berths |
| `python -m saudi.empty_look` | Learns and draws how each berth looks when empty |
| `python -m saudi.run_detector` | Runs the detector on 2023 and 2024 images |
| `python -m saudi.label` | Opens the tool for labelling 200 images by hand |
| `python -m unittest` | Runs the tests |

## Method so far

1. Read only the small area around each port. Skip an image only if more than
   95% of that area is cloudy or missing. The image of 2024-02-08 is excluded
   because it was over-corrected: almost all of its open water has the lowest
   possible value.
2. Draw a zone around each berth. The zones are in `config/yanbu.json`. The first
   draft also used 2025 images to see where ships park. The zones were then
   checked on 2023 and 2024 images alone, and no zone was moved.
3. Write down what each berth loads, with a source. If no source links a
   terminal to a jetty, the cargo is "unknown".

## Brightness offset check

Some images are marked as missing a brightness correction, which would make every
band about 1000 too bright. The table shows how much brighter the open sea is in
each marked image than in the four nearest normal images (negative means darker).

| Area | Date | Cloud share | Red | Green | Blue | Near infrared | Needs correction |
|---|---|---|---|---|---|---|---|
| yanbu | 2025-01-23 | 0.011 | 15 | 3 | -20 | 8 | no |
| yanbu | 2025-02-02 | 0.002 | 48 | 49 | 42 | 40 | no |
| yanbu | 2025-02-17 | 0.005 | 61 | 123 | 200 | 18 | no |
| yanbu | 2025-02-22 | 0.081 | 86 | 120 | 148 | 54 | no |
| yanbu | 2025-02-27 | 0.751 | 0 | 0 | 0 | -36 | no |
| yanbu | 2025-03-04 | 0.000 | 124 | 152 | 217 | 75 | no |
| yanbu | 2025-03-09 | 0.001 | 135 | 190 | 311 | 75 | no |
| muajjiz | 2025-01-23 | 0.005 | 0 | -10 | -72 | -2 | no |
| muajjiz | 2025-02-02 | 0.008 | 36 | 38 | 10 | 34 | no |
| muajjiz | 2025-02-17 | 0.012 | -48 | 92 | 190 | -118 | no |
| muajjiz | 2025-02-22 | 0.007 | 4 | 114 | 150 | -53 | no |
| muajjiz | 2025-02-27 | 0.151 | -102 | -24 | 0 | -146 | no |
| muajjiz | 2025-03-04 | 0.003 | 39 | 140 | 219 | -19 | no |
| muajjiz | 2025-03-09 | 0.004 | -19 | 119 | 273 | -88 | no |

No image needs correcting, because the largest difference is 311, far below 1000.

## Known limitations

- An image shows that a ship is present, not what it loads or how much.
- There is an image about every five days, so short visits can be missed.
- Aramco's documents name the terminals but give no berth coordinates. Three
  jetties were matched to them by the number and layout of their berths.
- The crude berths in the north can also load fuel oil.
- No ship was seen at `north_outer_3` in 2023 or 2024, so it is "unconfirmed".
- The Sentinel-2 cloud mask sometimes labels a bright ship as cloud.

## Credits

The idea comes from
[Oil Infrastructure Watch](https://github.com/BoraBora10/ie421-oil-infrastructure-watch)
by Bora Koyuncuoglu and Chris Wu, a class project about oil berths in Rotterdam.
It has no licence, so none of its code or data is used here.

The `arzew/` folder holds an earlier experiment on the port of Arzew, Algeria.

## How AI was used

Claude Code wrote most of the code and this README, proposed the berth zones and
searched for sources. The author set the scope and rules and reviewed the zones.
