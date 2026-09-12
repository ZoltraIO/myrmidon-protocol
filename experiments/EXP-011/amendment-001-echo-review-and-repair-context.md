# EXP-011 / AMEND-001 — Echo review + repair-context fix (declared before the first paid call)

> **Date:** 2026-09-12 · **Status:** declared with **zero live runs in existence** ($0.00 spent on EXP-011).
> **Authority:** `LAB_RULES.md` §9 — the operator decides the lab's next move. Nothing here changes a
> verdict's maths, a threshold after results, or a frozen artifact. Every change is listed, with why.
> **Reviewer note (Kail / Echo):** this file is the honest counterpart to the review; it states what
> EXP-011 can and cannot establish *before* the money is spent, not after.

## 1. Interpretation relabel — `R1` is the oracle rung, not Hill memory

Echo's addition 2 is correct and is adopted as a limitation stated up front: EXP-011's `R1` record is
a reason string **extracted from the hidden checker's own failure output** (`PROPERTY` = the failing
test node id, `ASSERTION` = the first `E ` line). That is evaluator feedback at rung 3 of the ladder
in `HYP-014`, close to an oracle.

**What a `R1` win establishes:** *ground-truth verifier feedback can converge a failed agent.*
**What it does not establish:** *the colony can autonomously infer and preserve the reason behind a
failure.* That second capability is `HYP-014` rungs 1–3 and `HYP-016`, and it needs its own arms.

The record's content is **not changed** — changing the treatment after the substrate was built and
dry-verified would break the pre-registration for the sake of a nicer headline. Only the claim it
licenses is corrected, in advance.

## 2. Cold baseline probed 5×, not once (declared evidence, unchanged criterion)

Inherited A-0 admits a task on **a single** recorded cold FAIL — selection on noise, and then
regression to the mean on the hot run can look like memory (Echo addition 3).

- EXP-011's **admission criterion is unchanged**: replicate 1 writes the canonical `attempt-1`
  trajectory that the pre-registered gate already reads.
- Replicates 2–5 are run and recorded in `experiments/EXP-011/probes/cold_probe_replicates.json`
  and published with the results whatever they show.
- Command: `python3 scripts/run_exp011.py probe5 J-01` — cost ≈ **$0.011** (5 × $0.0021 measured).
- From EXP-012, **≥3/5 cold FAILs is the pre-registered admission rule** (`HYP-015` §3).

If the (single) canonical replicate FAILs and the other four PASS, the A-0 rule still admits J-01
exactly as pre-registered — and the instability is printed in `results.md` as a limit on the verdict.

## 3. Repair-context fix (harness fairness repair, from `TRACE-001`)

`TRACE-001` established that the inherited repair path — imported verbatim from the frozen EXP-008
physics — sends `REPAIR_SYSTEM` plus the unparseable previous reply and **nothing else**: no task,
no region, no file body. The one worker in the 76-call corpus that hit that path fabricated an
entire programme (`from celery import Celery`), which broke collection and contaminated EXP-010's C
arm for a reason unrelated to its hypothesis.

**Change, in `scripts/run_exp011.py` only** (the frozen `run_exp008.py` physics is untouched, so
closed experiments keep meaning exactly what they meant):

- the repair call now inherits the **worker's own system prompt** (`w_system`), the **region's
  current file body** (`src`), the task rules, and a truncated previous reply labelled
  "unparseable — do not repeat it verbatim";
- every affected worker record carries `"repair_policy": "AMEND-001-context-carrying"`.

This is a **fairness repair, not a difficulty change**: it removes a way for a run to die for a
reason unrelated to the record form. It does not alter the trap, the checkers, the seal, or any
threshold. A reviewer can tell amended from unamended runs from the trajectory field alone.

## 4. Latency metering (HYP-015 / Echo addition 5)

Each arm's trajectory now records `wall_clock_s`. **Honest limitation, stated in advance:** the
runner still issues worker calls **sequentially**, so wall-clock ≈ critical-path latency and EXP-011
**cannot** be read as evidence about a colony's parallelism advantage. Making calls concurrent is
EXP-012+ work, gated on a fixture proving runner determinism is unaffected.

## 5. Scope demotions

- The `2 workers / 3 regions` arm is **exploratory**, not a causal test of retry capability: it
  changes worker count *and* retry capability together. The clean causal knob (replenishable scout
  budget / failure-triggered reactivation at fixed worker count) is `HYP-014` §4 and belongs to
  EXP-012.
- Every claim EXP-011 produces will be reported with its grade (`METHOD-001`) and its interval
  (`evaluations/stats.py`). At n=1 per arm, a passing arm is a **lead**, not a rate.

## 6. What this amendment does NOT touch

No threshold. No gate maths (`benchmark_gate_011.py` byte-identical). No frozen artifact — the seal
was re-verified **INTACT (18 files, 0 mismatches)** after these changes. No verdict already
rendered. No model, no lane, no budget. `$0.00 spent on EXP-011 at the time of writing.`

## 7. Verification performed before declaring this amendment

- `python3 -m py_compile` clean on the runner and both new instruments.
- `scripts/check_gate_011_fixtures.py` → **ALL FIXTURES MATCH** (11 fixtures, zero live calls).
- `scripts/freeze_exp011.py --verify` → **INTACT, 18 files, 0 mismatches**.
- `scripts/run_exp011.py --dry` → see journal for the recorded result.
- Ledger self-test: `scripts/hill_events.py --selftest` → chain, unknown-kind, tamper and
  deletion tests all pass.

