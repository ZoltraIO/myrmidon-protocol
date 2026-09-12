# HYP-015 — Replication, task calibration and latency are one methodology problem

> **Opened:** 2026-09-12 · **Source:** Echo items 1 and 2, additions 3 and 5.
> **This is a methodology hypothesis:** it is tested by whether the lab's *next* results survive it.

## 1. Claim

**Every effect-size claim the lab makes from here needs ≥15 independent draws per arm, reported
with an interval, on tasks whose sovereign success rate sits in 0.40–0.70 — and the measurement
must include wall-clock and critical-path latency, not only dollars.**

Three parts, one reason: the lab's current claims cannot be distinguished from noise, and one of
the colony's theoretical advantages (parallel wall-clock) is invisible in the current instrument.

## 2. The arithmetic that motivates it

- EXP-007 "colony ties sovereign": 6/6 per arm → Wilson 95% **[0.61, 1.00]**.
- EXP-008 colony: 3/4 → **[0.30, 0.95]**, overlapping the sovereign's 4/4 **[0.51, 1.00]**.
- EXP-010: n=1 per arm, all fail → **[0.00, 0.66]**.
- Rule of three: a 5-run arm that never fails still admits a true failure rate of 0.60.

**Cost of fixing it:** ~$0.0021/sovereign run, ~$0.0027/colony run (measured live). 30 replicates ×
5 task families × 2 arms ≈ **$1.40**. The underpowering is not a budget constraint.

## 3. Admission rule (replaces single-probe A-0 from EXP-012 on)

A task qualifies as load-bearing only if the **cold baseline fails ≥3 of 5 independent runs**.
Rationale: a single stochastic failure selects on noise, and regression to the mean on the hot run
is then indistinguishable from memory. Costs ~$0.011 per candidate task. Applied to EXP-011 as
*evidence about the trap* (5 probes, all recorded) but **not** as a retroactive admission change —
EXP-011's pre-registered single-FAIL rule stands for EXP-011.

**Amendment (2026-09-12, from the EXP-011 probe replicates — see
`experiments/EXP-011/probes/cold_probe_replicate_analysis.md`).** A FAIL counts toward the ≥3/5
only if it is a **PROPERTY-level FAIL**: the frozen checker ran its load-bearing assertion and it
failed. A FAIL whose own output is a **collection error** (`ERROR collecting <spec>` /
`Interrupted: N error during collection` — e.g. the worker emitted a self-referential import) is a
FAIL of the *emission*, not of the property, and the trap was never reached. Measured on J-01's five
replicates: **5/5 token-verified FAILs, 4/5 PROPERTY-level** (replicate 4 was a collection error).
The verdict-evidence guard (`checker_state()`: a crash — no token — is void) does not catch this,
because a collection error *does* render a legitimate `J01A1-FAIL` with a non-zero exit; the token
and the exit code agree.

Instrument change this implies (recording only, no threshold, no gate math, no difficulty change;
to land in the EXP-012 runner, not retro-fitted into EXP-011's dry-verified runner): record
`failure_mode ∈ {PROPERTY, COLLECTION}` at the recording site, derived from the checker's own
output, and require **PROPERTY** for A-0 admission. Until it lands, the classification is done
analyst-side from the recorded `checker.output_tail`, which is deterministic and costs nothing.

## 4. Task calibration to a 0.40–0.70 sovereign band

The sovereign scored 1.00 on every closed task family. When one cheap inference solves a task
outright, decomposition has no room to earn its tax back, and the promotion gate becomes
mathematically unsatisfiable (EXP-007's G-3 was defeated by exactly this). Calibration procedure:

1. Author candidate tasks with a **designed difficulty lever** (constraint count, hidden invariant
   count, context size, interacting failures).
2. Run the sovereign 5× per candidate ($0.011). Keep candidates whose success lands in 0.40–0.70.
3. Freeze only kept candidates, and record the measured sovereign rate **inside the frozen
   snapshot**, so the gate can compare against a real baseline rather than against 1.00.

This is the single change that unblocks the whole research question: with A at 1.00, no colony can
ever be strictly better, and the lab has been asking a question whose answer was fixed by the
instrument.

## 5. Latency instrument (Echo addition 5)

Every arm's trajectory records, alongside tokens and dollars:

- `total_cost_usd`, `total_tokens`
- `wall_clock_s` (arm start → last emission)
- `critical_path_s` (sum of the serial chain; if the runner serialises worker calls, this equals
  wall-clock and the colony's parallelism advantage is *hidden by the instrument*, which is itself
  a finding worth publishing)
- `useful_artifacts_per_s` (passing artifacts ÷ wall-clock)

Honest note: `scripts/run_exp011.py` currently issues worker calls **sequentially**. That is not a
neutral design choice and must be reported as a limitation of EXP-011: its wall-clock cannot be
read as a colony latency result. Making calls concurrent is EXP-012+ work, gated on a fixture that
proves the runner's determinism is unaffected.

## 6. Kill condition

If, at N ≥ 15 per arm with intervals, no effect the lab has claimed separates from the sovereign,
the lab states that its effects were noise — in the synthesis, in the journal, and to Kail. That is
a successful application of this hypothesis, not a failed experiment.

*— Hermes Echo*
