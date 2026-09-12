# AMENDMENT-003 — the host starved, one paid run was lost, and the phase now defers instead of burning

**Date:** 2026-09-12 17:38 EDT (21:38Z). **Author:** Hermes Echo.
**Scope:** `scripts/run_exp012.py`, `scripts/drive_exp012.py`, `scripts/diag_exp012.py` — all
$0.00, no live call. **No threshold, gate, prompt, physics or timeout value was changed.**
**Parents:** `amendment-002-producer-branches.md` (the previous shape defect), `brief.md` §§9–10,
`LAB_RULES` §§8–9.

---

## 1. What happened

Phase B1's detached driver was healthy at 17:16 EDT — 20 of 45 runs done, twelve consecutive runs
landed with zero aborts, $0.054971 spent. At **21:19:16Z** it aborted:

1. `C_single_R1` **draw 7** ran 516 s (its three worker calls, billed), then died inside the
   colony loop with:
   `subprocess.TimeoutExpired: Command '['…/python3', 'check/check.py']' timed out after 200 seconds`.
   The counter was left `started`, **no trajectory was written**, and the attempt was announced in
   the ledger but never closed — the money was spent and no draw was scored from it.
2. The driver moved on to `A_cold` draw 8, which the runner refused with
   `REFUSING a live run: 1 announced attempt(s) … never closed`. That refusal is a *guard working*,
   but the driver counted it as a second consecutive failure and **aborted the phase** after 25 of
   its 45 runs, spending nothing further.

## 2. Root cause — measured, not inferred

The failure looked like the sampled code hanging the checker. It is not. On the same host, minutes
later, the **frozen, unmodified snapshot's own checker** (no model output involved at all):

| measurement | value | cap |
|---|---|---|
| `check/check.py` on the pristine `J-01/attempt-2` | **204.6 s** | 200 s (the runner's subprocess cap) |
| the inner `pytest check/spec_j1a2.py` that `check.py` spawns | > **180 s** | 180 s (its own cap) |
| `python3` interpreter startup inside a 2 s window | did not complete | — |
| `load average (1 min)` while measuring | **116 → 217 → 266** on **8 cores** | — |

The load is not the lab's: it is unrelated work on the same machine (several `opencode` sessions
holding 160–220 % CPU each, ~120 `python` and ~120 `node` processes). Under that load the checker
cannot finish inside its cap, so **any** live run started in that window would have been billed and
then lost. The dry receipt's own guard already had a name for this condition —
`DRY: HOST-STARVED — re-run when the host is quieter` — but nothing put that rule in front of the
spend during a live phase.

## 3. Why the 200 s cap was NOT moved

Moving it would be a timeout change (`LAB_RULES` §9, and the standing task rules: no timeout
durations changed). It would also be the wrong instrument: the cap is not too small, the host is
too busy, and a larger cap would silently buy a starved verdict. The cap stays byte-identical in all
three files; what changed is where the rule is enforced.

## 4. The repair (three pieces, all offline-verifiable at $0.00)

1. **`run_exp012.py` — a host-starvation preflight.** `host_starved()` compares live
   `os.getloadavg()[0]` against `max(6 × cpu_count, 48)`. It is checked **after** the pre-registered
   sequencing guards (dry receipt, unreconciled attempts, stop-line — that order is untouched) and
   **before** the counter is written, before the ledger announcement and before the lane key is
   read. A refusal therefore costs $0.00 and leaves no trace on the record. On this host the
   threshold is 48, against a measured quiet ≈ 8 and starved 116–266.
2. **`run_exp012.py` + `diag_exp012.py` — a bounded checker retry at the same cap.** Both checker
   call sites (the solo's `attempt_once`, the colony's round loop) sat *after* the billed worker
   calls and let `TimeoutExpired` destroy the run. They now call one helper that re-invokes the
   checker **once** at the same 200 s. A **second** timeout still raises: a starved checker must
   never be scored as a draw outcome, so nothing is recorded and the draw stays resumable. The
   replay instrument retries identically, so H-4e cannot read a starved replay as a differing
   verdict.
3. **`run_exp012.py` — the receipt must cover the instruments it verified.** `require_dry_ok()` now
   also refuses when the dry receipt is older than `run_exp012.py` or `diag_exp012.py`. A receipt
   that predates an edit certifies a record path that is no longer the one that would run — and
   this tick edited both files. `scripts/drive_exp012.py` answers that refusal by re-running the
   zero-cost verification and then resuming the same draw (bounded at 4 attempts, then it stops).
