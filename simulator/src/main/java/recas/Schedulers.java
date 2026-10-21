package recas;

import java.util.List;

/**
 * Temporal scheduling policies: each one decides the planned start time s_j of every job.
 * Jobs are handled one by one in arrival order, and a policy only uses information that exists
 * at the job's arrival time (the forecast and the jobs that arrived before). So this is an ONLINE
 * scheduler, even though we compute the decisions before handing the jobs to CloudSim Plus.
 */
public final class Schedulers {
    private Schedulers() {}

    public static void plan(List<Job> jobs, Config cfg, CarbonSignal signal) {
        switch (cfg.algorithm) {
            case FIFO, ENERGY_AWARE -> jobs.forEach(j -> j.plannedStart = j.arrival);
            case GRID_GREEDY -> jobs.forEach(j -> j.plannedStart = gridGreedy(j, cfg, signal));
            case RECAS -> new Recas(cfg, signal).planAll(jobs);
        }
    }

    /** Candidate start times: the arrival itself, then every slot boundary up to the latest start. */
    static double[] candidates(Job j, double slot) {
        if (!j.deferrable || j.latestStart() <= j.arrival) return new double[]{j.arrival};
        int n = (int) Math.floor((j.latestStart() - j.arrival) / slot) + 1;
        double first = Math.ceil(j.arrival / slot) * slot;
        double[] c = new double[n + 1];
        c[0] = j.arrival;
        int k = 1;
        for (double s = first; s <= j.latestStart() + 1e-6 && k < c.length; s += slot) c[k++] = s;
        return java.util.Arrays.copyOf(c, k);
    }

    /**
     * Baseline 3 (Wiesner et al., 2021): pick the start whose execution window has the lowest
     * average FORECAST grid carbon intensity. It ignores on-site solar and how full the hosts will be.
     */
    static double gridGreedy(Job j, Config cfg, CarbonSignal signal) {
        double best = j.arrival, bestCost = Double.MAX_VALUE;
        for (double s : candidates(j, cfg.slotSeconds)) {
            double cost = signal.integrateCiForecast(s, s + j.duration);
            if (cost < bestCost - 1e-6) { bestCost = cost; best = s; }
        }
        return best;
    }

    /**
     * Proposed policy: RECAS (Renewable- and Carbon-Aware Scheduler).
     *
     * It keeps a PLANNING CALENDAR of 15-minute slots holding how many cores are already promised
     * to earlier jobs. For each candidate start of a deferrable job it computes the job's
     * MARGINAL carbon: the extra grid energy the data center would draw because of this job,
     * times the forecast grid CI, summed over the job's slots. Key differences to the greedy baseline:
     *   1. On-site solar is free and carbon-free, so a slot whose solar is not yet used up costs ~0.
     *      Once earlier jobs have used the solar, the slot becomes expensive again (no "herding").
     *   2. Waking an extra host costs its idle power too, which favours filling hosts that are already on.
     *   3. A candidate is only allowed if the slot keeps `headroom` cores free for urgent jobs.
     * Urgent jobs always start on arrival but are written into the calendar too.
     */
    static final class Recas {
        private final Config cfg;
        private final CarbonSignal signal;
        private final double slot;
        private final int[] plannedCores;
        private final int capacity;

        Recas(Config cfg, CarbonSignal signal) {
            this.cfg = cfg;
            this.signal = signal;
            this.slot = cfg.slotSeconds;
            this.plannedCores = new int[(int) Math.ceil(signal.hours() * 3600 / slot) + 1];
            this.capacity = (int) Math.floor(cfg.totalCores() * (1 - cfg.headroom));
        }

        void planAll(List<Job> jobs) {
            for (Job j : jobs) {
                j.plannedStart = j.deferrable ? choose(j) : j.arrival;
                reserve(j);
            }
        }

        private double choose(Job j) {
            double best = j.arrival, bestCost = Double.MAX_VALUE;
            for (double s : candidates(j, slot)) {
                double cost = marginalCarbon(j, s);
                if (cost < bestCost - 1e-6) { bestCost = cost; best = s; }
            }
            return best;   // if no candidate fits, best stays at arrival (it will queue in the broker)
        }

        /**
         * Facility power (kW) the data center draws when `cores` cores are busy, assuming jobs are
         * consolidated. A host's idle power is shared per core (fluid approximation): a job using
         * 8 of 32 cores is charged 8/32 of a host's idle power. Charging the whole idle power to the
         * job that happens to wake a host would make RECAS avoid empty (but clean) hours.
         */
        private double facilityKw(int cores) {
            double hostsOn = cores / (double) cfg.coresPerHost;
            double itW = hostsOn * cfg.pMaxW + (cfg.numHosts - hostsOn) * cfg.pSleepW;
            return itW * cfg.pue / 1000.0;
        }

        /** Extra gCO2 caused by running job j from time s, or +infinity if capacity would be exceeded. */
        private double marginalCarbon(Job j, double s) {
            double end = s + j.duration, total = 0;
            for (int k = (int) (s / slot); k * slot < end - 1e-9; k++) {
                if (k >= plannedCores.length) return Double.MAX_VALUE;
                if (plannedCores[k] + j.cores > capacity) return Double.MAX_VALUE;
                double t0 = Math.max(s, k * slot), t1 = Math.min(end, (k + 1) * slot);
                double mid = (t0 + t1) / 2, solar = signal.solarForecastKw(mid);
                double before = Math.max(0, facilityKw(plannedCores[k]) - solar);
                double after = Math.max(0, facilityKw(plannedCores[k] + j.cores) - solar);
                total += (after - before) * (t1 - t0) / 3600.0 * signal.ciForecast(mid);   // kWh x g/kWh
            }
            // tiny tie-breaker: among equally clean options prefer the earlier one (less delay)
            return total + 1e-6 * (s - j.arrival);
        }

        private void reserve(Job j) {
            double end = j.plannedStart + j.duration;
            for (int k = (int) (j.plannedStart / slot); k * slot < end - 1e-9 && k < plannedCores.length; k++) {
                plannedCores[k] += j.cores;
            }
        }
    }
}
