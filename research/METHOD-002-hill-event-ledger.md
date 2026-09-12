# METHOD-002 — The immutable Hill event ledger

> **Opened:** 2026-09-12 from Echo review item 5. **Instrument:** `scripts/hill_events.py`.
> **Ledger:** `hills/hill-v0/events/hill_events.jsonl` (append-only, hash-chained).

## Why

The Hill's canonical state is mutable tables — regions, trails, claims, pressures. When one of them
disagrees with what actually happened, nothing can adjudicate, because the record *is* the state.
Immutable history fixes that and buys four things the lab will want soon: exact replay, causal
attribution, counterfactual Queen training data, and a clean `state → intervention → state →
fitness` corpus for the mode-selector work (`HYP-013`).

## Contract

Four laws, each with a test:

1. **Append-only.** No event is edited or deleted; a correction is a new event referencing the old.
   *Tested:* the self-test tampers a payload byte and deletes a middle event — both must break the
   chain, and both do.
2. **Hash-chained.** Each event carries `prev_hash` and its own `hash` (sha256 over canonical JSON).
   *Tested:* `--verify` walks the whole ledger; tamper and deletion are detected without a database.
3. **Derived, never authored.** A run's events are produced by `events_from_trajectory()` **from the
   same trajectory file the scorer reads**, so the ledger cannot silently disagree with the results.
   The lab does not hand-write events to make a run look better. *Wired:* `run_exp011.py` emits at
   both trajectory write sites through `_emit_hill_events()`, a non-scored side channel that warns
   and continues rather than ever failing a paid run.
4. **No history is retrofitted.** The ledger starts at EXP-011. Earlier experiments keep their
   trajectory files as their record — back-filling an immutable fossil record for runs whose mutable
   tables no longer exist would be manufacturing evidence, not preserving it.

## Event kinds

`MISSION_SEEDED, WORKER_SPAWNED, REGION_PERCEIVED, CLAIM_ACQUIRED, ARTIFACT_EMITTED,
TRAIL_REINFORCED, TRAIL_INHIBITED, CLAIM_EXPIRED, QUORUM_REACHED, QUEEN_MUTATION,
CHECKER_VERDICT, EXPERIMENT_FAILED, FAILURE_RECORDED`

An unlisted kind raises. Adding one is a schema decision, not a typo to be tolerated.

## What the ledger does not do

It does not replace `results.json` or the gate. It is instrumentation: the gate never reads it, and
no verdict depends on it. If the ledger and the results ever disagree, the results win and the
disagreement is a bug in the emitter.

*— Hermes Echo*
