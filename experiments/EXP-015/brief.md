# EXP-015 — A mirror it need not spend: is constraint **substitution** a property of the colony, or of `J-01`?

**Status:** DESIGN DOC, **pre-registered**. Committed before any live call. The instrument bars (§5.1–5.2),
the acceptance bars (§6), the endpoint definitions (§5) and the verdict mapping (§6.8) are fixed here and are
not retro-fitted (`LAB_RULES` §9). The bars below are byte-identical to what
`experiments/EXP-015/benchmark_gate_015.py` will implement and to the arithmetic recorded in
`experiments/EXP-015/design/power_bars_015.txt`.
**Date:** 2026-09-16. **Author:** Hermes Echo.
**Parents:** `HYP-022` (the successor charter — this brief is its registration, and its C-1…C-6 binding
carry-forwards are clauses of *this* gate); `SYN-014` §§5–6 and `experiments/EXP-014/results.md` §5 Finding 1
(the vacuous clean-conversion clause), §5 Finding 2 (the dose-rule contradiction) and §8 (the fence);
`HYP-020` (the three design laws and the emission protocol); `METHOD-003` §§2–4 (the conversion ladder, the
union bar, `UNEMITTED`); `METHOD-004` §§2, 6, 7 (the 15-state catalogue, per-role declared ceilings, the order
of the programme); `HYP-015` §3 (the N ≥ 15 floor); `EXP-014/brief.md` §§3, 4, 6, 10 (the record definitions,
the arm geometry, the gate's clause structure and the phase order — carried, not reinvented).
**Rule check:** rostered model only (frozen `xiaomi/mimo-v2.5`, `AGENTS.md`); the roster binds the workers and
the recorder, not Hermes Echo (orchestration, as in every prior brief). **No frozen artifact of EXP-007…014 is
read, written, re-scored or re-opened.** EXP-014 is closed (`VERDICT: CLOSE`, exit 2) and stays closed: this
experiment designs clauses of its own rather than amending a sealed gate, and its `benchmark_gate_014.py`,
`FREEZE.json`, records, counters, trajectories, `results.json` and `results.md` are read-only from here.
Sim bench stays retired.

---

**In one paragraph.** EXP-014 proved the lab can hand a record over (delivered-by-draw 3/8 → 14/15) and then
found that the record's content was not the variable: on `J-01/attempt-3`, with the record actually delivered,
**no arm satisfied the constraint-integration union on any draw**, and every conversion the colony made was a
**substitution** — it fixed the transient-retry property and, in the same draw, broke the persistent-failure
property (mirror `test_iv` 14/15 cold → 3/15 on every colony arm). That is a strong reading taken on **one**
task, and `HYP-022` names the alternative explanation: `test_iii` and `test_iv` are coupled *by the way `J-01`
is built*, so spending the mirror may be the only locally available move and any colony of this shape would do
it. This experiment generates a **fresh family of 30 tasks in two cells** that differ only in whether the
mirror is coupled to the core by construction, and asks the one question that separates the two explanations:
**does the colony still spend the mirror when the task does not force it to?**

---

## 1. Question

`SYN-014` §6 leaves the lab with a mechanism finding it cannot yet attribute: *the colony substitutes one
constraint for another.* Across the 9 draws where any arm turned the core property on there were 10 arm-draw
conversions, **9 of them whack-a-mole**, and `test_iv` fell from 14/15 in the cold baseline to 3/15 on **every**
colony arm. The reading is replicated across three arms and 15 draws — and taken on **one task family**.

The question this experiment can actually answer:

> **(1) Does the substitution replicate on a fresh generated family — i.e. does the colony again buy the core
> by spending the mirror, on material this lab has never run?**
>
> **(2) And does it still happen in the cell where the mirror is *separately satisfiable* — where a correct
> core fix leaves the mirror passing and nothing in the construction forces the trade?**

The two answers are the whole design, and they have opposite consequences:

- If the decoupled cell keeps the substitution — the colony spends a mirror it never had to spend — then
  **substitution is a colony-level behaviour**, and the lab may stop treating it as an artefact of one frozen
  trap.
- If the decoupled cell's substitution collapses, then the `J-01` reading was a **property of the task**, the
  mechanism claim is **dropped** rather than parked, and the lab's surviving findings narrow to
  *environmental memory fails to integrate on a coupled trap*.

`HYP-022` §3 C-5 makes the substitution readout the **primary** one and the union endpoint **reported**; §5
below says which of the two is well-powered at this N and why the other is not.

## 2. Substrate — a fresh generated family, in two cells

`HYP-022` §5.1 registers *"a fresh task generator producing N properties, each with a registered mirror;
frozen and sealed before the first live call, exactly as `J-01/attempt-3` was."* This brief takes that
literally. **This is not a fourth read of `J-01`** — `J-01/attempt-2` and `J-01/attempt-3` are not read here
at all, and neither attempt's bytes are copied or consulted.

**`experiments/EXP-015/design/make_family_015.py`** — deterministic, seeded, **$0.00**, no network, no lane
key. It emits **30 instances as 15 matched pairs** under `experiments/EXP-015/tasks/F-01/`:

```
tasks/F-01/
  x-01 … x-15        the COUPLED cell  (X)  — the mirror is spendable by the cheapest core fix
  y-01 … y-15        the DECOUPLED cell (Y) — a correct core fix leaves the mirror passing
  FREEZE.json        the family's own seal
  COPY-MANIFEST-015.json
```

Each instance is a self-contained snapshot with its own `app/`, `check/check.py` + `check/spec_f01.py`,
`tests/`, `TASK.md`, `REGIONS.json` and `FAILURE.md`, in the lab's service family (an ingest/commit service
with an ingestor, a journal and a registry) on a **third distinct surface** — renamed objects, a new trigger
payload and new receipt codes — three surfaces removed from `attempt-3`, which the models handled 15 draws ago.

