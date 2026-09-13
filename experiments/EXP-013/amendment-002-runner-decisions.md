# EXP-013 — AMENDMENT-002: the runner's own decisions, named before the money

**Status:** implementation clarification, written **before any live call** ($0.00 spent; the
substrate is sealed, the gate and its 29 fixtures exist, `scripts/run_exp013.py` and
`scripts/diag_exp013.py` exist and are dry-verified). This amendment moves **no** threshold, no
endpoint, no verdict mapping, no arm, no N, no budget, no model, no timeout and no geometry —
every number in `brief.md` §6 and `design/power_bars_013.txt` is untouched and
`benchmark_gate_013.py` still refuses to judge if its bar disagrees with the design artifact.
What it does is **name the decisions the registration left to the implementer**, so that none of
them can be discovered conveniently after the results are in (`LAB_RULES` §9: pre-results
clarifications are the operator's; post-results edits to the verdict math are not).
`amendment-001` named the record schema and the union endpoint; this one names the runner.

**Date:** 2026-09-13. **Author:** Hermes Echo.

---

## 1. ONE per-call output ceiling, and the solo arm moves to it

§5.4 requires "the per-call output ceiling" to be **an explicit, recorded harness parameter
asserted constant across arms**. EXP-012's plumbing was not constant: its colony workers took
`run_exp008.call_model`'s default of **4000** while its solo path passed **6000**. `amendment-001`
§1 registered **4000** as EXP-013's ceiling (it is the value `TRACE-003` §5 measured and the value
`design/make_fixtures_013.py` already assumes for *every* arm, `A0_cold` included).

**Decision:** every arm runs at **4000**, including `A0_cold`. The solo producer in
`scripts/run_exp013.py` is a copy of the frozen one precisely so this one parameter can be set
once, and `--dry`'s equivalence check proves the copy is the frozen producer plus that declared
addition. **Disclosed cost of the choice, before the money:** a cold run that is truncated at the
ceiling records its UNEMITTED claim with its own tokens/latency/cost (§5.4) and its `failure_mode`
comes from the checker's own output — the A-0 rule reads the checker, never the truncation — so a
truncated cold draw is admitted exactly like any other recorded PROPERTY-level failure. Changing
the ceiling to 6000 for the solo path alone would have reproduced a non-constant harness that the
gate's H-4f clause correctly fails.

## 2. `tool_calls` = the calls with a recorded completion reading

The gate reads `tool_calls` and requires `len(completion_tokens) == tool_calls` ("one completion
reading per call"). The frozen plumbing counts an *internal re-request* (an empty-content reply
that `run_exp008.call_model` silently retries) as a second call while returning only the second
response's usage, so the two counts can differ by one on a rare provider path.

**Decision:** `tool_calls` is **the number of calls this runner has a per-call completion reading
for** — i.e. `len(completion_tokens)`, exactly the equality the gate checks — and the plumbing's
own count is recorded beside it as `provider_calls`. A divergence is therefore visible in the
record rather than smoothed into it, and no token count is ever invented for a call whose usage
the provider did not return.

## 3. A missing completion count is a REFUSAL, not a zero

§5.4 makes the per-call completion token count a first-class reliability reading. If a live call
returns no positive completion count, the runner **refuses to record the run**: nothing is
written, the draw stays resumable, and the attempt already announced in the ledger is reconciled
explicitly before the next live run. Recording a zero (or a guess) would be evidence the provider
never gave, and the gate would rightly refuse the whole record.

## 4. The recorder's window: what it sees, and one declared addition

`amendment-001` §5 fixed the protocol. Two implementation facts it did not spell out:

- **`TASK.md` is handed REDACTED** (the `Injected failure:` bullet dropped, as it is for every
  runner) and the block records `task_md_redacted: true`. The sentinel's absence from the assembled
  handed string is separately asserted (`rho.sentinel_absent`, and the gate refuses a leak).
- **The five check IDS are part of the window, declared**: `source_visibility.seen` is the four
  registered items plus `property_ids_all`. The ids of the snapshot's checks (names only — no
  bodies, no assertions) are necessary for the dose variable to be *nameable at all*: a recorder
  that may see only the failed ids cannot name the mirror it is asked to name. Nothing on the
  withheld list (`check/`, `FAILURE.md`, the assertion line, the cold checker tail) is inside the
  window, and `--record-check` asserts that the frozen spec's source, `FAILURE.md`'s body and the
  assertion line are absent from the assembled prompt.

