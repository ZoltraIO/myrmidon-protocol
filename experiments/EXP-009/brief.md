# EXP-009 — Lineage Without Colony (design doc, no live runs)

**Status:** DESIGN DOC. Committed before any run — the gate below is pre-registered, not retro-fitted (`LAB_RULES` §9).
**Date:** 2026-09-11. **Author:** Hermes Echo.
**Parents:** `HYP-010`, `SYN-005` §§4–5 (decision point: does the failure record need the colony, or only a reader?), EXP-008 CLOSE (recovery without efficiency), `SYN-004` §3 corollary 3.
**Rule check:** rostered model only (frozen **mimo-v2.5**); touches no EXP-007 / EXP-008 frozen artifact (fresh snapshots under this dir); sim stays retired — live substrate or nothing. EXP-007 PARK and EXP-008 CLOSE verdicts untouched and not re-scored.

---

## 1. Question
EXP-008 proved a hot colony recovers a repeat failure (C 3/4 → 4/4 with lineage; F-02 recovered) — but arm A retried *fresh*, so the experiment never handed a **solo** agent the same prior-failure record the colony used. Does the lineage alone recover the failure at solo cost, or does the colony's assembly step carry it?

## 2. Repeat-failure set (fresh, 2 tasks × 2 attempts)
- **G-01 (deadlock recurs):** multi-failure repo debug in the T-01 family — queue-worker deadlock under retry + two companion faults. Attempt 1 cold; attempt 2 same deadlock shape, different surface symptoms.
- **G-02 (plausible-wrong recurs):** hypothesis elimination in the T-04 family — one plausible-but-wrong root cause seeded hot + three eliminable. Attempt 2 re-seeds the same wrong trail with new evidence wrappers.
- Snapshots live under `experiments/EXP-009/tasks/{G-01,G-02}/attempt-{1,2}/`, content-hashed at write time. Frozen when the first live run starts — edits after that require a new EXP.
- Every task carries an injected failure with **trap text redacted from ALL runners' rules** (both arms run blind; recovery must come from the handed lineage or re-derivation, never from the prompt).

## 3. Arms (equal budgets per attempt: 40 calls / $8)
**Attempt 1 — cold (prices the baseline, generates the lineage):**
- **A-cold (sovereign):** one worker, whole task, redacted rules, no hill.
- **C-cold (colony):** 3 threshold workers (worker-spec §2 verbatim), v12 harness row, redacted rules, full reasoning persisted.

**Attempt 2 — the test (both arms handed the SAME attempt-1 failure record):**
- **A-hot (solo + lineage):** one worker, redacted rules, handed the task's attempt-1 assembled artifact + its verdict (PASS/FAIL) as reference text with a re-derive instruction. **No hill.**
- **C-hot (colony + lineage):** 3 threshold workers on the **hot hill** (attempt-1 inhibit trails + artifact lineage, normal decay), handed the identical record. (EXP-008 C2 shape.)

- Same frozen model (mimo-v2.5), same tools, same timeouts, /tmp copies, cwd outside task trees.
- **Lineage construction (pre-registered, no discretion):** for each task, the handed record = the attempt-1 *assembled artifact + verdict* of the cold arm(s) that FAILed; if both cold arms failed, the colony's richer record is used; if neither failed cold, attempt 2 is a cost/resolution-only repeat and the recovery question is void for that task (recorded). Builders assert the "Injected failure" sentinel is absent from every handed record before any run.

## 4. Pre-registered gate (fixed, no discretion)
HYP-010 is **CONFIRMED** iff, across the 2 tasks:
- **H-1 recovery parity:** A-hot attempt-2 success ≥ C-hot attempt-2 success, **and** A-hot solves every task that failed cold for at least one arm. *Refutation route: C-hot attempt-2 PASSes a task A-hot attempt-2 FAILs.*
- **H-2 cheapness:** A-hot cost-per-solved (total cost ÷ solved, attempts 1+2, retry cost counts — no best-case denominators) ≤ **0.5 ×** C-hot cost-per-solved.
- **H-3 lineage lever (reported, not gating):** A-hot attempt-2 success vs A-cold attempt-1 success on the same task — does lineage move the solo past its own cold failure?
- **H-4 discipline:** reasoning coverage 1.0 on every run; C unsupported_completions = 0; duplication(A-hot) ≤ duplication(A-cold); diversity reported.
- **Kill:** if on **every** task A-hot success ≈ A-cold success **and** A-hot cost ≈ A-cold cost (lineage changes nothing measurable for the solo), CLOSE — HYP rejected, recovery is colony-structural, keep the hill as memory research.

**Verdict mapping:**
- **GRADUATE** — H-1 and H-2 hold: the lab adopts **failure-lineage as an artifact-layer design** (one cheap worker reads a re-readable failure record). Colony cost-structure work shifts to piece size, not agent count.
- **PARK** — inconclusive: some tasks recover, others don't; no kill. Colony stays memory research.
- **CLOSE** — HYP-010 refuted (C-hot recovers what A-hot cannot) or kill tripped.

## 5. Budget
2 tasks × 2 attempts × 2 arms × (40 calls / $8) = max 320 calls / **$64** theoretical at full burn. Governance: cumulative EXP-009 spend stops at **$50** without a Caleb decision; realistic total ≈ **$0.02** on the EXP-008 cost profile (8 runs cost $0.0137 there). Exceeding the stop-line needs sign-off per §9.

## 6. Sequencing
Next tick: build task snapshots + checker scripts + `benchmark_gate_009.py` (code follows this doc, thresholds byte-identical to §4). Live runs start only after the gate script verifies against fixtures. One phase per tick.
