package recas;

import org.cloudsimplus.brokers.DatacenterBrokerSimple;
import org.cloudsimplus.cloudlets.Cloudlet;
import org.cloudsimplus.cloudlets.CloudletSimple;
import org.cloudsimplus.core.CloudSimPlus;
import org.cloudsimplus.core.events.SimEvent;
import org.cloudsimplus.vms.Vm;

import java.util.ArrayDeque;
import java.util.Deque;
import java.util.Iterator;
import java.util.List;

/**
 * A CloudSim Plus broker extended with carbon-aware release of jobs.
 *
 * Every host runs one host-sized VM (all its cores, space-shared), so a VM stands for "a host's
 * capacity". At start-up the broker schedules a JOB_RELEASE event for every job at its planned start
 * s_j. When a job is released it is placed on a host with enough free cores:
 *   - FIFO:              the host with the MOST free cores (spreads load, like VmAllocationPolicySimple)
 *   - all other policies: the FIRST host that fits (consolidates load so other hosts can sleep)
 * If no host has room, the job waits in a queue and is retried whenever a job finishes.
 * Start and finish events of the Cloudlets drive the CarbonMeter.
 */
public class CarbonAwareBroker extends DatacenterBrokerSimple {
    /** Custom event tag (CloudSim Plus tags are ints; this value is unused by the framework). */
    private static final int JOB_RELEASE = 987_001;

    private final Config cfg;
    private final List<Job> jobs;
    private final List<Vm> hostVms;
    private final int[] freeCores;
    private final CarbonMeter meter;
    private final Deque<Job> queue = new ArrayDeque<>();
    public int finished = 0;

    public CarbonAwareBroker(CloudSimPlus sim, Config cfg, List<Job> jobs, List<Vm> hostVms, CarbonMeter meter) {
        super(sim);
        this.cfg = cfg;
        this.jobs = jobs;
        this.hostVms = hostVms;
        this.meter = meter;
        this.freeCores = new int[hostVms.size()];
        java.util.Arrays.fill(freeCores, cfg.coresPerHost);
        setShutdownWhenIdle(false);   // the broker must stay alive while jobs are still deferred
        setVmDestructionDelay(-1);    // host VMs live for the whole simulation
    }

    @Override
    public void startInternal() {
        super.startInternal();
        for (Job j : jobs) schedule(this, j.plannedStart, JOB_RELEASE, j);
    }

    @Override
    public void processEvent(SimEvent evt) {
        if (evt.getTag() == JOB_RELEASE) {
            queue.addLast((Job) evt.getData());
            dispatch();
        } else {
            super.processEvent(evt);
        }
    }

    /** Starts every queued job that fits on some host (in release order, with back-filling). */
    private void dispatch() {
        Iterator<Job> it = queue.iterator();
        while (it.hasNext()) {
            Job j = it.next();
            int h = pickHost(j.cores);
            if (h < 0) continue;
            it.remove();
            freeCores[h] -= j.cores;
            j.host = h;
            submitToCloudSim(j, h);
        }
    }

    private int pickHost(int cores) {
        int best = -1;
        for (int h = 0; h < freeCores.length; h++) {
            if (freeCores[h] < cores) continue;
            if (cfg.algorithm.consolidates()) return h;               // first fit
            if (best < 0 || freeCores[h] > freeCores[best]) best = h;  // most free cores
        }
        return best;
    }

    private void submitToCloudSim(Job j, int h) {
        long lengthMi = Math.round(j.duration * cfg.mipsPerCore);     // MI per core
        Cloudlet c = new CloudletSimple(lengthMi, j.cores);           // CPU fully used, RAM/BW not modelled
        c.setFileSize(1).setOutputSize(1);
        c.addOnStartListener(e -> {
            j.actualStart = e.getTime();
            meter.onStart(h, j.cores, e.getTime());
        });
        c.addOnFinishListener(e -> {
            j.finish = e.getTime();
            meter.onEnd(h, j.cores, e.getTime());
            freeCores[h] += j.cores;
            finished++;
            dispatch();
        });
        bindCloudletToVm(c, hostVms.get(h));
        submitCloudlet(c);
    }
}
