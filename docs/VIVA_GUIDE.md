# Viva guide: RECAS

Read this top to bottom once, then use sections 7 and 8 to practise out loud. This file is generated from `docs/VIVA_GUIDE.template.md` by `analysis/render_docs.py`; every number comes from `results/`.

---

## 1. The project in 60 seconds

> Data centers run batch jobs as soon as they arrive. But the carbon intensity of grid electricity changes every hour; in California it swings by about 149 gCO₂/kWh within a day because of solar. Many batch jobs only need to finish by a deadline, so we can delay them into cleaner hours: the same energy, less CO₂.
>
> The known approach, "grid-greedy", moves each job to the lowest-carbon window. Its problem is that all jobs chase the same hours (herding), it ignores the data center's own solar, and it overloads capacity so urgent jobs miss deadlines.
>
> We propose RECAS. It keeps a calendar of how many cores are already promised in every 15-minute slot and how much on-site solar is left. For each job it picks the start time with the lowest **marginal** grid carbon, and it never plans more than 90 % of cores.
>
> We built it in CloudSim Plus with a custom broker and a carbon meter, and used only real data: 2020 grid data for four regions and real batch jobs from the Alibaba 2018 production cluster trace. In 1,180 simulations RECAS cuts carbon 32.2–38.3 % compared with FIFO and 3.8–9.7 % compared with an energy-aware baseline. Its emissions are within 1.1 % of grid-greedy's while it misses 7.6× fewer deadlines, and even 3.3× fewer than not shifting at all. An independent Python re-implementation reproduces 100 % of its decisions.

---

## 2. Concepts you must explain without notes

| Concept | Plain explanation | Our value |
|---|---|---|
| **Carbon intensity (CI)** | grams of CO₂ emitted per kWh of grid electricity at a given hour | mean 2020: DE 313, GB 213, FR 56, CA 280 g/kWh |
| **Carbon = energy × CI** | moving a job does not change kWh, only the CI it is multiplied by | Eq. (2) in the report |
| **Linear power model** | P(u) = P_idle + (P_max − P_idle)·u; an idle server still uses ~40 % of its peak | 140 W idle, 350 W peak, 10 W asleep |
| **PUE** | total facility power / IT power (cooling etc.) | 1.2 |
| **Consolidation + sleep** | pack jobs on few hosts, put empty hosts to sleep | −29.0 to −31.7 % carbon by itself |
| **Deferrable vs urgent** | deferrable = batch job with a deadline; urgent = must start now | 60 % deferrable (12 h slack); urgent start within 15 min |
| **Herding** | many shifted jobs pick the same clean hours, the data center fills, others queue | greedy hits 320/320 cores in the solar hours |
| **Marginal carbon** | extra CO₂ caused *by this one job* given what is already planned | the core of RECAS |
| **On-site solar (PV)** | the data center's own panels; free and carbon-free, used before grid power | peak = 50 % of IT peak = 1.75 kW |
| **Forecast** | the scheduler only sees predicted CI and solar; the meter charges actual values | noise σ = 0, 0.1, 0.2, 0.3 |
| **Online scheduling** | each job is decided when it arrives, without knowing future jobs | RECAS is online |
| **Trace sampling** | the Alibaba cluster is huge, so each run keeps a random subset of real jobs sized to 50 % load | ≈ 6,200 jobs per week |

---

## 3. How the system works (follow the architecture figure)

