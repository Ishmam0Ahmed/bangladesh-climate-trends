# Bangladesh Climate Trends, 1948–2013

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-150458?logo=pandas&logoColor=white)
![statsmodels](https://img.shields.io/badge/statsmodels-panel%20regression-4c72b0)
![License](https://img.shields.io/badge/License-MIT-yellow)

How fast is Bangladesh warming, which months are changing most, and is the monsoon shifting? An end-to-end analysis of **20,496 monthly records from 32 Bangladesh Meteorological Department (BMD) weather stations**: validating and cleaning messy real data, robust trend tests at every station, a panel regression for the national rate, and an interactive report.

### ▶️ [Read the interactive report](https://ishmam0ahmed.github.io/bangladesh-climate-trends/)

Warming stripes, a station map you can click, each station's full record, and the seasonal and monsoon results.

## Key findings (1961–2013)

| Finding | Result |
|---|---|
| **Monthly highs are rising** | **+0.23 °C per decade** (95% CI 0.17 to 0.28, p < 0.001), about **1.2 °C** over the period |
| Stations warming | 22 of 23 long-record stations; 16 significant, none significantly cooling |
| **Days warmed faster than nights** | Monthly lows rose +0.11 °C per decade (CI 0.07 to 0.15), half the rate of the highs; Rangamati, Sandwip and Hatiya cooled |
| **The warming is in the wet season** | Highs rose 0.27–0.37 °C per decade from May to October, 0.04–0.09 from January to March |
| Yearly rainfall | +33 mm per decade (CI -6 to 72, p = 0.1): no detectable trend |
| Monsoon share of the year's rain | About 74% in the 1960s, about 70% since; a drift that isn't significant (p = 0.11) |
| Robustness | Excluding every filled-in value: +0.228 °C per decade for highs, +0.108 for lows (vs +0.226 and +0.107) |

### Warming per decade by calendar month (°C)

| | Jan | Feb | Mar | Apr | May | Jun | Jul | Aug | Sep | Oct | Nov | Dec |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Monthly highs | +0.08 | +0.04 | +0.09 | +0.16 | +0.27 | +0.32 | +0.29 | +0.37 | +0.29 | +0.36 | +0.24 | +0.21 |
| Monthly lows | -0.03 | +0.18 | +0.19 | +0.12 | +0.09 | +0.15 | +0.13 | +0.12 | +0.07 | +0.07 | +0.04 | +0.15 |

### By decade (averages across stations)

| Decade | Monsoon rain (Jun–Sep) | Monsoon share | Months reaching 40 °C | Winter months under 10 °C |
|---|---:|---:|---:|---:|
| 1960s | 1,654 mm | 74.5% | 0.8% | 6.6% |
| 1970s | 1,667 mm | 72.7% | 0.9% | 3.4% |
| 1980s | 1,747 mm | 70.6% | 1.7% | 1.8% |
| 1990s | 1,738 mm | 69.8% | 1.2% | 2.1% |
| 2000s | 1,785 mm | 70.8% | 1.3% | 2.2% |
| 2010s | 1,671 mm | 70.1% | 1.3% | 4.4% |

The 2010s cover only 2010–2013.

## The data, and what cleaning it involved

Source: monthly records for 33 BMD stations, 1948–2013, published with Gauhar et al. (2021) at [n-gauhar/Flood-prediction](https://github.com/n-gauhar/Flood-prediction) (derived from the Kaggle dataset *65 years of weather data, Bangladesh*). The pipeline reads it straight from that repository at a pinned commit, so no copy of the raw data lives here.

Checking the data before trusting it turned up four things:

1. **Rainfall is in millimetres, not centimetres** as the source README says. July averages about 518 mm and the yearly total about 2,400 mm, which only fits millimetres.
2. **"Max Temp" and "Min Temp" are each month's most extreme readings**, not averages of daily highs and lows: Dhaka's April maximum is 37–40 °C. Results are described that way throughout.
3. **Some values were filled in.** Real readings have one decimal place; 0.8% of highs, 0.8% of lows and 0.71% of rainfall values carry long decimals (e.g. 25.48333). They are flagged, and every headline result is re-run without them. Sunshine hours are about a third filled, so they are left out.
4. One station (Chittagong City-Ambagan) has only five years and is dropped. No duplicates or out-of-range readings were found.

The full cleaning report is in [`data/quality_report.json`](data/quality_report.json).

## Methods

- **Station trends:** each station's yearly series (at least 45 years in 1961–2013, at least 10 months per year; rainfall only for complete years) gets a **Theil–Sen slope** and a **Mann–Kendall test**. Both are rank-based, so one unusual year can't drive the result.
- **National rate:** an OLS **panel regression** of every monthly reading on year, with a separate intercept for each station × calendar month (so Dhaka in April is only compared with Dhaka in April), and **standard errors clustered by year** to allow for country-wide weather in a given year.
- **National series (the stripes):** each station's anomaly from its own 1971–2000 average, averaged across stations each year, so stations that open later don't bias the curve.
- **Seasonal rates:** the same regression for each calendar month, with station fixed effects.

## Limitations

- "Highs" and "lows" are monthly extremes, which can move differently from daily averages.
- The records end in 2013.
- Changes around a station (a growing city, a moved instrument) aren't separated from regional warming.
- These are measured past trends, not forecasts.

## Run it yourself

```bash
pip install -r requirements.txt
python pipeline/clean.py        # downloads the raw CSV, writes data/clean.csv and data/quality_report.json
python pipeline/analyze.py      # writes results/summary.json and prints the key numbers
python pipeline/export_site.py  # writes site/data.json for the report
pytest -q tests                 # checks the cleaning rules and the trend code on synthetic data
```

Open `index.html` through any local web server (for example `python -m http.server`) to view the report. The tests and the full analysis also run in GitHub Actions on every push.

## Project structure

```
bangladesh-climate-trends/
├── pipeline/
│   ├── clean.py          # load, validate, flag filled values, drop short records
│   ├── analyze.py        # Theil–Sen + Mann–Kendall per station, panel regressions, decade table
│   └── export_site.py    # compact data for the report
├── tests/test_pipeline.py
├── data/quality_report.json
├── site/                 # report: app.js, style.css, data.json
├── index.html            # the interactive report (GitHub Pages)
└── .github/workflows/ci.yml
```

## Credits

Station data: Bangladesh Meteorological Department, as compiled by Gauhar, Das and Moury, *Prediction of Flood in Bangladesh using k-Nearest Neighbors Algorithm*, ICREST 2021. Map outline: Natural Earth.

## Author

**Ishmam Ahmed**, B.Sc. in Computer Science and Engineering (Data Science major), East West University, Dhaka.

## License

Code released under the [MIT License](LICENSE). The station data belongs to its original publishers.
