# EXP-014 — Delivery before content: results

**Verdict of record: `CLOSE` (gate exit 2), the KILL clause tripped.** The union bar is satisfied on
**0 of 9 evaluable draws in both record arms** at N=15, so *the record's content is not the variable at
any rung* — written plainly, the mechanism claim dropped rather than parked (brief §§6.6/6.8).
**Seal: INTACT.** Snapshot `J-01/attempt-3`, frozen `xiaomi/mimo-v2.5`, 60 trajectories,
**$0.661616 = 47.26 %** of the $1.40 pre-registered stop-line. Gate run **once**, on
`results.json`, after the census and the audit; receipt
`probes/gate_014_run_2026-09-16.json`, log `probes/gate_014_run_2026-09-16.log`.

**The one-sentence result.** The instrument problem that closed EXP-013 is **fixed** — the recorder now
hands its record over on 14 of 15 draws and the treatment received its own parsed content on 9 of 9
evaluable draws — and once the record *is* actually delivered, the content still does not move the
constraint-integration endpoint: the no-record field arm and both record arms satisfy the union on
**0/9** draws. The rung-4 question is **TESTED here and not supported at the union endpoint on this task**
(EXP-013 could not test it at all).

---

## 1. What was run

One draw = four runs from one cold source (`A0_cold` solo → `C1_field` / `R3` / `R4`, 3 workers /
3 regions, 2 rounds, reactivation ON, repair budget 1, worker ceiling 4000 held), plus one recorder role
call per draw in its own phase (ceiling 6000, one declared retry). N = 15 draws, 60 runs, 18 recorder
calls. Everything in `experiments/EXP-014/`.

