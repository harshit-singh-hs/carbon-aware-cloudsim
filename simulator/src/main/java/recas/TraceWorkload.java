package recas;

import java.io.IOException;
import java.io.UncheckedIOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.Random;

/**
 * Workload from the real Alibaba 2018 production cluster trace (cluster-trace-v2018).
 *
 * data/processed/alibaba2018_jobs.csv holds every Alibaba job of the 7 complete trace days with its
 * real arrival time, duration and CPU demand (built by analysis/prepare_trace.py). The Alibaba cluster
 * is far larger than our 10 hosts, so each run takes a random SAMPLE of these jobs: every job is kept
 * with the same probability p, chosen so the sampled jobs ask for `load` x all our cores on average.
 * Arrival times, durations and core counts are not changed.
 *
 * The trace has no deadlines, so (like other carbon-aware scheduling studies) we mark a random share
 * of the jobs as deferrable (deadline = arrival + duration + slack); the rest are urgent.
 */
public final class TraceWorkload {
    private static double[] arrival, duration;
    private static int[] cores;
    private static double traceCoreHours;

    private TraceWorkload() {}

    private static synchronized void load(Path dataDir) {
        if (arrival != null) return;
        try {
            List<String> lines = Files.readAllLines(dataDir.resolve("alibaba2018_jobs.csv"));
            int n = lines.size() - 1;
            arrival = new double[n];
            duration = new double[n];
            cores = new int[n];
            double coreH = 0;
            for (int i = 0; i < n; i++) {
                String[] p = lines.get(i + 1).split(",");
                arrival[i] = Double.parseDouble(p[0]);
                duration[i] = Double.parseDouble(p[1]);
                cores[i] = Integer.parseInt(p[2]);
                coreH += cores[i] * duration[i] / 3600;
            }
            traceCoreHours = coreH;
        } catch (IOException e) {
            throw new UncheckedIOException("run analysis/prepare_trace.py first", e);
        }
    }

    public static List<Job> generate(Config cfg, Path dataDir) {
        load(dataDir);
        Random rnd = new Random(cfg.seed * 7919L + 17);
        double wantedCoreHours = cfg.load * cfg.totalCores() * cfg.arrivalDays * 24.0;
        double p = Math.min(1.0, wantedCoreHours / traceCoreHours);
        double end = cfg.arrivalDays * 86400.0;

        List<Job> jobs = new ArrayList<>();
        for (int i = 0; i < arrival.length && arrival[i] < end; i++) {
            if (rnd.nextDouble() >= p) continue;
            boolean deferrable = rnd.nextDouble() < cfg.deferrableFraction;
            double slack = (deferrable ? cfg.slackHours : cfg.urgentGraceHours) * 3600;
            double a = arrival[i], d = duration[i];
            jobs.add(new Job(jobs.size(), a, d, cores[i], a + d + slack, deferrable));
        }
        return jobs;
    }
}
