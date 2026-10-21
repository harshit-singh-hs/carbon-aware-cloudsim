# RECAS: Renewable- and Carbon-Aware Scheduling in Cloud Data Centers

Course research project. RECAS delays **deferrable batch jobs** into hours when electricity is cleaner, using both the **grid carbon intensity** and the data center's **own solar panels**, while respecting **host capacity** so urgent jobs are not blocked. It is implemented on **CloudSim Plus 8.5.7** and evaluated with real 2020 grid data for Germany, Great Britain, France and California.

**Authors:** Harshit Singh, Phalak Mehta

![Architecture](figures/fig_architecture.png)

## Key results (E1, mean of 10 random weeks of 2020)

| Region | FIFO → RECAS carbon | Energy-aware → RECAS carbon | Missed deadlines, greedy → RECAS |
|---|---|---|---|
| Germany | −29.6 % | −5.9 % | 5.8 % → 0.9 % |
| Great Britain | −27.8 % | −3.4 % | 5.2 % → 0.8 % |
| France | −26.6 % | −0.7 % | 5.4 % → 0.6 % |
| California | −35.0 % | −12.2 % | 7.0 % → 0.7 % |

RECAS matches the carbon savings of carbon-intensity-only ("grid-greedy") shifting, misses about 8× fewer deadlines, and beats greedy shifting when on-site solar is large. Full tables are in `results/` and in the report.

## Repository layout

```
analysis/
  prepare_data.py    downloads raw data, builds hourly CI + solar series   (step 1)
  plots.py           all result figures and tables                          (step 3)
  diagrams.py        architecture, sequence and RECAS example diagrams
  quick_summary.py   prints a compact table of any results CSV
simulator/           Java 21 + Maven project (CloudSim Plus)                  (step 2)
  src/main/java/recas/
    Config.java             all parameters of one run, the four policies
    Job.java                one batch job
    WorkloadGenerator.java  Poisson job stream
    CarbonSignal.java       actual + forecast CI and on-site solar
    Schedulers.java         FIFO, energy-aware, grid-greedy and RECAS planning
    CarbonAwareBroker.java  CloudSim Plus broker that releases and places jobs
    CarbonMeter.java        event-driven energy and carbon accounting
    SimulationRun.java      builds the data center and runs one simulation
    ExperimentRunner.java   experiments E1-E5 (1,180 runs) -> results/*.csv
results/             CSV output of every run, tables, example traces
figures/             PDF (report) and PNG (slides) figures
report/              IEEE LaTeX report (main.tex) and compiled PDF
slides/              presentation (.pptx, .pdf) and its generator
docs/                viva guide
```

## How to reproduce

Requirements: JDK 21+, Maven 3.9+, Python 3.10+ with `pandas` and `matplotlib`.

```bash
# 1. data (downloads ~28 MB from the Let's Wait Awhile repository)
python analysis/prepare_data.py

# 2. simulations (about 3 minutes on a laptop)
cd simulator
mvn -q compile exec:java                      # all experiments
mvn -q compile exec:java -Dexec.args=smoke    # quick check: 48 runs
cd ..

# 3. figures and tables
python analysis/plots.py
python analysis/diagrams.py                   # needs Chrome or Edge for PDF/PNG export
```

The compiled report is `report/RECAS_report.pdf`. To rebuild it, run `pdflatex main.tex` twice in `report/`, or on Overleaf upload `report/main.tex`, `report/table_main.tex` and the figure PDFs it uses (in a `figures/` folder).

## Data

Hourly carbon intensity and solar production for 2020 are taken from the dataset published with
P. Wiesner et al., "Let's Wait Awhile: How Temporal Workload Shifting Can Reduce Carbon Emissions in the Cloud", ACM Middleware 2021 ([repository](https://github.com/dos-group/lets-wait-awhile)), derived from ENTSO-E and CAISO. The data is downloaded by `prepare_data.py` and not redistributed here.

## Use of generative AI

As required by the course rules, we acknowledge that a generative AI assistant was used for literature search, for drafting text, and to help implement the simulator and analysis scripts. See the acknowledgment section of the report.
