"""Download the three tables. Each function returns a pandas DataFrame."""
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


def fetch(url, params=None):
    if params:
        url += "?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(url, timeout=120) as response:
        return response.read()


def portwatch(port_id):
    """Monthly tanker calls. The server adds up the days, so no daily data is stored."""
    totals = [
        {"statisticType": "sum", "onStatisticField": "portcalls_tanker",
         "outStatisticFieldName": "tanker_calls"},
        {"statisticType": "sum", "onStatisticField": "export_tanker",
         "outStatisticFieldName": "tanker_export_tonnes"},
        {"statisticType": "count", "onStatisticField": "ObjectId",
         "outStatisticFieldName": "days"},
    ]
    answer = json.loads(fetch(PORTWATCH, {
        "where": f"portid='{port_id}' AND year>={START.year} AND year<={END.year}",
        "groupByFieldsForStatistics": "year,month",
        "outStatistics": json.dumps(totals),
        "f": "json",
    }))
    if "error" in answer:
        raise RuntimeError(answer["error"])
    table = pd.DataFrame([row["attributes"] for row in answer["features"]])
    table["month"] = (table["year"].astype(str) + "-"
                      + table["month"].astype(str).str.zfill(2))
    columns = ["month", "tanker_calls", "tanker_export_tonnes", "days"]
    return table[columns].sort_values("month", ignore_index=True)


def jodi_year(year):
    """Saudi crude exports for one year, in thousand barrels per day."""
    table = pd.read_csv(io.BytesIO(fetch(JODI.format(year=year))))
    keep = ((table["REF_AREA"] == "SA") & (table["ENERGY_PRODUCT"] == "CRUDEOIL")
            & (table["FLOW_BREAKDOWN"] == "TOTEXPSB") & (table["UNIT_MEASURE"] == "KBD"))
    table = table[keep].rename(columns={
        "TIME_PERIOD": "month", "OBS_VALUE": "exports_kbd",
        "ASSESSMENT_CODE": "assessment_code"})
    table["exports_kbd"] = pd.to_numeric(table["exports_kbd"], errors="coerce")
    columns = ["month", "exports_kbd", "assessment_code"]
    return table[columns].sort_values("month", ignore_index=True)


def brent():
    """Daily Brent price in dollars. Days without a price stay empty."""
    data = fetch(FRED, {"id": "DCOILBRENTEU", "cosd": START, "coed": END})
    table = pd.read_csv(io.BytesIO(data), na_values=".")
    table.columns = ["date", "brent_usd"]
    return table
