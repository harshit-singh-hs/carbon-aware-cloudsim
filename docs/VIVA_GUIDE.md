# Viva guide: RECAS

Read this top to bottom once, then use sections 7 and 8 to practise out loud. Every number here comes from `results/`.

---

## 1. The project in 60 seconds

> Data centers run batch jobs as soon as they arrive. But the carbon intensity of grid electricity changes every hour; in California it swings by about 150 gCO₂/kWh within a day because of solar. Many batch jobs, such as ML training or nightly analytics, only need to finish by a deadline. So we can delay them into cleaner hours: the same energy, less CO₂.
>
> The known approach, "grid-greedy", moves each job to the lowest-carbon window. Its problem is that all jobs chase the same hours (herding), it ignores the data center's own solar, and it overloads capacity so urgent jobs miss deadlines.
>
> We propose RECAS. It keeps a calendar of how many cores are already promised in every 15-minute slot and how much on-site solar is left. For each job it picks the start time with the lowest **marginal** grid carbon, and it never plans more than 90 % of cores.
>
> We built it in CloudSim Plus with a custom broker and a carbon meter, used real 2020 data for four regions, and ran 1,180 simulations. RECAS cuts carbon 27–35 % compared with FIFO and up to 12 % compared with an energy-aware baseline. It saves the same carbon as grid-greedy while missing 8× fewer deadlines, and it wins clearly when the data center has a lot of solar.

---

## 2. Concepts you must explain without notes

| Concept | Plain explanation | Our value |
|---|---|---|
| **Carbon intensity (CI)** | grams of CO₂ emitted per kWh of grid electricity at a given hour. Coal ≈ 800–1000, gas ≈ 400–500, solar/wind/nuclear ≈ 0–50 | DE mean 313, GB 213, FR 56, CA 280 g/kWh (2020) |
| **Carbon = energy × CI** | the key equation. Moving a job does not change kWh, only the CI it is multiplied by | Eq. (2) in the report |
| **Linear power model** | P(u) = P_idle + (P_max − P_idle)·u, u = CPU utilisation. An idle server still uses ~40 % of its peak | 140 W idle, 350 W peak, 10 W asleep |
| **PUE** | Power Usage Effectiveness = total facility power / IT power. Covers cooling etc. | 1.2 |
| **Consolidation + sleep** | pack jobs on as few hosts as possible and put empty hosts to sleep; saves idle power | gives −25 % carbon by itself |
| **Deferrable vs urgent** | deferrable = batch job with a deadline, can wait; urgent = must start now | 60 % deferrable, 12 h slack; urgent must start within 15 min |
| **Slack** | how long a job may wait: deadline = arrival + runtime + slack | 12 h default, swept 2–24 h |
| **Temporal shifting** | running a job later (same place) when CI is lower | the whole project |
| **Herding** | many shifted jobs pick the same clean hours, fill the data center, others queue | greedy hits 320/320 cores every afternoon |
| **Marginal carbon** | extra CO₂ caused *by this one job* given what is already planned | core of RECAS |
| **On-site solar (PV)** | the data center's own panels; free and carbon-free, used before grid power | peak = 50 % of IT peak = 1.75 kW |
| **Forecast** | the scheduler only sees predicted CI and solar; the meter charges the actual values | noise σ = 0, 0.1, 0.2, 0.3 |
| **Online scheduling** | decide each job when it arrives, without knowing future jobs | RECAS is online |

---

## 3. How the system works (follow Fig. 2, the architecture)

1. **Data** (`prepare_data.py`): real 2020 data for 4 regions, averaged to hourly values: CI and a solar *capacity factor* cf(t) ∈ [0, 1] (solar output ÷ its yearly maximum).
2. **CarbonSignal**: picks one random week of 2020 (from the seed). Actual CI(t); on-site solar S(t) = cf(t) × 1.75 kW; forecasts = actual × (1 + noise).
3. **WorkloadGenerator**: one week of jobs. Poisson arrivals (random, independent), 1/2/4/8 cores, runtime log-normal (median 1.5 h, 15 min–12 h). About 4,990 jobs ≈ 50 % of capacity.
4. **Scheduler** (`Schedulers.java`): gives every job a planned start sⱼ. Jobs are processed in arrival order and only use information known at arrival, which is why it is *online*.
5. **CloudSim Plus**: 10 hosts × 32 cores. Our **CarbonAwareBroker** releases each job at sⱼ, puts it on a host with enough free cores (first-fit), or queues it if all are full.
6. **CarbonMeter**: every time a job starts or finishes, it adds up energy and carbon since the previous event. It uses the **actual** CI and solar.
7. **ExperimentRunner** repeats this for every policy, region, seed and setting (1,180 runs, ~3 min), writes CSVs; `plots.py` makes the graphs.