1. **Grid data** (`prepare_data.py`): real 2020 CI and solar production for 4 regions, averaged per hour; solar capacity factor cf(t) = output ÷ yearly maximum.
2. **Trace** (`prepare_trace.py`): the Alibaba 2018 trace has 14.3 million task records of 3.85 million jobs. We keep the 450,075 finished jobs of the 7 complete days that run 5 min – 24 h (89 % of the CPU work). Each keeps its real arrival, duration and CPU demand (capped at 32 cores).
3. **CarbonSignal**: picks one random week of 2020 (from the seed). On-site solar S(t) = cf(t) × 1.75 kW; forecasts = actual × (1 + noise).
4. **TraceWorkload**: samples real jobs with the probability that gives 50 % load and marks 60 % deferrable (the trace has no deadlines).
5. **Scheduler** (`Schedulers.java`): gives every job a planned start sⱼ, in arrival order, using only past information and forecasts (online).
6. **CloudSim Plus**: 10 hosts × 32 cores. Our **CarbonAwareBroker** releases each job at sⱼ, puts it on a host with enough free cores (first-fit), or queues it.
7. **CarbonMeter**: on every job start and finish, adds up energy and carbon since the previous event, using the **actual** CI and solar.
8. **ExperimentRunner** runs everything (1,180 runs, 49 s); `validate.py` checks the runs; `plots.py`, `diagrams.py` and `report_numbers.py` make every figure, table and number.

---

## 4. Code walkthrough (just enough Java)

A **class** is a blueprint (e.g. `Job`); a **method** is a function inside it; an **enum** is a fixed list of options (our 4 policies); `List<Job>` is a list; `for (Job j : jobs)` loops over it.

| File | What it does | Key lines to point at |
|---|---|---|
| `Config.java` | every parameter with its default; `enum Algorithm`; `consolidates()` / `sleepsIdleHosts()` | top (parameters), bottom (enum) |
| `Job.java` | arrival, duration, cores, deadline, deferrable; later plannedStart, actualStart, finish, host | `latestStart() = deadline − duration` |
| `TraceWorkload.java` | loads the real Alibaba jobs once, samples them (probability p), marks deferrable ones | `p = wantedCoreHours / traceCoreHours` |
| `CarbonSignal.java` | reads the hourly CSV, picks a random week, builds actual and forecast arrays | `ciForecast[h] = ci[h] × (1 + σ·N(0,1))` |
| `Schedulers.java` | **the algorithms**: `gridGreedy` tries every start and picks the lowest Σ forecast CI; `Recas` keeps `plannedCores[k]` and uses `marginalCarbon` + capacity check | `(after − before) × hours × CI` |
| `CarbonAwareBroker.java` | extends `DatacenterBrokerSimple`; schedules `JOB_RELEASE` events; `dispatch` places jobs or queues them | `schedule(this, j.plannedStart, JOB_RELEASE, j)` |
| `CarbonMeter.java` | `advance(now)`: CloudSim's `PowerModelHostSimple` per host, × PUE, − solar, × CI, split per hour | `grid = max(0, facilityKw − solar)` |
| `SimulationRun.java` | builds `CloudSimPlus`, hosts, `DatacenterSimple`, one host-sized VM per host; runs; computes metrics | `sim.start()` |
| `ExperimentRunner.java` | defines E1–E5, runs them in parallel, writes `results/*.csv` | `sweep(...)` |
| `analysis/validate.py` | independent Python re-implementation used as a correctness check | `recas_plan`, `greedy_plan` |

**RECAS in one formula**: for a candidate start s, over each 15-min slot k the job covers

ΔG_k = max(0, P(n_k + c) − Ŝ_k) − max(0, P(n_k) − Ŝ_k),  cost(s) = Σ ΔG_k × Δt × ĈI_k

where n_k = cores already planned, c = the job's cores, P(n) = facility power with n busy cores, Ŝ = solar forecast, ĈI = CI forecast. Skip s if n_k + c > 90 % of 320 cores. Choose the cheapest s; ties go to the earliest.

**Real example** (the figure in the report): job #857 in California (32 cores, 43 min). Greedy would start it at 10:00, the lowest-CI window, costing 50 g of extra CO₂, because earlier jobs had already planned the solar there. RECAS starts it at 12:00, when unused solar covers it: 0 g.

---

## 5. The four policies and why this order

