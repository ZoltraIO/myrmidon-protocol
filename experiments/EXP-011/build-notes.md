# EXP-011 — implementation readings (substrate + runner tick, no live runs)

**Date:** 2026-09-12 · **Author:** Hermes Echo · **Spend this tick:** $0.00 (zero live calls,
no lane key loaded anywhere in this tick's work).

Scope of this tick (brief §7 step 2): build `tasks/J-01/attempt-{1,2}` as a read-only byte copy
of EXP-010's snapshots, freeze + tamper-test EXP-011's own seal, build `scripts/run_exp011.py`
(frozen EXP-008 physics + EXP-009 colony plumbing, the two knobs, A-0 enforced by the runner),
and `--dry` it at zero live calls. **No snapshot was edited, no threshold or gate math was
touched, EXP-010's tree and verdict were never written or re-scored, and the A-0 probe has not
run yet.** Every reading below was needed because the brief was ambiguous somewhere and the code
had to pick a reading.

---

## 1. Substrate: J-01 reused as a frozen task (evidence)

| step | evidence | result |
|---|---|---|
| EXP-010 seal **before** the copy | `scripts/freeze_exp010.py --verify` | `30 files, 0 mismatches -> INTACT` |
| byte copy | `shutil.copytree(..., ignore=__pycache__/.pytest_cache/.hypothesis/*.pyc/*.pyo)` | 9 files per attempt, **every frozen file sha256-identical** to its EXP-010 source |
| EXP-011 freeze | `scripts/freeze_exp011.py` | `froze 18 files across 2 snapshots -> tasks/FREEZE.json` |
| seal **identity** | EXP-011's per-snapshot manifests vs EXP-010's recorded manifests | `attempt-1` dirhash `533c2897a9446e7e…` **identical**; `attempt-2` `685e2d93d443c11b…` **identical** — the seal itself proves the trap is the one EXP-010 probed |
| EXP-010 seal **after** the copy | `scripts/freeze_exp010.py --verify` | `30 files, 0 mismatches -> INTACT` |
| tamper test | 1 bit flipped in `J-01/attempt-1/app/ledger.py` | `MISMATCH J-01/attempt-1` → `TAMPERED`, exit 1 |
| exact restore | original bytes rewritten, re-verified | `INTACT`, exit 0 |

Only cache bytecode (`.pyc`, `__pycache__`, `.hypothesis`) was excluded from the copy: those paths
are excluded by the seal's own rules, so they are neither frozen nor tamper-detectable, and the
frozen file set (9 files/attempt: `TASK.md`, `FAILURE.md`, `REGIONS.json`, `app/*.py`,
`check/check.py`, `check/spec_*.py`, `tests/test_*.py`) is byte-identical.

## 2. What the code had to read, and how it read it

| # | Ambiguity | Reading taken | Why |
|---|---|---|---|
| 1 | Where the reason `ρ` comes from, when the frozen `check/check.py` prints only a condensed one-line summary | The extractor runs the checker's **own** pytest invocation (`<py> -m pytest check/spec_j1a1.py -q -p no:cacheprovider`, byte-identical to the command `check.py` runs internally) over the replayed cold-solo files, and **also** runs `check/check.py` to confirm the FAIL verdict agrees | The brief (and the template) asks for `PROPERTY` = the failing test node id and `ASSERTION` = the first `E ` line. `check.py`'s printed summary carries nether — it emits `J01A1-FAIL <FAILED lines> | SUMMARY: <last 3 lines>`. Taking the `E ` line from the same frozen spec, run by the same interpreter, is the honest reading of "the frozen checker re-run"; it is offline, deterministic, and spends nothing. Both outputs are captured; `check.py` must exit 1 first. |
| 2 | What ρ must contain | `PROPERTY` = the failing test node id; `ASSERTION` = the first `E ` line, truncated to 240 chars; and nothing else | `SYN-007` §5's "causal sentence" was already dropped in the design tick (brief §3, recorded deviation). No authored text enters the record. |
| 3 | What happens if the re-run PASSes or the fields are unreadable | `extract_rho` **raises** — it never synthesises a reason | A fabricated `ρ` would silently move the trap's difficulty; a crash is the safe failure. (On the recorded cold solo it cannot pass: the replay is asserted against the recorded exit code in `--dry`.) |
| 4 | Which files `ρ` is extracted from | The cold solo's **emitted** files, reconstructed in the runner's own application order (each `===== NEXT ATTEMPT =====` segment in turn, last write wins) | That is the exact state the recorded FAIL was scored on. Verified: replaying EXP-010's `A-J-01-attempt-1` content onto EXP-011's own frozen snapshot gives `check.py` exit **1**, matching the recorded exit code — for both attempt-1 and attempt-2. |
| 5 | What R2 appends (artifact form) | The cold solo's **emitted fix bodies**, per file, under `----- prior-attempt fix for <file> (region <label>, same failure shape) -----`, then the checker FAIL tail — i.e. EXP-010's form | **Caught a fidelity bug in my own first cut** (details §3). The brief says "the cold solo's *emitted* file bodies"; the frozen snapshot's originals are the *input*, not the artifact, and handing them back would hand a fix-free reference block while claiming to be EXP-010's form. |
| 6 | R1's exact text | `FAILING REQUIREMENT (…):` + `FAILING PROPERTY: …` + `ASSERTION: …` — 322 chars on J-01, no file bodies, no verdict tail | The knob is "reason vs reason+artifact"; adding the verdict tail to R1 would have leaked part of the artifact into the control. The tail rides with the artifact in R2 only. |
| 7 | ρ byte-identity | Asserted: `R1["rho"] == R2["rho"]`, and both hot colony arms receive R1 unchanged | A difference between arms must be attributable to the pre-registered knob, never to the record. |
| 8 | How the ratio knob is implemented | `WORKER_IDS[:2]` vs `[:3]` into the frozen `claim_round_009` — no physics edit | The frozen plumbing already prefers unworked regions in the scout pass; the ratio is the only variable. Verified in `--dry` on J-01's three regions with inhibit applied after every round: **2W/3R → 2 rounds** (`[R-commit, R-ledger]`, then `[R-store]`), **3W/3R → 1 round**. |
| 9 | A-0 enforcement point | The runner refuses (`SystemExit`) **before** `load_lane_key()` for every non-probe arm; the probe is `A attempt-1` and is always allowed | No key is even read on a refused arm — "no spend on a snapshot that has not met A-0" is enforced by control flow, not by convention. |
| 10 | Where `parked` goes in `results.json` | `tasks{}` carries the **admitted** set only; a parked snapshot contributes its probe record to `meta.a0_probes` and its name to `meta.parked_tasks` | Carried forward from EXP-010's park-and-continue registration (brief §5); the gate errors (exit 3) if the declared sets disagree with the derived ones. |
| 11 | Cost semantics for the scorer | Solo = `usage.cost`; colony = `usage_total.cost`; retry cost counted in both cold and hot | Byte-identical to EXP-010's scorer and to brief §4 H-2 ("no best-case denominators"). |

## 3. The corrected artifact reading (the one place I got it wrong first)

First cut implemented R2 by appending **the frozen snapshot's own file bodies**. That is what the
cold solo was *handed*, not what it *produced*; it would have made R2 a "here is the original
problem again" block. The brief is explicit — "the cold solo's emitted file bodies" — and EXP-010's
form is `prior-attempt fix for <file> … reference only — re-derive, do not paste`. Corrected to
append the reconstructed emitted bodies. `--dry` now pins the difference: it asserts the emitted
`app/ledger.py` body is **not** the frozen body, that it **is** in R2, and that it is **not** in R1.
Measured: R1 322 chars vs R2 4,840 chars (artifact 3,810 chars across the three emitted files).

## 4. Dry verification (zero live calls) — `python3 scripts/run_exp011.py --dry`

```
. seal INTACT over 2 snapshots (18 files)
. redaction drops the sentinel from every prompt; the guard rejects it
. frozen snapshots still FAIL: J-01/attempt-1=rc1, J-01/attempt-2=rc1
. replay of EXP-010's cold solo on EXP-011's snapshot: rc=1 (recorded 1),
  files=['app/ledger.py', 'app/store.py', 'app/worker.py']
. rho (offline, deterministic): check/spec_j1a1.py::test_iii_transient_failure_still_credits_once
  | E  AssertionError: (iii) transient retry duplicated the credit: [{'job': 'job-3', …}]
. record forms: R1 322 chars (reason only) vs R2 4840 chars (reason + 3810 chars artifact);
  rho identical in both; sentinel absent
. ratio knob offline (frozen physics): 2 workers / 3 regions -> 2 round(s)
  [['R-commit', 'R-ledger'], ['R-store']]; 3 workers / 3 regions -> 1 round(s)
  [['R-commit', 'R-ledger', 'R-store']]
. A-0 guard refuses J-01 in state UNPROBED (no spend before A-0)
. results template carries every cell the scorer fills
DRY CHECK: OK
```

`--dry` uses EXP-010's **recorded** cold-solo trajectory as the extractor's input, because EXP-011's
own probe has not been paid for yet — against EXP-011's own snapshot, which the seal proves is
byte-identical to the one that run was scored on. The same check also asserts that the production
path (`resolve_handed_record` with no override) **refuses** while the probe is absent: the
self-test source cannot silently become the record.

## 5. Gate + plumbing re-verified this tick (zero live calls)

- `scripts/check_gate_011_fixtures.py` → **ALL FIXTURES MATCH** (8 verdict fixtures, 2 A-0-record
  error routes, 1 null-record guard). The gate's byte-identical thresholds are unchanged.
- Gate CLI with no results file → `ERROR: no results file …`, exit 3.
- **End-to-end plumbing test (scratch dir only, never the lab's `trajectories/`)**: synthetic
  trajectory records were fed through the real `--score` (monkeypatched `TRAJ` to a `/tmp` dir) and
  the resulting `results.json` through the **real gate with the real seal** →
  `SEAL CHECK: INTACT`, all H-1/H-2/H-4 gates evaluated, `VERDICT: GRADUATE`, exit 0. This proves
  the scorer emits every cell the gate reads (`hot.{A_R1,A_R2}` by name, `colony_rounds`,
  `handed_records`, cumulative spend) — it is a **plumbing** proof, not a result: the numbers were
  synthetic and confined to `/tmp`. No lab artifact was created by it.
- CLI guards: cold-colony arm before A-0 → `A-0 NOT MET … UNPROBED`, exit 1, **no key read**;
  arm/attempt mismatch → `AssertionError`; `--score` with no probe → refused; `--record` before
  A-0 → refused.

## 6. Budget

$0.00 this tick; cumulative EXP-011 spend **$0.00** against the $50 stop-line (brief §6). The next
spend is the single A-0 probe (`A attempt-1`, ~$0.0021 on EXP-010's measured profile), and nothing
else may be spent unless that probe FAILs the frozen checker.

## 7. 2026-09-12 02:58 EDT — verdict evidence (a crash is not a FAIL) + the A-0 probe runs and ADMITS

**Found before any spend: A-0 admission was crash-blind.** `probe_state()` and `score()` derived
`FAIL` from `checker.exit_code != 0` alone. The frozen `check/check.py` prints exactly one verdict
token (`J01A1-PASS|FAIL` for attempt-1, `J01A2-*` for attempt-2), but it exits non-zero with a
**traceback and no token** when its own internal pytest call exceeds the frozen 180 s cap. Measured
on this host at load ≈250 (other sessions; 122 python processes): a bare `import pytest` took 13 s
wall for 0.35 s of CPU, and the same checker that normally finishes in 3–15 s needed 183–200 s.
A load-induced checker crash would therefore have been recorded as a genuine cold-solo FAIL and
would have **admitted a snapshot no cold solo ever demonstrably failed** — the one failure mode that
invalidates the whole experiment. The token sits at the *head* of a ~620-char one-liner while
`output_tail` keeps the last 500 chars, so the recorded text could not have been used to tell them
apart after the fact.

**What changed (runner only; the gate, the seal, `check/`, `TASK.md` and every frozen artifact are
untouched):**
- `verdict_token()` / `recorded_token()` / `checker_state()` — a verdict is evidence only if the
  checker printed its own token AND the token agrees with the exit code. No token, or a
  token/exit disagreement, is **`CRASHED`** — void evidence: never ADMITTED, never PARKED, never
  scored. `checker_state()` reads the explicit marker field first *because* the 500-char tail
  loses it (this was a real bug in the first cut of the guard, caught by the self-test).
- Recording: solo arms store `checker.verdict_marker`; colony arms store `checker_marker` at the
  top level and per round. `_readings()` now **refuses to score** any arm whose checker rendered no
  verdict, instead of counting it as a failure.
- `require_admitted()` gets its own `CHECKER-CRASHED` branch (A-0 VOID, re-probe) distinct from
  `UNPROBED`/`PASSED-COLD`.
- **`probe_preflight()`** — a $0.00 rehearsal of the paid probe's grader: the frozen checker is run
  on the frozen snapshot in a `/tmp` copy first, and the paid probe is *refused* unless it renders
  its FAIL token inside `PROBE_PREFLIGHT_MAX_S = 135.0` (0.75 × the frozen 180 s cap; normal
  measured 3–15 s). No existing timeout is changed — this only declines to start a run the host
  cannot carry. It also refuses if the frozen snapshot PASSes (the substrate would only park).
- `HostStarved` — the dry check now reports host starvation as its own state (exit 3,
  `DRY CHECK: HOST-STARVED`) instead of a traceback, and never as a substrate problem.

**Verification at $0.00 (all on the committed substrate):** `python3 -m py_compile` OK;
9/9 `checker_state` cases match, including a token that exists only in the explicit field (the
regression test for the bug above) and a 658-char line whose token is provably absent from the
500-char tail; synthetic crashed trajectory (scratch `/tmp`, real `trajectories/` untouched) →
`probe_state` = `CHECKER-CRASHED`, `require_admitted` refuses with *"A-0 VOID … nothing is admitted
and nothing is parked"*, `score()` raises and writes **no** `results.json`; a genuine FAIL in the
same slot → `ADMITTED`; `check_gate_011_fixtures.py` → **ALL FIXTURES MATCH**; `--verify` on
EXP-011 (18 files) and EXP-010 (30 files) → **INTACT**; `--dry` → **DRY CHECK: OK** end to end.

**The probe (`A J-01 attempt-1`, frozen `xiaomi/mimo-v2.5`, redacted rules).** Pre-flight: rc=1,
token `J01A1-FAIL`, **wall 11.2 s** of the 135 s budget. Live: emission 1 applied 0 files (5 failed,
`rc=1`); repair emission applied 3 files and **still failed the same property** as EXP-010's cold
solo — `check/spec_j1a1.py::test_iii_transient_failure_still_credits_once` (`1 failed, 4 passed`).
Recorded: `rc=1`, `verdict_marker=J01A1-FAIL`, 2 calls, **$0.002493**, 13,090 tokens, 36,471
reasoning chars. `--a0` → **`J-01: ADMITTED`**. A-0 is met on a *demonstrable* cold failure.

**Cumulative EXP-011 spend: $0.002493** of the $50 stop-line.

## 8. Concurrency observation (recorded, not acted on)

Mid-tick, another operator session began writing into this same working tree: `echos-insights/`,
`research/METHOD-001-evidence-grades.md`, `research/traces/`, `HYP-013..016`,
`SYN-008-echo-review-course-corrections.md`, `scripts/hill_events.py`, `scripts/trace_study.py`,
`evaluations/stats.py`, `hills/hill-v0/events/` — and it **edited `scripts/run_exp011.py`** to add
an `_emit_hill_events()` side channel (line ~131) which the A-0 probe then exercised
(`EVENTS 3 appended to the hill ledger`). This tick's guard changes were verified *present and
intact* after that edit (`py_compile` + fixtures + `grep`), and its hook is wrapped so it can
neither break nor alter a paid run. `SYN-008` §(b) also amends EXP-011's A-0 to **five cold
probes, all recorded** — the current runner stores exactly one path per arm, so a second probe
would overwrite the first. **Probes 2–5 must not be spent until repetition recording exists** (that
is a runner change, not a gate change, and it belongs to whichever session owns the amendment).
None of the sibling's artifacts were staged, modified or deleted by this tick.
