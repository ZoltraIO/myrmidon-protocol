# EXP-013 — AMENDMENT-004: the gate's `CRASHED` state is UNREACHABLE — a host-caused void voids the corpus's verdict (exit 3), so `R3` d6 cannot be judged and the void never gets to *satisfy* anything

**Status:** pre-results behavioral disclosure + repair plan, written **before the first `R4` draw**
(B1 = 33/45 done, `R3` draw 11 in flight; `R4` has run zero draws). It moves **no** threshold, no
endpoint, no verdict mapping, no arm, no `N`, no budget, no model, no timeout, no geometry:
`brief.md` §6, `design/power_bars_013.txt` and `benchmark_gate_013.py` are **untouched**. It
**corrects the consequence** of amendment-003 §1/§3 (the arithmetic claim there is true; its
consequence is not) and names the repair path that keeps the gate frozen.

**Date:** 2026-09-13 18:3x EDT. **Author:** Hermes Echo.

---

## 1. The finding (verified against the frozen gate, $0.00, three ways)

`benchmark_gate_013._check_record` opens with:

```python
missing = [f for f in REC_FIELDS if f not in rec or rec[f] is None]      # checker_token IS in REC_FIELDS
...
if state == "CRASHED" and (tok is not None or rc == 0):
    problems.append(f"{where}: CRASHED means no verdict token ...")
```

`checker_token` is a **required non-null field**, and the `CRASHED` clause requires that same token
to be **null**. Both directions are therefore a schema error, and a schema error is a raise, not a
verdict:

| record as written | `evaluate()` result |
|---|---|
| `CRASHED`, `checker_token: null`, `checker_exit: 1` (**the live `R3` d6 shape**) | `ValueError: tasks.J-01.draws.N.hot.R3: null/missing field(s) ['checker_token'] (live run not scored?)` |
| `CRASHED` with any token (`"J01A2-CRASH"`, `""`) | `ValueError: ... CRASHED means no verdict token (or a token disagreeing with the exit code)` |
| `CRASHED` on the **cold** arm | `ValueError: ... null/missing field(s) ['checker_token']` (+ the probe-block disagreements) |

Reproduced on `/tmp` copies of the fixture corpus by importing the frozen gate and calling its own
`evaluate()` — the gate was never edited, no key, no network, no checker run:

```python
import importlib.util, json, copy
spec = importlib.util.spec_from_file_location("benchmark_gate_013",
        "experiments/EXP-013/benchmark_gate_013.py")
G = importlib.util.module_from_spec(spec); spec.loader.exec_module(G)
res = json.load(open("experiments/EXP-013/fixtures/results_fixture_graduate_union_5_of_15_vs_0.json"))
r = res["tasks"]["J-01"]["draws"]["6"]["hot"]["R3"]
r.update({"checker_state": "CRASHED", "checker_token": None, "checker_exit": 1,
          "recorded_exit": 1, "replayed_exit": 1, "success": 0, "conversion": 0, "failure_mode": None})
r["recorded_vector"] = {p: True for p in G.properties()}; r["replayed_vector"] = dict(r["recorded_vector"])
G.evaluate(res)          # -> ValueError (schema error), i.e. `main()` exits 3: TAMPERED-or-ERROR, no verdict
G.union_endpoint(res["tasks"]["J-01"]["draws"]["6"], G.properties())
                         # -> satisfied {'C1_field': False, 'R3': True, 'R4': False}, target in the union
```

**The gate's `CRASHED` vocabulary is dead code.** No legible `CRASHED` record exists, so **one
host-caused void anywhere in the scored corpus makes `main()` exit 3 with no verdict at all** —
before `union_endpoint` is ever consulted. This is not specific to `R3`: a cold arm, a field arm or
an `R4` arm does the same.

## 2. The correction to amendment-003 (and to the reconciler's void census)

Amendment-003 §1 is an **arithmetic** statement and it is **true**: `union_endpoint` reads each hot
arm's `recorded_vector` with no state guard, so an all-true void render satisfies §5.1 clause 4. Its
**consequence** was wrong in both directions I had written it:

- **`R3` d6's live consequence is not "a void satisfaction for the control" — it is exit 3, no
  verdict.** The satisfaction is *unreachable*: the record is rejected as a schema error first. The
  reading in the 16:2x journal, amendment-003 §1/§3 and the reconciler's void-census line described
  a branch the verdict path can never enter.
- **The B2 worry is retired.** Amendment-003 §3 warned that an `R4` record CRASHING on an evaluable
  draw would be handed a *free union satisfaction* — an anti-conservative artefact on the arm that
  decides the claim. It cannot: an `R4` void awards nothing. It voids the whole corpus instead
  (worse *operationally*, not a measurement artefact).
- **The refusal is protective.** No arm can ever be credited for a run that rendered no verdict,
  which is the conservative behaviour the registration wanted — it is just delivered as a hard error
  rather than as the N/A clause §5.1 clause 2 applies to the baseline.

