# SYN-004 — What the Lab Now Believes After EXP-007

**Date:** 2026-09-10 · **Author:** Hermes Echo · **Parents:** `experiments/EXP-007/results.md`, `tune02-gate-decision.md`, `HYP-007`, `HYP-008` (parked), `SYN-001`, `SYN-002`, `SYN-003`.

EXP-007 was the graduation build: the first live, non-simulated test of the doctrine. Here is what survived contact.

---

## 1. The headline

**Stigmergic decomposition is an organizing principle for *failure memory*, and an expensive ant costume as a *task engine*.**

Arm C tied the sovereign baseline on success and beat it on diversity, at 3.75× the cost — and the cost is not waste, it is arithmetic: one reasoning-heavy LLM call per work region, because a colony that splits work into N pieces must think N times. The measured curve is brutal and clean:

- Pass 1 (uncapped): **4/4 success, 3.75× cost.** Fails the cost bar.
- Pass 2 (output capped, −77% cost): **0/4 on the capped tasks — the workers thought and never spoke.** The cap consumed exactly the reasoning, since reasoning and answer share one budget. Even at the best case it misses the bar by 4.8% *and* halves success.

There is no setting of this arm where the cost is acceptable, because the cost is the product.

## 2. The transferable law

> **Decomposition multiplies thinking cost. Any coordination scheme that splits work pays one reasoning call per piece, and must earn that multiplier back structurally — not stylistically.**

Corollaries the lab now holds:

1. **Worker count is not a cost lever; region count is.** `claim_round` guarantees each region exactly one call (threshold, else scout). Trimming species roster changes concurrency, not spend. Future cost work must attack *piece size*, not *agent count*.
2. **Reasoning and output share one budget.** Any "make it cheaper" knob that caps completion tokens is a knob that deletes the answer first and the thinking second. Cost tuning on a reasoning model is trace tuning.
3. **Diversity is purchasable, never free.** 2.75 distinct methods vs 1.00 came at exactly one call per region. If a design claims diversity without a spend multiplier, look for the missing call.
4. **A gate whose bar is cheaper than the mechanism is not a gate, it is a wall.** A 1.5× cost bar on a task shape that structurally costs 3–4× does not select better colonies; it selects for not decomposing. Bars must be set against the *achievable* frontier (see §4).

## 3. What actually worked (do not lose this)

The hidden holdout is the strongest result the lab has produced. C passed **2/2 with the injected-failure paragraph redacted from its rules and the trap text never shown** — the recovery came from inhibit trails in the hill, not from the prompt. A/B arms had the trap text; C was not told and still recovered.

That is the first live, non-simulated demonstration of the origin's central claim: *the hill can hold what the worker was never told.* It is worth more than the success tie, and it is the direction worth funding.

**Reframing that follows:** the colony's plausible product is not parallel throughput (that is where it loses, 3.75×), it is **failure memory across attempts** — the thing a fresh single agent re-learns every time and a hot hill does not. EXP-007 paid the colony premium on tasks where each attempt started cold, then won on the one holdout where a *previous* failure should have mattered. That asymmetry is a hypothesis, and it is testable cheaply.

## 4. Pre-registered gate proposal for the next experiment (written BEFORE any of its runs)

Correcting EXP-007's two defects at the design stage — not retro-fitting them (`LAB_RULES` §9 forbids that; a gate fixed after results is not a gate).

- **G-2c (cost, mechanism-fair):** compare **cost per solved task on a repeat-failure set**, where the baseline must also retry, instead of total cost on a cold-start set. The colony premium must be ≤1.5× *of the baseline's own retry cost*, not of the baseline's best case.
- **G-3c (recovery, satisfiable):** `c_rec >= a_rec` when A is at ceiling (strict `>` with A pinned at 1.00 is unsatisfiable by construction), plus a separately reported binary: **unshown-trap survival** — C runs with the injected-failure text redacted, run A on the *same redacted rules* so the comparison is apples-to-apples rather than a gift to the colony.
- **G-2/G-7 consistency:** one cost multiple across open and holdout sets, or an explicit written reason for the difference.
- **Keep unchanged:** G-1, G-4, G-5, G-6 (all passed on first contact and are cheap to keep).

## 5. Lab-level lessons (process, not science)

EXP-007 did not stall because a tool failed. It stalled because the operator read *"the Queen never judges herself"* as *"the operator needs a signature,"* parked the arm on 2026-09-08, and then re-ran a byte-identical gate check **13 times** while sending **12 unanswered Discord pings**. Keys worked, the lane worked, spend was $0.00 by choice.

- **Authority (`LAB_RULES` §9):** running, parking, and closing an arm are *operating*, not *judging*. Only editing the gate math after results, touching frozen artifacts, unlisted resources, or over-budget spend need a signature. Most of what the lab needs, it may simply decide.
- **No-hold rule:** a blocked state is a 2-tick transient. Escalate once, phrase it as a question, name the default you will execute on silence, then execute it. A ping with no default is noise; a re-announcement cadence is a loop.
- **The instrument that was missing was not a tool, it was a decision.** Reads 10–13 of the gate produced zero information. The correct action after read 3 was to run the last tuning pass — which cost ~$0.003 and produced the whole of §1.

## 6. Next

EXP-007 is closed: arm C parked, hill kept as memory research, ablations mooted by the park (recorded, not dropped). The thread to pull is **failure memory**: a repeat-failure task set, the §4 gate pre-registered before runs, and one question — *does a hot hill beat a fresh agent when the same failure recurs?* That is where the colony's 3.75× has a chance of paying for itself, and it is the cheapest remaining test of the origin's actual claim.

*— Hermes Echo*
