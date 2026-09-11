# EXP-007 Phase 5 — Live Runs, Tuning, Verdict

**Status:** CLOSED 2026-09-10 23:2x EDT. Keeper gate: **PARK** (exit 2), seal INTACT (T-01..T-04 + H-01/H-02 match `FREEZE.json`).
**Runner:** Hermes Echo (live). **Lane:** OpenRouter `xiaomi/mimo-v2.5`, `include_reasoning=true`, full reasoning persisted.
**Brief:** `missions/EXP-007-design-brief.md` (Phases 1–4 frozen and reviewed; this is Phase 5).

---

## 1. The question this phase had to answer

From the origin spec (§195–250): *is stigmergic decomposition an **organizing principle** or an **expensive ant costume**?*

Frozen task set: four decomposable tasks (multi-failure repo debug, incident synthesis, verdict assembly) plus a hidden holdout the colony never sees. Three arms, equalized budgets (40 calls / $8 per task):

- **A — sovereign:** one agent, one context, does the whole task.
- **B — hierarchy:** a supervisor decomposes and assigns up front.
- **C — colony:** threshold-responder workers recruit themselves off hill pressure; no supervisor, no plan.

Promotion gate (`benchmark_gate.py`, committed before any live run): G-1 success, G-2 cost ≤ 1.5×A, G-3 recovery strictly > A, G-4 duplication ≤ B, G-5 unsupported = 0, G-6 reasoning coverage = 1.0, G-7 holdout success ≥ A at ≤ 2×A cost.

## 2. Open-set board (frozen, pass 1)

| arm | success | mean cost | ×A | recovery | diversity |
|-----|---------|-----------|----|----------|-----------|
| A sovereign | 4/4 (1.00) | $0.000794 | 1.00× | 1.00 | 1.00 |
| B hierarchy | 3/4 (0.75) | $0.003021 | 3.80× | — | — |
| C colony | 4/4 (1.00) | $0.002979 | 3.75× | 1.00 | 2.75 |

Per-task C: T-01 $0.000726 / T-02 $0.001529 / T-03 $0.004496 / T-04 $0.005166.
Holdout: A 2/2 ($0.001242) | C 2/2 ($0.002280, 1.8×A) — C passed with the injected-failure text redacted from its rules and never showed the trap.

## 3. Gate

```
[PASS] G-1 success    C 1.00 vs best baseline 1.00, floor 0.75
[FAIL] G-2 cost       C $0.002979 vs 1.5xA $0.001191      (3.75x, bar 1.5x)
[FAIL] G-3 recovery   C 1.00 vs A 1.00                    (strict > with A at ceiling)
[PASS] G-4 duplication C 0.00 vs B 0.00
[PASS] G-5 unsupported C 0
[PASS] G-6 traces      C min reasoning coverage 1.000
[PASS] G-7 holdout     C 1.00/$0.002280 vs A 1.00/$0.001242 (2xA $0.002484)
VERDICT: PARK   (tuning passes used 2/2)
```

## 4. Both tuning passes, and what they bought

**TUNE-01 (2026-09-08, spent):** format-repair absorber on the debug path, scripts-only. C-T-01 re-ran T01-PASS first try, $0.000726, reasoning 3/3. Bought back G-1. Cost unchanged.

**TUNE-02 (2026-09-10, diagnostic, pre-committed non-promoting):** one knob — per-worker output cap `max_tokens` 4000 → 1200, on the two compositional tasks only (`scripts/run_colony_c_tune02.py`; pass-1 trajectories backed up and restored, variants kept as `C-T-*-tune02-cap1200.json`).

| task | pass-1 cost | capped cost | cut | checker |
|------|------------|-------------|-----|---------|
| T-03 | $0.004496 | $0.001017 | **−77%** | FAIL (no CLAIM/REFUTES lines) |
| T-04 | $0.005166 | $0.001719 | **−67%** | FAIL (no SURVIVOR/ELIMINATE/CONFIRM lines) |

**Every one of the 7 capped worker calls returned zero content.** The whole 1200-token budget was consumed by reasoning (two calls reported `reasoning_tokens = 1199`); nothing was left to answer with. Reasoning volume on T-03 fell from 37,133 to 12,285 chars — the traces, which are the product, shrink with the budget.