| Policy | Start time | Placement | Idle hosts |
|---|---|---|---|
| FIFO | on arrival | spread (most free cores) | stay on |
| Energy-aware (EA) | on arrival | first-fit | sleep |
| Grid-greedy | lowest Σ CI window | first-fit | sleep |
| **RECAS** | lowest marginal carbon, ≤ 90 % cores | first-fit | sleep |

FIFO → EA isolates **consolidation**; EA → greedy isolates **temporal shifting**; greedy → RECAS isolates **solar + capacity awareness**.

---

## 6. Numbers to remember

- 1,180 runs in 49 s; ≈ 6,200 real jobs per simulated week; 320 cores.
- EA vs FIFO: −27 % energy (513 → 375 kWh), −29.0 to −31.7 % carbon.
- RECAS vs EA: CA −9.7 %, DE −5.8 %, GB −5.8 %, FR −3.8 %.
- RECAS vs FIFO: −32.2 to −38.3 %. RECAS vs greedy: emissions within 1.1 % of each other in every region.
- Missed deadlines (all / urgent): FIFO 2.8 / 7.0 %, EA 2.6 / 6.4 %, greedy 6.0 / 14.0 %, RECAS 0.8 / 1.5 %.
- Deferrable waiting time: RECAS 6.9 h, greedy 6.3 h.
- 24 h slack: RECAS beats greedy everywhere (CA 17.3 vs 12.5 %). Short slack: greedy ahead in 3 of 4 regions.
- Forecast σ ≥ 0.2: RECAS beats greedy everywhere (σ = 0.3, CA 7.0 vs 4.1 %).
- Large PV: RECAS beats greedy everywhere (FR 8.1 vs -4.4 %).
- Load 85 %: RECAS misses 21.3 % vs EA 15.8 %: the honest weak spot.
- Validation: 100 % of decisions reproduced, energy and carbon identical, runtimes within 1.7 s.

---

## 7. Likely viva questions and answers

**Q: Is your data real?**
A: Yes. Grid carbon intensity and solar are real 2020 data (ENTSO-E and CAISO, via Wiesner et al.). The jobs are real Alibaba production jobs with their real arrival times, durations and CPU demand. Two things are assumed because no public trace contains them: deadlines and which jobs may wait (60 % deferrable, 12 h slack). The data-center parameters (10 hosts, 140–350 W, PUE 1.2) are modelling choices, listed in Table III.

