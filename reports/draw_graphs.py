"""Draw one dark graph for each CSV file in this folder: python draw_graphs.py"""
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

FOLDER = Path(__file__).parent
BACKGROUND = "#12161f"
TEXT = "#f2f4f8"
SOFT_TEXT = "#a9b2c3"
GRID = "#2a3140"
GRAY = "#a9b2c3"

plt.rcParams.update({"font.size": 14, "text.color": TEXT, "axes.edgecolor": GRID,
                     "xtick.color": SOFT_TEXT, "ytick.color": SOFT_TEXT})


def make_figure(title, subtitle, source):
    figure, axis = plt.subplots(figsize=(16, 10), facecolor=BACKGROUND)
    figure.subplots_adjust(left=0.13, right=0.97, top=0.80, bottom=0.25)
    axis.set_facecolor(BACKGROUND)
    axis.spines[["top", "right", "left"]].set_visible(False)
    axis.grid(axis="y", color=GRID, linewidth=1)
    axis.set_axisbelow(True)
    axis.tick_params(length=0, pad=8)
    figure.text(0.03, 0.935, title, fontsize=25, weight="bold")
    figure.text(0.03, 0.892, subtitle, fontsize=15, color=SOFT_TEXT)
    figure.text(0.03, 0.025, source, fontsize=11.5, color=SOFT_TEXT)
    return figure, axis


def draw_box(axis, x, y, text, edge, fill=BACKGROUND, size=14, **options):
    axis.text(x, y, text, ha="center", va="center", fontsize=size, weight="bold", color=TEXT,
              bbox={"boxstyle": "round,pad=0.4", "facecolor": fill, "edgecolor": edge,
                    "linewidth": 1.8}, **options)


def draw_row(axis, height, name, positions, values, edge, size=14):
    """Draw a row of boxed values below the graph."""
    under_axis = axis.get_xaxis_transform()
    axis.text(-0.015, height, name, ha="right", va="center", fontsize=13, color=SOFT_TEXT,
              transform=axis.transAxes)
    for x, value in zip(positions, values):
        draw_box(axis, x, height, value, edge, size=size, transform=under_axis, clip_on=False)


def draw_activity(file, title, berths, color, box_fill, lowest_box_height):
    table = pd.read_csv(FOLDER / f"{file}.csv")
    figure, axis = make_figure(
        title, f"Share of satellite readings with a ship, {berths}, by month",
        "Shaded band: every unknown reading counted as empty (low) or as occupied (high). "
        "Contains modified Copernicus Sentinel data 2023-2025.")
    x = table.index
    axis.fill_between(x, table["lowest"], table["highest"], color=color, alpha=0.22, linewidth=0,
                      label="Range from unknown readings")
    axis.plot(x, table["activity"], color=color, linewidth=3, label="Activity")
    axis.axvline(23.5, color=SOFT_TEXT, linewidth=1.3, linestyle=(0, (4, 4)))
    axis.text(23.8, 0.77, "2025: test year", fontsize=13, color=SOFT_TEXT)

    points = [("Highest", table["activity"].idxmax(), table["activity"].max() + 0.065),
              ("Lowest", table["activity"].idxmin(), lowest_box_height)]
    for name, place, height in points:
        value = table["activity"][place]
        month = pd.Timestamp(table["month"][place]).strftime("%b %Y")
        axis.plot([place, place], [value, height], color=TEXT, linewidth=1.3)
        axis.plot(place, value, "o", markersize=12, color=color, markeredgecolor=BACKGROUND,
                  markeredgewidth=2.5)
        draw_box(axis, place, height, f"{name}: {value:.0%}, {month}", color, box_fill)

    axis.set(xlim=(-0.6, 35.6), ylim=(0, 0.8))
    axis.set_yticks([0, 0.2, 0.4, 0.6, 0.8], ["0%", "20%", "40%", "60%", "80%"])
    axis.set_xticks(x[::3], [pd.Timestamp(m).strftime("%b\n%Y") for m in table["month"][::3]])

    table["occupied"] = table["activity"] * table["known_readings"]
    years = table.groupby(table["month"].str[:4])[
        ["occupied", "known_readings", "unknown_readings"]].sum()
    activity = years["occupied"] / years["known_readings"]
    unknown = years["unknown_readings"] / (years["known_readings"] + years["unknown_readings"])
    middles = [5.5, 17.5, 29.5]
    draw_row(axis, -0.20, "Activity, year", middles,
             [f"{year}:  {share:.0%}" for year, share in activity.items()], color, 15)
    draw_row(axis, -0.29, "Unknown readings", middles, [f"{s:.0%}" for s in unknown], GRAY, 15)
    axis.legend(loc="lower left", bbox_to_anchor=(0, 1.01), ncols=2, frameon=False)
    figure.savefig(FOLDER / f"{file}.png", dpi=120, facecolor=BACKGROUND)


