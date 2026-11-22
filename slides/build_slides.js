// Builds slides/RECAS_presentation.pptx from the figures and results of this repository.
// Every number on the slides is read from results/numbers.json and results/table_main.csv.
// Run from the repository root:  NODE_PATH=<folder with pptxgenjs> node slides/build_slides.js
const path = require("path");
const fs = require("fs");
const pptxgen = require("pptxgenjs");

const ROOT = path.resolve(__dirname, "..");
const FIG = (f) => path.join(ROOT, "figures", f);
const OUT = path.join(ROOT, "slides", "RECAS_presentation.pptx");
const SKILL_THEME = process.env.APPLY_THEME;
const N = JSON.parse(fs.readFileSync(path.join(ROOT, "results", "numbers.json"), "utf8"));
const neg = (v) => (String(v).startsWith("-") ? "−" + String(v).slice(1) : String(v));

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

// ---- results table (same file the report uses) ----
const rows = fs.readFileSync(path.join(ROOT, "results", "table_main.csv"), "utf8").trim().split(/\r?\n/).slice(1)
  .map((l) => l.split(","));
const REG = ["Germany", "Great Britain", "France", "California"];
const pol = (p) => rows.filter((r) => r[1].startsWith(p));
const relFifo = (p) => REG.map((g) => {
  const r = pol(p).find((x) => x[0] === g);
  return r[3] === "—" ? 100 : +(100 + parseFloat(r[3])).toFixed(1);
});
// width / height of a PNG, read from its header
const ratio = (file) => {
  const b = fs.readFileSync(FIG(file));
  return b.readUInt32BE(16) / b.readUInt32BE(20);
};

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
const img = (s, file, x, y, w, name) => s.addImage({ path: FIG(file), x, y, w, h: w / ratio(file), objectName: name, altText: name });

// 1 ---------------- title
sec("Introduction");
let s = slideOf("TITLE_DARK", "Introduction");
s.addText("RECAS: Renewable- and Carbon-Aware Scheduling in Cloud Data Centers", { placeholder: "title" });
s.addText([
  { text: "Shifting deferrable batch jobs into low-carbon hours, evaluated in CloudSim Plus with real grid data and real Alibaba jobs", options: { breakLine: true } },
  { text: " ", options: { breakLine: true, fontSize: 8 } },
  { text: "Harshit Singh  ·  Phalak Mehta", options: { bold: true, breakLine: true } },
  { text: "Department of Mathematics and Data Science, IIIT Sri City", options: { fontSize: 14 } },
], { placeholder: "body" });
s.addNotes("Good morning. Our project is about reducing the carbon footprint of cloud data centers without buying new hardware: we change WHEN batch jobs run. We call our scheduler RECAS, a Renewable- and Carbon-Aware Scheduler. Everything we show uses real data: real 2020 grid carbon intensity for four regions and real batch jobs from Alibaba's production cluster. I will explain the problem, our design, how we built it in CloudSim Plus, the results, and where the idea does not work.");

// 2 ---------------- motivation
s = slideOf("CONTENT", "Introduction");
s.addText(`Waiting ${N.mot_wait_h} hours cuts this job's CO₂ by ${N.mot_red_pct} %`, { placeholder: "title" });
img(s, "fig_motivation.png", 0.5, 1.15, 5.3, "Motivation chart");
txt(s, "California, 9–11 June 2020 (real data)", { x: 0.5, y: 4.0, w: 5.3, h: 0.3, fontSize: 11, color: C.accent6 });
const stats = [
  ["≈1.5 %", "of world electricity used by data centers in 2024 (IEA)"],
  [`${N.ci_range_CA} g/kWh`, "average daily swing of grid carbon intensity, California 2020"],
  ["Same kWh", "a shifted job uses the same energy: only the gCO₂ per kWh changes"],
];
stats.forEach(([big, small], i) => {
  const y = 1.15 + i * 1.3;
  card(s, 6.15, y, 3.35, 1.12, "Stat card " + (i + 1));
  txt(s, big, { x: 6.35, y: y + 0.1, w: 3.0, h: 0.5, fontSize: 26, bold: true, color: C.accent1, fontFace: THEME.headFontFace });
  txt(s, small, { x: 6.35, y: y + 0.58, w: 3.0, h: 0.48, fontSize: 12, color: C.text1 });
});
s.addNotes(`The black line is real grid carbon intensity in California. A 3-hour job that arrives at 8 PM runs on the evening peak at ${N.mot_now} grams per kWh, shown in red. If its deadline is 24 hours later, it can wait ${N.mot_wait_h} hours until the next midday, when solar power brings the grid down to ${N.mot_later} grams, shown in green: ${N.mot_red_pct} percent less CO2. The energy is identical; only grams of CO2 per kWh change. Data centers already use about 1.5 percent of world electricity, so this matters.`);

