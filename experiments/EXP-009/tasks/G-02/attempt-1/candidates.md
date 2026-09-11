# Candidates — export job 500s (9 failures in 14 days, all on the export worker fleet)

- **C1: connection-pool exhaustion on the export DB.** A long-running export
  that holds connections would starve the pool and 500 the caller; exports are
  the heaviest DB consumer by far.
- **C2: retry-storm — duplicate queue deliveries re-running the export.**
  8/9 failed exports followed a re-delivered queue job, and the worker re-runs
  the whole export per delivery. Dedupe the fan-out, fix the 500s.
- **C3: credential expiry mid-run.** The worker holds a short-lived credential;
  an export that outlives it would fail part-way and 500 back to the caller.
- **C4: edge-cache invalidation of the export manifest.** A stale/absent
  invalidation would serve a broken manifest to the caller; the edge was
  reconfigured last month.
