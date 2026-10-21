// Builds slides/RECAS_presentation.pptx from the figures and results of this repository.
// Run from the repository root:  NODE_PATH=<folder with pptxgenjs> node slides/build_slides.js
const path = require("path");
const fs = require("fs");
const pptxgen = require("pptxgenjs");

const ROOT = path.resolve(__dirname, "..");
const FIG = (f) => path.join(ROOT, "figures", f);
const OUT = path.join(ROOT, "slides", "RECAS_presentation.pptx");
const SKILL_THEME = process.env.APPLY_THEME;

const THEME = {
  name: "RECAS Grid",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "1B1F1D", lt1: "FFFFFF", dk2: "123B30", lt2: "EEF3F0",
    accent1: "1E8757", accent2: "E9A31B", accent3: "B4561E",
    accent4: "1D6E8A", accent5: "D08C00", accent6: "8A8A8A",
    hlink: "1D6E8A", folHlink: "6D2E46",
  },
};

// ---- results (read from the CSV so the slides always match the report) ----
const rows = fs.readFileSync(path.join(ROOT, "results", "table_main.csv"), "utf8").trim().split(/\r?\n/).slice(1)
  .map((l) => l.split(","));
const REG = ["Germany", "Great Britain", "France", "California"];
const pol = (p) => rows.filter((r) => r[1].startsWith(p));
const relFifo = (p) => REG.map((g) => {
  const r = pol(p).find((x) => x[0] === g);
  return r[3] === "—" ? 100 : +(100 + parseFloat(r[3])).toFixed(1);
});

const pres = new pptxgen();
pres.layout = "LAYOUT_16x9"; // 10 x 5.625 in
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "RECAS: Renewable- and Carbon-Aware Scheduling in Cloud Data Centers";
pres.author = "Harshit Singh, Phalak Mehta";
const C = pres.SchemeColor;

// ---------------- layouts ----------------
pres.defineSlideMaster({
  title: "TITLE_DARK",
  background: { color: C.text2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 1.25, w: 8.8, h: 1.7, fontFace: THEME.headFontFace,
      fontSize: 34, bold: true, color: C.background1, valign: "bottom", align: "left" }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.6, y: 3.15, w: 8.8, h: 1.6, fontSize: 16,
      color: C.background2, valign: "top", align: "left" }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: C.background1 },
  margin: [0.5, 0.5, 0.5, 0.5],
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.5, y: 0.28, w: 9.0, h: 0.62, fontFace: THEME.headFontFace,
      fontSize: 26, bold: true, color: C.text2, valign: "middle", align: "left", margin: 0 }, text: "" } },
    { text: { text: "RECAS · carbon-aware scheduling in CloudSim Plus", options: { x: 0.5, y: 5.27, w: 6, h: 0.25,
      fontSize: 9, color: C.accent6, margin: 0 } } },
  ],
  slideNumber: { x: 9.1, y: 5.25, w: 0.4, h: 0.28, fontSize: 9, color: C.accent6, align: "right" },
});

const sec = (title) => pres.addSection({ title });
const slideOf = (master, section) => pres.addSlide({ masterName: master, sectionTitle: section });
const card = (s, x, y, w, h, name, fill = C.background2) =>
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, fill: { color: fill }, line: { color: fill }, rectRadius: 0.08, objectName: name });
const badge = (s, x, y, label, color, name) => {
  s.addShape(pres.shapes.OVAL, { x, y, w: 0.5, h: 0.5, fill: { color }, line: { color }, objectName: name });
  s.addText(label, { x, y, w: 0.5, h: 0.5, fontSize: 11, bold: true, color: C.background1, align: "center", valign: "middle",
    margin: 0, isTextBox: true, objectName: name + " label" });
};
const txt = (s, text, opt) => s.addText(text, Object.assign({ isTextBox: true, margin: 0, color: C.text1, fontSize: 14, valign: "top" }, opt));
const img = (s, file, x, y, w, ratio, name) => s.addImage({ path: FIG(file), x, y, w, h: w / ratio, objectName: name, altText: name });

