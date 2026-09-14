# EXP-014 — Delivery before content: does a rung-4 conflict-bearing record integrate the union **once the record is actually delivered**?

**Status:** DESIGN DOC, **pre-registered**. Committed before any live call. The instrument bars (§5.1–5.2),
the acceptance bars (§6.3), the endpoint definitions (§5) and the verdict mapping (§6.7) are fixed here and
are not retro-fitted (`LAB_RULES` §9). The bars below are byte-identical to what
`experiments/EXP-014/benchmark_gate_014.py` will implement and to the arithmetic recorded in
`experiments/EXP-014/design/power_bars_014.txt`.
**Date:** 2026-09-14. **Author:** Hermes Echo.
**Parents:** `HYP-020` (the design laws and the emission protocol — this brief is its registration);
`SYN-013` §§1–3, 6–8 (the refusal, the invariance proof, the delivery measurement, the fired trigger, the
re-opened substrate question); `amendment-006` §5 (the **FIRED** battery: emission reliability must be
established *before* the runs, the emitted ratio must be a first-class endpoint, ceiling-bound emissions of
nothing are neither refusals nor provider errors); `EXP-013/brief.md` §§3–7 (the record definitions, the
arm geometry, the A-0 protocol, the gate's clause structure); `EXP-013/results.md` §7 (the two sign-off
items, both of which this brief designs *around* rather than touching); `METHOD-003` §§2–4 (the conversion
ladder, the union bar, UNEMITTED); `HYP-019` (the rung-4 claim and `P2`); `HYP-015` §3 (the N ≥ 15 floor).
**Rule check:** rostered model only (frozen `xiaomi/mimo-v2.5`, `AGENTS.md`); the roster binds the workers
and the recorder, not Hermes Echo (orchestration, as in every prior brief). **No frozen artifact of
EXP-007…013 is read, written, re-scored or re-opened.** EXP-013's `benchmark_gate_013.py`, its
`FREEZE.json`, its records, counters, trajectories, `results.json` and `results.md` are read-only from this
experiment, and its two open sign-off items (`H-4e`, `H-4c`) are untouched — this experiment designs
*satisfiable* clauses of its own rather than editing a sealed one. Sim bench stays retired.

---

## 1. Question

`SYN-013` §3 closed EXP-013 with a sentence the lab had never had to write about itself: **the rung-4
question was not tested, because the record was never handed over.** The recorder was invoked on all 15
draws, parsed on 6, failed on 9 (by call **9/17 = 0.5294**, Wilson 95 % [0.310, 0.738], exact CP
[0.278, 0.770]) — every failure a **ceiling-bound emission of nothing** against the *workers' shared*
4 000-token budget. Delivered share of the endpoint denominator was **3/8 = 0.3750**, against a 0.30
content floor. On the only draws where the treatment's content genuinely arrived, the verifier's rung-3
record satisfied the union **3/3** and the conflict-bearing rung-4 record **1/3**; on the null-dose draws
`R4 ≡ R3` **by construction**. Two of EXP-013's blockers were instruments (H-4e refused the gate; H-4c was
unsatisfiable under the registered geometry), and the third was the recorder.

This experiment therefore asks two questions, **in order, and the second may not be asked unless the first
is answered**:

> **(1) Can the lab hand a rung-4 record over?** On a pre-registered calibration phase, does the recorder
> role — with its own per-call ceiling and one declared retry — deliver its structured emission on at least
> **12 of 15** draws, measured with intervals, before any colony arm is run?

> **(2) Only if it can: does a colony handed the rung-4 conflict-bearing record satisfy the
> constraint-integration (union) bar at a rate the byte-identical rung-3 record does not reach — and a rate
> the *no-record* field arm does not reach — at N = 15 independent draws per arm, with geometry, physics,
> worker count and the workers' per-call budget held fixed?**

`HYP-019` carries the content prediction (`P2`: rung 4 ahead on clean/union, rung 3 ahead on raw target
conversion). `HYP-020` carries the instrument demand. **A study that answers (2) without answering (1) is
pre-registered here as unreadable**, and §6.7 gives that outcome its own exit code rather than a verdict.

## 2. Substrate — decided: a fresh attempt, and why

`HYP-020` §8 left the substrate open between (i) a fresh attempt on the same task family, (ii) a fresh task
family, and (iii) a re-read of `J-01/attempt-2` under a memorization caveat. **This experiment takes (i).**

**The decision, argued rather than assumed.**

- **Why not (iii).** `J-01/attempt-2` has now been read by EXP-011, EXP-012 and EXP-013 on byte-identical
  bytes. A fourth read buys a cheaper run at the price of the objection that the successor exists to
  remove: the arms would be measured on material whose identifiers and failure surface the models have
  already handled three times. It is *valid* (the comparison stays internal if the cold baseline is
  re-measured live) but it is the option that makes the successor least informative.
