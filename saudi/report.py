"""Write the one-page HTML report from the saved results. python -m saudi.report"""
import base64
import json
from pathlib import Path

from saudi.final_test import CHART, RESULTS

REPORT = Path("reports/report.html")

STYLE = """
body { font: 16px/1.5 sans-serif; max-width: 900px; margin: 2em auto; padding: 0 1em; color: #222; }
table { border-collapse: collapse; margin: 1em 0; }
th, td { border: 1px solid #ccc; padding: 6px 10px; text-align: left; }
.pass { color: #17692f; font-weight: bold; }
.fail { color: #a61b1b; font-weight: bold; }
img { width: 100%; }
"""


def verdict(result):
    return '<span class="pass">PASS</span>' if result["passed"] else '<span class="fail">FAIL</span>'


def percent(score):
    low, high = score["interval"]
    return (f"{score['share']:.0%} ({score['successes']} of {score['total']}, "
            f"95% interval {low:.0%} to {high:.0%})")


def correlation(result):
    low, high = result["interval"]
    return f"{result['correlation']:.2f} ({low:.2f} to {high:.2f})"


def error_line(name, result, unit):
    low, high = result["difference_interval"]
    return (f"<tr><td>{name}</td><td>{result['model_error']:.1f}</td>"
            f"<td>{result['baseline_error']:.1f}</td><td>{low:.1f} to {high:.1f}</td>"
            f"<td>{unit}</td><td>{result['months']}</td><td>{verdict(result)}</td></tr>")


def confusion_table(counts):
    lines = ["<tr><th>Label by hand</th><th>Occupied</th><th>Empty</th><th>Unknown</th></tr>"]
    for label in ["occupied", "empty"]:
        cells = "".join(f"<td>{counts[f'{label} / {answer}']}</td>"
                        for answer in ["occupied", "empty", "unknown"])
        lines.append(f"<tr><td>{label.capitalize()}</td>{cells}</tr>")
    return "<table>" + "".join(lines) + "</table>"


def build_page(results):
    a, b, c, d = (results[test] for test in "ABCD")
    extra = results["extra_check_not_in_plan"]
    chart = base64.b64encode(CHART.read_bytes()).decode()
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Saudi crude exports from satellite images</title>
<style>{STYLE}</style>
</head>
<body>
<h1>Can free satellite images show Saudi crude exports?</h1>
<p><b>Short answer: not with this method.</b> The computer finds ships at the Yanbu berths
well, but counting them did not predict Saudi crude exports or the Brent price better than
very simple guesses.</p>

<table>
<tr><th>Test on 2025</th><th>Question</th><th>Result</th></tr>
<tr><td>A</td><td>Does the ship detector work?</td><td>{verdict(a)}</td></tr>
<tr><td>B</td><td>Does berth activity predict tanker calls?</td><td>{verdict(b)}, but weak</td></tr>
<tr><td>C</td><td>Does berth activity predict crude exports?</td><td>{verdict(c)}</td></tr>
<tr><td>D</td><td>Does berth activity help to forecast Brent?</td><td>{verdict(d)}</td></tr>
</table>

<h2>A. Detector</h2>
<p>Tested once on {a['labels']} random berth images from 2025, labelled by hand.
{a['unclear']} were unclear and are left out.</p>
<ul>
<li>Precision: {percent(a['precision'])}</li>
<li>Recall, unknown ships counted as missed: {percent(a['recall_strict'])}</li>
<li>Recall, unknowns left out: {percent(a['recall_without_unknowns'])}</li>
<li>Became unknown: ships {percent(a['ships_unknown'])}; empty berths
{percent(a['empty_unknown'])}</li>
</ul>
{confusion_table(a['confusion'])}
<p>Both scores are above the 80% pass mark. The lower ends of the intervals are not, so the
true values could be below 80%.</p>

<h2>B, C and D. Predictions</h2>
<table>
<tr><th>Test</th><th>Average error</th><th>Baseline error</th>
<th>Difference, 95% interval</th><th>Unit</th><th>Months</th><th>Result</th></tr>
{error_line("B. Tanker calls", b, "calls per month")}
{error_line("C. Crude exports", c, "thousand barrels per day")}
{error_line("D. Brent", d, "dollars")}
</table>
<p>The baseline is "same as last month" for B and C, and "no change" for D. A negative
difference means the model was better. All three intervals include zero, so none of these
differences is certain.</p>
<table>
<tr><th>Correlation (95% interval)</th><th>B</th><th>C</th></tr>
<tr><td>All 36 months</td><td>{correlation(b['correlation_all'])}</td>
<td>{correlation(c['correlation_all'])}</td></tr>
<tr><td>2025 only</td><td>{correlation(b['correlation_test'])}</td>
<td>{correlation(c['correlation_test'])}</td></tr>
<tr><td>36 months, unknowns counted as empty</td><td>{correlation(b['correlation_lowest'])}</td>
<td>{correlation(c['correlation_lowest'])}</td></tr>
<tr><td>36 months, unknowns counted as occupied</td>
<td>{correlation(b['correlation_highest'])}</td>
<td>{correlation(c['correlation_highest'])}</td></tr>
</table>
<img alt="Berth activity over 36 months, and 2025 predictions compared with official figures"
src="data:image/png;base64,{chart}">

<h2>Why</h2>
<ul>
<li><b>B passed, but barely shows anything.</b> An extra check, added after the results were
seen, always predicted the 2023-2024 average. Its error was
{extra['constant_average_error_B']:.1f} calls, almost the same as the model's
{b['model_error']:.1f}. So most of the pass comes from guessing close to the average.</li>
<li><b>C failed.</b> Over 36 months, activity and exports did not rise and fall together.
The model also missed the rise in exports at the end of 2025.</li>
<li><b>D failed.</b> The change in activity did not improve on "no change".</li>
</ul>
<p>Possible reasons, not tested here: JODI covers all Saudi ports, but this project covers
only Yanbu. A berth with a ship says nothing about how much it loaded. Oil can also move
between Yanbu and ports on the other coast.</p>

<h2>Limits</h2>
<ul>
<li>Only 12 test months, and 11 for Brent.</li>
<li>Only one port area.</li>
<li>One image about every five days, so short visits are missed.</li>
<li>In 2025, {b['unknown_readings_2025']} of
{b['known_readings_2025'] + b['unknown_readings_2025']} readings in B and
{c['unknown_readings_2025']} of {c['known_readings_2025'] + c['unknown_readings_2025']} in C
were unknown.</li>
<li>One person made the labels, and the images cannot show what a ship loads.</li>
<li>The first draft of the berth zones also used 2025 images. No zone was moved after that.</li>
<li>All 36 JODI values have assessment code 3, which
<a href="https://www.jodidata.org/_resources/files/downloads/oil-data/jodi-oil-wdb-item-names-ver2017.pdf">
JODI's guide</a> defines as "data not assessed".</li>
</ul>
<p>The pass marks were written in <code>docs/test_plan.md</code> before the detector ran on
2025. Neither they nor the detector changed afterwards. Contains modified Copernicus
Sentinel data 2023-2025.</p>
</body>
</html>
"""


def main():
    results = json.loads(RESULTS.read_text())
    REPORT.write_text(build_page(results))
    print(REPORT)


if __name__ == "__main__":
    main()