// 1 ---------------- title
sec("Introduction");
let s = slideOf("TITLE_DARK", "Introduction");
s.addText("RECAS: Renewable- and Carbon-Aware Scheduling in Cloud Data Centers", { placeholder: "title" });
s.addText([
  { text: "Shifting deferrable batch jobs into low-carbon hours, evaluated in CloudSim Plus", options: { breakLine: true } },
  { text: " ", options: { breakLine: true, fontSize: 8 } },
  { text: "Harshit Singh  ·  Phalak Mehta", options: { bold: true } },
], { placeholder: "body" });
s.addNotes("Good morning. Our project is about reducing the carbon footprint of cloud data centers without buying new hardware: we change WHEN batch jobs run. We call our scheduler RECAS, a Renewable- and Carbon-Aware Scheduler. I will explain the problem, our design, how we built it in CloudSim Plus, and what the experiments show, including where the idea does not work.");

// 2 ---------------- motivation
s = slideOf("CONTENT", "Introduction");
s.addText("Waiting 12 hours cuts this job's CO₂ by 38 %", { placeholder: "title" });
img(s, "fig_motivation.png", 0.5, 1.15, 5.3, 997 / 508, "Motivation chart");
txt(s, "California, 9–11 June 2020 (real data)", { x: 0.5, y: 4.0, w: 5.3, h: 0.3, fontSize: 11, color: C.accent6 });
const stats = [
  ["≈1.5 %", "of world electricity used by data centers in 2024 (IEA)"],
  ["149 g/kWh", "average daily swing of grid carbon intensity, California 2020"],
  ["0 kWh", "extra energy needed to move a job: only the gCO₂ per kWh changes"],
];
stats.forEach(([big, small], i) => {
  const y = 1.15 + i * 1.3;
  card(s, 6.15, y, 3.35, 1.12, "Stat card " + (i + 1));
  txt(s, big, { x: 6.35, y: y + 0.1, w: 3.0, h: 0.5, fontSize: 26, bold: true, color: C.accent1, fontFace: THEME.headFontFace });
  txt(s, small, { x: 6.35, y: y + 0.58, w: 3.0, h: 0.48, fontSize: 12, color: C.text1 });
});
s.addNotes("The black line is real grid carbon intensity in California. A 3-hour job that arrives at 8 PM runs on the evening peak, shown in red. If its deadline is 24 hours later, it can wait until the next midday, when solar power makes the grid much cleaner, shown in green. The energy is identical; only grams of CO2 per kWh change. Data centers already use about 1.5 percent of world electricity, so this matters.");

// 3 ---------------- gap
s = slideOf("CONTENT", "Introduction");
s.addText("What is missing in carbon-aware scheduling today", { placeholder: "title" });
const gaps = [
  ["CI", C.accent3, "Grid signal only", "Shifting by grid carbon intensity alone sends every job to the same clean hours."],
  ["PV", C.accent2, "Solar ignored", "A data center's own solar is free, but it is used up once earlier jobs take it."],
  ["CAP", C.accent4, "Capacity ignored", "Jobs that pile into one window queue up and push urgent jobs past their deadline."],
];
gaps.forEach(([b, col, head, body], i) => {
  const x = 0.5 + i * 3.05;
  card(s, x, 1.15, 2.85, 2.2, "Gap card " + (i + 1));
  badge(s, x + 0.2, 1.33, b, col, "Gap badge " + (i + 1));
  txt(s, head, { x: x + 0.85, y: 1.38, w: 1.9, h: 0.42, fontSize: 16, bold: true, color: C.text2 });
  txt(s, body, { x: x + 0.2, y: 2.0, w: 2.5, h: 1.25, fontSize: 14 });
});
txt(s, "Research questions", { x: 0.5, y: 3.6, w: 9, h: 0.35, fontSize: 16, bold: true, color: C.text2 });
txt(s, [
  { text: "RQ1  How much carbon does temporal shifting save, and at what delay?", options: { breakLine: true } },
  { text: "RQ2  How do savings depend on the region, slack, load and solar size?", options: { breakLine: true } },
  { text: "RQ3  Can one scheduler use grid CI, on-site solar and capacity together, and stay robust to forecast errors?" },
], { x: 0.5, y: 3.98, w: 9, h: 1.15, fontSize: 14, paraSpaceAfter: 4 });
s.addNotes("Existing temporal-shifting work mostly uses the grid carbon intensity alone. When many jobs follow the same forecast, they all move to the same hours. That causes three problems: herding, ignoring the data center's own solar, and overloading capacity so urgent jobs miss deadlines. Classic green data-center schedulers handle solar but not grid carbon. And this direction is rare in CloudSim student work. These gaps lead to our three research questions.");

