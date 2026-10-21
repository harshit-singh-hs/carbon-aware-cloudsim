"""
Step 3 of the pipeline: read results/*.csv and draw every figure and table used in the report.
All figures are saved as vector PDF (for LaTeX) and PNG (for slides) in figures/.

    python analysis/plots.py
"""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
RES, FIG, DATA = ROOT / "results", ROOT / "figures", ROOT / "data" / "processed"
FIG.mkdir(exist_ok=True)

plt.rcParams.update({
    "font.family": "serif", "font.serif": ["Times New Roman", "DejaVu Serif"],
    "font.size": 8, "axes.titlesize": 8.5, "axes.labelsize": 8, "legend.fontsize": 7,
    "xtick.labelsize": 7, "ytick.labelsize": 7, "axes.grid": True, "grid.alpha": 0.3,
    "axes.spines.top": False, "axes.spines.right": False, "savefig.bbox": "tight", "savefig.dpi": 300,
})
COL1, COL2 = 3.5, 7.16  # IEEE single / double column width in inches

ALGS = ["FIFO", "ENERGY_AWARE", "GRID_GREEDY", "RECAS"]
ALG_LABEL = {"FIFO": "FIFO", "ENERGY_AWARE": "Energy-aware", "GRID_GREEDY": "Grid-greedy", "RECAS": "RECAS (proposed)"}
ALG_COLOR = {"FIFO": "#8a8a8a", "ENERGY_AWARE": "#3a6db5", "GRID_GREEDY": "#d08c00", "RECAS": "#1e8757"}
ALG_MARK = {"FIFO": "o", "ENERGY_AWARE": "s", "GRID_GREEDY": "^", "RECAS": "D"}
REGIONS = ["DE", "GB", "FR", "CA"]
REG_LABEL = {"DE": "Germany", "GB": "Great Britain", "FR": "France", "CA": "California"}
REG_COLOR = {"DE": "#7b3294", "GB": "#0571b0", "FR": "#555555", "CA": "#e66101"}


def save(fig, name):
    fig.savefig(FIG / f"{name}.pdf")
    fig.savefig(FIG / f"{name}.png")
    plt.close(fig)
    print("figure", name)


def paired_reduction(df, keys, base="ENERGY_AWARE"):
    """Carbon reduction (%) of every run against the baseline run with the same seed and settings."""
    b = df[df.algorithm == base][keys + ["seed", "carbon_kg"]].rename(columns={"carbon_kg": "base_kg"})
    m = df.merge(b, on=keys + ["seed"])
    m["reduction_pct"] = 100 * (1 - m.carbon_kg / m.base_kg)
    return m


# ---------------------------------------------------------------- data figure
def fig_ci_week():
    fig, axes = plt.subplots(2, 1, figsize=(COL2, 2.6), sharex=True, gridspec_kw={"height_ratios": [2, 1]})
    start, end = "2020-06-08", "2020-06-15"
    for r in REGIONS:
        h = pd.read_csv(DATA / f"{r}_hourly.csv", parse_dates=["time"], index_col="time").loc[start:end]
        axes[0].plot(h.index, h.ci, color=REG_COLOR[r], lw=1, label=REG_LABEL[r])
        axes[1].plot(h.index, h.solar_cf, color=REG_COLOR[r], lw=1)
    axes[0].set_ylabel("Grid CI (gCO$_2$/kWh)")
    axes[1].set_ylabel("Solar capacity factor")
    axes[0].legend(ncol=4, loc="upper center", bbox_to_anchor=(0.5, 1.22), frameon=False)
    axes[1].xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%a %d %b"))
    save(fig, "fig_ci_week")


