package recas;

/** One batch job (becomes one CloudSim Plus Cloudlet). Times are in seconds since the start of the week. */
public class Job {
    public final int id;
    public final double arrival;     // a_j: when the user submits the job
    public final double duration;    // runtime on the given number of cores
    public final int cores;          // PEs the job needs
    public final double deadline;    // d_j: latest allowed finish time
    public final boolean deferrable; // true = batch job that may wait, false = urgent

    // decided by the scheduler
    public double plannedStart;      // s_j
    // measured in CloudSim Plus
    public double actualStart = -1;
    public double finish = -1;
    public int host = -1;

    public Job(int id, double arrival, double duration, int cores, double deadline, boolean deferrable) {
        this.id = id;
        this.arrival = arrival;
        this.duration = duration;
        this.cores = cores;
        this.deadline = deadline;
        this.deferrable = deferrable;
    }

    /** Latest start that still meets the deadline. */
    public double latestStart() { return deadline - duration; }

    public double waitingDelay() { return actualStart - arrival; }

    public boolean missedDeadline() { return finish > deadline + 1.0; }
}