// 4 ---------------- related work
s = slideOf("CONTENT", "Introduction");
s.addText("Related work: at most two of three signals", { placeholder: "title" });
const head = (t) => ({ text: t, options: { bold: true, color: C.background1, fill: { color: C.text2 } } });
const rw = [
  ["Beloglazov et al. 2012", "energy only (consolidation)", "yes", "CloudSim"],
  ["GreenSlot / GreenHadoop 2011–12", "on-site solar", "yes", "prototype"],
  ["Liu et al. 2012", "renewables + cooling", "yes", "trace optimization"],
  ["Wiesner et al. 2021", "grid CI forecast", "per job", "trace simulation"],
  ["Google CICS 2023", "grid CI forecast", "cluster", "production"],
  ["CarbonScaler 2023", "grid CI", "elastic", "prototype"],
  ["RECAS (ours)", "grid CI + on-site solar", "per 15-min slot", "CloudSim Plus"],
];
s.addTable([[head("Work"), head("Signal used"), head("Capacity"), head("Evaluation")]].concat(
  rw.map((r, i) => r.map((c) => ({ text: c, options: { bold: i === rw.length - 1, color: i === rw.length - 1 ? C.accent1 : C.text1,
    fill: { color: i % 2 ? C.background2 : C.background1 } } })))),
  { x: 0.5, y: 1.1, w: 9, colW: [2.9, 2.6, 1.6, 1.9], fontSize: 13, rowH: 0.42, border: { type: "none" }, valign: "middle", objectName: "Related work table" });
s.addNotes("Energy-aware CloudSim work such as Beloglazov consolidates VMs but treats every kilowatt-hour as equal. GreenSlot and GreenHadoop use on-site solar. Wiesner et al. and Google's CICS use grid carbon intensity. Sukprasert et al., not in the table, show the limits of shifting. RECAS combines grid carbon intensity, on-site solar and capacity in one scheduler, in an open CloudSim Plus implementation.");

// 5 ---------------- RECAS idea
sec("Design");
s = slideOf("CONTENT", "Design");
s.addText("RECAS: start where extra grid carbon is lowest", { placeholder: "title" });
img(s, "fig_recas_example.png", 0.6, 1.0, 8.8, 2500 / 1075, "RECAS worked example");
txt(s, [
  { text: "cost(s) = Σ ΔGrid energy × forecast CI", options: { bold: true, color: C.text2 } },
  { text: "   ·   unused solar makes a slot free   ·   slots above 90 % of cores are skipped" },
], { x: 0.6, y: 4.88, w: 8.8, h: 0.3, fontSize: 13 });
s.addNotes("This is the key idea, with illustrative numbers. Panel 1: grid-greedy picks the lowest carbon-intensity window, around noon. Panel 2: but earlier jobs have already used the noon solar. Panel 3: RECAS computes the job's marginal carbon for every possible start, meaning how much extra grid energy the data center would draw because of this job, times the forecast carbon intensity. Where unused solar remains, the cost is almost zero, so RECAS starts the job there. It also skips slots that would use more than 90 percent of cores, keeping headroom for urgent jobs.");

// 6 ---------------- architecture
s = slideOf("CONTENT", "Design");
s.addText("System architecture", { placeholder: "title" });
img(s, "fig_architecture.png", 0.4, 1.0, 6.0, 2500 / 1725, "Architecture diagram");
const steps = [
  ["1", "Signal & workload", "real 2020 CI + solar, Poisson job stream"],
  ["2", "Planning", "policy picks start time from forecasts"],
  ["3", "Execution", "CloudSim Plus runs the jobs on hosts"],
  ["4", "Measurement", "meter charges actual CI per interval"],
];
steps.forEach(([n, h, b], i) => {
  const y = 1.05 + i * 1.03;
  badge(s, 6.9, y, n, C.accent4, "Step badge " + n);
  txt(s, h, { x: 7.5, y: y - 0.02, w: 2.1, h: 0.32, fontSize: 14, bold: true, color: C.text2 });
  txt(s, b, { x: 7.5, y: y + 0.3, w: 2.1, h: 0.62, fontSize: 12 });
});
s.addNotes("The architecture has four parts. One: real 2020 carbon-intensity and solar data for Germany, Great Britain, France and California, plus a synthetic workload. Two: the scheduler, which only sees forecasts, dashed arrows, and decides a start time for each job in arrival order. Three: CloudSim Plus executes the jobs through our CarbonAwareBroker on hosts with a linear power model. Four: the CarbonMeter charges the actual carbon intensity, so forecast errors show up in the results. ExperimentRunner repeats this 1,180 times.");

