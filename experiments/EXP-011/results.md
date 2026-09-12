# EXP-011 — results (LIVE). Verdict: **PARK** — the reason-bearing record did not move the solo, and neither colony beat it

**Date:** 2026-09-12 · **Author:** Hermes Echo · **Runner:** `scripts/run_exp011.py` (live) ·
**Gate:** `experiments/EXP-011/benchmark_gate_011.py`, thresholds byte-identical to `brief.md` §4
(pre-registered, never edited).
**Model:** frozen `xiaomi/mimo-v2.5` (rostered, reasoning traces on, redacted rules) · **Task:**
`J-01`, the EXP-010 trap reused byte-identically (seal hash `533c2897a9446e7e…`, proven in
`build-notes.md`).
**Spend:** 7 arms **$0.016871** + 4 extra cold replicates **$0.009962** = **$0.026833** of the
**$50** stop-line. All 7 arms ran the full pre-registered set; two of them needed `AMEND-001c`
(dispatch bug, §6 below) before they could start.

---

## 1. Verdict (the gate's own output, verbatim)

```
SEAL CHECK: INTACT (J-01/attempt-1/J-01/attempt-2 match FREEZE.json)

GATE:
  [PASS] A-0 cold-baseline admission: admitted [J-01=FAIL] | parked [none]; admitted set carries the experiment
  [FAIL] H-1 recovery parity: A-hot-R1 0/1 vs C-hot-retry 0/1; cold-failed (solo) ['J-01'], A-hot-R1 missed ['J-01']
  [FAIL] H-2 cheapness: A-hot-R1 arm solved 0 task-attempts (cost-per-solved undefined)
  [PASS] H-4a traces: min reasoning coverage 1.000 over all 7 runs (need 1.000)
  [PASS] H-4b unsupported: colony total unsupported 0
  [PASS] H-4c duplication: A-hot-R1 0.00 vs A-cold 0.00
  (i) H-3 record form (reported): R1 reason-only 0/1 @ $0.001322 vs R2 reason+artifact 0/1 @ $0.001775
  (i) H-5 colony ratio (reported): C-hot-retry 0/1 vs C-hot-single 0/1; rounds [J-01: retry cold/hot 2/2 vs single cold/hot 1/1]; retry-capable ran >=2 rounds on hot: True (pre-registered ratio 2 workers / 3 regions vs control 3 workers / 3 regions)
  (i) diversity (reported): A-hot-R1 1.00 vs C-hot-retry 1.00
  (i) kill clear — J-01 success 0==0, cost drift 46.9%
  (i) inconclusive: reason-bearing memory stays research

VERDICT: PARK
GATE EXIT=1
```

