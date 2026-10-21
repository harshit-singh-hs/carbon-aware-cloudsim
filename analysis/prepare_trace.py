"""
Step 1b of the pipeline: turn the real Alibaba 2018 cluster trace into the job list the simulator uses.

Input  (data/raw/alibaba2018/, downloaded if missing, ~130 MB):
    batch_task.csv  one row per task of the Alibaba production cluster, 8 days (cluster-trace-v2018)
Output (data/processed/):
    alibaba2018_jobs.csv   arrival_s, duration_s, cores   (one row per Alibaba job)
    trace_summary.csv      statistics used in the report

Mapping (each Alibaba job = one batch job in our data center):
    arrival  = earliest start of the job's tasks, measured from the start of trace day 1
    duration = makespan (latest task end - earliest task start)
    cores    = average CPU demand = sum(instances x plan_cpu/100 x task time) / makespan,
               rounded and capped at one host (32 cores)
We keep the 7 complete days (days 1-7), finished jobs only, and jobs of 5 minutes to 24 hours
(jobs under 5 minutes are 88 % of jobs but under 10 % of the work, and cannot gain from shifting).
"""
from pathlib import Path
import tarfile
import urllib.request
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "alibaba2018"
OUT = ROOT / "data" / "processed"
URL = "http://aliopentrace.oss-cn-beijing.aliyuncs.com/v2018Traces/batch_task.tar.gz"
DAY = 86400
MIN_S, MAX_S, MAX_CORES = 300, 86400, 32


def download():
    RAW.mkdir(parents=True, exist_ok=True)
    csv = RAW / "batch_task.csv"
    if csv.exists():
        return csv
    tgz = RAW / "batch_task.tar.gz"
    if not tgz.exists():
        print("downloading Alibaba 2018 batch_task trace (130 MB) ...")
        urllib.request.urlretrieve(URL, tgz)
    with tarfile.open(tgz) as t:
        t.extract("batch_task.csv", RAW, filter="data")
    return csv


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    cols = ["task_name", "instance_num", "job_name", "task_type", "status", "start_time", "end_time", "plan_cpu", "plan_mem"]
    df = pd.read_csv(download(), header=None, names=cols,
                     usecols=["instance_num", "job_name", "status", "start_time", "end_time", "plan_cpu"],
                     dtype={"instance_num": "float64", "job_name": "string", "status": "category",
                            "start_time": "float64", "end_time": "float64", "plan_cpu": "float64"})
    n_tasks = len(df)
    df = df[(df.status == "Terminated") & (df.start_time > 0) & (df.end_time > df.start_time) & df.plan_cpu.notna()]
    df["core_s"] = df.instance_num * df.plan_cpu / 100 * (df.end_time - df.start_time)
    jobs = df.groupby("job_name").agg(start=("start_time", "min"), end=("end_time", "max"), core_s=("core_s", "sum"))
    n_jobs = len(jobs)
    jobs["duration_s"] = jobs.end - jobs.start
    week = jobs[(jobs.start >= DAY) & (jobs.start < 8 * DAY)]
    jobs = week[(week.duration_s >= MIN_S) & (week.duration_s <= MAX_S)].copy()
    work_kept_pct = jobs.core_s.sum() / week.core_s.sum() * 100
    raw_cores = jobs.core_s / jobs.duration_s
    jobs["cores"] = np.clip(np.round(raw_cores), 1, MAX_CORES).astype(int)
    jobs["arrival_s"] = (jobs.start - DAY).round(0)
    jobs["duration_s"] = jobs.duration_s.round(0)
    jobs = jobs.sort_values("arrival_s")
    jobs[["arrival_s", "duration_s", "cores"]].to_csv(OUT / "alibaba2018_jobs.csv", index=False)

    summary = {
        "trace_tasks": n_tasks, "trace_jobs": n_jobs, "week_jobs": len(week), "kept_jobs": len(jobs),
        "work_kept_pct": work_kept_pct,
        "median_duration_min": jobs.duration_s.median() / 60, "mean_duration_min": jobs.duration_s.mean() / 60,
        "p90_duration_min": jobs.duration_s.quantile(0.9) / 60,
        "median_cores": jobs.cores.median(), "mean_cores": jobs.cores.mean(),
        "share_capped_pct": (raw_cores > MAX_CORES).mean() * 100,
        "core_hours": (jobs.cores * jobs.duration_s).sum() / 3600,
    }
    pd.DataFrame([summary]).round(3).to_csv(OUT / "trace_summary.csv", index=False)
    for k, v in summary.items():
        print(f"{k:22s} {v:,.2f}" if isinstance(v, float) else f"{k:22s} {v:,}")


if __name__ == "__main__":
    main()