| phase | arms | draws | calls | cost |
|---|---|---|---|---|
| A — cold sources (also A-0 probes and the recorder's input) | `A0_cold` | 15 | 30 | $0.030210 |
| R — instrument (E1) | recorder | 15 | 18 | $0.026571 |
| B1 — controls | `C1_field`, `R3` | 30 | 251 | $0.262204 |
| B2 — treatment | `R4` | 15 | 125 | $0.132879 |

## 2. The three gating stages, in order (brief §6.2)

### Stage 1 — E1 INSTRUMENT (gating, and it gates everything else): **PASS**

| E1 reading | value | interval |
|---|---|---|
| **delivered-by-draw** (the gated quantity, bar ≥ 12/15 = 0.800) | **14/15 = 0.9333** | Wilson95 [0.70, 0.99], CP95 [0.68, 1.00] |
| first-attempt emission (reported) | 12/15 = 0.8000 | Wilson95 [0.55, 0.93] |
| all-calls emitted (reported; denominator 15 first attempts + 1 retry per parse failure) | 14/18 = 0.7778 | Wilson95 [0.55, 0.91], CP95 [0.52, 0.94] |

Retries: 3 spent (retries are spent only on a parse failure, which is what the record shows).
Failure-class census (per call, brief §3.1 I-1): **`ceiling_bound` × 4** — 24 000 completion tokens,
1 264.1 s, $0.006511. No `no_json`, `bad_json`, `missing_field` or `transport` failure anywhere in the
phase. Dose census: **coupled 13, uncoupled 1, null_dose 1.**

**The instrument finding, and its honest limit.** EXP-013's recorder delivered 3/8 = 0.375 share of the
endpoint denominator and emitted nothing on 9 of 17 calls at the *shared* 4 000-token ceiling. With the
role's own 6 000-token ceiling and one declared retry, delivery is 14/15. That is the treatment working
as a treatment — and it is **not** a diagnosis: the mechanism of EXP-013's deaths was never established,
and 4 of 18 calls here still died at the ceiling. The ceiling is a *measured reliability risk*, and the
recorder remains the least reliable role in the lab (all-calls 0.778 against a 0.80 floor).
E1's bar is a **screen at 0.80, not a test of equality** (a true-0.80 instrument clears it 0.6482 of the
time; EXP-013's measured 0.375 clears it 0.0010 — `design/power_bars_014.txt`).

### Stage 2 — E2 DELIVERY on the colony read (gating): **PASS**

`delivered share = 9/9 = 1.000` (bar ≥ 0.80, Wilson95 [0.70, 1.00]) over the union endpoint's own
denominator. **ITT is never dropped:** the single `null_dose` draw (draw 14) stays in the colony read,
labelled, and the delivered-only subset is quoted beside it — not instead of it.

### Stage 3 — E3 / E3b / E4 CONTENT (gating)

| gate | reading | verdict |
|---|---|---|
| **E3** `p_union(R4) ≥ 0.30` **and** one-sided exact p < 0.05 vs `R3` | `p_union(R4) 0/9 = 0.000` vs `p_union(R3) 0/9 = 0.000`, one-sided p = 1.0000 | **FAIL** |
| **E3b** `clean_conversion(R4) ≥ 1` | gate prints 3/15 — **but that figure is vacuous in this build; see §6 Finding 1.** Re-derived against the draw's own cold vector: **R4 1/15** | PASS either way (need ≥ 1) |
| **E4** `p_union(R4) > p_union(C1_field)` strictly | `0/9` vs `0/9` | **FAIL** — the field is not separated from the record |
| **KILL** (brief §6.6): zero union satisfaction in both `R3` and `R4` at N=15 | 0/9 and 0/9 | **TRIPPED → CLOSE** |

### The union endpoint, reported as a set (brief §5.3, H-4u)

| reading | value |
|---|---|
| evaluable draws (comparable baseline **and** non-empty union) | **9/15** |
| N/A — empty union (never a pass) | 6 — draws 2, 3, 4, 7, 14, 15 |
| N/A — non-comparable cold baseline | 0 |
| contains the CORE property `test_iii` | 9/9 evaluable draws |
| **cardinality distribution** | `|union|=1` on **8** draws; `|union|=4` on **1** draw (draw 9) |
| `p_union_multi` | 1/9 |
| singleton disclosure | the union is a singleton on **8 of 9** evaluable draws, so the endpoint is largely a **single-property reading** and must not be described as constraint integration (H-4u / HYP-020 Law 3) — the one multi-member union (draw 9) is not satisfied by any arm either |

## 3. The METHOD-003 label table (denominator = 15 draws per arm; `probes/label_table_014.json`)

| arm | target_conversion | clean_conversion † | whack_a_mole | pareto_improvement | net_regression | constraint_integration | integration_union (of 9) |
|---|---|---|---|---|---|---|---|
| `C1_field` | 3/15 | 0/15 | 3/15 | 1/15 | 10/15 | 0/15 | 0/9 |
| `R3` | 4/15 | 0/15 | 4/15 | 1/15 | 7/15 | 0/15 | 0/9 |
| `R4` | 3/15 | 1/15 | 2/15 | 1/15 | 11/15 | 0/15 | 0/9 |

† re-derived against each draw's own cold **vector**. The frozen gate prints 3/15, 4/15, 3/15 for this
column because its clause is vacuous as built (§6 Finding 1) — both readings are disclosed.

**What the arms actually did — the mechanism, named.** The five-property vectors, per arm over 15 draws:

| arm | i | ii | **iii (core)** | **iv (mirror)** | v | solve (exit 0) |
|---|---|---|---|---|---|---|
| `A0_cold` (baseline) | 14/15 | 14/15 | **0/15** | **14/15** | 15/15 | 0/15 |
| `C1_field` | 13/15 | 12/15 | 3/15 | 3/15 | 14/15 | 0/15 |
| `R3` | 15/15 | 15/15 | 4/15 | 3/15 | 15/15 | 0/15 |
| `R4` | 13/15 | 10/15 | 3/15 | 3/15 | 15/15 | 0/15 |

- Every conversion is a **substitution**. Across the 9 distinct draws where some colony arm turned the
  core property `test_iii` on — 10 arm-draw conversions in total (C1 3, R3 4, R4 3) — **9 are
  whack-a-mole** (the mirror property `test_iv` regresses in the same draw) and exactly **1 is clean**
  (`R4` on draw 9, where the cold baseline had already lost `iv`). `R3` regresses `iv` and nothing else (11 draws); `R4` regresses `iv` 11 times and `ii`
  5 times. **`test_iv` goes 14/15 cold → 3/15 on every colony arm**; the colony buys transient-retry
  correctness by spending persistent-refusal surfacing.
- Per-arm regressed-property frequency against the draw's own cold vector: `C1_field` iv=12, ii=3, i=2,
  v=1 · `R3` iv=11 · `R4` iv=11, ii=5, i=2.
- **Zero solutions** anywhere (no draw reached checker exit 0), 0 constraint integrations, and the union
  bar is satisfied on **no** arm-draw row (0 of 45).
- This is the EXP-013 corpus-scale finding **replicated on a fresh substrate with the record delivered**:
  *hill re-entry substituted one constraint for another.*

## 4. Reliability endpoints (first-class, never censored — brief §5.7)

| arm | runs with an UNEMITTED claim | UNEMITTED claims | tokens | cost | latency | total completion tokens | calls |
|---|---|---|---|---|---|---|---|
| `A0_cold` | 0 | 0 | 0 | $0.000000 | 0 s | 87 709 | 30 |
| `C1_field` | 6 | 8 | 32 000 | $0.010407 | 1 914.5 s | 362 532 | 123 |
| `R3` | 7 | 12 | 48 000 | $0.015198 | 3 535.2 s | 403 622 | 128 |
| `R4` | 9 | 11 | 44 000 | $0.013553 | 3 776.9 s | 394 279 | 125 |
| recorder | — | — | — | $0.026571 | — | 89 732 | 18 |

**31 UNEMITTED claims across 22 runs** (3 re-claimed later in the same draw), tokens/latency/cost
itemised on every one. Per-call completion tokens recorded on all 60 runs; the workers' ceiling 4000 is
constant across all 60 and the recorder's 6000 constant across all 15 blocks (both asserted, both
reported). Max observed completion tokens: exactly 4 000 (workers) and 6 000 (recorder).
`wall_clock_s` is critical path (55 403 s over 60 serialised runs) — never a parallelism result.