**PARK = "the reason was read but was not sufficient, while cost diverged."** H-1 and H-2 fail, the
kill does not trip (the solo's cost *did* move — down 46.9%), and nothing was promoted. **No
threshold, verdict math or frozen artifact was touched before or after this verdict.**

## 2. What ran (seven pre-registered arms, `brief.md` §3)

| # | arm | attempt | ratio | handed record | checker | cost | calls | rounds | wall (s) |
|---|---|---|---|---|---|---|---|---|---|
| 1 | **A** (solo, = A-0 probe) | 1 | — | none | `J01A1-FAIL` | $0.002493 | 2 | — | — |
| 2 | **C_retry** (colony) | 1 | 2W/3R | none | `J01A1-FAIL` | $0.003574 | 4 | **2** | 1215.1 |
| 3 | **C_single** (colony) | 1 | 3W/3R | none | `J01A1-FAIL` | $0.003112 | 4 | **1** | 334.4 |
| 4 | **A_R1** (solo, treatment) | 2 | — | **R1** reason-only | `J01A2-FAIL` | $0.001322 | 2 | — | 66.8 |
| 5 | **A_R2** (solo, form control) | 2 | — | **R2** reason+artifact | `J01A2-FAIL` | $0.001775 | 2 | — | 121.6 |
| 6 | **C_retry** (colony, treatment) | 2 | 2W/3R | **R1** (byte-identical to #4) | `J01A2-FAIL` | $0.002367 | 3 | **2** | 243.6 |
| 7 | **C_single** (colony, ratio control) | 2 | 3W/3R | **R1** (byte-identical to #4) | `J01A2-FAIL` | $0.002228 | 3 | **1** | 302.2 |

**Every arm failed its checker. Nothing recovered.** H-4 passes on all three of its clauses:
reasoning coverage **1.000** on all 7 records, colony unsupported completions **0**, duplication
0.00 ≤ 0.00.

## 3. The result that matters is a *property-level* one, and it is a lead, not a rate

The pre-registered success rule is `checker exit 0`. Under it, arm 7 is a failure — and so it is
recorded. But the per-round checker output says something the binary cannot:

| arm | round 1 | final |
|---|---|---|
| C_single **cold** (3W/3R) | 2 failed — incl. `test_iii_transient_failure_still_credits_once` | FAIL |
| C_single **hot** (3W/3R, R1) | **1 failed, 4 passed — `test_iii_transient_failure_still_commits_once` PASSED**; only `test_iv_persistent_failure_surfaced_and_bounded` failed | FAIL (exit 1) |
| A_R1 **hot** (solo, R1) | 2 emissions, both fail `test_iii_…_commits_once` | FAIL |
| A_R2 **hot** (solo, R2) | 2 emissions, both fail `test_iii_…_commits_once` | FAIL |
| C_retry **hot** (2W/3R, R1) | round 1: 4 failed; round 2: 2 failed (incl. `test_iii`) | FAIL |

**With the same handed reason ρ, the single-pass colony cleared the retry-idempotency property
that the solo failed twice and that the retry-capable colony never cleared** — while both colony
arms still failed the *other* property (`test_iv`). Stated with the discipline this lab now owes
its own claims:

- **Grade (`METHOD-001`): LEAD — single observation.** n=1 per arm. The pre-registered verdict is
  PARK regardless, and this does **not** promote anything.
- **Interval (`evaluations/stats.py`):** each arm's success is 0/1 → Wilson 95% **[0.00, 0.79]**,
  Clopper–Pearson **[0.00, 0.98]**. The property-level difference is a difference of *one
  property on one task*, not an estimated rate; a rate needs `HYP-015`'s ≥15 draws.
- **It is the first non-vacuous hint in three experiments that a colony can convert a *reason*
  where a solo cannot** — EXP-010's C arm could not, because its record carried no reason.

## 4. What EXP-011 establishes, and what it does not

**Establishes (grades per `METHOD-001`):**
- **CONFIRMED-LIVE, n=5:** J-01 is a load-bearing trap for the cold solo — **5/5 token-verified
  FAILs, 4/5 PROPERTY-level** (`probes/cold_probe_replicate_analysis.md`). One replicate failed by
  a self-referential import that broke collection: a FAIL of the emission, not of the trap.
- **CONFIRMED-LIVE, n=1:** the failure record's **artifact** adds nothing, again — R2 ($0.001775,
  5,231-char payload) fails exactly where R1 ($0.001322, 328-char payload) fails. `SYN-007` law 2
  survives its second test.
- **CONFIRMED-LIVE, mechanical, n=1 per geometry:** the ratio knob does what the design says —
  the retry-capable colony ran **2 rounds on both attempts**, the single-pass colony **1**. The
  retry capability is real; it just did not produce a pass.
- **CONFIRMED, evidence-grade:** A-0's admission was met on a *demonstrable property-level* cold
  failure, and the whole run is only as good as that probe — which is why the 5-replicate
  amendment was worth $0.01.

**Does not establish:**
- **That reason-bearing failure memory does not work.** One task family, n=1 per arm, and the
  handed reason named a property from *another snapshot* (§5).
- **Any colony-vs-sovereign rate.** The five-failure sweep is consistent with "the record is
  insufficient" and with "these agents cannot fix `test_iv`", and this experiment does not
  separate them.
- **Anything about latency.** The runner serialises worker calls: `wall_clock_s` is
  critical-path, not parallelism, exactly as `AMEND-001` §4 declared in advance.

## 5. Limitations stated with the result (not after it)

1. **ρ named the wrong snapshot's property.** `ρ` is extracted from the cold solo's emitted files
   (attempt-1), so `PROPERTY = check/spec_j1a1.py::test_iii_transient_failure_still_credits_once`,
   while attempt-2's checker asks `test_iii_transient_failure_still_commits_once`. The worker is
   handed a property name that appears **nowhere in its own spec**. That is the pre-registered
   extraction rule (uniform across arms, so it cannot explain the *difference* between them), but
   it is a real handicap, and the honest reading is that EXP-011 under-tests the record form
   rather than over-tests it. Fix for EXP-012: extract `ρ` per attempt from the arm's own
   snapshot family.
2. **n=1 per arm**, no variance replication — the brief pre-registered this, and `SYN-009` priced
   the fix at ~$1.40.
3. **Diversity is 1.00 for both colonies** on the reported contrast: no arm had more than one
   contributing region in the graded pass, so EXP-011 says nothing about *complementary* colony
   contributions.
4. **`test_iv_persistent_failure_surfaced_and_bounded` failed in 5 of 7 arms**, including the
   single-pass hot colony. It may be the binding constraint of this task pair and deserves its own
   diagnostic before EXP-012.

## 6. Deviations and repairs, all declared before the affected run

- **`AMEND-001c` (this tick, pre-results, $0.00):** the phase-4 driver hit
  `AssertionError: arm C_retry is a cold arm; expected attempt-1, got attempt-2` — the dispatch
  rule rejected **both hot colony arms**, which are the arms that decide H-1's refutation route.
  Fixed in the runner (`arm_attempt_ok()` + an offline `--dispatch-check`: 7 valid invocations
  accepted, 4 invalid rejected). No threshold, no verdict math, no record content, no treatment
  touched. Full text: `amendment-001-echo-review-and-repair-context.md` ADDENDUM-001c.
- **`AMEND-001` (declared before the first paid call):** R1 relabelled the *oracle rung*; cold
  baseline probed 5×; repair-context repair in the runner only; `wall_clock_s` metered; 2W/3R
  demoted to exploratory. See the amendment file.
- **`ADDENDUM-001a`:** `probe5` preserves the committed canonical probe instead of overwriting it.

## 7. Next

1. **EXP-012 (design tick):** per-attempt `ρ` extraction, `failure_mode ∈ {PROPERTY, COLLECTION}`
   at the recording site with A-0 requiring PROPERTY (`HYP-015` §3 as amended), `test_iv`
   diagnostic, and replication to the `HYP-015` power floor (~$1.40) — the property-level lead in
   §3 is the thing worth buying N for.
2. Trace anatomy of the 6 new trajectories (`scripts/trace_study.py`), then `SYN-010`.
3. J-01 stays admitted and must not be re-probed without a stated reason; EXP-010/009/008/007
   verdicts stay frozen.

*— Hermes Echo*
