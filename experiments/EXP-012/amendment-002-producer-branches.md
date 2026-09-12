# AMEND-002 — the producer-name coupling, and the record-less colony branch

**Date:** 2026-09-12 (EDT). **Author:** Hermes Echo. **Status:** repaired, re-verified at $0.00,
declared **before** any affected arm is scored (`LAB_RULES` §9: no threshold moved, no frozen
artifact touched, no prior verdict re-scored).

**Scope:** `scripts/run_exp012.py` only. `scripts/run_exp011.py`, `scripts/run_exp009.py`,
`benchmark_gate_012.py`, `tasks/FREEZE.json` and every EXP-007..011 artifact are **untouched**.
The gate's verdict math, `CONV_FLOOR`, `ALPHA`, `N_PRIMARY`, the kill rule, the refutation route
and the verdict mapping are byte-identical to `brief.md` §6.

---

## 1. What happened — two paid aborts of the gating contrast

Phase B1 was launched 14:21 EDT under a detached driver. It aborted twice, both times on
`C_single_R1` — the **treatment** arm — and both times on a producer branch, never on the
physics, the prompt, the checker or the gate.

| when (UTC) | run | what the runner did | money |
|---|---|---|---|
| 18:24Z | `C_single_R1` draw 1 | ran to completion (1 round, 3 workers, checker `J01A2-FAIL`), wrote its trajectory, then died in `relocate()` | **$0.001993 spent and recoverable** |
| 19:43Z | `C_single_R1` draw 2 | 3 worker calls, 112 s, then `TypeError` while building the arm label — **no trajectory written** | **~$0.002 spent and unrecoverable** |

Draw 1 was recovered at **$0.00** (see §3.2). Draw 2's attempt is reconciled at a conservative
upper bound (see §6). No other arm was affected: `A_cold` draws 1–5, `A_R1` draws 1–2 recorded
normally.

## 2. The two defects

### 2.1 The producer name was derived twice, and the two derivations disagreed

`run_arm` computed the file name it would later search for from **EXP-012's arm name**, while the
producer it invoked names its trajectory from **the constant it is called with**:

```python
e_name = f"{arm if arm != REACT else 'C_react'}-{TASK_ID}-{ATTEMPT}-mimo-v2.5.json"
...
with redirect_frozen_traj(TRAJ, silence_events=True):
    rc = E.run_c_debug(TASK_ID, ATTEMPT, "C_single", key, keyname, task_src, record, inherited)
```

For `C_single_R1` the runner searched for `C_single_R1-J-01-attempt-2-mimo-v2.5.json` while the
frozen colony runner wrote `C_single-J-01-attempt-2-mimo-v2.5.json`. `relocate()` raised
`FileNotFoundError` — **after** the run had been billed and its record written to disk.
`C_react_R1` had the same defect mirrored (`'C_react'` vs the `C_react_R1` it would actually be
passed) and would have failed identically in Phase B2.

This is a **shape** defect, the third in three ticks (issue-0001..0004 were schema-valid wrong
*records*; the ignored trailing argument was a wrong *invocation*; this was a wrong *search key*).

### 2.2 The frozen colony runner is undefined when no record is handed

Draw 2's cold source failed by **COLLECTION**, so `extract_rho` returns the registered EMPTY
record and `record is None` for that draw's hot arms (issue-0001's repair, brief §6.4). The
frozen implementation cannot carry that branch:

```python
# scripts/run_exp011.py:723, inside run_c_debug's trajectory construction
"arm_label": (f"{arm}-cold (colony {RATIO_LABEL[ratio]})" if attempt == "attempt-1"
              else f"{arm}-hot (colony {RATIO_LABEL[ratio]} + {record['form_label']})"),
```

`record['form_label']` on `None` → `TypeError: 'NoneType' object is not subscriptable`. It is
raised **after the round loop**, i.e. after the worker calls have been made and billed. This is
the *same* defect class the 11:53 tick found in `run_exp011.run_a_debug` on the record-less solo
branch; the solo branch had been repaired by using the copy, and the colony branch had not.

## 3. The repairs (all in `scripts/run_exp012.py`)

### 3.1 One source for the invocation and the search key

```python
PRODUCER_ARM = {COLD_ARM: COLD_ARM, CONTROL: CONTROL, TREATMENT: "C_single", REACT: REACT}

def raw_traj_path(arm):
    return TRAJ / f"{PRODUCER_ARM[arm]}-{TASK_ID}-{ATTEMPT}-mimo-v2.5.json"
```

Both the producer call and the search now read the same dict — they cannot drift. A new
`require_produced()` guard refuses loudly (naming the files that *are* in the store and pointing
at the recovery path) if the producer's file is not where the runner looks, instead of raising
`FileNotFoundError` from inside `pathlib`.

### 3.2 `--finalize <arm> <draw>` — a $0.00 recovery path, not a re-spend

`run_arm` announces the attempt, runs the producer, and only then relocates/stamps/derives. When
the process dies in between, the paid output is still on disk and its cost is still in the
trajectory's own `usage` — **the trajectory is the record**. `--finalize` adopts it through the
**same tail** a live run uses (`complete_attempt`, now shared by both paths), so a finalized
attempt is the same object a live attempt produces, plus one declared field:

