"""Download the PortWatch, JODI and Brent tables."""
import io
import json
import urllib.parse
import urllib.request

import pandas as pd

from saudi.dates import END, START

PORTWATCH = ("https://services9.arcgis.com/weJ1QsnbMYJlCHdG/arcgis/rest/services/"
             "Daily_Ports_Data/FeatureServer/0/query")
JODI = ("https://www.jodidata.org/_resources/files/downloads/oil-data/"
        "annual-csv/primary/{year}.csv")
FRED = "https://fred.stlouisfed.org/graph/fredgraph.csv"


def fetch(url):
    with urllib.request.urlopen(url, timeout=120) as response:
        return response.read()


def fetch_csv(url, **options):
    return pd.read_csv(io.BytesIO(fetch(url)), **options)


def add_parameters(url, parameters):
    return url + "?" + urllib.parse.urlencode(parameters)


def monthly_total(statistic, field, new_name):
    """Describe one total in the format the PortWatch server expects."""
    return {"statisticType": statistic,
            "onStatisticField": field,
            "outStatisticFieldName": new_name}


def get_tanker_calls(port_id):
    """Get monthly tanker calls at one port."""
    # The server adds up the days, so we never store daily ship movements.
    totals = [
        monthly_total("sum", "portcalls_tanker", "tanker_calls"),
        monthly_total("sum", "export_tanker", "tanker_export_tonnes"),
        monthly_total("count", "ObjectId", "days"),
    ]
    url = add_parameters(PORTWATCH, {
        "where": f"portid='{port_id}' AND year>={START.year} AND year<={END.year}",
        "groupByFieldsForStatistics": "year,month",
        "outStatistics": json.dumps(totals),
        "f": "json",
    })
    answer = json.loads(fetch(url))
    # This server reports errors inside a reply that otherwise looks successful.
    if "error" in answer:
        raise RuntimeError(answer["error"])

    months = [feature["attributes"] for feature in answer["features"]]
    table = pd.DataFrame(months)
    year = table["year"].astype(str)
    month_number = table["month"].astype(str).str.zfill(2)
    table["month"] = year + "-" + month_number
    table = table[["month", "tanker_calls", "tanker_export_tonnes", "days"]]
    return table.sort_values("month", ignore_index=True)


def get_crude_exports(year):
    """Get Saudi crude exports for one year, in thousand barrels per day."""
    table = fetch_csv(JODI.format(year=year))
    is_saudi = table["REF_AREA"] == "SA"
    is_crude = table["ENERGY_PRODUCT"] == "CRUDEOIL"
    is_export = table["FLOW_BREAKDOWN"] == "TOTEXPSB"
    is_daily_rate = table["UNIT_MEASURE"] == "KBD"
    exports = table[is_saudi & is_crude & is_export & is_daily_rate]

    exports = exports.rename(columns={
        "TIME_PERIOD": "month",
        "OBS_VALUE": "exports_kbd",
        "ASSESSMENT_CODE": "assessment_code",
    })
    # JODI writes text for a missing value. "coerce" leaves it empty.
    exports["exports_kbd"] = pd.to_numeric(exports["exports_kbd"], errors="coerce")
    exports = exports[["month", "exports_kbd", "assessment_code"]]
    return exports.sort_values("month", ignore_index=True)


def get_brent_prices():
    """Get the daily Brent price in dollars, leaving days without a price empty."""
    url = add_parameters(FRED, {"id": "DCOILBRENTEU", "cosd": START, "coed": END})
    prices = fetch_csv(url, na_values=".")
    prices.columns = ["date", "brent_usd"]
    return prices
