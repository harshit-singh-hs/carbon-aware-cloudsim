package recas;

/**
 * All parameters of one simulation run. Defaults are the "main experiment" setting
 * (Table II in the report). Every experiment changes one or two fields and keeps the rest.
 */
public class Config {
    // ---- what to run ----
    public String region = "DE";           // DE, GB, FR or CA (file data/processed/<region>_hourly.csv)
    public Algorithm algorithm = Algorithm.RECAS;
    public long seed = 1;                  // picks the week of 2020 and the sample of trace jobs

    // ---- data center (CloudSim Plus hosts) ----
    public int numHosts = 10;
    public int coresPerHost = 32;          // PEs per host
    public double mipsPerCore = 1000;
    public double pMaxW = 350;             // host power at 100 % CPU (W)
    public double pIdleW = 140;            // host power when on but idle (W), 40 % of peak
    public double pSleepW = 10;            // host power in sleep state (W)
    public double pue = 1.2;               // facility power = IT power x PUE (cooling etc.)
    public double pvRatio = 0.5;           // on-site solar peak = pvRatio x IT peak power

    // ---- workload (real jobs sampled from the Alibaba 2018 trace, see TraceWorkload) ----
    public int arrivalDays = 7;            // the 7 complete days of the trace
    public double load = 0.5;              // sample size: average fraction of all cores the jobs ask for
    public double deferrableFraction = 0.6;// share of jobs that are deferrable batch jobs
    public double slackHours = 12;         // extra time a deferrable job may wait
    public double urgentGraceHours = 0.25; // urgent jobs must start within 15 minutes

    // ---- scheduler ----
    public double forecastError = 0.0;     // std-dev of multiplicative forecast noise (0.1 = 10 %)
    public double slotSeconds = 900;       // RECAS / greedy plan in 15-minute slots
    public double headroom = 0.10;         // RECAS keeps 10 % of cores free for urgent jobs

    public double itPeakKw() { return numHosts * pMaxW / 1000.0; }
    public double pvPeakKw() { return pvRatio * itPeakKw(); }
    public int totalCores() { return numHosts * coresPerHost; }

    public Config copy() {
        Config c = new Config();
        c.region = region; c.algorithm = algorithm; c.seed = seed;
        c.numHosts = numHosts; c.coresPerHost = coresPerHost; c.mipsPerCore = mipsPerCore;
        c.pMaxW = pMaxW; c.pIdleW = pIdleW; c.pSleepW = pSleepW; c.pue = pue; c.pvRatio = pvRatio;
        c.arrivalDays = arrivalDays; c.load = load; c.deferrableFraction = deferrableFraction;
        c.slackHours = slackHours; c.urgentGraceHours = urgentGraceHours;
        c.forecastError = forecastError; c.slotSeconds = slotSeconds; c.headroom = headroom;
        return c;
    }

    /** The four scheduling policies compared in the study. */
    public enum Algorithm {
        /** Run every job on arrival, spread jobs over all hosts, idle hosts stay on. */
        FIFO,
        /** Run on arrival, but consolidate jobs on few hosts and put idle hosts to sleep. */
        ENERGY_AWARE,
        /** Energy-aware + shift deferrable jobs to the lowest forecast grid CI window (Wiesner et al. 2021). */
        GRID_GREEDY,
        /** Proposed: shift to the lowest MARGINAL carbon window using on-site solar, grid CI and free capacity. */
        RECAS;

        public boolean consolidates() { return this != FIFO; }
        public boolean sleepsIdleHosts() { return this != FIFO; }
    }
}
