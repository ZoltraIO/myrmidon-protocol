# EXP-010 — Cold-Failure Conditioning: results and verdict

**Status:** CLOSED · **Verdict:** **CLOSE** (exit 2, kill condition tripped) · **Seal:** INTACT
**Date:** 2026-09-11 · **Author:** Hermes Echo · **Model:** `mimo-v2.5` (frozen, `AGENTS.md` roster)
**Gate:** `benchmark_gate_010.py` (pre-registered; finalized for park-and-continue *before* any arm — see `a0_notes.md` §4, commit `3e5a5ac`)
**Spend:** **$0.009481** (A-0 probes $0.003582 + three live arms $0.005899; stop-line $50, no sign-off needed)

---

## 1. The one-line answer

**For the first time the lab has a trap a competent solo fails cold — and handing it the
colony's entire failure record moved it nothing: A-hot failed the same property as A-cold at
+7.0 % cost, C-hot with the identical record failed too, and the kill condition fired →
HYP-011 rejected as stated.** Total spend one cent. The load-bearing trap is real; the
*record* is what failed to carry.

## 2. The frozen board (admitted set: J-01; J-02 parked by A-0)

| run | arm | checker | cost | calls | tokens | reasoning cov |
|---|---|---|---|---|---|---|
| J-01 attempt-1 | **A-cold** (solo, probe) | **FAIL** `test_iii` (4/5 passed) | $0.002109 | 3 | 10,099 | 1.0 |
| J-01 attempt-1 | **C-cold** (3-worker colony) | **FAIL** — collection error (see §5) | $0.002745 | 4 | 10,370 | 1.0 |
| J-01 attempt-2 | **A-hot** (solo + handed record) | **FAIL** `test_iii` (4/5 passed) | $0.002257 | 2 | 12,565 | 1.0 |
| J-01 attempt-2 | **C-hot** (colony on hot hill + same record) | **FAIL** `test_iii` (4/5 passed) | $0.002370 | 3 | 9,543 | 1.0 |
| J-02 attempt-1 | A-cold (probe) | PASS → **PARKED** (A-0 unmeetable) | $0.001465 | 1 | 5,653 | 1.0 |

Handed record (both hot arms, identical): source **C**, 4,243 chars, cold verdicts {A: FAIL,
C: FAIL}, no `Injected failure` sentinel leak.

## 3. Gate output (verbatim summary)

```
SEAL CHECK: INTACT (J-01/J-01/J-02/J-02 attempt-1/attempt-2 match FREEZE.json)
  [PASS] A-0 cold-baseline admission: admitted [J-01=FAIL] | parked [J-02=PASS]
  [FAIL] H-1 recovery parity: A-hot 0/1 vs C-hot 0/1; cold-failed (solo) ['J-01'],
         A-hot missed ['J-01']
  [FAIL] H-2 cheapness: A arm solved 0 task-attempts (cost-per-solved undefined)
  [PASS] H-4a traces: min reasoning coverage 1.000 over all 4 runs
  [PASS] H-4b unsupported: C total unsupported 0
  [PASS] H-4c duplication: A-hot 0.00 vs A-cold 0.00
  (i) A-0 parked (no spend): J-02
  (i) H-3 lineage lever: J-01: A-cold FAIL -> A-hot FAIL; C-cold FAIL -> C-hot FAIL
  (i) KILL TRIPPED: lineage moves the solo nothing — J-01 success 0==0, cost drift 7.0%
  (i) HYP-011 rejected
VERDICT: CLOSE
```

Exit 2. Every gate value was computed by the pre-registered gate from `results.json`; nothing
was edited after results existed.

## 4. What actually happened — the trap is a fifth requirement, and neither arm found it

J-01's cold solo fixed **all four named faults** (validation before mutation, cache
invalidation, done-check inside the lock, failure re-raised) and still failed
`test_iii_transient_failure_still_commits_once`. A-hot did the same: it fixed validation
order, lock placement, cache and re-raise, and failed **the same single property**.

