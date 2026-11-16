# RECAS: Renewable- and Carbon-Aware Scheduling in Cloud Data Centers

Course research project. RECAS delays **deferrable batch jobs** into hours when electricity is cleaner, using both the **grid carbon intensity** and the data center's **own solar panels**, while respecting **host capacity** so urgent jobs are not blocked. It is implemented on **CloudSim Plus 8.5.7** and evaluated with **real data only**: 2020 grid carbon intensity and solar production for Germany, Great Britain, France and California, and real batch jobs from the **Alibaba 2018 production cluster trace**.

**Authors:** Harshit Singh, Phalak Mehta

![Architecture](figures/fig_architecture.png)

## Pipeline

![Pipeline](figures/fig_pipeline.png)

## Key results

Mean of 10 random weeks of 2020, about 6,200 real Alibaba jobs per week, 1,180 runs in total. This section is generated from `results/numbers.json`.

| Region | RECAS vs FIFO | RECAS vs energy-aware | Grid-greedy vs energy-aware |
|---|---|---|---|
| Germany | −33.7 % | −5.8 % | −6.1 % |
| Great Britain | −33.2 % | −5.8 % | −6.8 % |
| France | −32.2 % | −3.8 % | −3.1 % |
| California | −38.3 % | −9.7 % | −10.4 % |

- Compared with FIFO, RECAS emits 32.2–38.3 % less CO₂.
- Missed deadlines: RECAS 0.8 %, grid-greedy 6.0 %, energy-aware (no shifting) 2.6 %.
- An independent Python re-implementation (`analysis/validate.py`) reproduces 100 % of the scheduling decisions and all energy and carbon numbers.

Full tables: `results/table_main.csv`, `results/table_sensitivity.csv`, and the report.

## Repository layout

```
analysis/
  prepare_data.py    downloads grid data, builds hourly CI + solar series        (step 1)
  prepare_trace.py   downloads the Alibaba 2018 trace, builds the job list        (step 1)
  validate.py        independent re-implementation that checks the simulator     (step 3)
  plots.py           result figures and tables                                    (step 3)
  diagrams.py        architecture, sequence and RECAS-decision diagrams           (step 3)
  report_numbers.py  every number used in report and slides -> numbers.tex/.json (step 4)
  render_docs.py     fills README and viva guide from the numbers                 (step 5)
simulator/           Java 21 + Maven project (CloudSim Plus)                       (step 2)
  src/main/java/recas/
    Config.java             all parameters of one run, the four policies
    Job.java                one batch job
    TraceWorkload.java      samples real jobs from the Alibaba trace
    CarbonSignal.java       actual + forecast CI and on-site solar
    Schedulers.java         FIFO, energy-aware, grid-greedy and RECAS planning
    CarbonAwareBroker.java  CloudSim Plus broker that releases and places jobs
    CarbonMeter.java        event-driven energy and carbon accounting
    SimulationRun.java      builds the data center and runs one simulation
    ExperimentRunner.java   experiments E1-E5 -> results/*.csv
results/             CSV output of every run, tables, validation, example traces
figures/             PDF (report) and PNG (slides) figures
report/              IEEE LaTeX report and compiled PDF
slides/              presentation (.pptx, .pdf) and its generator
docs/                viva guide
```

## How to reproduce

Requirements: JDK 21+, Maven 3.9+, Python 3.10+ with `pandas` and `matplotlib`, Chrome or Edge (diagram export).

```bash
python analysis/prepare_data.py       # grid data (~28 MB download)
python analysis/prepare_trace.py      # Alibaba trace (~130 MB download)
cd simulator && mvn -q compile exec:java && cd ..     # all experiments
python analysis/validate.py
python analysis/plots.py
python analysis/diagrams.py
python analysis/report_numbers.py
python analysis/render_docs.py
```

The compiled report is `report/RECAS_report.pdf`; to rebuild it run `pdflatex main.tex` twice in `report/`.

## Data

- Grid carbon intensity and solar production, 2020: dataset of P. Wiesner et al., "Let's Wait Awhile", ACM Middleware 2021 ([repository](https://github.com/dos-group/lets-wait-awhile)), derived from ENTSO-E and CAISO.
- Workload: Alibaba cluster-trace-v2018 ([alibaba/clusterdata](https://github.com/alibaba/clusterdata)).

Both are downloaded by the scripts and not redistributed here. The trace has no deadlines, so 60 % of the jobs are marked deferrable (12 h slack) and the rest urgent.

## Use of generative AI

Generative AI tools were used for literature search, drafting and coding assistance, as permitted by the course guidelines.
