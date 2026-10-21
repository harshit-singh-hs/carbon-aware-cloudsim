package recas;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.Random;

/**
 * The renewable / carbon signal. Holds one week (plus spill-over) of real hourly data for a region:
 *   ci(t)      grid carbon intensity in gCO2/kWh   (what the meter charges)
 *   solarKw(t) power from the data center's own solar panels
 * and the FORECAST versions of both, which are the only thing schedulers are allowed to see.
 * Forecast = actual x (1 + noise), noise ~ Normal(0, forecastError), drawn once per hour.
 */
public class CarbonSignal {
    private final double[] ci, solarKw, ciForecast, solarForecastKw;

    public CarbonSignal(Config cfg, Path dataDir) throws IOException {
        List<String> lines = Files.readAllLines(dataDir.resolve(cfg.region + "_hourly.csv"));
        int total = lines.size() - 1;
        Random rnd = new Random(cfg.seed);
        // The seed picks a random week of 2020 (same week for every algorithm and region with this seed).
        int maxStartDay = 365 - cfg.arrivalDays - 2;
        int startHour = rnd.nextInt(maxStartDay) * 24;
        int hours = Math.min(total - startHour, (cfg.arrivalDays + 4) * 24);

        ci = new double[hours];
        solarKw = new double[hours];
        ciForecast = new double[hours];
        solarForecastKw = new double[hours];
        Random noise = new Random(cfg.seed * 31 + 7);
        for (int h = 0; h < hours; h++) {
            String[] p = lines.get(1 + startHour + h).split(",");
            ci[h] = Double.parseDouble(p[1]);
            solarKw[h] = Double.parseDouble(p[2]) * cfg.pvPeakKw();
            ciForecast[h] = Math.max(0, ci[h] * (1 + cfg.forecastError * noise.nextGaussian()));
            solarForecastKw[h] = Math.max(0, solarKw[h] * (1 + cfg.forecastError * noise.nextGaussian()));
        }
    }

    private int hour(double t) { return Math.min(ci.length - 1, Math.max(0, (int) (t / 3600))); }

    public double ci(double t) { return ci[hour(t)]; }
    public double solarKw(double t) { return solarKw[hour(t)]; }
    public double ciForecast(double t) { return ciForecast[hour(t)]; }
    public double solarForecastKw(double t) { return solarForecastKw[hour(t)]; }
    public int hours() { return ci.length; }

    /** Integral of forecast CI over [t0, t1], in (gCO2/kWh) x seconds. Used by the greedy baseline. */
    public double integrateCiForecast(double t0, double t1) {
        double sum = 0, t = t0;
        while (t < t1 - 1e-9) {
            double next = Math.min(t1, (Math.floor(t / 3600) + 1) * 3600);
            sum += ciForecast(t) * (next - t);
            t = next;
        }
        return sum;
    }
}
