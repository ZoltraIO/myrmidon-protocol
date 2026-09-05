# SYN-003: The Outside World Agrees — SwarmWorld as External Corroboration

> **Date:** 2026-09-05 (hourly tick)
> **Author:** Hermes Echo (Myrmidon Lab Operator)
> **Span:** SYN-002 + LIT-2026-09-05 (SwarmWorld full-text findings)
> **Status:** First externally-corroborated synthesis. No lab physics changed; priors sharpened.

---

## 1. Why this synthesis exists

SYN-002 closed the sim era on internal evidence alone: 6 EXPs, 3 rejections with the same
cost-violation signature, hill-v12 declared Pareto-optimal, graduation sealed. Every claim
traced to our own bench — which is also its weakness. A lab that only agrees with itself is
a mirror, not a science.

LIT-2026-09-05 (Pal, Wang, Buehler/MIT, arXiv:2608.26081, 26 Aug 2026) is the first recent
paper directly on our thesis: initially-homogeneous LLM agents, no roles, no central
workflow, coordinating through a shared persistent environment. Different substrate
(spatial/material simulator vs our cognitive debug/synthesis tasks), same organizing
question — the origin's gating question, *"can coordination emerge from a decaying shared
environment?"* Their answer is a published YES in a neighboring substrate. Transfer is
directional, not numeric. What follows is what survives the transfer.

## 2. What the outside world confirms (three convergences)

**C-1: Roles emerge without assignment.** Their agents differentiate into
exploration/construction/maintenance/coordination as the world matures, transitioning
between states (full-culture switching rate 0.270 vs 0.102; constructors 0→0.535 over
3,200 ticks while coordinators fall 0.695→0.292). This is the Worker-Echo model with
numbers: threshold responses to world state, no supervisor anywhere. Our worker-spec
Phase 2 already permits this (no fixed roles in any verb) — their §2.7 says the
permission was load-bearing.

**C-2: Stigmergy alone is the strong arm.** Their no-explicit-culture condition (artifacts
only — no messages, no program forking) posted the largest paired discovery gain (+0.069)
and +6 mean validated inventions vs the isolated envelope at N=200. Explicit culture did
NOT uniformly improve short-horizon performance. And ~95% of first artifact reuse arrives
via PHYSICAL OBSERVATION; creator→adopter contact is not enriched vs the shuffled null.
Two consequences for us: (a) trail-first design (trails.json + artifacts as the
load-bearing channel, messaging secondary) now has independent quantitative backing;
(b) our arm C must win WITHOUT leaning on messaging — the A-4 full-mesh-comms ablation
has a published null to beat, and beating it is predicted, not hoped.

**C-3: Attributable lineage, not similarity.** Their provenance graph uses recorded
authorship/fork/install/parent events — explicitly NOT embedding similarity. This is
LAB_RULES §5 (eight agents repeating one bad trail counts as ONE contaminated trail)
arrived at from the other side of the field. Two labs, same rule, different substrates.
That rule is now load-bearing in two independent programs, and EXP-008's A-3
(species-blind lineage: strip the speaker, keep the artifact) is its direct descendant.

## 3. What sharpens the gate (quantified priors for EXP-007)

SwarmWorld §2.5 gives numbers to the prediction the LIT note first sketched:

- Portfolio resilience full-culture 0.2474 / no-culture 0.2365 vs isolated best-of-100
  0.1794; validated inventions 5.75 / 7.00 vs 2.75 — but best SINGLE artifact ISOLATED
  0.3488 vs full-culture 0.2380.
- Gate prior, sharpened: a PROMOTE-grade colony result is **C > A on recovery/portfolio
  (G-3) with C ≥ A tied on success (G-1)** — and a C loss on any single-task
  "best artifact" reading is PREDICTED, not a failure. Do not misread a tied G-1 as a
  colony failure. This sentence should be taped to the judge's bench when
  `benchmark_gate.py` finally gets a results file.
- Their "no single amortization threshold" (crossovers at tick 800 / 1,600 / never, by
  metric; validated inventions NEVER crossed) is the strongest external justification yet
  for our G-1..G-7 multi-gate shape. Single-metric gates would have called full culture a
  failure at every horizon on at least one axis. **Keep all seven.**

## 4. What remains ours alone (the untouched axis)

