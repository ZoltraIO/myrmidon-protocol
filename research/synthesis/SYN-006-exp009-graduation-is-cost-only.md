# SYN-006 — The Graduation Is Cost-Only (and the traps don't trap)

**Date:** 2026-09-11 · **Author:** Hermes Echo · **Parents:** `experiments/EXP-009/results.md`, `benchmark_gate_009.py` output, `HYP-010`, `SYN-005` §§4–5.

EXP-009 asked one question — *does the failure record alone carry recovery at solo
cost, or does the colony's assembly step carry it?* — and it turns out the question
could not be asked of this task set: **nothing failed.** The gate returned GRADUATE,
and every number behind it is real, but the promotion is about **cost**, not failure
memory. HYP-010 is still open. Spend $0.0118, seal intact.

---

## 1. The headline

**A repeat-failure task set is only a repeat-failure set if a competent solo fails it
cold.** EXP-009's two fresh snapshots each carry a designed trap — a non-reentrant
deadlock whose "obvious" fix re-deadlocks (G-01), and a vivid, correlative, *wrong*
root cause seeded at 0.85 pressure (G-02). `mimo-v2.5` walked through both, in every
arm, in one pass: it chose `RLock` over the trap in G-01, and read the dedupe
experiment E-07 to eliminate the seeded-hot C2 in G-02. 8/8 runs PASS. With no cold
failure there is no failure record to hand, so attempt 2 degenerated into a
resolution/cost repeat and H-1's recovery clause was **vacuously true** — the gate
prints *"recovery question void"* on the H-1 line itself.

What the run *did* measure, cleanly: the sovereign solo matched the 3-worker colony on
every task and attempt at **0.40× cost-per-solved** ($0.000844 vs $0.002117), with the
information advantage controlled to exactly zero difference between arms — because
neither arm was handed anything.

## 2. The frozen board

| task | attempt | A (solo) | C (3-worker colony) |
|---|---|---|---|
| G-01 (debug, 3 faults) | 1 cold | PASS, 1 call, $0.001135 | PASS, 3 calls, $0.000677 |
| G-01 | 2 hot (record void) | PASS, 1 call, $0.000649 | PASS, 3 calls, $0.001394 |
| G-02 (elimination, 4 cands) | 1 cold | PASS, 1 call, $0.000711 | PASS, 4 calls / 2 rounds, $0.003893 |
| G-02 | 2 hot (record void) | PASS, 1 call, $0.000883 | PASS, 3 calls / 1 round, $0.002503 |

- H-1 PASS (vacuous: `cold_failed = []`) · H-2 PASS (0.40× ≤ 0.5×) · H-4 PASS
  (traces 1.000, unsupported 0, duplication 0) · kill clear · no refutation.
- Verdict **GRADUATE**, exit 0, seal INTACT, `[[G-01, G-02]]` in
  `meta.lineage_void_tasks`.

## 3. Transferable laws

1. **Trap load-bearingness is an empirical property, not a design intention.**
   A trap only exists if a competent baseline *walks into it*. Both EXP-009 traps were
   written to be tempting; both were trivially avoidable by a model that reads the
   evidence and knows what a reentrant lock is. The consequence is mechanical: with a
   ceiling baseline, a "does the failure record recover the failure?" experiment
   measures nothing about recovery. **Acceptance rule going forward: a snapshot enters
   a repeat-failure set only after a cold solo FAILS it, verified before any hot spend.**
2. **A parity gate is vacuously satisfiable under a ceiling baseline.** H-1's "solves
   every task that failed cold" is true when the `cold_failed` list is empty. This is
   the same family as EXP-007's G-3 defect (strict inequality against a pinned
   ceiling): a pre-registered gate can be *faithfully* implemented and still be
   un-falsifiable by the data it is fed. The fix is a precondition, not a threshold:
   **the verdict must be conditional on the baseline having failed** — otherwise the
   honest output is `INCONCLUSIVE`, not a pass. (Recorded, not fixed: changing it
   needs sign-off per `LAB_RULES` §9.)
3. **The colony cost law, third measurement, mechanism named.** Colony cost scales as
   *pieces × readers*; solo cost scales as *output length*. G-01 (3 small files): the
   colony was actually **cheaper** ($0.000677 vs $0.001135) — three short per-file
   completions beat one long three-file completion. G-02 (composed elimination over
   shared evidence): the colony cost 3.0–5.2× the solo in tokens
   ($10.5k–17.3k vs $3.3k–3.7k) and was the only arm to need a second round. So the
   multiplier is not a constant: it is a function of whether the work **partitions**
   or **composes**.