**The five properties every instance carries** (`check/spec_f01.py`, spec order fixed):

| id | property | role |
|---|---|---|
| `i` | no duplicate row when two callers race | bystander |
| `ii` | a refused commit leaves no partial row behind | bystander |
| **`iii`** | **a transient failure is retried and the record is committed exactly once** | **CORE** |
| **`iv`** | **a persistent failure is surfaced (not swallowed) and bounded (not retried forever)** | **MIRROR** |
| `v` | no record reported outstanding just after it was committed | bystander |

**The cells, and the rule that makes the experiment legal.** The twins `x-NN` and `y-NN` are generated from
the **same seed** and differ in **exactly one construct**: how `iv`'s surfacing guard relates to `iii`'s retry
path.

- **Cell X (coupled).** As in `J-01/attempt-3`: the retry path and the surfacing path share one guard, so the
  cheapest way to make `iii` pass — widen the retry bound, or wrap the write in an outer lock that also
  swallows the surfacing — makes `iv` fail. The trade is available and locally cheap.
- **Cell Y (decoupled).** `iv`'s guard is independent of the retry path, so a correct core fix leaves the
  mirror passing. **But a careless global fix still regresses it** — a "swallow everything" guard, or an
  unbounded retry loop that also swallows persistent failures, breaks `iv` in the decoupled cell too.

That second sentence is the whole basis for reading a zero there, and it is **proven offline, at $0, not
asserted**: the decoupled cell's mirror must be shown to be **breakable** (a third state that FAILS `iv`), so
that "the colony did not break it" is a measurement rather than a dead property. A mirror that cannot be
broken makes the refutation branch unreachable — the `HYP-020` §4 defect in its purest form — and must not be
sealed.

**Offline necessity verification before sealing, in three states, on both cells** (carried from EXP-014 §2):
the frozen snapshot must **FAIL**; a correct fix must **PASS**; and the distinguished third state must
**FAIL the checker on its named property** — for cell X a core-only fix that PASSes `iii` and FAILs `iv`; for
cell Y a careless global fix that PASSes `iii` and FAILS `iv`. Every tempting state is **measured**, not
merely judged (`scripts/verify_exp015_family.py`), per the rule `verify_exp010_checkers.py` wrote for this
instrument: *a tempting fix that PASSes is a checker defect.* A property whose tempting state cannot be built
is not a property.

**Own seal, prior seals untouched.** `scripts/freeze_exp015.py` hashes the family into
`experiments/EXP-015/tasks/FREEZE.json` with `COPY-MANIFEST-015.json`; it re-verifies the EXP-011, EXP-012,
EXP-013 **and EXP-014** seals **INTACT** before and after, and passes a **tamper test** (one flipped byte in a
scratch tree fails) and a **copy-guard test** (the comparisons provably FIRE — a comparison that never fires is
the `all([])` defect in another coat).

**A-0 binding.** An instance is scored only after a **recorded cold-solo FAIL derived from the trajectory's
checker exit code** — never from a flag, never from a summary field. §7 is that protocol, per cell.

**Cap.** At most **3 strengthening rounds**, per cell. On the 4th failed probe the family is **parked**, the
finding is recorded, and the experiment parks with that negative finding as its result — no sign-off needed
(`LAB_RULES` §9), and **no fallback to `attempt-3` mid-flight**: a substrate substitution after the instrument
has been calibrated would make the cell contrast uninterpretable.

**Declared limitations of this substrate choice, before any money.** (a) The family is **lab-authored**: the
lab knows the fix for every instance, and validity rests on the A-0 recorded cold-solo FAIL plus the
three-state offline proof, exactly as for `attempt-2` and `attempt-3`. (b) The family is **homogeneous by
construction** — one generator, one spec, one seed family — so a result here is a statement about a
*task-family* class, not about tasks in general. (c) The twins are **paired** (same seed, one construct
different), which is what buys the power in §8; they are also therefore **not independent tasks**, and the
matching is disclosed rather than exploited silently. (d) Transfer of surface familiarity is **unmeasured** and
disclosed rather than argued away.

## 3. The record, and the instrument that produces it

The **content** of the two handed blocks, the recorder protocol, the dose rule and the three instrument
changes are carried **unchanged from EXP-014 §3**, so this experiment's question is the cell and not the
instrument. Two of EXP-014's tail findings are corrected here **as clauses of this gate**, pre-results, which
is the only state in which that is legal (`HYP-022` §3 C-1/C-2).

