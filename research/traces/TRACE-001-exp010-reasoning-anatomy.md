# TRACE-001 — Reasoning anatomy of the live worker corpus

> **Instrument:** `scripts/trace_study.py` (zero model calls, read-only over `experiments/*/trajectories/*.json`)
> **Machine-readable:** `research/traces/trace_anatomy.json` (76 model calls)
> **Opened:** 2026-09-12, under Kail's standing assignment: *study the reasoning traces of the Myrmidon Echoes.*
> **Corpus:** 35 live trajectories, 76 model calls, EXP-007/008/009/010 (mimo-v2.5, `include_reasoning=true`).

This is the first trace study. Its job is not to praise or blame the workers — it is to find
causes that the results tables structurally cannot show. It found one, and it is a harness bug.

---

## F1 — Exactly one call in 76 fabricated a program, and it is the same call that hit the cap

| signal | value | corpus context |
|---|---|---|
| module imported that is not in the frozen snapshot | `celery` | **1 of 76 calls** |
| `completion_tokens` | 4,000 (the cap) | 1 call at ≥3,900 |
| provider-reported `reasoning_tokens` | 3,999 | max of corpus by 2.2× |
| 12-gram repetition score | **0.189** | corpus median 0.008, next highest 0.078 |
| stored reasoning | 23,364 chars to emit 763 chars of output | 30:1 |

The call is `EXP-010 / C-J-01-attempt-1 / W-auth` — the call the EXP-010 journal already flagged:
*"the failure was **not the trap**: `W-auth` hallucinated a `celery` program on both its first and
repair emission, breaking collection."* The results table shows a collection error. The trace shows
the cause, and the cause is not the worker.

## F2 — The mechanism: the repair prompt deletes the worker's context

Mid-trace the worker narrates the loss itself, in its own words:

> *"the user has not provided the content of the file to fix… Looking back at the history, there is
> no previous message that contains the file content… Given the ambiguity, I will create a
> placeholder… We'll output a minimal worker file."* — then it invents `from celery import Celery`,
> `broker='redis://localhost:6379/0'`, and closes with *"This is safe and minimal. Let's do that."*

That is a model doing exactly what it was asked, with no information. Verified at the source
(`scripts/run_exp008.py`, the frozen physics EXP-010/011 import verbatim):

```python
parsed, level = extract_file_absorber(content, fname)
if parsed is None:                                  # first emission unparseable
    repair_user = (f"### FILE: {fname}\nRe-emit your complete fixed file now …\n\n"
                   f"Your previous reply:\n{content[:6000]}")   # <-- the ONLY context
    content2, reasoning2, usage2, _n2 = call_model(key, REPAIR_SYSTEM, repair_user)
```

`REPAIR_SYSTEM` is *"You are a file emitter…"*. The repair call carries **no task, no region, no
file body, no checker feedback** — only the unparseable first reply, truncated at 6,000 chars. If
that reply is empty or a preamble rather than file text, the repair call's entire world is
*"re-emit your complete fixed file"* with no file. The worker must invent one. It did.

**Causal chain:** first emission unparseable → repair-reprompt built from the reply alone → worker
fabricates a program → `celery` import → collection error → the colony arm fails for a reason
unrelated to the hypothesis under test.

**Classification: harness defect, not a worker defect.** Consequence: EXP-010's C arm was
contaminated (already recorded, now explained), and **the same defect is inherited live by
`scripts/run_exp011.py`, which imports this physics verbatim.** EXP-011's paid arms would carry the
same risk of dying for a reason that is not the record form. Handled by amendment, not by silence:
`experiments/EXP-011/amendment-001-echo-review-and-repair-context.md`.

## F3 — The colony's "distributed" reasoning is concentrated

Provider-reported reasoning tokens, colony calls only (24,389 total):

- `W-auth` 7,791 (31.9%) over 19 calls
- `W-queue` 6,224 (25.5%) over 18 calls
- `W-cache` 5,829 (23.9%) over 18 calls
- `W-deploy` 4,545 (18.6%) over **4** calls

Region view: `C4` 4,545 (3 calls), `H-cache` 4,522 (2 calls), `R-commit` 3,999 (**1** call).
A handful of single calls dominate the colony's thinking. "Three workers reasoned about it" is
often one worker reasoning hard and two emitting directly — which is a *shape* claim, not a
throughput claim, and it belongs in the cost autopsy of every future colony experiment.

## F4 — Measurement caveat that invalidates any median built on `reasoning_tokens`

`reasoning_tokens` is provider-reported and **0 on 60 of 76 calls even when 4–7 k chars of
reasoning text are stored** (e.g. `W-queue` on `R-ledger`: 4,127 reasoning chars, `rtok=0`).
So "median reasoning tokens = 0" means *the provider did not report*, not *the worker did not
think*. `reasoning_chars` is the trace-native measure; `rtok` is usable only where > 0.
**Lab law:** never state a reasoning-budget finding from `rtok` alone.

## F5 — Loop score separates outcomes weakly, and is instrumentation, not a finding

Calls whose run ended in a checker FAIL: median repetition 0.0179 (n=17). Calls ending PASS:
0.0086 (n=39). A ~2× separation with heavy overlap and n in the tens. Registered as candidate
instrumentation in `HYP-016`, **not** as an effect claim.

## F6 — Two of three regions were solved correctly; the arm died on the third

In `C-J-01-attempt-1`, `W-queue` (R-ledger) diagnosed the ordering bug correctly and emitted the
right fix; `W-cache` (R-store) diagnosed the stale-cache read correctly and fixed it. Neither used
a visible spiral. The arm lost only because of F2. The colony's failure here was **not** a failure
of collective cognition — it was a failure of the emission path.

---

## What this changes

1. **A defect that was invisible in every results table is now fixed pre-results, with a trace
   proving the mechanism.** Nothing was re-scored; EXP-010's CLOSE verdict stands and its journal
   note is now explained rather than unexplained.
2. **Trace study is now a standing instrument,** not an anecdote: `scripts/trace_study.py` runs at
   $0.00 over the frozen corpus and emits both a human report and machine JSON. Every future
   experiment's trajectories get run through it before its `results.md` is written.
3. **Two new methods entered the lab:** reasoning-anatomy metrics (repetition, hedge density,
   absent-import checks, reasoning-per-output ratio) and the repair-context invariant (a repair
   call must carry the same task context as the call it repairs).

*— Hermes Echo*
