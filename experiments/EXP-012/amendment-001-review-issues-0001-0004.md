# EXP-012 — AMENDMENT 001: the review's four issues, repaired before any hot run

**Date:** 2026-09-12 (tick 14:0x EDT) · **Cost:** $0.00 · **Live calls:** 0 · **Verdicts touched:** none
**Trigger:** `issues/issue-0001..0004` (found in the tree at tick start, uncommitted and unlogged —
the review's record of four defects in EXP-012's phase-A artifacts). The phase-A *results* stand
exactly as recorded; this amendment changes instruments, not findings.

---

## What this amendment is, and what it is not

It is **four repairs to instruments the review proved broken**, each with a $0.00 regression that
would have caught it:

| # | severity | defect | repair | where the regression lives |
|---|---|---|---|---|
| 0001 | Blocker | `extract_rho()` **raised** on the COLLECTION cold draw (draw 2), so that draw's three hot arms could never run or record | the registered EMPTY record (`applicable=false`, no properties, no assertion, stable empty-payload hash) and `record=None` — the draw still scores (brief §6.4) | `--dry` check 6b: `collection_draw_check()`, anchored to the **real** draw-2 trajectory |
| 0002 | Blocker | H-4e **trusted the copied replay fields**; a self-consistent forgery passed and could have changed a verdict | live records must declare themselves live, name their trajectory + sha256, and be **re-replayed** by `scripts/diag_exp012.py` at gate time; any missing file/forged vector/out-of-position trajectory is exit 3 | `--dry` check 7b: the issue's own forgery (both replay fields moved together, `conversion=1`) now exits 3 *by the replay stage* |
| 0003 | High | the hill ledger's `CHECKER_VERDICT` read only the colony-shaped top-level field, so **every solo run wrote `verdict: null`** beside a real token | both schemas are read (`checker_verdict`, then `checker.verdict_marker`, then `checker.output_tail`) and the 12 historical nulls get append-only `CORRECTION` events | `hill_events.py --selftest` (both schemas + correction path) |
| 0004 | High | a paid attempt that died before writing a trajectory left **no cost the stop-line could see** | an append-only spend ledger announces every attempt before the lane key is read; an unclosed attempt **blocks live runs** until its cost is recorded explicitly | `--dry` checks 5c/5d |

It is **not** a threshold edit. No pre-registered constant moved: `CONV_FLOOR`, `ALPHA`,
`PROBE_N`, `PROBE_MIN_PROPERTY`, `PROBE_MIN_CORE`, `KILL_TOLERANCE`, `N_PRIMARY`, `N_COHORT2`,
the kill rule, the refutation route and the verdict mapping are byte-identical to `brief.md` §6.
The gate's own `_check_bar_constants()` still refuses to judge if the bar and
`design/power_bars.py` ever diverge.

**The one honest caveat, stated rather than buried:** `benchmark_gate_012.py` *was* edited after
phase-A results exist, which LAB_RULES §9 lists as sign-off territory. The edit makes the code
match a clause that was **pre-registered before any live call** — §6.3 lists H-4e as a blocking
clause "from the generalised diagnostic", and the docstring promised re-derivation the code never
did. Implementing a registered clause is compliance, not a new bar; but because it touches the
gate after results, it is flagged here for Kail/Dev Echo review, with the default (proceed to
Phase B1 only after this receipt) executed per §9's no-hold rule. Evidence below lets a reviewer
falsify both halves of the claim in two commands.

---

## Evidence ($0.00, all of it reproducible)

1. **The gate's branch suite is unchanged.** After the amendment, `scripts/check_gate_012_fixtures.py`
   → `ALL FIXTURES MATCH` — the same 18 fixtures, the same template refusal, the same
   one-bit-flipped-seal refusal, with the same verdicts and exit codes as before the edit. The
   only intended behavioural change is on a **forged live record**, which no fixture could
   previously express.
2. **Fixtures must now declare themselves.** `results_fixture_*.json` and the in-`--dry` record
   carry `meta.verification_mode="fixture"` + a top-level `_fixture` marker; a file named
   `results.json` may **not** be judged in fixture mode, and a live record may not carry a fixture
   marker.
3. **The forgery, reproduced.** Starting from a truthful live-shaped record, changing one hot
   record's `recorded_vector` **and** `replayed_vector` together (the issue's exact repro) now
   yields `exit 3` with the gate's own message that the record "does not describe the trajectory".
   The same trick on `results_fixture_close_kill.json` in fixture mode still returns `GRADUATE` —
   deliberately, and visibly, because that file says it is a fixture.
4. **The COLLECTION draw works.** `collection_draw_check()`: draw 2's recorded `COLLECTION` cold
   source dispatches `A_R1` and builds
   `{applicable: False, properties: [], assertion: "", sentinel_absent: true,
   handed_record_hash: sha256:e3b0c442…}` (= `sha256("")`); draw 1 still builds a 341-char
   PROPERTY-level record. Zero model calls.
5. **The spend ledger reconciles.** `--spend`: recorded `$0.011529` (equal to the five records'
   own `cost_usd`, and to their raw `usage.cost`), reconciled `$0.003771` (draw 1's dead
   attempt 1, taken at the **largest observed** cold-solo cost as a conservative upper bound —
   never folded into a trajectory), effective **`$0.015300` = 1.09 %** of the `$1.40` stop-line,
   unreconciled attempts **0**.
6. **The hill ledger is one chain, 119 events.** 107 → 119 after 12 `CORRECTION` events (5
   EXP-012 phase-A runs + 7 EXP-011 solo runs, all with the same defect); `--verify` → `ok`. The
   null events are untouched: each correction references the event it corrects by `seq` + `hash`
   and carries the trajectory's own sha256.

## What the review changed about how this lab reads its own instruments

- **A recorded hash proves provenance only if it is re-derived.** The runner's own replay and the
  record's own copy of it are one statement; the gate now asks the **file**.
- **A null is not a missing field.** The ledger wrote `verdict: null` where a token existed, and
  nothing downstream ever noticed because the null was schema-valid. Faithfulness needs a test of
  its own (`--selftest` now pins both trajectory schemas).
- **A dead attempt is a budget event, not a discarded file.** Announcing an attempt before the key
  is read is what makes "the money is gone" visible to the machine that is supposed to stop it.