// 4 ---------------- related work
s = slideOf("CONTENT", "Introduction");
s.addText("Related work: at most two of three signals", { placeholder: "title" });
const head = (t) => ({ text: t, options: { bold: true, color: C.background1, fill: { color: C.text2 } } });
const rw = [
  ["Beloglazov et al. 2012", "energy only (consolidation)", "yes", "CloudSim"],
  ["GreenSlot / GreenHadoop 2011–12", "on-site solar", "yes", "prototype"],
  ["Liu et al. 2012", "renewables + cooling", "yes", "trace optimization"],
  ["Wiesner et al. 2021", "grid CI forecast", "not modelled", "trace simulation"],
  ["Google CICS 2023", "grid CI forecast", "cluster", "production"],
  ["CarbonScaler 2023", "grid CI", "elastic", "prototype"],
  ["RECAS (ours)", "grid CI + on-site solar", "per 15-min slot", "CloudSim Plus"],
];
s.addTable([[head("Work"), head("Signal used"), head("Capacity"), head("Evaluation")]].concat(
  rw.map((r, i) => r.map((c) => ({ text: c, options: { bold: i === rw.length - 1, color: i === rw.length - 1 ? C.accent1 : C.text1,
    fill: { color: i % 2 ? C.background2 : C.background1 } } })))),
  { x: 0.5, y: 1.1, w: 9, colW: [2.9, 2.6, 1.6, 1.9], fontSize: 13, rowH: 0.42, border: { type: "none" }, valign: "middle", objectName: "Related work table" });
s.addNotes("Energy-aware CloudSim work such as Beloglazov consolidates VMs but treats every kilowatt-hour as equal. GreenSlot and GreenHadoop use on-site solar. Wiesner et al. and Google's CICS use grid carbon intensity. Sukprasert et al., not in the table, show the limits of shifting. RECAS combines grid carbon intensity, on-site solar and capacity in one scheduler, in an open CloudSim Plus implementation.");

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
  txt(s, head, { x: x + 0.85, y: 1.42, w: 1.9, h: 0.42, fontSize: 16, bold: true, color: C.text2 });
  txt(s, body, { x: x + 0.2, y: 2.0, w: 2.5, h: 1.25, fontSize: 14 });
});
txt(s, "Research questions", { x: 0.5, y: 3.6, w: 9, h: 0.35, fontSize: 16, bold: true, color: C.text2 });
txt(s, [
  { text: "RQ1  How much carbon does temporal shifting save, and at what delay?", options: { breakLine: true } },
  { text: "RQ2  How do savings depend on the region, slack, load and solar size?", options: { breakLine: true } },
  { text: "RQ3  Can one scheduler use grid CI, on-site solar and capacity together, and stay robust to forecast errors?" },
], { x: 0.5, y: 3.98, w: 9, h: 1.15, fontSize: 14, paraSpaceAfter: 4 });
s.addNotes("Existing temporal-shifting work mostly uses the grid carbon intensity alone. When many jobs follow the same forecast, they all move to the same hours. That causes three problems: herding, ignoring the data center's own solar, and overloading capacity so urgent jobs miss deadlines. Classic green data-center schedulers handle solar but not grid carbon. These gaps lead to our three research questions.");

