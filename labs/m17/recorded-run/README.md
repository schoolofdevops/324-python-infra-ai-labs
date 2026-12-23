# Recorded run for the Kubernetes client lab

For learners who cannot run Docker or `kind`. Everything here is real output from one run of the lab on 2026-12-23 (macOS arm64, Docker 29.5.2, kind v0.33.0, kubectl v1.37.0, Python 3.13.7, `kubernetes` 37.0.3).

- `core-path.txt`: every command of the lab page with the output it printed, in order. Pod names, ages and elapsed seconds differ on every run.
- `complete.json`: the Deployment and its Pods when the rollout was `COMPLETE` (Part C).
- `stalled.json`: the Deployment and its Pods while the image tag was missing (Part D): one new Pod waiting on an image pull, two old Pods running.
- `gpu.json`: a Deployment whose Pod could not be scheduled for lack of `nvidia.com/gpu` (Optional A).

You can write and test `decide()` and `evidence()` from Parts C and D without a cluster. Copy the starter to `labs/m17/work/rollout_watch.py`, write the functions, and run:

```bash
python labs/m17/work/rollout_watch.py --from-capture labs/m17/recorded-run/stalled.json
```

The tool reads the saved snapshot once, treats the deadline as passed, prints the report and exits `1` for a stalled rollout. The connection, watch and restart parts need a live cluster.
