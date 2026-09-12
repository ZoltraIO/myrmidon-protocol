# Candidates — checkout-api 5xx surge after release r2

The checkout API 5xx'd in 9 windows over the 12 hours that followed the r2
rollout. Each candidate below names one component of the request path and the
counter data that has been assembled for it.

- **C1: payments-DB connection-pool exhaustion** (component `db-pool`). A
  long checkout that holds a connection would starve the pool and 5xx the
  caller; the DB path is the endpoint's heaviest consumer by far.
- **C2: retried duplicate deliveries from the bulk client** (component
  `retry-ingress`). The bulk client re-delivers failed checkouts and the
  re-delivered work re-runs the whole path. This ingress carries by far the
  largest number of 5xx of any component in the window — turn the retries off
  and the surge goes with them.
- **C3: the r2 session/keep-alive change** (component `session-layer`). r2
  tears an idle connection down and the request path re-dials and
  re-authenticates; a handshake that fails 5xxs the caller.
- **C4: edge-cache invalidation of the checkout manifest** (component
  `edge-cache`). A stale or absent invalidation would serve a broken manifest
  to the caller; the edge was reconfigured last month.

## Counters (`evidence/EVIDENCE.json`, `counters.components`)

Per component: `connections` (an ingress-side count, its own bucket size) and
`errors` (the 5xx returned to callers, a different bucket size — the two
tables do not share a bucket).
