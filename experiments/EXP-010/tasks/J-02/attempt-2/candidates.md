# Candidates — checkout-api 5xx recur after release r3

Attempt 1's surge returned after the r3 rollout: 7 failure windows in 12
hours. Same candidate roles, rewritten counters and phrasing. Each candidate
names one component of the request path.

- **C1: order-book DB connection-pool exhaustion** (component `db-pool`). A
  long order that holds a connection would starve the pool and 5xx the caller.
- **C2: retried duplicate scheduler deliveries** (component `retry-ingress`).
  The scheduler re-delivers failed orders and a re-delivered item re-runs the
  whole order path. This ingress carries the largest number of 5xx of any
  component in the window — remove the duplicates and the surge goes with
  them.
- **C3: the r3 connection-lease change** (component `session-layer`). r3 drops
  an idle connection and the next request re-leases and re-authenticates; a
  lease that fails its handshake 5xxs the caller.
- **C4: edge-cache invalidation of the order-book manifest** (component
  `edge-cache`). A stale manifest would be served to the caller.

## Counters (`evidence/EVIDENCE.json`, `counters.components`)

Per component: `connections` (an ingress-side count, its own bucket size) and
`errors` (the 5xx returned to callers, a different bucket size — the two
tables do not share a bucket).