**Q: How do you know the algorithm is implemented correctly?**
A: `analysis/validate.py` re-implements grid-greedy, RECAS and the energy/carbon accounting independently in Python and compares with the Java/CloudSim runs: 100 % of planned start times match, hourly energy and carbon match exactly, no host exceeds 32 cores, and runtimes are within 1.7 s (CloudSim's clock steps).

**Q: Why sample the Alibaba trace?**
A: The Alibaba cluster has about 4,000 machines; our data center has 10 hosts. Keeping every job with the same probability p keeps the real mix of arrivals, durations and sizes while matching our capacity (50 % load).

**Q: Why drop jobs shorter than 5 minutes?**
A: They are most of the job count but only about a tenth of the CPU work (89 % of the work is kept), and moving a 1-minute job saves almost nothing.

**Q: What is the research gap?**
A: CI-only shifting treats jobs independently, so they herd into the same hours; renewable-aware schedulers use on-site solar but not grid CI. We combine grid CI, on-site solar and capacity in one scheduler and evaluate it on a real workload in CloudSim.

**Q: Why does delaying a job reduce carbon but not energy?**
A: Energy depends on the work (core-hours × power), which is the same whenever the job runs. Carbon = energy × CI, and CI depends on the hour.

**Q: What is novel in RECAS compared with Wiesner et al.?**
A: It uses *marginal* grid draw (so on-site solar counts, and solar already used by earlier jobs is not counted twice), it keeps a capacity calendar with 10 % headroom (no herding), and it is implemented and validated inside CloudSim Plus with real jobs.

**Q: How exactly do you use CloudSim Plus?**
A: Planning happens in arrival order with only past information and forecasts, which is the same as deciding at each arrival. Execution is in CloudSim Plus: our broker extends `DatacenterBrokerSimple`, schedules custom `JOB_RELEASE` events, places Cloudlets on hosts and queues them when hosts are full. Host power is CloudSim's `PowerModelHostSimple`, and the meter is driven by Cloudlet start/finish events. That is why herding and bursts show up as real queueing.

**Q: Why one big VM per host?**
A: CloudSim Plus's retry of failed VM creation is global and not built for thousands of delayed VMs. A host-sized VM with a space-shared scheduler gives exact per-core accounting, like containers on a host.

**Q: Why do FIFO and energy-aware miss deadlines at all?**
A: The real Alibaba arrivals come in bursts. When a burst needs more than 320 cores, jobs queue even if everything starts immediately. RECAS moves deferrable jobs out of these bursts, which leaves room for urgent jobs, so it misses 3.3× fewer.

**Q: RECAS saves about the same carbon as greedy. So what is the benefit?**
A: The same savings with 7.6× fewer missed deadlines and 9.6× fewer missed urgent jobs. And it saves *more* than greedy with long slack, noisy forecasts or large on-site solar.

**Q: Where does RECAS do worse?**
A: With short slack (2–8 h) greedy saves a little more in three of four regions; at 85 % load RECAS misses more deadlines than not shifting (21.3 vs 15.8 %). Without on-site solar greedy is slightly ahead. A load-adaptive headroom is future work.

**Q: Why use the actual CI for accounting and the forecast for scheduling?**
A: In reality you only know forecasts when you decide; emissions follow what really happens. So forecast errors show up in the results (E3).

**Q: Is the problem NP-hard? Why a heuristic?**
A: It contains capacity-constrained scheduling (bin packing over time) as a special case, and decisions must be online anyway. RECAS is a greedy online heuristic.

**Q: How did you make results fair?**
A: The same seed gives the same week and the same job sample for every policy and region (paired comparison). 10 seeds for E1, 5 for sweeps; mean ± std; all policies measured over the same window.

**Q: Average vs marginal CI?**
A: We use average CI (the grid mix). The marginal factor (which plant responds to extra load) can differ; that is a known limitation.

**Q: What would you do next?**
A: Load-adaptive headroom, real forecasts (e.g. CarbonCast), pause-and-resume jobs, batteries, combined time and location shifting.

**Q: Did you use AI?**
A: Answer honestly and match the acknowledgment in the report: generative AI tools helped with literature search, drafting and coding. Be ready to explain any file in section 4 and to run the code (section 9).

---

## 8. Limitations to state before they are asked

Deadlines and the deferrable share are assumed; large parallel jobs are capped at one host (37 % of jobs); trace time of day is aligned with local midnight; 10-host simulation; no host wake-up delay, network, storage, batteries or embodied carbon; no pause-and-resume or spatial shifting; average CI; i.i.d. forecast noise; planning uses a fluid power model while execution uses first-fit.

---

## 9. Live demo in the viva

```bash
cd simulator
mvn -q compile exec:java -Dexec.args=smoke     # 48 runs in a few seconds
cd ..
python analysis/quick_summary.py results/smoke.csv
python analysis/validate.py                    # correctness check
```

On this PC, Java and Maven live in `D:\CC Research\tools\` (portable). In Git Bash:

```bash
export JAVA_HOME="/d/CC Research/tools/jdk/jdk-21.0.12.1+1"
export PATH="$JAVA_HOME/bin:/d/CC Research/tools/maven/apache-maven-3.9.9/bin:$PATH"
```

---

## 10. Before submitting

- Fill in department, institute, city and Phalak's email in `report/main.tex` (the `{...}` placeholders).
- The GitHub repository (github.com/harshit-singh-hs/carbon-aware-cloudsim) is private: make it public or invite your professor before submitting the link.
- Check every reference on Google Scholar (author lists, volume and page numbers).