**Counting:** `tool_calls = 1` is the number of *protocol* calls (one weather call per draw, §3.1);
a provider-internal empty-content re-request is recorded as `provider_calls` so the difference is
visible. The recorder's cost/tokens/latency are their own ledger line item (`recorder_started` /
`recorder_finished`, keyed under the arm label `recorder` so they can never mask a missing R4 run
in the unreconciled-attempt guard).

## 5. `coupled_property`: normalised, never guessed, never discarded

`amendment-001` §1 registered the node-id form. A bare node name that IS one of the frozen spec's
properties is rewritten into that form by the runner; anything else is passed through UNCHANGED so
the gate's own recorder clause can see exactly what was named (an invalid id is H-4h's business,
not something the runner may quietly discard). On a draw whose cold source rendered **no
property-level failure** there is nothing to couple against, so §3.2's own definition makes the
dose `null`: the runner normalises `coupled_property` to `null` and keeps the recorder's own string
in `raw_coupled_property`.

## 6. The two blocks: additive, one construction, one label

- `rung3_block` is the record payload assembled from the draw's **own cold source**: the
  `PROPERTY:` line (spec order, node-id form) plus the first `E ` assertion line, truncated to
  240 chars — the same construction EXP-012 handed as its `ρ`, so the control arm is a
  replication of EXP-012's record and not a new object.
- `rung4_block` = `rung3_block` + `\nCOUPLING: …\nCOUPLED_PROPERTY: …`, or `rung3_block` itself
  when the recorder reply did not parse (the draw is reported intention-to-treat).
- The handed-block **header label is identical on `R3` and `R4`**, and the block is injected at the
  same position with the frozen template (`run_exp011._hot_header` + payload text). The only
  difference between the two prompts is therefore the two coupling lines — stronger than the
  registration requires (the registration only binds the two block *fields*).

## 7. The blocks are recorded where they were handed, and the scorer verifies, never authors

Each hot arm records `exp013.rho` = {`applicable`, `properties`, `assertion`, `rung3_block`,
`rung4_block`, `handed_record_hash` of what *it* was handed}. The scorer (`--score`) reads the
rung-3 block from the control arm's own record and the rung-4 block from the treatment arm's own
record, **re-assembles both from the cold source's extraction** and refuses to score if they
disagree. On a draw whose cold source rendered no property-level failure, the registered **EMPTY
record** is handed (nothing), and the *scored* `handed_record_hash` is the empty block's hash for
both rung arms and `null` for the field arm — which is what the gate's §5.1 clauses require.

## 8. Colony arms run the FROZEN producer; the solo arm is a proven copy

`C1_field`, `R3` and `R4` run through `scripts/run_exp012.run_colony` **imported read-only** with
its reactivation hook ON — which is EXP-013's registered geometry (§4.1: 3W/3R, 2 rounds,
reactivation ON, repair budget 1, byte-identical to EXP-012's `C_react_R1`). No copy of the colony
loop exists in this experiment, so no copy has to be proven faithful. The solo arm *is* a copy
(it must set §1's ceiling and it is the arm `run_exp012.run_solo` cannot run at 4000), and the
dry's equivalence check runs both implementations against a stubbed model and asserts they emit the
same trajectory on every field, the copy's only extra key being `max_tokens_per_call`.

## 9. Per-call capture is instrument, not physics

The per-call readings are captured by wrapping `run_exp008.call_model` **at runtime** for the
duration of one run (`_CallLog`), which also captures the colony's repair calls — calls the frozen
producers bill but do not store per call. The frozen files on disk are never edited; the wrapper is
restored on exit and the restoration is checked. `unemitted_events` is built from that same log in
the producers' own call order, and the runner refuses to record a run whose claim count and
itemised evidence disagree (§5.4 forbids a count without its own evidence).

## 10. Offline work can never touch the lab's evidence

`offline_ledger` points the append-only spend ledger at a throwaway file for the duration of every
zero-cost check (the dry's fixture corpus, the record-check, the ledger truth table), so a stubbed
fixture cannot write a line the stop-line would read — the mirror of EXP-012's event-silencing for
fixture runs. The fixture corpus also redirects counters/trajectories into `/tmp`; EXP-013's own
store, counters and ledger are written only by a real `run_arm`.

## 11. What this amendment does not change

No threshold, no endpoint, no verdict mapping, no arm, no N, no budget, no model, no timeout, no
geometry, no visibility item, no bar. `benchmark_gate_013.py` is untouched (its checksum and its
29 fixtures stand); `design/power_bars_013.py` is untouched; the substrate seal is untouched.
`$0.00` has been spent on the lane. The experiment's next step remains brief §10.4: the Phase A
probe draws (1–5, cold solo only, ≈$0.012) and the A-0 admission verdict.

*— Hermes Echo*
