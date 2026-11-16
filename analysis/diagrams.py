"""
Draws the design diagrams of the report as SVG, then converts them to PDF (report) and PNG (slides)
with headless Chrome/Edge.

    python analysis/diagrams.py
"""
from pathlib import Path
import math
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "figures"
FIG.mkdir(exist_ok=True)

ACC, ACC_FILL = "#1d6e8a", "#e3f0f5"
INK, MUTED, LINE = "#1b1f1d", "#5b6460", "#9aa29e"
CLEAN, DIRTY, SUN = "#1e8757", "#b4561e", "#e9a31b"
FONT = "Arial, Helvetica, sans-serif"


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


class Svg:
    def __init__(self, w, h):
        self.w, self.h, self.parts = w, h, []

    def add(self, s):
        self.parts.append(s)

    def text(self, x, y, s, size=12, weight="normal", anchor="start", color=INK, italic=False):
        st = ' font-style="italic"' if italic else ""
        self.add(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}" fill="{color}"{st}>{esc(s)}</text>')

    def box(self, x, y, w, h, kind="ours", title=None, lines=(), sub=None, size=12, title_size=13.5, rx=6):
        style = {
            "ours": f'fill="{ACC_FILL}" stroke="{ACC}" stroke-width="1.6"',
            "cloudsim": f'fill="#ffffff" stroke="{INK}" stroke-width="1.4"',
            "data": f'fill="#ffffff" stroke="{MUTED}" stroke-width="1.3" stroke-dasharray="5 3"',
            "plain": f'fill="#ffffff" stroke="{LINE}" stroke-width="1"',
            "group": f'fill="#f6f8f7" stroke="{LINE}" stroke-width="1"',
            "groupdash": f'fill="#f4f4f1" stroke="{INK}" stroke-width="1.2" stroke-dasharray="7 4"',
        }[kind]
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" {style}/>')
        cy = y + 20
        if title:
            self.text(x + 12, cy, title, title_size, "bold")
            cy += 16
        if sub:
            self.text(x + 12, cy, sub, size - 1.5, color=MUTED, italic=True)
            cy += 16
        if title:
            cy += 2
        for ln in lines:
            self.text(x + 12, cy, ln, size)
            cy += 16

    def arrow(self, pts, dashed=False, color=INK, width=1.5, label=None, lx=None, ly=None, lanchor="middle", lsize=11):
        d = " ".join(f"{x},{y}" for x, y in pts)
        dash = ' stroke-dasharray="6 4"' if dashed else ""
        self.add(f'<polyline points="{d}" fill="none" stroke="{color}" stroke-width="{width}"{dash} marker-end="url(#ah)"/>')
        if label:
            self.text(lx, ly, label, lsize, anchor=lanchor, color=MUTED)

    def svg(self):
        defs = (f'<defs><marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
                f'orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" fill="{INK}"/></marker></defs>')
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" height="{self.h}" '
                f'font-family="{FONT}"><rect width="100%" height="100%" fill="white"/>{defs}{"".join(self.parts)}</svg>')


