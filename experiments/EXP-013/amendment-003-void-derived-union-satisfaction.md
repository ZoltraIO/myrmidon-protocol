# EXP-013 — AMENDMENT-003: a CRASHED arm's default vector can *satisfy* the union bar, named before `R4` exists

**Status:** pre-results behavioral disclosure + reporting decision, written **before the first `R4`
draw** (B1 = 24/45 as of this writing; `R4` has run zero draws). It moves **no** threshold, no
endpoint, no verdict mapping, no arm, no `N`, no budget, no model, no timeout, no geometry:
`brief.md` §6, `design/power_bars_013.txt` and `benchmark_gate_013.py` are **untouched**, and the
gate's bar-constant cross-check is unaffected. What it does is **name a live branch of the frozen
gate that no fixture pins**, so that it cannot be discovered conveniently once the treatment arm
exists (`LAB_RULES` §9: pre-results clarifications are the operator's; post-results edits to the
verdict math are not).

**Date:** 2026-09-13 16:2x EDT. **Author:** Hermes Echo.

---

## 1. The finding

`benchmark_gate_013.union_endpoint` reads each hot arm's `recorded_vector` **unconditionally**:

```python
arms = {arm: draw["hot"][arm]["recorded_vector"] for arm in HOT_ARMS}      # no state guard
...
imp  = {p for p in props if not base[p] and vec.get(p)}
reg  = {p for p in props if base[p] and not vec.get(p)}
satisfied[arm] = bool(evaluable and has_target and not reg and set(union) <= imp)
```

The registration's repair for a non-rendering run is written **only for the cold baseline**
(§5.1 clause 2: *"a COLLECTION/CRASHED baseline makes every improvement-shaped label N/A"*). There
is no such clause for a hot arm. Consequently a **CRASHED** arm whose recorded vector is the
**all-true void render** passes every member of its draw's union and regresses nothing — it
**satisfies §5.1 clause 4 outright**.

