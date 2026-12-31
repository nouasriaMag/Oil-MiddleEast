# Can satellite images predict the oil market?

This project tests a chain of ideas using free satellite images of Yanbu, a
Saudi oil port: count the tankers at its berths, use that to estimate Saudi
crude exports, then see whether it helps predict the Brent oil price.

**Answer: not with this method.** The detector finds ships well. But counting
them did not predict crude exports or the Brent price better than very simple
guesses.

## Background

I was already interested in tracking oil ports from space. While planning this
project, I also studied an existing project about berths in Rotterdam and in 
Nordic countries. I chose the Middle East since it has more daylight than 
Northern Europe on average.
None of its code or data is used here.
## Results

All tests ran once on 2025. The pass marks were written before that, in
[docs/test_plan.md](docs/test_plan.md).

| Test | Result | Main numbers |
|---|---|---|
| A. Ship detector | **Pass** | Precision 92% (24 of 26, 95% interval 76 to 98%). Recall 89% (24 of 27, 72 to 96%), with unknown ships counted as missed. The pass mark was 80%. |
| B. Tanker calls | **Pass, but weak** | Average error 11.0 calls a month. "Same as last month": 12.5. |
| C. Crude exports | **Fail** | Average error 386 thousand barrels a day. "Same as last month": 312. |
| D. Brent forecast | **Fail** | Average error 4.76 dollars. "No change": 4.57. |

B is weak because always guessing the 2023-2024 average gives an error of 11.1 calls,
almost the same as the model. This extra check was added after the results were seen.
For B, C and D the 95% interval of the difference includes zero, so none of these
differences is certain.

The full report is in `reports/report.html`, and all numbers are in
`reports/results.json`.

![Share of readings with a ship at 12 Yanbu berths, 2023-2025](reports/1_activity_test_B.png)
![Share of readings with a ship at 7 crude berths, 2023-2025](reports/2_activity_test_C.png)
![Tanker calls at Yanbu in 2025, official and predicted](reports/3_tanker_calls_2025.png)
![Saudi crude exports in 2025, official and predicted](reports/4_crude_exports_2025.png)
![Brent oil price in 2025, real and predicted](reports/5_brent_price_2025.png)

## Scope

- Port: Yanbu only, including the Al Muajjiz terminal to its south.
- Period: 2023-01-01 to 2025-12-31. The code rejects any other date.
- Results are monthly. The answers for single berths and past dates are also stored in
  `data/`, so that the results can be checked. The project does not track ships live,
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
| `python -m saudi.tune` | Compares detector settings on the 2023-2024 labels |
| `python -m saudi.final_test` | Runs the four final tests |
| `python -m saudi.report` | Writes the HTML report |
| `python -m unittest` | Runs the unit tests |

## Method

1. Read only the small area around each port. Skip an image only if more than
   95% of that area is cloudy or missing. The image of 2024-02-08 is excluded
   because it was over-corrected: almost all of its open water has the lowest
   possible value.
2. Draw a zone around each berth. The zones are in `config/yanbu.json`. The first
   draft also used 2025 images to see where ships park. The zones were then
   checked on 2023 and 2024 images alone, and no zone was moved.
3. Write down what each berth loads, with a source. If no source links a
   terminal to a jetty, the cargo is "unknown".
4. Learn how each berth looks when it is empty, from 2023 and 2024 images.
5. Compare each image with that empty look. A ship-sized change means "occupied". If
   less than 95% of the berth is visible, the answer is usually "unknown". The details
   are in `docs/detector_plan.md`.
6. Tune two settings on 100 labels from 2023-2024, then freeze them.
7. Calculate activity: the share of readings in a month that had a ship.
8. Fit a straight line on 2023-2024 and predict 2025.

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

- There are only 12 test months (11 for Brent) and one port area.
- JODI covers all Saudi ports, but this project covers only Yanbu.
- All JODI values used here are marked "data not assessed" by JODI.
- One person made the labels.
- An image shows that a ship is present, not what it loads or how much.
- There is an image about every five days, so short visits can be missed.
- Aramco's documents name the terminals but give no berth coordinates. Three
  jetties were matched to them by the number and layout of their berths.
- The crude berths in the north can also load fuel oil.
- No ship was seen at `north_outer_3` in 2023 or 2024, so it is "unconfirmed".
- The Sentinel-2 cloud mask sometimes labels a bright ship as cloud. The detector
  corrects many of these cases, but not all.

## How AI was used

I set the question, the scope and the rules. I wrote and reviewed some of the code,
checked the berth zones and the empty berths, approved the detector plan, and labelled
the 200 images by hand.

Claude Code wrote most of the code. It also proposed some of the berth zones and
the detector design, searched for sources, and wrote the first draft of this README,
which I then edited in my own words.

# Video

https://github.com/user-attachments/assets/7a387c3b-9432-48d5-ad3f-2bcdd4e7c86e