# ------------------------------------------------------------------ 1. system architecture
def architecture():
    s = Svg(1000, 690)
    # column headers
    s.text(20, 24, "① INPUT DATA, SIGNAL & WORKLOAD", 12.5, "bold", color=ACC)
    s.text(330, 24, "② PLANNING  →  ③ EXECUTION IN CLOUDSIM PLUS", 12.5, "bold", color=ACC)
    s.text(700, 24, "④ MEASUREMENT & ANALYSIS", 12.5, "bold", color=ACC)

    # column 1
    s.box(20, 62, 270, 100, "data", "Real grid data, year 2020",
          ["ENTSO-E & CAISO via Wiesner et al.", "prepare_data.py → hourly CSV:", "CI(t) and solar capacity factor cf(t)",
           "Germany · GB · France · California"])
    s.arrow([(155, 162), (155, 186)])
    s.box(20, 188, 270, 118, "ours", "CarbonSignal",
          ["one random week of 2020 per seed", "actual grid CI(t) in gCO₂/kWh", "on-site solar S(t) = cf(t) · PV_peak",
           "forecast ĈI = CI·(1+ε),  Ŝ = S·(1+ε)", "ε ~ N(0, σ),  σ = 0 … 0.3"])
    import pandas as pd
    trace_jobs = len(pd.read_csv(ROOT / "data" / "processed" / "alibaba2018_jobs.csv"))
    per_week = pd.read_csv(ROOT / "results" / "e1_main.csv").jobs.mean()
    s.box(20, 330, 270, 118, "ours", "TraceWorkload (real jobs)",
          ["Alibaba 2018 production cluster trace", f"{trace_jobs:,} jobs, 7 days (5 min – 24 h)",
           f"random sample → 50 % load (≈ {round(per_week, -2):,.0f})", "real arrival, runtime and cores",
           "60 % deferrable (+12 h slack), 40 % urgent"])
    s.box(20, 472, 270, 104, "plain", "Config (one per run)",
          ["region · policy · seed", "slack · forecast σ · load · PV size", "10 hosts, 140–350 W, PUE 1.2"])

    # column 2: planning
    s.box(330, 62, 340, 272, "group", "Temporal scheduler: decides start s_j",
          [], sub="online: jobs handled one by one in arrival order")
    rows = [("FIFO", "run now · spread · hosts stay on"), ("Energy-aware", "run now · first-fit · idle hosts sleep"),
            ("Grid-greedy", "min Σ ĈI window (no solar, no capacity)"), ("RECAS", "min marginal carbon (box below)")]
    for i, (n, dsc) in enumerate(rows):
        y = 118 + i * 17
        s.text(345, y, n, 12, "bold", color=CLEAN if n == "RECAS" else INK)
        s.text(440, y, dsc, 11.5)
    s.box(342, 192, 316, 134, "ours", "RECAS planning calendar (15-min slots k)",
          ["n_k = cores already planned in slot k", "for each start s ∈ [a_j , d_j − L_j]:",
           "   ΔG_k = [P(n_k + c_j) − Ŝ_k]⁺ − [P(n_k) − Ŝ_k]⁺", "   cost(s) = Σ_k ΔG_k · Δt · ĈI_k",
           "   skip s if n_k + c_j > 90 % of all cores", "s_j = argmin cost(s);   n_k += c_j"], size=11.5, title_size=12.5)
    # column 2: CloudSim Plus
    s.box(330, 364, 340, 236, "groupdash")
    s.text(658, 382, "CloudSim Plus 8.5.7 simulation", 12, "bold", anchor="end")
    s.box(342, 392, 316, 96, "ours", "CarbonAwareBroker",
          ["JOB_RELEASE event at s_j → wait queue", "host: first-fit (FIFO: most free cores)", "no room → wait, retry at every finish"],
          sub="extends DatacenterBrokerSimple", size=11.5, title_size=12.5)
    s.box(342, 514, 316, 80, "cloudsim", "DatacenterSimple + HostSimple",
          ["10 hosts × 32 PEs, one host-sized VM each", "PowerModelHostSimple: 140 W → 350 W",
           "job = Cloudlet (c_j PEs), space-shared"], size=11.5, title_size=12.5)
    s.arrow([(455, 489), (455, 512)], label="submit Cloudlet", lx=449, ly=505, lanchor="end", lsize=10.5)
    s.arrow([(560, 513), (560, 490)], label="start / finish", lx=566, ly=505, lanchor="start", lsize=10.5)
    s.arrow([(400, 334), (400, 390)], label="jobs with planned start s_j", lx=408, ly=354, lanchor="start")

    # inputs to planning
    s.arrow([(290, 262), (328, 262)], dashed=True, label="ĈI, Ŝ", lx=309, ly=255, lsize=11)
    s.arrow([(290, 352), (310, 352), (310, 318), (328, 318)], label="jobs", lx=294, ly=368, lanchor="start", lsize=10.5)
    s.arrow([(155, 612), (155, 578)], label="per run", lx=162, ly=601, lanchor="start", lsize=10.5)

    # column 3
    s.box(700, 62, 280, 118, "data", "Analysis (Python)",
          ["results/*.csv, one row per run", "plots.py → figures and tables", "carbon vs FIFO and energy-aware",
           "trade-off, missed deadlines", "sensitivity: slack, σ, load, PV"])
    s.box(700, 206, 280, 132, "plain", "Legend")
    leg = [("ours", "our component"), ("cloudsim", "CloudSim Plus class"), ("data", "data or script")]
    for i, (k, t) in enumerate(leg):
        s.box(714, 236 + i * 20, 26, 13, k, rx=2)
        s.text(750, 247 + i * 20, t, 11.5)
    s.arrow([(714, 304), (740, 304)], dashed=True)
    s.text(750, 308, "forecast (what scheduler sees)", 11.5)
    s.arrow([(714, 324), (740, 324)])
    s.text(750, 328, "actual value (what is charged)", 11.5)

    s.box(700, 364, 280, 134, "ours", "CarbonMeter (event-driven)",
          ["host: P(u) if busy, else P_idle (FIFO)", "   or 10 W sleep (other policies)", "facility P = PUE 1.2 × Σ hosts",
           "grid G = [P − S(t)]⁺  (solar used first)", "CO₂ += G · Δt · CI(t)", "intervals split at hour boundaries"],
          size=11.5, title_size=12.5)
    s.box(700, 522, 280, 70, "plain", "Metrics per run",
          ["kgCO₂ · kWh · solar used", "waiting delay · missed deadlines"])
    s.arrow([(840, 498), (840, 520)])
    s.arrow([(980, 557), (993, 557), (993, 121), (982, 121)])
    s.add(f'<text x="988" y="340" font-size="10.5" fill="{MUTED}" text-anchor="middle" transform="rotate(-90 988 340)">CSV</text>')
    s.arrow([(658, 440), (698, 440)])

    # actual signal bus to the meter
    s.arrow([(290, 215), (312, 215), (312, 44), (686, 44), (686, 392), (698, 392)])
    s.text(500, 38, "actual CI(t), S(t): used only for accounting", 11, anchor="middle", color=MUTED)

    # bottom band
    s.box(20, 612, 960, 62, "ours")
    s.text(36, 640, "ExperimentRunner", 13.5, "bold")
    s.text(36, 657, "(Java, parallel)", 11, color=MUTED, italic=True)
    s.text(200, 638, "E1 main: 4 regions × 4 policies × 10 seeds   ·   E2 slack 2–24 h   ·   E3 forecast error σ 0–0.3", 12)
    runs = sum(len(pd.read_csv(ROOT / "results" / f"{f}.csv")) for f in ["e1_main", "e2_slack", "e3_forecast", "e4_load", "e5_pv"])
    s.text(200, 656, f"E4 load 30–85 %   ·   E5 on-site PV 0–100 %   →   {runs:,} runs, each a fresh Config + CloudSimPlus instance", 12)
    return s


