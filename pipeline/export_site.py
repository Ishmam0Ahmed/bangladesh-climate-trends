"""Write the compact site/data.json used by the live report (index.html)."""

import json
from pathlib import Path

from clean import SOURCE_URL


def bangladesh_outline() -> list:
    """Simplified national outline from Natural Earth (via geopandas' bundled copy)."""
    import geopandas as gpd  # geopandas < 1.0 ships naturalearth_lowres

    world = gpd.read_file(gpd.datasets.get_path("naturalearth_lowres"))
    shape = world[world.name == "Bangladesh"].geometry.iloc[0].simplify(0.02)
    polys = [shape] if shape.geom_type == "Polygon" else list(shape.geoms)
    return [[[round(x, 2), round(y, 2)] for x, y in p.exterior.coords] for p in polys]


def main(results: Path = Path("results/summary.json"), quality: Path = Path("data/quality_report.json"),
         out: Path = Path("site/data.json")) -> None:
    r = json.loads(results.read_text())
    q = json.loads(quality.read_text())
    ci = lambda pair: [round(c, 3) for c in pair]
    site = {
        "period": r["period"],
        "baseline": r["baseline"],
        "rates": {k: {"d": round(v["per_decade"], 3), "ci": ci(v["ci95"]), "p": float(f"{v['p_value']:.2g}")}
                  for k, v in r["rates"].items()},
        "monthly": {
            "max": [round(m["per_decade"], 3) for m in r["monthly_max_temp"]],
            "min": [round(m["per_decade"], 3) for m in r["monthly_min_temp"]],
            "max_ci": [ci(m["ci95"]) for m in r["monthly_max_temp"]],
            "min_ci": [ci(m["ci95"]) for m in r["monthly_min_temp"]],
        },
        "stations": {v: [{"s": t["station"], "lat": t["lat"], "lon": t["lon"], "d": round(t["slope_per_decade"], 3),
                          "p": round(t["p_value"], 4), "n": t["n_years"]} for t in r["station_trends"][v]]
                     for v in ["max_temp", "min_temp", "rain"]},
        "summary": r["station_summary"],
        "national": {v: [[a["year"], round(a["anom"], 3)] for a in r["national_anomaly"][v]]
                     for v in ["max_temp", "min_temp", "rain", "monsoon_share"]},
        "decades": r["decades"],
        "quality": q,
        "outline": bangladesh_outline(),
        "source": SOURCE_URL,
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(site, separators=(",", ":")))
    print(f"wrote {out} ({out.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
