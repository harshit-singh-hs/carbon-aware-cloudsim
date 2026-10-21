package recas;

import java.util.ArrayList;
import java.util.List;
import java.util.Random;

/**
 * Generates a synthetic batch workload for one week.
 *  - arrivals: Poisson process (random independent submissions)
 *  - cores:    1, 2, 4 or 8 with probabilities 40/30/20/10 %
 *  - duration: log-normal, median 1.5 h, clipped to [15 min, 12 h]
 *  - a share of jobs is deferrable (deadline = arrival + duration + slack), the rest is urgent
 * The arrival rate is chosen so the jobs ask for `load` x all cores on average.
 */
public class WorkloadGenerator {
    private static final int[] CORES = {1, 2, 4, 8};
    private static final double[] CORE_PROB = {0.4, 0.3, 0.2, 0.1};
    private static final double MEDIAN_H = 1.5, SIGMA = 0.8, MIN_H = 0.25, MAX_H = 12;

    public static List<Job> generate(Config cfg) {
        Random rnd = new Random(cfg.seed * 7919L + 17);
        double meanCores = 0;
        for (int i = 0; i < CORES.length; i++) meanCores += CORES[i] * CORE_PROB[i];
        double meanHours = MEDIAN_H * Math.exp(SIGMA * SIGMA / 2);   // mean of the log-normal
        double jobsPerHour = cfg.load * cfg.totalCores() / (meanCores * meanHours);

        List<Job> jobs = new ArrayList<>();
        double t = 0, end = cfg.arrivalDays * 86400.0;
        while (true) {
            t += -Math.log(1 - rnd.nextDouble()) / jobsPerHour * 3600;   // exponential gap
            if (t >= end) break;
            int cores = pick(rnd);
            double hours = MEDIAN_H * Math.exp(SIGMA * rnd.nextGaussian());
            double duration = Math.round(Math.min(MAX_H, Math.max(MIN_H, hours)) * 60) * 60.0; // whole minutes
            boolean deferrable = rnd.nextDouble() < cfg.deferrableFraction;
            double slack = (deferrable ? cfg.slackHours : cfg.urgentGraceHours) * 3600;
            jobs.add(new Job(jobs.size(), t, duration, cores, t + duration + slack, deferrable));
        }
        return jobs;
    }

    private static int pick(Random rnd) {
        double u = rnd.nextDouble(), acc = 0;
        for (int i = 0; i < CORES.length; i++) {
            acc += CORE_PROB[i];
            if (u < acc) return CORES[i];
        }
        return CORES[CORES.length - 1];
    }
}