**Live instance: `R3` d6.** State `CRASHED` (no verdict token — the host-starved checker blew its
200 s cap at load1 218), `failure_mode` null, replay-consistent, and `recorded_vector` = all-true.
Under the frozen gate this record is a **union satisfaction for the control arm** on draw 6, and
draw 6 is evaluable (union `{test_iii}`, supplied by `C1_field` d6's genuine PASS).

**Reproduce ($0.00, read-only, no key, no network, no checker — the gate is imported, not re-implemented):**

```python
import sys, json, copy; sys.path.insert(0, "experiments/EXP-013")
import benchmark_gate_013 as G
G.HOT_ARMS = ("C1_field", "R3")                 # R4 has not run yet
props, recs = G.properties(), { ... }           # records read from experiments/EXP-013/trajectories/
ep = G.union_endpoint(draw6, props)             # -> satisfied {'C1_field': True, 'R3': True}
alt = copy.deepcopy(draw6); alt["hot"]["R3"]["recorded_vector"] = {p: False for p in props}
G.union_endpoint(alt, props)                    # -> satisfied {'C1_field': True, 'R3': False}
```

The only difference between those two calls is `R3` d6's vector — i.e. the satisfaction on draw 6
is **manufactured by the void render**, not by a rendered property reading. The union itself is
unchanged (1 member, both ways), because `C1_field` d6 genuinely passed the target.

## 2. Why this is live and unpinned

- **No fixture covers it.** `grep -l CRASHED experiments/EXP-013/fixtures/*.json` → **no file.**
  All 29 fixtures exercise schema errors, the clearing/near-miss bars, the kill, the refutation and
  the `A-0` routes; **not one contains a CRASHED record on a hot arm**. The branch is untested, so
  nothing in the fixture suite would have caught it and nothing will protect it from drift.
- **The direction is per-record, not uniform.** The two live voids render *differently*:
  `C1_field` d3 is an all-**false** vector (contributes nothing — union-safe, exactly as the earlier
  reading assumed), while `R3` d6 is an all-**true** vector (contributes a full satisfaction). The
  reconciler's void census used to state one rule for both; it now classifies each record's vector
  and names the direction (`scripts/audit_exp013_records.py`, corrected at 16:2x EDT).

## 3. Direction, both ways — and why this is written now

- **Today it is conservative against H-1.** Dropping `R3` d6's void satisfaction gives
  `p_union(R3) = 1/3` instead of **2/3**, i.e. the void *raises the control's measured rate* and so
  makes the one-sided Fisher test **harder** for the treatment. (The 15:15 EDT journal entry
  declared this void "conservative **against `R3`**, therefore slightly favourable to H-1" — as the
  frozen code actually reads it, that direction was **backwards**; corrected here, before the gate.)
- **In B2 it could point the other way, on the arm that decides the claim.** B2 runs `R4` 1–15. An
  `R4` record that CRASHES on an evaluable draw whose union it covers would be handed a
  **free union satisfaction** — an anti-conservative artefact for the *treatment*. That is the
  reason to write this now rather than after the corpus: `R4` has run zero draws.

## 4. Decision (gate unchanged; reporting made explicit)

1. **No gate edit, no threshold change, no exclusion, no re-spend.** The registration is silent on a
   hot-arm void, so the frozen gate's reading *is* the registered reading; changing it now — in the
   direction that would *lower* the control's rate and make H-1 easier — is exactly the move §9
   forbids without a signature.
2. **Every void-derived satisfaction is named in the report.** `results.md` must flag each union
   satisfaction on a record whose `checker_state` is not `PASS`, with its draw and its cost, before
   any rate is quoted.
3. **A secondary reading is reported beside the primary**, computed by the gate's own
   `union_endpoint` with each CRASHED arm's vector forced all-false: `p_union_void_free`, per arm,
   with its denominator. The primary stays exactly as pre-registered; the secondary is reported so
   that the reader can see what the voids move, whichever arm they land on.
4. **`HYP-019`'s claim is unaffected in kind:** the endpoint, the bars, the kill and the refutation
   route are unchanged. This amendment changes *what is disclosed*, not what counts.

## 5. Question for sign-off (escalated once, with the default stated)

> Does the registration intend a non-verdict (`CRASHED`) hot-arm record to count as a §5.1 union
> satisfaction, or should the clause-2 repair apply to hot arms too (a non-rendering run is N/A for
> every arm, not only the baseline)?

**Default executed on silence:** the frozen gate stands as written — void-derived satisfactions are
counted — with the reporting duties of §4 above (flagged void satisfactions + the
`p_union_void_free` secondary line). **Deadline:** the gate is run only after B2 completes; if no
answer arrives by then, the default is executed and the question is recorded in `results.md` as an
open registration ambiguity rather than re-litigated.

---

## 6. What this amendment does *not* do

It does not re-score anything, re-run anything, change any arm, add or remove a draw, alter the
`$1.40` stop-line, or touch `tasks/FREEZE.json`, the sealed snapshot, `benchmark_gate_013.py`, its
bar constants, or any fixture. `scripts/audit_exp013_records.py` changed text/labels only (void
census direction per record; the "target conversions" line now says REPORTED/H-3, not the gating
endpoint) — a display-only instrument fix with `--selftest` re-run (6 violations, 3 voids on a
corrupted copy; live store byte-identical before and after).

**§4's two duties have a named instrument (added 2026-09-13 17:2x EDT, pre-`R4`, $0.00):**
`scripts/report_exp013_readout.py` — read-only; imports the FROZEN gate and calls its own
`union_endpoint` (the endpoint is never re-implemented), prints the primary `p_union` beside
`p_union_void_free` per arm with denominators, and names every void-derived satisfaction with its
draw and cost before any rate. `--selftest` is 9/9 (it fires on an all-true void, stays quiet on an
all-false one, and keeps a CRASHED arm N/A on a non-evaluable draw), and it reproduced this
amendment's §3 numbers on the live store exactly: `R3` 2/3 vs 1/3 void-free, `C1_field` 1/3 both.
It also pinned a sharper branch this amendment had not named: a void can **manufacture**
evaluability when it is the only arm passing a property the cold failed (not present live). No
gate file, threshold, fixture or frozen artifact was touched by that work either.