The sequence diagram (`figures/fig_sequence.png`) shows steps 5–6 for one job.

---

## 4. Code walkthrough (just enough Java)

Java basics you need: a **class** is a blueprint (e.g. `Job`); a **method** is a function inside it; an **enum** is a fixed list of options (our 4 policies); `List<Job>` is a list of jobs; `for (Job j : jobs)` loops over them.

| File | What it does | Key lines to point at |
|---|---|---|
| `Config.java` | every parameter with its default; `enum Algorithm { FIFO, ENERGY_AWARE, GRID_GREEDY, RECAS }`; `consolidates()` and `sleepsIdleHosts()` say which policies pack jobs and sleep hosts | top of file (parameters), bottom (enum) |
| `Job.java` | arrival, duration, cores, deadline, deferrable; filled later with plannedStart, actualStart, finish, host | `latestStart() = deadline − duration` |
| `WorkloadGenerator.java` | Poisson arrivals: gap = −ln(1−U)/λ; λ chosen so jobs ask for `load` × all cores | `jobsPerHour = load × cores / (meanCores × meanHours)` |
| `CarbonSignal.java` | reads the hourly CSV, picks a random week, builds actual and forecast arrays | `ciForecast[h] = ci[h] × (1 + σ·N(0,1))` |
| `Schedulers.java` | **the algorithms**. `gridGreedy`: try every start, pick the lowest Σ forecast CI. `Recas`: calendar `plannedCores[k]`, `facilityKw(cores)`, `marginalCarbon(job, s)`, capacity check, `reserve(job)` | `marginalCarbon`: `(after − before) × hours × CI` |
| `CarbonAwareBroker.java` | extends CloudSim Plus's `DatacenterBrokerSimple`. `startInternal` schedules a custom `JOB_RELEASE` event at sⱼ for every job; `processEvent` catches it; `dispatch` places jobs (first-fit or most-free) or keeps them queued; on finish frees cores and dispatches again | `schedule(this, j.plannedStart, JOB_RELEASE, j)` |
| `CarbonMeter.java` | `advance(now)`: host power from CloudSim's `PowerModelHostSimple`, × PUE, minus solar, × CI, split per hour | `grid = max(0, facilityKw − solar)` |
| `SimulationRun.java` | builds `CloudSimPlus`, `HostSimple`s with `PowerModelHostSimple`, `DatacenterSimple`, one host-sized `VmSimple` with `CloudletSchedulerSpaceShared` per host; runs; computes metrics | `sim.start()` |
| `ExperimentRunner.java` | defines E1–E5, runs them in parallel threads, writes `results/*.csv` | `sweep(...)` |

**RECAS in one formula**: for a candidate start s, over each 15-min slot k the job covers:

ΔG_k = max(0, P(n_k + c) − Ŝ_k) − max(0, P(n_k) − Ŝ_k),  cost(s) = Σ ΔG_k × Δt × ĈI_k

where n_k is cores already planned, c is the job's cores, P(n) the facility power when n cores are busy, Ŝ the solar forecast and ĈI the CI forecast. Skip s if n_k + c > 90 % of 320 cores. Choose the cheapest s; ties go to the earliest.

**Tiny worked example** (say it with numbers): a job needs 0.6 kW for 3 h. At noon CI is 150 g/kWh, but earlier jobs already use all the solar, so it costs 0.6 × 3 × 150 = 270 g. At 13:00–16:00 CI is 170 g/kWh but 0.5 kW of solar is still unused, so the grid only supplies 0.1 kW: 0.1 × 3 × 170 = 51 g. Greedy picks noon (lowest CI); RECAS picks 13:00 (lowest *extra* carbon). This is `figures/fig_recas_example.png`.

---

## 5. The four policies and why this order

