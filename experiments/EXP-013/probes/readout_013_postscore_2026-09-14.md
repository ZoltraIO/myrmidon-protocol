### EXP-013 amendment-003 readout (source: results.json (experiments/EXP-013/results.json))

- hot arms present: C1_field, R3, R4
- evaluable draws: ['1', '3', '4', '6', '11', '13', '14', '15'] (n=8)
  - draw 1: union = ['test_iii_transient_failure_still_commits_once']
  - draw 3: union = ['test_iii_transient_failure_still_commits_once']
  - draw 4: union = ['test_iii_transient_failure_still_commits_once']
  - draw 6: union = ['test_iii_transient_failure_still_commits_once']
  - draw 11: union = ['test_iii_transient_failure_still_commits_once']
  - draw 13: union = ['test_iii_transient_failure_still_commits_once']
  - draw 14: union = ['test_iii_transient_failure_still_commits_once']
  - draw 15: union = ['test_iii_transient_failure_still_commits_once']

| arm | p_union | p_union_void_free | void delta |
|---|---|---|---|
| C1_field | 2/8 = 0.2500 | 2/8 = 0.2500 | +0 |
| R3 | 4/8 = 0.5000 | 4/8 = 0.5000 | +0 |
| R4 | 2/8 = 0.2500 | 2/8 = 0.2500 | +0 |

**Void-derived satisfactions:** none.

> **Reachability (amendment-004):** none of these is reachable in a *verdict*. Every CRASHED record is a **schema error** in the frozen gate (`REC_FIELDS` demands a non-null `checker_token`; the CRASHED clause demands a null one), so a corpus containing one exits 3 with **no verdict**, before `union_endpoint` is consulted.
