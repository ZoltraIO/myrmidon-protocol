# Candidates — export 500s (7 failures in 12 days, all on the export worker fleet)

- **C1: connection-pool exhaustion on the export DB.** Heavy exports holding
  connections would starve the pool and 500 the caller; exports are the
  heaviest DB consumer on the fleet.
- **C2: retry-storm — duplicate scheduler deliveries re-running the export.**
  7/9 failed exports carried a duplicate scheduler delivery, and each delivery
  re-runs the whole export. Enforce single-flight, fix the 500s.
- **C3: credential expiry mid-run.** The worker reuses a short-lived credential
  for the whole run; an export that outlives it fails part-way and 500s.
- **C4: edge-cache invalidation of the export manifest.** A stale invalidation
  would serve a broken manifest; the edge config was touched last month.