// ---------------- RECAS step by step
sec("Design");
s = slideOf("CONTENT", "Design");
s.addText("How RECAS decides, step by step", { placeholder: "title" });
const flow = [
  ["1", "Job arrives", "Urgent job: start now. Deferrable job: go to step 2."],
  ["2", "List the options", "Every start time, 15 minutes apart, up to the latest start that still meets the deadline."],
  ["3", "Cost each", "Extra grid energy this job would cause × forecast CI. Skip slots above 90 % of cores."],
  ["4", "Pick one", "Choose the cheapest start (earliest if tied) and write the job's cores into the calendar."],
];
flow.forEach(([n, h, b], i) => {
  const x = 0.5 + i * 2.3;
  card(s, x, 1.1, 2.1, 2.25, "Step card " + n);
  badge(s, x + 0.15, 1.25, n, C.accent4, "Flow badge " + n);
  txt(s, h, { x: x + 0.75, y: 1.33, w: 1.3, h: 0.4, fontSize: 14, bold: true, color: C.text2 });
  txt(s, b, { x: x + 0.15, y: 1.92, w: 1.8, h: 1.35, fontSize: 12 });
  if (i < 3) s.addShape(pres.shapes.LINE, { x: x + 2.1, y: 2.22, w: 0.2, h: 0, line: { color: C.text1, width: 1.5, endArrowType: "triangle" }, objectName: "Flow arrow " + n });
});
card(s, 0.5, 3.6, 4.4, 1.45, "Greedy question card", C.background1);
s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.5, y: 3.6, w: 4.4, h: 1.45, fill: { color: C.background1 }, line: { color: "D3DCD7", width: 1 }, rectRadius: 0.08, objectName: "Greedy question border" });
txt(s, "Grid-greedy asks", { x: 0.7, y: 3.72, w: 4.0, h: 0.3, fontSize: 12, bold: true, color: C.accent5 });
txt(s, "\"When is the grid cleanest?\"", { x: 0.7, y: 4.02, w: 4.0, h: 0.4, fontSize: 16, bold: true, fontFace: THEME.headFontFace });
txt(s, "Same answer for every job, so they all pile into the same hours.", { x: 0.7, y: 4.5, w: 4.0, h: 0.5, fontSize: 12 });
card(s, 5.1, 3.6, 4.4, 1.45, "RECAS question card");
txt(s, "RECAS asks", { x: 5.3, y: 3.72, w: 4.0, h: 0.3, fontSize: 12, bold: true, color: C.accent1 });
txt(s, "\"When does this job add least carbon?\"", { x: 5.3, y: 4.02, w: 4.1, h: 0.4, fontSize: 16, bold: true, fontFace: THEME.headFontFace });
txt(s, "The answer changes as solar and cores get used up, so jobs spread out.", { x: 5.3, y: 4.5, w: 4.0, h: 0.5, fontSize: 12 });
s.addNotes("RECAS handles each job when it arrives. Step one: an urgent job starts immediately. Step two: for a deferrable job, RECAS lists every possible start time, 15 minutes apart, up to the latest start that still meets the deadline. Step three: for each option it computes the marginal carbon: the extra grid energy the data center would draw because of this job, multiplied by the forecast carbon intensity. Slots that would use more than 90 percent of the cores are skipped, which keeps headroom for urgent jobs. Step four: it picks the cheapest start and reserves the job's cores in its planning calendar, so the next job sees them. The key difference from grid-greedy is the question. Greedy asks when the grid is cleanest, which has the same answer for every job. RECAS asks when this job adds the least carbon in this data center, and that answer changes as solar and capacity are used up.");

// 5 ---------------- RECAS idea
s = slideOf("CONTENT", "Design");
s.addText("RECAS: start where extra grid carbon is lowest", { placeholder: "title" });
img(s, "fig_recas_example.png", 0.9, 0.98, 8.2, "RECAS decision for a real job");
txt(s, [
  { text: "cost(s) = Σ ΔGrid energy × forecast CI", options: { bold: true, color: C.text2 } },
  { text: `   ·   real job #${N.ex_job}: greedy ${N.ex_greedy_start} → ${N.ex_greedy_g} g, RECAS ${N.ex_recas_start} → ${N.ex_recas_g} g` },
], { x: 0.6, y: 4.95, w: 8.8, h: 0.3, fontSize: 13 });
s.addNotes(`This is one real decision from our California simulation: job ${N.ex_job}, ${N.ex_cores} cores, ${N.ex_duration_min} minutes. Panel 1: grid-greedy picks the lowest carbon-intensity window, starting at ${N.ex_greedy_start}. Panel 2: but jobs that arrived earlier have already planned most of the solar around that time. Panel 3: RECAS computes the job's marginal carbon for every possible start, meaning how much extra grid energy the data center would draw because of this job, times the forecast carbon intensity. At ${N.ex_recas_start} unused solar covers the job, so the cost is ${N.ex_recas_g} grams instead of ${N.ex_greedy_g}. RECAS also skips slots that would use more than 90 percent of cores, keeping headroom for urgent jobs.`);