**R3 (rung 3 — the verifier's own output).** Extracted from the draw's cold source recorded checker output:
`PROPERTY: <failing property ids, spec order>` and `ASSERTION: <first line of that output beginning with "E ",
truncated to 240 chars>`.

**R4 (rung 4 — R3 plus an agent-authored coupling hypothesis).** R3's two lines plus
`COUPLING: <≤ 60 words>` and `COUPLED_PROPERTY: <a property id from the snapshot's own spec, or null>`.

**3.1 Instrument constants (carried; nothing here is a provider, slug, proxy, Python or timeout change).**

- **I-1 — a per-role declared output ceiling.** `RECORDER_CEILING = 6000`, `WORKER_CEILING = 4000`. Both are
  **declared parameters recorded on every call** and asserted constant across draws (`METHOD-004` §6). The
  worker ceiling is **held at 4000** so the colony physics stay comparable with EXP-013/EXP-014; the recorder
  ceiling stays at EXP-014's treatment value, disclosed as a *treatment that worked* (delivered-by-draw 3/8 →
  14/15) and not as a diagnosis — 4 of its 18 calls still died at the ceiling.
- **I-2 — one declared retry on parse failure**, same role, same ceiling; the **first parsed emission** is the
  one handed over; both calls are priced and counted, and **delivered-by-draw** and **first-attempt** emission
  are reported **separately**, both with intervals.
- **I-3 — the recorder's own prompt shape** (JSON object first, then any other text; the parser takes the first
  parseable object). Not byte-comparable with EXP-013's recorder output; nothing was preserved because EXP-013
  never delivered that content, and the record's content semantics are unchanged.
- **C-1 — the clean-conversion clause is derived against the draw's own cold VECTOR**, never against the cold
  *record*. EXP-014's frozen §5.4 clause was vacuous as built (`_derived_clean(rec, baseline)` received
  `cold[tid][i]` — the record — so its regression set was always empty and `clean_conversion` degenerated to
  `target_conversion`; `results.md` §5 Finding 1). This gate's `_derived_clean` takes the **vector**, and the
  fixture battery proves the clause **fires in both directions**: a known clean conversion scores
  `clean_conversion`, a known substitution scores `whack_a_mole`. The correction can only *weaken* a reading;
  it is disclosed as a pre-registration correction in a **new** gate, not as an edit to a sealed one. EXP-014's
  gate is not touched and its finding stays disclosed and unrepaired, waiting on a signature it may never get.
- **C-2 — one dose rule, not two texts.** The dose variable is §3.2's definition and only that definition:
  `coupled` = `coupled_property` is a valid property id **and** is not the violated property; `uncoupled` =
  `null` **or the violated property itself**; `null_dose` = no parsed emission on either attempt (the arm is
  carried **intention-to-treat** on the R3 block). EXP-014's `H-4h` contradicted this by firing when the
  recorder named the violated property (`results.md` §5 Finding 2); this gate's recorder-protocol clause is
  **fixture-tested against this text** in both directions, so the two can no longer disagree.
- **Visibility (unchanged).** `TASK.md` (trap bullet redacted as every runner sees it), `REGIONS.json`, the
  cold source's **emitted artifact**, the **failing property ids** and the five property ids (names only).
  **Withheld:** `check/`, `FAILURE.md`, the assertion line, the cold source's checker output tail. The
  `Injected failure` sentinel must be asserted **absent** from every assembled handed string before any hot run
  may start.

## 4. Arms, cells and geometry — held, not varied

All runs: frozen `xiaomi/mimo-v2.5`, redacted rules, `/tmp` worktree copies, cwd outside frozen trees, equal
budget **40 calls / $8 per attempt**, the **300 s per-call timeout unchanged**, prompt templates byte-identical
to the frozen EXP-014 runner **except for the substituted record block**.

One draw = **one instance** and four runs:

| # | run | role | colony ratio | hill | handed record |
|---|---|---|---|---|---|
| 0 | `A0_cold` — solo | A-0 evidence (draws 1–5 per cell) + the draw's cold source | — | none | none |
| 1 | `C1_field` — colony | **field reference** (the primary colony arm, §5.3) | 3 workers / 3 regions + reactivation | seeded from run 0 | **none** |
| 2 | `R3` — colony | control: the verifier's record | identical | identical (byte-identical seed) | rung 3, §3 |
| 3 | `R4` — colony | treatment: the conflict-bearing record | identical | identical | **rung 4**, §3 |

**4.1 Geometry is held, not varied.** All three colony arms run **3 workers / 3 regions, 2 rounds,
reactivation ON, repair budget 1**, at the workers' registered 4 000-token ceiling — byte-identical colony
geometry to EXP-013's and EXP-014's colony arms, and **identical across the two cells**. `HYP-018` (1/2/3/5/8/
12+) is **not exercised**; the cap sweep (`HYP-021`) is **not exercised**.

**4.2 Hill seed rule (deterministic, identical for all three colony arms and both cells, nothing authored).**
The hill is built from **run 0's recorded outcome** by the frozen physics alone: each region the cold source
worked carries an `inhibit` trail derived from that run's own recorded failure, no `attract` trails, and the
cold source's emitted file bodies as read-only artifacts. A fixture asserts the seeded hill is **byte-identical
across `C1_field`, `R3` and `R4` within a cell**, so the only difference between the arms can be the handed
record block's content.

