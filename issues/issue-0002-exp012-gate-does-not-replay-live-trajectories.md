# EXP-012 H-4e gate trusts copied replay fields instead of re-running the replay

**Severity:** Blocker

**Scope:** `experiments/EXP-012/benchmark_gate_012.py` §§153–280 and §§389–435

## Problem

The registered H-4e clause says the gate independently re-derives every trajectory from its
emitted files. The gate never opens a trajectory or imports `scripts/diag_exp012.py`; it only
checks that `recorded_exit == replayed_exit` and `recorded_vector == replayed_vector` in the
already-produced `results.json`. A forged pair of equal fields therefore passes H-4e and can
change the scientific verdict.

## Reproduction

Starting from the supplied `results_fixture_close_kill.json`, a temporary script changed five
`C_single_R1` records to a self-consistent vector with the core property true, set
`conversion=1`, and changed both vector copies together. Running the real gate produced:

```text
[PASS] H-1 core conversion ... 5/15 ... p=0.0211
[PASS] H-4e replay consistency ... all 60 trajectories
VERDICT: GRADUATE
```

No trajectory was changed or replayed; only the duplicated fields in the result record were
changed. A similar edit of the handed-record assertion and hash also remained `GRADUATE`.

## Expected

For a live result, the gate must resolve each arm/draw to its trajectory, call the frozen replay
instrument on the sealed snapshot, and compare that fresh vector/exit (and the fresh token) with
the result record. Any missing trajectory or mismatch must return exit 3, never a promotion.
Fixture files may use an explicit fixture mode, but that mode must not weaken live-result
verification.

## Root cause and fix

`_check_record()` validates internal coherence only. `_check_draw()` validates the rho property
list and copied hashes but has no trajectory provenance or replay call. Add an explicit live
trajectory reference/provenance field to the scored record, invoke `diag_exp012.replay()` from
the gate for every live draw, and add a regression fixture that forges both replay fields and is
rejected. Because H-4e is pre-registered, do not start Phase B until the amended gate is reviewed
and the dry receipt/fixture suite is regenerated.

---

## Resolution — 2026-09-12 tick (amendment-001), $0.00, no live runs

**FIXED.** A record must now declare itself: `meta.verification_mode` ∈ {`live`,`fixture`}.
In `live` mode every scored record must carry `traj = {file, sha256}`, the file must hash to that
digest, its own `exp012.arm`/`draw` must match the position it is scored at, and
`scripts/diag_exp012.py` is **re-run** on the sealed snapshot and must reproduce the record's
exit, token, vector and failure_mode. Any missing file, changed file, forged vector or
out-of-position trajectory is exit 3. In `fixture` mode the top-level `_fixture` marker is
required, trajectory provenance is refused, a file named `results.json` may not be judged that
way, and a note says in the gate's own output that the copied fields were not re-derived.
`meta.trajectory_root` is honoured only for a harness record outside the lab pointing at a store
outside the lab (the `--dry` regression uses it; a lab record cannot redirect its provenance).

Regression, $0.00: `scripts/run_exp012.py --dry` → check 7b. The issue's exact repro (both replay
fields moved together, `conversion=1`, on a record no trajectory supports) now returns **exit 3**
with the gate's message that the record "does not describe the trajectory"; a truthful one-draw
live record passes the same stage; a record with no provenance is refused.

The 18 fixtures were regenerated with the declaration and still return identical verdicts
(`scripts/check_gate_012_fixtures.py` → `ALL FIXTURES MATCH`). No threshold, bar or verdict rule
was touched — see `experiments/EXP-012/amendment-001-review-issues-0001-0004.md`, including the
sign-off caveat that the gate file was edited after phase-A results exist.