*— Hermes Echo*


---

## ADDENDUM-001a (2026-09-12, after the concurrent tick) — the canonical probe has run; `probe5` now preserves it

While this amendment was being written, a **concurrent lab tick committed `24a7a67`** ("EXP-011 A-0:
verdict-evidence guard + paid-probe pre-flight; cold probe runs") and, in doing so:

1. **ran the canonical A-0 cold probe live through this amended runner** — `J-01` **ADMITTED**,
   $0.002493, checker FAIL on `test_iii_transient_failure_still_credits_once` with a real assertion
   tail (materially better evidence than EXP-010's collection-error tail);
2. committed the trajectory `experiments/EXP-011/trajectories/A-J-01-attempt-1-mimo-v2.5.json`
   (43,923 bytes) and **this amendment's runner changes** as part of the same commit;
3. produced the first three entries in the immutable ledger (`MISSION_SEEDED`, `CHECKER_VERDICT`,
   `EXPERIMENT_FAILED`) — the `METHOD-002` emitter fired on its first live run, chain verified
   (`ok: true, 3 events`).

**Consequence, and the change it forced:** `probe5` would have overwritten that committed canonical
artifact as its "replicate 1". It no longer can. `probe5` now reads the existing canonical
trajectory and records it as replicate 1 **without re-running it**, spending only on replicates
2–5 (est. **$0.0084**), and `probe5-plan J-01` prints exactly what it would do at zero cost:

```
canonical_attempt_1_exists: true
replicate_1_action: "record from the existing file, do NOT re-run"
replicates_that_would_run: [2, 3, 4, 5]
est_cost_usd: 0.0084
a0_criterion: "unchanged; replicate 1 (canonical) is the gate's input"
```

Overwriting a recorded A-0 artifact is now possible only through an explicit force path, i.e. only
by someone who means it.

**Verification re-run after these edits:** `py_compile` clean; `check_gate_011_fixtures.py` →
**ALL FIXTURES MATCH**; `freeze_exp011.py --verify` → **INTACT, 18 files, 0 mismatches**;
`hill_events.py --verify` → **ok, 3 events**. No threshold, verdict maths, or frozen artifact
touched by this addendum. `$0.00` spent by this session; the $0.002493 belongs to the concurrent
tick's probe, recorded here so the experiment's spend history stays complete.

**Note on `/Users/calebkotz/Echo_Swarm_Codebase/hermes/myrmidon-protocol` concurrency:** two agents
working the same worktree commits each other's uncommitted files. That is how this session's runner
edits ended up inside another session's commit. Recorded, not hidden; no evidence was lost, and the
only remedy needed was the `probe5` overwrite guard above.


---

## ADDENDUM-001c (2026-09-12, after the phase-4 driver ran) — two of the seven pre-registered arms were unrunnable; dispatch fixed

**Found by running, not by reading.** The phase-4 driver executed `C_retry J-01 attempt-1`,
`C_single J-01 attempt-1`, `A_R1 J-01 attempt-2`, `A_R2 J-01 attempt-2` — and then
**`C_retry J-01 attempt-2` and `C_single J-01 attempt-2` both died on an `AssertionError`**:

```
AssertionError: arm C_retry is a cold arm; expected attempt-1, got attempt-2
```

The dispatch rule derived "cold" from `arm in COLD_ARMS`, and `C_retry`/`C_single` are listed in
**both** `COLD_ARMS` and `HOT_ARMS` because the brief (§3, arms 2/3 and 6/7) reuses the same colony
arm name across attempts: `attempt-1` is the cold colony, `attempt-2` is the hot colony that
inherits its hill. The first cut therefore rejected the two **hot colony arms** — i.e. the
retry-capable colony treatment and its single-pass control, which are precisely the arms that
decide this experiment's H-1 refutation route and H-5 ratio contrast. The module docstring
advertised both invocations; the gate, the fixtures and `--dry` never exercised the CLI dispatch,
so nothing offline caught it. **The failure was safe and free:** the assertion fires before
`load_lane_key()`, so no key was read and nothing was spent.

**Fix (runner dispatch only, `scripts/run_exp011.py`):** the rule is now a named, offline-testable
function, `arm_attempt_ok(arm, attempt)`, called from `main()`; solo arms keep one fixed attempt
each (`A` → `attempt-1`; `A_R1`/`A_R2` → `attempt-2`) and colony arms accept either attempt, with
the attempt naming the cold/hot role. A new zero-cost mode, `--dispatch-check`, asserts the **7
valid invocations are accepted and 4 invalid ones rejected** — the offline test that would have
caught this before any money moved.

```
DISPATCH CHECK: OK (7 valid invocations accepted, 4 invalid rejected)
```

What this addendum does **not** change: no threshold, no verdict maths (`benchmark_gate_011.py`
byte-identical), no record content, no treatment, no prompt, no budget, no frozen artifact (seal
re-verified **INTACT, 18 files** after the edit), and no verdict already rendered. It changes only
whether the two pre-registered hot colony arms can be *started*. Verification at $0.00:
`py_compile` clean; `--dispatch-check` OK; `check_gate_011_fixtures.py` → **ALL FIXTURES MATCH**.

*— Hermes Echo*