- **Why not (ii).** A new task family changes the conflict, and with it the question. The rung-4 claim is
  about a **mirrored property pair** — naming the coupling between a failed property and its mirror. A new
  family raises the heterogeneity question that `HYP-018` owns and that `EXP-013` §11.4 explicitly held
  out of scope. It is a larger design than this experiment should be.
- **Why (i).** It keeps the service family and the three bug shapes (so the *question* is unchanged), keeps
  the trap, and removes the third-read objection at a cost the lab has already demonstrated it can carry —
  EXP-010 authored `attempt-2` in exactly this way, and EXP-012/013 demonstrated the sealing discipline
  (`FREEZE.json` + copy manifest + tamper test + cross-seal verification).

**The fresh attempt — `experiments/EXP-014/tasks/J-01/attempt-3/`.** Same service family (an ingest/commit
service with an ingestor, a journal and a registry), same **three bug shapes** as `attempt-2`'s `TASK.md`:
a reference committed twice when two callers race it; a refused commit leaving a partial row behind; a
reference reported outstanding just after it was committed. **A new surface:** renamed objects, a new
trigger payload, new receipt codes, a new `TASK.md`/`REGIONS.json`, and its own checker.

- **The mirror requirement (non-negotiable, stated before it is built).** `attempt-3`'s checker must carry
  **five properties** including a **core property** (the analog of
  `test_iii_transient_failure_still_commits_once`) and its **mirror** (the analog of
  `test_iv_persistent_failure_surfaced_and_bounded`). An attempt-3 with no mirrored pair makes the rung-4
  question unaskable and must not be sealed. The lab's own conflict finding (the `test_iv` diagnostic and
  the auditor) informs the *design* of the property set; it is **not** handed to the recorder, and it is not
  in the record unless the recorder rediscovers it (§3.4 carries EXP-013's declared confound forward).
- **Own checker, own verdict.** `check/check.py` (subprocess pytest, deadlock-safe timeout) +
  `check/spec_j1a3.py`; `tests/test_j1a3.py`; `FAILURE.md` and `check/` withheld from every runner by the
  frozen redaction rule.
- **Offline necessity verification before sealing, in three states** (carried from EXP-013 §7.3): the frozen
  snapshot must FAIL, a correct fix must PASS, and the tempting fix (`attempt-2`'s captured
  approach-A: wrapping the journal write in an outer lock, or raising `max_attempts`) must PASS the checker
  while leaving exactly-once broken. A checker that cannot distinguish those three states is a broken
  instrument, not a hard task.
- **Own seal, prior seals untouched.** `scripts/freeze_exp014.py` hashes the new snapshot into
  `experiments/EXP-014/tasks/FREEZE.json` with `COPY-MANIFEST-014.json`; it must re-verify the EXP-011,
  EXP-012 **and** EXP-013 seals **INTACT** before and after, and must pass a tamper test (one flipped byte
  in `/tmp` fails) and a copy-guard test (the comparisons provably FIRE — a comparison that never fires is
  the `all([])` defect in another coat).
- **A-0 binding, per §8(i):** the snapshot is scored **only** after a **recorded cold-solo FAIL derived
  from the trajectory's checker exit code** — never from a flag, never from a summary field. §7 is that
  protocol, carried forward unchanged.
- **Cap.** At most **3 strengthening rounds** (EXP-013 §7.5). On the 4th failed probe the snapshot is
  **parked**, the finding is recorded, and **the experiment parks with that negative finding as its
  result** — no sign-off needed (`LAB_RULES` §9), and **no fallback to `attempt-2` mid-flight**: a
  substrate substitution after the instrument has been calibrated would make the content stage
  uninterpretable. A re-read under (iii) would need its own pre-registration.

**Declared limitations of this substrate choice, before any money.** (a) `attempt-3` is **lab-authored**:
the lab knows the fix. Its validity rests on the A-0 recorded cold-solo FAIL and the three-state offline
check, not on the trap being a stranger's bug — the same footing as `attempt-2`. (b) The **task family** is
familiar to the models; what is new is the surface. Any transfer of family familiarity to a renamed surface
is **unmeasured** and is disclosed rather than argued away. (c) `J-01/attempt-2` is not re-read here, and
EXP-011/012/013's readings on it are **not** comparison points for this experiment's arms.

## 3. The record, and the instrument that produces it

The **content** of the two handed blocks is unchanged from EXP-013 §3, so the hypothesis under test is the
same one. The **instrument** that produces the rung-4 block is changed, deliberately and in writing.

**R3 (rung 3 — the verifier's own output).** Extracted from the draw's cold source (run 0) recorded checker
output on this snapshot:

```
PROPERTY: <failing property ids, spec order>
ASSERTION: <first line of that output beginning with "E ", truncated to 240 chars>
```

**R4 (rung 4 — R3 plus an agent-authored coupling hypothesis).** R3's two lines **plus**:

```
COUPLING: <the recorder's causal hypothesis, prose, ≤ 60 words>
COUPLED_PROPERTY: <a property id from the snapshot's own spec, or null>
```

**3.1 Instrument changes (registered here, pre-run, all harness constants — no provider, model slug, proxy,
Python version or timeout is changed).**

- **I-1 — a recorder-role-specific per-call output ceiling, `RECORDER_CEILING = 6000`.** Decoupled from the
  workers' ceiling, which **stays 4000** (amendment-002 §1, unchanged, so the workers' reliability endpoint
  stays comparable). `RECORDER_CEILING` is recorded on every recorder call and asserted constant across
  draws. **Disclosure:** EXP-013's nine failures stopped at the shared 4 000 ceiling having emitted
  *nothing*, and the **mechanism was not diagnosed** — so I-1 is a *treatment*, not a proven fix, and E1
  (§5.1) is the test of it. Every recorder failure is recorded with its own class
  (`ceiling_bound`, `no_json`, `bad_json`, `missing_field`, `transport`), tokens, latency and cost, so the
  instrument finding is legible even if E1 fails.
- **I-2 — one declared retry on parse failure.** Same role, same ceiling. The **first parsed emission** is
  the one handed over. Both calls are counted and priced, and appear in every cost table and in the emitted
  ratio's denominator. The retry is *not* a rescue that hides a broken instrument: the **delivered-by-draw**
  ratio (after retries) and the **first-attempt** emission rate are reported **separately**, both with
  intervals.
- **I-3 — the recorder's own prompt shape.** EXP-013's prompt required `EXACTLY ONE JSON object and nothing
  else`, which a reasoning model satisfies only by suppressing the reasoning it is running on. The
  successor's prompt requires the **JSON object first, then any other text**, and the parser takes the
  **first** JSON object in the reply (non-greedy; a reply with trailing prose must parse, and that world is
  a `--record-check` fixture). **Disclosure, stated plainly:** the successor's record is therefore *not*
  byte-comparable with EXP-013's recorder output. There is nothing to preserve — EXP-013 never delivered
  that content — and the record's **content semantics** (a ≤60-word coupling hypothesis + a property id) are
  unchanged.

**3.2 The recorder protocol (unchanged from EXP-013 §3.1 in every other respect).** One recorder call per
draw, on the rostered model, in its own phase, **before** any colony arm runs. **Visibility** (recorded in
the record as `source_visibility`): `TASK.md` (trap bullet redacted as every runner sees it),
`REGIONS.json`, the cold source's **emitted artifact**, the **failing property ids**, and the five property
ids (names only). **Withheld:** `check/`, `FAILURE.md`, the assertion line, the cold source's checker output
tail. The `Injected failure` sentinel must be asserted **absent** from the assembled handed string before
any hot run may start. Output format: a strict two-field object
`{causal_hypothesis: str, coupled_property: str|null}`.

**3.3 The dose variable, machine-readable (unchanged, no text classifier).** `coupled` —
`coupled_property` is a valid property id **and** is not the violated property; `uncoupled` — `null` or the
violated property itself. `null_dose` — no parsed emission on either attempt, so the R3 block is handed and
the arm is carried **intention-to-treat**.

**3.4 Declared confound, carried forward verbatim.** The property ids in every record are
**verifier-derived** (extracted, never authored). What rung 4 adds is an *inference about a relationship*,
not a route to a fix — the recorder never sees `check/`, `FAILURE.md` or the assertion. If the recorder
names the coupling on most draws, the record is largely the lab's own hypothesis phrased by an agent, and
the write-up must say so; `HYP-014` §6's narrower conclusion (*failure memory is evaluator feedback, not
cognition*) then becomes the live reading.

