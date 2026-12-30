# Saudi crude exports from satellite images

Can free satellite images of oil berths estimate how much crude Saudi Arabia
exports each month? This student project counts how often tankers are at the
berths and compares the result with official figures.

**Status: in progress.** Data collection and berth zones are done for Yanbu.
There is no ship detector yet, so there are no export estimates or results.

## Scope

- Ports: Yanbu, including the Al Muajjiz terminal to its south. Ras Tanura and
  Juaymah come later, only if Yanbu works.
- Period: 2023-01-01 to 2025-12-31. The code rejects any other date.
- Published estimates are monthly totals. There is no live tracking, no ship
  identification and no current positions.

## Data

| Source | Used for |
|---|---|
| Sentinel-2 L2A, from [Earth Search](https://earth-search.aws.element84.com/v1) | Images of the berths |
| [IMF PortWatch](https://portwatch.imf.org) | Monthly tanker calls per port |
| [JODI Oil](https://www.jodidata.org) | Official monthly crude exports |
| [FRED DCOILBRENTEU](https://fred.stlouisfed.org/series/DCOILBRENTEU) | Brent price |

Contains modified Copernicus Sentinel data 2023-2025. Images and tables are
downloaded by the code. This repository stores only small example figures.

## How to run

Run everything from the main folder.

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
| `python -m unittest` | Runs the tests |

## Method so far

1. Read only the small area around each port from every Sentinel-2 image.
   Skip a crop only if more than 95% of it is cloudy or missing.
2. Draw a zone around each berth in `config/yanbu.json`, using 2023 and 2024
   images only. 2025 is kept for one final test.
3. Record what each berth loads, with a source. If no source ties a terminal
   to a jetty, the cargo is "unknown".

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