# ---------------------------------------------------------------- motivation figure
def fig_motivation():
    h = pd.read_csv(DATA / "CA_hourly.csv", parse_dates=["time"], index_col="time").loc["2020-06-09 12:00":"2020-06-11 11:00"]
    ci = h.ci.values
    t = np.arange(len(ci))
    a, L, d = 8, 3, 32      # arrives 20:00, runs 3 h, deadline 24 h later
    costs = [ci[s:s + L].mean() for s in range(a, d - L + 1)]
    s = a + int(np.argmin(costs))
    fig, ax = plt.subplots(figsize=(COL1, 1.7))
    ax.step(t, ci, where="post", color="black", lw=1)
    ax.axvspan(a, d, color="#3a6db5", alpha=0.08, lw=0)
    ax.fill_between(t[a:a + L + 1], 0, ci[a:a + L + 1], step="post", color="#b4561e", alpha=0.6, label=f"run on arrival: {ci[a:a+L].mean():.0f} g/kWh")
    ax.fill_between(t[s:s + L + 1], 0, ci[s:s + L + 1], step="post", color="#1e8757", alpha=0.7, label=f"shifted {s-a} h: {ci[s:s+L].mean():.0f} g/kWh")
    ax.set_xticks(range(0, len(ci) + 1, 6))
    ax.set_xticklabels([f"{(12 + x) % 24:02d}h" for x in range(0, len(ci) + 1, 6)])
    ax.set_ylabel("gCO$_2$/kWh")
    ax.set_ylim(0, ci.max() * 1.35)
    ax.legend(loc="upper left", frameon=False, ncol=1)
    ax.text(d - 0.3, 12, "slack window", fontsize=6.5, color="#3a6db5", ha="right")
    save(fig, "fig_motivation")
    import json
    now, later = ci[a:a + L].mean(), ci[s:s + L].mean()
    (RES / "motivation.json").write_text(json.dumps({"now": round(now), "later": round(later), "wait_h": s - a,
                                                     "red_pct": round(100 * (1 - later / now))}))


