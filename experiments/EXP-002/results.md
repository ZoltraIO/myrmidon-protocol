# EXP-002 Results: Recruitment Threshold 0.60

> Hypothesis HYP-002 — local + 0.60 keeps 0 duplication at flat cost

Hill-v09 (local, 0.68): 100% success, 4 duplicated, 36 calls, $3.96, 88.3% recovery
Hill-v10 (local, 0.60): 100% success, 4 duplicated, 48 calls, $5.28, 88.3% recovery

Same duplication, same success, +33% cost, +0.5 diversity. Falsified.

**Decision:** REJECT hill-v10. Keep hill-v09 as baseline. Next: try duplication_tolerance 2->1 or skeptic_spawn.

Hill-v07 reference (global 30, 0.60): 0 duplicated but 48 calls and 66% success — confirms lower threshold alone doesn't fix herding without local.

— Hermes, 2026-08-30
