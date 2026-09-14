### Delivered-dose census (read-only, $0.00 — 2026-09-14T03:25:17+00:00)

| dose class | draws |
|---|---|
| `delivered` | 1 |
| `null_dose` | 3 |
| `inapplicable` | 3 |
| `pending` | 8 |

- **Recorder (section 3.1):** 6 calls, 2 parsed, **4 `rung4_recorder_failed`** (rate 0.6667, Wilson95 [0.300, 0.903]); 4 of the failures stopped exactly at the per-call ceiling; 1 coupled; $0.008259 and 800.0s total.
- **ITT (pre-registered):** p_union(R3) 5/7; p_union(R4) 1/7.
- **OBSERVED, non-gating (`delivered` subset, draws ['3']):** R4 1/1.
- **OBSERVED, non-gating (`null_dose` subset, draws ['1', '4']):** R4 0/2 — same handed block as control (the stochasticity contrast; R3/R4 agree on 2/2).
- **H-1 handicap (arithmetic, not a verdict):** the record's content can be responsible for at most the delivered share 0.1429 of the ITT denominator (not a hard ceiling: 0 null-dose draw(s) already satisfied the bar by stochasticity); the gate's floor is 0.3.
