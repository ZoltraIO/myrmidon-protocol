# EXP-012 hill ledger drops solo checker verdicts

**Severity:** High (evidence/provenance)

**Scope:** `scripts/hill_events.py:144-149` and the five phase-A trajectories

## Problem

`events_from_trajectory()` reads only the colony-shaped top-level `checker_verdict`. EXP-012
solo trajectories store the checker evidence under `checker.output_tail` and
`checker.verdict_marker`. The five phase-A `CHECKER_VERDICT` events therefore carry
`"verdict": null` even though every trajectory has the token `J01A2-FAIL`. The hash chain is
valid, but the ledger's derived event is not faithful to the trajectory it claims to project.

## Reproduction

```bash
python3 - <<'PY'
from pathlib import Path
import json, sys
sys.path.insert(0, "scripts")
import hill_events
p = Path("experiments/EXP-012/trajectories/draw01-A_cold-J-01-attempt-2-mimo-v2.5.json")
e = hill_events.events_from_trajectory(p)[-2]
print(e["payload"])
print(json.loads(p.read_text())["checker"]["verdict_marker"])
PY
```

Observed output: `{'exit_code': 1, 'verdict': None}` and `J01A2-FAIL`.

## Expected and fix

The derived event should use the nested solo evidence when the colony-shaped field is absent,
preferably the explicit marker and then the output tail. Add a unit/self-test covering both solo
and colony trajectory schemas. Existing null events are append-only history and need a clearly
labelled correction event rather than in-place edits.

---

## Resolution — 2026-09-12 tick (amendment-001), $0.00

**FIXED.** `events_from_trajectory()` reads both schemas, in order: top-level `checker_verdict`
(colony), then `checker.verdict_marker` (solo), then `checker.output_tail`; the payload now also
records which evidence was used. `events_from_trajectory()` on the phase-A trajectory now yields
`{'exit_code': 1, 'verdict': 'J01A2-FAIL', 'evidence': 'checker.verdict_marker (solo-shaped)'}`.

The null events were **not** edited. A new `CORRECTION` kind (append-only, design law 1) carries
`payload_was` / `payload_should_be` / the trajectory's sha256 and a pointer (`seq`, `hash`) at the
event it corrects. **12** corrections were appended — the 5 EXP-012 phase-A runs *and* the 7
EXP-011 solo runs with the same defect (`A-J-01-attempt-1` ×5, `A_R1`/`A_R2-attempt-2`), 107 → 119
events, `--verify` → ok.

Selftest now pins it: `python3 scripts/hill_events.py --selftest` covers both trajectory schemas,
a tokenless run staying null, and the correction path (chain intact, corrected event unedited).
Repair command for future corpora: `--correct-verdicts <trajectory dir>`.
