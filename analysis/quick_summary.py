"""Prints a compact table of one results CSV (mean over seeds). Usage: python quick_summary.py results/smoke.csv"""
import sys
import pandas as pd

df = pd.read_csv(sys.argv[1])
keys = [k for k in ["region", "algorithm", "slack_h", "forecast_error", "load", "pv_ratio"] if df[k].nunique() > 1 or k in ("region", "algorithm")]
cols = ["carbon_kg", "energy_kwh", "solar_used_kwh", "avg_delay_deferrable_h", "deadline_miss_pct", "urgent_miss_pct"]
g = df.groupby(keys, sort=False)[cols].mean()
base = df[df.algorithm == "ENERGY_AWARE"].groupby([k for k in keys if k != "algorithm"])["carbon_kg"].mean()
g["vs_EA_%"] = [100 * (row.carbon_kg / base.loc[idx[:1] + idx[2:]] - 1) if len(keys) > 2 else 100 * (row.carbon_kg / base.loc[idx[0]] - 1)
                for idx, row in g.iterrows()]
pd.set_option("display.width", 200)
print(g.round(2).to_string())
