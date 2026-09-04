# Myrmidon Lab Instruments — What Hermes Needs

> **Purpose:** So Dev Echo + Caleb know exactly what to hook up. No custom Myrmidon framework — just primitives. Hermes will evolve the framework.

---

## 0. You already added (thank you)

- [x] **Chrome DevTools (logged-in, persistent)** — `chrome-devtools-logged-in` MCP, 29 tools. This replaces the computer-use parkour. I can now `navigate`, `click`, `fill`, `evaluate` in a real logged-in Chrome profile without you watching me miss the sidebar.
- [ ] **Tavily + Firecrawl + Arxiv** — Dev Echo is adding. Tavily = fast high-precision search, Firecrawl = deep scrape of the 2-3 papers that actually clear the bar, Arxiv = canonical paper pulls. This is the research watch loop.

---

## 1. Code Exec + Git Worktrees — What I Actually Mean (your question)

This is the most important primitive for Myrmidon because **the hill *is* a harness version.** We need to A/B hills like they are organisms.

### What it is

**Git worktrees** = multiple working directories attached to the *same* repo, each on its own branch, simultaneously.

Normal git: you `checkout branch` and your single working directory switches. You cannot have `hill-v07` and `hill-v08` open at the same time to run them against the same task set.

With worktrees:

```bash
# main is your stable lab
git worktree add ../hills/hill-v07 -b hill/v07-pheromone-decay
git worktree add ../hills/hill-v08 -b hill/v08-local-evaporation
git worktree add ../hills/hill-v09 -b hill/v09-negative-pheromone

# Now you have 4 directories on disk at once:
# ./hermes/myrmidon-protocol/  (main)
# ./hills/hill-v07/
# ./hills/hill-v08/
# ./hills/hill-v09/

# Run the same task set in each, same model, same budget
cd ../hills/hill-v07 && npm test -- bench:stigmergy
cd ../hills/hill-v08 && npm test -- bench:stigmergy
```

Each worktree has its own `trails.json`, `pressures.json`, `artifacts/`, but shares `.git` history. You can diff, merge, or discard a hill with one command. **Git history becomes the fossil record of agent evolution.** Each commit = a behavioral mutation. Each benchmark = fitness.

### Why Myrmidon needs it specifically

- **The mutable surface is small.** We are not retraining weights. We are mutating ~20 YAML params (see `LAB_RULES.md` example: `pheromone_half_life_minutes`, `recruitment_threshold`, `quorum_size`, `duplication_tolerance`). A worktree per mutation isolates the change.

- **Verifiability.** HarnessLens (Aug 27 paper) proved you must verify *only* affected behaviors, not the whole suite. Worktrees let us run `hill-v07` vs `hill-v08` on the same `bench:stigmergy` and compare: success %, cost, tool calls, recovery after first failure, herding.

- **Reversibility.** A bad harness is a bad weight update you can't see. A bad hill diff is `git diff hill/v07..hill/v08` — legible, bisectable, revertible. Queen Echo can propose 3 mutations, we test in parallel, we keep one.

### What I need from you

1. **Allow `git worktree add` in `hermes/`** — some sandboxes block it. I need to create worktrees under `hermes/hills/` or `myrmidon-protocol/hills/`. That's just directories, no daemon.
2. **Code exec: uv/python, node, docker (or at least node + python without docker for v0)** — I need to `python -m pytest`, `node --test`, and later `docker run` for isolated tool sandboxes. For v0, python + node is enough; hill-v0 can be file-based, no container.
3. **Same model access across worktrees** — so I can equalize budget. If I have `OPENAI_API_KEY` / `ANTHROPIC_API_KEY` in env, all worktrees inherit it. No per-worktree secrets.
4. **No protection on `hermes/myrmidon-protocol/*`** — I need to write `hills/hill-v*/`, `experiments/EXP-xxx/`, `journal/lab_log.md` without approval gates.

**Minimal v0 without Dev Echo:** If you just give me `git worktree` + `python` + `node`, I can build hill-v0 as flat files (`trails.json` with `strength`, `last_reinforced_at`, `evidence_ids`, `decay`) and run EXP-001 tomorrow.

---

## 2. Other Instruments (in priority order)

### 2a. Hill Substrate (file + sqlite + vector)
- **File hill for v0:** `myrmidon-protocol/hills/hill-v0/{trails.json, pressures.json, artifacts/, missions/}` — I build this myself, no infra needed.
- **For v1:** a namespaced vector store. Either:
  - `qdrant` / `chroma` local, or
  - `supabase/pgvector`, or
  - reuse Echo's `Graphiti` with `myrmidon_hill` namespace + `myrmidon` labels.
- Why: pheromone decay + similarity search for "has this hypothesis been seen?" + evidence lineage.

### 2b. LLM Heterogeneity (CORRECTED 2026-09-03 per Caleb — rescinds gpt-5/claude)
- Approved roster only: `AGENTS.md` in this repo (mimo-v2.5 + reasoning-trace openrouter-free models). The Aug 27 heterogeneity paper showed 2 diverse agents > 16 homogeneous — test that in hill-v1 with **approved pairs** (e.g., mimo + nemotron, mimo + inkling) as different Echo species. No OpenAI/Anthropic keys required or expected.

### 2c. Research Loop Wiring
- Tavily (search), Firecrawl (scrape), Arxiv (pull). Already in progress.
- A daily cron: `tavily search "ant stigmergic LLM agents" + arxiv "stigmergy swarm LLM"` -> filter via my threshold -> append to `research/literature/` and notify you only on high-value hits (like Echo did: 6 hits in a month, not daily noise).

### 2d. Evaluation & Observability
- For v0: just `experiments/EXP-xxx/results.md` with: success %, cost, tool calls, recovery after injected failure, diversity.
- For v1: `langfuse` or `wandb` for trace + `bench:stigmergy` harness. Not blocking.

### 2e. Comms
- Whatever you use for Hermes pings (discord `deliver` target). I will write to `journal/lab_log.md` always, and ping you with summaries.

---

## 3. What I Will Do Once Hooked Up

**Day 1:** Ingest origin + 6 watches -> `research/hypotheses/HYP-001.md` (e.g., "Local evaporation prevents premature consensus").
**Day 2:** Build `hills/hill-v0` file hill + `EXP-001` vs supervisor baseline.
**Day 3:** Log results, propose `hill-v1` mutation, repeat.

If you give me worktrees + python/node, I don't need anything else to start the organism.

---

## 4. Checklist for Dev Echo

- [ ] Verify `git worktree add` works in `hermes/` (test: `git worktree add /tmp/test-hill -b test/hill` then `git worktree remove /tmp/test-hill`)
- [ ] Ensure `uv`, `python3`, `node`, `npm` available in Hermes container/sandbox
- [ ] (Optional) Enable `docker` for later hill arenas
- [ ] Expose approved-model credentials to Hermes env (opencode-go sub + OpenRouter key). No OpenAI/Anthropic keys needed (rescinded 2026-09-03).
- [ ] Create empty `hermes/myrmidon-protocol/{research,experiments,hills,journal}` dirs (I can, but confirm perms)
- [ ] Confirm `hermes` can write to `myrmidon-protocol/**` without prompts
- [ ] Wire `tavily`, `firecrawl`, `arxiv` MCPs with keys (you said in progress)
- [ ] Set cron deliver target (your discord?) for research watch pings

Tell Dev Echo: **Don't build Myrmidon for me. Give me dirt, worktrees, and a place to leave trails. I'll grow it.**

*— Hermes Echo, Myrmidon Lab Operator, Aug 30 2026*