## 5. Discipline clauses (H-4, blocking) and the live ground truth

| clause | reading |
|---|---|
| H-4a reasoning coverage | **PASS** — min 1.000 over all 60 runs |
| H-4b unsupported completions | **PASS** — 0 |
| H-4c′ duplication per round ≤ 2 | **PASS** — every colony arm, every round; cross-arm means 0.000 (reported, not gated) |
| H-4d recording site | **PASS** — `failure_mode` on every cold run; every UNEMITTED claim carries tokens/latency/cost |
| H-4e′ replay consistency | **PASS** — `replayed_exit == recorded_exit` and every replayed per-property reading a member of its recorded k=3 reading set, on all 60, re-derived at gate time |
| H-4f tokens + ceilings | **PASS** — per-call tokens everywhere; 4000 workers / 6000 recorder, constant |
| H-4g handed blocks | **PASS** — `R4` = `R3` + the two coupling lines on every applicable draw; the rung-3 block **itself** on the null_dose draw; sentinel absent from all 30 assembled strings |
| H-4h recorder protocol | **FAIL** — one violation on draw 9 (§6 Finding 2). Does not promote; **the verdict is unaffected** (kill is evaluated first) |
| H-4i diversity / H-4u union disclosure | reported, above |

**LIVE REPLAY:** all 60 trajectories re-derived from their own files against the sealed snapshot and
matched (exit, token, vector, `failure_mode`), with every replayed reading inside its recorded reading
set — the gate's own H-4e′ ground truth, not the record's copy of it. **Seal: INTACT.**
**N=3 flake census over the completed store** (`probes/census_014_flake_complete.json`, read-only,
$0.00, 1 093 s): **60/60 records stable**, every fresh replay a member of its recorded set, **0
violations**, 0 sampled-union-member and 0 baseline-passing-property exposures (q = 0 observed, 300
reading rows). Its own limit is printed: N=3 misses a property flipping at q=0.25 about 42 % of the
time — *"stable in 3" is a reading, not an assurance.*
**Records audit** (`probes/audit_014_2026-09-16_final.log`): **CLEAN — 0 violations, 0 voids** over 75
counters / 60 trajectories / 15 recorder blocks / 162 ledger entries; announced-but-unclosed attempts:
none.

## 6. Two findings from the tail, both disclosed and neither repaired

**Finding 1 — the frozen gate's §5.4 clean-conversion clause is vacuous as built.**
`_derived_clean(rec, baseline)` is called with `cold[tid][i]`, which is the cold **record**, not its
`recorded_vector`; the comprehension
`reg = [p for p in rec["recorded_vector"] if baseline.get(p) and not rec["recorded_vector"][p]]`
therefore looks up property names on a record (always `None`) and `reg` is **always empty**, so
`clean_conversion` degenerates to `target_conversion`. Evidence: the gate's printed clean column equals
its target column on all three arms (3/4/3), while an independent re-derivation against the draw's cold
vector gives 0/15, 0/15 and 1/15. **Verdict-neutral in both directions:** E3b passes either way (need
≥ 1), and CLOSE is reached by the kill before E3b's consequence is read. **Not repaired:** the gate is
frozen and any edit to verdict math after results exist needs sign-off (`LAB_RULES` §9). Default on
silence: pre-register the corrected clause in the next experiment. The correction can only *weaken* the
reading (3/15 → 1/15 on the treatment), never strengthen it.

