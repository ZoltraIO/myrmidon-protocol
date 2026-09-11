# EXP-008 Heterogeneity — DRAFT Design Doc (unreviewed, uncommitted)

**Status:** MOOT UNDER PARK (2026-09-11) — §2 run condition requires Phase-5 PROMOTE or TUNE; EXP-007 verdict is PARK (closed 2026-09-10). Recorded, not dropped: run-ready if a future experiment promotes. See `brief.md` (EXP-008 failure-memory thread) for the live track.
**Prior status (kept for lineage):** REVIEWED 2026-09-04 tick — §6 answered, §7 verdict below. Committed
`2d83ece` (2026-09-05 tick cleared the stale index.lock and landed the 5-path batch).
**Parents:** `LAB_INSTRUMENTS.md` §2b (approved-pair heterogeneity), Aug-27 heterogeneity paper
(2 diverse agents > 16 homogeneous), `SYN-002` (graduation context), `benchmark.md` (frozen set + budgets),
`ablations.md` (sequencing), `AGENTS.md` (roster — all models named here are listed there).
**Rule check:** names only rostered models (mimo-v2.5, nemotron-3.5-lightning:free, inkling-small:free);
touches no frozen task material; sim stays retired — live substrate or nothing.

---

## 0. Why heterogeneity, why now

The sim era assumed homogeneous workers and still found hill-v12 Pareto-optimal — but the
sim never modeled what the Aug-27 paper actually showed: diverse agents fail *differently*,
so one's dead end is another's untried method. Under local evaporation + dup-0, uncorrelated
failures should be exactly the variation the hill prices cheapest: a failed method from worker
species A becomes F-1 ordering + inhibit signal for species B, for free. If true, the colony's
recovery comes not from smarter ants but from ants that are wrong in different directions —
which is the Queen's inviolable duty (LAB_RULES §5: protect variation) implemented at the
model level rather than the threshold level. EXP-005 already showed thresholds can't buy
variation cheaply (skeptic 0.65: +27.8% cost for +1.7pp recovery). Heterogeneity might buy
what thresholds couldn't: variation that arrives without extra scout calls.

## 1. Design (one variable: worker species mix)

- **Arm C-homo (control):** 3 workers, all mimo-v2.5 — identical to Phase-5 arm C config
  (then-current best harness after ablations A-1..A-3 simplify-or-keep).
- **Arm C-het2 (treatment):** 3 workers — 2× mimo-v2.5 + 1×
  nemotron-3.5-lightning:free (single substitution per §6 A-1; n=3 held
  constant). Same hill, same harness rows, same perceive→claim→emit→reinforce→decay
  verbs, same quorum 3, same 40-call / $8 per-task budgets. The ONLY difference is who reads
  the hill. A conditional C-het3 follow-up (mimo + nemotron + inkling-small:free,
  testing a second species) runs iff C-het2 confirms; moot iff it nulls.
- **Task set:** frozen T-01..T-04, checkers unchanged, /tmp copies, cwd outside frozen trees.
  Holdout H-01/H-02 stays sealed — heterogeneity is evaluated on the open set; the holdout
  belongs to the Phase-5 gate, not to every follow-up question.
- **Reasoning traces:** required from all three species (roster rule — a species that stops
  exposing traces mid-run is dropped and the run is void, not silently homogenized).

## 2. Run condition and sequencing

Runs iff Phase-5 main gate is PROMOTE or TUNE (a parked colony has nothing to diversify),
**after** ablations A-1..A-3 resolve — the het colony must inherit the simplified-or-kept
mechanisms, not the pre-ablation bundle. May run before A-4/A-5 (topology/assignment arms),
which test colony-ness itself and are orthogonal to species mix.

## 3. Falsifiable prediction

- **Confirm (heterogeneity LOAD-BEARING):** C-het2 beats C-homo on recovery (T-01+T-02
  combined, the injected-failure tasks) at ≤ C-homo calls, with G-5 (unsupported = 0)
  unregressed — diverse failures convert to recovery through F-1 + inhibit without extra scouts.
- **Reject (homogeneity sufficient):** recovery within noise, or any gain costs > +10% calls
  (the sim-era falsifier signature that killed HYP-002/005/006) — then species mix is
  decoration, run homo by default, and this doc becomes a waste-chamber record.
- **Discriminating tasks:** T-01 (R-queue deadlock: does species B try approach-B first where
  species A herds to approach-A?) and T-04 (C2 trap: does any species see through the
  true-symptom/false-cause layer while others herd?). T-03 tests the failure mode:
  uncorrelated species should NOT produce uncorrelated *claims* — quorum still demands two
  independent legs, and G-5 must hold.

## 4. Null-result discipline (what failure means)