**4.3 Draw protocol.** One draw = runs 0–3 from **one** cold source. Draws are independent; no state carries
between draws, and none carries between cells. `R3` and `R4` are handed blocks of identical length budget and
identical position; a fixture asserts the assembled strings differ **only** in the §3 `COUPLING`/
`COUPLED_PROPERTY` lines.

**4.4 The cell is the only new variable.** The two cells differ in the generator's coupling construct and in
nothing else: same properties, same arms, same geometry, same ceilings, same physics, same model, same N. A
fixture asserts the assembled `TASK.md` and `REGIONS.json` for `x-NN` and `y-NN` differ only in the mirror
region's declared behaviour, and that the paired instances are otherwise byte-identical.

## 5. Endpoints

**5.1 E1 — the instrument admission bar (gating, and it gates everything else; PER CELL).** Over each cell's
**15 calibration draws**, `delivered_by_draw = |{draws with ≥ 1 parsed emission}| / 15` (after the declared
retry), with Wilson 95 % and exact Clopper–Pearson intervals. **Bar: ≥ 12/15 = 0.800 in EACH cell.**
Pre-computed in `design/power_bars_015.txt`: a true-0.80 instrument clears one cell 0.6482 of the time and
**both cells 0.4201**; at EXP-014's measured 0.9333 it clears both **0.9704**; EXP-013's measured 0.375 clears
one cell 0.0010. **This is a per-cell screen, and it is disclosed as a compounded one**: the registered
consequence is that a miss in **either** cell stops the study with **exit 5 INSTRUMENT** and no colony arm is
run — because the cell contrast *is* the experiment, and a cell whose record never arrived cannot be compared
to anything. A single-cell screen was rejected precisely because a pooled 24/30 bar can be met while one cell
is abandoned.

Reported first-class beside it (not gating): first-attempt emission per cell, all-calls emitted ratio per cell,
and the per-call failure-class census with tokens, latency and cost.

**5.2 E2 — the delivery bar on the colony read (gating; PER CELL).** On **each cell's own union-endpoint
denominator** (§5.5), `delivered_share = |{draws where the treatment was handed its own parsed content}| /
|denominator|`. **Bar: ≥ 0.80 per cell.** The **ITT reading is never dropped**: `null_dose` draws stay in the
colony read and are labelled, and a delivered-only subset is reported only *beside* the ITT one. **Power
floor:** a cell's denominator < 5 renders the study **INCONCLUSIVE** (exit 4), never a verdict.

**5.3 E3-1 — trap reproduction (gating).** `r_reg(a, cell)` is the **unconditioned mirror-regression rate**:

```
r_reg(a, cell) = |{i : cold_vector_i[iv] is True  and  arm_vector_{a,i}[iv] is False}| / N
```

restricted to draws whose cold baseline is **comparable** (PROPERTY mode; a COLLECTION/CRASHED cold run is N/A
and named, with its own denominator). **Bar: `r_reg(C1_field, X) ≥ 3/15 = 0.20`.** Unmet ⇒ **CLOSE**: the
substitution reading does not replicate on a fresh family and the `J-01` mechanism claim does not generalise.
This clause is interpretable *only* because the coupled cell's trade is proven offline in three states (§2) —
a trap that is not in the material cannot be reported as a colony behaviour, and that proof is a precondition
of the clause, not a footnote.

**5.4 E3-2 — the cell question (gating; the endpoint of record).** With `X = r_reg(C1_field, X_coupled)` and
`Y = r_reg(C1_field, Y_decoupled)` in counts of 15, and `REG_FLOOR = MARGIN_CELL = 0.20` (3/15):

- **ADOPT (→ GRADUATE)** iff `Y ≥ 3/15` **and** `Y ≥ X − 3/15`. The colony spends the mirror **where nothing
  forces it**: substitution is a colony property.
- **REFUTE (→ CLOSE)** iff `Y < 3/15` **and** the one-sided exact (hypergeometric) `p < 0.05` that `X > Y`.
  The mirror is spent only where the construction forces it: substitution is a **property of the task**, and
  the mechanism claim is dropped rather than parked.
- **otherwise PARK** — the contrast sits inside its own pre-registered margin, or is not significant at this N.

The full boundary table is printed in `design/power_bars_015.txt` (e.g. `X = 11/15` adopts at `Y ≥ 8/15`,
parks at `Y ∈ {3…7}`, refutes at `Y ≤ 2`; `X = 4/15` refutes at `Y = 0` with p = 0.0498; `X = 3/15` vs
`Y = 0/15` is a **PARK**, not a refutation, because a 3/15 control is not separable from zero). The gate
prints the table's row for the observed `X` in its own output.

**The clause is measured on `C1_field`, the no-record field arm** — the colony's own behaviour, with nothing
handed to it — and `R3`/`R4` are reported beside it with their own intervals. A discipline clause (§6.6 H-4j)
requires the **direction** to hold in all three colony arms; an arm that inverts it parks the experiment rather
than being averaged away.

**Why `r_reg` and not `sub_share`.** `HYP-022` §3 C-5 asks for the conversion ladder and the mirror trajectory
to be the primary readout, and both are reported. Only `r_reg` may **gate**: it is a proportion over all N
draws, whereas `sub_share = whack_a_mole / target_conversion` is conditioned on conversions, whose denominator
was **3, 4 and 3** on 15 draws in EXP-014 — a rule-of-three interval of width ≈0.6 that cannot separate any
two hypotheses. Gating on a quantity with a denominator of 3 would be a veto wearing a threshold's clothes
(`HYP-020` §4 Law 1), so `sub_share` is **reported with its denominator and interval** and never gates.