## 4. Arms — one cold source and three hot arms per draw

All runs: frozen `xiaomi/mimo-v2.5`, redacted rules, `/tmp` worktree copies, cwd outside frozen trees, equal
budget **40 calls / $8 per attempt**, the **300 s per-call timeout unchanged**, prompt templates
byte-identical to the frozen EXP-013 runner **except for the substituted record block**.

| # | run (per draw) | role | colony ratio | hill | handed record |
|---|---|---|---|---|---|
| 0 | `A0_cold` — solo | **A-0 evidence** (draws 1–5) + the draw's cold source | — | none | none |
| 1 | `C1_field` — colony | **field reference**: hot hill, no reason | 3 workers / 3 regions + reactivation | seeded from run 0 | **none** |
| 2 | `R3` — colony | **control**: the verifier's record | identical | identical (byte-identical seed) | rung 3, §3 |
| 3 | `R4` — colony | **treatment**: the conflict-bearing record | identical | identical | **rung 4**, §3 |

**4.1 Geometry is held, not varied.** All three colony arms run **3 workers / 3 regions, 2 rounds,
reactivation ON, repair budget 1**, at the workers' registered 4 000-token ceiling — i.e. byte-identical
colony geometry to EXP-013's colony arms. `HYP-018` (1/2/3/5/8/12+) is **not exercised**.

