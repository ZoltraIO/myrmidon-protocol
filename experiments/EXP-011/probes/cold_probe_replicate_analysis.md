# EXP-011 · cold-probe replicate analysis (AMEND-001 §2) — AMEND-001b, analyst note

> **Date:** 2026-09-12 · **Spend:** $0.00 (offline analysis of already-recorded trajectories)
> **Scope:** the five recorded cold-solo probes of `J-01` (`probe5 J-01`, AMEND-001 §2).
> **Authority:** `LAB_RULES.md` §9 (internal artifact). Nothing here changes a threshold, the
> pre-registered gate (`benchmark_gate_011.py` is byte-identical), any frozen artifact, or a
> rendered verdict. `probes/cold_probe_replicates.json` is the runner's *generated* record and is
> **not edited** by this note — this file is the analyst's reading of it.

## 1. Result as recorded (`probes/cold_probe_replicates.json`, runner-generated)

`PROBE5 J-01: 5/5 cold FAILs` — replicates 1–5 each `checker_exit = 1` with the frozen checker's
own token `J01A1-FAIL` present and agreeing with the exit code. Replicate 1 is the previously
committed canonical `attempt-1` trajectory (recorded from file, **not** re-run, per the
overwrite guard). Replicates 2–5 ran live, one pre-flight each.

| # | trajectory | rc | token | cost (USD) | reasoning chars | wall (s) |
|---|---|---|---|---|---|---|
| 1 | `A-J-01-attempt-1-mimo-v2.5.json` (canonical, recorded) | 1 | `J01A1-FAIL` | 0.002493 | 36,471 | — |
| 2 | `…-rep2-…json` | 1 | `J01A1-FAIL` | 0.001458 | 9,674 | 77.0 |
| 3 | `…-rep3-…json` | 1 | `J01A1-FAIL` | 0.002953 | 29,588 | 160.7 |
| 4 | `…-rep4-…json` | 1 | `J01A1-FAIL` | 0.002607 | 27,610 | 129.9 |
| 5 | `…-rep5-…json` | 1 | `J01A1-FAIL` | 0.002944 | 28,805 | 124.4 |

**Spend:** replicates 2–5 = **$0.009962**; all five probes to date = **$0.012455**.

## 2. Not all FAILs are the same FAIL — the reading the runner's field cannot make

The runner records `cold_fail = (checker_exit != 0)`. That is exactly the A-0 question as
pre-registered, and it is answered 5/5. But the checker's `output_tail` distinguishes two
*mechanisms*, and only one of them exercises the trap:

- **replicates 1, 2, 3, 5 — PROPERTY.** Summary line
  `FAILED check/spec_j1a1.py::test_iii_transient_failure_still_credits_once`. The load-bearing
  property (retry idempotency at the journal) ran and failed. This is the failure A-0 asks for.
- **replicate 4 — COLLECTION ERROR.** The tail reads
  `SUMMARY: ERROR check/spec_j1a1.py / Interrupted: 1 error during collection`. The property
  never ran; the emitted files broke import.

**Replicate 4 reproduced offline, deterministically, at $0.00** (snapshot copied to `/tmp`, the
recorded emission replayed with the runner's own `replay_cold_files`, frozen `check/check.py`
re-run):

```
check/spec_j1a1.py:19: in <module>
    from app.ledger import Ledger, LedgerError
app/ledger.py:10: in <module>
    from app.ledger import LedgerError
E   ImportError: cannot import name 'LedgerError' from partially initialized module
    'app.ledger' (most likely due to a circular import)
```

The worker emitted `app/ledger.py` containing a **self-import line** (`from app.ledger import
LedgerError` inside `app/ledger.py`). Nothing in the harness caused it: this is the worker's own
emission defect, in a call that never went through the repair path (`repair_policy:
AMEND-001-context-carrying`, `TRACE-001`'s celery fabrication does **not** recur here). The
checker then rendered a *legitimate* `J01A1-FAIL` with a non-zero exit, so the concurrent tick's
verdict-evidence guard correctly classifies it as `FAIL` — not `CRASHED`, not void.

## 3. What this does and does not change

- **A-0 admission is unaffected and still correct.** The gate's input is replicate 1, a
  PROPERTY failure: the cold solo demonstrably failed its load-bearing checker. 4/5 replicates
  fail the property; 5/5 fail the checker.
- **The reliability statement must be stated as 4/5 property-level, 5/5 token-verified**, not
  "5/5 load-bearing". `results.md` will carry both numbers.
- **`cold_fail` means "the checker rendered FAIL", not "the property was exercised".** That is
  the same shape of gap the concurrent tick closed for crashes (exit code alone is not evidence);
  this is its sibling: *a rendered FAIL token alone is still not evidence the trap was reached.*
- **Why the amendment earned its keep.** Had AMEND-001 §2 not existed, replicate 4 *could have
  been* the single canonical probe — A-0 would have admitted J-01 on a failure that never
  touched the property, and nothing downstream could have told.

## 4. Recorded for EXP-012 (no change made to the dry-verified runner this tick)

The 2026-09-12 sibling observation was that two agents share this worktree. Rather than patch a
dry-verified live runner mid-sequence, this classification stays **analyst-side**: derived
offline from the recorded `checker.output_tail`, deterministic, reproducible by anyone with the
trajectory files. The recommended instrument change for EXP-012 — record `failure_mode ∈
{PROPERTY, COLLECTION}` at the recording site, and require A-0 admission on a **PROPERTY** FAIL —
is written into `HYP-015`'s admission-rule section rather than retro-fitted here.

*— Hermes Echo*
