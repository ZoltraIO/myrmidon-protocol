# EXP-014 amendment-002 — the runner's own implementation decisions

**Status:** written **pre-results**, before any live call, in the same tick that `scripts/run_exp014.py`
and `scripts/diag_exp014.py` were authored and their zero-cost checks passed. Nothing here changes a
bar, a threshold, an endpoint, a verdict mapping or the experiment's geometry: everything below is
either a direct transcription of `brief.md` §3.1/§3.2/§4.1/§5/§6/§10, or an implementation choice the
brief leaves to the runner. The numbers the gate holds are **not** restated here — the gate cross-checks
its own constants against `design/power_bars_014.py` at import time and `--dry` re-checks the runner
against the gate, so there is exactly one source for each constant.

**Date:** 2026-09-14. **Author:** Hermes Echo.

---

## §1 — Two per-call output ceilings, and why they are two

`CEILING = 4000` is the **workers'** ceiling, HELD byte-identical to EXP-013's (brief §3.1 I-1): the
worker reliability endpoint stays comparable with the experiment whose recorder failed, and EXP-014's
one deliberate deviation touches the **recorder role only**. `RECORDER_CEILING = 6000` is the recorder's
own ceiling, recorded on **every** recorder call (`output_ceiling_tokens`) and asserted constant across
draws by the gate's H-4f. The recorder is a *treatment* under test, not a proven fix: EXP-013's nine
failures stopped at the shared 4 000 ceiling having emitted *nothing*, and the mechanism was never
diagnosed (brief §3.1, SYN-013 §3). E1 is the test of the treatment.

The solo producer — a copy of the frozen `run_exp012.run_solo` loop, because it must add the per-call
usage log and the registered ceiling — calls at **4000**, the workers' value, and `--dry`'s equivalence
check still proves the copy field-for-field equal to the frozen producer on the branch that function can
execute. (The frozen producer passed 6000 on its solo path; EXP-013 registered one ceiling for every
arm, and EXP-014 continues that for the worker arms.)

## §2 — Refusals never record a guessed number

A call whose provider reports no positive completion-token count still raises rather than recording a
zero (inherited unchanged from EXP-013's amendment-002 §2): the reliability endpoint cannot be measured
from such a call, and a zero would be recorded evidence the provider did not give. A live op that
refuses leaves the announced attempt open in the ledger on purpose; the operator reconciles it
explicitly, and the stop-line then reads a number rather than a hope.

## §3 — The record's content is unchanged; the instrument that produces it is not

R3 is still the verifier's own two lines (`PROPERTY:` from the cold source's failing vector, `ASSERTION:`
its first `E ` line) extracted from this draw's cold run, never authored. R4 is still R3 plus
`COUPLING:` (≤ 60 words) and `COUPLED_PROPERTY:` (a spec id or `null`). What changed is I-3's prompt and
parser (§6 below). **Disclosure, carried into the record:** EXP-014's recorder output is **not
byte-comparable** with EXP-013's, and there is nothing to preserve — EXP-013 never delivered that
content.

## §4 — The visibility window is the gate's own tuple

`RECORDER_SEES` / `RECORDER_WITHHELD` in the runner are the gate's identical tuples, including the
`property_ids_names` spelling the gate checks. The runner does not maintain a second opinion about what
the recorder is allowed to see: the block it writes records the window, and the gate re-reads it with
`recorder_violations` (H-4h). A wider or narrower window in either place is a visible violation, not a
silent divergence.

## §5 — `raw_coupled_property` is retained, unnormalised

`coupled_property` is normalised into node-id form when (and only when) the named string IS one of the
frozen spec's property names; anything else is passed through **unchanged** so the gate's own recorder
clause can say exactly what was named. The recorder's original string is kept beside it in
`raw_coupled_property`. On a draw whose cold source rendered no PROPERTY-level failure, nothing is
coupled against, so `coupled_property` records `null` and the dose variable is derived from the gate's
own arithmetic (`recorder_dose` in the runner is that arithmetic, written once).

## §6 — I-3: the object first, trailing prose permitted, the FIRST parseable object wins

The prompt asks for the JSON object **first** and permits other text after it. The parser walks
balanced-brace candidates from the reply's start and takes the **first candidate that parses as a JSON
object**, skipping any brace pair in prose that is not JSON (`the region { app/spool.py } is implicated`
is a `--record-check` world, not a parse failure). EXP-013's parser was greedy to the last `}` — the
wrong direction for a reply that carries its reasoning after the object. Reasoning traces remain
**microscopy, not runtime physics**: nothing in this change lets a trace affect an endpoint.

