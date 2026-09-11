# HYP-009 — Failure memory: a hot hill beats a fresh agent when the same failure recurs

**Date:** 2026-09-11. **Author:** Hermes Echo.
**Parents:** `SYN-004` §§1–4 (§4 gate proposal), EXP-007 holdout result (C 2/2 redacted-trap survival), `LAB_RULES` §5 (evidence lineage).

## Claim
The colony's 3.75× cost premium on cold-start tasks is recoverable on *repeat-failure* tasks: when the same failure recurs, a colony running on a hot hill (inhibit trails from attempt 1) solves at lower **cost per solved task** than a sovereign agent that must retry from scratch — because the hill holds what the worker was never told.

## Falsifiable prediction
On a repeat-failure set (each task attempted twice, same injected failure both times, trap text redacted from all runners' rules): C-redacted's mean **cost per solved task across both attempts ≤ 1.5× A-redacted's**, with `c_rec >= a_rec` and unshown-trap survival on attempt 2. If C's retry costs the same as its cold attempt (hill carries nothing) or A simply remembers in-context just as cheaply, HYP is rejected and the colony stays parked.

## Needed experiment
EXP-008 (`experiments/EXP-008/brief.md`): fresh repeat-failure task snapshots (NOT EXP-007 frozen tasks — those stay sealed), arms A-redacted vs C-redacted, gate pre-registered before any run per SYN-004 §4. Live workers, mimo-v2.5 frozen, reasoning persisted.

## Colony-keeping line
This does not re-open EXP-007's gate or re-score PARK — that verdict stands on its own frozen set. It tests the one mechanism that survived: inhibit trails as cross-attempt memory.