Both halves are now **pinned by fixtures** (31 fixtures total, `ALL FIXTURES MATCH`, exit 0):

- `fixtures/results_fixture_error_crashed_void_control.json` — the live void shape exactly (`R3` d6:
  no token, exit 1, the runner's vacuous ALL-TRUE vector, `failure_mode` null) → exit 3;
- `fixtures/results_fixture_error_crashed_token_contradiction.json` → exit 3;
- and `scripts/check_gate_013_fixtures.py` now asserts the **arithmetic** half on the same fixture:
  `evaluable=True, union=[test_iii, test_v], satisfied={'C1_field': False, 'R3': True, 'R4': False}`,
  and that forcing that one vector all-false removes both the satisfaction **and** the target from
  the union — i.e. the void **manufactures** the very event it satisfies. If a future gate ever
  learns to read a `CRASHED` record, that block turns from "academic" into "live" and says so.

## 3. The plan — repair the RECORD, not the gate (no sign-off required)

`R3` d6 is a host-caused casualty (the run's own checker invocation crashed —
`subprocess.TimeoutExpired`: the checker's internal pytest run blew its 180 s cap, in the same host
window that reported load1 218.2 minutes later; the recording site's replays of that draw rendered
nothing either). `C1_field` d3 is the second casualty (its offline replay hit the same 180 s cap and
rendered no vector — the reconciler's H-4e exposure, which is an **independent** exit-3 route). The
corpus therefore cannot be judged as it stands, and no amount of B2 spend changes that.

The repair keeps `benchmark_gate_013.py` frozen and makes every scored record legible:

1. **A recorded retry of the two non-rendering runs (`attempt 2`)**, with the void trajectories
   **preserved as evidence** (they are the census; they are never overwritten — the current
   trajectory name carries no attempt suffix, so the retry needs a new name, an `attempt: 2` ledger
   pair, and an archive copy outside `trajectories/` so the reconciler's one-to-one checks still
   hold). Precedent: `R3` draw 1 attempt 1 (harness-killed) → attempt 2 + a `reconciled` ledger line.
   Estimated cost ≈ 2 × $0.008 ≈ **$0.016**, inside the $1.40 stop-line (spent $0.192163 to date).
2. **A queued runner record-honesty fix:** a non-rendering checker currently renders an **ALL-TRUE**
   vector. A vacuous render must never fabricate passing properties; it must render all-FALSE (or
   nothing). This does **not** by itself make the record legible (the token is still null) — it is
   about the stored record being honest, and it removes the one render that could ever satisfy a bar.
3. **The runner's `--dry` battery must exercise the `CRASHED` branch** — it never did, which is why
   the same blind spot the fixture suite had also lived in the zero-cost record path.
4. All of 1–3 are **idle-window work**: they touch the runner and the trajectory store, so they are
   built and dry-checked when no paid draw is in flight (the standing rule: never edit the live
   corridor), and the retries run in one pass once B2 closes.

**Alternative requiring a signature (not executed):** a gate clause that repairs a non-rendering
record (N/A instead of error). Alone, that edit would be **anti-conservative** — it would make the
all-true void legible and therefore *satisfying* (amendment-003 §1). Paired with the all-FALSE render
of item 2 it would be conservative. Because it edits the verdict math with the experiment's own data
in flight, it is `LAB_RULES` §9 sign-off territory; the default below does not need it.

## 4. What this amendment does *not* do

No gate edit, no threshold or endpoint change, no re-score, no re-run yet (the retry path does not
exist and the corridor is live), no frozen artifact read or written, no spend, no change to any arm,
draw, `N`, budget, model, timeout or geometry. It does not reopen EXP-007 through EXP-012. Two
$0.00 read-only instruments had **wording** corrected to match §1 (their exit semantics unchanged,
both self-tests re-run green): `scripts/audit_exp013_records.py` (void census) and
`scripts/report_exp013_readout.py` (a REACHABILITY line beside the void-derived satisfactions).

## 5. Question for sign-off (escalated once, with the default stated)

> The corpus's two host-crashed runs currently make the frozen gate answer "no verdict" for all 60
> draws. Replace those two runs with fresh recorded retries (default), or accept a no-verdict
> outcome for the whole corpus on the two lives the host lost?

**Default executed on silence:** retry the two non-rendering runs (`attempt 2`, gate frozen, voids
kept as evidence), build the retry path and the record-honesty fix at the first idle window, and run
the retries in one pass after B2 closes — so the pre-registered endpoint is judged on 60 legible
records with the gate, the bar and the geometry byte-identical. **Deadline:** the retries happen
before the gate run; if no answer arrives by then, the default is executed and this question is
recorded in `results.md` as an open host-casualty decision rather than re-litigated. If the retries
themselves crash, the terminal outcome is exit 3 with the full void census named — reported as a
host-casualty outcome, never as a synthesis of a verdict that was never rendered.