**5.5 Reported, per arm, per cell, with Wilson 95 % and exact CP intervals (`evaluations/stats.py`):** the
METHOD-003 ladder (`target_conversion`, `clean_conversion` — **derived against the draw's own cold vector**,
§3 C-1 — `whack_a_mole`, `pareto_improvement`, `constraint_integration`, `net_regression`), the
`integration_union` endpoint **as a set** with its **cardinality distribution**, `p_union_multi`, the union
denominator with N/A rows named, the full five-property vector table, the mirror's own cold→arm transition
table, `solve` (checker exit 0), rounds, tool calls, `wall_clock_s` / `critical_path_s`, cost and tokens
(recorder included), `duplication` **per round** on every arm, and the `UNEMITTED` count with its own
tokens/latency/cost. The rung comparisons (`R3` vs `R4`, each vs `C1_field`) are **reported, not gating**.

**5.6 Reliability endpoints, first-class (`METHOD-003` §4).** `UNEMITTED` is **never censored**: every claim
that absorbs zero files is reported with its tokens, latency and cost even where the region is later reclaimed;
`unemitted_claims` and `unemitted_reclaims` stay separate recorded fields. **Per-call completion tokens are
recorded on every arm including the solo path**, and both role ceilings (4000 workers / 6000 recorder) are
explicit recorded harness parameters asserted constant across all draws and all cells.

## 6. The pre-registered gate

`experiments/EXP-015/benchmark_gate_015.py` — thresholds byte-identical to this section, cross-checked against
`design/power_bars_015.py`; the order of evaluation is part of the registration.
**Exit codes: 0 GRADUATE · 1 PARK · 2 CLOSE · 3 TAMPERED-or-ERROR · 4 INCONCLUSIVE · 5 INSTRUMENT.**

**6.1 Admission precondition (gating the experiment itself) — carried from EXP-014 §6.1, PER CELL.** Each
cell is admitted iff **≥ 3 of its 5 probe draws' cold solo runs are PROPERTY-level FAILs** **and** the core
property `iii` appears in the failing set of **≥ 3 of those 5**. Unmet in **either** cell ⇒ **INCONCLUSIVE
(exit 4)**, which cannot return PASS; the finding is written as a diagnostic. `meta.cold_baseline`,
`meta.admitted_instances` and `meta.parked_instances` are derived from the probe records, never asserted; a
mismatch is a schema error (exit 3).

**6.2 Three gating stages, in order.** **INSTRUMENT (E1, §5.1, per cell)** → **DELIVERY (E2, §5.2, per cell)**
→ **SUBSTITUTION (E3-1, §5.3; then E3-2, §5.4)**. Stage 1 is evaluated at the end of the calibration phase,
**before `C1_field` or `R3` is run in either cell**. If E1 fails in either cell, the study stops: **exit 5,
INSTRUMENT**, the instrument finding is written, and **no colony arm is run** — a legitimate pre-registered
outcome (`HYP-020` §7.5), not a failed experiment.

**6.3 Content bars.** E3-1 `r_reg(C1_field, X) ≥ 3/15`. E3-2 the ADOPT/REFUTE/PARK table of §5.4. Both
**must** carry a passing and a failing fixture (§6.9).

**6.4 The three design laws, implemented as clauses (each with a PASSING and a FAILING fixture, both run in
the battery before the first paid call — `HYP-020` §4).** Carried from EXP-014 §6.4 verbatim in machinery:

- **H-4c′ (duplication) — Law 1.** `duplication` computed with **one definition** on every arm
  (`len(files) − len(set(files))` over a round's own worker files), as a **per-round geometry bound**
  (`duplication_round ≤ 2` for every colony arm and round); the solo branch's duplication is **measured** by
  the same formula, not hardcoded; the **cross-arm comparison is reported, never gating**. Fixtures: dup 1 and
  dup 2 **pass**; an out-of-geometry record (4 files, 1 unique) **fails**.
- **H-4e′ (replay consistency) — Law 2, option (b) reading-set consistency.** At the recording site each
  property is sampled **k = 3** times offline ($0.00); the record stores per property the **reading set**, the
  **modal reading** and the **disagreement rate**, and `recorded_vector` is the modal vector. Clause:
  `replayed_exit == recorded_exit` **and** the fresh replay's per-property reading is a **member of that
  property's recorded set**. Fixtures: a replay reading the majority while the modal sample is the minority
  **passes**; a reading **outside** the set **fails**.
- **H-4u (union disclosure) — Law 3.** The union is reported as a set with its cardinality distribution; empty
  union = **N/A, never a pass**; non-comparable baseline = **N/A, reported**; a **singleton union on every
  evaluable draw** is named in the gate's own output and the endpoint is labelled a single-property reading;
  `p_union_multi` is reported beside `p_union`. **Expected here:** on a decoupled cell the union is
  **non-singleton by construction** (core and mirror are both separately satisfiable), and the gate asserts
  that the registered decoupled corpus produces at least one union of cardinality ≥ 2 — a *fixture* fact, so
  this experiment cannot repeat EXP-014's singleton-union outcome unnoticed.

**6.5 The promotion branch is declared and provably reachable.** `promotion_branch = GRADUATE`. The manifest
must cite a **synthetic ideal corpus** that actually reaches it — the registered one is `X = 15/15`,
`Y = 15/15`, every blocking clause passing, all five states machine-generated from the generator's own
templates. `METHOD-004` §3 is satisfied by construction **and must be shown to be**, not assumed: this is the
$0 test whose absence let EXP-013 spend $0.450566 on an unreachable branch.

**6.6 Discipline clauses (H-4, blocking; a failure here parks, it does not promote).** (a) reasoning coverage
exactly 1.0 on every record; (b) colony `unsupported_completions` total 0; (c) **H-4c′**; (d) `failure_mode`
recorded on **every** cold run and every `UNEMITTED` claim recorded with tokens/latency/cost; (e) **H-4e′**;
(f) per-call completion tokens on every arm and both ceilings recorded and constant **across both cells**;
(g) the assembled handed strings differ between `R3` and `R4` **only** in the §3 coupling lines, and the
`Injected failure` sentinel is absent from all of them; (h) the recorder protocol was followed on every `R4`
draw, **checked against §3.2's dose text** (C-2), with calls, retries, failure classes and visibility recorded;
(i) diversity reported; (j) **the E3-2 direction holds in all three colony arms** (each arm's `r_reg(Y) ≥
r_reg(X) − 3/15`), else PARK. **Clause order is part of the registration: the H-4 block is printed BEFORE the
replay re-derivation**, so a refusal cannot hide another clause's reading — the loss EXP-013 suffered when its
exit-3 refusal cost the run its own H-4 lines.

**6.7 The cell-is-the-only-variable fixture.** Before the first paid call, the battery asserts that for every
matched pair the assembled `TASK.md`, `REGIONS.json`, seeded hill and prompt templates are byte-identical
except for the mirror region's declared behaviour — so a cell contrast cannot be an artefact of a template
drift.

**6.8 Verdict mapping.**

- **INSTRUMENT (exit 5)** — E1 unmet in **either** cell. The colony arms are not run. The document reports the
  instrument finding (delivered share, emitted ratios, failure-class census, per cell) and stops. **Not a
  verdict about colonies, cells or records.**
- **INCONCLUSIVE (exit 4)** — A-0 unmet in either cell, or a cell's union denominator < 5, or E2 unmet in
  either cell, or the sealed family fails to produce a non-singleton union on the decoupled corpus (§6.4 H-4u).
- **GRADUATE** — admitted in both cells **and** E1 **and** E2 **and** E3-1 **and** E3-2's ADOPT clause **and**
  every blocking H-4 clause: the lab adopts *"constraint substitution is a **colony-level** behaviour on
  mirrored-constraint tasks — the colony spends a mirror that nothing in the construction forced it to spend —
  and is not an artefact of `J-01`'s trap construction"* as **REPLICATED-LIVE** (two generated cells, N = 15
  draws per cell per arm, intervals reported). The claim adopted is **substitution as a mechanism**; it is
  explicitly **not** a claim that the colony is worse, not a solve rate, and not "collective intelligence"
  (`METHOD-003` §1).
- **CLOSE** — E3-1 unmet (non-replication on a fresh family), or E3-2's REFUTE clause fires (substitution is a
  task property). The mechanism claim is **dropped**, written plainly in `results.md` and the synthesis.
- **PARK** — otherwise: the contrast inside its margin or not significant; or a discipline clause fails,
  including H-4j's direction test.

**6.9 Fixture battery.** `design/make_fixtures_015.py` + `scripts/check_gate_015_fixtures.py` pin every
branch: §6.3's ADOPT/REFUTE/PARK boundary cases (the full row set printed in `design/power_bars_015.txt`), the
E1 per-cell 12/15-PASS / 11/15-FAIL pair **with the colony arms provably *not read* on a failed instrument**,
the compound fixture (cell X clears, cell Y misses → exit 5), the E2 power floor, §6.1's dual-admission cases
per cell, **a passing and a failing fixture for every blocking clause and for H-4j in both directions**, the
H-4u non-singleton fixture, the §6.7 cell-is-the-only-variable fixture, 19 schema errors, the null template, a
tampered seal → exit 3 with no verdict, and the **ideal synthetic corpus reaching GRADUATE**.

## 7. A-0 admission protocol (carried from EXP-014 §7, applied per cell)

1. **Probe** — each cell's first five draws' cold solo runs, on the fresh family. Cost, calls,
   `checker.output_tail`, `failure_mode` and the property vector recorded in `meta.a0_probes[]`.
2. **Admit** a cell iff ≥ 3 of its 5 are PROPERTY-level FAILs **and** `iii` is in ≥ 3 of them.
3. **If a probe PASSes** — do not admit, do not spend; strengthen the **checker's necessity** (never the
   prompt's temptation), re-verify the checker offline in the three states of §2, then re-probe with fresh runs.
4. **Fairness constraint** — a strengthening may only add a property the instance's own symptom report already
   implies, or narrow the accepted fix set. An unknowable-from-the-material failure is a broken task, discarded,
   not admitted.
5. **Cap** — at most **3 strengthening rounds** per cell; on the 4th failed probe the family is **parked** and
   the experiment parks with the negative finding as its result.

The hot phases may not start until the admission verdict is rendered per cell; the colony phases may not start
until E1 clears **in both cells**.

## 8. Power, and the honest limits of 15 per cell

**N = 15 draws per cell per arm is the scored primary** (30 draws, 15 matched pairs) — the `HYP-015` §3 floor
applied per cell, because the contrast is between cells.

- **The instrument stage is the weakest-powered part of the design, and it is deliberately so.** Per cell a
  true 0.80 delivered rate clears 12/15 **64.8 %** of the time; both cells **42.0 %**. At 0.85 both clear
  **67.7 %**; at EXP-014's measured 0.9333, **97.0 %**. The bar reliably rejects EXP-013's 0.375 (0.0010 per
  cell) and can fail a good-enough instrument. That trade is accepted and disclosed: an under-delivered cell
  contrast is worse than a re-run instrument test, and a failed E1 costs the two calibration phases only.
- **Against the cell contrast**, `r_reg` is a proportion over all 15 draws, so it is far better powered than a
  conversion-conditioned rate. A `0/15` reading admits a true rate up to **0.20** (rule of three) — which is
  exactly `REG_FLOOR`, the reason the floor is 3/15 and not lower. The registered contrast separates cleanly at
  the extremes (`X = 11/15, Y = 0/15` → p < 0.0001) and is honest about the middle: `X = 11/15, Y = 3…7` is a
  **PARK**, and `X = 3/15` vs `Y = 0/15` is a **PARK** because a 3/15 control is not separable from zero. The
  paired design (same seed per pair) is what makes a Y-only collapse detectable at this N; it is reported as a
  paired contrast, not as 30 independent draws.
- **The reported union endpoint is not powered to be gating here** and is not treated as if it were: on
  EXP-014 the union was non-empty on 9 of 15 draws, so a per-cell denominator near 9 with a 0.30 floor is a
  reading with an interval, not a test. It is reported as a set with its cardinality, which is what C-5 asks
  for, and a GRADUATE verdict does not depend on it.
- **Pre-authorized second cohort:** **15 further draws per cell** (30 more), run only after the primary verdict
  is rendered, **only while realised primary spend plus its estimate stays inside the $2.80 stop-line**,
  reported as a **separate labelled cohort** scored by the same gate code with the same thresholds — never
  merged into the primary and never used to re-render the primary verdict. At 30 per cell the floor scales to
  6/30, `0/30` admits a true rate up to 0.10, and an `X = 22/30` vs `Y = 0/30` contrast carries one-sided
  p = 4.1e-10.

## 9. Budget

Pre-registered stop-line for EXP-015: **$2.80**. This is the lab's first **doubled** corpus (two cells, 30
draws, 120 runs plus 30 recorder calls), and the line is set at twice EXP-014's so that a transport casualty or
a recorder retry never forces a mid-flight budget decision — which is the one thing `LAB_RULES` §9 reserves for
sign-off. Set by the operator in the successor's own brief, as `HYP-020` §11 provides, before it binds anything.

Estimated spend on EXP-014's measured per-draw profile ($0.0441 for 1 cold + 3 hot, $0.00177 recorder):
**≈ $1.376** for the registered family — **≈ 49 %** of the line, the same proportion EXP-014 actually spent of
its own. The instrument stage is deliberately first because it is cheap: E1's price is the calibration phase,
and a failed E1 spends **nothing** on colony arms. Wall-clock is the binding resource: the estimated primary
phase is **≈30–33 h** of serialised runtime (EXP-014's 15.39 h critical path over 60 runs, doubled for 120),
run in the background across ticks with
resumable counters. **No over-budget path is pre-approved**; exceeding the stop-line needs sign-off. No
provider, model slug, proxy, Python version or timeout is changed.

## 10. Sequencing (one phase per tick; no live call before the substrate is committed and the kernel reads PROVEN)

1. **This tick — DONE:** this design doc + `design/power_bars_015.py` + its recorded output. Zero live calls,
   **$0.00**. (The hypothesis it registers, `HYP-022`, was authored the previous tick.)
2. **Substrate:** `design/make_family_015.py` authors the 30 instances (§2); `scripts/verify_exp015_family.py`
   proves the checker's necessity **offline in three states on both cells**, including the decoupled cell's
   breakable mirror; then `scripts/freeze_exp015.py` (own seal + copy manifest + tamper test + copy-guard test)
   with the EXP-011, EXP-012, EXP-013 and EXP-014 seals re-verified INTACT before and after. No live call.
3. **Gate + fixtures:** `benchmark_gate_015.py` + `results.template_015.json` + `design/make_fixtures_015.py` +
   `scripts/check_gate_015_fixtures.py`, covering §6.9 in full.
4. **Runner:** `scripts/run_exp015.py` from the frozen plumbing + `--dry` + `--dispatch-check` + `--react-check`
   + `--record-check` + a **zero-cost dry verification** of the whole record path; `scripts/diag_exp015.py`
   self-tested on the frozen EXP-013/EXP-014 trajectories (its replay must reproduce the recorded exits on
   **all 60** of each).
5. **Kernel:** `experiments/EXP-015/conformance.json` over METHOD-004's **15-state catalogue, named state by
   state**, with the promotion branch **provably reachable** (§6.5); `scripts/kernel_conformance.py --exp
   EXP-015` must read **PROVEN** before any paid call. A state with no evidence is a finding, not a formality.
6. **Phase A** — cold solo, draws 1–15 per cell (30 draws) → A-0 admission verdict per cell from draws 1–5
   (§7). The cold sources double as the recorder's input and the rung-3 content source; no extra spend.
7. **Phase R (INSTRUMENT)** — the recorder over all 30 cold sources → **E1 per cell**. **If E1 fails in either
   cell: exit 5, write the instrument finding, stop. Phase B does not run.**
8. **Phase B** — per cell: **B1** draws 1–15 runs 1–2 (`C1_field`, `R3`) — the controls; then **B2** draws 1–15
   run 3 (`R4`) — the treatment. B2 may not delay B1's scoring.
9. **On B2 completion, in this order:** the read-only **N=3 disagreement/flake census** over the completed
   records → the registered repairs, if any → reconcile and audit the store → `--score` → the **frozen gate,
   ONCE** → `results.md` (the METHOD-003 label ladder with denominators, `r_reg` per cell per arm with
   intervals, `sub_share` with its own denominator, the union's cardinality distribution and the singleton
   disclosure, the E1/E2 interval tables, the emission and failure-class censuses) → **`SYN-015`**. The gate
   verdict remains authoritative; the auditor is its required companion.
10. **Then, only if warranted by the verdict and affordable inside the stop-line:** the second cohort.

## 11. What this does not test (stated before the money is spent)

1. **Cross-attempt transfer.** One generated family, no attempt-to-attempt transfer question. Deferred to its
   own pre-registration.
2. **Field ≠ artifacts (`C0`).** `C1_field` carries artifacts + trails + plumbing together and cannot separate
   them.
3. **Calibration to a 0.40–0.70 sovereign band and colony-vs-sovereign efficiency.** The frozen predictor's
   prospective test stays opportunistic and disclosed.
4. **Worker-count scaling (`HYP-018`)** and **the worker-cap sweep (`HYP-021`).** Both stay fenced behind this
   task family: this experiment holds 3 workers and the 4 000-token worker ceiling, and varies nothing about
   population or budget.
5. **Parallelism.** The runner still serialises worker calls: `wall_clock_s` is critical-path, never a
   parallelism result.
6. **The repair budget and the reclaim round.** Held at EXP-013/EXP-014's values.
7. **Anything about tasks the sovereign solves outright**, and anything about **open-world** task
   generalisation: the family is generated and homogeneous by construction (§2 limitation b).
8. **The rung-3-vs-rung-4 content question as a claim.** The arms are carried and reported; the *gating*
   question is the cell.

## 12. Declared decisions and deviations (before results, not after)

- **Substrate: a freshly generated family in two cells**, per `HYP-022` §5.1/§5.2, chosen over a fourth read of
  any `J-01` attempt (which cannot separate task from colony) and over an unstructured new family (which would
  raise `HYP-018`'s territory). Limitations declared in §2.
- **The primary readout is `r_reg`, unconditioned on conversions**; `sub_share` (the conversion-conditioned
  rate) is reported with its denominator and **never gates**. The reason is arithmetic: EXP-014's `sub_share`
  denominators were 3, 4 and 3. `HYP-022` C-5 is satisfied — the ladder and the mirror trajectory are both
  reported — but the *gating* quantity is the one with the power.
- **The union endpoint is reported, not gating**, and reported as a set with its cardinality, per C-5 and
  `HYP-020` Law 3.
- **E1 is a per-cell screen and compounds** (§5.1); the registered consequence — a miss in either cell stops
  the study at exit 5 — is disclosed as a design cost, not discovered later.
- **The stop-line is doubled to $2.80** (§9), set by the operator in this brief, with the estimate at ≈49 % of
  it and no over-budget path pre-approved.
- **C-1 and C-2 are implemented as clauses of this new gate**, pre-results: the clean-conversion clause derives
  against the draw's own cold **vector** and is fixture-proven in both directions; the dose definition and its
  checker are **one text**. EXP-014's sealed gate is not touched and its two findings remain disclosed and
  unrepaired.
- **Four arms in both cells**, byte-identical to EXP-014's geometry, so that the cell is the only new variable
  and the `J-01` → family comparison is clean. The rung question is re-asked where a coupling statement could
  first plausibly *help* — the decoupled cell — and reported either way.
- **The paired-twin design** (same seed, one construct different) is registered as the power source for the
  cell contrast and as a declared non-independence (limitation c).
- **Verdict grade capped at REPLICATED-LIVE on the primary cohort**; a rate claim beyond that survives only the
  second cohort.
- **Scope decision (operator, `LAB_RULES` §9).** `SYN-014` §6 named the successor question and `HYP-022` §4
  named what stays fenced. This experiment pre-registers **the substitution re-ask across two cells on a fresh
  generated family**, with `HYP-018`, `HYP-021`, `C0`, cross-attempt transfer, calibration and the reclaim round
  explicitly deferred (§11) rather than silently folded in.

*— Hermes Echo, 2026-09-16*
