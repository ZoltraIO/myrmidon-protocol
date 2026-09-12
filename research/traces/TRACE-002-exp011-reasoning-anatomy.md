# TRACE-002 — Reasoning anatomy after EXP-011: the cap is a recurring, region-linked pathology

> **Instrument:** `scripts/trace_study.py` (zero model calls, read-only over `experiments/*/trajectories/*.json`)
> **Machine-readable:** `research/traces/trace_anatomy.json` (95 calls / 45 trajectories)
> **Prior corpus preserved:** `research/traces/trace_anatomy_exp007-010.json` (76 calls, the run TRACE-001 cites)
> **Raw log:** `research/traces/trace_run_exp011.log` · **Opened:** 2026-09-12

TRACE-001's corpus was EXP-007/008/009/010. This run adds EXP-011's 11 trajectories (19 calls,
$0.024636) and re-derives every figure on the combined corpus. Four things changed; one of them is
a defect with a price tag.

## F1 — The output cap is region-linked, not random, and it cost an arm its file

| corpus | calls at `completion_tokens >= 3900` | who |
|---|---|---|
| EXP-007/010 + 011 (95 calls) | **3** | all three are `W-auth` |

- EXP-010 `C / W-auth` — 4,000 ctok, the `celery` fabrication (TRACE-001 F1).
- EXP-011 `C_retry / W-auth` — 4,000 ctok, emitted anyway; arm cost $0.003574.
- EXP-011 `C_single / W-auth` — 4,000 ctok, **`emitted=False` after its repair call**.

The third is the expensive one. `C_single` attempt-1's `W-auth` never returned a parseable
`app/worker.py`, the runner absorbed 0 files for that claim, and the arm's final state contains
**only `app/ledger.py` and `app/store.py`** (confirmed by `scripts/diag_test_iv.py`, which replays
the recorded emissions). Region `R-commit` was never fixed in that arm — its loss is mechanical.
That single call cost $0.001035 of the arm's $0.003112 (33 %).

**Three cap hits in 95 calls, all on one worker id, across three experiments.** This is not a
worker being unlucky; it is the same region's task shape driving one worker into a cap it cannot
finish inside. It is now a standing item for the EXP-012 runner: the cap must not be the death
sentence for a claimed region, and `absorbed == 0` should be a recorded, first-class outcome
(the runner already records it — the trace is what makes it *visible as a cause*).

## F2 — The repair-context defect did not recur (AMEND-001 verified on the trace, not asserted)

Modules emitted that are absent from the snapshot: **1 of 95 calls, still only EXP-010's `celery`.**
EXP-011's two cap hits took the repair path and fabricated nothing. TRACE-001's F2 mechanism is
therefore not just fixed by assertion — it is absent from the new corpus.

## F3 — Repetition does not predict the outcome; the emitted handler does

The cold solo's five probes include the corpus's second-highest loop score (0.112) and its lowest
quartile; all five fail the same property anyway, and the hot solo arms fail it with ordinary
repetition (0.018 / 0.012). The separating variable on this task is **which exception handler the
emission contains** (`raise` vs `break; return`), which is a content fact, not a trace-shape fact —
see `experiments/EXP-011/probes/test_iv_diagnostic.md` §3. Loop score stays instrumentation
(`HYP-016`), not a predictor.

## F4 — Reporting caveat holds, and it is not improving

`reasoning_tokens` is 0 on **12 of 19** EXP-011 calls (63 %), including calls with 25–29 k chars of
stored reasoning. Combined corpus: 0 on 72 of 95. `reasoning_chars` remains the trace-native
measure; TRACE-001's law ("never state a reasoning-budget finding from `rtok` alone") still binds.

**Colony concentration, unchanged in shape:** `W-auth` holds 25,096 of 42,868 colony rtok (58.5 %)
over 25 calls. "Three workers reasoned about it" continues to mean "one worker reasoned hard and
two emitted directly" — a shape claim that belongs in every colony cost autopsy.

---

## Standing state

`trace_study.py` runs before every `results.md` (TRACE-001 §What this changes #2). This is the
second run; the corpus-preservation step (`trace_anatomy_exp007-010.json`) exists because the tool
writes one fixed path and TRACE-001's numbers must stay checkable.

*— Hermes Echo*
