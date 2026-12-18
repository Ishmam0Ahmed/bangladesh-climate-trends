"""Trend analysis of Bangladesh station climate, 1961-2013.

Questions:
1. How fast are temperatures rising, nationally and at each station?
2. Are nights (monthly lows) warming faster than days (monthly highs)?
3. Which months are warming most?
4. Is monsoon rainfall changing in amount, share or reliability?
5. Do the answers survive dropping the values that were filled in?

Methods:
* Station trends: Theil-Sen slope with a Mann-Kendall test on each station's annual series.
  Both are rank-based, so a single odd year can't drive the result.
* National rate: a panel regression of every monthly reading on year, with a separate
  intercept for each station-and-month pair (so it compares Dhaka-in-April only with
  Dhaka-in-April), and standard errors clustered by year to allow for country-wide
  weather in a given year.
* National series: each station's anomaly from its own 1971-2000 average, averaged across
  stations each year, so stations that start later don't bias the curve.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pymannkendall as mk
import statsmodels.formula.api as smf

START, END = 1961, 2013
BASE = (1971, 2000)
MIN_YEARS_FOR_TREND = 45
MIN_MONTHS = 10
MONSOON = [6, 7, 8, 9]


def annual(df: pd.DataFrame) -> pd.DataFrame:
    """One row per station-year; rainfall totals only for complete years."""
    g = df.groupby(["station", "year"])
    out = g.agg(
        months=("month", "nunique"),
        max_temp=("Max_Temp", "mean"),
        min_temp=("Min_Temp", "mean"),
        rain_months=("Rainfall", "count"),
        rain=("Rainfall", "sum"),
        humidity=("Relative_Humidity", "mean"),
    ).reset_index()
    monsoon = df[df.month.isin(MONSOON)].groupby(["station", "year"]).Rainfall.sum().rename("monsoon_rain")
    out = out.merge(monsoon, on=["station", "year"], how="left")
    full = out.rain_months == 12
    out.loc[~full, ["rain", "monsoon_rain"]] = np.nan
    out["monsoon_share"] = out.monsoon_rain / out.rain
    out.loc[out.months < MIN_MONTHS, ["max_temp", "min_temp", "humidity"]] = np.nan
    return out


def station_trends(ann: pd.DataFrame, var: str) -> pd.DataFrame:
    rows = []
    period = ann[ann.year.between(START, END)]
    for st, g in period.groupby("station"):
        s = g.set_index("year")[var].dropna()
        if len(s) < MIN_YEARS_FOR_TREND:
            continue
        r = mk.original_test(s.values)
        # Theil-Sen slope computed on the actual years, so gaps in the record are respected
        yrs = s.index.values
        pair = [(s.values[j] - s.values[i]) / (yrs[j] - yrs[i]) for i in range(len(s)) for j in range(i + 1, len(s))]
        slope = float(np.median(pair))
        rows.append({"station": st, "n_years": int(len(s)), "slope_per_decade": slope * 10,
                     "p_value": float(r.p), "significant": bool(r.p < 0.05)})
    return pd.DataFrame(rows)


def national_anomaly(ann: pd.DataFrame, var: str) -> pd.DataFrame:
    base = ann[ann.year.between(*BASE)].groupby("station")[var].agg(["mean", "count"])
    base = base[base["count"] >= 20]["mean"]
    a = ann[ann.station.isin(base.index)].copy()
    a["anom"] = a[var] - a.station.map(base)
    s = a.groupby("year").agg(anom=("anom", "mean"), stations=("anom", "count")).reset_index()
    return s[s.stations >= 8]


def panel_rate(df: pd.DataFrame, var: str, drop_filled: bool = False) -> dict:
    d = df[df.year.between(START, END)].dropna(subset=[var]).copy()
    if drop_filled:
        d = d[~d[f"{var}_filled"]]
    d["yr"] = d.year - 1990
    d["cell"] = d.station + "|" + d.month.astype(str)
    m = smf.ols(f"{var} ~ yr + C(cell)", data=d).fit(cov_type="cluster", cov_kwds={"groups": d.year})
    b, se = m.params["yr"], m.bse["yr"]
    return {"per_decade": float(b * 10), "ci95": [float((b - 1.96 * se) * 10), float((b + 1.96 * se) * 10)],
            "p_value": float(m.pvalues["yr"]), "n": int(m.nobs)}


def monthly_rates(df: pd.DataFrame, var: str) -> list[dict]:
    out = []
    for mth in range(1, 13):
        d = df[(df.month == mth) & df.year.between(START, END)].dropna(subset=[var]).copy()
        d["yr"] = d.year - 1990
        m = smf.ols(f"{var} ~ yr + C(station)", data=d).fit(cov_type="cluster", cov_kwds={"groups": d.year})
        b, se = m.params["yr"], m.bse["yr"]
        out.append({"month": mth, "per_decade": float(b * 10), "ci95": [float((b - 1.96 * se) * 10), float((b + 1.96 * se) * 10)]})
    return out


def rain_annual_rate(ann: pd.DataFrame, var: str) -> dict:
    d = ann[ann.year.between(START, END)].dropna(subset=[var]).copy()
    d["yr"] = d.year - 1990
    m = smf.ols(f"{var} ~ yr + C(station)", data=d).fit(cov_type="cluster", cov_kwds={"groups": d.year})
    b, se = m.params["yr"], m.bse["yr"]
    return {"per_decade": float(b * 10), "ci95": [float((b - 1.96 * se) * 10), float((b + 1.96 * se) * 10)],
            "p_value": float(m.pvalues["yr"]), "n": int(m.nobs)}


def decade_table(df: pd.DataFrame, ann: pd.DataFrame) -> list[dict]:
    d = df[df.year.between(START, END)].copy()
    d["decade"] = (d.year // 10) * 10
    a = ann[ann.year.between(START, END)].copy()
    a["decade"] = (a.year // 10) * 10
    rows = []
    for dec, g in d.groupby("decade"):
        ga = a[a.decade == dec]
        rows.append({
            "decade": int(dec),
            "pct_months_over_40c": round(100 * (g.Max_Temp >= 40).mean(), 2),
            "pct_months_low_under_10c": round(100 * (g[g.month.isin([12, 1, 2])].Min_Temp < 10).mean(), 1),
            "monsoon_rain_mm": round(float(ga.monsoon_rain.mean()), 0),
            "monsoon_share_pct": round(100 * float(ga.monsoon_share.mean()), 1),
        })
    return rows


def main(clean_csv: Path = Path("data/clean.csv"), out: Path = Path("results")) -> dict:
    df = pd.read_csv(clean_csv)
    for v in ["Max_Temp", "Min_Temp", "Rainfall", "Relative_Humidity"]:
        df[f"{v}_filled"] = df[f"{v}_filled"].astype(bool)
    ann = annual(df)
    stations = df.groupby("station")[["lat", "lon"]].first()

    res: dict = {"period": [START, END], "baseline": list(BASE)}
    res["rates"] = {
        "max_temp": panel_rate(df, "Max_Temp"),
        "min_temp": panel_rate(df, "Min_Temp"),
        "max_temp_no_filled": panel_rate(df, "Max_Temp", drop_filled=True),
        "min_temp_no_filled": panel_rate(df, "Min_Temp", drop_filled=True),
        "annual_rain_mm": rain_annual_rate(ann, "rain"),
        "monsoon_rain_mm": rain_annual_rate(ann, "monsoon_rain"),
        "monsoon_share": rain_annual_rate(ann, "monsoon_share"),
    }
    res["monthly_min_temp"] = monthly_rates(df, "Min_Temp")
    res["monthly_max_temp"] = monthly_rates(df, "Max_Temp")

    tr = {}
    for var in ["max_temp", "min_temp", "rain"]:
        t = station_trends(ann, var).merge(stations, left_on="station", right_index=True)
        tr[var] = t.round(4).to_dict(orient="records")
    res["station_trends"] = tr
    res["station_summary"] = {
        var: {"stations": len(v), "warming_or_wetter": sum(r["slope_per_decade"] > 0 for r in v),
              "significant_up": sum(r["significant"] and r["slope_per_decade"] > 0 for r in v),
              "significant_down": sum(r["significant"] and r["slope_per_decade"] < 0 for r in v)}
        for var, v in tr.items()
    }

    nat = {}
    for var in ["max_temp", "min_temp", "rain", "monsoon_share"]:
        s = national_anomaly(ann, var)
        nat[var] = [{"year": int(r.year), "anom": round(float(r.anom), 4), "stations": int(r.stations)} for r in s.itertuples()]
    res["national_anomaly"] = nat
    res["decades"] = decade_table(df, ann)

    out.mkdir(parents=True, exist_ok=True)
    (out / "summary.json").write_text(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    r = main()
    for k, v in r["rates"].items():
        print(f"{k:22s} {v['per_decade']:+.3f}/decade  CI {v['ci95'][0]:+.3f}..{v['ci95'][1]:+.3f}  p={v['p_value']:.2g}")
    print(json.dumps(r["station_summary"], indent=1))
    for row in r["decades"]:
        print(row)
    print("min by month", [round(m["per_decade"], 2) for m in r["monthly_min_temp"]])
    print("max by month", [round(m["per_decade"], 2) for m in r["monthly_max_temp"]])