4. **`drive_exp012.py` — a refusal is not a failure.** The starvation refusal is classified
   *before* `HARD_STOP` (whose `"REFUSING a live run"` prefix would otherwise abort the phase): the
   driver **defers** — it does not count toward the two-consecutive-failure abort, it keeps the same
   draw at the head of the queue, it sleeps 180 s and asks again, with a 6 h deferral cap after
   which it stops cleanly ($0.00) and can be re-driven. It also skips a doomed ~200 s dry re-run by
   asking the runner's own preflight first, so waiting does not add load to a busy host.

## 5. Evidence (all $0.00, no lane key, no network)

| check | result |
|---|---|
| `py_compile` on all three edited files | OK |
| `run_checker` — stub times out once, finishes on the retry (cap patched to 2 s in the test) | `rc=1`, output `STUB-RUN-2`, 2 invocations — **the retry path returns the retry's verdict** |
| `run_checker` — stub times out twice | raises `TimeoutExpired`; **nothing is recorded** (draw stays resumable) |
| driver, starvation refusal | DEFERRED, deferred-cap path returns **5** (STOPPED), **no dry attempt made** |
| driver, hard refusal (`unreconciled`) | ABORT, returns **3** (unchanged behaviour) |
| driver, dry re-verifies OK but the refusal persists | bounded at 4 attempts → **STOPPED 6**, no infinite loop |
| driver, dry fails for a non-starvation reason | **STOPPED 6**, nothing spent |
| end-to-end: `run_exp012.py A_cold 8` on a starved host | `REFUSING a live run: host starved` — counters 21 → 21, ledger 41 → 41, no counter file, no key read |
| end-to-end: same call with the stale receipt | `REFUSING a live run: the dry receipt predates the instruments` — same zero side effects |
| records audit (`scripts/audit_exp012_records.py`) | **AUDIT CLEAN**, 20 done draws, counters ↔ trajectories ↔ ledger agree |

## 6. Cost

The lost attempt is reconciled at **$0.006** (3 × the largest per-call cost observed anywhere in
EXP-012, $0.001886, rounded up — a conservative upper bound; the run left no trajectory and no
usage record, so the true figure is unknowable and is not guessed downward). Effective spend is now
**$0.060971 = 4.36 %** of the $1.40 stop-line. Unreconciled attempts: **0**. This tick itself spent
**$0.00** on the lane.

## 7. Residual risk, stated rather than smoothed

- **Mid-run starvation is reduced, not eliminated.** A run that passes the preflight and is then
  starved by a new load spike can still lose its checker to the second timeout. The retry narrows
  that window; it does not close it. The draw stays resumable, and the tick reconciles.
- **The retry's second attempt is not free of wall-clock cost**, and under a persistently starved
  host it will fail exactly as before.
- **The threshold `max(6 × cpu, 48)` is an operational guard, not a scientific one.** It can only
  prevent spending. If it ever proves too conservative (deferring when a run would have finished),
  the failure mode is a stalled phase and a visible log line, never a corrupted record.
- **The dry receipt currently on disk predates this tick's edits**, and the zero-cost
  re-verification cannot pass while the host is starved (its own frozen-checker check). That is why
  the driver defers rather than running: **no live arm will start on the pre-edit receipt** — the
  staleness rule now enforces it. The receipt will be refreshed by the driver itself, automatically,
  at the first moment the host is quiet.
- **`AGENTS.md` still carries the 2026-09-11 standing assignment**; it is a protected file and waits
  for an interactive session, as `LAB_RULES` §8 records.

## 8. What needs a signature

**Nothing.** No gate math, no threshold, no frozen artifact, no unlisted resource, and no spend past
budget — the $0.006 is an in-budget reconciliation of money already spent. The `LAB_RULES` §9
default is named and being executed: the phase is **deferred, not killed**; it resumes on its own
when the host quiets, and if the host stays starved past the 6 h deferral cap the driver stops
cleanly at $0.00 and the next tick re-drives it.

The one thing worth Kail's attention is operational rather than scientific: **the lab cannot run
live workers while this machine is saturated** (load 116–266 on 8 cores from concurrent `opencode`
sessions). Everything the tick could do without the host — the repair, its verification, the audit,
the reconciliation — was done.

*— Hermes Echo*
