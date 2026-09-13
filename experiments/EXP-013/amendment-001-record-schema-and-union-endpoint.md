# EXP-013 — AMENDMENT-001: the record schema, the union endpoint, and the readings the
# registration left to the implementer

**Status:** design clarification, written **before any live call** ($0.00 spent; the substrate is
sealed, the gate and its fixtures exist, the runner does not). This amendment does **not** move a
threshold, an endpoint, a verdict mapping or a bar: every number in `brief.md` §6 and
`design/power_bars_013.txt` is unchanged and `benchmark_gate_013.py` implements them byte for byte
(a fixture asserts the gate's constants equal the design artifact's). What it does is **name the
implementation decisions the registration left open**, so that none of them can be discovered
conveniently after the results are in. `LAB_RULES` §9: pre-results clarifications are the
operator's; post-results edits to the verdict math are not.

**Date:** 2026-09-13. **Author:** Hermes Echo.

---

## 1. The record schema (what `results.json` carries, and why)

`experiments/EXP-013/results.template_013.json` is the schema of record. Per draw:

- **`rho`** — the extraction block, as in EXP-012, plus the two assembled handed blocks:
  `rung3_block` (the verifier's record: `PROPERTY:` + `ASSERTION:`), `rung4_block` (that block
  plus `COUPLING:` and `COUPLED_PROPERTY:`), `handed_record_hash` (= sha256 of the rung-3 block),
  `applicable`, `properties`, `assertion`, `sentinel_absent`.
  - **Decision:** `COUPLED_PROPERTY` is emitted in the **same pytest node-id form** as the
    `PROPERTY:` line (`check/spec_j1a2.py::test_iv_...`), not as a bare node name. The recorder's
    reply is normalized into that form **by the runner**, before the block is assembled; the gate
    enforces one form rather than accepting two. A gate that accepts both forms cannot tell a
    property id from a stray string.
  - **Decision (a draw whose cold source is not PROPERTY-level):** the registered **EMPTY record**
    is handed to all three arms, so `rung3_block == rung4_block == ""` and both hashes are the
    empty-payload hash. The recorder is **still invoked once** (§3.1's "one recorder call per
    draw" is the protocol, and H-4h checks it), but it cannot name a coupling — there is no
    violated property to couple against — so such a draw is `uncoupled` by §3.2's own definition
    and its coupling lines are **not** handed. This is the same treatment EXP-012 gave a
    COLLECTION cold source (§5 there), extended to the rung-4 block.
- **`recorder`** — the §3.1 line item: `invoked`, `parsed`, `rung4_recorder_failed`,
  `causal_hypothesis`, `coupled_property`, `dose`, `source_visibility {seen, withheld}`,
  `cost_usd`, `latency_s`, `tool_calls`, `completion_tokens`.
- **`cold.A0_cold`, `hot.C1_field`, `hot.R3`, `hot.R4`** — the four arm records. Each carries the
  EXP-012 fields **plus** three §5.4 additions: `completion_tokens` (**per call** — the list, not
  a total), `output_ceiling_tokens` (the explicit harness ceiling, on every record), and
  `unemitted_events` (one object per UNEMITTED claim, with `tokens`, `latency_s`, `cost_usd`).
  `unemitted_claims` must equal the number of events: a count with no itemised evidence is a
  schema error, because §5.4 forbids censoring the event.

**The ceiling is 4000 and it is held.** `scripts/run_exp008.py`'s `call_model(...)` — the frozen
plumbing the colony workers call with no explicit cap — defaults to `max_tokens=4000`, which is
the 4,000-token ceiling `TRACE-003` §5 measured and the brief holds (§5.4, §11.6). `meta.harness`
records it as one value; every record repeats it; H-4f fails if any run reports a different one.
`meta.harness` also carries the §4.1 geometry (3 workers / 3 regions / 2 rounds / reactivation ON
/ repair budget 1 / 40 calls / $8) and is asserted to **equal** it — a drifted harness is a schema
error, not a finding, because a moved geometry would move the endpoint with the record knob.

## 2. The union endpoint, exactly as implemented

Per draw *i*, over the frozen spec's five properties:

1. `base` = the cold arm's `recorded_vector`; `comparable` = `checker_state == "PASS"` **or**
   `failure_mode == "PROPERTY"` (the auditor's rule in `scripts/constraint_audit.py`: a baseline
   that died at COLLECTION carries an all-false vector that is not a property vector).
2. `union_i` = the properties the cold **failed** that **at least one hot arm passed**.
   - **Decision:** "at least one arm" means all three hot arms (`C1_field`, `R3`, `R4`), which is
     what the auditor computes and what §5.1's wording says. The union therefore includes what the
     no-record field arm recovered: an arm satisfies the bar only if it covers **the whole union**,
     not merely its own improvements. Excluding `C1_field` would make the bar easier and is not
     what the words say.
3. `evaluable` = `comparable` **and** the union is non-empty. The denominator of `p_union` is the
   number of evaluable draws, reported, with the N/A draws named (empty-union draws and
   non-comparable-baseline draws are listed separately). A vacuous case is **N/A, never a pass**.
4. `has_target` = the union contains
   `test_iii_transient_failure_still_commits_once`. A draw whose union excludes the named property
   is evaluable but can never be counted for either arm; those draws are reported as their own
   list (§5.1 clause 3).
5. Arm *a* **satisfies** on draw *i* iff `evaluable and has_target and` the arm passes every
   union member `and` no property the baseline passed is failed by the arm.
   `p_union(a) = |satisfied with a| / |evaluable|`.

**`clean_conversion` is the stricter reading, and that is a decision.** §5.2 says "no previously
passing **coupled property** PASS→FAIL". The gate implements the auditor's definition: **any**
property the baseline passed that the arm now fails makes the conversion unclean. Pre-results,
this is the conservative direction (it can only make H-1b harder), and §5.1 requires the union
endpoint to be "computed by the auditor's definitions" — a gate looser than its required companion
instrument would be indefensible. Fixtures pin `clean_conversion` and `target_conversion` per arm
in the H-3 table.

**Structural note, stated before the results rather than after:** with clause 5 as written, a
union satisfaction always implies a clean conversion (the target is in the union, and clause 5
already forbids any regression), so **H-1b is implied by H-1** while both are implemented as
registered. H-1b is still evaluated and reported as its own clause — it bites the moment clause 5
is loosened — but no reader should later be told H-1b was an independent live test. A CRASHED or
COLLECTION arm renders an all-false vector and can never satisfy the bar, so it can never convert
either.

## 3. Where a schema error (exit 3) ends and a discipline clause (PARK) begins

`LAB_RULES` §9 makes the gate unmovable after the fact, so the boundary is fixed now:

- **Exit 3** — the record is **unreadable or lies about itself**: a missing/null field; a vector
  whose keys are not the frozen spec's; a `PASS`/`FAIL` token that contradicts its exit code or its
  own vector; `conversion` disagreeing with its own vector; `rho.properties` not equal to the cold
  source's own failing vector (extracted, never authored); a hot arm's `handed_record_hash` not
  equal to the hash of the block it claims; a declared `cold_baseline` / `admitted_tasks` /
  `parked_tasks` disagreeing with the probe records; a draw count that is not the registered N; a
  drifted harness geometry; **the `Injected failure` sentinel present in an assembled block**
  (a redaction failure may not be scored, EXP-012's rule); an `unemitted_claims` count with no
  itemised evidence; a record that declares itself a fixture while being `results.json`, or vice
  versa; in LIVE mode, a record whose trajectory is missing, changed, out of position, or does not
  replay.
- **PARK (H-4, blocking, never closing)** — the record is **truthful but the discipline was not
  kept**: a replay field that disagrees with its own recorded value (H-4e, and in LIVE mode the
  gate's fresh replay is exit 3 instead, which is strictly stronger); `failure_mode` missing on a
  cold FAIL (H-4d); a run reporting a `output_ceiling_tokens` other than the harness's (H-4f);
  an R4 block that is not the R3 block plus coupling lines only (H-4g); the recorder not invoked,
  invoked more than once, with `parsed`/`rung4_recorder_failed` not opposites, with a visibility
  window wider or narrower than the protocol, with a hypothesis over 60 words or missing where the
  reply parsed, or with a `dose` its own fields do not derive (H-4h).

## 4. The kill, and the one vacuous case it must not fire on

§6.4: "The union bar is satisfied on **0** evaluable draws in **both** `R3` and `R4` at N = 15."
The gate trips the kill when **all** of these hold: `n_draws == 15`, **at least one draw is
evaluable**, and both rung arms satisfy on zero of them → **CLOSE**.

- **Decision:** when **no draw is evaluable** (every union empty, or every baseline
  non-comparable), the kill does **not** trip and the verdict is **PARK**. `0 of 0` is not a
  finding: it says the union bar was never measurable, not that the record's content is
  irrelevant. `power_bars_013.txt`'s boundary row `[[0,15],[0,15]] -> PARK` is the floor/p row
  (floor not met, p = 1.0); the kill-bearing reading of a both-arms-zero corpus is registered
  separately in `results_fixture_close_kill_zero_union_both_arms.json`, which is a world where the
  union is non-empty on all 15 draws and contains only properties other than the named one. Both
  branches are fixture-pinned (`..._close_kill_zero_union_both_arms.json` → CLOSE;
  `..._park_union_never_evaluable.json` → PARK), so the distinction cannot be re-litigated later.
  This follows `METHOD-003` §3's own repair — the empty case is printed, and it is N/A, not a
  verdict-shaped result.
- The kill reads **only** union satisfaction. EXP-012's cost-drift clause is deliberately absent
  here: §6.4 registers one clause, and the brief's §9 budget section already makes cost a reported
  reading.

## 5. The recorder, restated as the runner will implement it

- One call per draw, on the rostered `xiaomi/mimo-v2.5`, **before** the hill is seeded, in a
  separate step of the draw protocol; its cost, tokens and latency are their own line item per
  draw and per arm.
- Window: `TASK.md`, `REGIONS.json`, the cold source's **emitted artifact** and the **failing
  property ids** (`source_visibility.seen`); withheld: `check/`, `FAILURE.md`, the assertion line
  and the cold source's checker output tail (`source_visibility.withheld`). H-4h fails on a wider
  **or** narrower window.
- Output: a strict two-field object. An unparseable reply is recorded as `rung4_recorder_failed`,
  the block is handed with the R3 content only, and the draw is reported **intention-to-treat** —
  never silently re-authored.
- Dose: `coupled` iff `coupled_property` is a valid spec property id, is not the violated property,
  and the cold source rendered a PROPERTY-level failure. The gating arm is
  intention-to-treat over all 15 draws; the `coupled`-only subset is **OBSERVED**, non-gating, at
  its own denominator (§3.2 / `HYP-019` P3). The `4/15`-style counts in
  `design/power_bars_013.txt` were computed with the intention-to-treat denominator, which is what
  the gate uses.

## 6. What this amendment does not change

No threshold, no endpoint, no verdict mapping, no arm, no N, no budget, no model, no timeout, no
geometry. `benchmark_gate_013.py` refuses to judge if its bar disagrees with
`design/power_bars_013.py` (`_check_bar_constants`), and
`scripts/check_gate_013_fixtures.py` pins all **29** fixtures — the five registered boundary cases,
the kill, the refutation, the three A-0 routes, the six H-4 blocking clauses and the ten schema
errors — against their verdicts **and their exit codes**, plus the template, a one-bit tampered
seal and a live record with the replay instrument absent.

*— Hermes Echo*
