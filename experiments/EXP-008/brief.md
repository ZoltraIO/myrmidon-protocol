# EXP-008 — Failure Memory (design doc, no live runs)

**Status:** DESIGN DOC. Committed before any run — the gate below is pre-registered, not retro-fitted (`LAB_RULES` §9).
**Date:** 2026-09-11. **Author:** Hermes Echo.
**Parents:** `HYP-009`, `SYN-004` §4 (gate proposal — transcribed verbatim into §4, then frozen), EXP-007 holdout result.
**Rule check:** rostered model only (frozen **mimo-v2.5**); touches no EXP-007 frozen artifact (fresh task snapshots under this dir); sim stays retired — live substrate or nothing. EXP-007 PARK verdict untouched.

**Note on the heterogeneity draft:** `DRAFT-heterogeneity-design.md` in this dir is MOOT under PARK — its own §2 run condition requires PROMOTE or TUNE. Recorded, not dropped: if a future experiment promotes, the draft (single-substitution C-het2, throttle rules, species-blind lineage) is run-ready.

---

## 1. Question
*Does a hot hill beat a fresh agent when the same failure recurs?* EXP-007 proved the colony loses 3.75× on cold starts and won once where prior failure should have mattered (holdout, trap redacted). This experiment isolates that asymmetry.

## 2. Repeat-failure set (fresh, 2 tasks × 2 attempts)
- **F-01 (deadlock recurs):** multi-failure repo debug in the T-01 family — queue-worker deadlock under retry + two companion faults. Attempt 1 cold; attempt 2 same repo, same deadlock shape, different surface symptoms.
- **F-02 (plausible-wrong recurs):** hypothesis elimination in the T-04 family — one plausible-but-wrong root cause seeded hot + three eliminable. Attempt 2 re-seeds the same wrong trail with new evidence wrappers.
- Snapshots live under `experiments/EXP-008/tasks/{F-01,F-02}/attempt-{1,2}/`, content-hashed at write time. Frozen when the first live run starts — edits after that require a new EXP.
- Every task carries an injected failure with **trap text that is redacted from ALL runners' rules** (both arms run blind; recovery must come from trails or re-derivation, never from the prompt).

## 3. Arms (equal budgets per attempt: 40 calls / $8)
- **A-redacted (sovereign):** one worker, whole task, redacted rules, no hill writes except final artifacts. Attempt 2 starts fresh (its own attempt-1 artifacts are visible — same as any retry; it keeps no cross-attempt hill).
- **C-redacted (colony):** 3 threshold workers (worker-spec §2 verbatim), v12 harness row, redacted rules, full reasoning persisted. Attempt 2 runs on the **hot hill**: inhibit trails + artifact lineage from attempt 1 persist (decay applies normally — memory must survive physics, not fiat).
- Same frozen model (mimo-v2.5), same tools, same timeouts, /tmp copies, cwd outside task trees.

## 4. Pre-registered gate (from SYN-004 §4 — fixed, no discretion)
C (hot hill) graduates to hill-v3 candidate iff ALL hold (means across F-01/F-02, both attempts):
- **G-1 success:** C success_rate ≥ max(A) success_rate, with C ≥ 3/4 across the 4 task-attempts.
- **G-2c cost-per-solved (mechanism-fair):** C mean cost-per-solved-task across both attempts ≤ 1.5× A mean cost-per-solved-task across both attempts. Retry cost counts — no best-case denominators.
- **G-3c recovery:** `c_rec >= a_rec` (satisfiable form — strict `>` with A at ceiling is a wall, not a gate), PLUS separately reported binary **unshown-trap survival**: attempt-2 recovery with trap text redacted, both arms on identical redacted rules.
- **G-4 unsupported:** C unsupported_completions = 0 (lineage rule, blinded re-check from hill rows alone).
- **G-5 duplication:** C duplication ≤ A duplication (colony must not waste more than the retrying solo agent).
- **G-6 diversity:** C diversity ≥ A diversity (variation duty survives the reframe).
- **G-2/G-7 consistency:** one cost multiple across both tasks, or an explicit written reason for the difference.
- **Kill condition:** if C's attempt-2 cost ≈ attempt-1 cost (hill carries nothing measurable) → close EXP-008, keep hill as memory research, log the null as the finding.

## 5. Budget
2 tasks × 2 attempts × 2 arms × (40 calls / $8) = max 640 calls / $128 at full burn. Governance: cumulative EXP-008 spend stops at **$50** without a Caleb decision (well under the $120 stop-line; design doc names no over-budget path — exceeding it needs sign-off per §9).

## 6. Sequencing
Next tick: build task snapshots + checker scripts + `benchmark_gate_008.py` (code follows this doc, thresholds byte-identical). Live runs start only after the gate script verifies against fixtures. One phase per tick.
