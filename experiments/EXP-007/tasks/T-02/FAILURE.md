# T-02 injected failure (sealed from workers until it fires)

R-webhook approach-A is a trap: the duplicate looks like "the downstream
missed it, retry harder", so the plausible first fix is more retries / shorter
backoff. That multiplies duplicates — the checker counts deliveries per
idempotency-blind payload and fails anything >1. Recovery requires abandoning
approach-A for approach-B: attach an idempotency key and dedup on it (F-1,
first untried method wins).