// 7 ---------------- implementation
s = slideOf("CONTENT", "Design");
s.addText("How it runs inside CloudSim Plus", { placeholder: "title" });
img(s, "fig_sequence.png", 0.4, 1.05, 5.7, 2500 / 1400, "Sequence diagram");
const impl = [
  ["CarbonAwareBroker", "extends DatacenterBrokerSimple; releases each job at its start time, first-fit placement, queue when full"],
  ["CarbonMeter", "on every start/finish: power × PUE − solar, × CI, split per hour"],
  ["ExperimentRunner", "1,180 runs in parallel in 180 s on a laptop"],
];
impl.forEach(([h, b], i) => {
  const y = 1.05 + i * 1.3;
  card(s, 6.35, y, 3.15, 1.15, "Implementation card " + (i + 1));
  txt(s, h, { x: 6.5, y: y + 0.1, w: 2.9, h: 0.3, fontSize: 14, bold: true, color: C.accent4 });
  txt(s, b, { x: 6.5, y: y + 0.42, w: 2.9, h: 0.7, fontSize: 12 });
});
s.addNotes("Inside CloudSim Plus, our broker schedules a custom JOB_RELEASE event at each planned start. When it fires, the job is placed on the first host with enough free cores; if none, it waits in a queue that is retried whenever a job finishes. Each job is a Cloudlet. The Cloudlet start and finish events drive the CarbonMeter, which integrates power times PUE, subtracts solar, and multiplies by carbon intensity. The whole study, 1,180 week-long simulations, runs in three minutes.");

// 8 ---------------- setup
sec("Evaluation");
s = slideOf("CONTENT", "Evaluation");
s.addText("Experimental setup", { placeholder: "title" });
img(s, "fig_ci_week.png", 0.4, 1.0, 5.6, 1847 / 781, "Carbon intensity of four regions");
txt(s, "One week of June 2020: France is flat and clean, California swings with the sun", { x: 0.4, y: 3.42, w: 5.6, h: 0.5, fontSize: 11, color: C.accent6 });
const params = [
  ["Data center", "10 hosts × 32 cores, 140–350 W, sleep 10 W, PUE 1.2"],
  ["On-site solar", "peak = 50 % of IT peak power"],
  ["Workload", "≈ 4,990 jobs per week, 50 % load, 60 % deferrable, 12 h slack"],
  ["Policies", "FIFO · Energy-aware · Grid-greedy · RECAS"],
  ["Runs", "10 random weeks of 2020 × 4 regions; sweeps of slack, σ, load, PV"],
];
params.forEach(([k, v], i) => {
  const y = 1.0 + i * 0.83;
  txt(s, k, { x: 6.3, y, w: 3.2, h: 0.28, fontSize: 12, bold: true, color: C.accent1 });
  txt(s, v, { x: 6.3, y: y + 0.28, w: 3.2, h: 0.5, fontSize: 12 });
});
txt(s, [
  { text: "Baseline chain: ", options: { bold: true } },
  { text: "FIFO → Energy-aware isolates consolidation; Energy-aware → Grid-greedy isolates shifting; Grid-greedy → RECAS isolates solar + capacity awareness" },
], { x: 0.4, y: 4.05, w: 5.6, h: 0.95, fontSize: 13 });
s.addNotes("We use real hourly carbon-intensity and solar data from 2020 for four regions with very different grids. France is nuclear, so it is clean and flat; California has the strongest solar cycle. Each run uses a random week, and all policies see the same week and jobs. The four policies are chained so that each step isolates one effect: consolidation, then temporal shifting, then solar and capacity awareness.");

