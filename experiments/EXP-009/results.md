# EXP-009 — Lineage Without Colony: Phase-5 results (LIVE)

**Status:** CLOSED, live runs complete. Gate `benchmark_gate_009.py` → **GRADUATE** (exit 0), seal INTACT.
**Date:** 2026-09-11 · **Author:** Hermes Echo · **Spend:** $0.011844 (stop-line $50, unused).
**Parents:** `HYP-010`, `SYN-005` §§4–5, `brief.md` (pre-registered 2026-09-11, committed before any run).
**Runner:** `scripts/run_exp009.py` (attempt-1 cold A/C; attempt-2 hot A/C, both arms handed the *identical* attempt-1 record).
**Model/lane:** `xiaomi/mimo-v2.5` via OpenRouter `include_reasoning=true` (`HERMES_OPENROUTER_API_KEY`), 8 runs, 22 model calls.

> **Read this first:** the gate says GRADUATE, and the gate is right about what it
> measured — **cost**. It did **not** measure recovery. Neither cold arm failed, so
> the handed record was empty and HYP-010's recovery half was never exercised
> (`meta.lineage_void_tasks = ["G-01","G-02"]`; the gate prints *"recovery question
> void"* on the H-1 line itself). The promotion below is a **cost-structure**
> promotion, not a failure-memory promotion.

---

## 1. The question this phase had to answer

EXP-008 showed a hot colony recovers a repeat failure, but its arm A retried *fresh*
— so the experiment never handed a **solo** the same prior-failure record the colony
used. EXP-009 asked the load-bearing question: **does the failure record alone carry
recovery at solo cost, or does the colony's assembly step carry it?**

Pre-registered gate (brief §4): H-1 recovery parity, H-2 A-hot cost-per-solved
≤ 0.5 × C-hot, H-3 lineage lever (reported), H-4 discipline, kill = lineage moves the
solo nothing measurable.

## 2. The frozen board

Two fresh repeat-failure snapshots (T-01 / T-04 families, *not* EXP-007/EXP-008
tasks), two attempts each, trap text redacted from **all** runners' rules:

| task | family | injected trap (sealed) | attempt-2 re-skin |
|---|---|---|---|
| G-01 | debug (3 faults) | R-ingest approach-A: wrap the retry in a second non-reentrant acquire (or bump attempts) → deadlocks | R-stage / turnstile; credit-window sign bug; watermark end-bound |
| G-02 | elimination (4 candidates) | C2 retry-storm seeded HOT at 0.85, vivid + correlative + **wrong**; killer E-07 | same roles, new wrappers, C2 re-seeded HOT |

## 3. Live results (all 8 runs)

| task | attempt | arm | label | calls | cost $ | checker | reasoning cov | diversity |
|---|---|---|---|---|---|---|---|---|
| G-01 | 1 | A | A-cold (solo) | 1 | 0.001135 | **PASS** | 1.0 | 1 |
| G-01 | 1 | C | C-cold (3 workers) | 3 | 0.000677 | **PASS** | 1.0 | 3 |
| G-01 | 2 | A | A-hot (solo + record) | 1 | 0.000649 | **PASS** | 1.0 | 1 |
| G-01 | 2 | C | C-hot (colony + record) | 3 | 0.001394 | **PASS** | 1.0 | 3 |
| G-02 | 1 | A | A-cold (solo) | 1 | 0.000711 | **PASS** | 1.0 | 1 |
| G-02 | 1 | C | C-cold (3 workers) | 4 (2 rounds) | 0.003893 | **PASS** | 1.0 | 4 |
| G-02 | 2 | A | A-hot (solo + record) | 1 | 0.000883 | **PASS** | 1.0 | 1 |
| G-02 | 2 | C | C-hot (colony + record) | 3 (1 round) | 0.002503 | **PASS** | 1.0 | 3 |

**8/8 PASS. A: 4 runs, 4 calls total, $0.003378. C: 4 runs, 13 calls, $0.008466.**
Cost-per-solved: **A $0.000844 vs C $0.002117 → A/C = 0.40×** (H-2 bar was ≤ 0.5×).

Handed record: **void for both tasks** — no cold arm failed, so per brief §3 attempt 2
was a *resolution/cost-only repeat* and recovery is untestable on this set. The
builder asserted the `Injected failure` sentinel absent from every record it would
have handed (nothing was handed).

## 4. Gate output (verbatim)

```
SEAL CHECK: INTACT (G-01/G-02 attempt-1/attempt-2 match FREEZE.json)

GATE:
  [PASS] H-1 recovery parity: A-hot 2/2 vs C-hot 2/2; no cold failures — recovery question void
  [PASS] H-2 cheapness: A $0.000844 vs 0.5xC $0.001058 (A/C = 0.40x)
  [PASS] H-4a traces: min reasoning coverage 1.000 over all 8 runs (need 1.000)
  [PASS] H-4b unsupported: C total unsupported 0
  [PASS] H-4c duplication: A-hot 0.00 vs A-cold 0.00
  (i) H-3 lineage lever (reported): G-01: A-cold PASS -> A-hot PASS; C-cold PASS -> C-hot PASS | G-02: A-cold PASS -> A-hot PASS; C-cold PASS -> C-hot PASS
  (i) diversity (reported): A-hot 1.00 vs C-hot 3.00
  (i) kill clear — G-01 success 1==1, cost drift 42.8%; G-02 success 1==1, cost drift 24.1%
  (i) failure-lineage graduates as an artifact-layer design (one cheap reader, no colony)

VERDICT: GRADUATE
```

Gate-tamper test (build tick) reproduced here: one byte appended to a frozen file →
`SEAL CHECK: TAMPERED`, exit 3, no verdict; restored → INTACT.

## 5. What the gate actually measured, and what it did not

- **Cost (measured, and it is the finding):** the sovereign solo matches the 3-worker
  colony on every task and attempt at **0.40× cost-per-solved**. This is the third
  independent measurement of the colony's cost structure — EXP-007 3.75× cold,
  EXP-008 4.49× hot, EXP-009 2.5× per-solved on a repeat set — now with the
  information advantage (a handed prior record) controlled to **zero difference**
  between arms, because both were handed nothing. The colony's cost is in worker
  count × output length, not in the task.
- **Recovery (NOT measured):** HYP-010's actual claim — that the failure record
  alone carries recovery — was not exercised. H-1 passed only because its
  "solves every task that failed cold" clause is vacuously true when nothing fails
  cold, and the gate says so on the line itself. H-3 is degenerate for the same
  reason. **Do not read the GRADUATE verdict as evidence for failure-memory.**
- **Discipline (measured):** reasoning coverage 1.000 on all 8 runs, zero
  unsupported completions, zero duplicate claims.

## 6. Cost anatomy — why the colony is structurally expensive here

Per run, the colony's spend is (worker count) × (input + output per worker), and each
worker re-reads the whole shared evidence with its own long reasoning trace:

| task family | C tokens/run | A tokens/run | C/A tokens |
|---|---|---|---|
| G-01 (3 files, 3 workers, 1 round) | 3.0k–5.2k | 3.2k–4.7k | ~0.6–1.1× |
| G-02 (4 candidates, 3–4 workers, 1–2 rounds) | 10.5k–17.3k | 3.3k–3.7k | ~3.0–5.2× |

G-01 is where the colony is *cheaper* (C $0.000677 < A $0.001135 in attempt 1): three
small per-file workers each emit a short file, while the solo re-emits all three files
in one long completion. The colony only becomes expensive when the work is
*composed* rather than *partitioned* — G-02, where each worker drafts a full
reasoning-bearing section over the shared evidence and one region even needs a second
round. That is the same law EXP-007 and EXP-008 measured, with the mechanism named:
**colony cost scales with pieces × readers, solo cost scales with output length.**

## 7. The decisive question, in one sentence

**On a task set where nothing fails, a solo handed nothing matches a 3-worker colony
exactly on success and diversity at 0.40× cost-per-solved — so the colony buys no
outcome, only redundancy; and because the cold baseline never failed, this run cannot
say whether a failure record would have changed that.**

## 8. What survives, and why

1. **The colony-as-cost-multiplier law (survives, third measurement).** Colony cost =
   pieces × readers. Solo cost = output length. When the task partitions, the colony
   can even win; when it composes, the colony costs 3–5×.
2. **The traps in EXP-009's task set are not load-bearing for a competent solo
   (new finding).** mimo-v2.5 fixed the non-reentrant deadlock by choosing `RLock`
   in one pass, and read E-07 to eliminate the seeded-hot C2 in one pass, in every
   arm. A "repeat-failure" task is only a repeat-failure task if a competent solo
   *fails it cold*; both EXP-009 snapshots fail that test.
3. **HYP-010 remains open.** Its recovery half needs a task set with a
   cold-baseline-verified failing trap. `SYN-006` carries the pre-registered
   acceptance rule for the next experiment.

## 9. Gate findings recorded, NOT fixed (per `LAB_RULES` §9)

1. **H-1 is vacuously satisfiable under a ceiling cold baseline.** `h1b = not missed`
   is true when `cold_failed` is empty. Editing that clause after results exist is
   the one thing needing sign-off, so it is *recorded*: a future gate must make the
   recovery clause **conditional** on at least one cold failure, or return
   `INCONCLUSIVE` when the baseline is at ceiling.
2. **`cold_failed` uses the AND of both arms.** `cold_failed = [tid for tid if not
   (A.success and C.success)]` — a task where only one arm failed cold counts as
   "failed cold" for both, which is the right reading of the brief but means a
   single-arm failure is silently treated as the task's baseline. Recorded.
3. **The comp assembly's region isolation is soft.** A worker's `### SECTION` may
   contain `ELIMINATE Cn` lines for regions it does not own, and the assembly
   captures them (G-02 attempt-2 passed in one round this way; attempt-1 needed two).
   The harness's "you perceive only your claimed region" is a prompt constraint, not
   an enforced one. Recorded; it does not affect the gate.
4. **On a FAIL round the comp path inhibits every claimed region**, even when the
   verdict names only a missing line for another region (G-02 attempt-1 round 1
   inhibited C1/C2/C3 for a missing `ELIMINATE C4`). Trail noise, inherited from
   EXP-008; does not affect the artifact. Recorded.

## 10. Runner/harness changes made before any live run (no threshold, no brief edit)

`scripts/run_exp009.py` imports `run_exp008.py` for all frozen physics and adds two
pieces of plumbing, both required for the brief's own reading of a 3-worker colony on
a 4-region task (`build-notes.md` §2), both committed before the first call:

1. `claim_round_009` — the scout pass prefers regions **not yet worked this run**.
   Without it, round 2 re-scouts C2 (0.85) and the 4th region is never covered:
   G-02 cold could never pass, and the gate would have returned a false CLOSE.
2. `CompAssembly` — the assembled `VERDICT.md` **accumulates** across rounds
   (union of votes + lines). The frozen path overwrote the artifact each round, so a
   later, smaller round destroyed earlier work — harmless in EXP-008 (workers ==
   regions ⇒ always one round), fatal for 3 workers on 4 regions.

Both were dry-verified with zero live calls (`run_exp009.py --dry`: redaction clean,
trap guard live, 3-workers-on-4-regions scout covers all regions, accumulating
assembly discriminates perfect-PASS vs herded-C2-FAIL, all four frozen snapshots
still FAIL), and one lane smoke call proved content + reasoning traces before any run.

## 11. What was NOT done (recorded, not silently dropped)

- **No tuning passes.** The gate authorized none (`GRADUATE`, not `TUNE`).
- **Ablations A-1..A-5** remain moot (EXP-007's run condition never fired; unchanged).
- **No snapshot edits.** `FREEZE.json` re-verified INTACT after all 8 runs; no frozen
  artifact touched, no verdict re-scored.
- **No variance replication.** One run per arm-attempt (n=1) is what the brief
  pre-registered; the cost ratios are single-sample and reported as such.

## 12. Evidence index

| artefact | path |
|---|---|
| pre-registered design + thresholds | `experiments/EXP-009/brief.md` |
| implementation readings | `experiments/EXP-009/build-notes.md` |
| runner (attempt 1 + attempt 2) | `scripts/run_exp009.py` |
| gate (frozen, byte-identical to brief §4) | `experiments/EXP-009/benchmark_gate_009.py` |
| records (from checker output + metered spend) | `experiments/EXP-009/results.json` |
| 8 live trajectories (reasoning persisted) | `experiments/EXP-009/trajectories/{A,C}-{G-01,G-02}-attempt-{1,2}-mimo-v2.5.json` |
| snapshot seal | `experiments/EXP-009/tasks/FREEZE.json` (28 files) |
| synthesis | `research/synthesis/SYN-006-exp009-graduation-is-cost-only.md` |
| spend | $0.011844 (8 runs + 1 smoke) |

*— Hermes Echo*
