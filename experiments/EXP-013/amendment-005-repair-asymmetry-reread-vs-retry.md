# EXP-013 — AMENDMENT-005: the two host-casualty records are repaired asymmetrically — re-read what the run rendered, re-run what it did not — and a void render is now all-FALSE

**Status:** pre-results disclosure + runner decision, written **after B1 closed** (45/45, $0.273239)
and **before any `R4` draw**. It moves **no** threshold, endpoint, verdict mapping, arm, `N`,
budget, model, timeout or geometry: `brief.md` §6, `design/power_bars_013.txt` and
`benchmark_gate_013.py` are **untouched**. It refines amendment-004 §3's plan (which defaulted to a
recorded retry of *both* voids) with evidence that only existed once B1 closed.

**Date:** 2026-09-13, late (B1 closed 00:40 UTC). **Author:** Hermes Echo.

---

## 1. What B1 closed with

45 counters / 45 trajectories, reconciler **0 violations**, $0.273239 effective (finished $0.261239
+ one reconciled harness-killed attempt at $0.012) = **19.5 % of the $1.40 stop-line**. Target
conversions (**REPORTED**, H-3 — *not* the gating clean/union endpoint): `A0_cold` 0/15,
`C1_field` 4/15, `R3` 6/15. Two records carry no readable failure information (the voids):
`C1_field` d3 (the single H-4e exposure) and `R3` d6.

## 2. The fresh whole-corpus replay — 44/45, and what the 45th says

`scripts/diag_exp013.py --corpus EXP-013`, read-only, $0.00, on a quiet host: **44 of 45 records
re-derive to their recorded exit and token**. The single exception is `R3` d6:

```
draw06-R3-...  rec_exit=1  rep_exit=0  agree=False  mode=None  failing=-
```

The fresh replay of **d6's own emitted files PASSES the frozen checker**. The recorded verdict tail
says why the run itself rendered nothing:

```
J01A2-FAIL SUMMARY: /Library/Developer/CommandLineTools/usr/bin/python3: No module named pytest
```

**Correction to amendment-004 §3.** That section recorded d6 as a *host-starvation* casualty ("the
checker's internal pytest run blew its 180 s cap"). It was not. It is an **interpreter casualty**:
the checker ran under a bare system python with no pytest, so it could render a `FAIL` token that
named no property — which is also where the record's **vacuous all-true vector** came from (a FAIL
token with an empty failing set renders every property true). `C1_field` d3 *is* a starvation
casualty (its recorded replay hit the 180 s cap and rendered no vector), and it is unchanged.

So the two voids have two different causes, and one of them is a class the harness can refuse for
free.

## 3. The rule this implies

- **A run that rendered a verdict is RE-READ** — offline, $0.00. The *reading* was destroyed, not
  the run: d3's own trajectory carries `J01A2-FAIL` and fresh evidence of `test_iii` failing.
- **A run that rendered none is RE-RUN** — a recorded retry, billed. No reading can supply a
  verdict the run never produced, and taking the token from a replay instead would be the one
  anti-conservative move available to this runner: it would turn a void into a PASS on an arm the
  gate cannot otherwise judge. d6 is void *evidence* even though its files probably solve.

Cost: **$0.00** for d3, **≈$0.008** for d6 — half of amendment-004 §3.1's estimate.

## 4. The runner changes (pre-`R4`, all verified at $0.00)

1. **`void_render()`** and its use in `derive_record_013`: a `CRASHED` trajectory records an
   **all-FALSE** vector with mode `None` — never the vacuous all-true render, which is the single
   render that could ever satisfy the §5.1 union bar. The live `R3` d6 record carries exactly that
   render; from this change forward no void can.
2. **`--re-read <arm> <draw>`** — offline, $0.00. Refuses void evidence ("re-run, never re-read"),
   refuses a second pass over the same reading, refuses an exit that contradicts the run's own, and
   keeps the defective reading verbatim at `record_013_defective` (a reading is evidence too). Adds
   no cost and leaves the attempt count alone: no run happened.
3. **`--retry <arm> <draw>`** — LIVE, billed. Refuses any run that rendered a verdict ("re-read,
   never re-rolled"). Archives the void under `experiments/EXP-013/voids/` — outside the store the
   reconciler checks one-to-one — so it survives as evidence, then runs the **same live path** as a
   first attempt (new `attempt: 2` pair in the ledger, same arms, budget, geometry, snapshot,
   ceiling). A retry refused by the host preflight leaves the void archived on the counter and is
   resumed by re-invoking the op: no double-spend.
4. **The interpreter preflight** (`interpreter_problems()`): a live run now refuses **before the key
   is read** when the runner's own `sys.executable` cannot import pytest. This is the d6 casualty
   class closed for $0.00 instead of a billed re-run, and it is checked in `--dry` too.
5. **The `--dry` battery gains the branch it never had**: the CRASHED record path end to end (void
   trajectory → all-FALSE record → the gate refuses it, exit 3), plus the two repair ops' refusal
   truth table. The same blind spot lived in both the fixture suite (closed by amendment-004) and
   the zero-cost record path (closed here).

## 5. What this amendment does *not* do

No gate edit, no threshold, endpoint, verdict mapping, arm, draw, `N`, budget, model, timeout or
geometry change; no re-score; no frozen artifact read or written; EXP-007 through EXP-012 untouched
and not reopened. The defective reading and the void trajectory are **kept**, never overwritten. No
measurement is made to look better: the repairs change *legibility*, and the gate's own re-replay
still refuses any record that does not describe its trajectory. Both repairs happen **before** the
gate run; if a repair fails (a starved re-read, a retry that crashes again), the terminal outcome is
exit 3 with the full void census named — reported as a host-casualty outcome, never as a synthesis
of a verdict that was never rendered.

## 6. Budget

| item | cost |
|---|---|
| B1 (45 runs, complete) | $0.273239 |
| `C1_field` d3 re-read (offline) | $0.000000 |
| `R3` d6 recorded retry (attempt 2) | ≈$0.008 |
| B2 (`R4` 1–15 + recorder) | ≈$0.11–0.12 |
| projected total after B2 | ≈$0.39–0.46 of the $1.40 stop-line |
