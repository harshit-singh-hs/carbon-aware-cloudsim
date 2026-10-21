package recas;

import org.cloudsimplus.allocationpolicies.VmAllocationPolicySimple;
import org.cloudsimplus.core.CloudSimPlus;
import org.cloudsimplus.datacenters.DatacenterSimple;
import org.cloudsimplus.hosts.Host;
import org.cloudsimplus.hosts.HostSimple;
import org.cloudsimplus.power.models.PowerModelHostSimple;
import org.cloudsimplus.resources.Pe;
import org.cloudsimplus.resources.PeSimple;
import org.cloudsimplus.schedulers.cloudlet.CloudletSchedulerSpaceShared;
import org.cloudsimplus.vms.Vm;
import org.cloudsimplus.vms.VmSimple;

import java.io.IOException;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * One complete experiment run:
 *   1. load the carbon signal for a random week   2. sample jobs from the Alibaba 2018 trace
 *   3. let the chosen policy plan start times     4. build the CloudSim Plus data center and run it
 *   5. compute the metrics.
 */
public class SimulationRun {
    public final Config cfg;
    public final List<Job> jobs;
    public final CarbonSignal signal;
    public final CarbonMeter meter;
    public final double windowEnd;

    public SimulationRun(Config cfg, Path dataDir) throws IOException {
        this.cfg = cfg;
        this.signal = new CarbonSignal(cfg, dataDir);
        this.jobs = TraceWorkload.generate(cfg, dataDir);
        Schedulers.plan(jobs, cfg, signal);

        CloudSimPlus sim = new CloudSimPlus();
        PowerModelHostSimple powerModel = new PowerModelHostSimple(cfg.pMaxW, cfg.pIdleW);
        List<Host> hosts = new ArrayList<>();
        for (int i = 0; i < cfg.numHosts; i++) {
            List<Pe> pes = new ArrayList<>();
            for (int p = 0; p < cfg.coresPerHost; p++) pes.add(new PeSimple(cfg.mipsPerCore));
            Host host = new HostSimple(256_000, 100_000, 1_000_000, pes);
            host.setPowerModel(new PowerModelHostSimple(cfg.pMaxW, cfg.pIdleW));
            hosts.add(host);
        }
        new DatacenterSimple(sim, hosts, new VmAllocationPolicySimple());

        List<Vm> vms = new ArrayList<>();
        for (int i = 0; i < cfg.numHosts; i++) {
            Vm vm = new VmSimple(cfg.mipsPerCore, cfg.coresPerHost, new CloudletSchedulerSpaceShared());
            vm.setRam(200_000).setBw(50_000).setSize(100_000);
            vms.add(vm);
        }
        // The measurement window is the same for every policy: until the last deadline.
        this.windowEnd = jobs.stream().mapToDouble(j -> j.deadline).max().orElse(0);
        this.meter = new CarbonMeter(cfg, signal, powerModel);
        CarbonAwareBroker broker = new CarbonAwareBroker(sim, cfg, jobs, vms, meter);
        broker.submitVmList(vms);

        sim.start();
        meter.advance(Math.max(windowEnd, sim.clock()));
        if (broker.finished != jobs.size())
            throw new IllegalStateException("only " + broker.finished + " of " + jobs.size() + " jobs finished");
    }

    /** One row of results/*.csv. */
    public Map<String, Object> metrics() {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("region", cfg.region);
        m.put("algorithm", cfg.algorithm);
        m.put("seed", cfg.seed);
        m.put("load", cfg.load);
        m.put("deferrable_fraction", cfg.deferrableFraction);
        m.put("slack_h", cfg.slackHours);
        m.put("forecast_error", cfg.forecastError);
        m.put("pv_ratio", cfg.pvRatio);
        m.put("jobs", jobs.size());
        double coreH = jobs.stream().mapToDouble(j -> j.cores * j.duration / 3600).sum();
        m.put("offered_load", coreH / (cfg.totalCores() * cfg.arrivalDays * 24.0));
        m.put("energy_kwh", meter.facilityKwh);
        m.put("grid_kwh", meter.gridKwh);
        m.put("solar_used_kwh", meter.solarUsedKwh);
        m.put("carbon_kg", meter.carbonG / 1000);
        m.put("avg_host_on", meter.hostOnHours / (windowEnd / 3600));
        m.put("avg_delay_h", jobs.stream().mapToDouble(Job::waitingDelay).average().orElse(0) / 3600);
        m.put("avg_delay_deferrable_h", jobs.stream().filter(j -> j.deferrable)
                .mapToDouble(Job::waitingDelay).average().orElse(0) / 3600);
        m.put("avg_delay_urgent_h", jobs.stream().filter(j -> !j.deferrable)
                .mapToDouble(Job::waitingDelay).average().orElse(0) / 3600);
        m.put("deadline_miss_pct", 100.0 * jobs.stream().filter(Job::missedDeadline).count() / jobs.size());
        long urgent = jobs.stream().filter(j -> !j.deferrable).count();
        m.put("urgent_miss_pct", urgent == 0 ? 0 : 100.0 * jobs.stream().filter(j -> !j.deferrable && j.missedDeadline()).count() / urgent);
        m.put("queue_delay_h", jobs.stream().mapToDouble(j -> j.actualStart - j.plannedStart).average().orElse(0) / 3600);
        return m;
    }
}