# ------------------------------------------------------------------ 2. event sequence of one job
def sequence():
    s = Svg(1000, 560)
    lanes = [("Scheduler", 110, "ours"), ("CarbonAwareBroker", 360, "ours"), ("Datacenter / host VM", 620, "cloudsim"),
             ("CarbonMeter", 870, "ours")]
    for name, x, kind in lanes:
        s.box(x - 95, 14, 190, 36, kind, rx=5)
        s.text(x, 37, name, 13, "bold", anchor="middle")
        s.add(f'<line x1="{x}" y1="50" x2="{x}" y2="540" stroke="{LINE}" stroke-width="1.2" stroke-dasharray="4 4"/>')

    def msg(y, x1, x2, label, dashed=False):
        s.arrow([(x1, y), (x2 + (-4 if x2 > x1 else 4), y)], dashed=dashed)
        s.text((x1 + x2) / 2, y - 6, label, 11.5, anchor="middle")

    def self_note(y, x, label, color=INK):
        s.add(f'<rect x="{x - 6}" y="{y - 13}" width="12" height="18" fill="{ACC_FILL}" stroke="{ACC}"/>')
        s.text(x + 14, y, label, 11.5, color=color)

    def phase(y, label):
        s.add(f'<rect x="8" y="{y - 14}" width="984" height="20" fill="#f3f5f4"/>')
        s.text(16, y, label, 11.5, "bold", color=ACC)

    phase(78, "t = 0   planning (online, arrival order)")
    msg(108, 110, 360, "planned start s_j for every job j")
    self_note(134, 360, "schedule(JOB_RELEASE, delay = s_j)  for every job")
    phase(170, "t = s_j   release")
    self_note(198, 360, "JOB_RELEASE: append j to wait queue")
    self_note(224, 360, "pickHost: first host with ≥ c_j free cores (FIFO: most free)")
    s.add(f'<rect x="372" y="236" width="235" height="22" rx="3" fill="#fff6ee" stroke="{DIRTY}" stroke-dasharray="4 3"/>')
    s.text(380, 251, "no host free → j stays queued", 11, color=DIRTY)
    msg(284, 360, 620, "submitCloudlet(j) bound to host VM")
    msg(316, 620, 360, "onStart(t)", dashed=False)
    msg(342, 360, 870, "onStart(host, c_j, t)")
    self_note(368, 870, "integrate", )
    s.text(884, 386, "energy, CO₂ up to t;", 11.5)
    s.text(884, 402, "busy_h += c_j", 11.5)
    phase(432, "t = start + L_j   finish")
    msg(460, 620, 360, "onFinish(t)")
    msg(486, 360, 870, "onEnd(host, c_j, t)")
    self_note(512, 360, "freeCores_h += c_j;  dispatch queued jobs (backfill)")
    s.text(884, 512, "busy_h −= c_j", 11.5)
    return s