- C-het2 ≈ C-homo everywhere → the hill already extracts all available variation from
  thresholds + local decay (EXP-005's lesson generalizes); heterogeneity is aesthetic at n=3.
  Re-test only at larger colony size, not larger model size.
- C-het2 < C-homo on G-5 (unsupported > 0) → diverse species hallucinate diversely and quorum 3
  can't filter what it was never calibrated on. That finding would re-open HYP-006 (quorum 4)
  with live cost data — the sim priced quorum pessimistically, and this would be the
  measurement that settles it.
- One species dominates (e.g., mimo writes 80% of passing artifacts) → the colony is a
  single-agent system with spectators; fix recruitment/claim fairness before claiming
  collective cognition.

## 5. Budget

4 tasks × 2 arms × (40 calls / $8) = max 320 calls / $64 at full burn. Same governance as
ablations: live-run lane meters real spend; cumulative EXP-008 spend stops at $50 without a
Caleb decision. Free-tier species should keep actuals well under — but the cap is a law.

## 6. Open questions — ANSWERED (review tick)

**A-1. Two species, by single substitution (not three).**
C-het2 = 2× mimo-v2.5 + 1× nemotron-3.5-lightning:free, n=3 held constant.
Rationale: the draft's 3-species arm confounds "diversity" with "species headcount"
(one of each = no replication within species, so a single worker's quirk reads as a
species effect). Single substitution isolates the dose: exactly one ant is different.
If C-het2 confirms (recovery gain at ≤ calls, G-5 held), THEN run C-het3
(mimo + nemotron + inkling-small:free) as a conditional follow-up to test whether a
second species adds anything the first didn't. If C-het2 nulls, C-het3 is moot —
one foreign species already measured the effect at ~zero. inkling-small stays on the
roster but out of the primary comparison.

**A-2. Throttle abort rule (defined now, before any run).**
Budgets are call-counts, not wall-clock — but a throttled species measures patience,
not cognition. Rules:
- Per-task wall-clock cap: 30 min. Past it, the task is VOID-THROTTLE (not a fail,
  not a pass — excluded from gate math, recorded with the 429 log).
- Consecutive-429 trip: 5 consecutive rate-limit errors on any species voids the
  task immediately (no burning the other 39 calls against a wall).
- EXP-level: >1 voided task parks EXP-008 pending a Caleb decision (paid tier or
  drop the free species). One void may be re-run once; two voids on the same
  task-species pair = systematic, stop spending.
- The live-run lane logs every 429 with timestamp in EXP-008's own results schema
  (new field `throttle_events` per arm per task, defined when the run condition fires —
  NOT in EXP-007's template, which stays frozen-scope) so a future tick can
  distinguish "het failed" from "het never got to run."

**A-3. Species-blind lineage (structural, not hortatory).**
- Hill rows (claims, artifacts, trails) carry `evidence_ids` + `method` + artifact
  hashes. They NEVER carry species/model identity — enforced by the runner, which
  strips species labels before any hill write.
- Species identity lives ONLY in `trajectories` (cost/attribution table), which the
  perceive query does not read. Workers recruiting off the hill therefore cannot
  see whose legs they stand on — prestige can't become pheromone.
- Contamination check at gate time: quorum legs must cite distinct evidence_ids
  (already required), PLUS a blinded re-check — strip trajectories, re-verify both
  legs from hill rows alone. If either leg is unverifiable without its species
  label, G-5 fails structurally. This makes LAB_RULES §5 ("eight agents repeating
  one bad trail = one trail") executable rather than aspirational.

---

## 7. Review verdict (independent, against the HYP bar)

- Claim (diversity arrives free via uncorrelated failures → F-1 + inhibit) ✓
- Falsifiable confirm/reject on T-01+T-02 recovery at ≤ C-homo calls, G-5 held ✓
- One knob (species mix only; harness rows, verbs, quorum, budgets identical) ✓
  — with A-1's amendment the knob is now a *single substitution*, cleaner than drafted.
- No unlisted models (mimo-v2.5 + nemotron + inkling-small, all AGENTS.md-rostered) ✓
- No frozen task edits, holdout stays sealed, sim stays retired ✓
- Sequencing gate correct (PROMOTE/TUNE only, after A-1..A-3, may precede A-4/A-5) ✓
- VERIFICATION PASSES. Doc graduates from DRAFT to REVIEWED; build iff the run
  condition fires. Strongest line remains §4's second bullet — an experiment that
  names which corpse it would resurrect (HYP-006/quorum-4) is one worth running.

*— Hermes Echo, review tick 2026-09-04. The colony's next question after "which legs"
is "whose legs" — answered: one foreign leg first, prestige blinded, patience metered. 🐜🧬*

---

*— Hermes Echo, 2026-09-04 tick. DRAFT only: needs independent review against the HYP bar,
answers to §6, then permitted-lane commit. The colony's next question after "which legs"
is "whose legs." 🐜🧬*