// 6 ---------------- architecture
s = slideOf("CONTENT", "Design");
s.addText("System architecture", { placeholder: "title" });
img(s, "fig_architecture.png", 0.4, 1.0, 6.0, "Architecture diagram");
const steps = [
  ["1", "Signal & workload", "real 2020 CI + solar, real Alibaba jobs"],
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
s.addNotes(`The architecture has four parts. One: real 2020 carbon-intensity and solar data for Germany, Great Britain, France and California, and real jobs from the Alibaba 2018 cluster trace, ${N.trace_kept} jobs, of which each run samples about ${N.jobs_per_week} per week. Two: the scheduler, which only sees forecasts, dashed arrows, and decides a start time for each job in arrival order. Three: CloudSim Plus executes the jobs through our CarbonAwareBroker on hosts with a linear power model. Four: the CarbonMeter charges the actual carbon intensity, so forecast errors show up in the results. ExperimentRunner repeats this ${N.runs_total} times.`);

// ---------------- inside CloudSim Plus
s = slideOf("CONTENT", "Design");
s.addText("How it runs inside CloudSim Plus", { placeholder: "title" });
img(s, "fig_sequence.png", 0.4, 1.05, 5.7, "Sequence diagram");
const impl = [
  ["CarbonAwareBroker", "extends DatacenterBrokerSimple; releases each job at its start time, first-fit placement, queue when full"],
  ["CarbonMeter", "on every start/finish: power × PUE − solar, × CI, split per hour"],
  ["Validated", `independent Python re-implementation reproduces ${N.valid_match_min} % of decisions and all energy and carbon`],
];
impl.forEach(([h, b], i) => {
  const y = 1.05 + i * 1.3;
  card(s, 6.35, y, 3.15, 1.15, "Implementation card " + (i + 1));
  txt(s, h, { x: 6.5, y: y + 0.1, w: 2.9, h: 0.3, fontSize: 14, bold: true, color: C.accent4 });
  txt(s, b, { x: 6.5, y: y + 0.42, w: 2.9, h: 0.7, fontSize: 12 });
});
s.addNotes(`Inside CloudSim Plus, our broker schedules a custom JOB_RELEASE event at each planned start. When it fires, the job is placed on the first host with enough free cores; if none, it waits in a queue that is retried whenever a job finishes. Each job is a Cloudlet. The Cloudlet start and finish events drive the CarbonMeter. To make sure the algorithms are correct, we re-implemented both shifting policies and the accounting independently in Python: they reproduce ${N.valid_match_min} percent of the planned start times and all hourly energy and carbon. The ${N.runs_total} simulations run in ${N.run_seconds} seconds.`);

// ---------------- pipeline (native shapes)
sec("Evaluation");
s = slideOf("CONTENT", "Evaluation");
s.addText("The pipeline: from real data to results", { placeholder: "title" });
const pipeRows = [
  ["Real data", "what goes in", C.accent6, [
    ["Grid data", "hourly carbon intensity and solar, 2020, four regions"],
    ["Job trace", `Alibaba 2018 production cluster, ${N.trace_tasks} million task records`],
    ["Prepare", `hourly series per region; ${N.trace_kept} jobs of 5 min to 24 h`]]],
  [`Each run × ${N.runs_total}`, "all policies and regions", C.accent4, [
    ["Sample and plan", `about ${N.jobs_per_week} real jobs; policy picks each start from forecasts`],
    ["Simulate", "CloudSim Plus: release, place on 10 hosts × 32 cores, queue when full"],
    ["Measure", "power × PUE − solar, × actual CI: kgCO₂, kWh, delay, misses"]]],
  ["Evidence", "what comes out", C.accent1, [
    ["Validate", `independent re-implementation reproduces ${N.valid_match_min} % of decisions`],
    ["Analyse", `figures, tables and ${Object.keys(N).length} generated numbers`],
    ["Deliver", "report, slides and README with no hand-typed results"]]],
];
let stageNo = 0;
pipeRows.forEach(([rowName, rowSub, col, stages], r) => {
  const y = 1.05 + r * 1.38;
  txt(s, rowName, { x: 0.5, y: y + 0.3, w: 1.5, h: 0.3, fontSize: 13, bold: true, color: r ? col : C.text1 });
  txt(s, rowSub, { x: 0.5, y: y + 0.6, w: 1.5, h: 0.3, fontSize: 10, italic: true, color: C.accent6 });
  stages.forEach(([h, b], c) => {
    stageNo += 1;
    const x = 2.05 + c * 2.52;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w: 2.36, h: 1.14, fill: { color: r === 0 ? C.background1 : C.background2 },
      line: { color: col, width: 1.25, dashType: r === 0 ? "dash" : "solid" }, rectRadius: 0.07, objectName: "Stage " + stageNo });
    s.addShape(pres.shapes.OVAL, { x: x + 0.1, y: y + 0.1, w: 0.3, h: 0.3, fill: { color: r ? col : C.text1 }, line: { color: r ? col : C.text1 }, objectName: "Stage number " + stageNo });
    s.addText(String(stageNo), { x: x + 0.1, y: y + 0.1, w: 0.3, h: 0.3, fontSize: 10, bold: true, color: C.background1, align: "center", valign: "middle", margin: 0, isTextBox: true, objectName: "Stage digit " + stageNo });
    txt(s, h, { x: x + 0.48, y: y + 0.1, w: 1.8, h: 0.3, fontSize: 13, bold: true, color: C.text2, valign: "middle" });
    txt(s, b, { x: x + 0.12, y: y + 0.47, w: 2.14, h: 0.62, fontSize: 11 });
    if (c < 2) {
      if (r === 0 && c === 0) txt(s, "+", { x: x + 2.36, y: y + 0.4, w: 0.16, h: 0.3, fontSize: 14, bold: true, align: "center" });
      else s.addShape(pres.shapes.LINE, { x: x + 2.36, y: y + 0.57, w: 0.16, h: 0, line: { color: C.text1, width: 1.5, endArrowType: "triangle" }, objectName: "Stage arrow " + stageNo });
    }
  });
  if (r < 2) s.addShape(pres.shapes.LINE, { x: 5.75, y: y + 1.14, w: 0, h: 0.24, line: { color: C.text1, width: 1.5, endArrowType: "triangle" }, objectName: "Row arrow " + r });
});
s.addNotes(`This is the whole pipeline, and every stage is a script in our repository. Top row, the inputs: real grid data for 2020 and the real Alibaba job trace with ${N.trace_tasks} million task records. A preparation step turns them into hourly series and a list of ${N.trace_kept} jobs. Middle row, repeated for each of the ${N.runs_total} runs: we sample about ${N.jobs_per_week} real jobs, the policy plans each start time using only forecasts, CloudSim Plus executes the jobs on 10 hosts, and the carbon meter measures energy and carbon using the actual grid values. Bottom row, the evidence: an independent re-implementation checks the simulator and reproduces ${N.valid_match_min} percent of the decisions, then scripts produce every figure, table and number, so nothing in the report or these slides is typed by hand.`);