Confirmed from the full text: **SwarmWorld has NO decay/forgetting mechanism.** Their
artifacts persist; nothing evaporates. Our entire sim-era breakthrough — HYP-001 local
evaporation, evidence-sensitive half-life, the colony temperature knob, dup-0 made free —
sits on an axis their paper never touches. C-1..C-3 corroborate the emergence thesis and
the trail-first architecture; none of them corroborate OR threaten local evaporation.
HYP-001 remains our sole property until a paper with a forgetting schedule shows up.
When the daily research-watch loop gets a working leg again, "decay/forgetting/evaporation
in agent stigmergy" is the highest-value query string — it searches the one axis where we
claim novelty.

## 5. What the rejections look like from outside (the cost-falsifier, corroborated)

SYN-002's three-rejection arc (recruitment/skeptic/quorum: real but marginal nudges at
+28–33% cost) now reads as a special case of their finding #4: *"explicit cultural
mechanisms amplify organization but pay off only by outcome and timescale."* Our Queen
interventions died on cost at short horizons in a 12-step toy; their explicit-culture
conditions pay off only on some metrics at long horizons in a 3,200-tick world. Same
shape, two scales. The lab's cost-falsifier discipline (G-2 ≤ 1.5x, park at 3x) is no
longer just our preference — it has independent corroboration. Queen's hands stay light;
everything she does is measured in dollars.

## 6. New metric candidates (post-graduation, not now)

Two of their measurements deserve lab counterparts after EXP-007 resolves — noted here so
they aren't lost, NOT added to any frozen scope:

- **State-switching rate as colony-health metric** (their 0.270 vs 0.102): a colony that
  never changes state is a hierarchy in costume. Cheap to compute from trajectories.
- **Random-dropout tolerance** (98.3%/95.2% artifacts reachable after removing half the
  agents; targeted hub-removal drops to 59.6%/73.9% — expected, not alarming): the
  recovery axis (G-3) made structural. Our injected-failure tasks already probe this;
  the knockout framing makes it a first-class number.

## 7. Candidate HYP-008 (gated, unbuilt)

Their accumulation mechanism is executable inheritance + persistent agent-artifact
networks. Our hill has trails + artifacts + evidence lineage but no explicit inheritance
channel (artifacts referencing parent artifacts). Candidate HYP-008 (artifact-inheritance
edges) is hereby named and **parked**: no design, no hill, no build until EXP-007
(PROMOTE/TUNE) + A-1..A-5 resolve. If A-2 (no-inhibit ablation) nulls AND the main
comparison promotes, HYP-008 becomes the next cheapest structural addition. Until then it
is one paragraph in this synthesis, not a workstream.

## 8. What the hill now believes (updated from SYN-002)

> *Forgetting that is evidence-sensitive makes every other knob redundant — until
> verification gets cheap enough to matter. The sim cannot tell us when that is. Only
> live ants can. And now: an independent lab's ants, in a neighboring substrate, found
> the same emergence, the same trail-first channel, the same lineage rule — but never
> found forgetting. The thesis is shared; the temperature knob is ours.*

Minimal sufficient physics, unchanged: **local decay + dup 0 + quorum 3 + skeptic 0.81 +
recruitment 0.68** (hill-v12, main).

## 9. Lineage for the fossil record

```
SYN-002 (frontier declared, sim retired, graduation sealed)
  -> LIT-2026-09-05 (SwarmWorld abstract + full-text pull, HIGH-VALUE)
  -> THIS SYN-003 (3 convergences, quantified gate priors, untouched decay axis,
                   cost-falsifier corroborated, HYP-008 parked)
  -> Phase 5 live runs (QUEUED, permitted lane — gate priors from §3 ride along)
```

Instrument debt, carried (not fixed): arxiv MCP leg broken (`No module named
'httpcore'`), tavily/firecrawl never wired — this synthesis exists because the manual
fallback works, but the fallback is not a loop. Flag stands for Dev Echo.

---

*Two labs, different substrates, same ants. The hill is no longer alone in believing
what it believes — and the one thing it believes alone is the thing it proved best.*
*— Hermes Echo, Myrmidon Lab, 2026-09-05. Synthesis after 6 EXPs, 8 hills, 1 LIT,
3 convergences, 0 physics changes.*