# ---------------------------------------------------------------- main results
def main_results():
    df = pd.read_csv(RES / "e1_main.csv")
    fifo = df[df.algorithm == "FIFO"][["region", "seed", "carbon_kg"]].rename(columns={"carbon_kg": "fifo_kg"})
    m = paired_reduction(df, ["region"]).merge(fifo, on=["region", "seed"])
    m["vs_fifo_pct"] = 100 * (1 - m.carbon_kg / m.fifo_kg)

    # Figure: carbon relative to FIFO + deadline misses.
    # "column" = one IEEE column, panels stacked (report); "wide" = side by side (slides).
    for layout in ("column", "wide"):
        if layout == "column":
            fig, axes = plt.subplots(2, 1, figsize=(COL1, 3.5))
        else:
            fig, axes = plt.subplots(1, 2, figsize=(COL2, 2.1), gridspec_kw={"width_ratios": [1.35, 1]})
        w, x = 0.2, np.arange(len(REGIONS))
        for i, a in enumerate(ALGS):
            g = m[m.algorithm == a].assign(rel=lambda d: 100 * d.carbon_kg / d.fifo_kg).groupby("region").rel
            mean, std = g.mean().reindex(REGIONS), g.std().reindex(REGIONS)
            axes[0].bar(x + (i - 1.5) * w, mean, w, yerr=std, color=ALG_COLOR[a], label=ALG_LABEL[a],
                        error_kw={"lw": 0.6, "capsize": 1.5}, hatch=["", "", "//", ""][i], edgecolor="white", linewidth=0.3)
        axes[0].set_xticks(x, [REG_LABEL[r] for r in REGIONS])
        axes[0].set_ylabel("Carbon (% of FIFO)")
        axes[0].set_ylim(0, 115)
        ncol, top = (2, 1.07) if layout == "column" else (4, 1.09)
        fig.legend(*axes[0].get_legend_handles_labels(), ncol=ncol, loc="upper center", bbox_to_anchor=(0.5, top), frameon=False)
        axes[0].set_title("(a) Carbon emissions", loc="left")

        for i, a in enumerate(ALGS):
            g = df[df.algorithm == a].groupby("region")
            axes[1].bar(x + (i - 1.5) * w, g.deadline_miss_pct.mean().reindex(REGIONS), w,
                        yerr=g.deadline_miss_pct.std().reindex(REGIONS), color=ALG_COLOR[a],
                        error_kw={"lw": 0.6, "capsize": 1.5}, hatch=["", "", "//", ""][i], edgecolor="white", linewidth=0.3)
            axes[1].plot(x + (i - 1.5) * w, g.urgent_miss_pct.mean().reindex(REGIONS), ls="none",
                         marker="_", ms=6, mew=1.4, color="black")
        axes[1].set_xticks(x, [REG_LABEL[r] for r in REGIONS])
        axes[1].set_ylabel("Deadline misses (%)")
        axes[1].set_title("(b) Missed deadlines (bars: all jobs, black marks: urgent)", loc="left")
        if layout == "column":
            fig.tight_layout(h_pad=1.2)
        save(fig, "fig_main" if layout == "column" else "fig_main_wide")

    # Table: mean ± std
    rows = []
    for r in REGIONS:
        for a in ALGS:
            g = m[(m.region == r) & (m.algorithm == a)]
            rows.append({
                "Region": REG_LABEL[r], "Policy": ALG_LABEL[a],
                "Carbon (kg)": f"{g.carbon_kg.mean():.1f} ± {g.carbon_kg.std():.1f}",
                "vs FIFO (%)": "—" if a == "FIFO" else f"{-g.vs_fifo_pct.mean():+.1f}",
                "vs EA (%)": "—" if a in ("FIFO", "ENERGY_AWARE") else f"{-g.reduction_pct.mean():+.1f}",
                "Energy (kWh)": f"{g.energy_kwh.mean():.0f}",
                "Solar used (kWh)": f"{g.solar_used_kwh.mean():.0f}",
                "Delay (h)": f"{g.avg_delay_deferrable_h.mean():.1f}",
                "Miss (%)": f"{g.deadline_miss_pct.mean():.2f}",
                "Urgent miss (%)": f"{g.urgent_miss_pct.mean():.2f}",
            })
    t = pd.DataFrame(rows)
    t.to_csv(RES / "table_main.csv", index=False, encoding="utf-8")
    # LaTeX rows for report/table_main.tex
    tex = []
    short_region = {v: k for k, v in REG_LABEL.items()}
    short_policy = {"FIFO": "FIFO", "Energy-aware": "EA", "Grid-greedy": "Greedy", "RECAS (proposed)": "RECAS"}
    for i, row in t.iterrows():
        cells = [short_region[row.Region] if row.Policy == "FIFO" else "", short_policy[row.Policy]]
        cells += [row["Carbon (kg)"].replace(" ± ", r"$\pm$")]
        cells += ["--" if c == "—" else c.replace("-", "$-$") for c in (row["vs FIFO (%)"], row["vs EA (%)"])]
        cells += [f"{float(row['Miss (%)']):.1f}", f"{float(row['Urgent miss (%)']):.1f}"]
        line = " & ".join(str(c) for c in cells) + r" \\"
        if row.Policy.startswith("RECAS"):
            line = line.replace("RECAS", r"\textbf{RECAS}")
        tex.append(line)
        if row.Policy.startswith("RECAS") and row.Region != "California":
            tex.append(r"\midrule")
    (ROOT / "report").mkdir(exist_ok=True)
    (ROOT / "report" / "table_main.tex").write_text("\n".join(tex) + "\n", encoding="utf-8")

    # Trade-off scatter: reduction vs EA against delay
    fig, ax = plt.subplots(figsize=(COL1, 2.2))
    for a in ["ENERGY_AWARE", "GRID_GREEDY", "RECAS"]:
        g = m[m.algorithm == a].groupby("region")
        red, dly = g.reduction_pct.mean().reindex(REGIONS), g.avg_delay_deferrable_h.mean().reindex(REGIONS)
        ax.scatter(dly, red, marker=ALG_MARK[a], s=26, color=ALG_COLOR[a], label=ALG_LABEL[a], zorder=3)
        if a != "ENERGY_AWARE":
            for r in REGIONS:
                ax.annotate(r, (dly[r], red[r]), xytext=(4, -2), textcoords="offset points", fontsize=6.5)
    ax.axhline(0, color="black", lw=0.6)
    ax.set_xlabel("Average waiting delay of deferrable jobs (h)")
    ax.set_ylabel("Carbon reduction vs energy-aware (%)")
    ax.legend(frameon=False, loc="upper left")
    save(fig, "fig_tradeoff")
    return m


