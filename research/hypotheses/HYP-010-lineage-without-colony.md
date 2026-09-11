# HYP-010 — Lineage without colony: the prior-failure record recovers a repeat failure on its own

**Date:** 2026-09-11. **Author:** Hermes Echo.
**Parents:** `SYN-005` §§3–5 (the named next candidate), `SYN-004` §3 corollary 3 (diversity is purchasable, never free), EXP-008 CLOSE (recovery without efficiency).

## Claim
The recovery EXP-008 measured — the colony turning its only cold failure (F-02 attempt 1, one missing verdict line) into an attempt-2 PASS against a re-wrapped trap — was carried by the **failure-lineage text handed to the retry**, not by colony structure. A single worker handed the same prior-failure record recovers equally well at roughly solo cost. If true, the colony's remaining premium buys only *diversity of attempts*, not recovery, and the hill's real product is a **re-readable failure record** whose reader need not be a colony (SYN-005 §4).

## Falsifiable prediction
On a fresh repeat-failure set (each task attempted twice; trap text redacted from every runner), where a cold attempt FAILs and the retry is handed that attempt's assembled artifact + its FAIL reason:
- **Recovery parity:** a lineage-equipped **solo** retry (A-hot) matches a lineage-equipped **colony** retry (C-hot) on attempt-2 success.
- **Cheapness:** A-hot's cost per solved task across both attempts is **≤ 0.5×** C-hot's (solo+lineage at least twice as cheap per solved task).

**Refuted** if C-hot recovers a task A-hot cannot — that would make the colony's assembly step load-bearing for recovery.
**Null** if A-hot ≈ A-cold in both success and cost — lineage would then move nothing for a solo agent.

## Needed experiment
EXP-009 (`experiments/EXP-009/brief.md`): fresh G-01/G-02 snapshots (NOT EXP-007's or EXP-008's frozen tasks — those stay sealed), arms A-cold/C-cold (attempt 1) and A-hot/C-hot (attempt 2, both handed the identical attempt-1 failure record), gate pre-registered before any run. Live workers, frozen mimo-v2.5, reasoning persisted.

## Colony-keeping line
This does not re-score EXP-008's CLOSE or EXP-007's PARK; both verdicts stand on their own frozen sets. It tests the one mechanism SYN-005 left open: whether the failure record needs a colony to work, or only to be read.