| Policy | Start time | Placement | Idle hosts |
|---|---|---|---|
| FIFO | on arrival | spread (most free cores) | stay on |
| Energy-aware (EA) | on arrival | first-fit (consolidate) | sleep |
| Grid-greedy | lowest Σ CI window | first-fit | sleep |
| **RECAS** | lowest marginal carbon, ≤ 90 % cores | first-fit | sleep |

FIFO → EA isolates **consolidation**; EA → greedy isolates **temporal shifting**; greedy → RECAS isolates **solar + capacity awareness**. This is an ablation-style chain.

---

## 6. Numbers to remember

- 1,180 runs, ~180 s total; ~4,990 jobs per simulated week; 320 cores.
- EA vs FIFO: −24 % energy (526 → 401 kWh), −25 to −26 % carbon in every region.
- Extra from shifting (RECAS vs EA): CA −12.2 %, DE −5.9 %, GB −3.4 %, FR −0.7 %.
- RECAS vs FIFO: −26.6 % (FR) to −35.0 % (CA).
- Missed deadlines, greedy → RECAS: 5.8 % → 0.7 % (all), 11.4 % → 1.3 % (urgent). Cost: 0.4–1.3 h more average delay.
- RECAS vs greedy carbon: within ±0.7 %, inside one standard deviation, so "the same".
- Large PV (= IT peak): RECAS beats greedy everywhere; FR +3.8 % vs −8.5 %.
- Forecast σ = 0.3: savings mostly gone except CA; RECAS degrades less in 3 of 4 regions.
- Load 85 %: misses 13 % (RECAS) vs 23 % (greedy).
- Shifting costs 1–4 % more energy: hosts awake on average rise from 5.75 to ~6.1, because concentrated load leaves more partly-filled hosts on. The core-hours are identical (26,094 in the example week).

---

## 7. Likely viva questions and answers

**Q: What is the research gap?**
A: Carbon-aware shifting mostly uses grid CI alone and treats jobs independently, so jobs herd into the same hours. Renewable-aware schedulers use on-site solar but not grid CI. Nobody in a simple reproducible CloudSim study combined grid CI, on-site solar and capacity in one scheduler and measured carbon versus delay.

**Q: Why does delaying a job reduce carbon but not energy?**
A: Energy depends on the work done (core-hours × power); that is the same whenever the job runs. Carbon = energy × CI, and CI depends on the hour.

**Q: What is novel in RECAS compared to Wiesner et al.?**
A: Three things: it uses *marginal* grid draw (so on-site solar counts, and solar used by earlier jobs is not counted twice), it keeps a capacity calendar with 10 % headroom (no herding), and it is implemented and evaluated inside CloudSim Plus with real data.

**Q: Why did you choose CloudSim Plus?**
A: It is on the allowed list, maintained, written in modern Java, and has host power models and an event-driven broker we could extend. GreenCloud is packet-level, built on NS-2 and hard to install; we didn't need network detail.

**Q: How exactly do you use CloudSim Plus? Isn't the scheduling outside it?**
A: Planning (choosing sⱼ) happens in arrival order with only past information and forecasts, which is equivalent to deciding online at each arrival. *Execution* is in CloudSim Plus: our broker extends `DatacenterBrokerSimple`, schedules custom events, places Cloudlets on hosts, and queues them when hosts are full. The host power model is CloudSim's `PowerModelHostSimple`, and the meter is driven by Cloudlet start/finish events. That is why greedy's herding shows up as real queueing and missed deadlines.

**Q: Why one big VM per host instead of one VM per job?**
A: CloudSim Plus's retry of failed VM creation is global and not designed for thousands of delayed VMs. A host-sized VM with a space-shared scheduler gives exact per-core accounting, like containers on a host. Each job is still a Cloudlet with its own cores and length.

**Q: How is carbon computed?**
A: Between two events the busy cores are constant. Each host's power is P(u) if busy, otherwise idle power (FIFO) or sleep power. Sum the hosts, × PUE, subtract on-site solar (not below zero), × the actual CI of that hour, × time. Intervals are split at hour boundaries.

**Q: Why use the actual CI for accounting and the forecast for scheduling?**
A: In reality you only know forecasts when you decide, but the emissions follow what really happens. This way forecast errors appear in the results (experiment E3).

