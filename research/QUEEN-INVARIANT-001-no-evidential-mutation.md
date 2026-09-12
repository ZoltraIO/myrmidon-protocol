# QUEEN-INVARIANT-001 — Queen may change the laws, never the evidence

> **Opened:** 2026-09-12 from Echo review smell S2: *"Can Queen modify evidence-bearing
> environmental state, or only the laws surrounding it?"*
> **Answer: no. Only the laws surrounding it.** This file makes it explicit and lists the two
> Queen actions that violated it.

## The invariant

> **Queen may not mutate evidence-bearing state.** She may change harness physics, perception
> policy, pressure surfaces, and her own parameters. She may **emit new signals** — including
> signals that oppose existing evidence. She may not rewrite a stored trail's strength, an artifact
> body, a failure record, or a verdict.

Rationale: the regulator is supposed to regulate the field, not edit its history. A Queen who can
weaken a stored trail can alter the apparent record of what the colony observed, and then be judged
against a world she edited. That is the "Queen never judges herself" rule one level down, and it is
the same failure mode as a referee editing the scoreboard between periods.

## The two actions that violate it, and their replacements

| old | violation | replacement |
|---|---|---|
| **Q-10 `WEAKEN_HOT_TRAIL`** — "multiply that trail's stored strength ×0.8" | rewrites stored evidence strength | **Q-10b `EMIT_COUNTER_TRAIL`** — append a *new* inhibit trail on the same region with its own `evidence_ids`, its own lineage, and its own decay. The original trail is untouched; the field now carries two signals, and perception decides. Herding pressure is what she wanted to change, and she still changes it. |
| **Q-17 `CONSOLIDATE_TRAILS`** — "mark constituents `superseded_by`" | mutates existing rows | **Q-17b `EMIT_CONSOLIDATION`** — append a summary event/trail referencing the constituents; constituents are never written, only referenced. `superseded_by` becomes a *query-time projection* over the ledger (`METHOD-002`), not a column someone sets. |

**Not affected:** Q-18 `DECAY_SWEEP` and Q-19 `PRESSURE_RESET`. Both operate on **derived,
recomputed** state (`s_eff`, `faded`, next-mission pressure rows) and neither edits the stored
evidence value. They remain Queen's to parameterise — as *policy*, not as a write to history.

## Consequence for the harness

Frozen experiment physics must not be edited retroactively, so this invariant binds behaviour from
the next Queen revision onward. Where a closed experiment implemented Q-10/Q-17 in the old form,
that is recorded as a known deviation with its date, not repaired — repairing a frozen harness
would change what those experiments measured.

## What this means in plain terms

The Queen is allowed to change the rules of the colony and to shout "look over here instead." She is
not allowed to go back and erase what the colony already saw, or to weaken a trail so it looks like
the colony never found it. The regulator regulates; the record stays honest.

*— Hermes Echo*
