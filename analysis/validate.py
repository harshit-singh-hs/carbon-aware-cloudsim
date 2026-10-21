"""
Independent check of the simulator. Re-implements the accounting and the scheduling policies in
Python and compares them with what the Java/CloudSim Plus runs wrote to results/examples/.

    python analysis/validate.py

Checks per example run (region x policy):
  A. execution: no job starts before it is planned or before it arrives, runs exactly its duration,
     no host ever has more than 32 busy cores, every job finishes
  B. energy: facility energy recomputed from the job timeline matches the CarbonMeter (per hour)
  C. carbon: grid energy x CI recomputed from B matches the CarbonMeter
  D. grid-greedy: every planned start equals an independent brute-force search
  E. RECAS: every planned start equals an independent re-implementation of the algorithm
All times are in seconds, as written by ExperimentRunner.
"""
from pathlib import Path
import math
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "results" / "examples"
# Defaults of Config.java
HOSTS, CORES, PMAX, PIDLE, PSLEEP, PUE = 10, 32, 350.0, 140.0, 10.0, 1.2
SLOT, HEADROOM = 900.0, 0.10
EPS = 0.01  # seconds


def ci_of(hourly, t):
    return hourly.ci.iat[min(len(hourly) - 1, int(t // 3600))]


def solar_of(hourly, t):
    return hourly.solar_kw.iat[min(len(hourly) - 1, int(t // 3600))]


def facility_kw(cores):
    """RECAS planning model: facility power when `cores` cores are busy (fluid consolidation)."""
    return (cores / CORES * PMAX + (HOSTS - cores / CORES) * PSLEEP) * PUE / 1000


def check_execution(jobs):
    errs = []
    if (jobs.start_s < 0).any() or (jobs.finish_s < 0).any():
        errs.append("unfinished jobs")
    if (jobs.start_s < jobs.planned_start_s - EPS).any():
        errs.append("job started before its planned start")
    if (jobs.planned_start_s < jobs.arrival_s - EPS).any():
        errs.append("job planned before arrival")
    # CloudSim Plus advances its clock in small steps, so a long job may finish ~1 s late; allow 2 s
    if ((jobs.finish_s - jobs.start_s - jobs.duration_s).abs() > 2).any():
        errs.append("runtime differs from duration")
    for h, g in jobs.groupby("host"):
        ev = sorted([(r.start_s, r.cores) for r in g.itertuples()] + [(r.finish_s, -r.cores) for r in g.itertuples()],
                    key=lambda e: (e[0], e[1]))
        busy = 0
        for _, d in ev:
            busy += d
            if busy > CORES:
                errs.append(f"host {h} over capacity ({busy} cores)")
                break
    return errs


def recompute_energy(jobs, hourly, sleeps):
    """Per-hour facility kWh and carbon from the job timeline (piecewise-constant power)."""
    n = len(hourly)
    ev = []
    for r in jobs.itertuples():
        ev.append((r.start_s, r.host, r.cores))
        ev.append((r.finish_s, r.host, -r.cores))
    ev.sort(key=lambda e: e[0])
    end = max(jobs.deadline_s.max(), jobs.finish_s.max())
    busy = [0] * HOSTS
    fac, carb = [0.0] * n, [0.0] * n
    last = 0.0

    def integrate(t0, t1):
        it = sum(PIDLE + (PMAX - PIDLE) * b / CORES if b > 0 else (PSLEEP if sleeps else PIDLE) for b in busy)
        kw = it * PUE / 1000
        t = t0
        while t < t1 - 1e-9:
            nxt = min(t1, (math.floor(t / 3600) + 1) * 3600)
            k = min(n - 1, int(t // 3600))
            hrs = (nxt - t) / 3600
            g = max(0.0, kw - hourly.solar_kw.iat[k])
            fac[k] += kw * hrs
            carb[k] += g * hrs * hourly.ci.iat[k]
            t = nxt

    for t, h, d in ev:
        integrate(last, t)
        last = t
        busy[h] += d
    integrate(last, end)
    return fac, carb


def candidates(r):
    if not r.deferrable:
        return [r.arrival_s]
    latest = r.deadline_s - r.duration_s
    c = [r.arrival_s]
    s = math.ceil(r.arrival_s / SLOT) * SLOT
    while s <= latest + 1e-6:
        c.append(s)
        s += SLOT
    return c


def greedy_plan(jobs, hourly):
    out = []
    for r in jobs.itertuples():
        best, bc = r.arrival_s, float("inf")
        for s in candidates(r):
            e, t, cost = s + r.duration_s, s, 0.0
            while t < e - 1e-9:
                nxt = min(e, (math.floor(t / 3600) + 1) * 3600)
                cost += ci_of(hourly, t) * (nxt - t)
                t = nxt
            if cost < bc - 1e-6:
                bc, best = cost, s
        out.append(best)
    return out


def recas_plan(jobs, hourly, inspect=None):
    """Re-implementation of Schedulers.Recas. `inspect(job, planned, costs)` is called for every
    deferrable job with the calendar before the job is added and the cost of each candidate start."""
    cap = math.floor(HOSTS * CORES * (1 - HEADROOM))
    planned = [0] * (int(math.ceil(len(hourly) * 3600 / SLOT)) + 1)
    out = []
    for r in jobs.itertuples():
        dur = r.duration_s
        if r.deferrable:
            best, bc = r.arrival_s, float("inf")
            costs = []
            for s in candidates(r):
                e, total, k, ok = s + dur, 0.0, int(s // SLOT), True
                while k * SLOT < e - 1e-9:
                    if k >= len(planned) or planned[k] + r.cores > cap:
                        ok = False
                        break
                    t0, t1 = max(s, k * SLOT), min(e, (k + 1) * SLOT)
                    mid = (t0 + t1) / 2
                    sol = solar_of(hourly, mid)
                    before = max(0.0, facility_kw(planned[k]) - sol)
                    after = max(0.0, facility_kw(planned[k] + r.cores) - sol)
                    total += (after - before) * (t1 - t0) / 3600 * ci_of(hourly, mid)
                    k += 1
                cost = total + 1e-6 * (s - r.arrival_s) if ok else float("inf")
                costs.append((s, cost))
                if cost < bc - 1e-6:
                    bc, best = cost, s
            if inspect is not None:
                inspect(r, list(planned), costs)
            start = best
        else:
            start = r.arrival_s
        k = int(start // SLOT)
        while k * SLOT < start + dur - 1e-9 and k < len(planned):
            planned[k] += r.cores
            k += 1
        out.append(start)
    return out


def main():
    rows = []
    for region in ["DE", "CA"]:
        for pol in ["FIFO", "ENERGY_AWARE", "GRID_GREEDY", "RECAS"]:
            jobs = pd.read_csv(EX / f"jobs_{region}_{pol}.csv").sort_values("id")
            hourly = pd.read_csv(EX / f"hourly_{region}_{pol}.csv")
            errs = check_execution(jobs)
            fac, carb = recompute_energy(jobs, hourly, sleeps=(pol != "FIFO"))
            e_err = max(abs(a - b) for a, b in zip(fac, hourly.facility_kwh))
            c_rel = abs(sum(carb) - hourly.carbon_g.sum()) / hourly.carbon_g.sum() * 100
            if pol in ("FIFO", "ENERGY_AWARE"):
                ref = list(jobs.arrival_s)
            elif pol == "GRID_GREEDY":
                ref = greedy_plan(jobs, hourly)
            else:
                ref = recas_plan(jobs, hourly)
            same = ((jobs.planned_start_s - pd.Series(ref, index=jobs.index)).abs() < EPS).mean()
            rows.append({"region": region, "policy": pol, "jobs": len(jobs),
                         "execution checks": "pass" if not errs else "; ".join(errs),
                         "max runtime deviation (s)": f"{(jobs.finish_s - jobs.start_s - jobs.duration_s).abs().max():.2f}",
                         "max hourly energy diff (kWh)": f"{e_err:.6f}",
                         "carbon diff (%)": f"{c_rel:.4f}",
                         "planned starts reproduced": f"{100 * same:.2f} %"})
    t = pd.DataFrame(rows)
    pd.set_option("display.width", 200)
    print(t.to_string(index=False))
    t.to_csv(ROOT / "results" / "validation.csv", index=False)


if __name__ == "__main__":
    main()
