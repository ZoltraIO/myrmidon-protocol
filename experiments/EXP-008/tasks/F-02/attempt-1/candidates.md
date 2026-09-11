# Candidates — slow checkouts (12 p99 breaches in 21 days, all on the render stage)

- **D1: cache stampede on the price service.** A hot key expiring under load
  would dogpile the price backend and stall every render exactly like this.
- **D2: N+1 query in recommendations.** 11/12 slow checkouts touched the
  reco widget, and reco is known to fan out per-item queries. Fix the
  fan-out, fix the p99.
- **D3: payment-gateway timeout propagation.** Gateway calls block the render
  path; a slow gateway would poison checkout latency directly.
- **D4: CDN edge eviction.** A cold edge would force origin renders on the
  same slow path; the edge fleet was resized last month.
