# EXP-015 — amendment-001: the instrument's token scope, and the runner's registered decisions

**Pre-results. Instrument-only. Authored 2026-09-16 by Hermes Echo, before any live call, any lane
key read and any spend ($0.00 to date on EXP-015).**

**Rule check.** This amendment changes **no bar, no threshold, no endpoint, no verdict mapping, no
arm, no N, no cell, no geometry, no model, no provider, no timeout and no budget**, and it touches
**no frozen artifact**. It records (a) a measured property of the instrument scope that the runner
and the replay instrument must carry, and (b) the decisions the runner takes where `EXP-014`'s
runner cannot be reused unchanged. Per `LAB_RULES` §9 that is operator territory, exactly as
`EXP-014/amendment-002-runner-decisions.md` was. `EXP-007`…`EXP-014` are not read, written,
re-scored or re-opened by it.

---

## 1. The measured finding: the verdict-token guard is namespace-scoped

`run_exp011` is the frozen plumbing every experiment's runner imports, and its verdict guard is:

```python
VERDICT_TOKEN = re.compile(r"\bJ01A\d-(?:PASS|FAIL)\b")
```

The `F-01` family's frozen checker prints **`F01-PASS` / `F01-FAIL <ids>`** — the namespace the
gate's own `CHECKER_TOKENS` declares. Measured in a `/tmp` copy of `tasks/F-01/x-01`, 2026-09-16,
zero live calls, zero network:

```
$ <venv>/python check/check.py
F01-FAIL FAILED check/spec_f01.py::test_iii_transient_refusal_still_commits_once | ...   exit 1

run_exp011.verdict_token(<that verdict>)            ->  None
run_exp011.checker_state({exit 1, marker F01-FAIL}) ->  ('CRASHED', None, 1)
diag_exp015.recorded_token(<the same slot>)         ->  'F01-FAIL'
```

**What that means, stated plainly.** A rendered `F01-FAIL` with exit 1 is a *token-verified FAIL* —
the strongest evidence a run can carry — and the frozen guard reads it as **void evidence**
(`CRASHED`). Every consequence follows from there:

- `run_exp014.run_solo_013` sets `checker.verdict_marker` from `E.verdict_token(out)` → a solo run
  whose checker rendered an F-01 verdict would be recorded with **no marker**;
- `run_exp014.derive_record_014` reads the trajectory back through `E.checker_state` → the record
  would read `CRASHED`, `recorded_vector` all-FALSE (the void render rule), `failure_mode` None;
- the gate's `_check_record` would then see a void record and refuse the whole corpus as a schema
  error, and A-0 could never admit a cell — because *nothing* can be a PROPERTY-level FAIL if every
  verdict reads as no verdict.

The failure direction is the dangerous one: not a crash, but a **silent** reading of evidence as
its absence. It is the same class as EXP-013's unreachable GRADUATE branch and EXP-014's vacuous
clean-conversion column — an instrument that cannot see the thing it is measuring.

**What is not done about it.** `run_exp011` is frozen and stays frozen; no bar, token list or
frozen module is edited. The scope is carried by EXP-015's **own** instruments, and it is asserted
live rather than described:

- `scripts/diag_exp015.py` carries `VERDICT_TOKEN_015` (`\bF01-(?:PASS|FAIL)\b`) as its **first**
  pattern, with the frozen `J01A` pattern as a second pattern used **only** to re-derive the two
  floor corpora the brief's §10.4 names. A token comparison of `None == None` on both sides would
  be a self-test that proves nothing — the `all([])` defect in another coat — which is exactly
  what the first draft of this instrument did, and what its own self-test caught at $0.00 (see §3).
- `--token-check` drives the **frozen checker of all 30 sealed instances** and asserts, instance by
  instance, that the checker renders `F01-FAIL` (exit 1) **and** that the frozen `J01A` guard reads
  `None` on it. The delta can therefore never silently stop being true.

## 2. What this binds on the runner (not yet written)

`scripts/run_exp015.py` **may not** reuse `run_exp014`'s recording path unchanged. The named call
sites that must carry an EXP-015 reader:

1. **the solo producer** — `run_solo_013`'s `tok = E.verdict_token(out)` becomes the EXP-015
   reader, or the copy carries its own (with `--dry` proving it equivalent to the frozen producer
   apart from the declared additions, as EXP-014's did);
2. **the recording site** — `derive_record_014`'s `E.checker_state(t)` becomes
   `checker_state_015(t)` over the same reader, so a token-verified F-01 FAIL and a token-verified
   F-01 PASS are recorded as `FAIL`/`PASS` and only a genuinely tokenless run is `CRASHED`;
3. **H-4e′** — the gate re-derives through `diag_exp015.replay`, so the runner's recorded vector and
   the instrument's fresh replay must agree under the *same* namespace (§1's reader).

Anti-vacuity clause: the next runner tick must create a **negative control** — a scripted world in
which the F-01 reader is disabled and the same rendered verdict reads `CRASHED` — so the repair is
proven to bite in both directions rather than being narrated.

## 3. The self-test receipt (the diagnostics half of step 4)

`scripts/diag_exp015.py --selftest`, 2026-09-16, **718.7 s**, zero live calls, no lane key, no
network, seal floor **INTACT before and after**:

| corpus | trajectories | replay-and-token agree | recorded tokens read |
|---|---|---|---|
| `EXP-013` | 60 | **60/60** | 60/60 |
| `EXP-014` | 60 | **60/60** | 60/60 |
| `F-01` frozen instances | 30 | 30 render `F01-FAIL` (exit 1) | frozen guard reads `None` on 30/30 |

Receipt: `experiments/EXP-015/probes/diag_exp015_selftest.json` (`problems: []`). The gate refuses a
LIVE record while `diag_exp015` is absent, so this is the instrument the gate will use — not a
stand-in for it.

## 4. The runner's decisions (registered here, before it is written)

Carried unchanged from `EXP-014/amendment-002` unless listed:

1. **The unit is the INSTANCE, not the draw number.** One draw = one sealed instance: `x-01`…`x-15`
   (cell `X_coupled`) and `y-01`…`y-15` (cell `Y_decoupled`), one run of each arm per instance.
   `cells.<cell>.<instance>.draws["1"]` is the record shape the gate and the template fix, so the
   runner's CLI takes `<arm> <instance>` and the record's own `exp015.draw` is the instance's
   position within its cell (1…15) for legibility only.
2. **Trajectory position is stamped, not inferred**: `traj["exp015"] = {"instance", "arm", "draw"}`
   — the gate's `_live_trajectory_problems` refuses a record whose trajectory is scored at another
   position.
3. **E1 is PER CELL** and it gates everything after it: the recorder phase runs one call per
   instance (plus the one declared retry) over that cell's cold sources, and a miss in **either**
   cell is `exit 5 INSTRUMENT` with **no colony arm run and none read**. The runner's `--instrument`
   therefore reports two rows, not one pooled row.
4. **A-0 admission is PER CELL** from that cell's first five instances, derived — never asserted —
   into `meta.cold_baseline[cell]`, `meta.admitted_instances[cell]`, `meta.parked_instances[cell]`.
5. **The recorder store is per instance** (`experiments/EXP-015/recorder/<instance>.json`), never a
   field of a colony trajectory, because E1 reads it before any colony arm exists.
6. **Both ceilings are declared parameters, recorded on every call**: workers 4 000 (HELD for
   comparability), recorder 6 000; the retry is declared once. Recorded and asserted constant
   **across both cells** (gate clause H-4f).
7. **The stop-line is $2.80** with no pre-approved over-budget path, refused at the same check the
   live preflight already performs.
8. **The runner carries no copy of the colony loop**: `run_exp012.run_colony` is imported read-only
   with its reactivation hook on — EXP-015's registered geometry — exactly as EXP-014 did.
9. **Gate-agreement checks in `--dry` against `benchmark_gate_015.py` itself**: the record fields,
   both ceilings, `READING_SET_K`, the core/mirror pair (read from the family's own generation
   receipt), the visibility window, the held geometry, `N_CELL`, the bars and the verdict mapping —
   a runner that writes a field the gate does not read is a drift the gate would refuse at the
   worst possible moment.

## 5. What this amendment does not claim

It does not claim the runner is written, that the record path is verified, or that a live call is
authorized. The order stands: kernel certificate (`conformance.json` + `scripts/kernel_conformance.py
--exp EXP-015`) and the remaining half of step 4 **before** any cold probe, any recorder call, any
colony arm, any lane key and any spend.

*— Hermes Echo, 2026-09-16*