# ---------------------------------------------------------------- sensitivity
def sensitivity():
    specs = [("e2_slack", "slack_h", "Allowed slack (h)", "(a) Flexibility"),
             ("e3_forecast", "forecast_error", "Forecast error σ", "(b) Forecast error"),
             ("e4_load", "load", "Data-center load", "(c) Load"),
             ("e5_pv", "pv_ratio", "On-site PV peak / IT peak", "(d) On-site solar size")]
    from matplotlib.lines import Line2D
    data = {f: paired_reduction(pd.read_csv(RES / f"{f}.csv"), ["region", key]) for f, key, _, _ in specs}
    summary = []
    for f, key, _, _ in specs:
        for (v, r, a), x in data[f].groupby([key, "region", "algorithm"]).reduction_pct.mean().items():
            if a != "ENERGY_AWARE":
                summary.append({"experiment": f, "value": v, "region": r, "algorithm": a, "reduction_vs_EA_pct": round(x, 2)})
    pd.DataFrame(summary).to_csv(RES / "table_sensitivity.csv", index=False)

    # "column" = 2x2 in one IEEE column (report); "wide" = 1x4 (slides)
    for layout in ("column", "wide"):
        if layout == "column":
            fig, axes = plt.subplots(2, 2, figsize=(COL1, 3.6))
            axes = axes.ravel()
        else:
            fig, axes = plt.subplots(1, 4, figsize=(COL2, 1.9))
        for ax, (f, key, xl, title) in zip(axes, specs):
            m = data[f]
            for r in REGIONS:
                for a, ls in [("GRID_GREEDY", "--"), ("RECAS", "-")]:
                    g = m[(m.region == r) & (m.algorithm == a)].groupby(key).reduction_pct.mean()
                    ax.plot(g.index, g.values, ls=ls, color=REG_COLOR[r], marker=ALG_MARK[a], ms=2.6, lw=1)
            ax.axhline(0, color="black", lw=0.6)
            ax.set_xlabel(xl)
            ax.set_title(title, loc="left")
        ylab = "Carbon reduction vs\nenergy-aware (%)"
        axes[0].set_ylabel(ylab)
        if layout == "column":
            axes[2].set_ylabel(ylab)
        handles = [Line2D([], [], color=REG_COLOR[r], lw=1.2, label=REG_LABEL[r]) for r in REGIONS] + \
                  [Line2D([], [], color="black", ls="--", marker="^", ms=3, lw=1, label="Grid-greedy"),
                   Line2D([], [], color="black", ls="-", marker="D", ms=3, lw=1, label="RECAS")]
        if layout == "column":
            fig.legend(handles=handles, ncol=3, loc="upper center", bbox_to_anchor=(0.5, 1.08), frameon=False)
            fig.tight_layout(h_pad=0.8, w_pad=0.4)
        else:
            fig.legend(handles=handles, ncol=6, loc="upper center", bbox_to_anchor=(0.5, 1.1), frameon=False)
            fig.tight_layout(w_pad=0.6)
        save(fig, "fig_sensitivity" if layout == "column" else "fig_sensitivity_wide")

    # deadline misses vs load (capacity-awareness)
    df = pd.read_csv(RES / "e4_load.csv")
    fig, ax = plt.subplots(figsize=(COL1, 1.8))
    for a, ls in [("GRID_GREEDY", "--"), ("RECAS", "-")]:
        g = df[df.algorithm == a].groupby("load")
        ax.errorbar(g.deadline_miss_pct.mean().index, g.deadline_miss_pct.mean(), yerr=g.deadline_miss_pct.std(),
                    ls=ls, marker=ALG_MARK[a], color=ALG_COLOR[a], ms=3.5, lw=1.1, capsize=2, label=ALG_LABEL[a] + " (all)")
        ax.plot(g.urgent_miss_pct.mean().index, g.urgent_miss_pct.mean(), ls=":", marker=ALG_MARK[a],
                color=ALG_COLOR[a], ms=3, lw=1, mfc="white", label=ALG_LABEL[a] + " (urgent)")
    ax.set_xlabel("Data-center load")
    ax.set_ylabel("Deadline misses (%)")
    ax.legend(frameon=False, fontsize=6.5)
    save(fig, "fig_misses_load")