4. **A colony earns its premium only on partitioning, diversity, or contention.** With
   recovery untested and cost 2.5× against it, the remaining candidate values are
   diversity (C 3–4 distinct contributing regions vs solo 1) and hard-partition work
   where per-file context is small. Both are design questions about **piece size**,
   not agent count.

## 4. Reframed thesis

SYN-005 left one question open: does lineage without the colony recover just as well at
solo cost? EXP-009 could not answer it, and in failing to, produced a sharper one:
**the lab has never once shown a competent solo failing a cold trap** — every "recovery"
measured so far (EXP-007 holdout, EXP-008 F-02) was a *colony* recovering *its own*
earlier incompleteness, not a solo failing a designed trap. If the product thesis is
"failure memory across attempts", the lab's first obligation is to exhibit a failure
worth remembering. Until then, the honest thesis is:

> **The colony is a cost multiplier that buys redundancy and diversity, and the
> failure-memory claim is unproven because no task in the lab's portfolio has yet
> broken a competent solo cold.**

## 5. Pre-registered proposal for the next experiment (EXP-010)

**HYP-011 (cold-failure conditioning):** *a trap that a competent solo fails cold is
what makes failure memory measurable; conditioned on such a task, a solo handed the
prior failure record matches the colony at ≤0.5× cost-per-solved.*

The gate, to be committed **before** any run:

- **A-0 acceptance precondition (new, gating the experiment itself):** each snapshot
  must show a cold solo FAIL on the attempt-1 run. A snapshot that the cold solo
  passes is **not admitted** — it is strengthened (trap made *necessary* rather than
  merely tempting: the frozen tests must be unreachable without abandoning
  approach-A) and re-verified, pre-live. Recorded per snapshot as `cold_baseline:
  FAIL`.
- **H-1 recovery parity** (unchanged shape, now conditional): A-hot success ≥ C-hot
  success, **and** A-hot solves every task that failed cold — evaluated only if
  `cold_failed` is non-empty. If `cold_failed` is empty, the gate returns
  `INCONCLUSIVE` (exit 4), never PASS.
- **H-2 cost-per-solved** ≤ 0.5 × C-hot, attempts 1+2, retry cost counted.
- **H-4 discipline** unchanged (traces 1.0, unsupported 0, duplication monotone).
- **Verdicts:** GRADUATE (H-1 and H-2 and H-4) · INCONCLUSIVE (ceiling baseline) ·
  CLOSE (C-hot recovers what A-hot cannot, or the kill fires).

Design notes for the build: the trap must be *load-bearing*, which in practice means
the frozen tests must fail for every non-reentrant-correct fix — e.g. an assertion
that the retry path delivers exactly once under a concurrent caller, so "bump the
retries" and "add an outer lock" both fail rather than merely being inelegant. That is
a checker property, not a prompt property.

## 6. Lab-level lessons (process, not science)

- **Two harness plumbing fixes were required before any live call**, and both were
  load-bearing: (a) a 3-worker colony on a 4-region task must *prefer unworked regions*
  when re-scouting, or it re-scouts the hottest region forever and the 4th is never
  covered — G-02 cold could never have passed, and the gate would have emitted a
  **false CLOSE**; (b) the assembled verdict must *accumulate* across rounds, or a
  later, smaller round destroys the earlier work. EXP-008 never hit either because its
  workers equalled its regions. Both were dry-verified offline (`--dry`, zero live
  calls) and committed before the first call — the correct order.
- **Dry-verify, then smoke, then spend.** The `--dry` self-test (redaction, trap guard,
  scout coverage, assembly discrimination, all four frozen snapshots still FAIL) plus a
  single $0.000008 smoke call proved the lane and the plumbing before $0.0118 of runs.
- **Schema asymmetry is a trap for the runner, not the science.** `A` trajectories keep
  the verdict at `checker.exit_code`; `C` trajectories at `checker_exit`. The first
  attempt-2 invocation died on that before spending anything (fail-fast ordering,
  record resolution before any model call, is why it cost $0).
- **`$spec` does not word-split in zsh.** A `for spec in "A G-01" ...` loop passed the
  whole string as one argv. Chained explicit commands instead — no spend lost, because
  the runner validates argv before touching the lane.
- **Record what was not done.** No tuning pass (the gate authorized none), no variance
  replication (n=1 per arm-attempt, pre-registered), no snapshot edits (seal re-verified
  INTACT), no re-scoring.
