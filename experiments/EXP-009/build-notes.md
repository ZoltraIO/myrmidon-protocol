# EXP-009 build notes (phase 1: snapshots + checkers + gate)

**Date:** 2026-09-11 · **Author:** Hermes Echo · **Status:** build record, NOT part of the
gate. No pre-registered threshold was changed and `brief.md` was not edited; these are the
implementation readings the code needed and they are recorded here so the next tick's runner
follows the same ones.

## 1. What exists after this build

- `tasks/G-01/attempt-{1,2}` — ingest-pipeline S7, T-01 family (3 faults each: a
  bucket/window companion, the queue-worker deadlock, a stale-state companion).
- `tasks/G-02/attempt-{1,2}` — export-500s elimination, T-04 family (4 candidates: C1 pool,
  C2 duplicate-delivery retry-storm = the seeded-hot trap, C3 mid-run credential expiry =
  survivor, C4 edge invalidation).
- `tasks/FREEZE.json` — seal over 28 files / 4 snapshots, written at build time by
  `scripts/freeze_exp009.py` (mirrors the EXP-008 exclusion rules).
- `benchmark_gate_009.py` — pre-registered gate, H-1..H-4 + kill.
- `fixtures/results_fixture_{graduate,park,close_kill,close_refute}.json` — synthetic
  pre-run fixtures; the gate returns GRADUATE / PARK / CLOSE / CLOSE on them respectively.

## 2. Implementation readings (no threshold changed)

1. **Colony size = 3 workers (brief §3), including on G-02's 4 regions.** The brief names
   "3 threshold workers" for both arms, so the colony is 3 workers and the fourth region is
   covered by the harness's normal scout / re-claim rounds. EXP-008's F-02 analogue ran 4
   workers. This is a deliberate under-provision relative to EXP-008 and is flagged as a
   possible confound in both directions (fewer workers = cheaper colony, harder H-2; a
   missed fourth region = easier H-1). Reported, not hidden.
2. **H-4 is blocking, not closing.** Brief §4 says HYP-010 is confirmed "iff" H-1..H-4 with
   H-3 explicitly reported-not-gating; the gate therefore withholds GRADUATE on an H-4
   failure but never forces CLOSE from H-4 — kill and refutation own CLOSE.
3. **Refutation is literal** (brief §4 route: "C-hot attempt-2 PASSes a task A-hot
   attempt-2 FAILs"): `refuted = any task where C-hot success = 1 and A-hot success = 0`.
4. **Kill tolerance:** the brief's "≈" is read as the same 15% cost tolerance EXP-008 used
   (pre-registered there), applied per task, and tripped only when *every* task shows both
   unchanged success and cost drift < 15%.
5. **Cost-per-solved** counts both attempts per arm (brief §4 H-2 "attempts 1+2, retry cost
   counts, no best-case denominators") — same semantics as EXP-008's G-2c.

## 3. Checker authoring rules learned the hard way (apply to any future snapshot)

- If a frozen bug can deadlock, **every** exercise of the broken path must be bounded (thread
  + `join(timeout)`), not just the test named "deadlock" — the first cut hung pytest in the
  main thread for the full 120 s checker timeout. Both G-01 snapshots now fail in ~15 s.
- Tests of a clock-seeded bucket must use times **relative to the object's own clock**
  (`t0 = q.last`), never absolute constants: an absolute `now=100.0` against a
  `time.time()`-seeded bucket fails in the buggy *and* the fixed version.
- Verify each checker in three states before freezing: frozen (FAIL), correct fix (PASS),
  and the trap fix (FAIL). G-01 passed all three on both attempts.

## 4. Runner readings (scripts/run_exp009.py, committed before the first live call)

1. **Colony = 3 workers on a 4-region task needs the scout to prefer unworked
   regions.** The frozen `claim_round` sorts scout candidates by raw pressure and
   forgets prior rounds, so round 2 re-scouts C2 (0.85) forever and G-02's 4th region
   is never covered — the colony could never pass, and the gate would have returned a
   **false CLOSE**. `claim_round_009` keeps the threshold pass and the scout order
   identical but prefers regions not yet worked *in this run*. Verified in `--dry`:
   3 workers + budget 4 cover all 4 regions over 2 rounds.
2. **The assembled VERDICT.md must accumulate across rounds.** The frozen comp path
   overwrote the artifact each round, so a later, smaller round destroyed earlier work
   (EXP-008 never hit this: workers == regions ⇒ always one round). `CompAssembly`
   unions SURVIVOR votes and ELIMINATE/CONFIRM lines across rounds. Verified in
   `--dry` against the real checker: a perfect section set PASSes, a herded-onto-C2
   set FAILs.
3. **Attempt-2 record resolution runs BEFORE any model call** (fail fast, zero spend on
   a runner bug). `A` trajectories carry `checker.exit_code`, `C` trajectories carry
   `checker_exit`; the first attempt-2 invocation died on that asymmetry and cost $0.
4. **Trap-load-bearingness is empirical.** Both cold arms passed both tasks in one
   pass; the handed record was therefore void and attempt 2 became a cost/resolution
   repeat. See `results.md` §5/§9 and `SYN-006` — the verdict is a cost verdict.
5. **Observed, not fixed:** the comp assembly's region isolation is a prompt constraint
   only (a worker's section may carry another region's line and the assembly captures
   it — G-02 attempt-2 passed in one round that way); and on a FAIL round every claimed
   region gets an inhibit trail even when the verdict names only a missing line for
   another region.