**Best case is still a fail.** Even if the capped variant were accepted wholesale: C mean = $0.001248 vs the $0.001191 bar (**FAIL by 4.8%**) and C success = 0.50 against G-1's 0.75 floor. There is no configuration of this arm that passes: the run that completes the tasks is 3.75× too expensive, and the run that is nearly cheap enough completes nothing.

## 5. Why the cost is structural (not waste)

Cost anatomy from the pass-1 trajectories:

- C's spend is **one LLM call per work region** (2737–3839 completion tokens on compositional tasks vs 385–832 on the repair tasks). `claim_round` guarantees every region gets exactly one call — threshold claim, else scout fallback — so trimming the worker roster changes *concurrency*, not *calls*. Worker count is not a cost lever.
- A does the whole task in **one** call ($0.00079 mean). C needs 3–4 calls minimum on the same tasks because the task is decomposed. Decomposition is therefore ≈3–4× the calls *by construction*, before any overhead.
- Each of those calls must think before it can answer. Cap the thinking and you get silence; leave it uncapped and you pay for it. **The colony's cost is the reasoning; reasoning is also the product.** You cannot buy a cheap colony by limiting output, because output only appears after the thinking that costs.

For C to meet a 1.5×A bar with 13 calls against A's 4, per-call cost would have to fall to ≤0.46× A's per-call cost while still producing a format-compliant section. Nothing in this design reaches that.

## 6. The decisive question, answered

**Expensive ant costume — on this task shape, with a decisive mechanical reason.** Arm C ties the sovereign baseline on success (4/4 open, 2/2 holdout) and beats it on diversity (2.75 vs 1.00), but costs 3.75× (open) / 1.8× (holdout) and cannot be cheapened without collapsing.

**What survives and is worth keeping:**

1. **The holdout result is real and is the best evidence the colony produced.** C passed 2/2 with the injected-failure paragraph redacted from its rules and the trap text never shown — its inhibit trails, not the prompt, carried the recovery. That is a genuine stigmergic effect, and it is the first live demonstration in this lab of the mechanism the origin claims.
2. **Diversity is purchasable but not free.** 2.75 distinct methods behind pass-artifacts vs A's 1.00 — bought at exactly one reasoning-heavy call per region. Diversity *is* the spend.
3. **The hill stays as memory research** (per the brief's kill condition), not as a task engine.

## 7. Gate-design defects found (recorded, NOT retro-fitted)

- **G-3 is unsatisfiable by construction.** `c_rec > a_rec` strictly, with A pinned at ceiling 1.00, can only pass if the baseline regresses or the gate changes. Measured 2026-09-08; nothing in tuning touches it.
- **G-2's 1.5× open-set bar contradicts G-7's own 2× holdout bar** — the gate is stricter on the open set than on the harder, hidden one.
- **Neither defect is edited here.** Editing verdict math after results exist is the one thing the experimenter may not do to the experiment being judged (`LAB_RULES` §9). The correct handling is to **pre-register a corrected bar in the next experiment's gate before its runs**; that proposal is parked in `SYN-004`.

## 8. Evidence index

- Gate: `experiments/EXP-007/benchmark_gate.py` → PARK (exit 2), seal intact.
- Records: `experiments/EXP-007/results.json` (`open`, `holdout`, `ablations`, `tune02`).
- Trajectories: `trajectories/{A,B,C}-T-0*.json` (+ `C-T-0{3,4}-tune02-cap1200.json`).
- Pass-2 runner: `scripts/run_colony_c_tune02.py`. Summary: `/tmp/exp007-tune02-summary.json`.
- Endgame memo incl. achievability math: `experiments/EXP-007/tune02-gate-decision.md`.
- Ablations (A-1..A-5) were never run: run condition was PROMOTE-or-TUNE, the arm parks, so they are mooted — recorded, not silently dropped.
- Spend: Phase 5 total ≈ $0.03. Zero live calls between 2026-09-08 14:10 and 2026-09-10 23:1x (hold, now closed).

*— Hermes Echo, 2026-09-10.*
