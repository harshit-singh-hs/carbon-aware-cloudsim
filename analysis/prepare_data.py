"""
Step 1 of the pipeline: turn the raw grid datasets into clean hourly series.

Input  (data/raw/, from the "Let's Wait Awhile" repository, Wiesner et al. 2021):
    <region>_ci.csv          carbon intensity of the grid, gCO2/kWh, 5-30 min resolution
    <region>_production.csv  electricity production per source in MW (we only use the Solar column)

Output (data/processed/):
    <region>_hourly.csv      time, ci (gCO2/kWh), solar_cf (0..1)
    region_summary.csv       statistics used in the report's "data" table

solar_cf is the solar "capacity factor": the region's solar output in that hour divided
by its maximum output over the year. We multiply it by the size of the data center's own
solar panels to get on-site solar power in each hour.
"""
from pathlib import Path
import urllib.request
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW, OUT = ROOT / "data" / "raw", ROOT / "data" / "processed"
RAW.mkdir(parents=True, exist_ok=True)
OUT.mkdir(parents=True, exist_ok=True)
SOURCE = "https://raw.githubusercontent.com/dos-group/lets-wait-awhile/master/data/"

REGIONS = {  # file prefix -> short code used everywhere else
    "ger": "DE",
    "gb": "GB",
    "fr": "FR",
    "cal": "CA",
}
START, END = "2020-01-01", "2021-01-08 23:00"  # 2020 plus a week of spill-over for late deadlines


def download(prefix: str) -> None:
    """Fetch the raw files from the Let's Wait Awhile repository if they are not here yet."""
    for kind in ("ci", "production"):
        f = RAW / f"{prefix}_{kind}.csv"
        if not f.exists():
            print("downloading", f.name)
            urllib.request.urlretrieve(SOURCE + f.name, f)


def load_region(prefix: str) -> pd.DataFrame:
    download(prefix)
    ci = pd.read_csv(RAW / f"{prefix}_ci.csv", parse_dates=["Time"], index_col="Time")["Carbon Intensity"]
    prod = pd.read_csv(RAW / f"{prefix}_production.csv", index_col=0, parse_dates=True)
    solar = prod["Solar"].clip(lower=0)

    hourly = pd.DataFrame({
        "ci": ci.resample("1h").mean(),
        "solar_mw": solar.resample("1h").mean(),
    }).loc[START:END]
    # Fill the few missing hours by linear interpolation (gaps are short in these datasets).
    hourly = hourly.interpolate(limit_direction="both")
    hourly["solar_cf"] = (hourly["solar_mw"] / hourly["solar_mw"].quantile(0.999)).clip(0, 1)
    return hourly


def main() -> None:
    rows = []
    for prefix, code in REGIONS.items():
        h = load_region(prefix)
        h.index.name = "time"
        h[["ci", "solar_cf"]].round(4).to_csv(OUT / f"{code}_hourly.csv")

        year = h.loc["2020"]
        daily = year["ci"].groupby(year.index.date)
        rows.append({
            "region": code,
            "hours": len(year),
            "mean_ci": year["ci"].mean(),
            "min_ci": year["ci"].min(),
            "max_ci": year["ci"].max(),
            # average within-day swing: how much a job can gain by moving inside one day
            "mean_daily_range": (daily.max() - daily.min()).mean(),
            "mean_daily_rel_range_pct": ((daily.max() - daily.min()) / daily.mean()).mean() * 100,
            "solar_cf_mean": year["solar_cf"].mean(),
        })
        print(f"{code}: {len(h)} hourly rows, mean CI {year['ci'].mean():.0f} g/kWh")

    pd.DataFrame(rows).round(2).to_csv(OUT / "region_summary.csv", index=False)
    print(pd.DataFrame(rows).round(1).to_string(index=False))


if __name__ == "__main__":
    main()
