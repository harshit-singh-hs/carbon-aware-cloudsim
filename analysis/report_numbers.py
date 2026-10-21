"""
Step 4 of the pipeline: compute every number quoted in the report text and on the slides from the
result files, so nothing is typed by hand.

    python analysis/report_numbers.py

Writes results/numbers.json (read by slides/build_slides.js), report/numbers.tex (the report uses
\\N{key}) and report/table_regions.tex (Table II).
"""
from pathlib import Path
import json
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RES, DATA = ROOT / "results", ROOT / "data" / "processed"
REGIONS = ["DE", "GB", "FR", "CA"]
SHORT = {"ENERGY_AWARE": "EA", "GRID_GREEDY": "GREEDY", "RECAS": "RECAS", "FIFO": "FIFO"}


def f1(x):
    return f"{x:.1f}"


def paired(df, keys, base):
    b = df[df.algorithm == base][keys + ["seed", "carbon_kg"]].rename(columns={"carbon_kg": "base_kg"})
    m = df.merge(b, on=keys + ["seed"])
    m["red"] = 100 * (1 - m.carbon_kg / m.base_kg)
    return m


def main():
    n = {}
    e = {f: pd.read_csv(RES / f"{f}.csv") for f in ["e1_main", "e2_slack", "e3_forecast", "e4_load", "e5_pv"]}
    n["runs_total"] = f"{sum(len(d) for d in e.values()):,}"
    d = e["e1_main"]
    n["jobs_per_week"] = f"{round(d.jobs.mean(), -2):,.0f}"
    n["load_realized"] = f"{100 * d.offered_load.mean():.0f}"

    by = d.groupby("algorithm")
    n["energy_fifo"] = f"{by.energy_kwh.mean()['FIFO']:.0f}"
    n["energy_ea"] = f"{by.energy_kwh.mean()['ENERGY_AWARE']:.0f}"
    n["energy_ea_red"] = f"{100 * (1 - by.energy_kwh.mean()['ENERGY_AWARE'] / by.energy_kwh.mean()['FIFO']):.0f}"
    for a in SHORT:
        n[f"miss_{SHORT[a]}"] = f"{by.deadline_miss_pct.mean()[a]:.1f}"
        n[f"urgmiss_{SHORT[a]}"] = f"{by.urgent_miss_pct.mean()[a]:.1f}"
        n[f"hostson_{SHORT[a]}"] = f"{by.avg_host_on.mean()[a]:.2f}"
        n[f"delay_{SHORT[a]}"] = f"{by.avg_delay_deferrable_h.mean()[a]:.1f}"
    mm = by.deadline_miss_pct.mean()
    um = by.urgent_miss_pct.mean()
    n["ratio_miss_greedy"] = f1(mm["GRID_GREEDY"] / mm["RECAS"])
    n["ratio_urg_greedy"] = f1(um["GRID_GREEDY"] / um["RECAS"])
    n["ratio_miss_ea"] = f1(mm["ENERGY_AWARE"] / mm["RECAS"])
    n["ratio_urg_ea"] = f1(um["ENERGY_AWARE"] / um["RECAS"])

    vs_ea = paired(d, ["region"], "ENERGY_AWARE")
    vs_fifo = paired(d, ["region"], "FIFO")
    vs_greedy = paired(d, ["region"], "GRID_GREEDY")
    red_ea = vs_ea.groupby(["algorithm", "region"]).red.mean()
    red_fifo = vs_fifo.groupby(["algorithm", "region"]).red.mean()
    for r in REGIONS:
        for a in ["GRID_GREEDY", "RECAS"]:
            n[f"{SHORT[a]}_vs_ea_{r}"] = f1(red_ea[(a, r)])
            n[f"{SHORT[a]}_vs_fifo_{r}"] = f1(red_fifo[(a, r)])
    n["ea_vs_fifo_min"], n["ea_vs_fifo_max"] = f1(red_fifo["ENERGY_AWARE"].min()), f1(red_fifo["ENERGY_AWARE"].max())
    n["recas_vs_fifo_min"], n["recas_vs_fifo_max"] = f1(red_fifo["RECAS"].min()), f1(red_fifo["RECAS"].max())
    n["recas_vs_ea_min"], n["recas_vs_ea_max"] = f1(red_ea["RECAS"].min()), f1(red_ea["RECAS"].max())
    diff = -vs_greedy[vs_greedy.algorithm == "RECAS"].groupby("region").red.mean()  # + = RECAS emits more
    n["recas_minus_greedy_max"] = f1(diff.abs().max())
    dl = d.groupby(["algorithm", "region"]).avg_delay_deferrable_h.mean()
    extra = (dl["RECAS"] - dl["GRID_GREEDY"])
    n["extra_delay_min"], n["extra_delay_max"] = f1(extra.min()), f1(extra.max())

    # sensitivity: reduction vs energy-aware, mean over seeds
    for f, key, short, fmt in [("e2_slack", "slack_h", "slack", lambda v: f"{v:g}"),
                               ("e3_forecast", "forecast_error", "sigma", lambda v: f"{round(v * 100):d}"),
                               ("e4_load", "load", "load", lambda v: f"{round(v * 100):d}"),
                               ("e5_pv", "pv_ratio", "pv", lambda v: f"{round(v * 100):d}")]:
        m = paired(e[f], ["region", key], "ENERGY_AWARE")
        for (v, r, a), x in m.groupby([key, "region", "algorithm"]).red.mean().items():
            if a != "ENERGY_AWARE":
                n[f"{short}{fmt(v)}_{r}_{SHORT[a]}"] = f1(x)
        for (v, a), x in e[f].groupby([key, "algorithm"]).deadline_miss_pct.mean().items():
            n[f"miss_{short}{fmt(v)}_{SHORT[a]}"] = f1(x)
        for (v, a), x in e[f].groupby([key, "algorithm"]).urgent_miss_pct.mean().items():
            n[f"urgmiss_{short}{fmt(v)}_{SHORT[a]}"] = f1(x)

    tr = pd.read_csv(DATA / "trace_summary.csv").iloc[0]
    n["trace_tasks"] = f"{tr.trace_tasks / 1e6:.1f}"
    n["trace_jobs"] = f"{tr.trace_jobs / 1e6:.2f}"
    n["trace_kept"] = f"{int(tr.kept_jobs):,}"
    n["trace_median_min"] = f1(tr.median_duration_min)
    n["trace_mean_min"] = f1(tr.mean_duration_min)
    n["trace_median_cores"] = f"{tr.median_cores:.0f}"
    n["trace_capped"] = f"{tr.share_capped_pct:.0f}"
    n["trace_week_jobs"] = f"{tr.week_jobs / 1e6:.2f}"
    n["trace_kept_share"] = f"{100 * tr.kept_jobs / tr.week_jobs:.0f}"
    n["trace_work_kept"] = f"{tr.work_kept_pct:.0f}"
    for k, val in json.loads((RES / "motivation.json").read_text()).items():
        n[f"mot_{k}"] = str(val)
    info = json.loads((RES / "run_info.json").read_text())
    n["run_seconds"] = f"{info['seconds']:.0f}"

    rs = pd.read_csv(DATA / "region_summary.csv").set_index("region")
    for r in REGIONS:
        n[f"ci_mean_{r}"] = f"{rs.mean_ci[r]:.0f}"
        n[f"ci_range_{r}"] = f"{rs.mean_daily_range[r]:.0f}"
        n[f"ci_relrange_{r}"] = f"{rs.mean_daily_rel_range_pct[r]:.0f}"

    v = pd.read_csv(RES / "validation.csv")
    n["valid_all_pass"] = "yes" if (v["execution checks"] == "pass").all() else "NO"
    n["valid_match_min"] = v["planned starts reproduced"].str.rstrip(" %").astype(float).min().__format__(".0f")
    n["valid_runtime_dev"] = f"{v['max runtime deviation (s)'].max():.1f}"
    ex = RES / "recas_example.json"
    if ex.exists():
        for k, val in json.loads(ex.read_text()).items():
            n[f"ex_{k}"] = str(val)

    (RES / "numbers.json").write_text(json.dumps(n, indent=1), encoding="utf-8")
    tex = ["% generated by analysis/report_numbers.py -- do not edit", r"\makeatletter",
           r"\newcommand{\N}[1]{\@ifundefined{num@#1}{\textbf{??#1}}{\csname num@#1\endcsname}}", r"\makeatother"]
    for k, val in n.items():
        val = val.replace(",", "{,}")
        if val.startswith("-"):
            val = "$-$" + val[1:]
        tex.append(rf"\expandafter\def\csname num@{k}\endcsname{{{val}}}")
    (ROOT / "report" / "numbers.tex").write_text("\n".join(tex) + "\n", encoding="utf-8")

    names = {"DE": "Germany (DE)", "GB": "Great Britain (GB)", "FR": "France (FR)", "CA": "California (CA)"}
    rows = [f"{names[r]} & {rs.mean_ci[r]:.0f} & {rs.mean_daily_range[r]:.0f} & {rs.mean_daily_rel_range_pct[r]:.0f} & "
            f"{rs.solar_cf_mean[r]:.2f} \\\\" for r in REGIONS]
    (ROOT / "report" / "table_regions.tex").write_text("\n".join(rows) + "\n", encoding="utf-8")
    print(f"{len(n)} numbers written")


if __name__ == "__main__":
    main()