# ------------------------------------------------------------------ 3. how RECAS chooses (one real job)
def recas_example(region="CA"):
    """One real decision of the RECAS run in results/examples: the job's forecast CI, the calendar
    RECAS had when the job arrived, the solar forecast, and the marginal carbon of every start."""
    import sys
    import pandas as pd
    sys.path.insert(0, str(ROOT / "analysis"))
    import validate as V

    ex = ROOT / "results" / "examples"
    jobs = pd.read_csv(ex / f"jobs_{region}_RECAS.csv").sort_values("id")
    hourly = pd.read_csv(ex / f"hourly_{region}_RECAS.csv")
    greedy_start = pd.read_csv(ex / f"jobs_{region}_GRID_GREEDY.csv").set_index("id").planned_start_s
    pick = {}

    def inspect(r, planned, costs):
        if pick or r.cores < 8 or r.arrival_s < 86400:
            return
        finite = [(s, c) for s, c in costs if c < float("inf")]
        if len(finite) < 10:
            return
        s_rec, c_rec = min(finite, key=lambda x: x[1])
        g = greedy_start[r.id]
        c_g = dict(costs).get(g, float("inf"))
        if abs(g - s_rec) >= 5400 and V.solar_of(hourly, s_rec) > 0.3 and c_g < float("inf") and c_g > 3 * c_rec + 1:
            pick.update(job=r, planned=planned, costs=costs, greedy=g, recas=s_rec)

    V.recas_plan(jobs, hourly, inspect)
    r, planned, costs, g_s, r_s = pick["job"], pick["planned"], pick["costs"], pick["greedy"], pick["recas"]
    a, dline, dur = r.arrival_s, r.deadline_s, r.duration_s
    t0 = math.floor(a / V.SLOT) * V.SLOT
    t1 = math.ceil(dline / V.SLOT) * V.SLOT
    slots = list(range(int(t0 // V.SLOT), int(t1 // V.SLOT)))

    W, H = 1000, 478
    s = Svg(W, H)
    ml, mr = 96, 20
    X = lambda t: ml + (t - t0) * (W - ml - mr) / (t1 - t0)
    bw = V.SLOT * (W - ml - mr) / (t1 - t0)
    ph = 86

    # panel 1: forecast CI per slot
    top = 44
    ci_vals = [V.ci_of(hourly, k * V.SLOT + V.SLOT / 2) for k in slots]
    cmax = max(ci_vals) * 1.1
    lo, hi = min(ci_vals), max(ci_vals)
    s.text(ml, top - 12, f"(1) grid carbon intensity forecast (max {hi:.0f}, min {lo:.0f} gCO₂/kWh)", 12, "bold")
    for k, v in zip(slots, ci_vals):
        hgt = v / cmax * ph
        col = CLEAN if v < (lo + hi) / 2 else DIRTY
        s.add(f'<rect x="{X(k*V.SLOT)+0.5:.1f}" y="{top+ph-hgt:.1f}" width="{bw-1:.1f}" height="{hgt:.1f}" fill="{col}" opacity="0.75"/>')
    s.add(f'<rect x="{X(g_s):.1f}" y="{top-3}" width="{X(g_s+dur)-X(g_s):.1f}" height="{ph+6}" fill="none" stroke="{SUN}" stroke-width="2.2" stroke-dasharray="6 3"/>')
    s.text(X(g_s + dur) + 6, top + 14, "grid-greedy: lowest CI", 11, color="#9a6a00")

    # panel 2: planned facility power vs solar forecast
    top2 = 190
    kw = [V.facility_kw(planned[k]) for k in slots]
    sol = [V.solar_of(hourly, k * V.SLOT + V.SLOT / 2) for k in slots]
    pmax = max(max(kw), max(sol)) * 1.1
    s.text(ml, top2 - 12, "(2) power already planned for earlier jobs (grey) vs on-site solar forecast (yellow), kW", 12, "bold")
    for k, p, so in zip(slots, kw, sol):
        hgt = p / pmax * ph
        s.add(f'<rect x="{X(k*V.SLOT)+0.5:.1f}" y="{top2+ph-hgt:.1f}" width="{bw-1:.1f}" height="{hgt:.1f}" fill="#c9cecb"/>')
        if so > p:
            s.add(f'<rect x="{X(k*V.SLOT)+0.5:.1f}" y="{top2+ph-so/pmax*ph:.1f}" width="{bw-1:.1f}" height="{(so-p)/pmax*ph:.1f}" fill="{SUN}" opacity="0.45"/>')
    pts = " ".join(f"{X(k*V.SLOT)+bw/2:.1f},{top2+ph-so/pmax*ph:.1f}" for k, so in zip(slots, sol))
    s.add(f'<polyline points="{pts}" fill="none" stroke="{SUN}" stroke-width="2.2"/>')
    s.text(ml + 4, top2 + 4, f"scale: top = {pmax:.1f} kW", 10.5, color=MUTED)

    # panel 3: marginal carbon of each candidate start
    top3 = 336
    finite = [c for _, c in costs if c < float("inf")]
    mx = max(finite)
    s.text(ml, top3 - 12, f"(3) RECAS: extra grid CO₂ of this job for each possible start (max {mx:.0f} g)", 12, "bold")
    for st, c in costs:
        x = X(st)
        if c == float("inf"):
            s.add(f'<rect x="{x+0.5:.1f}" y="{top3+ph-6}" width="{bw-1:.1f}" height="6" fill="none" stroke="{DIRTY}" stroke-width="1"/>')
            continue
        hgt = max(2, c / mx * ph)
        on = abs(st - r_s) < 1
        s.add(f'<rect x="{x+0.5:.1f}" y="{top3+ph-hgt:.1f}" width="{bw-1:.1f}" height="{hgt:.1f}" fill="{CLEAN if on else ACC}" opacity="{1 if on else 0.45}"/>')
    rc = dict(costs)[r_s]
    gc = dict(costs)[g_s]
    s.add(f'<rect x="{X(g_s)-1:.1f}" y="{top3+ph-max(2,gc/mx*ph)-3:.1f}" width="{bw+2:.1f}" height="{max(2,gc/mx*ph)+3:.1f}" fill="none" stroke="{SUN}" stroke-width="2" stroke-dasharray="4 2"/>')
    s.text(X(g_s) + bw / 2, top3 + ph - max(2, gc / mx * ph) - 9, f"greedy {gc:.0f} g", 11, anchor="middle", color="#9a6a00")
    xr = X(r_s) + bw / 2
    s.add(f'<line x1="{xr:.1f}" y1="{top3+ph-58}" x2="{xr:.1f}" y2="{top3+ph-max(2,rc/mx*ph)-4:.1f}" stroke="{CLEAN}" stroke-width="1.2"/>')
    s.text(xr, top3 + ph - 63, f"RECAS starts here: {rc:.0f} g", 11.5, "bold", anchor="middle", color=CLEAN)

    # time axis
    base = top3 + ph + 4
    s.add(f'<line x1="{ml}" y1="{base}" x2="{W-mr}" y2="{base}" stroke="{INK}" stroke-width="1"/>')
    first_h = math.ceil(t0 / 7200) * 7200
    for t in range(int(first_h), int(t1) + 1, 7200):
        day, hh = int(t // 86400) + 1, int(t % 86400 // 3600)
        s.text(X(t), base + 15, f"day {day} {hh:02d}:00", 10.5, anchor="middle", color=MUTED)
    s.text(X(a), base + 30, "▲ arrival", 10.5, anchor="start")
    s.text(X(dline), base + 30, "deadline ▲", 10.5, anchor="end")
    for y, l1, l2 in [(top + 40, "where is it", "clean?"), (top2 + 40, "how much", "solar is left?"), (top3 + 40, "extra", "carbon")]:
        s.text(12, y, l1, 11, color=MUTED)
        s.text(12, y + 14, l2, 11, color=MUTED)
    s.text(W - mr, 16, f"real job #{r.id} from the California run: {r.cores} cores, {r.duration_s/60:.0f} min", 11, anchor="end", color=MUTED)
    print(f"recas example: job {r.id}, greedy {g_s/3600:.2f} h ({gc:.0f} g), RECAS {r_s/3600:.2f} h ({rc:.0f} g)")
    import json
    (ROOT / "results" / "recas_example.json").write_text(json.dumps({
        "job": int(r.id), "cores": int(r.cores), "duration_min": round(r.duration_s / 60),
        "greedy_start": f"{int(g_s % 86400 // 3600):02d}:{int(g_s % 3600 // 60):02d}",
        "recas_start": f"{int(r_s % 86400 // 3600):02d}:{int(r_s % 3600 // 60):02d}",
        "greedy_g": round(gc), "recas_g": round(rc)}, indent=1))
    return s


# ------------------------------------------------------------------ 4. end-to-end pipeline
def pipeline_stages():
    """The nine pipeline stages with their real counts (shared wording for the figure and the slides)."""
    import json
    import pandas as pd
    tr = pd.read_csv(ROOT / "data" / "processed" / "trace_summary.csv").iloc[0]
    per_week = round(pd.read_csv(ROOT / "results" / "e1_main.csv").jobs.mean(), -2)
    runs = sum(len(pd.read_csv(ROOT / "results" / f"{f}.csv")) for f in ["e1_main", "e2_slack", "e3_forecast", "e4_load", "e5_pv"])
    v = pd.read_csv(ROOT / "results" / "validation.csv")
    match = v["planned starts reproduced"].str.rstrip(" %").astype(float).min()
    nj = ROOT / "results" / "numbers.json"
    n_numbers = len(json.loads(nj.read_text(encoding="utf-8"))) if nj.exists() else None
    rows = [
        ("Real data", "what goes in", [
            ("Grid data", "ENTSO-E, CAISO via Wiesner et al.", ["hourly carbon intensity and solar", "year 2020, four regions"]),
            ("Job trace", "Alibaba cluster-trace-v2018", [f"{tr.trace_tasks / 1e6:.1f} million task records", "8 days of a production cluster"]),
            ("Prepare", "prepare_data.py, prepare_trace.py", ["hourly CI + solar per region", f"{int(tr.kept_jobs):,} jobs of 5 min to 24 h"]),
        ]),
        (f"Each run  × {runs:,}", "all policies and regions", [
            ("Sample and plan", "TraceWorkload, Schedulers", [f"about {per_week:,.0f} real jobs per week", "policy picks each start from forecasts"]),
            ("Simulate", "CloudSim Plus + CarbonAwareBroker", ["release, place, queue when full", "10 hosts × 32 cores"]),
            ("Measure", "CarbonMeter", ["power × PUE − solar, × actual CI", "kgCO₂, kWh, delay, missed deadlines"]),
        ]),
        ("Evidence", "what comes out", [
            ("Validate", "validate.py", ["independent re-implementation", f"{match:.0f} % of decisions reproduced"]),
            ("Analyse", "plots.py, report_numbers.py", ["figures and tables",
                                                         f"{n_numbers} generated numbers" if n_numbers else "every quoted number generated"]),
            ("Deliver", "LaTeX, PowerPoint", ["report, slides, README", "no hand-typed results"]),
        ]),
    ]
    return rows


def pipeline():
    rows = pipeline_stages()
    W, H = 1000, 560
    s = Svg(W, H)
    left, bw, bh, gx, gy, top = 170, 258, 140, 18, 40, 22
    fills = [("#ffffff", MUTED, "5 3"), (ACC_FILL, ACC, None), ("#eef6f0", CLEAN, None)]
    n = 0
    for r, (name, sub, stages) in enumerate(rows):
        y = top + r * (bh + gy)
        fill, stroke, dash = fills[r]
        s.text(14, y + 58, name, 16, "bold", color=stroke if r else INK)
        s.text(14, y + 78, sub, 11.5, color=MUTED, italic=True)
        for c, (title, tool, lines) in enumerate(stages):
            n += 1
            x = left + c * (bw + gx)
            d = f' stroke-dasharray="{dash}"' if dash else ""
            s.add(f'<rect x="{x}" y="{y}" width="{bw}" height="{bh}" rx="8" fill="{fill}" stroke="{stroke}" stroke-width="1.6"{d}/>')
            s.add(f'<circle cx="{x + 24}" cy="{y + 27}" r="13" fill="{stroke if r else INK}"/>')
            s.text(x + 24, y + 32, str(n), 14, "bold", anchor="middle", color="#ffffff")
            s.text(x + 46, y + 33, title, 17, "bold")
            s.text(x + 14, y + 58, tool, 12, color=MUTED, italic=True)
            for i, ln in enumerate(lines):
                s.text(x + 14, y + 86 + i * 22, ln, 14)
            if c < 2 and not (r == 0 and c == 0):
                s.arrow([(x + bw + 1, y + bh / 2), (x + bw + gx - 2, y + bh / 2)], width=2)
            elif c == 0:  # grid data and job trace are two independent inputs
                s.text(x + bw + gx / 2, y + bh / 2 + 7, "+", 20, "bold", anchor="middle")
        if r < 2:  # wrap to the start of the next row
            xe = left + 2 * (bw + gx) + bw / 2
            ym = y + bh + gy / 2
            s.arrow([(xe, y + bh + 1), (xe, ym), (left + bw / 2, ym), (left + bw / 2, y + bh + gy - 2)], width=2)
    s.text(left, H - 14, "Every stage is a script in the repository: rerunning them reproduces all results exactly.", 12.5, color=MUTED)
    return s


# ------------------------------------------------------------------ export
def browser():
    for p in [r"C:\Program Files\Google\Chrome\Application\chrome.exe",
              r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"]:
        if Path(p).exists():
            return p
    return shutil.which("chrome") or shutil.which("msedge")


def export(name, s: Svg):
    svg_path = FIG / f"{name}.svg"
    svg_path.write_text(s.svg(), encoding="utf-8")
    html = FIG / f"_{name}.html"
    html.write_text(f'<!doctype html><html><head><meta charset="utf-8"><style>@page{{size:{s.w}px {s.h}px;margin:0}}'
                    f'html,body{{margin:0;padding:0}}svg{{display:block}}</style></head><body>{s.svg()}</body></html>',
                    encoding="utf-8")
    b = browser()
    common = [b, "--headless", "--disable-gpu", "--hide-scrollbars", "--no-pdf-header-footer"]
    subprocess.run(common + [f"--print-to-pdf={FIG / (name + '.pdf')}", html.as_uri()], check=True, capture_output=True)
    subprocess.run(common + [f"--screenshot={FIG / (name + '.png')}", f"--window-size={s.w},{s.h}",
                             "--force-device-scale-factor=2.5", html.as_uri()], check=True, capture_output=True)
    html.unlink()
    print("diagram", name)


if __name__ == "__main__":
    export("fig_architecture", architecture())
    export("fig_sequence", sequence())
    export("fig_recas_example", recas_example())
    export("fig_pipeline", pipeline())
