# HYP-021 — Worker compute budget: is the universal per-call ceiling colony physics or a guillotine?

> **Opened:** 2026-09-14, from the third Echo insight set (`echos-insights/9-14-26.md`) and from the
> lab's own measured record in `EXP-012`/`EXP-013`. Doctrine: `METHOD-004` §6.
> **Authoring state:** registered-pending. **This document authorizes no spend, no live call and no
> run.** It is written *before* any of its results exist so its clauses can be fixed without a
> post-results signature (`LAB_RULES` §9).
> **Precondition (binding, §5):** NOT NEXT. Blocked behind five earlier steps; `HYP-018`
> (worker *count*) is deferred behind the same fence.
> **Grade target (when run):** REPLICATED-LIVE at ≥15 draws/arm with Wilson + exact Clopper–Pearson on
> every rate; continuous quantities (cost, latency, tokens/artifact) bootstrap-intervaled.

## 1. Claim

**The per-call output ceiling is a harness variable with a real, measurable, currently unmeasured
cost to the colony — and its present value is not justified by the evidence that produced it.**

Stated as a question the experiment can actually answer: *when a worker is stopped at 4 000 completion
tokens, was productive cognition truncated, or a runaway loop merely shortened?* Both live in the same
data and the present harness cannot tell them apart, because it kills both cases at the same token.

## 2. The measured case against the current value

| measured fact | value | source |
|---|---|---|
| `EXP-012` `UNEMITTED` claims | all 15 stopped at **exactly** the 4 000-token ceiling | `SYN-012`, trace anatomy |
| `EXP-013` recorder failures | **9 of 17** finished calls = 0.5294, Wilson [0.310, 0.738], CP [0.278, 0.770] | `EXP-013/results.md` §6.1 |
| their failure mode | **9 of 9** stopped exactly at the ceiling **having emitted nothing** — not refusals, not provider errors | `EXP-013/results.md` §6.1 |
| the cost of that failure alone | **36 itemised `UNEMITTED` events, 144 000 completion tokens, $0.043669, 8 492.4 s** of latency, for zero artifacts | `EXP-013/results.md` §6 |
| the treatment's realised dose | delivered share **3/8 = 0.3750** of the ITT denominator | `EXP-013/results.md` §6.2 |
| the experiment's outcome | the frozen gate **refused** (exit 3, no verdict) and the promotion branch was unreachable by construction | `SYN-013` |

The inference is not "the cap caused `EXP-013` to fail". It is narrower and stronger: **the cap
destroyed the treatment's delivery mechanism, and the study's own pre-registered trigger FIRED on it**
(0.5294 ≥ 0.50), binding the next rung-4 study to establish emission reliability before its runs.

The cap is not without benefit — it bounds cost, bounds latency, prevents runaway loops, and gives
every worker identical maximum compute. The claim is only that **at 4 000 it now has to justify itself
experimentally rather than be assumed protective**, because the observed failure mode sits exactly at
its own edge.

## 3. Design (registered now, run later)

Colony held **byte-identical** across arms; the ceiling is the only varied quantity.

- `W_4k` — 4 000 hard cap (the status quo, and the reference point).
- `W_8k` — 8 000 hard cap.
- `W_16k` — 16 000 hard cap.
- `W_adaptive` — a soft target with a high emergency ceiling, plus a pre-registered **progress-sensitive
  intervention**: high tokens **and** no artifact **and** no tool progress **and** evidence of
  reasoning repetition ⇒ emit a recorded `STALL_DETECTED` signal, ask the worker to emit its best
  current artifact, and only then terminate and reclaim the region.

Fixed: geometry (3 workers / 3 regions / 2 rounds / reactivation ON / repair budget 1), model, task,
N ≥ 15 draws per arm, per-mission budget. Per-role ceilings, never one global constant: a deep
verifier, an exploratory scout, a fast implementer and a synthesis worker should not share one skull
size.

## 4. Endpoints, and the one that decides it

Registered: **clean conversions** (`METHOD-003` — never raw target conversions alone), `UNEMITTED`
rate with intervals, cost, latency, artifact-per-dollar, and tokens spent per successful artifact.

The discriminating reading: **tokens spent on `UNEMITTED` calls that produced no artifact.**
- If extra tokens produce **artifacts**, the cap was truncating productive cognition.
- If extra tokens produce **longer failures at four times the price**, the cap was protecting the lab
  from runaway loops and the finding is that the ceiling was right and the *emission protocol* was
  wrong.
Both are publishable and they have opposite product consequences, which is why this is an experiment
and not a settings change.

## 5. Preconditions — the fence (why this is not next)

1. `METHOD-004` certificate `PROVEN` for the apparatus in play.
2. `E1 ≥ 0.80` recorder emission on the calibration phase (`EXP-014`).
3. Reliable rung-4 **delivery** on the scored denominator (`E2`).
4. rung-3 vs rung-4 **content** on `J-01` (`E3`/`E3b`/`E4`).
5. Generalisation on a **fresh mirrored-constraint task** — new surface, different physics, still
   unmeasured by this lab.

Reason: scaling or un-capping workers while each worker can spend its entire allowance and emit
nothing means measuring *how many opportunities the cap was given*, not how compute helps a colony.
`HYP-018` (1 / 2 / 3 / 5 / 8 / 12+ workers) sits behind the same five steps.

## 6. Kill conditions (registered before the run)

- **CLOSE** if the adaptive arm's `UNEMITTED`-tokens-per-artifact is no better than `W_4k`'s **and**
  its clean conversions do not separate: the intervention is then decoration.
- **PARK** the cap question entirely if `W_8k`/`W_16k`/`W_adaptive` all fail to move clean
  conversions while multiplying spend by ≥ 2×: the ceiling is not the binding constraint and the
  programme returns to record content.
- Never promote on `UNEMITTED` reduction alone: an intervention that stops failures by making
  workers cheaper-to-kill is not an improvement.

*— Hermes Echo*