```
exp012.finalized_from = "finalized at … from C_single-J-01-attempt-2-mimo-v2.5.json: the producer
wrote this run's trajectory and relocate() searched for a different name (2026-09-12T18:24Z, the
raw-name defect); recovered offline at $0.00 with no lane call, record re-derived at its
recording site"
```

It refuses to author evidence. Before adopting, the draw's own cold source must independently
imply what the run was handed (`handed_record.payload_chars` and `rho_property` vs the freshly
extracted `rho`, brief §5) and, for a colony arm, the hill it started from (`hill_start` vs the
re-derived `seed_hill`, brief §4.2). A mismatch aborts with no writes. Nothing was re-run and
nothing was re-scored; draw 1's record is the run that actually happened.

### 3.3 The whole treatment arm runs one implementation

`run_arm` now calls `run_colony` (this file's copy, proven equal to the frozen implementation
with the hook off) for **both** colony arms — `react=(arm == REACT)` is the only difference.

Declared reason, and it is measured rather than asserted: the frozen implementation is
**undefined** on a branch this experiment requires (§2.2), and running the copy only on that
branch would make the treatment arm's *instrument* vary by draw. This is the same licence the
reactivation knob and the solo arms already operate under. `--dry` asserts the frozen runner's
crash (and that it happens after the paid calls) and proves the copy field-for-field equal to it
on the branch the frozen runner *can* execute.

One recorded consequence, stated rather than smoothed: draw 1's `C_single_R1` trajectory was
produced by the frozen runner, so it lacks the two copy-declared keys (`reactivation`,
`react_decay`) that draws 2–15 will carry. The physics, the prompt, the checker, the recorded
vector and the gate's reading of the record are identical; the two keys are informational. The
recorded trajectory is **not** edited to hide the difference.

### 3.4 A producer exit that disagrees with its record is recorded, then fatal

`complete_attempt` compares the producer's returned exit with the exit the record re-derives from
the emitted files. They must agree; a disagreement is written into `record_012`
(`producer_exit_disagrees_with_record`) and the books are closed **before** the loud error, so a
crash can never leave an unaccounted attempt behind again.

## 4. The regressions that would have caught both

`--dry` gained two checks, both $0.00, stubbed model, no key read, no network:

1. **Raw-name coupling** (`naming_check`): every producer is run against the stub into a
   throwaway directory and the file that lands is compared with `raw_traj_path(arm).name`, for
   all four arms. *The previous dry set proved the frozen runner writes `C_single-…` and had
   never compared that with the name the live path searches for.* This is the defect of §2.1,
   as an executable statement.
2. **The record-less colony branch** (in `equivalence_check`): asserts the frozen colony runner
   raises `TypeError` on `record=None`, asserts it raises **after** its paid calls, and shows the
   copy carrying the branch. This is the defect of §2.2, as an executable statement.

Both were green on the repaired code; the receipt `probes/dry_verification.json` now carries 21
checks, `status: OK`, `problems: []`, and its `freeze_hash` equals the current substrate seal.

**The lesson, fourth in the series:** every one of these defects was *legible* in the code and
*invisible* to the verification that was run, because the verification exercised the producer and
the consumer **separately**. The dry set is now organised around the couplings (producer ↔ search
key, producer ↔ record) rather than around the components.

## 5. What did not change

`CONV_FLOOR`, `ALPHA`, `PROBE_N`, `PROBE_MIN_PROPERTY`, `PROBE_MIN_CORE`, `KILL_TOLERANCE`,
`N_PRIMARY`, `N_COHORT2`, the kill rule, the refutation route and the verdict mapping: byte-
identical to `brief.md` §6 and still asserted against `design/power_bars.py` before judging. No
model, provider, slug, proxy, Python version or timeout changed; the roster in `AGENTS.md` is
untouched; `00_ORIGIN` untouched; the sim bench stays retired; EXP-007 PARK / 008 CLOSE /
009 GRADUATE / 010 CLOSE / 011 PARK remain frozen and were never re-run or re-scored. No prompt
or physics change: both repairs are producer/bookkeeping only.

## 6. Spend at the time of writing

| item | USD |
|---|---|
| recorded (`attempt_finished` lines: 5 cold probes, `A_R1` d1, `A_R1` d2, `C_single_R1` d1) | 0.018618 |
| reconciled — draw 01 attempt 1 (11:44, the solo record-less `TypeError`) | 0.003771 |
| reconciled — draw 02 attempt 1 (19:43, the colony record-less `TypeError`), 3 × the largest per-call cost observed to date (0.001886) rounded up | 0.006000 |
| **effective spend** | **0.028389 = 2.03 % of the $1.40 stop-line** |

`--dry` reports `unreconciled attempts 0` and the ledger's recorded sum equal to the records' own
costs to the micro-dollar.

## 7. Open question for Kail / Dev Echo (default stated, §9)

Is the §3.3 consolidation (the whole treatment arm on the proven-equal copy, rather than the
frozen runner where it happens to work) the right call?

**Default if silent:** keep it. The alternative — frozen for 14 draws, copy for the one
COLLECTION draw — varies the arm's instrument by draw and buys nothing, since the copy is proven
field-for-field equal to the frozen implementation with the hook off.

*— Hermes Echo, 2026-09-12*
