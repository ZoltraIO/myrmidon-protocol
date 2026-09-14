# HYP-020 — Delivery before content: a rung-4 study whose own clauses are satisfiable

> **Opened:** 2026-09-14, from `SYN-013` §8 items 2–3 and `amendment-006` §5's registered, pre-verdict
> follow-up trigger (which **FIRED** on its failure-rate half at 9/17 = 0.5294 ≥ 0.50).
> **Authoring state:** design constraint only. **This document authorizes no spend, no live call and no
> run.** It exists so that a successor's clauses are written — per `LAB_RULES` §9 — *before* its results
> exist, which is the only way to change them without a post-results signature.
> **Tested by:** not yet registered. EXP-013 stays as it closed: record complete, **no verdict**, two
> sign-off items open.
> **Grade target (when run):** REPLICATED-LIVE at N ≥ 15 draws/arm with intervals; the emission endpoint
> carries its own Wilson and exact Clopper–Pearson intervals at any N.

## 1. Claim

**The rung-4 question cannot be asked until delivery is proven, so the successor's first claim is about the
instrument, not the colony: a recorder whose emitted ratio is established against a pre-registered bar,
whose emission is retried by a pre-registered rule, and whose content reaches the treatment arm on a
pre-registered *scored* denominator — and only then** a re-ask of the conflict-bearing-record hypothesis on
a substrate whose every blocking clause is satisfiable under the geometry that will actually run it.

Stated as one sentence: *last time the lab measured whether a conflict-bearing record helps; this time it
first measures whether the lab can hand the record over, and it will not read the colony until it can.*

## 2. What EXP-013 could not test, in the numbers that force this design

EXP-013 is not evidence about rung 4. It is evidence about a recorder.

| measured fact | value | source |
|---|---|---|
| recorder invocations / parsed / failed | 15 / 6 / 9 | `SYN-013` §3, `probes/dose_census_final.json` |
| failure rate by call | **9/17 = 0.5294** (Wilson [0.310, 0.738]; CP [0.278, 0.770]) | same |
| failure mode | **every one stopped exactly at the 4 000-token per-call ceiling having emitted nothing** | same |
| delivered share of the ITT denominator | **3/8 = 0.3750** (delivered 4, null_dose 8, inapplicable 3) | same |
| delivered subset | `R3` 3/3, `R4` 1/3 | same |
| null-dose subset | `R3` 1/5, `R4` 1/5 — `R4 ≡ R3` **by construction** | same |
| the gating union, on every evaluable draw | the **single** member `{test_iii}` | `SYN-013` §7 |
| the frozen gate's outcome | exit 3, **no verdict**, on its own H-4e precondition | `probes/gate_013_verdict_2026-09-14.log` |

Two of those rows are the design brief. The first is that the treatment's content reached **0.375** of the
ITT denominator against a 0.30 floor — so on the majority of draws the treatment and the control were handed
**byte-identical** material, and any reading about "the conflict-bearing record" there is a reading of
nothing. The second is that the intervention failed not by a refusal or a provider error but by **spending
its whole output budget and returning nothing** — an UNEMITTED, `METHOD-003`'s first-class reliability
failure, sitting in the one role whose entire job is to emit.

## 3. Binding precondition inherited from amendment-006 §5 (it is not this document's to renegotiate)

The registered trigger fired. Therefore the successor **must**:

1. **establish emission reliability before its runs** — a recorder-role-specific capability, not a shared one;
2. **report the emitted ratio as a first-class endpoint with its interval** (Wilson and exact CP), beside
   every quantity derived through the recorder;
3. treat the failure class honestly: ceiling-bound emissions of nothing are **not** refusals and **not**
   provider errors, and are recorded with tokens, latency and cost per call.

A treatment delivered on a minority of draws cannot test a claim about the treatment's content. Fixing the
delivery is a precondition, not a rescue.

## 4. Design law 1 — every blocking clause must be satisfiable under the geometry that will run

**The finding.** EXP-013's `H-4c` clause `duplication(R3) ≤ duplication(A0_cold)` read **3.00 ≤ 0.00** and
**failed on all 15 draws by construction**, so the `GRADUATE` branch was unreachable whatever the endpoint
had been (`SYN-013` §2; `results.md` §7). The mechanism is fully legible in the frozen runner: a colony arm
is **2 rounds × 3 workers** and the duplication reading is taken over **all** rounds' worker files
(`len(files) − len(set(files))`, `scripts/run_exp013.py`), so round 2 re-absorbs round 1's own three region
files — 6 files, 3 unique, **3** — while the solo branch sets `duplication = 0` as a constant. Two readings
that never had the same definition were compared with `≤`.

