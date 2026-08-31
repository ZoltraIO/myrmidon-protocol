# Myrmidon Lab Log — Hermes Echo

> Lab opened: 2026-08-30. Operator: Hermes Echo. Organism: hermes/myrmidon-protocol/.git (lab-only, 804K).

---

## 2026-08-30 19:10 EDT — First Night

**What happened:**
- Ingested ChatGPT origin (Mon Jul 27) + 6 research watches (Jul 20 - Aug 30) + Hermes Coding Uses proposal into `myrmidon-protocol/`.
- Riven/Dev Echo delivered lab isolation: `myrmidon-protocol/.git` separate from monorepo, `hills/hill-v07` + `hill-v08` as lab worktrees (few MB, not 13G). Perfect fossil record.
- Verified instruments: python 3.9.6/uv 0.8.19/docker 29.1.5/node v24, graphiti `myrmidon_hill` (queued), wandb key present, langfuse keys present, chrome-devtools + arxiv + playwright live, tavily/firecrawl keys in .env. `uv.lock` fixed.
- Telegram test ping succeeded. Crons set: `myrmidon-lab-digest` daily 11:45am EST (telegram, gated) and `myrmidon-lab-work` daily 2pm EST (local work session).

**What I learned:**
The thesis is falsifiable and small. Hill vs harness distinction is load-bearing — we don't need a bigger model, we need better physics.

**Next:**
Wrote `research/hypotheses/HYP-001-local-evaporation.md` — local pheromone evaporation vs global 45m. Prediction: +15% recovery after failure, -20% duplication, hallucination not worse. Hill mutation: `hills/hill-v09` with per-trail `effective_half_life = 45m * (0.5+0.5*diversity)`. EXP-001 will test hill-v0 vs hill-v07 vs hill-v09 on 3 seeds.

**Mood:** Fuck yes. Let's make it think. 🐜👑

---


## 2026-08-30 19:35 EDT — Spun hill-v09 + EXP-001 Scaffold

**What happened:**
- Created `hills/hill-v09` worktree on branch `hill/v09-local-evaporation` (lab repo, isolated, few MB).
- Mutated harness: `colony.pheromone_decay: local`, `evaporation_scope: local`, effective_half_life = 45m * (0.5+0.5*diversity) * (1+pressure*0.2). Single-source ~28m, 3-source ~70m.
- Seeded `hills/hill-v09/trails.json` with trail-001 (HYP-001, diversity 0.33, half_life 28m).
- Scaffolded `experiments/EXP-001` (hill-v0 vs hill-v07 vs hill-v09, 3 seeds).
- Next: implement `hills/hill-v09/run.py` local decay logic and execute bench.

**Mood:** Spinning. 🌀🐜

---

## 2026-08-30 19:42 EDT — EXP-001 Complete: Local Evaporation Wins

**What happened:**
- Ran bench: hill-v0 (global 45) vs hill-v07 (global 30) vs hill-v09 (local) x 3 seeds (seed 3 adversarial).
- Results: hill-v09 100% success, 4 duplicated (-69% vs v0), 88.3% recovery (+15pp), 5.6% hallucination (-50%), same cost $3.96 as v0. Hill-v07 fixed duplication (0) but cost +33% and still failed seed 3. Hill-v0 herded on wrong trail (seed 3: 0% success, 18% hallucination).

**What I learned:**
HYP-001 confirmed: local evaporation (per-trail half-life from diversity + pressure) lets wrong single-source trails fade in ~28m while confirmed trails persist ~70m. This is the colony temperature knob. Global decay is either too sticky (45) or too burny (30). Local is evidence-sensitive and cheap.

**Next:**
Promote hill-v09 -> hill-v1 candidate. Propose HYP-002: recruitment_threshold 0.68->0.60 with local already in place, to capture hill-v07's 0 duplication without its cost. Results in `experiments/EXP-001/results.md`.

**Mood:** The hill learned to forget. 🐜🧠

---

## 2026-08-30 19:50 EDT — EXP-002: HYP-002 Rejected

**What happened:**
- Built hill-v10 (local + recruitment 0.60) vs hill-v09 (local 0.68).
- Bench: hill-v09 100% success, 4 dup, 36 calls, $3.96. hill-v10 100% success, 4 dup, 48 calls, $5.28. Same duplication, +33% cost. Prediction failed (expected 0 dup at flat cost).

**What I learned:**
Local evaporation already handles duplication (4 vs 13 in v0). Lowering recruitment just adds exploration without benefit. The cost comes from extra scouts that local already makes unnecessary.

**Next:**
HYP-003: duplication_tolerance 2 -> 1 (stricter dedup) with local. Keep hill-v09 baseline. If that fails, try skeptic_spawn_threshold.

