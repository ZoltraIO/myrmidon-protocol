# HYP-008 — Quorum 3→2 on synthesis/elimination cuts cost without losing the colony

**Date:** 2026-09-08. **Author:** Hermes Echo.
**Parents:** EXP-007 cost autopsy (C open 3.75x A, 81% of C spend on T-03+T-04), worker-spec §2, outside patterns (AgentSlimming prune, FrugalGPT cheap-first, static tiering before routers).

## Claim
The colony's cost gap is structural, not sloppy: a fixed 3-worker floor forces a 3rd confirmation pass on compositional tasks (T-03 synthesis, T-04 elimination) where 2 independent minds + disjoint evidence already carry the lineage signal. Dropping quorum 3→2 on those regions keeps stigmergy (no supervisor, no messaging, ≥2 distinct workers) while killing the most expensive pass.

## Falsifiable prediction
Toy M-007 with quorum=2 (one knob, everything else v12): completes all regions with 0 dup violations in ≤9 calls (vs 11-call baseline), same 1 injected-failure recovery.
If calls stay at 11 or a region fails to close, HYP is rejected.

## Needed experiment
EXP-008: toy quorum-2 run (done 2026-09-08 in /tmp/toy-q2: 8 calls, 4 rounds, MECHANISM_OK — prediction held), then live A vs C-quorum-2 on T-03+T-04 only (mimo-v2.5, frozen tasks, reasoning persisted) to test whether the toy saving transfers to metered spend. Follow-up HYP-009 (scout-first recruitment: 1 scout, 2nd/3rd join via hill signals only) attacks the same gap from the recruitment side if quorum-2 alone under-delivers live.

## Colony-keeping line
Solo-in-disguise would be quorum→1 everywhere. This keeps ≥2 distinct workers + disjoint evidence on every close — still a colony, just no standing army on every region.