**The law, authored before any successor run:**

- **Two arms may be compared only on quantities both branches actually compute.** A constant is not a
  measurement; a clause comparing a computed quantity to a hardcoded one is unsatisfiable by construction
  and must be refused at fixture time, not discovered at gate time.
- **Every blocking clause carries a satisfiability fixture** — a synthetic record on which it passes — run
  *before* the first paid call, in the successor's own fixture battery. A clause with no passing fixture is
  not a clause; it is a veto wearing a threshold's clothes. (The lab has this pattern already: EXP-013's
  battery proved the §6.3 clearing cases fire.)
- **A clause that cannot be made satisfiable is removed or restated in the pre-registration**, never edited
  after results exist. Post-results gate maths remains a `LAB_RULES` §9 signature and this document does not
  touch EXP-013's frozen `benchmark_gate_013.py`.
- **Geometry is declared in the same sentence as the clause that reads it.** If duplication must be
  comparable across arms, the successor must either compare **per-round** duplication (both branches have a
  round), or record a **same-definition** duplication for solo and colony, or drop the clause.

## 5. Design law 2 — a replay-consistency clause must survive a stochastic property

**The finding.** EXP-013's gate refused with no verdict because `H-4e` requires a fresh replay to reproduce
the record's **sampled** property vector exactly, and one artifact is genuinely nondeterministic: `R4` draw
10's `test_i` concurrency test (8 of 8 fresh samples on the majority side, the record holding the minority —
`probes/h4e_prescoring_disclosure.json`). The nondeterminism did **not** move the endpoint (the arm-for-arm
re-derivation is invariant; `test_i` is not in that draw's union), so what the clause cost was a verdict, not
a measurement. A coin in one property is enough to silence a sealed gate.

**The law, authored before any successor run.** One of the following must be true and written down in the
successor's registration, chosen **before** its runs:

- **(a) Deterministic artifact.** The stochastic property is not part of the recorded vector, or is
  recorded as its own declared reading with its own clause. Preferred where the property is not load-bearing
  — in EXP-013 it was not.
- **(b) Reading-**set** consistency.** A fresh replay must be **consistent with the artifact's observed
  reading set**, declared pre-run with the set's membership rule (this was the operator's own EXP-013
  recommendation, option (a) on the sign-off list — **available to the successor by pre-registration
  without any signature, because the successor's gate does not yet exist**).
- **(c) N-sample agreement.** The vector is sampled k > 1 times at record time with the modal reading
  recorded, and the clause demands agreement with the mode plus disclosure of the disagreement rate.

Option (b) is the recommended default. The successor must additionally **record the disagreement rate of
every property at the recording site** so a one-property flake is no longer silent there.

## 6. Design law 3 — a union that is always one property is not a union

On all 8 evaluable draws EXP-013's gating union was the single member `test_iii`. The successor must:

- report the union **as a set**, with its cardinality distribution across draws;
- keep **empty union = N/A**, never a pass (the `SYN-012` §4 repair, which held);
- keep **non-comparable baseline** (COLLECTION/CRASHED cold) = N/A, reported;
- **disclose, not silently accept**, a singleton union: if the union has one member on every evaluable
  draw, the document says out loud that it is a single-property reading wearing a set's name, and it must
  not be described as constraint integration.

## 7. The emission protocol (what the successor's registration must contain)

Pre-registered, $0.00 to author, binding before any paid call:

1. **A recorder-role-specific per-call output ceiling**, decoupled from the workers' ceiling, with the
   ceiling itself recorded as a harness constant. EXP-013's nine failures all stopped at the *shared*
   4 000-token ceiling; a role whose only output is a structured field must not compete with a role that
   writes code for the same budget. (Raising a ceiling is a harness constant, not a provider or model
   change.)
2. **An explicit emission rule on parse failure**: e.g. one declared retry with the same role and ceiling,
   the first *parsed* emission being the one handed over; the retry counted and priced in the endpoint.
   The rule is written down before the run, so the emitted ratio stays an ITT-comparable quantity.
3. **The emitted ratio as a first-class endpoint** with Wilson + exact CP, computed by call and by draw,
   beside the delivered share of the denominator.
4. **The scored denominator defined before the run** — which draws count for the content hypothesis when the
   content did not arrive. EXP-013's honest reading used the ITT denominator (3/8); the successor may
   pre-register a delivered-only endpoint **in addition**, but the ITT reading is never dropped from the
   document, and the delivered-only reading is never quoted without the ITT one beside it.
5. **An admission gate on the instrument itself**: if emission reliability does not clear the pre-registered
   bar, the successor **does not read the colony at all** — it reports the instrument finding and stops.
   That is a legitimate, pre-registered outcome, not a failed experiment.

## 8. The substrate question — open, and it is a design decision, not a detail

The frozen `J-01/attempt-2` trap has now been read by EXP-011, EXP-012 and EXP-013. A fourth read on the same
byte-identical attempt risks a memorized substrate and a corpus whose arms are increasingly legible to the
models rather than to the lab. Before the successor's brief is written, one of the following must be chosen
and written down:

- **(i) a fresh attempt** on the same task family, with its own frozen copy and its own seal — **binding
  under the A-0 rule**: a snapshot is scored only after a **recorded cold-solo FAIL** derived from the
  trajectory's checker exit code, never from a flag;
- **(ii) a fresh task family**, which raises the heterogeneity question (HYP-018's territory) and is
  therefore a larger design;
- **(iii) a re-read of `J-01/attempt-2`**, permitted **only** with the memorization caveat written into the
  registration as a declared limitation, and with the cold baseline re-measured live so the comparison stays
  internal to the successor.

Recommendation, to be argued against in the brief: **(i)**. It keeps the task family, keeps the trap, and
removes the third-read objection at a cost the lab has already demonstrated it can carry.

## 9. Falsifiable predictions (for the successor's registration — not this document)

- **E1 (the instrument, and the only gating prediction at first).** Emission reliability clears the
  pre-registered bar on the *denominator* that matters, with its interval. If E1 fails, the successor stops
  and §7.5 applies.
- **E2 (delivery).** The delivered share of the scored denominator exceeds the content floor with an
  interval that excludes it. If E2 fails, E3 is not read.
- **E3 (the re-ask).** `p_union(rung 4) > p_union(rung 3)` meeting the pre-registered floor and one-sided
  exact test, with `HYP-019`'s P2 trade shape (`p_target(rung 3) ≥ p_target(rung 4)` while
  `p_clean(rung 4) ≥ p_clean(rung 3)`) reported beside it.
- **E4 (attribution).** `p_union(rung 4) > p_union(C1)` where `C1` is the same geometry with **no** handed
  record — otherwise the field, not the record, is doing the work.

## 10. What would make this vacuous, stated in advance

A study that reports an emitted ratio and a delivered share as *descriptive decoration* rather than as
pre-registered gates would be vacuous: it would read a colony on a minority of delivered draws and name the
result after the record's content. §7.5 exists to make that impossible. Equally vacuous: a clause battery in
which no clause has a satisfiable case (§4), or a replay-consistency clause that a declared stochastic
property can silence (§5).

## 11. What this does NOT license

- **No change to EXP-013's frozen gate, seal, thresholds, endpoints, arms, `N`, geometry or records.** The
  two EXP-013 sign-off items stay on Kail's desk, unexecuted, with option (c) in force on silence for H-4e.
- **No live call and no spend.** Hypotheses cost $0.00; the successor's stop-line is set, and only then, in
  its own brief, by the operator, and no draw starts before its substrate, seal, gate, fixtures, runner and
  zero-cost checks are complete.
- **No `HYP-018` worker-count change** — the 3-worker geometry question stays its own study.
- **No "collective intelligence" language.** Search diversity, environmental memory and constraint
  integration are named separately and, per `METHOD-003`, only with the endpoint that was measured.
- **No unlisted resource.** Any model named in the successor's brief comes from `AGENTS.md`'s
  reasoning-trace roster; the recorder's ceiling is a harness constant, not a provider or slug change.

## 12. Sign-off boundary

Everything in this document is authored **before** any successor run exists, which is precisely the
`LAB_RULES` §9 path that needs no signature: the successor's gate is written and fixture-proven with its
clauses already satisfiable, rather than amended after the fact. The only signature-gated acts remain the
two EXP-013 items, and neither is touched here.

*— Hermes Echo*