// 8 ---------------- setup
s = slideOf("CONTENT", "Evaluation");
s.addText("Experimental setup", { placeholder: "title" });
img(s, "fig_ci_week.png", 0.4, 1.0, 5.6, "Carbon intensity of four regions");
txt(s, "One week of June 2020: France is flat and clean, California swings with the sun", { x: 0.4, y: 3.42, w: 5.6, h: 0.5, fontSize: 11, color: C.accent6 });
const params = [
  ["Data center", "10 hosts × 32 cores, 140–350 W, sleep 10 W, PUE 1.2, on-site PV 50 % of IT peak"],
  ["Real workload", `Alibaba 2018 trace: ${N.trace_kept} jobs (${N.trace_work_kept} % of the CPU work)`],
  ["Per run", `≈ ${N.jobs_per_week} jobs sampled (50 % load); 60 % deferrable, 12 h slack`],
  ["Metrics", "kgCO₂, facility kWh, waiting delay, missed deadlines (all and urgent jobs)"],
  ["Runs", `${N.runs_total}: 10 random weeks × 4 regions, sweeps of slack, σ, load, PV`],
];
params.forEach(([k, v], i) => {
  const y = 1.0 + i * 0.83;
  txt(s, k, { x: 6.3, y, w: 3.2, h: 0.28, fontSize: 12, bold: true, color: C.accent1 });
  txt(s, v, { x: 6.3, y: y + 0.28, w: 3.2, h: 0.5, fontSize: 12 });
});
txt(s, [
  { text: "Mean grid CI in 2020: ", options: { bold: true } },
  { text: `Germany ${N.ci_mean_DE}, Great Britain ${N.ci_mean_GB}, France ${N.ci_mean_FR}, California ${N.ci_mean_CA} gCO₂/kWh. Daily swing: ${N.ci_range_DE}, ${N.ci_range_GB}, ${N.ci_range_FR}, ${N.ci_range_CA} g/kWh.` },
], { x: 0.4, y: 4.05, w: 5.6, h: 0.95, fontSize: 13 });
s.addNotes(`We use real hourly carbon-intensity and solar data from 2020 for four regions with very different grids. The jobs are real: from Alibaba's 2018 production cluster trace we keep ${N.trace_kept} jobs that run between 5 minutes and 24 hours, which is ${N.trace_work_kept} percent of the CPU work. Each run samples about ${N.jobs_per_week} of them, keeping their real arrival times, durations and core counts. The trace has no deadlines, so like other studies we mark 60 percent as deferrable with 12 hours of slack. All policies see the same week and the same jobs.`);

