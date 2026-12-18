import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
from analyze import annual, station_trends  # noqa: E402
from clean import clean, is_filled  # noqa: E402


def raw_rows(station="A", years=range(1960, 2011), slope=0.03):
    rows = []
    for y in years:
        for m in range(1, 13):
            rows.append({"Station_Names": station, "Year": y, "Month": m, "LATITUDE": 23.7, "LONGITUDE": 90.4, "ALT": 8,
                         "Max_Temp": round(30 + 3 * np.sin(m / 2) + slope * (y - 1960), 1),
                         "Min_Temp": round(20 + slope * (y - 1960) / 2, 1), "Rainfall": 100.0, "Relative_Humidity": 80.0})
    return pd.DataFrame(rows)


def test_is_filled_spots_long_decimals():
    s = pd.Series([31.2, 25.48333, 0.0, 12.0, 7.83191])
    assert is_filled(s).tolist() == [False, True, False, False, True]


def test_clean_drops_short_stations_and_out_of_range():
    df = pd.concat([raw_rows("Long"), raw_rows("Short", years=range(2009, 2014))], ignore_index=True)
    df.loc[0, "Max_Temp"] = 99.0
    out, report = clean(df)
    assert set(out.station) == {"Long"}
    assert report["stations_dropped_short_record"] == ["Short"]
    assert report["out_of_range"]["Max_Temp"] == 1
    assert out.Max_Temp.isna().sum() == 1


def test_trend_recovers_known_slope():
    out, _ = clean(raw_rows(slope=0.03))
    ann = annual(out)
    t = station_trends(ann, "max_temp")
    assert abs(t.slope_per_decade.iloc[0] - 0.3) < 0.02
    assert t.significant.iloc[0]


def test_rain_totals_need_a_full_year():
    df = raw_rows()
    df = df[~((df.Year == 1990) & (df.Month == 7))]
    out, _ = clean(df)
    ann = annual(out).set_index("year")
    assert np.isnan(ann.loc[1990, "rain"])
    assert ann.loc[1991, "rain"] == 1200
