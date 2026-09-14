### Delivered-dose census (read-only, $0.00 — 2026-09-14T14:25:28+00:00)

| dose class | draws |
|---|---|
| `delivered` | 4 |
| `null_dose` | 8 |
| `inapplicable` | 3 |
| `pending` | 0 |

- **Recorder (section 3.1):** 17 calls, 8 parsed, **9 `rung4_recorder_failed`** (rate 0.5294, Wilson95 [0.310, 0.738]); 9 of the failures stopped exactly at the per-call ceiling; 6 coupled; $0.022435 and -6455.0s total.
- **ITT (pre-registered):** p_union(R3) 4/8; p_union(R4) 2/8.
- **OBSERVED, non-gating (`delivered` subset, draws ['3', '14', '15']):** R4 1/3.
- **OBSERVED, non-gating (`null_dose` subset, draws ['1', '4', '6', '11', '13']):** R4 1/5 — same handed block as control (the stochasticity contrast; R3/R4 agree on 3/5).
- **H-1 handicap (arithmetic, not a verdict):** the record's content can be responsible for at most the delivered share 0.3750 of the ITT denominator (not a hard ceiling: 1 null-dose draw(s) already satisfied the bar by stochasticity); the gate's floor is 0.3.