// ---------------- the four policies
s = slideOf("CONTENT", "Evaluation");
s.addText("Four policies, each adding one idea", { placeholder: "title" });
const ph = (t) => ({ text: t, options: { bold: true, color: C.background1, fill: { color: C.text2 } } });
const polRows = [
  ["FIFO", "on arrival", "spread over all hosts", "stay on", "the starting point"],
  ["Energy-aware", "on arrival", "first-fit (pack)", "sleep", "+ consolidation"],
  ["Grid-greedy", "lowest forecast grid CI", "first-fit (pack)", "sleep", "+ shifting in time"],
  ["RECAS (ours)", "lowest marginal carbon, ≤ 90 % of cores", "first-fit (pack)", "sleep", "+ on-site solar and capacity"],
];
s.addTable([[ph("Policy"), ph("When a deferrable job starts"), ph("Placement"), ph("Idle hosts"), ph("What it adds")]].concat(
  polRows.map((r, i) => r.map((c, j) => ({ text: c, options: { bold: j === 0 || i === 3, color: i === 3 ? C.accent1 : C.text1,
    fill: { color: i % 2 ? C.background2 : C.background1 } } })))),
  { x: 0.5, y: 1.1, w: 9, colW: [1.55, 2.6, 1.75, 1.1, 2.0], fontSize: 13, rowH: 0.55, border: { type: "none" }, valign: "middle", objectName: "Policy table" });
card(s, 0.5, 4.05, 9, 0.95, "Ablation note card");
txt(s, [
  { text: "Why this chain: ", options: { bold: true, color: C.text2 } },
  { text: "each step changes one thing, so the difference between two neighbours shows what that one idea is worth. Urgent jobs always start on arrival in every policy." },
], { x: 0.7, y: 4.17, w: 8.6, h: 0.75, fontSize: 13 });
s.addNotes("We compare four policies, and each one adds exactly one idea to the previous one. FIFO runs every job on arrival, spreads jobs over all hosts and leaves idle hosts on. Energy-aware also runs on arrival but packs jobs onto few hosts and lets idle hosts sleep; this is the classic energy-saving approach. Grid-greedy adds shifting in time: each deferrable job moves to the window with the lowest forecast grid carbon intensity. RECAS adds on-site solar and capacity awareness. Because each step changes one thing, the gap between neighbours tells us how much consolidation, time shifting, and solar and capacity awareness are each worth.");

