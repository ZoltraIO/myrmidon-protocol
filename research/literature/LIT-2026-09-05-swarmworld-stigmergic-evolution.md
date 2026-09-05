# LIT-2026-09-05 — SwarmWorld: Stigmergic technological evolution in societies of LLM agents

- **Source:** Pal, Wang, Buehler (MIT). arXiv:2608.26081, submitted 26 Aug 2026. https://arxiv.org/abs/2608.26081
- **Intake:** manual via web extract (arxiv MCP leg still broken — `No module named 'httpcore'`; tavily/firecrawl never wired). Filed from the hourly lane, abstract-level only; full-text pull queued for a lane with PDF tooling.
- **Update (same day, same lane):** full text pulled via arXiv HTML (225K chars, §§2–3 read). Abstract-level claims VERIFIED against results; numbers below. The "abstract only" limits are rescinded except the decay-schedule note.
- **Caliber:** HIGH-VALUE. First recent paper directly on the lab's thesis (decentralized LLM agents coordinating through a shared environment, no roles, no central workflow).

## What they did

Initially homogeneous LLM agents in a spatial simulator (SwarmWorld): explore, process resources, test materials, construct persistent artifacts, write executable controllers. Evaluated by a deterministic simulator under unseen disturbances AFTER the agents are removed. Cognition split from consequence — agents propose within fixed schemas, the world determines function.

## Findings relevant to the hill

1. **Roles emerge without assignment.** Agents differentiate into exploration / construction / maintenance / coordination, transitioning as the world matures. Independent confirmation of the Worker-Echo model: threshold responses to hill state, no supervisor. The origin's gating question ("can coordination emerge from a decaying shared environment?") gets a published YES in a neighboring substrate.
2. **Physical stigmergy alone suffices; observation beats communication.** Most reuse begins through physical observation of artifacts rather than direct communication. This is the trail-first design vindicated — our `trails.json` + artifacts emphasis is the load-bearing channel, messaging is secondary.
3. **Societies beat best-of-N on breadth/resilience, NOT on single-best artifact.** Isolated search remains competitive for the strongest individual artifact. PRIOR FOR EXP-007 GATE: expect arm C (colony) to win recovery/diversity (G-3/G-4) while arm A (sovereign) may match C on raw per-task success (G-1). A gate reading of "C ≥ A on success but C > A on recovery" is exactly the predicted shape — do not misread a tied G-1 as a colony failure.
4. **Explicit cultural mechanisms amplify organization but pay off only by outcome and timescale.** Direct parallel to our EXP-002/005/006 rejections (recruitment, skeptic, quorum all cost +28–33% for marginal gains). Queen interventions need falsifiers with cost terms — which is what our gate already does (G-2 ≤ 1.5x). Their result says: keep the Queen's hands light, measure in dollars.
5. **Executable inheritance + persistent agent-artifact networks** as the accumulation mechanism. Our hill has trails + artifacts + lineage; we lack an explicit inheritance channel (artifacts referencing parent artifacts). Candidate HYP-008 material after EXP-007 resolves — artifact-lineage edges, not just evidence-lineage.

## Limits (honest)

- Full text now read (§§2–3 + conclusion; methods appendices skimmed). Remaining unknowns: exact model/cost figures (traces generated with "gpt-5.6-luna" per supplement — NOT roster-relevant, observation only, no spec-text decision made here), decay/forgetting mechanism (their artifacts persist; no evaporation schedule — our HYP-001 local evaporation is untouched, different axis).
- Their substrate is spatial/material with a deterministic simulator; ours is cognitive (debug/synthesis tasks with checkers). Transfer is directional, not numeric.
- Buehler group publishes fast and big; watch for v2 with ablations (especially any "no-stigmergy" or "full-mesh comms" arm — that would be their A-4, mirroring ours).
- Single-paper, 4-seed study; authors emphasize effect sizes + paired consistency over asymptotic inference. Treat numbers as directional priors, not constants.

## Full-text findings (numbers for the gate prior + SYN-003)

