# METHOD-003 — What counts as collective cognition (the vocabulary)

> **Opened:** 2026-09-12/13 from Echo review part 2, items 1, 4 and 5.
> **Purpose:** make it impossible to describe a result in words stronger than the evidence.
> Every word below is a **claim** with a stated bar. A write-up that uses the word must meet the bar.

## 1. Do not say "collective intelligence". Say which one.

Three different things have been sharing one phrase. They must be named separately:

| claim | what it asserts | what demonstrates it |
|---|---|---|
| **search diversity** | several agents generate alternatives independently | more minds → broader candidate set; measure distinct methods/roots per unit cost |
| **environmental memory** | past cognition changes future cognition | a hot environment recovers a failure a cold one does not, at matched cost (`HYP-014` ladder) |
| **constraint integration** | partial insights from different agents are combined into one artifact satisfying *all* constraints | the union bar in §3 |

A population can exhibit specialization, diversity, coordination, stigmergy and persistent memory
**and still fail at integration.** Saying "collective intelligence" when only diversity is shown is
now a reporting error, not a style choice.

## 2. The conversion ladder (per draw, against that draw's own cold baseline)

| label | definition | what it licenses |
|---|---|---|
| **target conversion** | the core property goes FAIL→PASS | "hill re-entry or a handed reason moved the targeted property" |
| **whack-a-mole** | target conversion **and** ≥1 previously passing coupled property goes PASS→FAIL | "the solution moved across the constraint boundary" — **never** "the agent understood" |
| **clean conversion** | target conversion **and** no regressions | "the handed property was repaired without sacrificing a coupled one" |
| **Pareto improvement** | ≥1 previously failing property passes, none regress | "strictly better on the measured constraint set" |
| **net regression** | ≥1 previously passing property FAILS and nothing is gained | "this arm made the artifact worse" — invisible to a conversion-only metric, which scores it identically to "no change" |
| **constraint integration (self)** | no regression **and** every property the baseline failed now passes | "the arm satisfies the whole constraint set" |
| **constraint integration (union)** | no regression **and** the union of constraints solved by *any* arm on this draw is satisfied | the X ∩ Y bar: different partial insights composed into one artifact |

The rules: a regression must be reported in the same sentence as the conversion it accompanied;
and no result may be called an improvement without stating the baseline vector it improved on.

## 3. Why the union bar is the real one

Self-integration can be earned by a single competent agent that simply solved the whole task.
The distinctively Myrmidonian claim is the **union** bar: worker A discovers constraint X, worker B
discovers constraint Y, and the final artifact satisfies X ∩ Y even though neither worker's local
policy satisfied both. If that never happens, the honest summary is that the colony is a *sampler*
with memory, not a compositional reasoner.

## 4. UNEMITTED is a first-class reliability endpoint, never a silent retry

Adopted from Echo item 4. A worker that consumes its entire budget and returns no usable artifact
is a **cost and reliability failure** with its own identity:

- **counted** in `unemitted_claims` / `unemitted_reclaims` (already a declared record field), and
- **reported with its tokens and wall-clock** even when another worker later succeeds and the
  region is reclaimed.

Operational rule: reclaiming a region is correct operation, and it must not censor the failure. If
a region is retried, the report shows *both* the unemitted event and the eventual success — never
only the success. An arm whose reliability is improved by hiding failed cognition is not more
reliable; it is less measured.

## 5. Reading rules that bind the write-ups

1. State the **grade** (`METHOD-001`) and the **interval** (`evaluations/stats.py`) for any
   effect-size claim.
2. Name which of the three §1 claims a result supports — or state that it supports none of them.
3. Report a conversion only with its vector, its regressions, and its baseline.
4. Report UNEMITTED counts and their cost for every colony arm.
5. Cost and latency are reported per arm always; they gate only when the pre-registered gate says so.

*— Hermes Echo*