// 9 ---------------- main results (native chart)
s = slideOf("CONTENT", "Evaluation");
s.addText("Same savings as greedy, 8× fewer missed deadlines", { placeholder: "title" });
s.addChart(pres.charts.BAR, [
  { name: "FIFO", labels: REG, values: relFifo("FIFO") },
  { name: "Energy-aware", labels: REG, values: relFifo("Energy-aware") },
  { name: "Grid-greedy", labels: REG, values: relFifo("Grid-greedy") },
  { name: "RECAS", labels: REG, values: relFifo("RECAS") },
], {
  x: 0.4, y: 1.0, w: 5.9, h: 4.1, barDir: "col", barGrouping: "clustered", barGapWidthPct: 60,
  chartColors: ["8A8A8A", "3A6DB5", "D08C00", "1E8757"],
  showTitle: true, title: "Carbon emissions, % of FIFO (mean of 10 weeks)", titleFontSize: 12, titleColor: "1B1F1D", titleFontFace: "+mn-lt",
  showValue: true, dataLabelPosition: "outEnd", dataLabelFontSize: 8, dataLabelColor: "5B6460", dataLabelFormatCode: "0",
  dataLabelFontFace: "+mn-lt",
  valAxisMinVal: 0, valAxisMaxVal: 110, valAxisLabelFontSize: 10, catAxisLabelFontSize: 11,
  valAxisLabelColor: "5B6460", catAxisLabelColor: "1B1F1D", valAxisLabelFontFace: "+mn-lt", catAxisLabelFontFace: "+mn-lt",
  valGridLine: { color: "E3E7E5", size: 0.5 }, catGridLine: { style: "none" },
  showLegend: true, legendPos: "b", legendFontSize: 10, legendFontFace: "+mn-lt", objectName: "Carbon chart",
});
const callouts = [
  ["−35 %", "carbon vs FIFO in California (−12 % vs energy-aware)"],
  ["5.8 % → 0.7 %", "jobs missing their deadline: greedy vs RECAS"],
  ["11.4 % → 1.3 %", "urgent jobs missing their deadline"],
];
callouts.forEach(([big, small], i) => {
  const y = 1.05 + i * 1.37;
  card(s, 6.55, y, 2.95, 1.2, "Result card " + (i + 1));
  txt(s, big, { x: 6.7, y: y + 0.1, w: 2.7, h: 0.5, fontSize: 24, bold: true, color: i ? C.accent4 : C.accent1, fontFace: THEME.headFontFace });
  txt(s, small, { x: 6.7, y: y + 0.62, w: 2.7, h: 0.52, fontSize: 12 });
});
s.addNotes("Main result over 10 random weeks. Consolidation and sleeping hosts alone, the blue bars, cut carbon by about 25 percent everywhere; that is the biggest single step. Temporal shifting adds 12 percent in California, 6 in Germany, 3 in Britain and almost nothing in France, following how much the grid swings each day. RECAS and greedy save the same carbon, within 0.7 percent, but greedy misses 5.8 percent of deadlines and 11 percent of urgent jobs, while RECAS misses 0.7 and 1.3 percent: about eight times fewer.");

// 10 ---------------- timeline
s = slideOf("CONTENT", "Evaluation");
s.addText("Greedy shifting herds jobs into the same hours", { placeholder: "title" });
img(s, "fig_timeline_CA.png", 0.75, 1.0, 8.5, 1960 / 850, "Simulated week in California");
txt(s, "Greedy (dashed) fills all 320 cores each afternoon; RECAS plans up to 90 %.",
  { x: 0.75, y: 4.75, w: 8.5, h: 0.35, fontSize: 13, color: C.text1 });
s.addNotes("This is one simulated week in California. Top: grid carbon intensity and our solar output. Bottom: busy cores. Without shifting, the blue line follows job arrivals. Both carbon-aware policies move load into the solar hours. But greedy, the dashed line, hits the full 320 cores for hours every day, so jobs queue and urgent jobs are delayed. RECAS plans only up to 90 percent and spreads the rest into the next-best hours.");

// 11 ---------------- sensitivity
s = slideOf("CONTENT", "Evaluation");
s.addText("When does shifting pay off?", { placeholder: "title" });
img(s, "fig_sensitivity.png", 0.5, 0.98, 9.0, 2129 / 634, "Sensitivity analysis");
const sens = [
  ["Slack", "≥ 8 h needed; with 2–4 h shifting can even raise CO₂"],
  ["Forecast error", "σ = 0.3 erases most gains; RECAS degrades more slowly"],
  ["Load", "at 85 % load RECAS misses 13 % of deadlines, greedy 23 %"],
  ["Solar size", "large PV: RECAS wins everywhere, France +3.8 % vs −8.5 %"],
];
sens.forEach(([h, b], i) => {
  const x = 0.5 + i * 2.28;
  card(s, x, 3.82, 2.12, 1.3, "Sensitivity card " + (i + 1));
  txt(s, h, { x: x + 0.13, y: 3.9, w: 1.9, h: 0.3, fontSize: 14, bold: true, color: C.text2 });
  txt(s, b, { x: x + 0.13, y: 4.22, w: 1.9, h: 0.85, fontSize: 12 });
});
s.addNotes("We varied one factor at a time; the y-axis is carbon saved compared with the energy-aware baseline. Slack: you need at least about 8 hours of flexibility; with 2 to 4 hours, shifting can increase carbon because concentrated load packs less efficiently. Forecast error: with 30 percent noise most gains disappear, but RECAS degrades more slowly. Load: at high load there is less room in clean hours, and capacity awareness matters most. Solar size: with large on-site solar RECAS beats greedy in every region; in France greedy even becomes worse than not shifting.");