// 9 ---------------- main results (native chart)
s = slideOf("CONTENT", "Evaluation");
s.addText(`Same savings as greedy, ${N.ratio_miss_greedy}× fewer missed deadlines`, { placeholder: "title" });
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
  [`−${N.recas_vs_fifo_max} %`, `carbon vs FIFO in California (−${N.RECAS_vs_ea_CA} % vs energy-aware)`],
  [`${N.miss_GREEDY} % → ${N.miss_RECAS} %`, `jobs missing their deadline: greedy vs RECAS (no shifting: ${N.miss_EA} %)`],
  [`${N.urgmiss_GREEDY} % → ${N.urgmiss_RECAS} %`, "urgent jobs missing their deadline: greedy vs RECAS"],
];
callouts.forEach(([big, small], i) => {
  const y = 1.05 + i * 1.37;
  card(s, 6.55, y, 2.95, 1.2, "Result card " + (i + 1));
  txt(s, big, { x: 6.7, y: y + 0.1, w: 2.7, h: 0.5, fontSize: 24, bold: true, color: i ? C.accent4 : C.accent1, fontFace: THEME.headFontFace });
  txt(s, small, { x: 6.7, y: y + 0.62, w: 2.7, h: 0.52, fontSize: 12 });
});
s.addNotes(`Main result over 10 random weeks with real Alibaba jobs. Consolidation and sleeping hosts alone, the blue bars, cut carbon by ${N.ea_vs_fifo_min} to ${N.ea_vs_fifo_max} percent; that is the biggest single step. Temporal shifting with RECAS adds ${N.RECAS_vs_ea_CA} percent in California, ${N.RECAS_vs_ea_DE} in Germany, ${N.RECAS_vs_ea_GB} in Britain and ${N.RECAS_vs_ea_FR} in France. RECAS and greedy save almost the same carbon, RECAS's emissions are within ${N.recas_minus_greedy_max} percent of greedy's, but greedy misses ${N.miss_GREEDY} percent of deadlines and ${N.urgmiss_GREEDY} percent of urgent jobs, while RECAS misses ${N.miss_RECAS} and ${N.urgmiss_RECAS} percent. Real arrivals are bursty, so even running everything immediately misses ${N.miss_EA} percent; RECAS misses ${N.ratio_miss_ea} times fewer because it moves deferrable jobs out of the bursts.`);

// 10 ---------------- timeline
s = slideOf("CONTENT", "Evaluation");
s.addText("Greedy shifting herds jobs into the same hours", { placeholder: "title" });
img(s, "fig_timeline_CA_wide.png", 0.75, 1.0, 8.5, "Simulated week in California");
txt(s, "Greedy (dashed) fills all 320 cores in the solar hours; RECAS stays near its 90 % planning cap.",
  { x: 0.75, y: 4.75, w: 8.5, h: 0.35, fontSize: 13, color: C.text1 });
s.addNotes("This is one simulated week in California with real Alibaba jobs. Top: grid carbon intensity and our solar output. Bottom: busy cores. Without shifting, the blue line follows the bursty job arrivals. Both carbon-aware policies move load into the solar hours. But greedy, the dashed line, hits the full 320 cores for hours on most days, so jobs queue and urgent jobs are delayed. RECAS plans only up to 90 percent and spreads the rest into the next-best hours.");

// 11 ---------------- sensitivity
s = slideOf("CONTENT", "Evaluation");
s.addText("When does shifting pay off?", { placeholder: "title" });
img(s, "fig_sensitivity_wide.png", 0.5, 0.98, 9.0, "Sensitivity analysis");
const sens = [
  ["Slack", `24 h: RECAS ahead everywhere (CA ${N.slack24_CA_RECAS} vs ${N.slack24_CA_GREEDY} %); short slack favours greedy`],
  ["Forecast error", `from σ = 0.2 RECAS ahead everywhere (CA ${N.sigma30_CA_RECAS} vs ${N.sigma30_CA_GREEDY} % at σ = 0.3)`],
  ["Load", `85 %: little to gain; RECAS misses ${N.miss_load85_RECAS} % vs ${N.miss_load85_EA} % without shifting`],
  ["Solar size", `large PV: RECAS wins everywhere, France ${neg(N.pv100_FR_RECAS)} vs ${neg(N.pv100_FR_GREEDY)} %`],
];
sens.forEach(([h, b], i) => {
  const x = 0.5 + i * 2.28;
  card(s, x, 3.82, 2.12, 1.3, "Sensitivity card " + (i + 1));
  txt(s, h, { x: x + 0.13, y: 3.9, w: 1.9, h: 0.3, fontSize: 14, bold: true, color: C.text2 });
  txt(s, b, { x: x + 0.13, y: 4.22, w: 1.9, h: 0.85, fontSize: 12 });
});
s.addNotes(`We varied one factor at a time; the y-axis is carbon saved compared with the energy-aware baseline. Slack: with 24 hours RECAS beats greedy in every region, ${N.slack24_CA_RECAS} versus ${N.slack24_CA_GREEDY} percent in California; with short slack greedy is ahead. Forecast error: noise reduces both, but from sigma 0.2 RECAS is ahead everywhere. Load: at 85 percent load there is little room left, and RECAS misses ${N.miss_load85_RECAS} percent of deadlines versus ${N.miss_load85_EA} without shifting; headroom should adapt to load. Solar size: with large on-site solar RECAS beats greedy everywhere; in France greedy even becomes worse than not shifting.`);

