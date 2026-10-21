package recas;

import ch.qos.logback.classic.Level;
import org.cloudsimplus.util.Log;

import java.io.IOException;
import java.io.PrintWriter;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;

import static recas.Config.Algorithm.*;

/**
 * Runs all experiments and writes one CSV per experiment to results/.
 *   mvn -q compile exec:java                 -> every experiment
 *   mvn -q compile exec:java -Dexec.args=smoke -> one quick run per policy (sanity check)
 *
 *  E1 main      : 4 regions x 4 policies x 10 seeds (default settings)
 *  E2 slack     : slack 2..24 h               (RQ2: how much flexibility is needed?)
 *  E3 forecast  : forecast error 0..30 %      (RQ3: robustness)
 *  E4 load      : data-center load 30..85 %   (capacity-awareness)
 *  E5 pv        : on-site solar size 0..100 % (renewable-awareness)
 *  examples     : per-job and hourly traces of one week, for the timeline figures
 */
public class ExperimentRunner {
    static final String[] REGIONS = {"DE", "GB", "FR", "CA"};
    static final Path ROOT = Path.of("..").toAbsolutePath().normalize();
    static final Path DATA = ROOT.resolve("data/processed");
    static final Path OUT = ROOT.resolve("results");

    public static void main(String[] args) throws Exception {
        Log.setLevel(Level.OFF);
        Files.createDirectories(OUT);
        String mode = args.length > 0 ? args[0] : "all";
        long t0 = System.currentTimeMillis();

        if (mode.equals("smoke")) {
            runAll("smoke", sweep(Config.Algorithm.values(), 3, null, null));
        } else if (mode.equals("examples")) {
            examples();
        } else {
            runAll("e1_main", sweep(new Config.Algorithm[]{FIFO, ENERGY_AWARE, GRID_GREEDY, RECAS}, 10, null, null));
            Config.Algorithm[] shifting = {ENERGY_AWARE, GRID_GREEDY, RECAS};
            runAll("e2_slack", sweep(shifting, 5, (c, v) -> c.slackHours = v, new double[]{2, 4, 8, 12, 24}));
            runAll("e3_forecast", sweep(shifting, 5, (c, v) -> c.forecastError = v, new double[]{0, 0.1, 0.2, 0.3}));
            runAll("e4_load", sweep(shifting, 5, (c, v) -> c.load = v, new double[]{0.3, 0.5, 0.7, 0.85}));
            runAll("e5_pv", sweep(shifting, 5, (c, v) -> c.pvRatio = v, new double[]{0, 0.25, 0.5, 1.0}));
            double seconds = (System.currentTimeMillis() - t0) / 1000.0;
            Files.writeString(OUT.resolve("run_info.json"), String.format(java.util.Locale.ROOT,
                    "{\"seconds\": %.0f, \"threads\": %d}%n", seconds, Math.max(1, Runtime.getRuntime().availableProcessors() - 1)));
            examples();
        }
        System.out.printf("done in %.1f s%n", (System.currentTimeMillis() - t0) / 1000.0);
    }

    static Config cfg(String region, Config.Algorithm a, long seed) {
        Config c = new Config();
        c.region = region; c.algorithm = a; c.seed = seed;
        return c;
    }

    interface Setter { void set(Config c, double v); }

    static List<Config> sweep(Config.Algorithm[] algs, int seeds, Setter setter, double[] values) {
        List<Config> out = new ArrayList<>();
        double[] vals = values == null ? new double[]{Double.NaN} : values;
        for (double v : vals)
            for (String r : REGIONS)
                for (Config.Algorithm a : algs)
                    for (long s = 1; s <= seeds; s++) {
                        Config c = cfg(r, a, s);
                        if (setter != null) setter.set(c, v);
                        out.add(c);
                    }
        return out;
    }

    /** Runs the configurations in parallel (each run has its own CloudSimPlus instance). */
    static void runAll(String name, List<Config> cfgs) throws Exception {
        int threads = Math.max(1, Runtime.getRuntime().availableProcessors() - 1);
        ExecutorService pool = Executors.newFixedThreadPool(threads);
        List<Future<Map<String, Object>>> futures = new ArrayList<>();
        for (Config c : cfgs) futures.add(pool.submit(() -> new SimulationRun(c, DATA).metrics()));
        List<Map<String, Object>> rows = new ArrayList<>();
        for (Future<Map<String, Object>> f : futures) rows.add(f.get());
        pool.shutdown();
        writeCsv(OUT.resolve(name + ".csv"), rows);
        System.out.printf("%-12s %4d runs written%n", name, rows.size());
    }

    /** Detailed traces of one week for the timeline figures. */
    static void examples() throws IOException {
        Path dir = OUT.resolve("examples");
        Files.createDirectories(dir);
        for (String r : new String[]{"DE", "CA"})
            for (Config.Algorithm a : Config.Algorithm.values()) {
                SimulationRun run = new SimulationRun(cfg(r, a, 3), DATA);
                try (PrintWriter w = new PrintWriter(Files.newBufferedWriter(dir.resolve("jobs_" + r + "_" + a + ".csv")))) {
                    // times in seconds at full precision, so analysis/validate.py can reproduce every decision exactly
                    w.println("id,arrival_s,duration_s,cores,deadline_s,deferrable,planned_start_s,start_s,finish_s,host");
                    for (Job j : run.jobs)
                        w.printf(java.util.Locale.ROOT, "%d,%.3f,%.3f,%d,%.3f,%b,%.3f,%.3f,%.3f,%d%n", j.id, j.arrival,
                                j.duration, j.cores, j.deadline, j.deferrable, j.plannedStart, j.actualStart, j.finish, j.host);
                }
                try (PrintWriter w = new PrintWriter(Files.newBufferedWriter(dir.resolve("hourly_" + r + "_" + a + ".csv")))) {
                    w.println("hour,ci,solar_kw,facility_kwh,grid_kwh,carbon_g,busy_cores");
                    CarbonMeter m = run.meter;
                    for (int h = 0; h < run.signal.hours(); h++)
                        w.printf(java.util.Locale.ROOT, "%d,%.9f,%.9f,%.6f,%.6f,%.4f,%.4f%n", h, run.signal.ci(h * 3600.0),
                                run.signal.solarKw(h * 3600.0), m.hFacility[h], m.hGrid[h], m.hCarbon[h], m.hBusyCoreH[h]);
                }
            }
        System.out.println("examples     written");
    }

    static void writeCsv(Path file, List<Map<String, Object>> rows) throws IOException {
        try (PrintWriter w = new PrintWriter(Files.newBufferedWriter(file))) {
            w.println(String.join(",", rows.get(0).keySet()));
            for (Map<String, Object> r : rows) {
                List<String> cells = new ArrayList<>();
                for (Object v : r.values())
                    cells.add(v instanceof Double d ? String.format(java.util.Locale.ROOT, "%.6f", d) : String.valueOf(v));
                w.println(String.join(",", cells));
            }
        }
    }
}