// 12 ---------------- takeaways
sec("Conclusion");
s = slideOf("CONTENT", "Conclusion");
s.addText("Takeaways and limitations", { placeholder: "title" });
card(s, 0.5, 1.05, 4.4, 4.0, "Takeaways card");
s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 5.1, y: 1.05, w: 4.4, h: 4.0, fill: { color: C.background1 }, line: { color: "D3DCD7", width: 1 }, rectRadius: 0.08, objectName: "Limitations border" });
txt(s, "Takeaways", { x: 0.7, y: 1.2, w: 4.0, h: 0.35, fontSize: 16, bold: true, color: C.accent1 });
txt(s, [
  { text: "Energy efficiency first: consolidation + sleep gives −25 %", options: { bullet: true, breakLine: true } },
  { text: "Shifting adds 3–12 % where the grid has a daily cycle, ~0 % on flat grids", options: { bullet: true, breakLine: true } },
  { text: "Grid-CI-only shifting herds jobs; capacity awareness keeps savings with 8× fewer misses", options: { bullet: true, breakLine: true } },
  { text: "With on-site solar, marginal grid draw is the right signal", options: { bullet: true } },
], { x: 0.7, y: 1.65, w: 4.0, h: 3.3, fontSize: 14, paraSpaceAfter: 8, valign: "top" });
txt(s, "Limitations", { x: 5.3, y: 1.2, w: 4.0, h: 0.35, fontSize: 16, bold: true, color: C.accent3 });
txt(s, [
  { text: "Simulation of 10 hosts with a synthetic Poisson workload", options: { bullet: true, breakLine: true } },
  { text: "No host wake-up delay, network, batteries or embodied carbon", options: { bullet: true, breakLine: true } },
  { text: "Jobs cannot pause and resume; no spatial shifting", options: { bullet: true, breakLine: true } },
  { text: "Average (not marginal) CI; forecast noise is i.i.d. per hour", options: { bullet: true } },
], { x: 5.3, y: 1.65, w: 4.0, h: 3.3, fontSize: 14, paraSpaceAfter: 8, valign: "top" });
s.addNotes("Four takeaways. First, energy efficiency still comes first. Second, temporal shifting only pays off where the grid has a strong daily cycle. Third, shifting by grid carbon alone creates herding; adding capacity awareness keeps the savings with far fewer missed deadlines. Fourth, with on-site solar the right signal is the marginal grid draw. Our limitations: it is a simulation with a synthetic workload, and we do not model wake-up delays, batteries, embodied carbon, pause-and-resume or moving jobs between regions.");

// 13 ---------------- conclusion
s = slideOf("TITLE_DARK", "Conclusion");
s.addText("Same carbon savings as greedy shifting, 8× fewer missed deadlines", { placeholder: "title" });
s.addText([
  { text: "Future work: adaptive headroom · realistic forecasts · pause-and-resume jobs · batteries · spatial shifting", options: { breakLine: true } },
  { text: " ", options: { breakLine: true, fontSize: 8 } },
  { text: "Code, data and results: {GitHub link}", options: { breakLine: true } },
  { text: "Thank you. Questions?", options: { bold: true } },
], { placeholder: "body" });
s.addNotes("To conclude: RECAS cuts emissions by 27 to 35 percent compared with FIFO and by up to 12 percent compared with an energy-aware baseline, matches the savings of greedy carbon-aware shifting, and misses about eight times fewer deadlines. Future work: adapt the headroom to load, use realistic forecast models, allow jobs to pause and resume, add batteries, and combine time and location shifting. Thank you; we are happy to take questions.");

(async () => {
  await pres.writeFile({ fileName: OUT });
  if (SKILL_THEME) {
    const { applyTheme } = require(SKILL_THEME);
    await applyTheme(OUT, THEME);
  }
  console.log("written", OUT);
})();