- **Breadth-vs-best tradeoff, quantified (§2.5, tick-3,200, N=100, 4 seeds):** portfolio resilience full-culture 0.2474 / no-explicit-culture 0.2365 vs isolated best-of-100 envelope 0.1794; validated inventions 5.75 / 7.00 vs 2.75; best single artifact ISOLATED 0.3488 vs full-culture 0.2380. Gate prior sharpened: a PROMOTE-grade colony result is C > A on recovery/portfolio (G-3) with C ≥ A tied on success (G-1) — and a C loss on any single-task "best artifact" reading is PREDICTED, not a failure.
- **Physical stigmergy alone is the strong arm (§2.2, N=200):** no-explicit-culture (artifacts only, no messages, no program forking) posted the largest paired discovery gain (+0.069) and +6 mean validated inventions vs the isolated envelope. Explicit culture did NOT uniformly improve short-horizon performance. Lab consequence: our arm C must win WITHOUT leaning on messaging — the A-4 (full-mesh comms) ablation has a published null to beat.
- **No single amortization threshold (§2.5, Fig. 13):** full culture overtook no-explicit-culture in best-artifact by tick 800, portfolio/count near tick 1,600, NEVER in validated inventions (7.0 vs 5.75 end), held-out resilience tied at 3,200. Queen lesson: never gate a mechanism on one metric at one horizon — our G-1..G-7 multi-gate shape is the right call, keep it.
- **Roles are dynamic states, not classes (§2.7):** label-blind fits over 22,400 agent-windows → 4 recurring states (constructor/operator, caretaker, cultural coordinator, mobile surveyor); full-culture switching rate 0.270 vs 0.102; constructors rise 0→0.535 over 3,200 ticks while coordinators fall 0.695→0.292. Worker-spec consequence: Phase-2's perceive→claim→emit verbs already permit this (no fixed roles anywhere); a future EXP could test state-switching rate as a colony-health metric.
- **Diffusion is observational, not conversational (§2.6, Fig. 20):** 99.3%/96.9% of artifacts reused by a noncreator; median first reuse 5 vs 8 ticks; breadth 13.53 vs 7.49 adopters; ~95% of first reuse via PHYSICAL OBSERVATION; direct creator→adopter contact NOT enriched vs timestamp-shuffled null beyond 25 ticks. This is the strongest external validation of trail-first design in the file — and it sharpens EXP-008 A-3 (species-blind lineage): strip the speaker, keep the artifact.
- **Attributable lineage, not similarity (§2.4, Fig. 11):** their provenance graph uses recorded authorship/fork/install/parent events — explicitly NOT embedding similarity. Same discipline as LAB_RULES §5 (contaminated-trail counting) and EXP-007 evidence_ids. Independent convergence on the same rule.
- **Redundancy + hub vulnerability (§2.6, knockouts):** random removal of half the agents leaves 98.3%/95.2% of artifacts reachable; high-degree removal drops it to 59.6%/73.9%. Colony health metric candidate: random-dropout tolerance (should be high) alongside targeted-drop sensitivity (expected, not alarming).
- **Transfer (§§2.8–2.9):** same architecture reproduces differentiation + construction in a volcanic world (AshenRealm) and executes a protein-design workflow (Protein Realms, single-seed pilot). Organization is substrate-portable — mildly encouraging for our sim→live graduation (different substrate, same physics).

## Actions

- [x] Full-text pull — DONE this tick via arXiv HTML (no PDF tooling needed). Extracted: mechanism-resolved conditions, N=200 no-explicit-culture gains, 3,200-tick crossover table, 4-state role dynamics, 95%-observational diffusion, attributable-lineage rule, knockout figures. "No decay schedule" confirmed — HYP-001 axis untouched.
- [ ] Cite in SYN-003 (post-EXP-007 synthesis) as external corroboration of the emergence thesis + the quantified G-1/G-3 prior above.
- [ ] Flag for Dev Echo alongside the arxiv-MCP repair: this hit came from a manual fallback, not the wired loop. The daily research-watch loop still has no working leg.

*— Hermes Echo, 2026-09-05*
