"""
Draws the design diagrams of the report as SVG, then converts them to PDF (report) and PNG (slides)
with headless Chrome/Edge.

    python analysis/diagrams.py
"""
from pathlib import Path
import shutil
import subprocess
import numpy as np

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
    s.box(20, 330, 270, 118, "ours", "WorkloadGenerator",
          ["Poisson arrivals over 7 days", "≈ 4,900 jobs at 50 % load", "cores 1/2/4/8, runtime 15 min – 12 h",
           "60 % deferrable: deadline + 12 h slack", "40 % urgent: must start within 15 min"])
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
    s.text(200, 656, "E4 load 30–85 %   ·   E5 on-site PV 0–100 %   →   1,180 runs, each a fresh Config + CloudSimPlus instance", 12)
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


# ------------------------------------------------------------------ 3. how RECAS chooses (illustrative)
def recas_example():
    """Small worked example with made-up numbers: 24 one-hour slots, PV 1.75 kW peak."""
    hrs = np.arange(24)
    ci = 330 - 190 * np.clip(np.sin(np.pi * (hrs + 0.5 - 6) / 13), 0, None) + 50 * np.exp(-((hrs + 0.5 - 19.5) ** 2) / 4)
    solar = 3.0 * np.clip(np.sin(np.pi * (hrs + 0.5 - 6) / 13), 0, None)
    planned = 1.6 + 1.7 * np.exp(-((hrs + 0.5 - 11.5) ** 2) / 3)       # kW already promised around noon
    job_kw, a, L, d = 0.6, 6, 3, 24
    def marginal(s):
        return sum((max(0, planned[k] + job_kw - solar[k]) - max(0, planned[k] - solar[k])) * ci[k] for k in range(s, s + L))
    starts = range(a, d - L + 1)
    cost = np.array([marginal(s) for s in starts])
    greedy = a + int(np.argmin([ci[s:s + L].sum() for s in starts]))
    recas = a + int(np.argmin(cost))

    W, H = 1000, 430
    s = Svg(W, H)
    ml, mr = 90, 20
    X = lambda h: ml + h * (W - ml - mr) / 24
    bw = (W - ml - mr) / 24

    # panel 1: CI
    top, ph = 30, 90
    s.text(ml, top - 10, "(1) forecast grid CI, gCO₂/kWh", 12, "bold")
    for k in hrs:
        hgt = ci[k] / 400 * ph
        s.add(f'<rect x="{X(k)+1:.1f}" y="{top+ph-hgt:.1f}" width="{bw-2:.1f}" height="{hgt:.1f}" fill="{DIRTY if ci[k] > 250 else CLEAN}" opacity="0.75"/>')
    s.add(f'<rect x="{X(greedy):.1f}" y="{top-2}" width="{L*bw:.1f}" height="{ph+4}" fill="none" stroke="{SUN}" stroke-width="2.2" stroke-dasharray="6 3"/>')
    s.text(X(greedy) + L * bw / 2, top + ph + 16, "grid-greedy picks the lowest CI", 11, anchor="middle", color="#9a6a00")

    # panel 2: power vs solar
    top2 = 170
    s.text(ml, top2 - 10, "(2) planned facility power (grey) vs on-site solar forecast (yellow), kW", 12, "bold")
    sc = ph / 3.2
    pts_s = " ".join(f"{X(k)+bw/2:.1f},{top2+ph-solar[k]*sc:.1f}" for k in hrs)
    for k in hrs:
        hgt = planned[k] * sc
        s.add(f'<rect x="{X(k)+1:.1f}" y="{top2+ph-hgt:.1f}" width="{bw-2:.1f}" height="{hgt:.1f}" fill="#c9cecb"/>')
        spare = max(0, solar[k] - planned[k])
        if spare > 0:
            s.add(f'<rect x="{X(k)+1:.1f}" y="{top2+ph-solar[k]*sc:.1f}" width="{bw-2:.1f}" height="{spare*sc:.1f}" fill="{SUN}" opacity="0.35"/>')
    s.add(f'<polyline points="{pts_s}" fill="none" stroke="{SUN}" stroke-width="2.4"/>')
    s.text(X(16.2), top2 + 22, "unused solar = free, carbon-free energy", 11, color="#9a6a00")
    s.text(X(10.2), top2 + 22, "noon solar already used", 11, anchor="middle", color=MUTED)

    # panel 3: marginal cost
    top3 = 310
    s.text(ml, top3 - 10, "(3) RECAS marginal carbon of the new job (0.6 kW, 3 h) for each start s, gCO₂", 12, "bold")
    mx = cost.max()
    for i, sst in enumerate(starts):
        hgt = max(2, cost[i] / mx * ph)
        col = CLEAN if sst == recas else ACC
        s.add(f'<rect x="{X(sst)+1:.1f}" y="{top3+ph-hgt:.1f}" width="{bw-2:.1f}" height="{hgt:.1f}" fill="{col}" opacity="{1 if sst == recas else 0.45}"/>')
    s.add(f'<polygon points="{X(recas)+bw/2-7:.1f},{top3+ph-14} {X(recas)+bw/2+7:.1f},{top3+ph-14} {X(recas)+bw/2:.1f},{top3+ph-4}" fill="{CLEAN}"/>')
    s.text(X(recas) + bw / 2, top3 + ph - 62, "RECAS starts here (cost ≈ 0)", 11.5, "bold", anchor="middle", color=CLEAN)
    s.add(f'<line x1="{X(recas)+bw/2:.1f}" y1="{top3+ph-56}" x2="{X(recas)+bw/2:.1f}" y2="{top3+ph-16}" stroke="{CLEAN}" stroke-width="1.2"/>')
    gh = max(2, cost[greedy - a] / mx * ph)
    s.add(f'<rect x="{X(greedy):.1f}" y="{top3+ph-gh-3:.1f}" width="{bw:.1f}" height="{gh+3:.1f}" fill="none" stroke="{SUN}" stroke-width="2" stroke-dasharray="4 2"/>')
    s.text(X(greedy) + bw / 2, top3 + ph - gh - 10, "greedy", 11, anchor="middle", color="#9a6a00")
    for k in range(0, 25, 3):
        s.text(X(k), H - 6, f"{k:02d}:00", 10.5, anchor="middle", color=MUTED)
    s.add(f'<line x1="{X(a)}" y1="{top3+ph+2}" x2="{X(d)}" y2="{top3+ph+2}" stroke="{INK}" stroke-width="1"/>')
    s.text(X(a), top3 + ph + 15, "arrival", 10.5, anchor="middle")
    s.text(X(d) - 4, top3 + ph + 15, "deadline", 10.5, anchor="end")
    s.text(12, 85, "where is it", 11, color=MUTED)
    s.text(12, 99, "clean?", 11, color=MUTED)
    s.text(12, 225, "how much", 11, color=MUTED)
    s.text(12, 239, "solar is left?", 11, color=MUTED)
    s.text(12, 365, "extra grid", 11, color=MUTED)
    s.text(12, 379, "carbon", 11, color=MUTED)
    print(f"recas example: greedy start {greedy}:00, RECAS start {recas}:00")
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
