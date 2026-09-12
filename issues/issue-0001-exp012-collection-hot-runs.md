# EXP-012 hot phase is blocked on a COLLECTION cold draw

**Severity:** Blocker

**Scope:** `scripts/run_exp012.py`, `experiments/EXP-012/brief.md` §5 and §6.1/§6.4

## Problem

The A-0 probe was admitted with one `A_cold` draw classified as `COLLECTION` (draw 2). The
brief explicitly says that a non-`PROPERTY` cold draw carries an empty record and that all of
its hot arms are still scored in the primary cohort. The live dispatch rule accepts those hot
arms, but `extract_rho()` raises instead of returning the empty record. The first hot run for
draw 2 therefore leaves a `started` counter and cannot produce the required 15-draw result.

## Reproduction

From `hermes/myrmidon-protocol` after the current phase-A artifacts exist:

```bash
python3 - <<'PY'
import sys
sys.path.insert(0, "scripts")
import run_exp012 as x
src = x.frozen_task_src()
try:
    x.extract_rho(2, src, x.E.regions_of(src))
except Exception as e:
    print(type(e).__name__, e)
print(x.arm_ok("A_R1", 2, live=True))
PY
```

Observed output: `RuntimeError draw 2: the cold source's failure_mode is 'COLLECTION' ...`,
followed by `(True, 'A_R1 draw 2 ... A-0 True')`.

## Expected

The hot arm should run with `rho.applicable=false`, an empty property/assertion payload, and a
stable empty-record hash. It must still be included in the primary cohort and the restricted
PROPERTY-only reading.

## Root cause and fix

`extract_rho()` treats `COLLECTION` as an impossible input even though the registered protocol
allows it after A-0 admission. Return the registered empty record for `COLLECTION` (and keep the
sentinel/hash fields explicit), then add a zero-cost regression check to `--dry` or
`--dispatch-check` proving draw 2 can dispatch and build that record without a model call.

---

## Resolution — 2026-09-12 tick (amendment-001), $0.00, no live calls

**FIXED.** `extract_rho()` now returns the registered EMPTY record for a cold source whose
`failure_mode` is not `PROPERTY` (`rho.applicable=false`, empty properties/assertion,
`handed_record_hash = sha256("")` = `sha256:e3b0c442…`) and the hot arms run with `record=None`
(no prior block handed at all). `run_arm()` logs the case distinctly, writes the draw's rho block
into every hot trajectory (`exp012.rho`) and what each arm was handed
(`exp012.handed_record`, null on an EMPTY-record draw); `score()` now reads that draw's rho from
the hot trajectories themselves and refuses a scorer-authored block, a drifted record, or a
handed record on a non-`PROPERTY` draw.

Regression: `scripts/run_exp012.py --dry` → check 6b `collection_draw_check()`, anchored to the
**real** `draw02-A_cold-J-01-attempt-2-mimo-v2.5.json`:
`python3 -c "import sys; sys.path.insert(0,'scripts'); import run_exp012 as x; x.collection_draw_check()"`.

The draw still scores in the primary cohort (brief §6.4); nothing about the primary bars moved.
