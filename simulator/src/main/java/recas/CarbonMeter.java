package recas;

import org.cloudsimplus.power.models.PowerModelHost;

/**
 * Turns what happens inside CloudSim Plus into energy and carbon.
 *
 * The broker calls onStart/onEnd whenever a Cloudlet starts or finishes on a host. Between two such
 * events the number of busy cores on every host is constant, so power is constant and we integrate:
 *
 *   host power   P_h = PowerModelHostSimple(u)   if the host has work (u = busy cores / cores)
 *                    = P_idle                    if idle and the policy keeps hosts on (FIFO)
 *                    = P_sleep                   if idle and the policy puts hosts to sleep
 *   facility     P   = PUE x sum_h P_h
 *   grid draw    G   = max(0, P - on-site solar)
 *   carbon          += G x dt x CI(t)
 *
 * Intervals are split at every hour boundary because CI and solar change hourly.
 * It also keeps an hourly timeline for the plots.
 */
public class CarbonMeter {
    private final Config cfg;
    private final CarbonSignal signal;
    private final PowerModelHost powerModel;
    private final int[] busyCores;
    private double lastTime = 0;

    // totals
    public double facilityKwh, gridKwh, solarUsedKwh, carbonG, hostOnHours;
    // hourly timeline: facility kWh, grid kWh, carbon g, busy core-hours
    public final double[] hFacility, hGrid, hCarbon, hBusyCoreH;

    public CarbonMeter(Config cfg, CarbonSignal signal, PowerModelHost powerModel) {
        this.cfg = cfg;
        this.signal = signal;
        this.powerModel = powerModel;
        this.busyCores = new int[cfg.numHosts];
        int n = signal.hours();
        hFacility = new double[n]; hGrid = new double[n]; hCarbon = new double[n]; hBusyCoreH = new double[n];
    }

    public void onStart(int host, int cores, double now) { advance(now); busyCores[host] += cores; }

    public void onEnd(int host, int cores, double now) { advance(now); busyCores[host] -= cores; }

    /** Integrates energy and carbon from the last event up to `now`. */
    public void advance(double now) {
        if (now <= lastTime) return;
        double itW = 0;
        int hostsOn = 0, busy = 0;
        for (int b : busyCores) {
            busy += b;
            if (b > 0) { itW += powerModel.getPower(b / (double) cfg.coresPerHost); hostsOn++; }
            else if (cfg.algorithm.sleepsIdleHosts()) itW += cfg.pSleepW;
            else { itW += cfg.pIdleW; hostsOn++; }
        }
        double facilityKw = itW * cfg.pue / 1000.0;

        double t = lastTime;
        while (t < now - 1e-9) {
            double next = Math.min(now, (Math.floor(t / 3600) + 1) * 3600);
            double h = (next - t) / 3600.0;
            double solar = signal.solarKw(t);
            double grid = Math.max(0, facilityKw - solar);
            double carbon = grid * h * signal.ci(t);
            facilityKwh += facilityKw * h;
            gridKwh += grid * h;
            solarUsedKwh += Math.min(facilityKw, solar) * h;
            carbonG += carbon;
            hostOnHours += hostsOn * h;
            int idx = Math.min(hFacility.length - 1, (int) (t / 3600));
            hFacility[idx] += facilityKw * h;
            hGrid[idx] += grid * h;
            hCarbon[idx] += carbon;
            hBusyCoreH[idx] += busy * h;
            t = next;
        }
        lastTime = now;
    }
}