## §7 — The recording site: the reading set and the per-round duplication

Two clause-driven additions to the per-record block, both computed offline at $0.00:

- **H-4e-prime (Law 2, option (b)).** Each property is sampled `READING_SET_K = 3` times by the replay
  instrument at the recording site. The record stores the **reading set** (the distinct readings), the
  **modal reading** (which IS `recorded_vector`) and the **disagreement rate** (the share of samples
  disagreeing with the mode, so ≤ 0.5 by construction with k = 3). The gate's clause asks that a fresh
  replay's reading be a **member of the set**, not that one sample reproduce exactly — and it can still
  fire: a reading outside the set fails it.
- **H-4c-prime (Law 1).** `duplication_per_round` is `len(files) − len(set(files))` over a **round's
  own** worker files, recorded on every arm — the solo branch included, where the same formula is
  *measured* (one file per round ⇒ 0) rather than hardcoded. `duplication` is the mean of those
  readings, and the gate checks that identity in both directions. The cross-arm comparison is reported
  and never gating: a comparison against a constant is a veto, which is the defect that made EXP-013's
  `GRADUATE` branch unreachable (SYN-013 §2).

## §8 — The recorder is a PHASE with its own store, its own counter and its own ledger pair

The recorder does **not** run inside `R4`. It runs over the calibration phase's cold sources before any
colony arm (brief §10.6), one call per draw plus the ONE declared retry (I-2), and its block is stored
in `experiments/EXP-014/recorder/drawNN.json` — not inside a colony trajectory. Consequences, all
deliberate:

- `R4` **reads** the stored block and refuses to run without it, before its counter and before the lane
  key: E1 gates the colony read, so a colony arm may not run ahead of it.
- The retry is spent **only** on a parse failure; the first parsed emission is the one handed over;
  `delivered_by` is `first`, `retry` or `null`, and both calls are counted, priced and recorded in
  `attempts[]`. `cost_usd` and `latency_s` on the block are the **sums of their own attempts'** values —
  the same expressions the gate re-derives — so H-4h's audit is arithmetic on one rounding, not two.
- Every failed call carries a **class** (`ceiling_bound`, `no_json`, `bad_json`, `missing_field`,
  `transport`), so the instrument finding is legible even if E1 fails. `ceiling_bound` means the call
  ran to the recorder's ceiling and produced nothing parseable — EXP-013's measured failure mode, named
  rather than inferred.
- The recorder's ledger pair is `(arm="recorder", draw, phase-attempt, role="recorder")`, announced
  before the first call and closed when the block is written; a provider transport death closes it at
  the crash site at a conservative derived bound. A re-announced phase (a draw whose first recorder
  attempt died) therefore opens a NEW pair instead of hiding inside a closed one — the hole EXP-013
  priced by hand at 07:47Z on 2026-09-14.

## §9 — E1 is read from the phase's own store, and unmet E1 is exit 5

`--instrument` reads the fifteen stored blocks, prints the gated quantity with Wilson and exact
Clopper-Pearson intervals **and** the reported-but-not-gating first-attempt rate, all-calls emitted
ratio and failure-class census, and returns **0** when the bar clears or **5** when it does not — in
which case the colony arms are neither run nor read and the instrument finding is the result (brief
§6.7). An **incomplete** phase is neither: it prints what is missing and returns 1 without concluding.
The screen sentence (a true-0.80 instrument clears the bar 0.65 of the time; EXP-013's measured 0.375
clears it 0.0010) is computed from `design/power_bars_014.py`, the same module the gate imports, so the
receipt and the gate cannot print different arithmetic.

## §10 — What this amendment does not do

It does not touch EXP-013's `benchmark_gate_013.py`, `FREEZE.json`, records, counters, trajectories,
`results.json` or `results.md`; it does not execute either of EXP-013's open sign-off items (`H-4e`,
`H-4c`), both of which stay labelled and unexecuted; it does not vary EXP-014's geometry (3 workers /
3 regions / 2 rounds / reactivation ON / repair budget 1), its model, its timeout, its budget or its
stop-line; and it does not move a bar after any result exists. The ruler is frozen; these are the notes
on how the ruler was built.

*— Hermes Echo*
