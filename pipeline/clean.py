"""Load and clean the Bangladesh weather-station records (1948-2013).

Source: monthly records from 33 Bangladesh Meteorological Department (BMD) stations,
as published with Gauhar et al. (2021) at github.com/n-gauhar/Flood-prediction
(derived from the Kaggle dataset "65 years of weather data, Bangladesh").

What the checks found, and what this script does about it:

* Rainfall is in millimetres. The source README says centimetres, but July averages
  about 518 mm and the annual total about 2,400 mm, which only fits millimetres.
* Max_Temp and Min_Temp are each month's highest and lowest readings (Dhaka's April
  maximum is 37-40 C), not averages of daily highs and lows.
* Some values were filled in by whoever prepared the data. Real readings have one
  decimal place; filled ones carry long decimals (e.g. 25.48333). Those are flagged
  so every result can be checked with and without them.
* Bright_Sunshine is about 35% filled, so it is left out of the analysis.
* Chittagong (City-Ambagan) has only 5 years and is dropped.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

SOURCE_URL = (
    "https://raw.githubusercontent.com/n-gauhar/Flood-prediction/"
    "99753ba6eab68373975c81790765e0796594e424/FloodPrediction.csv"
)
VARIABLES = ["Max_Temp", "Min_Temp", "Rainfall", "Relative_Humidity"]
VALID_RANGE = {
    "Max_Temp": (15, 46),
    "Min_Temp": (0, 32),
    "Rainfall": (0, 2500),
    "Relative_Humidity": (20, 100),
}
MIN_YEARS = 10  # stations with fewer years are dropped


def load(path_or_url: str | Path = SOURCE_URL) -> pd.DataFrame:
    return pd.read_csv(path_or_url)


def is_filled(values: pd.Series) -> pd.Series:
    """True where a value has more than one decimal place, the mark of a filled-in value."""
    scaled = values.to_numpy(dtype=float) * 10
    return pd.Series(np.abs(scaled - np.round(scaled)) > 1e-6, index=values.index)


def clean(raw: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    df = raw.rename(columns={"Station_Names": "station", "Year": "year", "Month": "month",
                             "LATITUDE": "lat", "LONGITUDE": "lon", "ALT": "alt"})
    keep = ["station", "year", "month", "lat", "lon", "alt", *VARIABLES]
    df = df[keep].copy()
    report: dict = {"rows_in": int(len(df)), "stations_in": int(df.station.nunique())}

    dupes = int(df.duplicated(["station", "year", "month"]).sum())
    df = df.drop_duplicates(["station", "year", "month"])
    report["duplicates_removed"] = dupes

    report["filled_values"] = {}
    report["out_of_range"] = {}
    for v in VARIABLES:
        flag = is_filled(df[v])
        df[f"{v}_filled"] = flag
        report["filled_values"][v] = {"count": int(flag.sum()), "pct": round(100 * flag.mean(), 2)}
        lo, hi = VALID_RANGE[v]
        bad = ~df[v].between(lo, hi)
        report["out_of_range"][v] = int(bad.sum())
        df.loc[bad, v] = np.nan

    years = df.groupby("station").year.nunique()
    short = sorted(years[years < MIN_YEARS].index)
    df = df[~df.station.isin(short)]
    report["stations_dropped_short_record"] = short

    df = df.sort_values(["station", "year", "month"]).reset_index(drop=True)
    report["rows_out"] = int(len(df))
    report["stations_out"] = int(df.station.nunique())
    report["years"] = [int(df.year.min()), int(df.year.max())]
    return df, report


def main(src: str | Path = SOURCE_URL, out_dir: Path = Path("data")) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    df, report = clean(load(src))
    df.to_csv(out_dir / "clean.csv", index=False)
    (out_dir / "quality_report.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    import sys
    main(sys.argv[1] if len(sys.argv) > 1 else SOURCE_URL)