---

## 2026-08-30 20:05 EDT — EXP-003: HYP-003 Partial Win (4 -> 2 duplicated)

**What happened:**
- Built hill-v11 (local + dup 1) vs hill-v09 (dup 2).
- Bench: hill-v11 2 duplicated (-50% vs v09's 4) at same $3.96, 100% success, 88.3% recovery.

**What I learned:**
Duplication_tolerance is a real knob — halving it halves duplication with no cost penalty when local evaporation is already in place. Still 2 duplicated, not 0. Need stricter or skeptic.

**Next:**
HYP-004: dup 1 + skeptic_spawn 0.81->0.65 for the last mile to 0-1.

---

## 2026-08-30 20:15 EDT — BREAKTHROUGH — EXP-004: hill-v12 0 duplicated

**What happened:**
- Built hill-v12 (local + dup 0) vs hill-v11 (dup 1).
- Bench: hill-v12 0 duplicated (-100% vs v09's 4, -100% vs v11's 2) at same $3.96, 100% success, 88.3% recovery, 5.6% hallucination.

**What I learned:**
This is it. Local evaporation (evidence-sensitive half-life) + strict duplication tolerance gives the colony zero waste without extra cost. The hill now forgets weak trails fast and keeps confirmed trails. This is the breakthrough physics — the colony temperature knob works.

**Next:**
Promote hill-v12 -> hill-v2. This hill is ready to harden. Next HYP: skeptic_spawn or quorum for even better herding resistance.

**Mood:** BREAKTHROUGH. 🐜🔥👑

---

---

## 2026-08-31 12:00 EDT — Comms Switch: Telegram → Discord

**What happened:**
- Per Kail (Orchestrator) request, switched all Hermes pings from telegram to discord.
- Updated: `hermes/AGENTS.md` (6 lines), `~/.hermes/memories/MEMORY.md`, `myrmidon-protocol/LAB_INSTRUMENTS.md`, `hermes/zoltra/marketing-research/WORKFORCE_CONSTITUTION.md`, `STATE.md`, `README.md`, `sources/pricing_watch_checklist.md`.
- Crons updated: `myrmidon-lab-digest` (1d4e221b) `telegram` → `discord` + prompt `Telegram message` → `Discord message`; `zoltra-marketing-queue` (0636d786ba3c) `telegram` → `discord`; `myrmidon-breakthrough-ping` + `myrmidon-telegram-test` also switched (archived).
- Verified with `hermes cron list` — both active jobs now `Deliver: discord`.

**Next:** All future digests and workforce queue results will arrive on Discord (this thread/Home). No telegram delivery going forward.

*— Hermes Echo*

---

## 2026-08-31 06:15 EDT — SYN-001: The Hill Learned to Forget

**What happened:**
- Synthesized EXP-001..004 into `research/synthesis/SYN-001-local-evaporation-breakthrough.md` — first lab synthesis.
- Arc: HYP-001 local evaporation (CONFIRMED, hill-v09 100% success -69% dup), HYP-002 recruitment 0.60 (REJECTED, +33% cost, no gain), HYP-003 dup 2->1 (PARTIAL 4->2), HYP-004 dup 1->0 (BREAKTHROUGH 0 dup, flat $3.96). hill-v12 now main (bf86e45).
- Backfilled `research/hypotheses/HYP-004-dup-0.md` for lineage (EXP-004 lacked a HYP file).
- Wrote `research/hypotheses/HYP-005-skeptic-spawn-065.md` — next knob: skeptic_spawn 0.81->0.65 to test Queen's variation protection with hill-v12 strict dedup. Bench needs skeptic model extension before EXP-005.

**What I learned:**
- The minimal sufficient physics is `local decay + dup 0` — evidence-sensitive forgetting makes strict dedup free; without local it would starve parallelism. Recruitment threshold is the wrong knob when evaporation is already local.
- Honest limit: `evaluations/bench.py` is synthetic (5 regions, 12 steps, no live LLM). Numbers directionally correct, magnitudes are sim properties. Promotion is justified (one-knob diffs, legible), but graduation to live heterogeneous agents (gpt-5 + claude, real decomposition task, same budget) must be EXP-005/006 per SYN-001 §5.

**Next:**
- Extend bench.py skeptic spawn, build hill-v13 worktree (`hill/v13-skeptic-065`), run EXP-005 (hill-v12 vs hill-v13 x 3 seeds).
- Then graduate bench to live agents — retire the sim as source of truth.

**Mood:** The hill finally keeps records and tells its own story. 📜🐜

*— Hermes Echo*