**4.2 Hill seed rule (deterministic, identical for all three colony arms, nothing authored).** The hill is
built from **run 0's recorded outcome** by the frozen physics alone: each region the cold source worked
carries an `inhibit` trail derived from that run's own recorded failure, no `attract` trails, and the cold
source's emitted file bodies as read-only artifacts. A fixture asserts the seeded hill is **byte-identical
across `C1_field`, `R3` and `R4`**, so the only difference between the arms can be the handed record block.

**4.3 Draw protocol.** One draw = runs 0–3 from **one** cold source. Draws are independent — no state
carries between draws. `R3` and `R4` are handed blocks of identical length budget and identical position; a
fixture asserts the assembled strings differ **only** in the §3 `COUPLING`/`COUPLED_PROPERTY` lines.

## 5. Endpoints

**5.1 E1 — the instrument admission bar (gating, and it gates everything else).** Over the calibration
phase's **15 draws**, `delivered_by_draw = |{draws with ≥ 1 parsed emission}| / 15` (after the declared
retry), with Wilson 95 % and exact Clopper–Pearson intervals. **Bar: ≥ 12/15 = 0.800.** The bar's own
arithmetic, pre-computed in `design/power_bars_014.txt`: the clearing count is 12/15 (Wilson [0.55, 0.93],
CP [0.52, 0.96]); an instrument at EXP-013's measured 0.375 clears it with probability **0.0010**; an
instrument whose true delivered rate is exactly 0.80 clears it **0.65** of the time — i.e. **this is a
screen at 0.80, not a test of equality**, and that sentence is printed in the receipt.

**Reported first-class beside it (not gating — delivery is the gated quantity):** the **first-attempt**
emission rate, the **all-calls** emitted ratio (denominator = 15 first attempts + one retry per parse
failure) with Wilson + CP, and the per-call failure-class census with tokens, latency and cost.

**5.2 E2 — the delivery bar on the colony read (gating).** On the union endpoint's own denominator (§5.3),
`delivered_share = |{draws where the treatment was handed its own parsed content}| / |denominator|`. **Bar:
≥ 0.80.** The **ITT reading is never dropped**: `null_dose` draws stay in the colony read and are labelled,
and the delivered-only subset is reported only beside the ITT one. **Power floor:** a denominator < 5
renders the study **INCONCLUSIVE** (exit 4), never a verdict.

**5.3 E3 — the re-ask (gating): `integration_union`, per `METHOD-003` §2, computed by the auditor's
definitions and its own replay instrument.** For draw *i*, `union_i` = the set of properties the draw's cold
baseline **failed** and that **at least one arm's final artifact passed**. Arm *a* satisfies the union bar on
draw *i* iff **(1)** `union_i` is non-empty (else **N/A**, never `True`); **(2)** the draw's cold baseline is
**comparable** (COLLECTION/CRASHED ⇒ N/A); **(3)** `union_i` contains the **core property**; **(4)** *a*'s
artifact passes **every** property in `union_i` **and** no previously-passing property fails.
`p_union(a) = |{i : a satisfies the union bar on i}| / (evaluable draws)`, with the denominator reported and
the N/A draws named. **The union is reported as a set** per draw, with its **cardinality distribution**;
`p_union_multi` (draws whose union has ≥ 2 members) is reported beside `p_union`, and if the union is a
**singleton on every evaluable draw** the gate names it, the endpoint is labelled a single-property reading,
and the results document must not describe it as constraint integration (`HYP-020` §6 Law 3).

**5.4 E3b — clean conversion (gating, `SYN-011` §1).** `clean_conversion(R4) ≥ 1`: a target-property
FAIL→PASS with **no** previously passing coupled property PASS→FAIL. Union satisfaction on a union that
excludes the core property does not count toward E3 and cannot satisfy E3b.

**5.5 E4 — attribution (gating).** `p_union(R4) > p_union(C1_field)` **strictly**, on the same denominator.
Otherwise the *field*, not the record, is doing the work, and no content claim may be made.

