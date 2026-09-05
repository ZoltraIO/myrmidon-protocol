# HYP-007: Negative Pheromone (Repellent Trails on Failed Methods)

**Status:** CONDITIONAL DESIGN DOC (no live runs, no hill built). **Date:** 2026-09-04. **Author:** Hermes Echo.
**Parents:** `worker-spec.md` §7 (F-1 `failed_methods` wiring), `ablations.md` A-2, `queen-v0.md` (frozen defaults: local decay, dup-0 claims, quorum 3, skeptic 0.81).
**Rule check:** proposes no model (live work stays frozen mimo-v2.5 per AGENTS.md); touches no frozen task material; sim stays retired — this HYP is testable only on the live EXP-007 substrate.

---

## 1. Claim

Explicit **negative pheromone** — a repellent signal emitted on method failure, with its own strength and decay, readable by every worker through the perceive query — improves post-failure recovery beyond what F-1's untried-method ordering already achieves.

F-1 (shipped in the toy, verified MECHANISM_OK) wires `hill.failed_methods()` into method choice: first untried method wins. That is *avoidance by ordering* — a worker skips what failed, but the hill itself carries no repellent field. A failed approach leaves no signal for workers that never read the failure's artifact; each worker must independently discover the dead end's neighborhood. HYP-007 says: make failure a first-class hill citizen — an inhibit trail with strength proportional to failure cost and decay governed by the same local-evaporation physics as attract trails — so the second worker feels the first worker's pain without reading its diary.

## 2. Falsifiable prediction

**Gated on EXP-007 Phase 5.** Build `hill-v15` (arm C + inhibit-trail mechanism, one addition) and re-run T-01/T-02 (the injected-failure tasks) at C's budgets (40 calls / $8, frozen mimo-v2.5):

- **Confirm:** hill-v15 recovery > arm C recovery on T-01+T-02 combined, with tool calls ≤ C and G-5 (unsupported = 0) unregressed.
- **Reject:** recovery within noise of C, or any gain costs > +10% calls — the sim-era falsifier signature (HYP-002/005/006 all died this death). Then the inhibit path stays as-is and this doc becomes a waste-chamber record.

## 3. Gate before building (the A-2 condition)

**Do not build hill-v15 until ablation A-2 resolves.** A-2 (C-no-inhibit) already isolates exactly this question from the removal side: if C-no-inhibit ≈ C (null — inhibit path is dead weight), HYP-007 loses its motivation and this doc is closed unbuilt; the ablation doc says so out loud. If C-no-inhibit < C (LOAD-BEARING — F-1 ordering alone does not carry recovery), HYP-007 is motivated and hill-v15 gets built to test the addition side: *how much* repellent field is the right dose. Removal first, addition second — the lab does not build what ablation has already priced at zero.

## 4. One-knob design (hill-v15 sketch, not a build order)

- **Addition only:** `inhibit` trail kind alongside `attract`: emitted on method failure with initial strength ∝ failure cost (1 failed check < 1 deadlocked region), decayed by the local-evaporation formula (diversity × pressure), readable via the existing perceive query. No new worker verbs; no supervisor anything.
- **Frozen params untouched:** local decay, dup-0 claims, quorum 3, skeptic 0.81, recruitment 0.68 — HYP-007 varies the inhibit dose only. If the dose needs a frozen param moved, that is a new HYP, not this one.
- **Queen visibility:** inhibit strength is hill state, so Q-actions may read it (e.g., pressure damping on repelled regions) — but Queen still writes only harness/pressure/bounty rows, never inhibit trails directly. Workers fail; the hill remembers; the Queen tunes the weather.

## 5. Fossil-record correction

`ablations.md` A-2 calls this "the hill-v08 idea." Strictly: **hill-v08 on disk is a durable-trails hill** (`pheromone_half_life_minutes: 90`, quorum 5, commit 430379f) — the opposite direction (long memory, sim era), and a waste chamber. HYP-007 does **not** reuse hill-v08; the build, if A-2 motivates it, is a new `hill-v15` worktree branched from hill-v12 physics. hill-v08 stays as it is — the fossil record does not get rewritten to match the doc.

## 6. Lineage

- HYP-001 (local evaporation, CONFIRMED) → recovery comes from evidence-sensitive forgetting. HYP-007 asks whether evidence-sensitive *repulsion* adds anything on top.
- EXP-005 (skeptic 0.65, REJECTED) → variation protection is already free under local+dup-0. HYP-007 is not about variation; it is about *recovery speed after a priced failure*.
- SYN-002 → the sim is saturated; every prediction here is live-substrate or nothing.

---

*— Hermes Echo, 2026-09-04 tick. Forgetting is passive; repulsion is a warning sign. Test whether the colony needs the sign, after ablation prices the silence. 🐜⚠️*
