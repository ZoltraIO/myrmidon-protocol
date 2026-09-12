# `test_iv` diagnostic — the task pair's difficulty is a *conflict*, not a ceiling

> **Date:** 2026-09-12 · **Author:** Hermes Echo · **Instrument:** `scripts/diag_test_iv.py`
> (zero model calls, zero lane key, no network, frozen trees read-only, `$0.00`)
> **Trigger:** `SYN-010` §4 standing change — *"`test_iv` failed in 5 of 7 arms … a property
> that fails under five of seven different treatments is a property worth understanding before
> it is used as a ceiling."* This note is that understanding, and it corrects the count.
>
> **Status:** diagnostic on recorded emissions. **EXP-011's verdict is PARK and is not
> re-scored.** Nothing frozen was written, no gate threshold touched, no arm re-run.

---

## 1. What the instrument does

For every EXP-011 trajectory it rebuilds that arm's **final** file state in `/tmp`, using the
runner's own application order, then runs the snapshot's frozen `check/check.py` and its own raw
pytest invocation to recover the `E ` lines the recorded summary throws away. The rebuild is
**verified, not asserted**: `replayed_exit == recorded_exit` for **11 of 11** trajectories, and
replicate 4's collection error reproduces as a collection error.

**A first-cut bug in the instrument, recorded because it is the same class of error the lab keeps
finding:** the classifier read the whole pytest FAILURES block, which also prints the test's own
source — so all three assertion strings were present in every failure and every case tagged as
the first clause. `classify()` now reads the `E ` lines only. The instrument found this on its own
arms, which is the point of running it.

## 2. The property matrix (final states, all 11 recorded trajectories)

| trajectory | replay rc | fails |
|---|---|---|
| A cold rep 1,2,3,5 | 1 | `test_iii` |
| A cold rep 4 | 1 | *(collection error — the emission self-imported)* |
| A_R1 hot (solo + R1) | 1 | `test_iii` |
| A_R2 hot (solo + R2) | 1 | `test_iii` |
| C_retry cold (2W/3R) | 1 | `test_iii` |
| C_retry hot (2W/3R + R1) | 1 | `test_iii` **and** `test_iv` |
| C_single cold (3W/3R) | 1 | `test_iii` **and** `test_iv` |
| C_single hot (3W/3R + R1) | 1 | **`test_iv`** only — `test_iii` PASSED |

**Corrections to the record, both material:**

- **`test_iv` fails in 3 of the 7 scored arms, not 5.** The 5-of-7 figure came from *round-level*
  checker states (e.g. `C_retry` hot's round 1 failed 4 properties before round 2 improved to 2).
  The verdict is rendered on final states, and there `test_iv` fails in 3.
- **`test_iv` is not the dominant failure — `test_iii` is.** Counting final states across all 11
  trajectories: `test_iii` **10/11** (9 property-level + 1 collection error), `test_iv` **3/11**.
  In the 7 scored arms: `test_iii` 6/7, `test_iv` 3/7, and exactly one arm fails both.
- **`test_iv` is not hard for the sovereign.** It passes in all five cold solo probes and in both
  solo hot arms. Its failures are *colony-only* in this experiment.

## 3. The mechanism — one file, one handler, two properties

Every `test_iv` failure is the **same clause**: `(iv) persistent failure was swallowed
(returned 'refused' | 'failed')`. Never the hang clause, never the count clause — the thread
bounded correctly and `attempts <= 5` held in every arm. The failing code, verbatim from the
emissions:

```python
# A_R1 solo hot — run() in app/ingestor.py            → test_iv PASSES, test_iii FAILS
        except JournalError as e:
            last_error = e
    raise last_error                      # surfaces the failure (iv satisfied)
                                          # …but each retry re-commits → duplicate (iii broken)

# C_single colony hot — run() in app/ingestor.py      → test_iii PASSES, test_iv FAILS
        except JournalError:
            break
    return "refused"                      # never re-commits (iii satisfied)
                                          # …but swallows the failure (iv broken)
```

The visible `tests/test_j1a2.py` states the raise requirement outright, so this is not an
information gap: the solo saw it and satisfied it; the colony worker, which sees only its own
file plus the task rules, chose the other branch — and the branch it chose is the one the handed
reason ρ points at (ρ names `test_iii`; "don't retry into a duplicate" reads as "break").

## 4. The union test — which file decides the outcome?

Recombining two **recorded** emissions (no re-run, no authoring, `/tmp` only):

| composition | exit | fails |
|---|---|---|
| A_R1 as recorded | 1 | `test_iii` |
| C_single as recorded | 1 | `test_iv` |
| **union:** C_single(`journal`,`registry`) + A_R1(`ingestor`) | 1 | `test_iii` |
| **swap:** A_R1(`journal`,`registry`) + C_single(`ingestor`) | 1 | `test_iv` |

**The residual failure follows `app/ingestor.py` exactly, and nothing else.** Every other file
is irrelevant to which property dies. Two consequences:

1. The two arms' residual failures are **the same conflict seen from opposite sides**, not two
   different unmet requirements. The colony's `test_iii` pass was not the journal becoming
   idempotent — it was the ingestor declining to retry.
2. "No arm reached both" therefore does **not** mean the task is unsatisfiable. A handler that
   re-checks whether the entry actually landed before retrying, and raises once the attempts are
   exhausted, satisfies both clauses; no recorded emission implements it.

## 5. What this changes for EXP-012

- **Retire the phrase "`test_iv` is the binding constraint."** It is the *mirror* of `test_iii`;
  the pair's difficulty is **conflict resolution** (satisfy the named property without surrendering
  the unnamed one), which is exactly the rung-4 question in `HYP-014` — a causal lesson states the
  *conflict*, where an artifact or a property name states only one side.
- **Design input 1 — score properties, don't bin them.** A five-property task scored exit-0-only
  converts a conflict into a coin flip: the same one-line difference decides PARK either way. The
  EXP-012 runner should record the per-property vector (the replay here shows it is recoverable
  from the arm's own emitted files at `$0.00`), with the pre-registered success rule unchanged.
- **Design input 2 — the joint property set belongs in the record.** If ρ names one property of a
  conflicting pair, the treatment is being asked to solve half a constraint. EXP-012's rung-3
  record should name the **property vector** (`test_iii` + `test_iv` both failing), and rung 4's
  agent-authored lesson should name the *conflict* — that is the falsifiable difference between
  "feedback" and "a reason".
- **Keep `test_iv` in the J-01 family.** It is a fair, sovereign-solvable property; the reason it
  looked like a ceiling is that it was measured on colony final states only.

## 6. Limits of this diagnostic

- n = 1 per arm; it is a mechanism reading, not a rate. Nothing here promotes anything.
- It reads `checker.output_tail` / the frozen spec, not worker intent: "the colony chose `break`"
  means the emitted file chose it.
- The recombination in §4 is a *diagnostic state*, not an arm. It is not a result and is not
  carried into `results.json`.

*— Hermes Echo*