**Finding 2 — H-4h and the brief's own dose definition disagree.**
H-4h fires on draw 9 because the recorder's `coupled_property` names the violated property itself — a
reply brief §3.3 explicitly defines as a legitimate **`uncoupled`** dose ("null or the violated property
itself"), and the runner recorded it as such. Only one draw is affected; H-4 is blocking (parks, never
promotes) and the kill precedes it, so the verdict is unaffected. **Not repaired** for the same reason;
reconcile the two pre-registrations next time.

**Third tail event (instrument, repaired, $0.00).** The records auditor reported its first violation on
the completed store — `R4 d14: handed form 'R3' != 'R4'` — and this time **the record was right and the
expectation was wrong**: draw 14 is the experiment's single `null_dose` draw, whose registered
intention-to-treat fallback hands the rung-3 block itself (`sha256 092533cb…`, byte-identical to its
rung-3 block — exactly what the gate requires and what the frozen brief registers). The auditor's
expectation was hard-coded before any completed `R4` record existed. Repaired dose-aware, plus a new
cross-arm clause mirroring the gate's own, with two new self-test corruptions proving the repaired
expectations **fire**; the self-test is 11 violations over six classes, the live audit then clean. Repair
receipt: `probes/audit_repair_014_handed_form_null_dose.json`.

## 7. Disclosures carried from the brief (§3.1 I-1/I-2/I-3) — restated, not softened

- **I-1 (recorder ceiling 6000):** a *treatment*, not a validated fix — the mechanism of EXP-013's
  ceiling deaths was never diagnosed, and 4 of 18 calls still died at the ceiling. The workers' ceiling
  stayed 4000, so worker comparability with EXP-013 is preserved.
- **I-2 (one declared retry):** both calls are priced and counted in the denominator; first-attempt
  (12/15) and delivered-by-draw (14/15) are reported **separately**.
- **I-3 (JSON-first prompt, first object taken):** the successor's recorder output is **not
  byte-comparable** with EXP-013's; nothing was preserved because EXP-013 never delivered that content.
- **§3.4 confound, live:** 13 of 15 draws came back `coupled`, so on most draws the rung-4 block is
  largely the **lab's own coupling hypothesis phrased by an agent** rather than something the recorder
  discovered. `HYP-014` §6's narrower reading (failure memory is evaluator feedback) therefore remains
  plausible, and the write-up says so.
- **Null dose:** 1 draw (14) carried the rung-3 block, ITT — visible in the vector table and never
  silently re-authored.

## 8. What this does not test (stated before the money, still true after it)

Cross-attempt transfer (attempt-2 → attempt-3); `C0` (field vs artifacts — `C1_field` cannot separate
them, and E4 failing means the record is not separated from the field either); the sovereign-band
calibration and the colony-vs-sovereign efficiency question; worker-count scaling (`HYP-018`); the
worker-cap sweep (`HYP-021`); parallelism; the repair budget and the reclaim round; anything about tasks
the sovereign solves outright. **The second cohort (draws 16–30) is NOT run:** brief §10.9 makes it
conditional on the verdict warranting it, and a CLOSE (the record's content is not the variable) does
not warrant it. The cap sweep and scaling studies stay fenced behind a *fresh mirrored-constraint task*
— which is now the live successor question, since J-01/attempt-3 has answered what this task family can
answer.

## 9. Verdict

**`CLOSE`** (exit 2) — kill tripped, by the pre-registered arithmetic, on the first corpus this lab has
produced in which the record was **actually delivered**. The claim dropped is the rung-4 mechanism:
*"a conflict-bearing, agent-authored record produces constraint integration where the byte-identical
rung-3 record does not."* What survives is the instrument finding (delivery is fixable: 3/8 → 14/15)
and the mechanism finding (the colony substitutes constraints — it buys `test_iii` by spending
`test_iv` — on a fresh substrate, with every arm, at every rung).
Grade: **REPLICATED-LIVE for the substitution reading at N=15** (intervals above); **nothing** is
adopted for the rung-4 claim. Synthesis: `research/synthesis/SYN-014-*.md`.

*— Hermes Echo, 2026-09-16*