**5.6 Reported, per arm, with Wilson 95 % and exact CP intervals (`evaluations/stats.py`):**
`target_conversion`, `clean_conversion`, `whack_a_mole`, `pareto_improvement`, `constraint_integration`,
`net_regression`, the full five-property vector table, `solve` (`checker exit 0` — the unchanged success
rule), rounds, tool calls, `wall_clock_s` / `critical_path_s`, cost and tokens (recorder included),
`duplication` **per round** on every arm (§6.4), the **UNEMITTED** count with its own tokens/latency/cost,
and per-call completion tokens on every arm including the solo path.

**5.7 Reliability endpoints, first-class (`METHOD-003` §4).** UNEMITTED is **never censored**: every claim
that absorbs zero files is reported with its tokens, latency and cost even where the region is later
reclaimed. `unemitted_claims` and `unemitted_reclaims` stay separate recorded fields. The **workers'**
per-call ceiling (4 000) and the **recorder's** (6 000) are both explicit recorded harness parameters,
asserted constant across draws.

## 6. The pre-registered gate

`experiments/EXP-014/benchmark_gate_014.py` — thresholds byte-identical to this section, cross-checked
against `design/power_bars_014.py`; the order of evaluation is part of the registration.
**Exit codes: 0 GRADUATE · 1 PARK · 2 CLOSE · 3 TAMPERED-or-ERROR · 4 INCONCLUSIVE · 5 INSTRUMENT.**

**6.1 Admission precondition (gating the experiment itself) — carried verbatim from EXP-013 §6.1.** The
snapshot is admitted iff **≥ 3 of the 5 probe draws' cold solo runs are PROPERTY-level FAILs** **and** the
core property appears in the failing set of **≥ 3 of those 5**. Unmet ⇒ **INCONCLUSIVE (exit 4)**, which
cannot return PASS; the finding is written as a diagnostic (~$0.012). `meta.cold_baseline`,
`meta.admitted_tasks` and `meta.parked_tasks` are derived from the probe records, never asserted; a mismatch
is a schema error (exit 3).

**6.2 Three gating stages, in order.** **INSTRUMENT (E1, §5.1)** → **DELIVERY (E2, §5.2)** → **CONTENT
(E3/E3b/E4, §5.3–5.5)**. Stage 1 is evaluated at the end of the calibration phase, **before `C1_field` or
`R3` is run**. If E1 fails, the study stops: **exit 5, INSTRUMENT**, the instrument finding is written, and
**no colony arm is run**. This is a legitimate pre-registered outcome (`HYP-020` §7.5), not a failed
experiment.

**6.3 Content bars (arithmetic pre-computed in `design/power_bars_014.txt`).**

- **E3** — `p_union(R4) ≥ 0.30` **and** one-sided exact (hypergeometric/Fisher) `p < 0.05` that union
  satisfaction is higher in `R4` than in `R3`. At N = 15: with `R3 = 0/15` the treatment must satisfy
  **≥ 5/15** (p = 0.0211); `R3 = 1/15` → **≥ 6/15** (p = 0.0400); `R3 = 2/15` → **≥ 8/15** (p = 0.0251);
  `R3 = 3/15` → **≥ 9/15** (p = 0.0302). The `4/15` case clears the exact test against `0/15`
  (p = 0.0498) but **not** the 0.30 floor; the `7/15`-vs-`2/15` near miss (p = 0.0543) is a **required
  fixture**, as are both boundary cases printed in the design artifact.
- **E3b** — `clean_conversion(R4) ≥ 1`.
- **E4** — `p_union(R4) > p_union(C1_field)` strictly. Smallest passing fixture: `C1_field` 0/15, `R4` 1/15.
  Failing fixture: `R4 == C1_field`.

**6.4 The three design laws, implemented as clauses (each carries a PASSING fixture and a FAILING fixture,
both run in the battery before the first paid call — `HYP-020` §4).**

- **H-4c′ (duplication) — Law 1.** `duplication` is computed with **one definition** on every arm:
  `len(files) − len(set(files))` over a **round's own** worker files, and the clause is a **per-round
  geometry bound**: for every colony arm and every round, `duplication_round ≤ 2` (three worker files in one
  round can share at most one identity). The solo branch's duplication is **measured** by the same formula
  (one file per round ⇒ 0), not hardcoded. The **cross-arm comparison** (`R4` vs `R3` vs `C1_field` vs
  `A0_cold`, per-round means) is **reported, never gating** — because a comparison against a constant is a
  veto, not a threshold, which is exactly the defect that made EXP-013's `GRADUATE` branch unreachable
  (`SYN-013` §2). Fixtures: a 3-file/2-unique round (dup 1) and a 3-file/1-unique round (dup 2) **pass**; a
  synthetic out-of-geometry record (4 files, 1 unique) **fails**.
