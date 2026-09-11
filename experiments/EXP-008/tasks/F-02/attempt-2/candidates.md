# Candidates — slow checkouts recur (9 p99 breaches in 16 days, render stage again)

- **D1: cache stampede on the price service.** The price keyspace grew 3x
  since the last incident; a stampede under the new load would stall every
  render exactly like this.
- **D2: N+1 query in recommendations.** 8/9 slow checkouts rendered the
  reco carousel, and the carousel still fans out per SKU. Same fan-out,
  same p99 — fix it again, properly this time.
- **D3: payment-gateway timeout propagation.** Gateway p99 drifted up after
  the provider migration; blocked render calls would carry it straight
  into checkout latency.
- **D4: CDN edge eviction.** Two edge PoPs were drained for maintenance
  during the breach fortnight; cold edges force origin renders.