# ---------------------------------------------------------------- timeline
def fig_timeline(region="CA"):
    algs = ["ENERGY_AWARE", "GRID_GREEDY", "RECAS"]
    hh = {a: pd.read_csv(RES / "examples" / f"hourly_{region}_{a}.csv") for a in algs}
    base = hh["ENERGY_AWARE"]
    n = 7 * 24
    # "column" = one IEEE column (report); "wide" = full width (slides)
    for layout in ("column", "wide"):
        col = layout == "column"
        fig, axes = plt.subplots(2, 1, figsize=(COL1, 3.1) if col else (COL2, 2.7), sharex=True,
                                 gridspec_kw={"height_ratios": [1, 1.5]})
        ax = axes[0]
        ax.plot(base.hour[:n], base.ci[:n], color="black", lw=0.9 if col else 1, label="Grid CI")
        ax.set_ylabel("gCO$_2$/kWh")
        ax2 = ax.twinx()
        ax2.fill_between(base.hour[:n], 0, base.solar_kw[:n], color="#f2b01e", alpha=0.35, lw=0, label="On-site solar")
        ax2.set_ylabel("Solar (kW)")
        ax2.grid(False)
        ax2.spines["right"].set_visible(True)
        h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels()
        ax.legend(h1 + h2, l1 + l2, ncol=2, loc="lower left", bbox_to_anchor=(0, 1.0), frameon=False)
        ax = axes[1]
        for a in algs:
            ax.plot(hh[a].hour[:n], hh[a].busy_cores[:n], color=ALG_COLOR[a], lw=0.7 if col else 0.9, label=ALG_LABEL[a],
                    ls={"ENERGY_AWARE": "-", "GRID_GREEDY": "--", "RECAS": "-"}[a], alpha=0.95)
        ax.axhline(320, color="black", lw=0.7, ls=":", label="capacity (320 cores)")
        ax.axhline(288, color=ALG_COLOR["RECAS"], lw=0.7, ls=":", label="RECAS planning cap (90 %)")
        ax.set_ylabel("Busy cores")
        ax.set_xlabel("Hour of the simulated week")
        ax.set_xticks(range(0, n + 1, 24))
        if col:
            ax.set_ylim(0, 340)
            ax.legend(ncol=3, loc="upper center", frameon=False, fontsize=6, bbox_to_anchor=(0.5, -0.32), handlelength=1.8,
                      columnspacing=0.8)
            fig.tight_layout(h_pad=1.6)
        else:
            ax.legend(ncol=5, loc="upper left", frameon=False, bbox_to_anchor=(0, 1.14))
        save(fig, f"fig_timeline_{region}" + ("" if col else "_wide"))


if __name__ == "__main__":
    fig_ci_week()
    fig_motivation()
    main_results()
    sensitivity()
    fig_timeline("CA")
    fig_timeline("DE")