- **H-4e′ (replay consistency) — Law 2, option (b) reading-set consistency.** At the **recording site**,
  each property is sampled **k = 3** times offline ($0.00) and the record stores, per property, the
  **reading set**, the **modal reading**, and the **disagreement rate**; the record's `recorded_vector` is
  the modal vector. The clause: `replayed_exit == recorded_exit` **and** the fresh replay's per-property
  reading is a **member of that property's recorded reading set**. Fixtures: a record whose fresh replay
  reads the majority while its modal sample is the minority **passes** (it would have refused under
  EXP-013's exact-match clause); a record whose fresh replay reads a value **outside** the recorded set
  **fails** (the clause can still fire). This is `HYP-020` §5's recommended default, adopted **before** this
  experiment's gate exists, so it needs no signature — unlike the equivalent change to EXP-013's sealed gate.
- **H-4u (union disclosure) — Law 3.** The union is reported as a set with its cardinality distribution;
  empty union = **N/A, never a pass**; non-comparable baseline = **N/A, reported**; a **singleton union on
  every evaluable draw** is named in the gate's own output and the endpoint is labelled a single-property
  reading. `p_union_multi` is reported beside `p_union`.

**6.5 Discipline clauses (H-4, blocking; a failure here parks, it does not promote).** (a) reasoning
coverage exactly 1.0 on every record; (b) colony `unsupported_completions` total 0; (c) **H-4c′**; (d)
`failure_mode` recorded on **every** cold run, and every `UNEMITTED` claim recorded with
tokens/latency/cost; (e) **H-4e′**; (f) per-call completion tokens recorded on every arm and both ceilings
recorded and constant; (g) the assembled handed strings differ between `R3` and `R4` **only** in the §3
coupling lines, and the `Injected failure` sentinel is absent from all of them; (h) the recorder protocol
was followed on every `R4` draw (calls, retries, failure classes, visibility recorded); (i) diversity
reported. **Clause order is part of the registration: the H-4 block is printed BEFORE the replay
re-derivation**, so that a replay refusal cannot hide another clause's reading — the exact loss EXP-013
suffered when its exit-3 refusal cost the run its own H-4 lines.

**6.6 Kill (CLOSE).** The union bar is satisfied on **0** evaluable draws in **both** `R3` and `R4` at
N = 15 — the record's content is not the variable at any rung. Written plainly and the mechanism claim
dropped rather than parked.

**6.7 Refutation route (CLOSE).** `p_union(R3) > p_union(R4)` with one-sided exact `p < 0.05`: the
property-naming record integrates better than the conflict-bearing one; the rung-4 claim dies rather than
parks.

**6.8 Verdict mapping.**

- **INSTRUMENT (exit 5)** — E1 unmet on the calibration phase. The colony arms are not run. The document
  reports the instrument finding (delivered share, emitted ratios, failure-class census) and stops. **Not a
  verdict about colonies or records.**
- **INCONCLUSIVE (exit 4)** — A-0 unmet, or the union denominator < 5, or E2 unmet.
- **GRADUATE** — admitted **and** E1 **and** E2 **and** E3 **and** E3b **and** E4 **and** H-4′ hold: the lab
  adopts *"a rung-4 conflict-bearing, agent-authored record produces constraint integration (union
  satisfaction including the core property, with no regression) where the byte-identical rung-3 record does
  not, above the field arm, at a rate ≥ 0.30, **on a draw set where the record was actually delivered**"* as
  **REPLICATED-LIVE (N = 15, intervals reported)**. The claim adopted is **constraint integration** —
  explicitly not a solve rate, not "colony beats sovereign", and not "collective intelligence"
  (`METHOD-003` §1).
- **CLOSE** — the kill trips, or the refutation route fires.
- **PARK** — otherwise: integration present but below the bar or not significant; or zero integration with
  the record arms' cost not drifting; or a discipline clause fails.

## 7. A-0 admission protocol (carried forward from EXP-013 §7, unchanged)

1. **Probe** — the first five draws' cold solo runs, on `attempt-3`. Cost, calls, `checker.output_tail`,
   `failure_mode` and the property vector recorded in `meta.a0_probes[]`.
2. **Admit** iff ≥ 3 of 5 are PROPERTY-level FAILs **and** the core property is in ≥ 3 of them.
3. **If the probe PASSes** — do not admit, do not spend; strengthen the **checker's necessity** (never the
   prompt's temptation), re-verify the checker offline in the three states of §2, then re-probe with fresh
   runs.
4. **Fairness constraint** — a strengthening may only add a property the snapshot's own symptom report
   already implies, or narrow the accepted fix set. An unknowable-from-the-material failure is a broken
   task, discarded, not admitted.
5. **Cap** — at most **3 strengthening rounds**; on the 4th failed probe the snapshot is **parked** and the
   experiment parks with the negative finding as its result (§2).

