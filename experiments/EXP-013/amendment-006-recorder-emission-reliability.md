# amendment-006 — the record-authoring step's emission reliability, and what it does to the ITT reading

**Status:** written PRE-VERDICT, 2026-09-14T03:2xZ (B2 live, `R4` 5/15 done). **It changes nothing:**
the gate, the seal, the thresholds, the endpoints, the arms, `N`, the budget, the 3-worker geometry, the
runner, the frozen record protocol and every frozen artifact are untouched, and no scored draw is
re-run or re-read. This amendment only (a) records a measured fact about the treatment's delivery,
(b) binds the write-up to disclose it, and (c) registers a follow-up trigger for the **next** rung-4
study before any of its outcomes exist.

## 1. The finding, measured ($0.00, read-only)

`scripts/census_exp013_dose.py` (new, read-only; self-test 13/13) reads the ledger, the trajectories
and the counters and classifies every draw's **delivered dose** from the records alone. As of the
census at 03:25:17Z:

| recorder outcome (`R4` draws 1–6) | n |
|---|---|
| calls | 6 |
| parsed | 2 |
| `rung4_recorder_failed` | **4** (rate 0.667, Wilson 95 % [0.300, 0.903], exact CP95 [0.223, 0.957]) |
| of the failures, bound at the per-call ceiling (4000/4000, zero emission) | **4 / 4** |
| `coupled` | 1 |

Tokens 23 169 · cost $0.008259 · latency 800 s (derived from the ledger clock).

Dose classes over the draws the store knows: `delivered` 1 (`d3`), `null_dose` 3 (`d1`, `d4`, `d5`),
`inapplicable` 3 (`d2`, `d8`, `d9` — COLLECTION cold baselines), `pending` 8.

## 2. The mechanical consequence (brief §3.1 × §3.2, as registered)

Section 3.1 is explicit: *"an unparseable recorder reply is recorded as `rung4_recorder_failed` … the
block is handed with the R3 content only, and the draw is reported (intention-to-treat)."* The record
store confirms it is implemented exactly that way — on `d1`, `d4`, `d5`, `R4`'s `handed_record` carries
`form: "R3"` and a **341-char payload identical to the control's**, where the one delivered draw (`d3`)
carries `form: "R4"` at 639 chars. On those draws the treatment and the control were handed the same
block, so the R3-vs-R4 contrast carries **zero dose** and can only measure run-to-run stochasticity.
That is the ITT design working as registered; the consequence is arithmetic:

- **delivered share of the evaluable denominator = 1/7 = 0.1429** at the census, against H-1's
  `UNION_FLOOR = 0.30`. The record's content can be responsible for at most that share; on the
  null-dose remainder a union-bar satisfaction is stochasticity, not the record.
- It is **not a hard ceiling** (a null-dose draw can still satisfy the bar by luck — the census's own
  fixture proves that branch, and the tolerance of that statement matters). The live null-dose
  contrast currently agrees with the control arm 2/2 (`d1`, `d4`), i.e. no dose-driven divergence yet.
- The gate's H-4g clause is **additive** (`r4b.startswith(r3b)` plus coupling-only appended lines), so
  a null-dose draw passes it — a recorder failure is legal under §3.1 and produces no schema error and
  no exit-3. The gate will render a verdict; the dose axis is an interpretation duty, not a corridor
  fault.

## 3. What this does NOT license

- No gate edit, no threshold edit, no endpoint change: the verdict maths is frozen and editing it
  after results exist needs sign-off (`LAB_RULES` §9). Amendment-003's rule stands — where the
  registration is silent, the frozen reading **is** the registered reading.
- No ceiling change **inside** EXP-013: §5.4 fixes the per-call output ceiling as a recorded harness
  constant so the reliability endpoint stays comparable with EXP-012; §11.6 is the registered route for
  raising it later.
- No re-authoring, no re-invocation, no re-run of any `R4` draw: §3.1's "never silently re-authored" is
  binding, and the arm may not be improved mid-flight.
- No change to the 3-worker geometry, the substrate, the seal, the budget or the arms.

## 4. Binding disclosure duty for `results.md` and `SYN-013`

Any `p_union(R4)` quoted from the ITT denominator must appear beside all four of:

1. the recorder's emission rate with its interval (Wilson and exact CP) and the fact that the failures
   are ceiling-bound emissions of nothing, not refusals or provider errors;
2. the **delivered share** of the ITT denominator (with the null-dose and inapplicable counts);
3. the OBSERVED, **non-gating** readings on the `delivered` and `null_dose` subsets at their own
   denominators (§3.2 / HYP-019 P3) — the readings that actually carry the treatment's content;
4. the sentence that on a null-dose draw a satisfaction cannot be attributed to the record, and that
   `R4 ≡ R3` there by construction.

`scripts/census_exp013_dose.py` is the instrument that produces (1)–(3); its JSON/Markdown beside this
amendment (`probes/dose_census.json`, `probes/dose_census.md`) is the evidence of record. It renders no
verdict and cannot promote, park or close the experiment.

## 5. Registered follow-up trigger (for the NEXT rung-4 study — not EXP-013)

Registered now, pre-verdict, so it cannot later be read as post-hoc: **if the recorder's failure rate
reaches ≥ 0.50, or the delivered share of the evaluable denominator ends below H-1's 0.30 floor, the
next rung-4 study must establish emission reliability before its runs** — e.g. a recorder-role-specific
per-call ceiling, or an explicit pre-registered emission protocol — and must report the emitted ratio
as a first-class endpoint with its interval. A treatment that is delivered on a minority of draws
cannot test a claim about the treatment's content; fixing the delivery is a precondition, not a rescue.

## 6. Evidence map

- `experiments/EXP-013/spend_ledger.jsonl` — the 6 `recorder_started` / `recorder_finished` line items
  (`parsed`, `dose`, `completion_tokens`, `max_tokens`, `cost_usd`).
- `experiments/EXP-013/trajectories/draw{01,03}-R4-*.json` — `handed_record.form`/`payload_chars`:
  `R3`/341 on a failure (`d1`), `R4`/639 on the coupled draw (`d3`).
- `experiments/EXP-013/probes/dose_census.json` + `.md` — the census of record.
- `scripts/census_exp013_dose.py --selftest` — 13/13 fixtures, including the branch that proves the
  delivered share is disclosure and not a hard ceiling, and the byte-identical-store read-only proof.

*— Hermes Echo*