def draw_prediction(file, title, unit, source, bar_color, bar_box, line_color, top, step):
    table = pd.read_csv(FOLDER / f"{file}.csv")
    official = table["official_figure"]
    predicted = table["predicted_from_activity"]
    last_month = table["same_as_last_month"]
    figure, axis = make_figure(title, f"{unit}, 2025", source)
    x = table.index
    axis.bar(x, official, width=0.62, color=bar_color, label="Official figure")
    axis.plot(x, last_month, "_", markersize=40, markeredgewidth=3, color=GRAY,
              label="Same as last month")
    axis.plot(x, predicted, "D-", linewidth=2.2, markersize=11, color=line_color,
              markeredgecolor=BACKGROUND, markeredgewidth=2, label="Predicted from satellite")
    for place, value in official.items():
        draw_box(axis, place, top * 0.2, f"{value:,.0f}", bar_color, bar_box)

    axis.set(xlim=(-0.6, 11.6), ylim=(0, top))
    ticks = range(0, top + 1, step)
    axis.set_yticks(ticks, [f"{tick:,}" for tick in ticks])
    axis.set_xticks(x, [pd.Timestamp(m).strftime("%b") for m in table["month"]])
    draw_row(axis, -0.145, "Predicted", x, [f"{v:,.0f}" for v in predicted], line_color)
    draw_row(axis, -0.235, "Last month", x, [f"{v:,.0f}" for v in last_month], GRAY)
    model_error = (predicted - official).abs().mean()
    simple_error = (last_month - official).abs().mean()
    decimals = 1 if model_error < 100 else 0
    axis.text(0, -0.335, f"Average error:  satellite {model_error:,.{decimals}f}   |   "
              f"same as last month {simple_error:,.{decimals}f}", fontsize=16, weight="bold",
              transform=axis.transAxes)
    handles, names = axis.get_legend_handles_labels()
    order = [2, 1, 0]  # official figure first
    axis.legend([handles[i] for i in order], [names[i] for i in order], loc="lower left",
                bbox_to_anchor=(0, 1.01), ncols=3, frameon=False, markerscale=0.6)
    figure.savefig(FOLDER / f"{file}.png", dpi=120, facecolor=BACKGROUND)


def draw_brent():
    """Draw the oil price one month after each forecast, next to the forecast."""
    table = pd.read_csv(FOLDER / "5_brent_price_2025.csv")
    real = table["official_figure"]
    predicted = table["predicted_from_activity"]
    no_change = table["no_change"]
    figure, axis = make_figure(
        "Brent oil price: real and predicted",
        "Dollars per barrel, one month after each forecast, by month of forecast, 2025",
        "Price: FRED, series DCOILBRENTEU. Predictions use berth activity at Yanbu.")
    x = table.index
    bars = axis.bar(x, real, width=0.62, color="#d55181")
    simple, = axis.plot(x, no_change, "_", markersize=40, markeredgewidth=3, color=GRAY)
    model, = axis.plot(x, predicted, "D-", linewidth=2.2, markersize=11, color="#3987e5",
                       markeredgecolor=BACKGROUND, markeredgewidth=2)
    for place, value in real.items():
        draw_box(axis, place, 20, f"${value:.1f}", "#d55181", "#64233b")
    axis.set(xlim=(-0.6, len(table) - 0.4), ylim=(0, 100))
    axis.set_yticks([0, 20, 40, 60, 80, 100], ["$0", "$20", "$40", "$60", "$80", "$100"])
    axis.set_xticks(x, [pd.Timestamp(m).strftime("%b") for m in table["forecast_month"]])
    draw_row(axis, -0.145, "Predicted", x, [f"${v:.1f}" for v in predicted], "#3987e5")
    draw_row(axis, -0.235, "No change", x, [f"${v:.1f}" for v in no_change], GRAY)
    model_error = (predicted - real).abs().mean()
    simple_error = (no_change - real).abs().mean()
    axis.text(0, -0.335, f"Average error:  satellite \\${model_error:.2f}   |   "
              f"no change \\${simple_error:.2f}", fontsize=16, weight="bold",
              transform=axis.transAxes)
    axis.legend([bars, model, simple], ["Real price", "Predicted from satellite", "No change"],
                loc="lower left", bbox_to_anchor=(0, 1.01), ncols=3, frameon=False,
                markerscale=0.6)
    figure.savefig(FOLDER / "5_brent_price_2025.png", dpi=120, facecolor=BACKGROUND)


if __name__ == "__main__":
    draw_activity("1_activity_test_B", "How busy were Yanbu's berths?",
                  "12 berths of all cargo types", "#3987e5", "#1d3f6b", 0.09)
    draw_activity("2_activity_test_C", "How busy were the crude oil berths?",
                  "7 crude berths at Yanbu and Al Muajjiz", "#9085e9", "#443d78", 0.40)
    draw_prediction("3_tanker_calls_2025", "Tanker calls at Yanbu: official and predicted",
                    "Tanker calls per month", "Official figure: IMF PortWatch.",
                    "#199e70", "#0c4a35", "#c98500", 140, 20)
    draw_prediction("4_crude_exports_2025", "Saudi crude exports: official and predicted",
                    "Thousand barrels per day",
                    "Official figure: JODI Oil, all of Saudi Arabia. The satellite data covers Yanbu only.",
                    "#d95926", "#66290f", "#3987e5", 8000, 2000)
    draw_brent()