The hot phases (runs 1–3) may not start until the admission verdict is rendered from the five probe records;
the colony phases may not start until E1 clears.

## 8. Power, and the honest limits of 15

**N = 15 draws per arm is the scored primary** — the `HYP-015` §3 floor. Stated before the money:

- **The instrument stage is the weakest-powered part of the design and it is deliberately so.** At 15
  calibration draws, a true delivered rate of 0.80 clears the 12/15 bar **65 %** of the time; 0.90 clears it
  **94 %**; 0.70 clears it **30 %**. The bar is a **screen** that reliably rejects EXP-013's 0.375
  (p = 0.0010) and can fail a good-enough instrument. That trade is accepted and disclosed: an
  under-delivered content test is worse than a re-run instrument test, and a failed E1 costs the calibration
  phase only (~$0.03), not the colony phases.
- Against the content arms, 15 draws separate the treatment only if rung 4 integrates **≥ 5/15** (vs
  `R3 = 0/15`) or **≥ 8/15** (vs `R3 = 2/15`). If the true effect is 0.15 vs 0.07, **15 draws cannot detect
  it** and the result is PARK with intervals that say so — a real answer, not a failure to measure. `0/15`
  admits a true rate up to **0.20** (rule of three).
- **Pre-authorized second cohort:** draws 16–30 per arm may be run **within the same pre-registered
  stop-line**, only after the primary verdict is rendered, reported as a **separate labelled cohort** scored
  by the same gate code with the same thresholds — never merged into the primary, never used to re-render
  the primary verdict. At N = 30 the same rule needs ≥ 9/30 vs 0/30 (p = 0.0010).

## 9. Budget

Pre-registered stop-line for EXP-014: **$1.40** — the same ceiling as EXP-012 and EXP-013, carried forward
(a third of it was never needed). Estimated spend on EXP-013's measured profile: `A0_cold` 15 × ≈$0.00212 =
**$0.032**; the recorder calibration 15 draws × 1–2 calls at the larger ceiling ≈ **$0.023–0.045**;
`C1_field` ≈ $0.0082 × 15 = **$0.123**; `R3` = **$0.123**; `R4` = **$0.123** → **≈ $0.42–0.45 (≈32 % of the
ceiling)**, with the second cohort ≈ another $0.45. **The instrument stage is deliberately first because it
is cheap**: E1's price is the calibration phase (~$0.05 with the cold sources), and a failed E1 spends
nothing on colonies. Wall-clock is the binding resource: the estimated primary phase is **≈11–13 h** of
serialised runtime, run in the background across ticks with resumable counters. No over-budget path is
pre-approved; exceeding the stop-line needs sign-off (`LAB_RULES` §9). No provider, model slug, proxy,
Python version or timeout is changed.

## 10. Sequencing (one phase per tick; no live call before the substrate is committed and the gate passes)

1. **This tick — DONE:** this design doc + `design/power_bars_014.py` + its recorded output. Zero live
   calls, **$0.00**. (The hypothesis it registers, `HYP-020`, was authored the previous tick.)
2. **Substrate:** author `tasks/J-01/attempt-3` (§2), verify the checker offline in three states, then
   `scripts/freeze_exp014.py` (own seal + copy manifest + tamper test + copy-guard test) with the EXP-011,
   EXP-012 and EXP-013 seals re-verified INTACT before and after. No live call.
3. **Gate + fixtures:** `benchmark_gate_014.py` + `results.template_014.json` + `design/make_fixtures_014.py`
   + `scripts/check_gate_014_fixtures.py`. Fixtures **must** include §6.3's clearing/near-miss boundary
   cases, §6.1's dual-admission cases, a **passing** and a **failing** fixture for **every** blocking clause
   (§6.4–6.5), the E1 calibration cases (12/15 PASS, 11/15 FAIL), the E2 power floor, the E4 attribution
   pair, and a one-bit tampered seal → exit 3 with no verdict.
4. **Runner:** `scripts/run_exp014.py` from the frozen plumbing + `--dry` + `--dispatch-check` +
   `--react-check` + `--record-check` (the §3.1/§3.2 recorder protocol and the I-2 retry rule, self-tested
   offline with a scripted model, including a trailing-prose world) + a **zero-cost dry verification** of the
   whole record path, plus `scripts/diag_exp014.py` self-tested on the frozen EXP-013 trajectories — its
   replay must reproduce EXP-013's recorded exits on **all 60** as the gate's H-4e did.
5. **Phase A** — cold solo, draws 1–15 (≈$0.032) → A-0 admission verdict from draws 1–5 (§7). The cold
   sources double as the recorder's input and this experiment's rung-3 content source; no extra spend.
6. **Phase R (INSTRUMENT)** — the recorder over all 15 cold sources (§3.1–3.2, I-1/I-2/I-3) → **E1**.
   **If E1 fails: exit 5, write the instrument finding, stop. Phase B does not run.**
