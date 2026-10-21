"""Quick statistics of the Alibaba 2018 batch_task trace (used to decide how to map it to our data center)."""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
cols = ["task_name", "instance_num", "job_name", "task_type", "status", "start_time", "end_time", "plan_cpu", "plan_mem"]
df = pd.read_csv(ROOT / "data/raw/alibaba2018/batch_task.csv", header=None, names=cols,
                 usecols=["instance_num", "job_name", "status", "start_time", "end_time", "plan_cpu"],
                 dtype={"instance_num": "float32", "job_name": "string", "status": "category",
                        "start_time": "float64", "end_time": "float64", "plan_cpu": "float32"})
print("rows", len(df), df.status.value_counts().to_dict())
df = df[(df.status == "Terminated") & (df.start_time > 0) & (df.end_time > df.start_time) & df.plan_cpu.notna()]
df["cpu_core_s"] = df.instance_num * df.plan_cpu / 100 * (df.end_time - df.start_time)
g = df.groupby("job_name").agg(start=("start_time", "min"), end=("end_time", "max"), core_s=("cpu_core_s", "sum"),
                               tasks=("plan_cpu", "size"))
g["makespan_h"] = (g.end - g.start) / 3600
g["cores"] = g.core_s / (g.end - g.start)
print("jobs", len(g), "trace span days", (g.end.max() - g.start.min()) / 86400)
q = [0.1, 0.25, 0.5, 0.75, 0.9, 0.99]
print("makespan h quantiles", g.makespan_h.quantile(q).round(3).to_dict())
print("avg cores quantiles", g.cores.quantile(q).round(2).to_dict())
for lo in [0, 1 / 60, 5 / 60, 0.25]:
    s = g[g.makespan_h >= lo]
    print(f"makespan >= {lo*60:.0f} min: {len(s)} jobs, share of core-hours {s.core_s.sum()/g.core_s.sum()*100:.1f} %, "
          f"cores<=32: {(s.cores <= 32).mean()*100:.1f} %")
day = (g.start // 86400).astype(int)
print("jobs per day", day.value_counts().sort_index().to_dict())
hour = ((g.start % 86400) // 3600).astype(int)
print("arrivals per hour of day", hour.value_counts().sort_index().to_dict())