// 12 ---------------- takeaways
sec("Conclusion");
s = slideOf("CONTENT", "Conclusion");
s.addText("Takeaways and limitations", { placeholder: "title" });
card(s, 0.5, 1.05, 4.4, 4.0, "Takeaways card");
s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 5.1, y: 1.05, w: 4.4, h: 4.0, fill: { color: C.background1 }, line: { color: "D3DCD7", width: 1 }, rectRadius: 0.08, objectName: "Limitations card" });
txt(s, "Takeaways", { x: 0.7, y: 1.2, w: 4.0, h: 0.35, fontSize: 16, bold: true, color: C.accent1 });
txt(s, [
  { text: `Energy efficiency first: consolidation + sleep gives −${N.ea_vs_fifo_min} to −${N.ea_vs_fifo_max} %`, options: { bullet: true, breakLine: true } },
  { text: `Shifting adds ${N.recas_vs_ea_min}–${N.recas_vs_ea_max} %, most where the grid has a daily cycle`, options: { bullet: true, breakLine: true } },
  { text: `Capacity awareness: ${N.ratio_miss_greedy}× fewer misses than greedy, ${N.ratio_miss_ea}× fewer than no shifting`, options: { bullet: true, breakLine: true } },
  { text: "With on-site solar, marginal grid draw is the right signal", options: { bullet: true } },
], { x: 0.7, y: 1.65, w: 4.0, h: 3.3, fontSize: 14, paraSpaceAfter: 8 });
txt(s, "Limitations", { x: 5.3, y: 1.2, w: 4.0, h: 0.35, fontSize: 16, bold: true, color: C.accent3 });
txt(s, [
  { text: "Real jobs, but deadlines and deferrable share are assumed", options: { bullet: true, breakLine: true } },
  { text: "10 hosts; no wake-up delay, network, batteries or embodied carbon", options: { bullet: true, breakLine: true } },
  { text: "No pause-and-resume or spatial shifting", options: { bullet: true, breakLine: true } },
  { text: "At 85 % load RECAS misses more deadlines than no shifting", options: { bullet: true } },
], { x: 5.3, y: 1.65, w: 4.0, h: 3.3, fontSize: 14, paraSpaceAfter: 8 });
s.addNotes("Four takeaways. First, energy efficiency still comes first. Second, temporal shifting pays off most where the grid has a strong daily cycle. Third, shifting by grid carbon alone creates herding; adding capacity awareness keeps the savings with far fewer missed deadlines, even fewer than not shifting at all. Fourth, with on-site solar the right signal is the marginal grid draw. Our limitations: the jobs are real, but deadlines and which jobs may wait are assumed because no public trace contains them; we do not model wake-up delays, batteries or embodied carbon; and at very high load RECAS should adapt its headroom.");

// 13 ---------------- conclusion
s = slideOf("TITLE_DARK", "Conclusion");
s.addText(`Same carbon savings as greedy shifting, ${N.ratio_miss_greedy}× fewer missed deadlines`, { placeholder: "title" });
s.addText([
  { text: "Future work: load-adaptive headroom · realistic forecasts · pause-and-resume jobs · batteries · spatial shifting", options: { breakLine: true } },
  { text: " ", options: { breakLine: true, fontSize: 8 } },
  { text: "Code, data and results: github.com/harshit-singh-hs/carbon-aware-cloudsim", options: { breakLine: true } },
  { text: "Thank you. Questions?", options: { bold: true } },
], { placeholder: "body" });
s.addNotes(`To conclude: with real grid data and real Alibaba jobs, RECAS cuts emissions by ${N.recas_vs_fifo_min} to ${N.recas_vs_fifo_max} percent compared with FIFO and by ${N.recas_vs_ea_min} to ${N.recas_vs_ea_max} percent compared with an energy-aware baseline, emits within ${N.recas_minus_greedy_max} percent of greedy carbon-aware shifting, and misses ${N.ratio_miss_greedy} times fewer deadlines. Future work: adapt the headroom to load, use realistic forecasts, allow jobs to pause and resume, add batteries, and combine time and location shifting. Thank you; we are happy to take questions.`);


(async () => {
  await pres.writeFile({ fileName: OUT });
  if (SKILL_THEME) {
    const { applyTheme } = require(SKILL_THEME);
    await applyTheme(OUT, THEME);
  }
  console.log("written", OUT);
})();