**Q: Why does RECAS keep 10 % headroom?**
A: Urgent jobs arrive unannounced and must start within 15 minutes. If the plan used 100 % of cores in clean hours, urgent jobs would queue. That headroom is why urgent misses drop from 11.4 % to 1.3 %.

**Q: RECAS saves the same carbon as greedy. So what is the benefit?**
A: The same savings with 8× fewer missed deadlines and 9× fewer missed urgent jobs; a scheduler that breaks SLAs would not be deployed. And with significant on-site solar RECAS saves *more* (e.g. France +3.8 % vs −8.5 %).

**Q: Why does France gain almost nothing?**
A: The French grid is nuclear: low and flat CI (daily range 18 g/kWh). There is little to gain by moving in time; the extra energy from shifting can even outweigh it.

**Q: Why can shifting increase emissions with short slack?**
A: Concentrating load makes packing less efficient: more partly-filled hosts are awake (5.75 → ~6.1 on average), so energy rises by 1–4 %. With only 2–4 h slack the CI gain is too small to compensate.

**Q: What happens with forecast errors?**
A: Savings shrink; with σ = 0.3 they mostly disappear except in California. Our noise is independent per hour, which is harsher than real forecasts (errors are correlated, so the ranking of hours is better preserved). RECAS degrades more slowly because solar and capacity also drive its choice.

**Q: Is the problem NP-hard? Why a heuristic?**
A: It contains capacity-constrained scheduling (like bin packing over time) as a special case, so exact optimisation does not scale, and decisions must be online anyway. RECAS is a greedy online heuristic: planning a job costs (number of candidate starts × slots per job), milliseconds for a week.

**Q: How did you make results statistically fair?**
A: Same seed gives the same week and the same jobs for every policy and region (paired comparison). 10 random weeks of 2020 for E1, 5 for sweeps; we report mean ± std and compare policies per seed. All policies are measured over the same time window.

**Q: Why Poisson arrivals and log-normal runtimes?**
A: Poisson is the standard model for independent submissions; log-normal runtimes give many short and few long jobs, as in cluster traces. A limitation is that we have no daily submission pattern; a real trace (Google, Alibaba) is future work.

**Q: Where does the data come from?**
A: The dataset published with Wiesner et al. (Middleware 2021): production per energy source from ENTSO-E (Europe) and CAISO (California) for 2020, converted to CI with IPCC emission factors. We average it to hourly values.

**Q: Average vs marginal CI?**
A: We use *average* CI (the mix of all generators). The *marginal* emission factor (which plant responds to extra load) can differ. This is a known limitation in this research area.

**Q: What would you do next?**
A: Adapt the headroom to the load, use real forecasts (e.g. CarbonCast), let jobs pause and resume, add batteries, combine time and location shifting, and use a real cluster trace.

**Q: What was your individual contribution / did you use AI?**
A: Answer honestly and match the acknowledgment in the report: a generative AI assistant helped with literature search, drafting and implementing the code, under our direction. Be ready to explain any file in section 4 and to run the code (section 9).

---

## 8. Limitations to state before they are asked

Simulation only (10 hosts, synthetic workload); no host wake-up delay or energy; no network, storage, batteries or embodied carbon; jobs cannot pause and resume; no spatial shifting; average not marginal CI; i.i.d. forecast noise; planning uses a fluid power model while execution uses first-fit, so plan and reality can differ slightly.

---

## 9. Live demo in the viva

```bash
cd simulator
mvn -q compile exec:java -Dexec.args=smoke     # 48 runs in ~8 s
cd ..
python analysis/quick_summary.py results/smoke.csv
```

This prints carbon, energy, delay and missed deadlines per region and policy. Point at a CloudSim Plus class used in `SimulationRun.java` and at `marginalCarbon` in `Schedulers.java`.

On this PC, Java and Maven live in `D:\CC Research\tools\` (portable). In Git Bash:

```bash
export JAVA_HOME="/d/CC Research/tools/jdk/jdk-21.0.12.1+1"
export PATH="$JAVA_HOME/bin:/d/CC Research/tools/maven/apache-maven-3.9.9/bin:$PATH"
```

---

## 10. Before submitting

- Fill in department, institute, city and Phalak's email in `report/main.tex` (the `{...}` placeholders), and the GitHub link on the last slide.
- Check every reference on Google Scholar (author lists, volume and page numbers).
- Make sure the AI acknowledgment matches how you actually worked.