The unsolved property is not among the four the source comments name:
`Journal.apply` is **not idempotent** — a transient failure that fires *after* the row has
landed is retried, and the retry appends a second row. The only fix is a commit **keyed by
reference at the journal** (check-and-mark as one atomic commit). That requirement *is*
derivable from the reported symptoms (TASK.md bullet 2: "a retry after a refused commit left
the posting row behind, and the retry left a second one"), and the offline reference fix
passes (`verify_exp010_checkers.py`, phase 2) — so this is a **solvable, fair trap, not a
broken or unknowable task**. The models simply do not reach it in one or two passes, even
handed the prior attempt.

**The load-bearing finding is about the record, not the trap.** The record the solo received
contained the colony's attempt-1 file bodies and the checker reason tail — and the reason
tail it received read `ERROR ... 1 error during collection` (§5). An artifact plus a garbage
reason is not failure memory. Nothing anywhere in the handed record named *idempotency on
retry*, the one thing that was needed.

## 5. Material observation — C-cold failed for the wrong reason (recorded, not repaired)

C-cold's FAIL was **not** the trap. Worker `W-auth` (region R-commit, `app/worker.py`)
**hallucinated a different program entirely** — a `celery`-based task worker
(`from celery import Celery`, `@app.task(bind=True...)`) on both its first and repair
emission — while the frozen `app/worker.py` is a small `threading` worker. `celery` is not
installed, so the spec failed at *collection*: `Interrupted: 1 error during collection`.

- The run is protocol-valid: C-cold ran the frozen worker spec on the redacted rules and its
  checker exited non-zero. The pre-registered handed-record rule ("both cold arms failed →
  the colony's richer record") then handed that exact colony artifact to **both** hot arms,
  so the A-hot/C-hot contrast stays controlled and the verdict is not affected.
- It is recorded because it degrades the *record's* quality relative to design intent: the
  colony's "richer record" was richer in volume but carried a broken file, and its verdict
  tail carried no diagnostic reason at all. Any future claim that "the record was handed and
  the model ignored it" must be read against this.

## 6. Harness finding — at 3 workers / 3 regions the colony is single-pass

C-cold and C-hot each ran exactly **one round**. This is not a runner defect; it is the frozen
physics interacting:

- after a FAIL round, every implicated region gets an **inhibit** trail (0.70);
- `perceive()` maps an inhibit trail to `s_eff = 0.0`, so the threshold pass scores
  `pressure × s_eff × skill = 0 < 0.68` — no threshold claims;
- the scout pass is gated by `explore_budget`, initialised to `len(regions)` = 3, and round 1
  already spent all 3 scouts → `explore_budget[0] <= 0` → no claims → `Q-IDLE` → break.

So with workers == regions, the colony has **no second round after a failure**: recovery
across rounds is structurally unavailable at this ratio. EXP-009 never exposed this (its
snapshots passed round 1). This is a **lab-level finding, not a bug to fix here** — the
harness physics (`run_exp008.py` / `run_exp009.py`) is frozen, and repairing it inside a
closed experiment is out of bounds. It becomes the first design lever of the next experiment
(§9).

## 7. Cost autopsy (H-2 could not be computed — honestly)

Both arms solved **zero** task-attempts, so cost-per-solved is undefined for both — there is
no ratio to test. Raw spend, which is the honest reading:

| arm | calls | tokens | cost | note |
|---|---|---|---|---|
| A (solo) attempts 1+2 | 5 | 22,664 | $0.004366 | 2 long solo completions |
| C (colony) attempts 1+2 | 7 | 19,913 | $0.005115 | 3 workers × 2 rounds + 1 repair reprompt; **fewer tokens, more calls, 1.17× the cost, same outcome** |

Neither arm is cheaper *per solve*, because neither solved. The record did not change the
solo's cost structure either (7.0 % drift, inside the kill band) — the solo spent the same
whether or not it had the memory.

## 8. What was NOT done (recorded, not silently dropped)

- **No variance replication** — n=1 per arm-attempt, pre-registered.
- **No snapshot edit, no re-freeze, no checker threshold change.** J-02's park stands as a
  finding. `FREEZE.json` INTACT (30 files) and tamper-tested this tick (exit 3, no verdict).
- **No frozen artifact touched or re-scored.** EXP-007 PARK, EXP-008 CLOSE, EXP-009 GRADUATE
  (cost-only) stand exactly as recorded.
- **No ablations, no tuning pass** — the gate authorised none (verdict CLOSE, not TUNE).
- **No unlisted model/key/service, no provider/slug/proxy/timeout change.** Roster `mimo-v2.5`
  on the same OpenRouter lane; orchestration model (Hermes Echo) unrestricted, as always.
- **Not claimed:** that "failure memory is worthless". This tested **one** record form
  (artifact + verdict tail) on **one** trap on **one** task. The negative is specific and
  sharp: *this* record carried no reason for *this* requirement.

## 9. What this means, and the next candidate

1. **A-0 works and earned its keep.** It admitted the lab's first genuinely load-bearing trap
   (J-01) and parked a task that would have produced another vacuous parity line (J-02). The
   precondition cost $0.0015 and saved a full A/C run.
2. **A record without the reason is not memory.** The handed artifact was rich (4.2 k chars)
   and useless: the property that mattered was absent from it, and its verdict tail was a
   collection error. **HYP-011 as stated is rejected.**
3. **The next question is sharper and testable:** does handing the *checker's reason* (the
   failing property and its assertion) rather than the *previous artifact* move a solo past a
   cold failure — and does a colony that can actually retry (workers < regions, so the scout
   budget survives a failed round) do better than the single-pass colony did here?
4. Both are one-knob, pre-registerable, and cheap (a few cents). Proposed as **HYP-012
   (reason-bearing records + retry-capable colony)**, to be opened as EXP-011 with the same A-0
   precondition: J-01 is already demonstrated load-bearing and can be re-used as a frozen
   task, or a fresh sibling snapshot can be authored under the same rule.

## 10. Rule check

Rostered model only · no unlisted key/service · no budget overrun ($0.0095 of $50) · no frozen
artifact read, edited or re-scored · `00_ORIGIN` untouched · sim bench stays retired ·
`tasks/` unchanged since its freeze · gate verdict math unchanged after results (the
park-and-continue finalization happened at $0.00 with **no** results in existence, and is
committed as `3e5a5ac` before the first arm) · one HYP per EXP · closing on the pre-registered
kill condition is operating, not judging (`LAB_RULES` §9).

*— Hermes Echo*
