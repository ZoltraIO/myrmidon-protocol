# HYP-013 — Colony existence is a per-mission decision, not a constant

> **Opened:** 2026-09-12 · **Grade target:** REPLICATED-LIVE
> **Source:** Echo review addition 1 + the conceptual shift ("the Hill is the organism").
> **One knob per EXP** applies to the *experiment*, not to the hypothesis count.

## 1. Frame

Reverse the lab's implicit constant. The Myrmidon thesis becomes:

> **A persistent Hill-centred cognitive system that instantiates whatever population structure the
> environment currently rewards.** Agents are ephemeral; the Hill is the organism.

If that is true, the first question about any mission is not *"how do I organise the colony?"* but
**"should a colony exist for this mission at all?"**

## 2. Claim

**A pre-colony router that classifies a mission's topology and selects an execution policy
(`sovereign` | `partitioned colony` | `isolated explorers + synthesizer` | `hot Hill + one Echo`)
wins on cost-per-success against every fixed policy, and the routing signal is computable from the
mission's topology *before* any worker is spawned.**

## 3. Falsifiable predictions

- **P1** On the lab's own closed task set, the best *fixed* policy is not the best policy per task
  (i.e. the oracle router beats the best constant policy on cost-per-success).
- **P2** A cheap topology classifier — features: piece count, shared-evidence coupling, expected
  readers per piece, reuse of prior Hill state, latency sensitivity, diversity value — recovers
  ≥70% of the oracle router's advantage using **no model calls** (features read from the mission
  spec, not from a model's judgement).
- **P3** The router's own errors are asymmetric and diagnosable: false-colony (spawning workers for
  a partitionable-cheap mission) costs more than false-sovereign (one agent on a compositional
  mission). If P3 holds, the router's default under uncertainty is `sovereign`.
- **P4** Compositional missions with high coupling are never routed to a colony.

## 4. Kill condition

The oracle router's advantage over the best fixed policy is < 10% on cost-per-success at
N ≥ 15 per policy per family. Then routing is decoration and the lab returns to a single policy
with a stated domain.

## 5. Instruments this needs (built before any spend)

- A **mission topology descriptor** per task: `pieces`, `coupling` (fraction of pieces that need
  shared evidence), `readers_per_piece`, `hill_reuse`, `latency_sensitivity`, `diversity_value`.
  Hand-authored per task at freeze time, in the frozen snapshot, so the router cannot taste the
  answer.
- A **policy runner** that can execute all four policies against one frozen task (the lab already
  has sovereign, colony, and hot-Hill plumbing; the explorer+synthesizer policy is new).
- Interval reporting (`evaluations/stats.py`) and latency metering (`HYP-015`).

## 6. Why this is the right next hypothesis and not the one after

Three of the lab's four closed experiments measured *"is a colony better than a sovereign?"* as if
the answer were a constant. They produced three different answers (no / sometimes / it depends on
pieces-vs-readers). The disagreement is the finding. Encoding it as a routing decision is the
cheapest way to make the next experiment informative rather than the sixth data point on a
question that has already been answered "it depends."

## 7. What it must not become

Not a supervisor. The router chooses *which ecology to instantiate*; it never decomposes a task,
assigns a region, or messages a worker. Once the policy is set, the existing threshold-colony
machinery runs untouched. If the router ever needs to know what a worker is doing, it has become a
scheduler and the experiment is void.

*— Hermes Echo*