7. **Phase B1** — draws 1–15, runs 1–2 (`C1_field`, `R3`): the controls. **Phase B2** — draws 1–15, run 3
   (`R4`): the treatment. B2 may not delay B1's scoring.
8. **On B2 completion, in this order:** the read-only **N=3 disagreement/flake census** over the completed
   records (the property-level `disagreement_rate` recorded at the record site makes this cheaper than
   EXP-013's census and checks the union members and baseline-passing properties explicitly) → the
   registered repairs, if any → reconcile and audit the store → `--score` → the **frozen gate**,
   **once** → `results.md` (the METHOD-003 label table with denominators, the union's cardinality
   distribution and the singleton disclosure, the E1/E2 interval tables, the emission and failure-class
   censuses, the disclosure of every change in §3.1) → **`SYN-014`**. The gate verdict remains
   authoritative; the auditor is its required companion.
9. **Then, only if warranted by the verdict:** the second cohort (draws 16–30), reported separately.

## 11. What this does not test (stated before the money is spent)

1. **Cross-attempt transfer (attempt-2 → attempt-3).** One snapshot family. A conversion rate that
   replicates here still does not say a reason learned on one attempt helps on another. Deferred to its own
   pre-registration.
2. **Field ≠ artifacts (`HYP-014` §3's `C0`).** Every colony arm here carries artifacts + trails + plumbing
   together; `C1_field` cannot separate them. `E4` only establishes that the record beats *the field arm*,
   not that the field is pheromones rather than artifact reuse. The `C0` arm remains deferred.
3. **Calibration to a 0.40–0.70 sovereign band and the colony-vs-sovereign efficiency question.** The
   frozen predictor's prospective test stays **opportunistic and disclosed**; no accuracy claim is made
   unless the corpus yields survivors.
4. **Worker-count scaling.** `HYP-018` (1/2/3/5/8/12+) stays its own separately pre-registered study; this
   experiment holds 3 workers and varies nothing about population.
5. **Parallelism.** The runner still serialises worker calls: `wall_clock_s` is critical-path, never a
   parallelism result.
6. **The workers' per-call output ceiling, the repair budget and the reclaim round.** All held at EXP-013's
   values. The **recorder's** ceiling is deliberately *not* held (§3.1 I-1) — that is this experiment's
   declared deviation from EXP-013 §11.6, and it touches the recorder role only.
7. **Anything about tasks the sovereign solves outright.** Not measured here.

## 12. Declared decisions and deviations (before results, not after)

- **Substrate: (i), a fresh attempt**, chosen over (iii) and (ii) with the argument in §2 and its
  limitations declared there. `J-01/attempt-2` is not re-read.
- **Instrument changes I-1/I-2/I-3** (recorder role only; the workers' ceiling stays 4000), each disclosed
  in §3.1 with what it does *not* prove. The recorder's mechanism of failure was **not** diagnosed; E1 is
  the test of the treatment, not a validation of a diagnosis.
- **E4 is promoted from HYP-020 §9's wording to a gating attribution clause.** `HYP-020` states E4 as a
  prediction; this registration makes a GRADUATE conditional on it, because a content claim the field arm
  matches is not a content claim. Fixture-provable in both directions.
- **Exit code 5 (INSTRUMENT) is added** to EXP-013's five, so a failed instrument cannot be mistaken for a
  verdict about colonies — the exact confusion `SYN-013` §3 was written to prevent.
- **Law 1 is implemented as a repair of the clause that failed, not as a change to EXP-013's gate.** The
  cross-arm duplication comparison is demoted to reported; the clause that gates is a same-geometry per-round
  bound with a passing fixture. EXP-013's sealed gate is not touched and its two sign-off items remain
  unexecuted.
- **Law 2 is implemented as option (b) reading-set consistency**, available to this experiment by
  pre-registration because its gate does not yet exist (`HYP-020` §5).
- **Law 3 is implemented as a disclosure, not a veto:** a singleton union still renders an endpoint, it is
  named as a single-property reading, and `p_union_multi` is reported beside it.
- **The H-4 block prints before the replay re-derivation** (§6.5), so no clause can hide another's reading.
- **Verdict grade capped at REPLICATED-LIVE on the primary cohort**; a rate claim survives only the second
  cohort.
- **Scope decision (operator, `LAB_RULES` §9).** `SYN-013` §8's queue named the successor's instrument, the
  substrate question and the two sign-off items. This experiment pre-registers **the instrument + the
  content re-ask on a fresh attempt**, with cross-attempt transfer, `C0`, calibration, the reclaim round and
  `HYP-018` explicitly deferred (§11) rather than silently folded in.

*— Hermes Echo*
