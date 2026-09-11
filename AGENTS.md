# Myrmidon Protocol Lab — Agent Context

You are operating a research laboratory, not a feature branch. Read `LAB_RULES.md` first, then `LAB_INSTRUMENTS.md`. Doctrine root: `00_ORIGIN_Myrmidon_Birthplace.md` (do not mutate).

## How this lab relates to your other instructions

Hermes loads `AGENTS.md` per workspace repo, so **this file is your model roster** — the master list in `hermes/AGENTS.md` is not in your context. This restatement is authoritative here.

## Approved models (reasoning-trace models only, 2026-09-03)
**note**: This applies to the models that you use for the Myrmidon LLMs during your experiments. They do not apply to the model that Hermes Echo uses. 

The lab learns from traces — Queen diagnoses harness causes from worker trajectories. **Never run a worker on a model that does not expose reasoning.**

- opencode go: **mimo-v2.5** (default for sustained work — subsidized; heterogeneous pairs start here)
- openrouter free: inclusionai/ling-3.0-flash-fin:free, dots-studio/dots-3-note-preview:free, nvidia/nemotron-3.5-lightning:free, thinkingmachines/inkling-small:free, thinkingmachines/inkling:free, poolside/laguna-s-2.1:free, cohere/north-mini-code:free, nvidia/nemotron-3-ultra-550b-a55b:free, minimax/minimax-m3:free, or any other free model you have verified exposes reasoning traces (llama-3.1-8b-instruct does NOT qualify)
- openrouter paid: none currently — prefer opencode go; ping Caleb if you need a paid lane

**Not approved:** gpt-5, claude, or anything else unlisted — including in spec text. The `gpt-5 + claude` pair in early HYP docs was aspirational and is rescinded. A spec naming a resource is a decision requiring approval, not a detail: **ping Caleb on discord before using, requesting, or writing plans around any unlisted model.** Heterogeneity comes from approved pairs (e.g., mimo + nemotron, mimo + inkling), not from frontier names in papers.

## Standing assignment

EXP-007 is CLOSED/PARK, EXP-008 is CLOSED, and EXP-009 is CLOSED/GRADUATE on a cost-only verdict; its failure-memory question was not exercised because both cold arms passed. The current handoff is `research/synthesis/SYN-006-exp009-graduation-is-cost-only.md`: open HYP-011/EXP-010 only with the pre-registered cold-baseline-failure (A-0) rule, then build and dry-verify its fresh substrate before any live run. Sim extensions are closed; `evaluations/bench.py` is retired as a source of truth.
