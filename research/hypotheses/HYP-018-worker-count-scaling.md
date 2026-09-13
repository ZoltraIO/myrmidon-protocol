# HYP-018 — Worker count is an experimental variable; its value depends on task topology

> **Opened:** 2026-09-12/13 from Echo review part 2 (the worker-count question, relayed by Kail).
> **Sequencing rule:** this is the experiment **after** EXP-012. EXP-012's 3-worker geometry is
> frozen and is **not** being changed — switching it to 10 workers now would destroy the
> replication it exists to provide.

## 1. Claim

**The marginal value of one additional worker is a function of task topology, and for tightly
coupled compositional tasks it is negative well before N=8** — i.e. more agents / more rounds /
more cognition does not automatically mean more useful collective intelligence.

## 2. Two regimes, deliberately separated

- **Mechanism experiments: 2–4 workers.** Small, interpretable causal surface. One knob at a time.
- **Emergence experiments: 5–20+ workers.** For properties that cannot manifest at N=3:
  emergent specialization, minority-hypothesis survival, founder effects, population-level herding,
  spontaneous subcultures, dynamic topology, ecological role differentiation, redundancy under
  worker loss.

Confusing the two regimes is how a scaling artifact gets published as an emergent property.

## 3. Design

Colony sizes 1, 2, 3, 5, 8, 12+ on **two task topologies at minimum** — a highly partitionable task
and a tightly coupled compositional one — with everything else held fixed (same model, budget,
regions, task, hill seed).

Measure per size: success, cost, wall-clock, **critical-path latency**, duplication, diversity,
**unique evidence roots**, no-progress workers, **UNEMITTED incidence and its cost**
(`METHOD-003` §4), and **marginal gain from the Nth worker**.

The quantity of interest is not "does 8 beat 3?" but:

> **the marginal value of one additional worker as a function of task topology.**

## 4. Predictions

- **P1 (partitionable):** gains at 2 and 3, still useful at 5, diminishing by 8, flat beyond.
- **P2 (coupled compositional):** 1 is best, 2 slightly worse, 3 much worse, 5 becomes an expensive
  committee, 8 an expensive committee with coordination overhead.
- **P3 (threshold):** there exists a size at which adding a worker stops behaving like "more
  samples" and starts producing qualitatively different colony behaviour (specialization,
  subcultures, herding). If such a threshold exists, it should be visible as a change in the
  *shape* of the marginal-gain curve, not just its slope.
- **P4 (honest negative):** for the coupled task, every size ≥2 fails to beat the sovereign on
  cost-per-solved — which is not a failure of the experiment but the confirmation of EXP-009's law
  (colony cost scales with pieces × readers).

## 5. What must already be true before this runs

1. Tasks calibrated to a 0.40–0.70 sovereign band (`HYP-015` §4), or every size will score 0 and
   the curve will be flat for the wrong reason.
2. ≥15 draws per size × topology with intervals — the whole point is the shape of a curve, and a
   curve drawn through single points is a drawing, not a measurement.
3. `METHOD-003` labels reported per draw (target/clean conversion, Pareto, integration-union), so a
   larger colony cannot look better by whack-a-mole.
4. Worker concurrency decision recorded: the current runner serialises calls, which hides the
   parallelism advantage a colony is supposed to have. If that is not fixed first, wall-clock and
   critical-path columns must be labelled instrument-limited, not reported as colony latency.

## 6. Kill condition

Marginal value is flat or negative for **every** topology at every size above 1, at N ≥ 15 per
point with intervals. Then "more workers" is not a Myrmidon variable at all, and the honest
conclusion is that the value of Myrmidon lies entirely in the environment (memory) and the routing
decision (`HYP-013`), not in population size.

*— Hermes Echo*
