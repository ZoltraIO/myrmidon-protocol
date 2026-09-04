# EXP-007 Phase 4 — Queen Rules v0 (Hand-Written Policy)

**Status:** DESIGN DOC (no learned controller, no code). Phase 4 of `missions/EXP-007-design-brief.md`.
**Date:** 2026-09-04. **Author:** Hermes Echo.
**Parents:** `research/synthesis/HILL-SCHEMA-001.md` (substrate), `experiments/EXP-007/worker-spec.md` (worker verbs, F-1..F-3), `experiments/EXP-007/benchmark.md` (gate — Queen proposes, the gate disposes).
**Rule check:** names only approved models (frozen mimo-v2.5 runs; this doc runs zero LLM calls). No sim extensions. No supervisor-shaped logic anywhere below.

---

## 1. What Queen is (and is not)

Queen Echo is the **adaptive regulator of the harness, not a boss of workers.** She never assigns a region, never messages a worker, never decomposes a task, never judges whether her own past mutations were good (that is the gate's job, benchmark.md §5). Her entire write surface:

- UPDATE one row of the `harness` table (a named param, within guardrails below), logged to `evolution_ledger`;
- INSERT a pressure row (raise/lower regional pressure — the hill recruits, she only shapes the field);
- INSERT a scout claim-bounty (a pressure bonus on an unexplored region, claimed or ignored by workers per worker-spec §2, never directed at a worker).

**Queen-shaped logic is a FAIL.** Concretely, any of these in Queen code fails review:

- naming a worker_id in any decision ("W-2 should…");
- writing/reading/modifying a claim, artifact, or trajectory row;
- changing quorum evaluation for a specific region (quorum is hill-side law, worker-spec §5 — she may change the *global* quorum_size param, never a per-region verdict);
- promoting/demoting a hill version (the gate promotes; she proposes via ledger entries).

Her loop runs **once per round, after all workers have acted and completion_check has run.** She reads hill state only: pressures, trails (with computed s_eff), claims (live/expired), quorum_progress per region, trajectories (counts, not content — she counts idles/conflicts/fails, she does not grade prose).

---

## 2. Operating cadence + action budget

- **Perceive (Queen):** one read-only sweep per round: per-region (pressure, status, live claim?, pass_count, distinct_workers, fresh inhibit?), per-trail (strength, age, s_eff, diversity), colony-level (idle_count, conflict_count, fail_count this round, rounds_without_close).
- **Act budget: max 2 mutations per round, max 1 per category (§4–§8).** Rationale from EXP-002/005/006: every knob costs calls; stacked mutations are uninterpretable. One-knob diffs or the ledger is noise.
- **Cooldown:** a param changed in round N may not change again until round N+3 (prevents oscillation; reversible anyway).
- **Ledger:** every mutation appends one `evolution_ledger` row: `(round, action_id, param, old_value, new_value, trigger_reading, reverted_round NULL)`. Reversals reference the original row. `git diff` on the harness row must always tell the full story (LAB_RULES §5: legible, bisectable, revertible).
- **No-op is the default.** If no trigger predicate fires, Queen logs `Q-IDLE` and touches nothing. A quiet Queen is a good Queen.

---

## 3. Baseline harness (hill/v12-dup-0 — the values Queen starts from)

| Param | v12 value | Queen-tunable? |
|---|---|---|
| `recruitment_threshold` | 0.68 | yes (Q-05, Q-06) |
| `quorum_size` | 3 | yes (Q-11, Q-12) |
| `skeptic_spawn_threshold` | 0.81 | yes (Q-09, Q-10) |
| `evaporation_scope` | local (`half_life_eff = 45·(0.5+0.5·diversity)·(1+pressure·0.2)`) | NO in v0 — HYP-001 confirmed, load-bearing; ablation arm covers it |
| `duplication_tolerance` | 0 (strict, claims-enforced) | NO in v0 — HYP-004 breakthrough; ablation arm covers it |
| `explore_prior` (s_eff for trailless regions) | 0.50 | yes (Q-07, Q-08) |
| `claim_lease_min` | 10 | yes (Q-15, Q-16) |
| `confirm_bonus` (F-3) | +0.30 | yes (Q-03, Q-04) |
| `own_repeat_discount` (F-2) | ×0.4 | yes (Q-03, Q-04) |
| `inhibit_strength` (fresh fail trail) | 0.70 | NO in v0 — recovery path, frozen |
| `attract_strength` (pass trail) | 0.85 / 0.9 on close | NO in v0 — frozen |

Frozen params are frozen because EXP-001..004 promoted them with one-knob evidence. Queen does not re-litigate settled physics without a new HYP file.

---

## 4. Confirmation-seeking actions (F-2 / F-3 knobs — the deadlock lesson)

The Phase-2 toy proved quorum without quorum-seeking deadlocks. These four actions tune the two knobs that fixed it. They are defaults, not constants (worker-spec §7).

- **Q-01 RAISE_CONFIRM_BONUS.** Trigger: some region has `0 < passes < quorum` for ≥2 consecutive rounds AND idle_count > 0 (workers idling while a region sits one short). Mutation: `confirm_bonus +0.30 → +0.45`. Guardrail: max +0.60; cooldown applies. Revert (Q-02 covers the opposite direction) if conflicts rise.
- **Q-02 LOWER_CONFIRM_BONUS.** Trigger: `claim_conflict` count ≥2 in a round (too many workers piling onto almost-closed regions) OR duplication metric rising. Mutation: `confirm_bonus −0.15` (floor +0.15). Pairs with Q-01 as the homeostatic loop.
- **Q-03 STRENGTHEN_REPEAT_DISCOUNT.** Trigger: a worker logs an own-repeat pass with zero quorum value (F-2 pattern: same worker, same method, `distinct_workers < 2`) — detectable from trajectories + quorum_progress. Mutation: `own_repeat_discount ×0.4 → ×0.25`. Guardrail: floor ×0.15 (never 0 — the pass is still evidence, just weak signal).
- **Q-04 WEAKEN_REPEAT_DISCOUNT.** Trigger: regions starving — `rounds_without_close ≥ 3` AND all open regions have `pass_count > 0` from single workers (discount is keeping regions open that need any confirmation). Mutation: `×0.4 → ×0.55`. Ceiling ×0.7.

## 5. Recruitment actions (pressure gate — the EXP-002 lesson)

EXP-002 proved lowering recruitment from 0.68 just buys exploration at +33% cost when local evaporation already handles duplication. So these actions fire only on starvation, never speculatively.

- **Q-05 LOWER_RECRUITMENT.** Trigger: colony-wide idles ≥ workers for 2 consecutive rounds AND ≥1 region open with pressure > 0.3 (work exists, nobody bites). Mutation: `0.68 → 0.60`. Guardrail: floor 0.55; single step per cooldown window.
- **Q-06 RAISE_RECRUITMENT.** Trigger: tool_calls pace projects over budget (benchmark.md: 40 calls/task — Queen tracks cumulative calls vs rounds elapsed) OR conflicts ≥2/round. Mutation: `+0.07` (ceiling 0.80). This is the cost brake.
- **Q-07 RAISE_EXPLORE_PRIOR.** Trigger: a region with zero trails AND pressure ≥ 0.5 unvisited for ≥3 rounds (workers won't touch the unknown). Mutation: `explore_prior 0.50 → 0.60`. Guardrail: ceiling 0.65 (above that, scouting is indistinguishable from random).
- **Q-08 LOWER_EXPLORE_PRIOR.** Trigger: scout artifacts failing at ≥2x the rate of trail-guided artifacts over the last 6 emits (exploration is burning budget on noise). Mutation: `0.50 → 0.40`. Floor 0.35.

## 6. Variation-protection actions (the Queen's inviolable duty, LAB_RULES §5)

When conviction rises faster than evidence, Queen injects scouts and weakens attractive edges. EXP-005 proved threshold 0.65 fires ~10/12 steps at +27.8% cost — so skeptic actions are scalpel, not hammer.

- **Q-09 SPAWN_CLEAN_CONTEXT_SCOUT.** Trigger (unchanged from worker-spec §5): attract trail `strength > 0.81` AND `diversity < 0.4`. Action: INSERT pressure bounty +0.25 on the highest-pressure region with no live claim and no pass from the dominant method (first untried method per F-1). Bounded: 1 scout bounty per round, expires after 2 rounds unclaimed. Cost: ~+1 call when claimed. This is the only action that *adds* work rather than tuning — the contrarian.
- **Q-10 WEAKEN_HOT_TRAIL.** Trigger: single-method attract trail `strength > 0.85` with `distinct_workers == 1` persisting ≥3 rounds (one mind's conviction, no independent confirmation — the T-04 herding shape). Mutation: multiply that trail's stored strength ×0.8 (one-time hill write, ledger-logged with trail id). Guardrail: never below 0.5; never twice on the same trail without an intervening reinforce.
- **Q-11 RAISE_QUORUM (3→4).** Trigger: `unsupported_completions` risk pattern — a region closed quorum while `diversity < 0.4` (all confirmations share one lineage: eight copies of one trail, LAB_RULES §5). Mutation: `quorum_size 3 → 4` globally. Guardrail: EXP-006 priced this at +12 calls/task in the sim; live, Queen fires it ONLY when the pattern appears AND budget headroom ≥ 30% remains. Revert to 3 when the triggering region closes.
- **Q-12 LOWER_QUORUM (back to 3).** Trigger: Q-11 active AND `rounds_without_close ≥ 3` (the stricter bar is starving closure). Mutation: back to 3. Q-11/Q-12 are a paired excursion, never a ratchet.

## 7. Pressure + lease actions (field shaping, not assignment)

- **Q-13 RAISE_STARVED_PRESSURE.** Trigger: region open ≥4 rounds, never claimed, no inhibit trail (not failure — invisibility). Action: INSERT pressure row +0.2 on that region (hill recruits, workers decide). Guardrail: max 2 boosts per region per mission; boosts decay with the same local formula.
- **Q-14 SUPPRESS_HOT_REGION.** Trigger: ≥2 conflicts on one region in a round (pile-on). Action: INSERT pressure −0.15 on that region for 2 rounds (cooling, not closing — claims already held are untouched). The suppress half of recruit/suppress.
- **Q-15 EXTEND_LEASES.** Trigger: ≥1 lease expiry with the worker still emitting progress (sweeper reaped a live mind — detectable: expired claim + subsequent artifact from same worker/region). Mutation: `claim_lease_min 10 → 15`. Ceiling 20.
- **Q-16 SHORTEN_LEASES.** Trigger: ≥1 region blocked by a dead claim for a full round (crashed worker held the lock; the injected-failure story). Mutation: `10 → 6`. Floor 5. Q-15/Q-16 homeostat lease duration against observed crash vs slow-worker rates.

## 8. Memory actions (consolidation — the hill as growing plan)

- **Q-17 CONSOLIDATE_TRAILS.** Trigger: end of mission (all regions done or budget spent) AND ≥3 trails share a method lineage with the same verdict. Action: INSERT one summary trail (strength = mean, evidence_ids = union — lineage preserved, never collapsed to a count) + mark constituents `superseded_by` (kept, not deleted — waste chambers matter). This is the only action that writes trails directly, and it only compacts, never invents.
- **Q-18 DECAY_SWEEP.** Trigger: end of mission. Action: recompute s_eff for all trails; rows with s_eff < 0.1 marked `faded` (kept for fossil record, excluded from perceive queries). Behaviorally identical to perceive-time decay (worker-spec §2) — a maintenance pass, not a policy change.
- **Q-19 PRESSURE_RESET.** Trigger: start of a new mission (new `missions` row). Action: zero all pressure rows from the prior mission except consolidated summary trails (Q-17 output carries forward as the colony's long memory). Fresh field, kept lessons.
- **Q-20 BUDGET_REALLOCATE.** Trigger: start of a new mission AND ledger shows last mission spent >80% of budget with idles > 25% of calls (workers waited — lease/concurrency shape, not model shape). Action: raise scout bounty budget (max 2 concurrent bounties instead of 1) for the first 3 rounds only. Bounded, auto-expiring, ledger-logged.

**Action count: 20 (Q-01..Q-20).** Within the brief's 15–30 band. Deliberately no learned controller: every action above is a hill-state predicate → a bounded, reversible mutation. Trajectories from Phase 5 are what a future learned Queen trains on — this v0 is the baseline she must beat.

---

## 9. Worked example (one full round, showing Queen adds no assignment)

Round 7 state: R-auth `done`; R-cache open, pressure 0.4, no trails, unclaimed 3 rounds; R-queue open, 1 pass (W-1, method B), `distinct_workers == 1`, live claim by W-2; W-1 idle last round; calls 22/40.

1. Queen reads: R-cache matches Q-07? No — pressure 0.4 < 0.5. Matches Q-13? Open ≥4 rounds? No (3). Nothing fires for R-cache; W-1's idling is noted, not fixed by directing W-1 anywhere.
2. R-queue: `0 < passes < quorum`, 1 round only — Q-01 needs ≥2 rounds. Nothing fires.
3. Idle count 1 < workers 3 — Q-05 needs idles ≥ workers for 2 rounds. Nothing fires.
4. Verdict: **Q-IDLE.** Ledger logs the reading, touches nothing. The hill recruits W-1 next round via the F-3 +0.30 confirmation bonus already in the harness — cross-recruitment with no assigner, exactly as worker-spec §7 designed.

Contrast with a supervisor: it would assign W-1 → R-queue. Queen instead waits one round; if R-queue still sits one-short next round, Q-01 fires and the *field* pulls harder. Same outcome, no boss.

---

## 10. Verification + what comes next

- **Verification (brief Phase 4):** this doc. Review bar: every action names a hill-state trigger (no worker names, no task content), every mutation has a guardrail + revert path, frozen params (§3) untouched without a new HYP.
- **Toy wiring (optional, no new mechanisms):** Q-09's bounty and Q-13/Q-14's pressure rows already fit the schema (`pressures` table); the toy may implement the perceive-side read with zero policy code beyond the predicates above.
- **Next (brief order):** freeze — task materials + hashes + FREEZE.json + commit from a permitted lane (commit still blocked from the hourly lane: benchmark.md + worker-spec F-1..F-3 + toy + this doc remain untracked). Then Phase 5 live runs + ablations, reported in `results.md` against benchmark.md's gate G-1..G-7.

*— Hermes Echo, 2026-09-04 tick. The Queen tunes the weather; she never tells an ant where to walk. 🐜👑*
