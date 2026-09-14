#!/usr/bin/env python3
"""EXP-013 live runner — the RECORD'S CONTENT as the variable, on one frozen snapshot family.

Design: `experiments/EXP-013/brief.md` (pre-registered 2026-09-13, before any live call);
`amendment-001` (the record schema + the union endpoint); `amendment-002` (this runner's own
implementation decisions, written pre-results). Gate: `experiments/EXP-013/benchmark_gate_013.py`.
Replay instrument: `scripts/diag_exp013.py` (H-4e). This file is phase 3 of the brief's section 10
sequencing: the runner plus the ZERO-COST verification of the whole record path — no live call
happens until `--dry` has passed and written its receipt.

WHAT ONE DRAW IS (brief section 4.3). FOUR runs from ONE cold source on the frozen snapshot
`J-01/attempt-2`:

  0. `A0_cold`   solo, no record, no hill        A-0 evidence + this draw's rung-3 content source
  1. `C1_field`  3W/3R colony on the seeded hill, NO handed record    (field reference)
  2. `R3`        3W/3R colony, byte-identical seed, handed the rung-3 record   (control)
  3. `R4`        3W/3R colony, byte-identical seed, handed the rung-4 record   (TREATMENT)

plus, on `R4`'s draws only, ONE recorder call (brief section 3.1) between the cold source and the
hill seed: a rostered-model call whose strict two-field reply supplies the rung-4
`COUPLING`/`COUPLED_PROPERTY` lines. The recorder never sees `check/`, `FAILURE.md`, the assertion
line or the cold checker tail; an unparseable reply is `rung4_recorder_failed`, the block is handed
with the rung-3 content only, and the draw is reported INTENTION-TO-TREAT — never silently
re-authored.

WHAT IS REUSED, AND WHY THAT MATTERS. The three colony arms run through the FROZEN colony producer
itself (`scripts/run_exp012.run_colony`, imported read-only, its trajectory writes directed into
EXP-013's own store) with its reactivation hook ON — which IS EXP-013's registered geometry (brief
section 4.1: 3 workers / 3 regions / 2 rounds / reactivation ON / repair budget 1, byte-identical to
EXP-012's `C_react_R1`). No copy of the colony loop exists in this file, so no copy has to be proven
faithful. The solo arm IS a copy — it must add the per-call usage log and the one registered output
ceiling (brief section 5.4) — and `--dry` proves it emits the same trajectory as the frozen
`run_exp012.run_solo` on every branch that function can execute.

BUDGET / HYGIENE. Frozen `xiaomi/mimo-v2.5` (AGENTS.md roster; the experiment roster binds the
workers and the recorder, not Hermes Echo). Redacted rules (`FAILURE.md` and `check/` withheld).
/tmp worktrees, cwd outside frozen trees, 40 calls / $8 per run, the 300 s per-call timeout
unchanged, one registered per-call output ceiling (4000 — amendment-002 §1) on every arm, and the
pre-registered stop-line $1.40, refused when reached. One counter file per (arm, draw): a resumed
tick never re-spends a completed run. Every paid attempt is announced in an append-only spend ledger
(`experiments/EXP-013/spend_ledger.jsonl`) BEFORE the lane key is read and closed when its record
lands; an announced attempt that never closed blocks further live runs until its cost is recorded
explicitly. Its key is `(arm, draw, attempt, role)` and a call that dies on the PROVIDER's transport
closes its own pair at the crash site, at a conservative derived upper bound that can never
under-count the stop-line (see the transport-casualty settlement below). Nothing in EXP-007…012 is
touched, re-run or re-scored.

Usage:
  python3 scripts/run_exp013.py --status            # draws present, spend, next action
  python3 scripts/run_exp013.py --spend             # the spend ledger (recorded/reconciled)
  python3 scripts/run_exp013.py --reconcile-spend 0.0038 --note "<what happened>"
  python3 scripts/run_exp013.py --dry               # ZERO live calls: the whole record path
  python3 scripts/run_exp013.py --dispatch-check    # ZERO live calls: the arm/phase rule
  python3 scripts/run_exp013.py --react-check       # ZERO live calls: the colony geometry rule
  python3 scripts/run_exp013.py --record-check      # ZERO live calls: the RECORDER protocol
  python3 scripts/run_exp013.py --admission         # ZERO live calls: A-0 from draws 1-5
  python3 scripts/run_exp013.py --re-derive R3 2    # ZERO live calls: re-read an existing
                                                    # trajectory whose run died mid-recording
  python3 scripts/run_exp013.py --re-read C1_field 3  # ZERO live calls: re-take the recording
                                                    # site's reading of a run that DID render a
                                                    # verdict (the starved reading is kept)
  python3 scripts/run_exp013.py --retry R3 6        # LIVE, billed: a recorded retry of a
                                                    # host-casualty run whose trajectory rendered
                                                    # no verdict (the void is archived first)
  python3 scripts/run_exp013.py A0_cold 1           # one live run (substrate + gate + dry first)
  python3 scripts/run_exp013.py R4 1                # ...
  python3 scripts/run_exp013.py --score             # trajectories -> results.json
  python3 scripts/run_exp013.py --score cohort2     # the pre-authorized second cohort
"""

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import date
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(LAB / "scripts"))

import run_exp008 as R      # noqa: E402  frozen harness physics (the single source of truth)
import run_exp009 as R9     # noqa: E402  frozen colony plumbing (claim_round_009)
import run_exp011 as E      # noqa: E402  frozen prompt/checker/lane plumbing
import run_exp012 as B      # noqa: E402  the frozen colony producer + the record derivation
import freeze_exp013 as FZ  # noqa: E402  the keeper of EXP-013's seal + copy provenance
import diag_exp013 as D     # noqa: E402  the replay instrument (H-4e)

EXP = LAB / "experiments" / "EXP-013"
TASKS = EXP / "tasks"
TRAJ = EXP / "trajectories"
CTR = EXP / "counters"
PROBES = EXP / "probes"

LANE = E.LANE
MODEL = R.MODEL                        # xiaomi/mimo-v2.5 (frozen)
RUNNER_NAME = "Hermes Echo (live, scripts/run_exp013.py)"
TRAP_SENTINEL = E.TRAP_SENTINEL

TASK_ID = "J-01"
ATTEMPT = "attempt-2"                  # ONE snapshot family (brief section 2)
SNAPSHOT = f"{TASK_ID}/{ATTEMPT}"
SPEC_REL = "check/spec_j1a2.py"

COLD_ARM = "A0_cold"
FIELD, CONTROL, TREATMENT = "C1_field", "R3", "R4"
HOT_ARMS = (FIELD, CONTROL, TREATMENT)
ARMS = (COLD_ARM,) + HOT_ARMS
KIND = {COLD_ARM: "solo", FIELD: "colony", CONTROL: "colony", TREATMENT: "colony"}
COLONY_ARMS = HOT_ARMS
ARM_LABEL = {
    COLD_ARM: "A0_cold (solo, cold source for this draw: A-0 evidence + the draw's rung-3 source)",
    FIELD: "C1_field (colony 3W/3R on the seeded hill, NO handed record — the field reference)",
    CONTROL: "R3 (colony 3W/3R, byte-identical seed, handed the rung-3 record — control)",
    TREATMENT: "R4 (colony 3W/3R, byte-identical seed, handed the rung-4 conflict-bearing record "
               "— TREATMENT)",
}
# The arm constant each PRODUCER is invoked with — and therefore the trajectory name it writes.
# Unlike EXP-012 there is no aliasing: each arm's producer constant IS its own name, so the
# producer→search coupling cannot drift (the coupling `--dry` still checks, arm by arm).
PRODUCER_ARM = {a: a for a in ARMS}

# The handed-record header label is IDENTICAL on both handed arms: the only thing that differs
# between the R3 and R4 prompts is the section 3 coupling block (amendment-002 section 6).
FORM_LABEL = "rung-3 / rung-4 record (identical header; the blocks differ only in the coupling lines)"

# The recorder's visibility window (brief section 3.1). `property_ids_all` is declared: the ids of
# the five checks (NAMES ONLY — no bodies, no assertions) are needed for the dose variable to be
# nameable at all; every item in RECORDER_WITHHELD stays withheld (amendment-002 section 4).
RECORDER_SEES = ("TASK.md", "REGIONS.json", "cold_emitted_artifact", "failing_property_ids",
                 "property_ids_all")
RECORDER_WITHHELD = ("check/", "FAILURE.md", "assertion_line", "cold_checker_output_tail")

DRAWS_PRIMARY, DRAWS_COHORT2, PROBE_DRAWS = 15, 30, 5
CORE_PROPERTY = "test_iii_transient_failure_still_commits_once"      # brief section 6.2
STOP_LINE_USD = 1.40
BUDGET = {"max_tool_calls": 40, "max_cost_usd": 8.0}
# One registered per-call output ceiling on EVERY arm (amendment-001 section 1 / amendment-002
# section 1): the frozen plumbing's worker default, recorded on every record and asserted constant.
CEILING = 4000
REACT_MAX_ROUNDS = B.REACT_MAX_ROUNDS      # 2 (EXP-012's registered reactivation bound)
REACT_DECAY = B.REACT_DECAY                # E.INTER_ATTEMPT_DECAY
DRY_RECEIPT = PROBES / "dry_verification.json"
SPEND_LEDGER = EXP / "spend_ledger.jsonl"

# The gate's own colours, restated here once (the derivation is the gate's, not this file's).
BASELINE_FAIL, BASELINE_PASS, BASELINE_SHAPE = "FAIL", "PASS", "SHAPE_UNMET"

# The fields results.json carries per arm record: the gate's REC_FIELDS plus `failure_mode`
# (present on every record, null included).
REC_FIELDS = ("checker_state", "checker_token", "checker_exit", "success", "conversion",
              "recorded_exit", "recorded_vector", "replayed_exit", "replayed_vector", "cost_usd",
              "tool_calls", "rounds", "wall_clock_s", "useful_artifacts_per_s",
              "reasoning_coverage", "duplication", "unsupported_completions", "diversity",
              "unemitted_claims", "unemitted_reclaims", "completion_tokens",
              "output_ceiling_tokens", "unemitted_events", "failure_mode")


# ------------------------------------------------------------------ small helpers ---

def _read_json(p):
    return json.loads(Path(p).read_text())


def _write_json(p, obj):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, indent=1) + "\n")


def sha256_text(text):
    return "sha256:" + hashlib.sha256(text.encode()).hexdigest()


def frozen_task_src(task_id=TASK_ID, attempt=ATTEMPT):
    src = TASKS / task_id / attempt
    if not (src / "TASK.md").exists():
        raise RuntimeError(f"missing frozen snapshot {src} (phase 2 of brief section 10)")
    return src


def traj_name(arm, draw):
    return f"draw{draw:02d}-{arm}-{TASK_ID}-{ATTEMPT}-mimo-v2.5.json"


def traj_path(arm, draw):
    return TRAJ / traj_name(arm, draw)


def counter_path(arm, draw):
    return CTR / f"{arm}-draw{draw:02d}.json"


def raw_traj_path(arm):
    """Where this arm's producer writes its trajectory before relocation."""
    return TRAJ / f"{PRODUCER_ARM[arm]}-{TASK_ID}-{ATTEMPT}-mimo-v2.5.json"


def have_traj(arm, draw):
    return traj_path(arm, draw).exists()


def load_traj(arm, draw):
    p = traj_path(arm, draw)
    if not p.exists():
        raise RuntimeError(f"missing trajectory {p}")
    return _read_json(p)


def traj_ref(arm, draw):
    """The scored record's provenance: which file it was read from, and that file's own digest.
    The gate re-hashes and re-replays it in LIVE mode; a record that does not describe its
    trajectory is exit 3, never a verdict."""
    p = traj_path(arm, draw)
    return {"file": p.name, "sha256": "sha256:" + hashlib.sha256(p.read_bytes()).hexdigest(),
            "arm": arm, "draw": draw}


def admitted_draws():
    return [d for d in range(1, DRAWS_COHORT2 + 1) if have_traj(COLD_ARM, d)]


def admission_state():
    p = PROBES / "a0_admission.json"
    if not p.exists():
        return None, "no A-0 admission verdict recorded (run --admission after draws 1-5)"
    a = _read_json(p)
    return bool(a.get("admitted")), a.get("detail", "")


EMPTY_RECORD_HASH = sha256_text("")        # the empty rung-3 block's hash is stable by design


# ---------------------------------------------------------------- the spend ledger ---
# A paid attempt that dies before writing a trajectory leaves no cost anywhere the stop-line can
# see. Every attempt is therefore announced in an APPEND-ONLY ledger BEFORE the lane key is read
# and closed when its record lands; an announced attempt that never closed blocks further live
# runs until its cost is recorded explicitly. Nothing is ever folded into a trajectory's cost.

def _ledger_append(entry):
    entry = dict(entry)
    entry.setdefault("at", R.now_iso())
    SPEND_LEDGER.parent.mkdir(parents=True, exist_ok=True)
    with SPEND_LEDGER.open("a") as fh:
        fh.write(json.dumps(entry, sort_keys=True) + "\n")
    return entry


class offline_ledger:
    """Point the append-only spend ledger at a throwaway file for $0.00 work.

    The lab's ledger is evidence about REAL runs; a stubbed fixture or a scripted recorder test is
    not a run, and an offline check must not be able to write a line the stop-line would read.
    Restores the real path on exit and refuses if the restoration did not take.
    """

    def __init__(self, path):
        self.path = Path(path)

    def __enter__(self):
        self.saved = globals()["SPEND_LEDGER"]
        self.path.parent.mkdir(parents=True, exist_ok=True)
        globals()["SPEND_LEDGER"] = self.path
        return self

    def __exit__(self, *exc):
        globals()["SPEND_LEDGER"] = self.saved
        if globals()["SPEND_LEDGER"] != self.saved:
            raise RuntimeError("the spend-ledger redirection leaked (the path was not restored)")
        return False


def spend_ledger():
    if not SPEND_LEDGER.exists():
        return []
    out = []
    for i, line in enumerate(SPEND_LEDGER.read_text().splitlines(), 1):
        if line.strip():
            e = json.loads(line)
            e["_line"] = i
            out.append(e)
    return out


def ledger_role(e):
    """Which ROLE an announcement or its closure belongs to: a worker attempt, or a recorder call.

    The identity used to be `(arm, draw, attempt)`, and `run_recorder` announced every recorder call
    at a hard-wired `attempt=1` — so a SECOND recorder call on the same draw (after a transport
    casualty) collided with the already-CLOSED key of the first one. The live cost of that hole,
    measured rather than argued: `R4` draw 14's attempt-2 recorder call was announced at 06:42:15Z
    and died inside the call, leaving NO open pair — the guard saw a clean book while ~$0.0032 of
    real spend was invisible, and that money had to be priced by hand at 07:47Z (the reconcile note
    says so in as many words). The key now carries the role, and the recorder announces its own
    attempt ordinal (see `run_recorder`), so a re-announcement is a NEW pair and cannot hide.
    """
    return "recorder" if str(e.get("event") or "").startswith("recorder") else "arm"


def ledger_key(e):
    """One announcement's identity: `(arm, draw, attempt, role)`."""
    return (e.get("arm"), e.get("draw"), int(e.get("attempt") or 1), ledger_role(e))


def ledger_totals():
    """(recorded, reconciled, open_attempts, detail) from the append-only ledger."""
    recorded = reconciled = 0.0
    started, closed, legacy_closed = {}, set(), set()
    for e in spend_ledger():
        key = ledger_key(e)
        ev = e.get("event")
        if ev in ("attempt_started", "recorder_started"):
            started.setdefault(key, e)
        elif ev == "attempt_finished":
            closed.add(key)
            recorded += float(e.get("cost_usd") or 0.0)
        elif ev == "recorder_finished":
            # A recorder call is announced by `recorder_started` and CLOSED when the block is
            # written — `run_recorder`'s own stated contract ("the call is announced in the ledger
            # and closed when the block is written, so a recorder that dies mid-flight cannot hide
            # money"). The closure has to land HERE as well, or every completed recorder call would
            # leave its pair permanently "open": that is exactly what happened live on
            # 2026-09-14T01:42Z — R4 draw 1's recorder finished and recorded its cost, and then
            # `unreconciled_block()` refused R4 draw 2 (and every later live run), while
            # `cumulative_spend()` refused to return a number, so the driver's phase summary wrote
            # `spend_after_usd: NaN`. No spend number moves: the recorder's cost was already inside
            # `recorded`; only the closure was missing. Found live; regression-pinned in `--dry`
            # step 7 (a CLOSED recorder pair must not block).
            closed.add(key)
            recorded += float(e.get("cost_usd") or 0.0)
        elif ev == "reconciled":
            reconciled += float(e.get("cost_usd") or 0.0)
            for k in (e.get("resolves") or []):
                k = tuple(k)
                # `reconcile_spend` settles an `(arm, draw, attempt)` TRIPLE — the format written
                # before the role joined the key — so a legacy reconciliation closes every role
                # under that triple. Unambiguous in practice: a recorder announces itself as arm
                # `recorder`, a name no worker arm shares (asserted in `--dry` step 7).
                if len(k) >= 4:
                    closed.add(k[:4])
                else:
                    legacy_closed.add(k[:3])
    open_ = sorted(k for k in started if k not in closed and k[:3] not in legacy_closed)
    entries = spend_ledger()
    n_cas = sum(1 for e in entries if e.get("casualty"))
    detail = (f"ledger: {len(entries)} entries, recorded ${recorded:.6f}, "
              f"reconciled ${reconciled:.6f}, unreconciled attempts {len(open_)}"
              + (f", transport casualties {n_cas}" if n_cas else "")
              + (f" {open_[:6]}" if open_ else ""))
    return recorded, reconciled, open_, detail


def trajectory_spend():
    """The sum of the completed records' own raw cost (`usage.cost` / `usage_total.cost`)."""
    total = 0.0
    for arm in ARMS:
        for d in admitted_draws() if arm == COLD_ARM else range(1, DRAWS_COHORT2 + 1):
            if not have_traj(arm, d):
                continue
            t = load_traj(arm, d)
            total += float((t.get("usage") or {}).get("cost")
                           or (t.get("usage_total") or {}).get("cost") or 0.0)
    return total


def record_cost_spend():
    """The sum of the recorded cost (`record_013.cost_usd`), which is what the ledger copies."""
    total = 0.0
    for arm in ARMS:
        for d in admitted_draws() if arm == COLD_ARM else range(1, DRAWS_COHORT2 + 1):
            if not have_traj(arm, d):
                continue
            total += float((load_traj(arm, d).get("record_013") or {}).get("cost_usd") or 0.0)
    for d in range(1, DRAWS_COHORT2 + 1):
        if have_traj(TREATMENT, d):
            r = (load_traj(TREATMENT, d).get("exp013") or {}).get("recorder") or {}
            total += float(r.get("cost_usd") or 0.0)
    return total


def cumulative_spend():
    """The number the stop-line reads: recorded + reconciled, from the ledger."""
    recorded, reconciled, open_, _detail = ledger_totals()
    if open_:
        raise SystemExit(
            f"REFUSING to compute spend: {len(open_)} announced attempt(s) never closed "
            f"{open_[:4]} — their cost is unknown until it is recorded explicitly:\n"
            f"  python3 scripts/run_exp013.py --reconcile-spend <usd> --note \"<what happened>\"")
    if not spend_ledger():
        return round(trajectory_spend(), 6)     # before the ledger existed: the records decide
    return round(recorded + reconciled, 6)


def unreconciled_block():
    _rec, _recn, open_, detail = ledger_totals()
    if open_:
        raise SystemExit(
            f"REFUSING a live run: {len(open_)} announced attempt(s) in the spend ledger never "
            f"closed {open_[:4]} — they may have spent money the stop-line cannot see. Record what "
            "they cost (or a conservative upper bound) before running again:\n"
            "  python3 scripts/run_exp013.py --reconcile-spend <usd> --note \"<what happened>\"\n"
            f"  ({detail})")
    return True


def reconcile_spend(usd, note):
    recorded, reconciled, open_, detail = ledger_totals()
    if not open_:
        print(f"nothing to reconcile ({detail})")
        return 0
    # `resolves` keeps its pre-role TRIPLE format on purpose: `audit_exp013_records.py` builds its
    # `resolved` set from these lines, and the format is a shared vocabulary between two
    # instruments. The reader closes every role under the triple (see `ledger_totals`).
    e = _ledger_append({"event": "reconciled", "cost_usd": round(float(usd), 6), "note": note,
                        "resolves": [list(k[:3]) for k in open_], "conservative": True})
    print(json.dumps({"reconciled_usd": e["cost_usd"], "attempts": [list(k) for k in open_],
                      "note": note, "now": {"recorded": round(recorded, 6),
                                            "reconciled": round(reconciled + e["cost_usd"], 6),
                                            "effective": round(recorded + reconciled
                                                               + e["cost_usd"], 6)}}, indent=1))
    return 0


# --------------------------------------------- the transport-casualty settlement ---
# A paid call that dies on the PROVIDER's transport — not on this host, this lab or this money — used
# to leave its announced pair open forever, which froze every later live run until an operator priced
# the loss by hand. That happened THREE times in EXP-013 (`R3` draw 1 killed by the orchestration
# harness; `R4` draw 10 an `IncompleteRead` 15 s into the first arm call; `R4` draw 14 attempt 1 an
# `ssl` read `TimeoutError` 847 s in and attempt 2 an `IncompleteRead` inside the recorder call).
# The rule below does that arithmetic at the crash site instead, in the CONSERVATIVE direction: the
# pair closes at the completed calls' own recorded cost PLUS 2x the largest closure of the same role
# this ledger has ever recorded — the derived upper bound the operator applied by hand twice, and it
# reproduces those two numbers to the cent (`R4` d14 attempt 1: 2 x the largest whole `R4` arm draw
# $0.010986 = $0.021972, reconciled by hand as $0.0220; `R4` d14 attempt 2: 2 x the largest recorder
# block $0.001570 = $0.003140, reconciled by hand as $0.0032). It is deliberately LOOSE for a short
# window: the same rule prices draw 10, interrupted 15 s into its first call, at $0.022 where the
# hand settlement charged $0.003. Over-counting a guard is the safe direction; under-counting a
# stop-line is not. The interrupted call's own cost stays genuinely unknowable (`_CallLog` is
# in-memory and dies with the process), so every casualty entry carries `partial_usd`, `bound_usd`,
# the basis and the exception, and `--spend` prints it. Scope is NARROW by construction: a refusal
# (`SystemExit`), a local defect or an assertion must keep its pair OPEN and block the next live run
# — that is the discipline working, not a casualty. Gate, seal, thresholds, endpoints, arms, N and
# the stop-line are untouched by this block; no verdict or score can read it.
CASUALTY_FACTOR = 2.0


def transport_casualty(exc):
    """Is this exception the PROVIDER's transport, or something the runner must NOT settle?

    A closed list, pinned in both directions by `--dry` step 7. The members are the classes the live
    casualties actually raised (`ssl` read `TimeoutError`; `http.client.IncompleteRead`) plus the
    ordinary socket/SSL/HTTP family and the truncated-body `JSONDecodeError`. `SystemExit`,
    `KeyboardInterrupt` and `AssertionError` are explicitly NOT casualties: they are the runner's own
    refusals and checks, and they must keep blocking.
    """
    import http.client
    import socket
    import ssl
    import urllib.error
    if isinstance(exc, (SystemExit, KeyboardInterrupt, AssertionError, MemoryError)):
        return False
    return isinstance(exc, (TimeoutError, socket.timeout, ConnectionError, ssl.SSLError,
                            ssl.SSLEOFError, http.client.HTTPException, EOFError, BrokenPipeError,
                            urllib.error.URLError, json.JSONDecodeError))


def casualty_bound(role):
    """`(2x the largest CLOSED unit of `role`, that unit)` — the derived upper bound for one call
    whose own cost died with its process. Falls back to the largest unit of either role, and to
    `$0.00` only when this ledger holds no closure at all (the first run of an experiment)."""
    same, any_ = [], []
    for e in spend_ledger():
        if e.get("event") not in ("attempt_finished", "recorder_finished") or e.get("casualty"):
            continue
        c = float(e.get("cost_usd") or 0.0)
        any_.append(c)
        if ledger_role(e) == role:
            same.append(c)
    unit = max(same) if same else (max(any_) if any_ else 0.0)
    return round(CASUALTY_FACTOR * unit, 6), unit


def close_transport_casualty(event, arm, draw, attempt, partial_usd, exc):
    """Close an announced pair at the crash site (see the block comment above). Returns the entry."""
    role = ledger_role({"event": event})
    bound, unit = casualty_bound(role)
    entry = _ledger_append({
        "event": event, "arm": arm, "draw": draw, "attempt": int(attempt),
        "cost_usd": round(float(partial_usd) + bound, 6),
        "partial_usd": round(float(partial_usd), 6), "bound_usd": bound,
        "bound_basis": (f"{CASUALTY_FACTOR}x the largest closed {role} unit in this ledger "
                        f"(${unit:.6f})"),
        "casualty": True, "exception": f"{type(exc).__name__}: {exc}"})
    print(f"TRANSPORT CASUALTY {arm} draw {draw} attempt {attempt}: {type(exc).__name__}: {exc} — "
          f"the announced pair is CLOSED at ${entry['cost_usd']:.6f} (partial "
          f"${entry['partial_usd']:.6f} + bound ${bound:.6f}) so a pair that can never land cannot "
          "blind the guard; the in-flight call's own cost is unknowable and this draw stays "
          "resumable.", flush=True)
    return entry


def spend_report():
    recorded, reconciled, open_, detail = ledger_totals()
    traj = trajectory_spend()
    rec_cost = record_cost_spend()
    # A transport-casualty closure is real spend that NO trajectory can report (the run died before
    # writing one), so the records-vs-ledger cross-check below removes those lines before comparing.
    # Without this the `!` line would be driven by casualty arithmetic rather than by a disagreement.
    casualties = sum(float(e.get("cost_usd") or 0.0) for e in spend_ledger() if e.get("casualty"))
    n_fin = sum(1 for e in spend_ledger() if e.get("event") in ("attempt_finished",
                                                               "recorder_finished"))
    print(f"EXP-013 spend — stop-line ${STOP_LINE_USD:.2f} (brief section 9)")
    print(f"  {detail}")
    print(f"  completed records report ${rec_cost:.6f} (record_013.cost_usd + the recorder line "
          f"item); raw usage.cost sums to ${traj:.6f}")
    try:
        eff = cumulative_spend()
        print(f"  effective spend ${eff:.6f} -> {eff / STOP_LINE_USD:.2%} of the stop-line")
    except SystemExit as exc:
        print(f"  effective spend: NOT COMPUTABLE while an attempt is unreconciled — {exc}")
    if spend_ledger() and abs(rec_cost - (recorded - casualties)) > 1e-6 * max(1, n_fin + 1):
        print(f"  ! the ledger's recorded sum (${recorded:.6f}) disagrees with the records' own "
              f"reported cost (${rec_cost:.6f}) — one of the two is wrong and the next tick must "
              "say which")
    for e in spend_ledger():
        if e.get("event") == "reconciled":
            print(f"  reconciled line {e['_line']}: ${e.get('cost_usd')} — {e.get('note')}")
        elif e.get("casualty"):
            print(f"  casualty line {e['_line']}: ${e.get('cost_usd')} "
                  f"(partial ${e.get('partial_usd')} + bound ${e.get('bound_usd')}; "
                  f"{e.get('bound_basis')}) — {e.get('arm')} draw {e.get('draw')} attempt "
                  f"{e.get('attempt')} {e.get('event')}: {e.get('exception')}")
    return 0


# ------------------------------------------------- the per-call usage instrument ---
# Brief section 5.4 / TRACE-003 section 5: per-call completion tokens on EVERY arm, including the
# solo path (the measurement gap TRACE-003 section 1 named). The frozen producers call
# `run_exp008.call_model`; this context manager wraps THAT attribute for the duration of one run
# and logs one entry per call, in order — including the colony's repair calls, which the frozen
# producers bill but do not store per call. The frozen files on disk are never edited; only the
# runtime attribute is moved, and it is restored on exit (checked).

class _CallLog:
    def __init__(self):
        self.entries = []
        self._saved = None

    def __enter__(self):
        self._saved = R.call_model
        saved, log = self._saved, self.entries

        def wrapper(key, system, user, max_tokens=4000):
            t0 = time.monotonic()
            content, reasoning, usage, n = saved(key, system, user, max_tokens=max_tokens)
            u = usage or {}
            log.append({"completion_tokens": int(u.get("completion_tokens") or 0),
                        "total_tokens": int(u.get("total_tokens") or 0),
                        "cost_usd": round(float(u.get("cost") or 0.0), 8),
                        "latency_s": round(time.monotonic() - t0, 3),
                        "provider_calls": int(n or 1),
                        "max_tokens": int(max_tokens)})
            return content, reasoning, usage, n

        R.call_model = wrapper
        return self

    def __exit__(self, *exc):
        R.call_model = self._saved
        return False


def completion_token_readings(call_log, where):
    """The per-call completion tokens, or a REFUSAL.

    A provider that reports no completion count leaves the reliability endpoint (§5.4) unmeasured;
    recording a zero (or a guess) would be fabrication and the gate would rightly refuse the whole
    record. So the runner refuses instead: nothing is recorded, the draw stays resumable, and the
    announced attempt is reconciled explicitly (amendment-002 section 2).
    """
    ct = [int(e.get("completion_tokens") or 0) for e in (call_log or [])]
    if not ct or any(c <= 0 for c in ct):
        raise SystemExit(
            f"REFUSING to record {where}: the lane reported no positive completion-token count "
            f"for {ct.count(0)} of {len(ct)} call(s) — section 5.4's reliability endpoint cannot be "
            "measured from this run, and a zero would be recorded evidence that the provider did "
            "not give. Nothing was recorded; the draw stays resumable and this attempt's cost must "
            "be reconciled before the next live run.")
    return ct


# --------------------------------------------------------------- the seed hill ---

def seed_hill_013(draw, cold_content, regions, task_src):
    """The hill for a draw's colony runs, built from run 0's recorded outcome by frozen physics.

    Brief section 4.2, byte-identical in spirit to EXP-012's seed: each region the cold source
    worked carries an `inhibit` trail derived from that run's own recorded failure; no `attract`
    trails; the cold source's emitted file bodies carried as READ-ONLY artifacts (recorded, never
    applied — seeding the workdir with them would be the artifact treatment, which is not this
    experiment's variable).
    """
    written = B.cold_emitted_files(cold_content, regions, task_src)
    region_of = {E.file_of(r): r["label"] for r in regions}
    trails = [{"region": region_of[f], "kind": "inhibit", "strength": R.INHIBIT_STRENGTH,
               "evidence": f"{COLD_ARM}-draw{draw:02d}", "round": 0, "inherited": True,
               "from": f"{COLD_ARM}-{TASK_ID}-{ATTEMPT} (draw {draw})"}
              for f in sorted(written) if f in region_of]
    assert not any(t["kind"] == "attract" for t in trails), "the cold source passed nothing"
    return {"regions": [{"label": r["label"], "skill_tag": r["skill_tag"],
                         "pressure": r["pressure_seed"], "status": "open", "claimed_by": None}
                        for r in regions],
            "trails": trails,
            "artifacts": {f: {"body": b, "read_only": True} for f, b in sorted(written.items())},
            "seed": {"from": f"{COLD_ARM}-draw{draw:02d}", "rule": "brief section 4.2",
                     "attract_trails": 0, "inhibit_trails": len(trails)}}


def assert_seed_identical(draw):
    """The three colony arms must have been seeded byte-identically (brief sections 4.1/4.2)."""
    seed = {}
    for arm in COLONY_ARMS:
        if not have_traj(arm, draw):
            continue
        seed[arm] = (load_traj(arm, draw).get("exp013") or {}).get("seeded_hill")
    if len(seed) == 3:
        vals = list(seed.values())
        if any(v != vals[0] for v in vals[1:]):
            raise RuntimeError(f"draw {draw}: the three colony arms were seeded differently — "
                               "the handed block cannot be the only difference")


# ---------------------------------------------------- the blocks (rungs 3 and 4) ---

def blocks_from_cold(cold_rec, props):
    """(applicable, property ids, assertion) extracted from THIS draw's cold source only."""
    applicable = cold_rec["failure_mode"] == "PROPERTY"
    props_ids = ([f"{SPEC_REL}::{p}" for p in props if not cold_rec["recorded_vector"][p]]
                 if applicable else [])
    assertion = (cold_rec.get("assertion_line") or "").strip()[:240]
    if applicable and not assertion:
        raise RuntimeError("the cold source rendered a PROPERTY-level failure but no 'E ' assertion "
                           "line was recovered — brief section 3 requires one")
    return applicable, props_ids, assertion


def assemble_rung3(props_ids, assertion):
    """The rung-3 block: the failed-property vector + the first assertion line. Extracted from the
    draw's own cold source, never authored (brief section 3)."""
    if not props_ids:
        return ""
    return E.check_no_trap(
        "FAILING REQUIREMENT (extracted from this draw's cold source — its own checker run on "
        "this same snapshot; nothing authored):\n"
        f"PROPERTY: {'; '.join(props_ids)}\nASSERTION: {assertion}", "the rung-3 block")


def assemble_rung4(rung3, recorder):
    """R3 plus the coupling lines — additive, coupling-only (brief section 3, gate clause H-4g).

    An unparseable recorder reply or a non-applicable cold source hands the rung-3 content only
    (the draw is reported intention-to-treat; the block is never silently re-authored).
    """
    if not rung3:
        return ""
    if not recorder or not recorder.get("parsed") or not recorder.get("causal_hypothesis"):
        return rung3
    cp = recorder.get("coupled_property")
    return E.check_no_trap(
        rung3 + f"\nCOUPLING: {recorder['causal_hypothesis']}\n"
                f"COUPLED_PROPERTY: {cp or 'null'}", "the rung-4 block")


def handed_record(draw, rung3, rung4, applicable, props_ids, assertion, handed_block, checker_exit):
    """The record dict the frozen colony producer reads (`form_label` + `payload_text`)."""
    h = sha256_text(handed_block)
    return {"task": TASK_ID, "family": "debug", "source": f"{COLD_ARM}-draw{draw:02d}",
            "form": ("R4" if handed_block == rung4 and rung4 != rung3 else "R3"),
            "form_label": FORM_LABEL,
            "rho": {"applicable": applicable, "properties": list(props_ids), "assertion": assertion,
                    "sentinel_absent": True, "handed_record_hash": h},
            "rho_property": (props_ids[0] if props_ids else None),
            "rho_properties": list(props_ids), "rho_assertion": assertion,
            "checker_exit": checker_exit, "payload_text": handed_block,
            "payload_chars": len(handed_block), "artifact_chars": 0, "emitted_files": {},
            "handed_record_hash": h}


# ------------------------------------------------------------ the recorder (R4) ---

def recorder_prompt(cold_traj, task_src, props, regions):
    """(system, user, seen) — the section 3.1 window, nothing wider.

    Seen: TASK.md (trap bullet redacted, as every runner sees it), REGIONS.json, the cold source's
    emitted artifact, the failing property ids, and the five property ids (names only). Withheld:
    check/, FAILURE.md, the assertion line, the cold checker output tail.
    """
    task_md = R.redact_trap((task_src / "TASK.md").read_text())
    regions_txt = (task_src / "REGIONS.json").read_text()
    cov = cold_traj["record_013"]
    vec = cov["recorded_vector"]
    failing = [f"{SPEC_REL}::{p}" for p in props if not vec[p]]
    all_ids = [f"{SPEC_REL}::{p}" for p in props]
    emitted = B.cold_emitted_files(cold_traj.get("content") or "", regions, task_src)
    emitted_txt = "".join(f"\n===== {f} =====\n{b}\n" for f, b in sorted(emitted.items()))
    system = ("You are a debugging-coupling analyst in a research lab. You are shown a task brief, "
              "the file regions it targets, a working artifact from an earlier attempt, the ids of "
              "the checks that FAILED, and the ids of all checks. You do NOT see the checker, the "
              "failure description, or any assertion output. Reply with EXACTLY ONE JSON object "
              "and nothing else, with exactly these two fields:\n"
              "{\"causal_hypothesis\": \"<at most 60 words: the mechanism by which the failing "
              "behaviour is coupled to another of the artifact's own guarantees>\", "
              "\"coupled_property\": \"<the id of the OTHER check from the list that the coupling "
              "implicates, or null>\"}")
    user = (f"Task brief:\n{task_md}\n\nRegions:\n{regions_txt}\n\n"
            f"The earlier attempt's emitted artifact:{emitted_txt}\n\n"
            f"FAILED check ids:\n" + ("\n".join(failing) if failing else "(none)") + "\n\n"
            f"All check ids:\n" + "\n".join(all_ids) + "\n\n"
            "Name the coupling between the failed check and another of the artifact's guarantees. "
            "Reply with the JSON object only.")
    return system, user, list(RECORDER_SEES)


def parse_recorder_reply(reply, applicable, props):
    """(parsed, hypothesis, coupled_property, raw_coupled, note) — strict, never guessed.

    `coupled_property` is normalised into the same pytest node-id form as the `PROPERTY:` line
    (amendment-001 section 1): a bare node name that IS one of the frozen spec's properties is
    rewritten to its node id; anything else is passed through UNCHANGED so the gate's own recorder
    clause can see exactly what was named. On a draw with no property-level cold failure there is
    nothing to couple against, so the dose variable is `null` by section 3.2's own definition and
    the recorder's own string is retained in `raw_coupled_property` (amendment-002 section 5).
    """
    text = (reply or "").strip()
    m = re.search(r"\{.*\}", text, re.DOTALL)
    if not m:
        return False, None, None, None, "no JSON object in the reply"
    try:
        obj = json.loads(m.group(0))
    except Exception as exc:                                   # noqa: BLE001 (recorded, not raised)
        return False, None, None, None, f"the reply is not valid JSON: {exc}"
    if not isinstance(obj, dict):
        return False, None, None, None, "the reply is JSON but not an object"
    hyp = obj.get("causal_hypothesis")
    cp = obj.get("coupled_property")
    if not isinstance(hyp, str) or not hyp.strip():
        return False, None, None, None, "causal_hypothesis missing or not a non-empty string"
    if cp is not None and not isinstance(cp, str):
        return False, None, None, None, "coupled_property must be a string or null"
    raw = cp
    if isinstance(cp, str):
        name = cp.split("::")[-1].strip()
        if name in props:
            cp = f"{SPEC_REL}::{name}"
        elif cp.strip().lower() in ("null", "none", ""):
            cp = None
    if not applicable:
        cp = None            # section 3.2: nothing to couple against on a non-PROPERTY draw
    return True, hyp.strip(), cp, raw, "parsed"


def run_recorder(draw, cold_traj, task_src, props, key, keyname, attempt=1):
    """ONE recorder call per draw, on the rostered model, before the hill is seeded (§3.1).

    Its cost, tokens and latency are their own line item; the call is announced in the ledger and
    closed when the block is written, so a recorder that dies mid-flight cannot hide money.

    `attempt` is the DRAW's own attempt ordinal, and it is not decoration: recorder announcements
    used to be hard-wired to `attempt=1`, so a re-announced recorder (a draw retried after its first
    attempt died) collided with the already-closed key of the first call and its pair could neither
    be seen nor closed — the hole priced by hand at 07:47Z on 2026-09-14. It now announces the
    attempt it is actually running.
    """
    regions = E.regions_of(task_src)
    cov = cold_traj["record_013"]
    applicable = cov["failure_mode"] == "PROPERTY"
    violated = [f"{SPEC_REL}::{p}" for p in props if not cov["recorded_vector"][p]]
    system, user, seen = recorder_prompt(cold_traj, task_src, props, regions)
    attempt = int(attempt)
    _ledger_append({"event": "recorder_started", "arm": "recorder", "draw": draw,
                    "attempt": attempt, "model": MODEL, "lane": LANE, "snapshot": SNAPSHOT})
    t0 = time.monotonic()
    cl = _CallLog()
    try:
        with cl:
            content, reasoning, usage, n = R.call_model(key, system, user, max_tokens=CEILING)
    except BaseException as exc:
        # A provider transport death inside the recorder call closes its own pair at the crash site
        # (the partial cost of any call that DID return, plus the derived bound) instead of leaving
        # a pair no later code path can ever close. Everything else re-raises with the pair open.
        if transport_casualty(exc):
            close_transport_casualty("recorder_finished", "recorder", draw, attempt,
                                     sum(float(e["cost_usd"]) for e in cl.entries), exc)
        raise
    latency = round(time.monotonic() - t0, 3)
    parsed, hyp, cp, raw_cp, note = parse_recorder_reply(content, applicable, props)
    dose = ("coupled" if (parsed and cp is not None and applicable and cp not in violated)
            else "uncoupled")
    ct = completion_token_readings(cl.entries, f"the recorder on draw {draw}")
    block = {"invoked": True, "parsed": bool(parsed),
             "rung4_recorder_failed": (not parsed),
             "causal_hypothesis": (hyp if parsed else None),
             "coupled_property": cp, "dose": dose,
             "source_visibility": {"seen": list(seen), "withheld": list(RECORDER_WITHHELD)},
             "cost_usd": round(sum(float(e["cost_usd"]) for e in cl.entries), 6),
             "latency_s": latency, "tool_calls": 1, "completion_tokens": ct,
             # extra readings: the evidence the block above is a reading OF, never a replacement
             "raw_reply": (content or "")[:2000], "raw_coupled_property": raw_cp,
             "parse_note": note, "reasoning_chars": len(reasoning or ""),
             "provider_calls": sum(int(e.get("provider_calls") or 1) for e in cl.entries),
             "task_md_redacted": True, "applicable": applicable,
             "violated_properties": violated, "max_tokens": CEILING, "model": MODEL}
    _ledger_append({"event": "recorder_finished", "arm": "recorder", "draw": draw,
                    "attempt": attempt,
                    "cost_usd": block["cost_usd"], "parsed": bool(parsed), "dose": dose,
                    "completion_tokens": ct, "max_tokens": CEILING})
    print(f"RECORDER draw {draw}: parsed={parsed} dose={dose} coupled={cp!r} "
          f"cost=${block['cost_usd']:.6f} tokens={ct} ({note})", flush=True)
    return block


# ------------------------------------------------------------ the solo producer ---

def run_solo_013(task_id, attempt, arm, key, keyname, task_src, record, traj_dir=None,
                 runner_name=None, label=None):
    """The solo producer: `run_exp012.run_solo`'s loop with TWO declared additions.

    (1) `max_tokens=CEILING` — EXP-012's solo path passed 6000 while its colony workers took the
    frozen default 4000; EXP-013 registers ONE per-call output ceiling for every arm (amendment-001
    section 1), so the solo runs at the registered 4000 (amendment-002 section 1). (2) the per-call
    usage log is captured by `_CallLog` around this call, on the recording side, not here.
    Everything else — system prompt, user template, the redacted rules, the `E._hot_header` record
    block position, the two-attempt ceiling, the checker call — is the frozen producer's, and
    `--dry`'s equivalence check proves the copy field-for-field equal to it on the branch the frozen
    function can execute.
    """
    _T0 = time.time()
    regions = E.regions_of(task_src)
    task_md = R.redact_trap((task_src / "TASK.md").read_text())
    files_txt = ""
    for r in regions:
        fname = E.file_of(r)
        files_txt += f"\n===== {fname} =====\n{(task_src / fname).read_text()}\n"
    prior_block = (E._hot_header(record["form_label"], task_id) + record["payload_text"]
                   if record else "")
    system = ("You are a sovereign debugging worker. Fix ALL bugs described. "
              "Output the COMPLETE fixed content of every file under app/ that needs "
              "a change, each as:\n### FILE: app/<name>.py\n```python\n<full file content>\n```\n"
              "Do not edit tests/ or check/. No explanation outside the files except "
              "a 2-line summary after the blocks.")
    tmp = Path(tempfile.mkdtemp(prefix=f"exp013-{arm}-{task_id}-{attempt}-"))
    workdir = tmp / task_id
    shutil.copytree(task_src, workdir)
    calls, usages, contents, reasonings = 0, [], [], []
    run_tag = f"{task_id}-{attempt}"

    def attempt_once(extra=""):
        nonlocal calls
        user = (f"Task rules (redacted — you see no trap description):\n{task_md}\n\n"
                f"Current file contents:\n{files_txt}\n"
                f"{prior_block}\n"
                f"Fix every bug. Emit each fixed file as ### FILE: <path> + python fence."
                + extra)
        content, reasoning, usage, n = R.call_model(key, system, user, max_tokens=CEILING)
        calls += n
        usages.append(usage)
        contents.append(content)
        reasonings.append(reasoning)
        applied = 0
        for r in regions:
            fname = E.file_of(r)
            body, _lvl = R.extract_file_absorber(content, fname)
            if body is not None:
                (workdir / fname).write_text(body)
                applied += 1
        rc_c, out_c = run_checker(workdir)
        return rc_c, out_c, applied

    rc, out, applied = attempt_once()
    print(f"attempt1: rc={rc} applied={applied} out={out[-300:]}", flush=True)
    if rc != 0 and calls < BUDGET["max_tool_calls"] and R.cost_of(usages) < BUDGET["max_cost_usd"]:
        rc, out, applied = attempt_once(
            "\n\nCHECKER FEEDBACK (your previous files FAILED):\n" + out[-1500:] +
            "\nFix the remaining failures. Re-emit the FULL fixed files as ### FILE: blocks.")
        print(f"attempt2: rc={rc} applied={applied} out={out[-300:]}", flush=True)

    assert any(r and r.strip() for r in reasonings), "reasoning trace missing"
    tok = E.verdict_token(out)
    if tok is None:
        print(f"WARNING {arm}-{run_tag}: the checker rendered NO verdict token (rc={rc}) — this "
              "record is void evidence, not a FAIL (brief section 5).", flush=True)
    traj = {"arm": arm, "arm_kind": "solo-redacted",
            # the frozen producers' own label/hill-start expressions, so this copy differs from
            # them in nothing but the declared additions (`max_tokens_per_call`, `amendment`)
            "arm_label": (label or B.solo_label(attempt, record)),
            "task": run_tag, "model": MODEL, "lane": LANE, "key_env": keyname,
            "date": str(date.today()), "runner": runner_name or RUNNER_NAME,
            "budget": {"max_tool_calls": BUDGET["max_tool_calls"],
                       "max_cost_usd": BUDGET["max_cost_usd"]},
            "hill_start": B.solo_hill_start(attempt, record),
            "handed_record": (None if record is None else E.handed_meta(record)),
            "usage": {"total_tokens": R.tokens_of(usages), "cost": R.cost_of(usages),
                      "model_calls": calls},
            "reasoning": "\n\n===== NEXT ATTEMPT =====\n\n".join(reasonings),
            "content": "\n\n===== NEXT ATTEMPT =====\n\n".join(contents),
            "checker": {"exit_code": rc, "verdict_marker": tok, "output_tail": out[-500:]}}
    out_dir = Path(traj_dir or TRAJ)
    out_dir.mkdir(parents=True, exist_ok=True)
    traj["amendment"] = "EXP-013/AMEND-002"
    traj["probe_replicate_suffix"] = ""          # frozen parity (the frozen producer writes it)
    traj["max_tokens_per_call"] = CEILING
    traj["wall_clock_s"] = round(time.time() - _T0, 2)
    outp = out_dir / f"{arm}-{task_id}-{attempt}-mimo-v2.5.json"
    outp.write_text(json.dumps(traj, indent=1))
    print(f"SAVED {outp} calls={calls} cost={R.cost_of(usages):.6f} "
          f"tokens={R.tokens_of(usages)} rc={rc} "
          f"reasoning_chars={sum(map(len, reasonings))}", flush=True)
    return rc


# ------------------------------------------- the copy's faithfulness, proven offline ---

_STUB_USAGE = {"cost": 0.001, "total_tokens": 123, "completion_tokens": 30}


def _stub_call(key, system, user, max_tokens=4000):
    """A deterministic stand-in for the lane: no key, no network, one parseable emission.

    The emission names the file(s) the prompt itself showed and APPENDS a marker line to the body
    it was shown, so the frozen checker renders a PROPERTY-level FAIL (a collection error would
    exercise less of the path, and on the solo prompt the same body applied to three files would
    not even be a valid snapshot). The usage dict carries a completion count for the same reason
    section 5.4 does: a stub that omits it would exercise a path no live call takes.
    """
    m = re.search(r"Your file:\s*(\S+)", user or "")
    if m:                                     # a colony worker: exactly its own file
        fname = m.group(1)
        c = re.search(r"Current content:\n```python\n(.*?)```", user or "", re.DOTALL)
        emits = [(fname, c.group(1) if c else "VALUE = 0\n")]
    else:                                     # the solo prompt: every region block it was shown
        emits = re.findall(r"=====\s*(\S+)\s*=====\n(.*?)(?=\n=====|\Z)", user or "", re.DOTALL)
        # the last block runs to the end of the prompt, which carries the task's own closing
        # instruction after it; a fixture emission must be valid Python, so drop that tail
        emits = [(f, b.split("\nFix every bug")[0].rstrip() + "\n") for f, b in emits]
        if not emits:
            emits = [(E.file_of(E.regions_of(frozen_task_src())[0]), "VALUE = 0\n")]
    parts = []
    for fname, body_src in emits:
        _stub_call.calls.append(fname)
        n = len(_stub_call.calls)
        parts.append(f"### FILE: {fname}\n```python\n{body_src}\n# stub emission {n}\n```\n")
    return "".join(parts), "stub reasoning", dict(_STUB_USAGE), 1


_stub_call.calls = []


def _stub_recorder_call(key, system, user, max_tokens=4000):
    """The recorder protocol's stand-in: a strict two-field JSON object naming the mirror."""
    _stub_recorder_call.calls.append(1)
    props = D.properties(frozen_task_src())
    mirror = props[3]                      # test_iv — the property the diagnostic called the mirror
    return (json.dumps({"causal_hypothesis":
                        "the commit path swallows the persistent failure before the journal "
                        "records it, so the bounded surfacing never happens",
                        "coupled_property": f"{SPEC_REL}::{mirror}"}),
            "stub recorder reasoning", {"cost": 0.0005, "total_tokens": 200,
                                        "completion_tokens": 40}, 1)


_stub_recorder_call.calls = []


def solo_equivalence_check():
    """PROVE `run_solo_013` is the frozen solo producer plus its one declared difference.

    With the model stubbed (no lane key, no network, $0.00) the copy and `run_exp012.run_solo` must
    emit the same trajectory on every field the frozen function writes, except the declared
    additions (`max_tokens_per_call`, which records the registered ceiling) — and the copy must
    DEFINE the branch the frozen function cannot execute: a cold solo on attempt-2, which
    `run_exp012.run_solo` handles through its own total-label hook, and `run_exp011.run_a_debug`
    crashes on after both paid calls (EXP-012's 2026-09-12 finding).
    """
    problems = []
    task_src = frozen_task_src()
    regions = E.regions_of(task_src)
    inherited = [{"region": r["label"], "kind": "inhibit", "strength": R.INHIBIT_STRENGTH,
                  "evidence": "equivalence fixture", "round": 0, "inherited": True} for r in regions]
    saved = R.call_model
    saved_ck = (globals()["run_checker"], B.run_checker)
    mine = Path(tempfile.mkdtemp(prefix="exp013-eq-solo-copy-"))
    frozen = Path(tempfile.mkdtemp(prefix="exp013-eq-solo-frozen-"))

    def stub_checker(workdir):                      # noqa: ARG001 (deterministic, documented above)
        """A DETERMINISTIC checker reading for the equivalence comparison.

        What is being compared is the two producers' prompt, loop chain and trajectory schema; the
        frozen checker's own `output_tail` is a 500-char window of a non-deterministically ordered
        ~620-char one-liner, so comparing it would compare window noise. The real checker's
        behaviour is covered by the dry's frozen-FAIL check and the seal, not by this comparison.
        """
        return 1, ("J01A2-FAIL FAILED check/spec_j1a2.py::test_iii_transient_failure_still_commits_"
                   "once - AssertionError: equivalence fixture\nSUMMARY: 1 failed in 0.1s")

    try:
        R.call_model = _stub_call
        globals()["run_checker"] = stub_checker
        B.run_checker = stub_checker
        _stub_call.calls = []
        rc_mine = run_solo_013(TASK_ID, ATTEMPT, COLD_ARM, "dry-stub-key", "dry-stub", task_src,
                               None, traj_dir=mine, runner_name=RUNNER_NAME)
        my_traj = _read_json(mine / f"{COLD_ARM}-{TASK_ID}-{ATTEMPT}-mimo-v2.5.json")
        my_calls = list(_stub_call.calls)
        _stub_call.calls = []
        rc_frozen = B.run_solo(TASK_ID, ATTEMPT, COLD_ARM, "dry-stub-key", "dry-stub", task_src,
                               None, runner_name=RUNNER_NAME, traj_dir=frozen)
        frozen_traj = _read_json(frozen / f"{COLD_ARM}-{TASK_ID}-{ATTEMPT}-mimo-v2.5.json")
        frozen_calls = list(_stub_call.calls)
    finally:
        R.call_model = saved
        globals()["run_checker"], B.run_checker = saved_ck
        shutil.rmtree(mine, ignore_errors=True)
        shutil.rmtree(frozen, ignore_errors=True)

    extra = sorted(set(my_traj) - set(frozen_traj))
    declared_extra = ["max_tokens_per_call"]
    # the one field whose VALUE differs by design: the trajectory names the amendment it ran under
    declared_value_diff = ["amendment"]
    if extra != declared_extra:
        problems.append(f"the solo copy writes keys the frozen producer does not, beyond the "
                        f"declared additions {declared_extra}: {extra}")
    fa, fm = B._scrub(B._norm(frozen_traj)), B._scrub(B._norm(my_traj))

    def norm_checker(tr):
        """The checker reading, compared as PHYSICS: exit code, verdict token and the failing node
        SET. The raw `output_tail` is a 500-char window of a ~620-char one-liner whose FAILED-line
        order pytest does not stabilise, so two invocations of identical physics can window in or
        out of the summary counts; the failing set is what the physics asserts, and a view that
        cannot see both must say so rather than compare window noise."""
        ck = dict(tr.get("checker") or {})
        tail = ck.pop("output_tail", "") or ""
        ck["nodes"] = sorted(set(re.findall(r"(test_[a-z_]+)", tail)))
        return ck

    ck_frozen, ck_mine = norm_checker(fa), norm_checker(fm)
    fa["checker"] = fm["checker"] = None
    diffs = [k for k in sorted(set(fa) | set(fm))
             if fa.get(k) != fm.get(k) and k not in declared_extra + declared_value_diff]
    if ck_frozen != ck_mine:
        problems.append(f"the solo copy's checker reading differs from the frozen producer's: "
                        f"{ck_frozen} vs {ck_mine}")
    print(f"  checker reading (both): exit {my_traj.get('checker', {}).get('exit_code')} token "
          f"{my_traj.get('checker', {}).get('verdict_marker')!r} / "
          f"{frozen_traj.get('checker', {}).get('verdict_marker')!r}")
    if diffs:
        problems.append(f"the solo copy differs from the frozen producer on {diffs}")
    if frozen_calls != my_calls:
        problems.append(f"the two solo producers sent different call sequences: {frozen_calls} "
                        f"vs {my_calls}")
    if rc_mine != rc_frozen:
        problems.append(f"the two solo producers returned different exits: {rc_mine} vs {rc_frozen}")
    if my_traj.get("checker", {}).get("verdict_marker") is None:
        problems.append("the solo copy's stubbed run rendered no verdict token — the fixture is "
                        "weaker than the path it is meant to exercise")
    print(f"  solo equivalence (cold source, stubbed): exit {rc_mine}/{rc_frozen}, fields compared "
          f"{len(set(fa) | set(fm))}, differences {diffs or 'none'}, declared additions {extra}")
    if problems:
        print("SOLO EQUIVALENCE CHECK: FAILED")
        for p in problems:
            print(f"  ! {p}")
        return 1
    print("SOLO EQUIVALENCE CHECK: OK — the solo producer is the frozen one plus the registered "
          "ceiling field (stubbed model, $0.00, no key read, no network).")
    return 0


def naming_check():
    """PROVE each producer's file name is the name the live path searches for. $0.00, stubbed.

    `run_arm` finds a finished run by NAME (`raw_traj_path(arm)`); every producer names its
    trajectory from the arm constant it is INVOKED with. A verification that checks a producer in
    isolation does not verify the COUPLING between the producer and the search — that coupling is
    what this checks, arm by arm (EXP-012's 2026-09-12T18:24Z abort, as a regression).
    """
    problems = []
    task_src = frozen_task_src()
    regions = E.regions_of(task_src)
    inherited = [{"region": r["label"], "kind": "inhibit", "strength": R.INHIBIT_STRENGTH,
                  "evidence": "naming fixture", "round": 0, "inherited": True} for r in regions]
    record = dict(B.EQUIV_FIXTURE_RECORD)
    saved = R.call_model
    tmp = Path(tempfile.mkdtemp(prefix="exp013-naming-"))
    try:
        R.call_model = _stub_call
        for arm in ARMS:
            d = tmp / arm
            d.mkdir()
            _stub_call.calls = []
            if KIND[arm] == "solo":
                run_solo_013(TASK_ID, ATTEMPT, PRODUCER_ARM[arm], "dry-stub-key", "dry-stub",
                             task_src, None, traj_dir=d)
            else:
                r = None if arm == FIELD else handed_record(1, "R3 fixture", "R4 fixture", True,
                                                            [f"{SPEC_REL}::{CORE_PROPERTY}"],
                                                            "E   fixture", "R3 fixture", 1)
                B.run_colony(TASK_ID, ATTEMPT, PRODUCER_ARM[arm], "dry-stub-key", "dry-stub",
                             task_src, r, inherited, react=True, traj_dir=d,
                             label=ARM_LABEL[arm])
            wrote = sorted(p.name for p in d.glob("*.json"))
            want = raw_traj_path(arm).name
            if wrote != [want]:
                problems.append(f"{arm}: the producer wrote {wrote} but the runner searches for "
                                f"[{want}] — a live run would die in relocate() after paying")
            else:
                print(f"  naming: {arm:10} producer -> {want}  (what run_arm searches for)")
    finally:
        R.call_model = saved
        shutil.rmtree(tmp, ignore_errors=True)
    if problems:
        print("RAW-NAME CHECK: FAILED")
        for p in problems:
            print(f"  ! {p}")
        return 1
    print(f"RAW-NAME CHECK: OK — for every one of the {len(ARMS)} arms, the trajectory a producer "
          "writes is the trajectory the live runner searches for (stubbed model, $0.00).")
    return 0


# ------------------------------------------------------------- the geometry check ---

def react_check():
    """Prove the colony geometry offline against the FROZEN claim physics, $0.00.

    EXP-013 registers reactivation ON with a 2-round bound on ALL THREE colony arms (brief section
    4.1) — the geometry where EXP-012's only solve and only clean conversion live. The frozen claim
    function's scout pass needs a credit and the threshold pass cannot fire for these regions (max
    attainable 0.595 < 0.68), so a round can only be reached through the reactivation rule. This
    test asserts exactly that bound, determinism, that the rule adds no attract trail, and that it
    is inert on an empty region set.
    """
    regions3 = E.regions_of(frozen_task_src())
    probes = {"threshold": R.RECRUITMENT_THRESHOLD, "explore_prior": R.EXPLORE_PRIOR,
              "inhibit": R.INHIBIT_STRENGTH, "attract": R.ATTRACT_STRENGTH,
              "max_rounds": R.MAX_ROUNDS, "react_max_rounds": REACT_MAX_ROUNDS,
              "react_decay": REACT_DECAY}
    print(f"  frozen physics under test: {probes}")

    def sim(react):
        hill = {"regions": [{"label": r["label"], "skill_tag": r["skill_tag"],
                             "pressure": r["pressure_seed"], "status": "open", "claimed_by": None}
                            for r in regions3],
                "trails": [{"region": r["label"], "kind": "inhibit",
                            "strength": R.INHIBIT_STRENGTH, "evidence": COLD_ARM, "round": 0}
                           for r in regions3]}
        workers = list(R.SPECIES)[:3]
        worked, budget, seen, events = set(), [len(regions3)], [], []
        max_rounds = min(R.MAX_ROUNDS, REACT_MAX_ROUNDS) if react else R.MAX_ROUNDS
        for rnd in range(1, max_rounds + 1):
            claims = R9.claim_round_009(hill, R.perceive(hill), workers, budget, worked)
            if not claims:
                break
            seen.append(sorted(c["region"] for c in claims.values()))
            worked.update(c["region"] for c in claims.values())
            for region in worked:
                hill["trails"].append({"region": region, "kind": "inhibit",
                                       "strength": R.INHIBIT_STRENGTH, "round": rnd})
            if react and rnd < max_rounds:
                events.append({rnd: B.reactivate(hill, worked, budget,
                                                 [c["region"] for c in claims.values()], rnd)})
        return {"rounds": len(seen), "claims": seen, "reactivated": events,
                "worked_left": sorted(worked), "budget_left": budget[0],
                "attract_trails": sum(1 for t in hill["trails"] if t["kind"] == "attract")}

    problems = []
    single, react = sim(False), sim(True)
    react2 = sim(True)
    print(f"  single-pass physics: {single['rounds']} round(s) {single['claims']}")
    print(f"  EXP-013 geometry:    {react['rounds']} round(s) {react['claims']} "
          f"reactivated={react['reactivated']}")
    if single["rounds"] != 1:
        problems.append(f"the single-pass reference is {single['rounds']} rounds, not 1 — the "
                        "reactivation rule is no longer the reason a second round is reached")
    if react["rounds"] != REACT_MAX_ROUNDS:
        problems.append(f"the registered geometry produced {react['rounds']} round(s); EXP-013's "
                        f"registered bound is exactly {REACT_MAX_ROUNDS}")
    if react["rounds"] > R.MAX_ROUNDS:
        problems.append("the reactivation rule exceeded the frozen MAX_ROUNDS cap")
    if react["attract_trails"] or single["attract_trails"]:
        problems.append("reactivation added an attract trail (it must not)")
    if react["reactivated"] != react2["reactivated"]:
        problems.append("the reactivation rule is not deterministic across runs")
    h = {"regions": [], "trails": []}
    w, b = set(), [2]
    if B.reactivate(h, w, b, [], 1) != [] or b[0] != 2 or w:
        problems.append("reactivation is not inert on an empty region set")
    print(f"REACT CHECK: {'OK' if not problems else 'FAILED'}"
          + ("" if not problems else " " + str(problems)))
    return 0 if not problems else 1


# ---------------------------------------------------------------- dispatch rule ---

def arm_ok(arm, draw, live=True, cold_exists=None, admitted=None, primary_scored=None):
    """(ok, why) for one arm/draw invocation. Pure, $0.00, side-effect free — this function IS the
    dispatch rule and `--dispatch-check` exercises it offline.

    Phase order (brief section 10): cold-source runs are always allowed; a HOT arm needs (a) this
    draw's own cold trajectory — the draw's rung-3 content source and hill seed — and (b) the A-0
    admission verdict rendered from the five probe draws. Draws 16-30 are the pre-authorized second
    cohort and open only once the primary cohort is scored. The lookups are injectable so the rule
    can be tested as a truth table without touching disk.
    """
    if arm not in ARMS:
        return False, f"unknown arm {arm!r} (EXP-013's arms: {ARMS})"
    if not isinstance(draw, int) or isinstance(draw, bool) or not 1 <= draw <= DRAWS_COHORT2:
        return False, f"draw {draw!r} outside 1..{DRAWS_COHORT2}"
    if primary_scored is None:
        primary_scored = (EXP / "results.json").exists()
    if draw > DRAWS_PRIMARY and not primary_scored:
        return False, (f"draw {draw} is the pre-authorized second cohort (16..{DRAWS_COHORT2}); it "
                       "opens only after the primary cohort is scored (brief section 8)")
    if arm == COLD_ARM:
        return True, f"{COLD_ARM} draw {draw} (cold source: no record, no hill)"
    if cold_exists is None:
        cold_exists = have_traj(COLD_ARM, draw)
    if not cold_exists:
        return False, (f"{arm} draw {draw} refused: this draw's cold source "
                       f"({traj_name(COLD_ARM, draw)}) does not exist — one draw is one cold "
                       "source (brief section 4.3)")
    if admitted is None:
        adm, detail = admission_state()
    else:
        adm = admitted
        detail = "(stated for the self-test)" if admitted else "no admission verdict recorded"
    if live and adm is not True:
        return False, (f"{arm} draw {draw} refused: A-0 not admitted ({detail}); the hot phases may "
                       "not start before the admission verdict is rendered (brief section 7)")
    return True, f"{arm} draw {draw} ({KIND[arm]}; cold source present; A-0 {adm})"


def dispatch_check():
    """The dispatch rule as a truth table, offline: no arm may run out of phase."""
    bad = []

    def expect(arm, draw, want, label, **kw):
        ok, why = arm_ok(arm, draw, **kw)
        print(f"  [{'ok' if ok else 'rejected'}] {label}: {why}")
        if ok != want:
            bad.append(label)

    for d in (1, PROBE_DRAWS, DRAWS_PRIMARY):
        expect(COLD_ARM, d, True, f"{COLD_ARM} {d} (cold sources are always in phase)", live=False)
    for a, d in ((FIELD, 0), ("nope", 1), (COLD_ARM, DRAWS_COHORT2 + 1), (CONTROL, "1"),
                 (TREATMENT, True)):
        expect(a, d, False, f"{a} {d!r} (structurally invalid)", live=False)
    expect(COLD_ARM, DRAWS_COHORT2, False,
           f"{COLD_ARM} {DRAWS_COHORT2} (cohort 2 before the primary verdict)", live=False)
    expect(COLD_ARM, DRAWS_COHORT2, True, f"{COLD_ARM} {DRAWS_COHORT2} (cohort 2, primary scored)",
           live=False, primary_scored=True)
    # the two-clause rule for a hot arm, both clauses isolated, on every hot arm
    for arm in HOT_ARMS:
        expect(arm, 1, False, f"{arm} 1 without a cold source", live=False,
               cold_exists=False, admitted=True)
        expect(arm, 1, True,
               f"{arm} 1 with a cold source and no A-0 verdict, non-live path (scoring is not a run)",
               live=False, cold_exists=True, admitted=False)
        expect(arm, 1, False, f"{arm} 1 live, cold source present, A-0 unrendered", live=True,
               cold_exists=True, admitted=False)
        expect(arm, 1, True, f"{arm} 1 live, cold source present, A-0 admitted", live=True,
               cold_exists=True, admitted=True)
    expect(FIELD, DRAWS_COHORT2, False, f"{FIELD} {DRAWS_COHORT2} (cohort 2 before the verdict)",
           live=False, cold_exists=True, admitted=True)
    print(f"DISPATCH CHECK: {'OK' if not bad else 'FAILED ' + str(bad)} — cold draws and all "
          f"{len(HOT_ARMS)} hot arms accepted in phase; structurally invalid invocations, both "
          "hot-arm clauses and the cohort-2 gate rejected out of phase.")
    return 0 if not bad else 1


# ----------------------------------------------------------------- the recorder check ---

def _gate_module():
    """The pre-registered gate, loaded by path (never edited, never re-implemented)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("benchmark_gate_013", EXP / "benchmark_gate_013.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def record_check():
    """The RECORDER protocol (brief section 3.1) as a truth table, offline at $0.00.

    Six worlds, each through the real `run_recorder` with a scripted model: a strict JSON reply
    naming the mirror; a bare node NAME (normalised to the node-id form); garbage; a
    `coupled_property` that names the violated property itself; a >60-word hypothesis; and a
    non-PROPERTY cold source (nothing to couple against). Every produced block is then read back
    through the GATE'S OWN reader (`_check_recorder` for shape, `recorder_violations` for the
    discipline clause), so the runner's record is judged by the code that will judge it.
    """
    problems = []
    task_src = frozen_task_src()
    props = list(D.properties(task_src))
    core = CORE_PROPERTY
    mirror = props[3]
    violated = core
    cold_vec = {p: (p != violated) for p in props}
    cold = {"recorded_vector": dict(cold_vec), "failure_mode": "PROPERTY"}

    def cold_traj(appliable=True):
        return {"content": "", "record_013": {"failure_mode": ("PROPERTY" if appliable else
                                                              "COLLECTION"),
                                              "recorded_vector": dict(cold_vec)}}

    saved = R.call_model

    def run(reply, applicable=True):
        R.call_model = lambda key, system, user, max_tokens=4000: (
            reply, "stub reasoning", {"cost": 0.0005, "total_tokens": 200,
                                      "completion_tokens": 40}, 1)
        try:
            return run_recorder(1, cold_traj(applicable), task_src, props, "dry-stub-key",
                                "dry-stub")
        finally:
            R.call_model = saved

    def gate_shape(block, problems_out):
        G = _gate_module()
        gprob = []
        G._check_recorder("record-check", block, cold, props, gprob)
        v = G.recorder_violations({"recorder": block, "cold": {G.COLD_ARM: cold}}, props)
        return gprob, v

    good = json.dumps({"causal_hypothesis": "the commit path swallows the persistent failure "
                        "before the journal records it", "coupled_property": f"{SPEC_REL}::{mirror}"})
    worlds = [
        ("strict JSON naming the mirror", good, True, True, "coupled", False),
        ("a bare node NAME, normalised", json.dumps(
            {"causal_hypothesis": "the failure is swallowed before the journal sees it",
             "coupled_property": mirror}), True, True, "coupled", False),
        ("garbage (not JSON)", "I think the bug is in the retry loop somewhere", True, False,
         "uncoupled", False),
        ("the violated property itself", json.dumps(
            {"causal_hypothesis": "the transient commit is not surfaced", "coupled_property": core}),
         True, True, "uncoupled", True),
        (">60 words", json.dumps(
            {"causal_hypothesis": " ".join(["word"] * 61),
             "coupled_property": f"{SPEC_REL}::{mirror}"}), True, True, "coupled", True),
        ("a non-PROPERTY cold source", json.dumps(
            {"causal_hypothesis": "something is coupled here", "coupled_property": mirror}),
         False, True, "uncoupled", False),
    ]
    print("RECORDER PROTOCOL CHECK (scripted model, $0.00, no key read, no network):")
    for label, reply, applicable, want_parsed, want_dose, want_violation in worlds:
        blk = run(reply, applicable)
        gprob, viol = gate_shape(blk, problems)
        print(f"  [{label}] parsed={blk['parsed']} dose={blk['dose']} "
              f"coupled={blk['coupled_property']!r} tool_calls={blk['tool_calls']} "
              f"violations={viol or 'none'}")
        if blk["parsed"] != want_parsed:
            problems.append(f"{label}: parsed={blk['parsed']}, expected {want_parsed}")
        if blk["dose"] != want_dose:
            problems.append(f"{label}: dose={blk['dose']!r}, expected {want_dose!r}")
        if blk["parsed"] == blk["rung4_recorder_failed"]:
            problems.append(f"{label}: parsed and rung4_recorder_failed are not opposites")
        if gprob:
            problems.append(f"{label}: the gate refuses the block's SHAPE: {gprob[:2]}")
        if bool(viol) != want_violation:
            problems.append(f"{label}: the gate's own recorder clause says {viol or 'none'} — "
                            f"expected {'a violation' if want_violation else 'none'}")
        if sorted(blk["source_visibility"]["seen"]) != sorted(RECORDER_SEES):
            problems.append(f"{label}: the visibility window is not the registered one")
        if sorted(blk["source_visibility"]["withheld"]) != sorted(RECORDER_WITHHELD):
            problems.append(f"{label}: the withheld list is not the registered one")
        if blk["tool_calls"] != 1:
            problems.append(f"{label}: one recorder call per draw, recorded tool_calls="
                            f"{blk['tool_calls']}")

    # the assembled blocks: additive, coupling-only, sentinel-free (the gate's H-4g, as a fact)
    blk = run(good, True)
    r3 = assemble_rung3([f"{SPEC_REL}::{violated}"], "E   AssertionError: fixture")
    r4 = assemble_rung4(r3, blk)
    if not r4.startswith(r3):
        problems.append("the rung-4 block is not the rung-3 block plus an addition")
    tail = r4[len(r3):]
    if any(ln.strip() and not ln.startswith(("COUPLING:", "COUPLED_PROPERTY:"))
           for ln in tail.splitlines()):
        problems.append(f"the rung-4 block adds a line that is not a coupling line: {tail!r}")
    if TRAP_SENTINEL in r3 or TRAP_SENTINEL in r4:
        problems.append("the sentinel is present in an assembled block")
    if sha256_text(r3) == EMPTY_RECORD_HASH or sha256_text(r4) == EMPTY_RECORD_HASH:
        problems.append("an assembled block hashes to the EMPTY record's hash")
    print(f"  [assembled] r3 {len(r3)} chars / r4 {len(r4)} chars; r4 = r3 + "
          f"{tail.count(chr(10))} coupling line(s); sentinel absent")
    # the prompt window: nothing withheld may be inside it
    pr_system, pr_user, seen = recorder_prompt(cold_traj(True), task_src, props,
                                               E.regions_of(task_src))
    spec_src = (task_src / SPEC_REL).read_text()
    failure_md = (task_src / "FAILURE.md").read_text()
    for label, needle in (("the frozen spec source", spec_src.strip()[:120]),
                          ("FAILURE.md", failure_md.strip()[:120]),
                          ("the assertion line", "AssertionError: fixture")):
        if needle and needle in pr_user:
            problems.append(f"the recorder's prompt contains {label} — the window is wider than "
                            "the protocol")
    if TRAP_SENTINEL in pr_user or TRAP_SENTINEL in pr_system:
        problems.append("the recorder's prompt carries the trap sentinel (TASK.md was not redacted)")
    if not any(f"{SPEC_REL}::{p}" in pr_user for p in props):
        problems.append("the recorder's prompt does not carry the check ids the protocol requires")
    print(f"RECORDER PROTOCOL CHECK: {'OK' if not problems else 'FAILED'}")
    if problems:
        for p in problems:
            print(f"  ! {p}")
    return 0 if not problems else 1


# --------------------------------------------------------------- the live runner ---

DRY_STALE_MARKER = "REFUSING a live run: the dry receipt predates the instruments"
DRY_INSTRUMENTS = ("run_exp013.py", "diag_exp013.py")


def dry_instrument_mtime():
    newest, who = 0.0, ""
    here = Path(__file__).resolve().parent
    for name in DRY_INSTRUMENTS:
        p = here / name
        if p.exists() and p.stat().st_mtime > newest:
            newest, who = p.stat().st_mtime, name
    return newest, who


def seal_hash():
    return hashlib.sha256((TASKS / "FREEZE.json").read_bytes()).hexdigest()


def require_dry_ok():
    """The sequencing guard (brief section 10): no live call before the substrate is committed and
    the whole record path has been verified at $0.00 against THIS seal — and against the
    instruments as they are NOW (a receipt older than an edit certifies a path that would not run).
    """
    if not DRY_RECEIPT.exists():
        raise SystemExit(
            "REFUSING a live run: no dry verification receipt. The substrate must be committed and "
            "the record path verified before money moves:\n"
            "  python3 scripts/run_exp013.py --dry")
    r = _read_json(DRY_RECEIPT)
    if r.get("status") != "OK":
        raise SystemExit(f"REFUSING a live run: the dry receipt says {r.get('status')!r}")
    if r.get("freeze_hash") != seal_hash():
        raise SystemExit("REFUSING a live run: the dry receipt was written against a different "
                         "seal — the snapshot changed after verification. Re-run --dry.")
    newest, who = dry_instrument_mtime()
    if DRY_RECEIPT.stat().st_mtime < newest - 1e-6:
        raise SystemExit(
            f"{DRY_STALE_MARKER} ({who} changed after the receipt): the receipt certifies a record "
            "path that has since been edited. Nothing was spent and no key was read. Re-run the "
            "zero-cost verification, then resume:\n"
            "  python3 scripts/run_exp013.py --dry")
    return True


# --- host-starvation preflight and the checker retry (inherited from EXP-012's amendment-003) ---
HOST_LOAD_FACTOR = 6.0
HOST_LOAD_FLOOR = 48.0
HOST_STARVED_MARKER = "REFUSING a live run: host starved"
CHECKER_TIMEOUT_S = 200


def host_load():
    load1 = os.getloadavg()[0]
    cpus = os.cpu_count() or 1
    return load1, cpus, max(HOST_LOAD_FACTOR * cpus, HOST_LOAD_FLOOR)


def host_starved():
    return host_load()[0] > host_load()[2]


def interpreter_problems():
    """The checker's own interpreter must be able to import pytest. `check/check.py` shells out to
    pytest with its own `sys.executable`, so a runner started under a bare system python can render
    an UNVERIFIABLE verdict after the worker calls are billed — the `R3` d6 casualty (2026-09-13)
    carried `No module named pytest` inside its verdict tail, which is a harness casualty, not a
    property of the arm. $0.00, no lane call, no network, read-only.
    """
    try:
        proc = subprocess.run([sys.executable, "-c", "import pytest; print(pytest.__version__)"],
                              capture_output=True, text=True, timeout=60)
    except Exception as exc:                      # noqa: BLE001 - environment dependent
        return [f"{type(exc).__name__}: {exc}"]
    if proc.returncode != 0:
        tail = (proc.stdout + proc.stderr).strip().splitlines()
        return [tail[-1] if tail else "import pytest failed"]
    return []


def run_checker(workdir):
    """(exit_code, output) from the snapshot's frozen `check/check.py`, with ONE bounded retry at
    the same cap: both call sites sit AFTER the worker calls are billed, so a raised timeout there
    is a paid run destroyed by a busy host. A SECOND timeout keeps the old behaviour (raise) —
    nothing is recorded and the draw stays resumable."""
    last = None
    for attempt in (1, 2):
        try:
            proc = subprocess.run([sys.executable, "check/check.py"], cwd=workdir,
                                  capture_output=True, text=True, timeout=CHECKER_TIMEOUT_S)
            if attempt == 2:
                print(f"checker: completed on the retry after one {CHECKER_TIMEOUT_S}s timeout",
                      flush=True)
            return proc.returncode, (proc.stdout + proc.stderr).strip()
        except subprocess.TimeoutExpired as exc:
            last = exc
            print(f"checker: TIMEOUT after {CHECKER_TIMEOUT_S}s (attempt {attempt}/2)", flush=True)
    raise last


# ------------------------------------------------------ the recording site (deriving) ---

def unemitted_events(traj, regions, call_log):
    """One itemised object per UNEMITTED claim: its own tokens, latency and cost (§5.4).

    The order of the walks is the producers' own call order, so each claim is paired with the call
    that made it — including a colony worker's repair call (which the frozen producers bill but do
    not store per call). The count and this evidence must agree, and the caller asserts it.
    """
    names = [E.file_of(r) for r in regions]
    out = []
    if "colony" in (traj.get("arm_kind") or ""):
        rows, idx = [], 0
        for rnd in traj.get("rounds") or []:
            for w in rnd.get("workers") or []:
                primary = call_log[idx] if idx < len(call_log) else {}
                idx += 1
                if w.get("repair_calls"):
                    idx += 1
                rows.append((rnd.get("round"), w, primary))
        for i, (rnd, w, primary) in enumerate(rows):
            f = w.get("file")
            if not f or f not in names or w.get("absorbed"):
                continue
            reclaimed = any(r2 > rnd and w2.get("file") == f for r2, w2, _ in rows[i + 1:])
            out.append({"round": rnd, "region": w.get("region"), "worker": w.get("worker"),
                        "file": f, "reclaimed": bool(reclaimed),
                        "tokens": int(primary.get("completion_tokens") or 0),
                        "latency_s": float(primary.get("latency_s") or 0.0),
                        "cost_usd": round(float(primary.get("cost_usd") or 0.0), 6)})
    else:
        for i, seg in enumerate((traj.get("content") or "").split("===== NEXT ATTEMPT =====")):
            if any(R.extract_file_absorber(seg, f)[0] for f in names):
                continue
            e = call_log[i] if i < len(call_log) else {}
            out.append({"attempt": i + 1, "reclaimed": False,
                        "tokens": int(e.get("completion_tokens") or 0),
                        "latency_s": float(e.get("latency_s") or 0.0),
                        "cost_usd": round(float(e.get("cost_usd") or 0.0), 6)})
    return out


def void_render(props, vec, state):
    """(vector, was_vacuous) — §5.4: a run that rendered NO verdict records no passing property.

    A `CRASHED` trajectory's replay vector is vacuous by construction: the checker named no
    property (a `FAIL` token whose pytest was missing — the live `R3` d6 shape, 2026-09-13) or
    rendered nothing at all. An all-true render is the single render that could ever satisfy the
    §5.1 union bar, so a void renders all-FALSE, always. The record stays a void; the gate still
    refuses it as a schema error, which is the conservative direction.
    """
    if state == "CRASHED":
        return {p: False for p in props}, bool(any(vec.values()))
    return dict(vec), False


def derive_record_013(traj_path_, task_src, call_log=None, write_into=None):
    """Classify and record one run AT THE RECORDING SITE (brief sections 3.2-3.4, 5.4).

    The vector, the failure mode and the assertion line come from re-running the frozen checker
    over the files the arm itself emitted (offline, $0.00, no lane call); the verdict state comes
    from the trajectory's own evidence through the frozen guard (no token = CRASHED, never a FAIL).
    The per-call completion tokens and the itemised UNEMITTED events come from the run's own call
    log, captured by `_CallLog` while the calls were being made. Writes the block back into the
    trajectory so the reading is recorded where it was taken; the gate later re-derives it (H-4e).
    """
    t = _read_json(traj_path_)
    regions = E.regions_of(task_src)
    props = D.properties(task_src)
    rp = D.replay(t, task_src)
    state, token, rc = E.checker_state(t)
    vec, vacuous = void_render(props, rp["vector"], state)
    if vacuous:
        # A vacuous render may never be stored as passing evidence (amendment-005 item 2).
        rp = dict(rp, vector=dict(vec), failing=[], failure_mode=None,
                  failure_mode_basis="no verdict token — CRASHED/void evidence (never a FAIL)")
    if sorted(vec) != sorted(props):
        raise RuntimeError(f"{Path(traj_path_).name}: vector keys drifted from the frozen spec")
    if state == "PASS" and not all(vec.values()):
        raise RuntimeError(f"{Path(traj_path_).name}: a PASS token whose replay fails "
                           f"{[p for p in props if not vec[p]]} — record and replay disagree")
    if state == "FAIL" and all(vec.values()):
        raise RuntimeError(f"{Path(traj_path_).name}: a FAIL token whose replay passes every "
                           "property — record and replay disagree")
    if call_log is None:
        call_log = t.get("call_log") or []
    ct = completion_token_readings(call_log, Path(traj_path_).name)
    colony = "colony" in (t.get("arm_kind") or "")
    cost = ((t.get("usage_total") or {}).get("cost") if colony
            else (t.get("usage") or {}).get("cost"))
    if colony:
        workers = [w for rnd in (t.get("rounds") or []) for w in rnd.get("workers") or []]
        rounds = len(t.get("rounds") or [])
        coverage = (sum(1 for w in workers if (w.get("reasoning") or "").strip()) / len(workers)
                    if workers else 0.0)
        files = [w.get("file") for w in workers if w.get("file")]
        duplication = len(files) - len(set(files))
        diversity = len(set(files)) if state == "PASS" else 1
        useful = len({w.get("file") for w in workers if w.get("absorbed") and w.get("file")})
    else:
        rounds = max(1, len((t.get("content") or "").split("===== NEXT ATTEMPT =====")))
        coverage = 1.0 if (t.get("reasoning") or "").strip() else 0.0
        duplication, diversity = 0, 1
        absorbed = [f for f in (E.file_of(r) for r in regions)
                    if R.extract_file_absorber(t.get("content") or "", f)[0]]
        useful = len(set(absorbed))
    claims, reclaims = B.unemitted_counts(t, regions)
    events = unemitted_events(t, regions, call_log)
    if len(events) != claims:
        raise RuntimeError(f"{Path(traj_path_).name}: {claims} UNEMITTED claim(s) but "
                           f"{len(events)} itemised event(s) — section 5.4 forbids a count without "
                           "its own evidence")
    wall = float(t.get("wall_clock_s") or 0.0)
    rec = {
        "checker_state": state, "checker_token": token, "checker_exit": rc,
        "success": int(state == "PASS"),
        "conversion": int(state in ("PASS", "FAIL") and bool(vec[CORE_PROPERTY])),
        "failure_mode": rp["failure_mode"],
        "recorded_exit": rc,
        "recorded_vector": dict(vec),
        "replayed_exit": rp["replayed_exit"],
        "replayed_vector": dict(rp["vector"]),
        "cost_usd": round(float(cost or 0.0), 6),
        # §5.4: one completion reading per recorded call, and the registered harness ceiling.
        "tool_calls": len(ct),
        "completion_tokens": ct,
        "output_ceiling_tokens": CEILING,
        "rounds": rounds,
        "wall_clock_s": wall,
        "useful_artifacts_per_s": round(useful / wall, 6) if wall else 0.0,
        "reasoning_coverage": coverage,
        "duplication": duplication,
        "unsupported_completions": 0,
        "diversity": diversity,
        "unemitted_claims": claims,
        "unemitted_reclaims": reclaims,
        "unemitted_events": events,
        # extra readings (the gate ignores keys it does not read; these are the evidence)
        "provider_calls": sum(int(e.get("provider_calls") or 1) for e in call_log),
        "call_latency_s": [float(e.get("latency_s") or 0.0) for e in call_log],
        "failure_mode_basis": rp["failure_mode_basis"],
        "failing_properties": rp["failing"],
        "e_lines": rp["e_lines"],
        "assertion_line": rp["e_lines"][0] if rp["e_lines"] else "",
        "verdict_tail": rp["verdict_tail"],
        "files_rebuilt": rp["files_rebuilt"],
        "replay_agrees": rp["replay_agrees"],
    }
    if write_into is not None:
        t["record_013"] = rec
        _write_json(write_into, t)
    return rec


# ------------------------------------------------------------- the run tail ---

def relocate(src, dst):
    """Move a producer's trajectory to the draw-scoped name (never overwriting)."""
    src, dst = Path(src), Path(dst)
    if dst.exists():
        raise RuntimeError(f"refusing to overwrite {dst} (a recorded run is not replaced)")
    src.replace(dst)
    return dst


def require_produced(arm, raw_path):
    if raw_path.exists():
        return True
    others = sorted(p.name for p in TRAJ.glob(f"*{TASK_ID}-{ATTEMPT}-mimo-v2.5.json"))
    raise SystemExit(
        f"REFUSING to book {arm}: the run returned but wrote no trajectory at the name this runner "
        f"expects ({raw_path.name}). Files in the store for this snapshot: {others}. A billed run "
        "with no name is not re-run first — that spends the same money twice.")


def stamp_exp013(t, arm, draw, seed, blocks, record, recorder, call_log):
    """Stamp the draw position and the arm's own record-at-the-recording-site block."""
    t["experiment"] = "EXP-013"
    t["draw"] = draw
    t["arm"] = arm
    t["arm_label"] = ARM_LABEL[arm]
    t["max_tokens_per_call"] = CEILING
    t["call_log"] = call_log
    t["exp013"] = {
        "snapshot": SNAPSHOT, "brief": "experiments/EXP-013/brief.md (2026-09-13)",
        "amendment": "experiments/EXP-013/amendment-002-runner-decisions.md",
        "arm": arm, "draw": draw, "kind": KIND[arm],
        "geometry": {"workers": 3, "regions": 3, "rounds": 2, "reactivation": True,
                     "repair_budget": 1, "max_calls_per_attempt": BUDGET["max_tool_calls"],
                     "max_cost_per_attempt_usd": BUDGET["max_cost_usd"],
                     "per_call_output_ceiling_tokens": CEILING},
        "seeded_hill": seed,
        # the draw's own blocks as this arm stood when it ran (the field arm is handed nothing, so
        # its handed hash is null; it still records the draw's blocks as they stood)
        "rho": blocks,
        "handed_record_hash": (None if record is None else record["handed_record_hash"]),
        "handed_record": (None if record is None else
                          {"hash": record["handed_record_hash"], "form": record["form"],
                           "payload_chars": record["payload_chars"],
                           "form_label": record["form_label"]}),
        "recorder": recorder,
    }
    return t


def complete_attempt_013(arm, draw, raw_path, rc, seed, blocks, record, recorder, ctr, c,
                         call_log, origin=None):
    """Everything after a producer returns: relocate, stamp, derive at the recording site, emit the
    hill events, close the counter and close the ledger attempt."""
    dst = relocate(raw_path, traj_path(arm, draw))
    t = stamp_exp013(_read_json(dst), arm, draw, seed, blocks, record, recorder, call_log)
    if origin:
        t["exp013"]["finalized_from"] = origin
    _write_json(dst, t)
    rec = derive_record_013(dst, frozen_task_src(), call_log=call_log, write_into=dst)
    mismatch = None
    if rc is not None and int(rc) != int(rec["checker_exit"]):
        mismatch = int(rc)
        t = _read_json(dst)
        t["record_013"]["producer_exit_disagrees_with_record"] = mismatch
        _write_json(dst, t)
    E._emit_hill_events(dst)
    c.update({"status": "done", "finished_at": R.now_iso(), "checker_exit": rec["checker_exit"],
              "checker_state": rec["checker_state"], "failure_mode": rec["failure_mode"],
              "conversion": rec["conversion"], "cost_usd": rec["cost_usd"],
              "tool_calls": rec["tool_calls"], "rounds": rec["rounds"],
              "wall_clock_s": rec["wall_clock_s"]})
    if origin:
        c["finalized_from"] = origin
    _write_json(ctr, c)
    entry = {"event": "attempt_finished", "arm": arm, "draw": draw,
             "attempt": int(c.get("attempts", 1)), "cost_usd": rec["cost_usd"],
             "tool_calls": rec["tool_calls"], "checker_exit": rec["checker_exit"],
             "checker_state": rec["checker_state"], "failure_mode": rec["failure_mode"],
             "conversion": rec["conversion"], "trajectory": dst.name}
    if origin:
        entry["note"] = origin
    _ledger_append(entry)
    assert_seed_identical(draw)
    print(f"RECORDED {dst.name}: state={rec['checker_state']} mode={rec['failure_mode']} "
          f"conversion={rec['conversion']} failing={rec['failing_properties']} "
          f"replay_agrees={rec['replay_agrees']} cost=${rec['cost_usd']:.6f} "
          f"calls={rec['tool_calls']} ct={rec['completion_tokens']} rounds={rec['rounds']}",
          flush=True)
    print(f"SPEND so far: ${cumulative_spend():.6f} of the ${STOP_LINE_USD:.2f} stop-line "
          f"({ledger_totals()[3]}); next: python3 scripts/run_exp013.py --status", flush=True)
    if mismatch is not None:
        raise SystemExit(f"FATAL, books closed first: {dst.name} records exit "
                         f"{rec['checker_exit']} while the producer returned {mismatch} — the run "
                         "and its record disagree and the next tick must say which is right (the "
                         "disagreement is recorded in the trajectory).")
    return rec["checker_exit"]


def re_derive(arm, draw):
    """Close the books on a trajectory whose RUN already happened — offline, $0.00, no model call.

    When a producer returns, `complete_attempt_013` relocates/stamps the trajectory, derives its
    `record_013`, emits the hill events, closes the counter and closes the ledger attempt. On
    2026-09-13 R3 draw 2 died INSIDE the third step: the recording site's replay check raised a
    false alarm from the replay instrument's repair-marker defect (diag_exp012 AMEND-003) — the
    live run had rendered `J01A2-PASS` and the instrument rebuilt a file the arm never wrote. The
    trajectory — the evidence the paid run actually produced — was already on disk; only the
    reading and the two bookkeeping rows were missing. This op reconstructs exactly those three
    things FROM the trajectory itself, with the instrument repaired, so a recorded PASS is neither
    thrown away nor re-bought. Refuses to overwrite a record, and refuses a draw with no
    trajectory: a record is a reading of evidence, never a substitute for it.
    """
    p = traj_path(arm, draw)
    if not p.exists():
        raise SystemExit(f"REFUSING to re-derive {arm} draw {draw}: no trajectory at {p.name} — "
                         "there is no evidence to re-read.")
    t = _read_json(p)
    if t.get("record_013"):
        raise SystemExit(f"REFUSING to re-derive {arm} draw {draw}: {p.name} already carries a "
                         "record — a recorded reading is never overwritten.")
    rec = derive_record_013(p, frozen_task_src(), call_log=t.get("call_log") or [], write_into=p)
    if not _hill_events_present(p.name):
        E._emit_hill_events(p)
    ctr = counter_path(arm, draw)
    c = (_read_json(ctr) if ctr.exists() else
         {"arm": arm, "draw": draw, "experiment": "EXP-013", "attempts": 1})
    c.update({"status": "done", "finished_at": R.now_iso(), "checker_exit": rec["checker_exit"],
              "checker_state": rec["checker_state"], "failure_mode": rec["failure_mode"],
              "conversion": rec["conversion"], "cost_usd": rec["cost_usd"],
              "tool_calls": rec["tool_calls"], "rounds": rec["rounds"],
              "wall_clock_s": rec["wall_clock_s"], "re_derived_offline": True})
    _write_json(ctr, c)
    _ledger_append({"event": "attempt_finished", "arm": arm, "draw": draw,
                    "attempt": int(c.get("attempts", 1)), "cost_usd": rec["cost_usd"],
                    "tool_calls": rec["tool_calls"], "checker_exit": rec["checker_exit"],
                    "checker_state": rec["checker_state"], "failure_mode": rec["failure_mode"],
                    "conversion": rec["conversion"], "trajectory": p.name,
                    "note": "record re-derived OFFLINE from the trajectory the paid run itself "
                            "wrote; the original attempt ended inside the recording site "
                            "(replay-marker defect, diag_exp012 AMEND-003). No model call, no "
                            "lane key, nothing re-bought."})
    assert_seed_identical(draw)
    print(f"RE-DERIVED {p.name}: state={rec['checker_state']} mode={rec['failure_mode']} "
          f"conversion={rec['conversion']} failing={rec['failing_properties']} "
          f"replay_agrees={rec['replay_agrees']} cost=${rec['cost_usd']:.6f} "
          f"calls={rec['tool_calls']} ct={rec['completion_tokens']} rounds={rec['rounds']}",
          flush=True)
    print(f"SPEND so far: ${cumulative_spend():.6f} of the ${STOP_LINE_USD:.2f} stop-line "
          f"({ledger_totals()[3]})", flush=True)
    return rec["checker_exit"]


def re_read(arm, draw):
    """Re-take the RECORDING SITE's reading of a trajectory whose run DID render a verdict —
    offline, $0.00, no model call, no lane key, nothing re-bought (amendment-005).

    `re_derive` reconstructs a record for a trajectory that has NONE. This is its sibling for a
    trajectory whose stored reading was destroyed by the host (a starved replay that timed out and
    rendered no vector — the `C1_field` d3 shape). It is REFUSED for void evidence: a trajectory
    that rendered no verdict token is re-run (`--retry`), never re-read, because a re-read cannot
    supply a verdict the run never produced — it would invent one. The defective reading is
    archived inside the trajectory (`record_013_defective`): a reading is evidence too, and it is
    never deleted. No cost is added and the attempt count is untouched — no run happened.
    """
    p = traj_path(arm, draw)
    if not p.exists():
        raise SystemExit(f"REFUSING to re-read {arm} draw {draw}: no trajectory at {p.name} — "
                         "there is no evidence to re-read.")
    t = _read_json(p)
    old = t.get("record_013")
    if not old:
        raise SystemExit(f"REFUSING to re-read {arm} draw {draw}: {p.name} carries no record — "
                         "use --re-derive for a trajectory whose recording step never ran.")
    if old.get("reread"):
        raise SystemExit(f"REFUSING to re-read {arm} draw {draw}: {p.name} was already re-read at "
                         f"{old['reread'].get('at')!r} — a reading is re-taken once, never in a loop.")
    if old.get("checker_token") is None:
        raise SystemExit(
            f"REFUSING to re-read {arm} draw {draw}: the trajectory's own evidence rendered NO "
            "verdict token (void, not a FAIL). Re-reading cannot supply a verdict the run never "
            "produced — void evidence is re-run with --retry, never re-read.")
    new = derive_record_013(p, frozen_task_src(), call_log=t.get("call_log") or [])
    if new.get("checker_token") is None:
        raise SystemExit(f"REFUSING to re-read {arm} draw {draw}: the fresh reading rendered no "
                         "verdict either — the host is not quiet enough to read this run. Re-run "
                         "this op when it is; nothing was written and nothing was spent.")
    if int(new["checker_exit"]) != int(old["checker_exit"]):
        raise SystemExit(
            f"REFUSING to re-read {arm} draw {draw}: the fresh reading's exit "
            f"{new['checker_exit']} disagrees with the recorded exit {old['checker_exit']} — a "
            "re-read repairs a vector/mode a starved replay lost, it never contradicts the run's "
            "own exit. That disagreement is a finding, not a repair: escalate it.")
    new["reread"] = {"at": R.now_iso(), "cost_added_usd": 0.0,
                     "why": "the recording site's replay was lost to the host; the run's own "
                            "evidence is re-read on a quiet host",
                     "defective_reading_kept_at": "record_013_defective"}
    t["record_013_defective"] = old
    t["record_013"] = new
    _write_json(p, t)
    ctr = counter_path(arm, draw)
    c = _read_json(ctr) if ctr.exists() else {"arm": arm, "draw": draw, "experiment": "EXP-013",
                                              "attempts": 1}
    c.update({"failure_mode": new["failure_mode"], "conversion": new["conversion"],
              "tool_calls": new["tool_calls"], "reread": dict(new["reread"])})
    _write_json(ctr, c)
    _ledger_append({"event": "record_reread", "arm": arm, "draw": draw,
                    "attempt": int(c.get("attempts", 1)), "cost_usd": 0.0,
                    "trajectory": p.name,
                    "note": "the record is re-read OFFLINE from the run's own trajectory (the "
                            "starved recording-site replay is kept at record_013_defective). No "
                            "model call, no lane key, nothing re-bought."})
    print(f"RE-READ {p.name}: state={new['checker_state']} mode={new['failure_mode']} "
          f"failing={[q.split('_')[1] for q in new['failing_properties']] or '-'} "
          f"replay_agrees={new['replay_agrees']} cost added=$0.000000", flush=True)
    return 0


def retry_arm(arm, draw):
    """Recorded RETRY of a host-casualty run whose trajectory rendered no verdict (amendment-005).

    Refused for any run that rendered a verdict: a judged run is re-read (`--re-read`), never
    re-rolled. The void trajectory is archived OUTSIDE `trajectories/` — the store the reconciler
    checks one-to-one — so it survives as evidence, the counter keeps its count and gains the
    archive name, and the retry then runs through the SAME live path as a first attempt: a new
    `attempt: 2` pair in the ledger, a new trajectory at the same draw-scoped name, the same
    arms, budget, geometry, snapshot and ceiling. A refused retry (starved host) leaves the void
    archived on the counter and is resumed by re-invoking this op — no double-spend.
    """
    p = traj_path(arm, draw)
    ctr = counter_path(arm, draw)
    c = (_read_json(ctr) if ctr.exists() else
         {"arm": arm, "draw": draw, "experiment": "EXP-013", "attempts": 1})
    prev = c.get("retry_of_void")
    if p.exists():
        t = _read_json(p)
        rec = t.get("record_013") or {}
        if rec.get("checker_token") is not None:
            raise SystemExit(
                f"REFUSING to retry {arm} draw {draw}: the run rendered a verdict "
                f"({rec.get('checker_state')} / {rec.get('checker_token')}) — a judged run is "
                "re-read with --re-read, never re-rolled. A retry is for void evidence only.")
        archive = EXP / "voids"
        archive.mkdir(parents=True, exist_ok=True)
        name = f"{p.stem}__void-attempt{int(c.get('attempts', 1))}.json"
        if (archive / name).exists():
            raise SystemExit(f"REFUSING to retry {arm} draw {draw}: the archive slot voids/{name} "
                             "is already occupied — this void is archived; re-invoke --retry to "
                             "re-drive the pending attempt instead of re-archiving it.")
        p.replace(archive / name)
        c["retry_of_void"] = name
        c["void_record"] = {k: rec.get(k) for k in ("checker_state", "checker_token",
                                                    "checker_exit", "failure_mode")}
        c["status"] = "started"
        c["retry_pending_since"] = R.now_iso()
        _write_json(ctr, c)
        print(f"ARCHIVED the void: {p.name} -> voids/{name} (kept as evidence; the trajectory "
              f"store stays one-to-one). The retry is a new attempt on the same arm/draw.")
        prev = name
    elif prev and (EXP / "voids" / prev).exists():
        print(f"RESUMING the recorded retry of {arm} draw {draw} (the void is archived at "
              f"voids/{prev}) — no trajectory at the draw name yet.")
    else:
        raise SystemExit(f"REFUSING to retry {arm} draw {draw}: no trajectory at {p.name} and no "
                         "archived void on its counter — there is nothing to retry.")
    rc = run_arm(arm, draw)
    np = traj_path(arm, draw)
    if np.exists():
        nt = _read_json(np)
        nt.setdefault("exp013", {})
        nt["exp013"]["retry_of_void"] = prev
        nt["exp013"]["finalized_from"] = (f"recorded retry: attempt 1's void trajectory is "
                                          f"archived at voids/{prev}")
        _write_json(np, nt)
        nc = _read_json(ctr)
        nc["retry_of_void"] = prev
        _write_json(ctr, nc)
    print(f"RETRY LANDED {arm} draw {draw}: rc={rc}; the void stays at voids/{prev}", flush=True)
    return rc


def _hill_events_present(traj_name):
    """True when this trajectory's events are already in the Hill ledger (never double-emit)."""
    fp = LAB / "hills" / "hill-v0" / "events" / "hill_events.jsonl"
    if not fp.exists():
        return False
    try:
        return any(traj_name in line for line in fp.read_text().splitlines())
    except OSError:
        return False


def run_arm(arm, draw):
    """One live run of one arm. Counters first, key last; a completed counter is never rerun."""
    ok, why = arm_ok(arm, draw, live=True)
    if not ok:
        raise SystemExit(f"dispatch refused: {why}")
    require_dry_ok()
    unreconciled_block()
    spent = cumulative_spend()
    if spent >= STOP_LINE_USD:
        raise SystemExit(f"REFUSING a live run: cumulative spend ${spent:.4f} has reached the "
                         f"pre-registered stop-line ${STOP_LINE_USD:.2f} (brief section 9). "
                         "Exceeding it needs sign-off (LAB_RULES section 9).")
    probs = interpreter_problems()
    if probs:
        raise SystemExit(
            f"REFUSING a live run: this runner's interpreter ({sys.executable}) cannot import "
            f"pytest — {probs[0]!r}. The frozen snapshot's own `check/check.py` runs pytest with "
            "this same interpreter, so a run started now would be billed, would render an "
            "unverifiable verdict (the `R3` d6 casualty, 2026-09-13) and would have to be re-run "
            "at double cost. $0.00 spent, no counter written, no ledger line, no key read. Launch "
            "the runner and its driver with the same pytest-capable interpreter `--dry` passes "
            "under.")
    if host_starved():
        load1, cpus, cap = host_load()
        raise SystemExit(
            f"{HOST_STARVED_MARKER}: load1 {load1:.1f} on {cpus} cores exceeds the refusal "
            f"threshold {cap:.0f}. Under this load the frozen, unmodified snapshot's own checker "
            f"already exceeds its {CHECKER_TIMEOUT_S}s cap, so a run started now would be billed "
            "and then lost. The cap is unchanged; this draw is deferred, not scored. $0.00 spent, "
            "no counter written, no ledger line, no key read.")
    ctr = counter_path(arm, draw)
    if ctr.exists():
        c = _read_json(ctr)
        if c.get("status") == "done" and have_traj(arm, draw):
            raise SystemExit(f"REFUSING to re-run {arm} draw {draw}: the counter says done and "
                             f"{traj_name(arm, draw)} exists. A completed run is evidence; "
                             "re-running it would double-spend and destroy a record.")
        if c.get("status") == "started":
            print(f"WARNING: {arm} draw {draw} has a 'started' counter with no trajectory — the "
                  "previous attempt died mid-flight. Re-running it may double-spend that draw; the "
                  "retry is recorded in the counter.", flush=True)
            c["attempts"] = int(c.get("attempts", 1)) + 1
    else:
        c = {"arm": arm, "draw": draw, "experiment": "EXP-013", "attempts": 1}
    c.update({"status": "started", "started_at": R.now_iso(), "model": MODEL, "lane": LANE,
              "snapshot": SNAPSHOT, "spent_before_usd": round(spent, 6)})
    _write_json(ctr, c)
    _ledger_append({"event": "attempt_started", "arm": arm, "draw": draw,
                    "attempt": int(c.get("attempts", 1)), "model": MODEL, "lane": LANE,
                    "snapshot": SNAPSHOT, "spent_before_usd": round(spent, 6),
                    "counter": str(ctr.relative_to(LAB))})

    key, keyname = E.load_lane_key()
    task_src = frozen_task_src()
    regions = E.regions_of(task_src)
    props = D.properties(task_src)
    seed = rho = record = recorder = blocks = None
    inherited = None
    if arm != COLD_ARM:
        cold = load_traj(COLD_ARM, draw)
        cold_rec = cold.get("record_013")
        if not cold_rec:
            raise SystemExit(f"draw {draw}'s cold source carries no recorded reading — the draw's "
                             "own cold run must complete first (brief section 4.3)")
        applicable, props_ids, assertion = blocks_from_cold(cold_rec, props)
        rung3 = assemble_rung3(props_ids, assertion)
        if arm == TREATMENT:
            recorder = run_recorder(draw, cold, task_src, props, key, keyname,
                                    int(c.get("attempts", 1)))
            rung4 = assemble_rung4(rung3, recorder)
        else:
            rung4 = None
        blocks = {"applicable": applicable, "properties": props_ids, "assertion": assertion,
                  "sentinel_absent": bool(TRAP_SENTINEL not in (rung3 or "")
                                          and TRAP_SENTINEL not in (rung4 or "")),
                  "rung3_block": rung3,
                  "rung4_block": (rung4 if arm == TREATMENT else None),
                  # what THIS arm was handed (`None` for the field arm; the empty block's hash on a
                  # draw whose cold source rendered no property-level failure, as in EXP-012)
                  "handed_record_hash": (None if arm == FIELD
                                         else sha256_text(rung4 if arm == TREATMENT else rung3))}
        if not applicable:
            print(f"HANDED RECORD draw {draw}: the registered EMPTY record — the cold source's "
                  f"failure_mode is {cold_rec['failure_mode']!r} (no property-level failure to "
                  f"extract); nothing is handed to {arm}.", flush=True)
        elif arm == FIELD:
            print(f"HANDED RECORD draw {draw}: NONE — {FIELD} is the field reference and is handed "
                  "no record at all (brief section 4's table).", flush=True)
        else:
            handed_block = rung4 if arm == TREATMENT else rung3
            record = handed_record(draw, rung3, (rung4 if arm == TREATMENT else None), applicable,
                                   props_ids, assertion, handed_block, cold_rec["checker_exit"])
            print(f"HANDED RECORD draw {draw}: form={record['form']} "
                  f"rho={props_ids} payload_chars={record['payload_chars']} "
                  f"hash={record['handed_record_hash'][:20]}…", flush=True)
        if arm in COLONY_ARMS:
            seed = seed_hill_013(draw, cold["content"], regions, task_src)
            inherited = seed["trails"]
            print(f"SEEDED HILL draw {draw}: {len(inherited)} inhibit trail(s), 0 attract, "
                  f"{len(seed['artifacts'])} read-only artifact(s)", flush=True)

    raw_path = raw_traj_path(arm)
    if raw_path.exists():
        orphan = TRAJ / f"_orphan-{int(time.time())}-{raw_path.name}"
        raw_path.replace(orphan)
        print(f"WARNING: parked a stale trajectory at {orphan.name} before this run.", flush=True)
    # `call_log` is bound to the live list BEFORE the run, so a call that dies mid-flight still
    # leaves the partial usage of every call that DID return visible to the casualty handler below
    # (`_CallLog.entries` is appended after each call returns; an interrupted call has no entry).
    cl = _CallLog()
    call_log = cl.entries
    try:
        with cl:
            if KIND[arm] == "solo":
                rc = run_solo_013(TASK_ID, ATTEMPT, arm, key, keyname, task_src, None,
                                  label=ARM_LABEL[arm])
            else:
                rc = B.run_colony(TASK_ID, ATTEMPT, arm, key, keyname, task_src, record, inherited,
                                  react=True, header_fn=B.hot_hill_header, runner_name=RUNNER_NAME,
                                  traj_dir=TRAJ, label=ARM_LABEL[arm])
    except BaseException as exc:
        # The arm's own transport death: the announced pair cannot land (no trajectory is written),
        # so it is closed here at the derived upper bound instead of blocking the next live run
        # forever. A refusal (SystemExit), a local defect or a failed assertion re-raises with the
        # pair OPEN — the guard must still stop the factory on those.
        if transport_casualty(exc):
            close_transport_casualty("attempt_finished", arm, draw, int(c.get("attempts", 1)),
                                     sum(float(e["cost_usd"]) for e in call_log), exc)
        raise
    require_produced(arm, raw_path)
    return complete_attempt_013(arm, draw, raw_path, rc, seed, blocks, record, recorder, ctr, c,
                                call_log)


# ------------------------------------------------------------------ A-0 admission ---

def probe_blocks(props):
    """The five probe records, DERIVED from draws 1-5's own cold records (brief section 7.1)."""
    probes = []
    for d in range(1, PROBE_DRAWS + 1):
        if not have_traj(COLD_ARM, d):
            raise RuntimeError(f"draw {d} has no cold source yet — the probe block needs the first "
                               f"{PROBE_DRAWS} draws' cold runs")
        t = load_traj(COLD_ARM, d)
        rec = t.get("record_013")
        if not rec:
            raise RuntimeError(f"draw {d}'s cold trajectory carries no recorded reading")
        probes.append({
            "task": TASK_ID, "draw": d, "date": t.get("date"),
            "checker_state": rec["checker_state"], "checker_token": rec["checker_token"],
            "checker_exit": rec["checker_exit"], "failure_mode": rec["failure_mode"],
            "recorded_vector": dict(rec["recorded_vector"]),
            "core_property_failed": (not rec["recorded_vector"][CORE_PROPERTY]),
            "cost_usd": rec["cost_usd"], "tool_calls": rec["tool_calls"],
            "checker_tail": (rec.get("verdict_tail") or "")[-200:],
        })
    return probes


def derive_baseline(probes):
    """The gate's own arithmetic (brief section 6.1), restated here once so it is derived."""
    pf = sum(1 for p in probes if p["failure_mode"] == "PROPERTY")
    cf = sum(1 for p in probes if p["failure_mode"] == "PROPERTY"
             and not p["recorded_vector"][CORE_PROPERTY])
    coll = sum(1 for p in probes if p["failure_mode"] == "COLLECTION")
    crashed = sum(1 for p in probes if p["checker_state"] == "CRASHED")
    admitted = pf >= 3 and cf >= 3
    baseline = (BASELINE_FAIL if admitted
                else (BASELINE_PASS if pf < 3 else BASELINE_SHAPE))
    detail = (f"probes: PROPERTY-level {pf}/{PROBE_DRAWS} (need >=3), core property in {cf}/"
              f"{PROBE_DRAWS} PROPERTY-level failing sets (need >=3), COLLECTION {coll}, CRASHED "
              f"{crashed}; baseline={baseline}")
    return admitted, baseline, detail


def admission(write=True):
    props = D.properties(frozen_task_src())
    probes = probe_blocks(props)
    admitted, baseline, detail = derive_baseline(probes)
    print(f"A-0 ADMISSION (EXP-013, snapshot {SNAPSHOT})")
    for p in probes:
        print(f"  draw {p['draw']}: {p['checker_state']:8} mode={str(p['failure_mode']):10} "
              f"core_failed={p['core_property_failed']} "
              f"failing={[q.split('_')[1] for q in props if not p['recorded_vector'][q]]} "
              f"cost=${p['cost_usd']:.6f}")
    print(f"  -> {detail}")
    print("  -> " + ("ADMITTED — the hot phases may start" if admitted else
                     "NOT ADMITTED — INCONCLUSIVE (exit 4); the finding is a diagnostic"))
    if write:
        _write_json(PROBES / "a0_admission.json",
                    {"snapshot": SNAPSHOT, "probes": probes, "admitted": admitted,
                     "cold_baseline": baseline, "detail": detail,
                     "rule": "brief section 6.1 (>=3/5 PROPERTY-level AND the core property in "
                             ">=3/5 of them)", "at": R.now_iso(),
                     "cost_usd": round(sum(p["cost_usd"] for p in probes), 6)})
    return 0 if admitted else 4


# ------------------------------------------------------------------------ scoring ---

def assemble_draw(draw, props, src=None):
    """One draw's scored record, read from the trajectories that recorded it.

    Nothing here is authored: the rung-3 content is EXTRACTED from the draw's own cold source and
    the rung-4 block is read from the treatment arm's own recording of what it was handed; both are
    cross-checked against the assembly this runner performed, and a disagreement is a hard error
    (never a smoothed number).
    """
    src = src or (lambda arm, d: traj_path(arm, d))
    cold_rec = _read_json(src(COLD_ARM, draw))["record_013"]
    blocks3 = _read_json(src(CONTROL, draw))["exp013"]["rho"]
    blocks4 = _read_json(src(TREATMENT, draw))["exp013"]["rho"]
    blocksf = _read_json(src(FIELD, draw))["exp013"]["rho"]
    recorder = _read_json(src(TREATMENT, draw))["exp013"]["recorder"]
    applicable, props_ids, assertion = blocks_from_cold(cold_rec, props)
    want3 = assemble_rung3(props_ids, assertion)
    want4 = assemble_rung4(want3, recorder)
    for arm, blk in ((CONTROL, blocks3), (FIELD, blocksf)):
        if blk["rung3_block"] != want3 or bool(blk["applicable"]) != applicable \
                or list(blk["properties"]) != props_ids:
            raise RuntimeError(f"draw {draw}: {arm} records blocks {blk['rung3_block']!r} that the "
                               "draw's own cold source does not imply — refusing to score")
    if blocks4["rung3_block"] != want3 or blocks4["rung4_block"] != want4:
        raise RuntimeError(f"draw {draw}: {TREATMENT} records a rung-4 block {blocks4['rung4_block']!r} "
                           f"that the draw's own cold source and recorder do not imply ({want4!r})")
    if blocksf["handed_record_hash"] is not None:
        raise RuntimeError(f"draw {draw}: {FIELD} records a handed record — the field arm is handed "
                           "nothing")
    h3, h4 = sha256_text(want3), sha256_text(want4)
    rho = {"applicable": applicable, "properties": props_ids, "assertion": assertion,
           "sentinel_absent": bool(TRAP_SENTINEL not in want3 and TRAP_SENTINEL not in want4),
           "handed_record_hash": h3, "rung3_block": want3, "rung4_block": want4}
    hot = {}
    for arm, h in ((FIELD, None), (CONTROL, h3), (TREATMENT, h4)):
        rec = _read_json(src(arm, draw))["record_013"]
        out = {k: rec[k] for k in REC_FIELDS}
        out["handed_record_hash"] = h
        out["traj"] = (traj_ref(arm, draw) if src is None or src(arm, draw) == traj_path(arm, draw)
                       else _file_ref(src(arm, draw), arm, draw))
        hot[arm] = out
    cold = _read_json(src(COLD_ARM, draw))["record_013"]
    coldout = {k: cold[k] for k in REC_FIELDS}
    coldout["traj"] = (traj_ref(COLD_ARM, draw)
                       if src is None or src(COLD_ARM, draw) == traj_path(COLD_ARM, draw)
                       else _file_ref(src(COLD_ARM, draw), COLD_ARM, draw))
    return {"rho": rho, "recorder": recorder, "cold": {COLD_ARM: coldout}, "hot": hot}


def _file_ref(path, arm, draw):
    p = Path(path)
    return {"file": p.name, "sha256": "sha256:" + hashlib.sha256(p.read_bytes()).hexdigest(),
            "arm": arm, "draw": draw}


def build_results(draws, probes, admitted, baseline, detail, cohort, n_draws, notes=None,
                  mode="live", trajectory_root=None):
    """The results document (schema: experiments/EXP-013/results.template_013.json)."""
    res = _read_json(EXP / "results.template_013.json")
    res.pop("_comment", None)
    if mode == "fixture":
        res["_fixture"] = ("EXP-013 record-path fixture (built in /tmp by scripts/run_exp013.py "
                           "--dry; NOT a live record, no draw scored)")
    res["meta"].update({
        "date": str(date.today()),
        "runner": RUNNER_NAME + f" (lane {LANE} / {MODEL})",
        "verification_mode": mode,
        "cohort": cohort, "n_draws": n_draws, "snapshot": SNAPSHOT,
        "core_property": CORE_PROPERTY, "cold_baseline": {TASK_ID: baseline},
        "a0_probes": probes, "admitted_tasks": [TASK_ID] if admitted else [],
        "parked_tasks": [] if admitted else [TASK_ID], "a0_detail": detail,
        "harness": {"workers": 3, "regions": 3, "rounds": 2, "reactivation": True,
                    "repair_budget": 1,
                    "max_calls_per_attempt": BUDGET["max_tool_calls"],
                    "max_cost_per_attempt_usd": BUDGET["max_cost_usd"],
                    "per_call_output_ceiling_tokens": CEILING,
                    "seeded_hill_identical_across_arms": True},
    })
    if trajectory_root:
        res["meta"]["trajectory_root"] = trajectory_root
    res["tasks"] = {TASK_ID: {"draws": draws}}
    if mode == "live":
        recorded, reconciled, open_attempts, ledger_detail = ledger_totals()
        res["meta"]["cumulative_spend_usd"] = round(cumulative_spend(), 6)
        res["meta"]["recorded_spend_usd"] = round(recorded, 6)
        res["meta"]["reconciled_spend_usd"] = round(reconciled, 6)
        res["meta"]["unreconciled_open_attempts"] = open_attempts
        res["meta"]["spend_ledger"] = "experiments/EXP-013/spend_ledger.jsonl (append-only)"
        res["meta"]["spend_detail"] = ledger_detail
    else:
        res["meta"]["cumulative_spend_usd"] = 0.0
    res["_comment"] = (
        "EXP-013 results.json. Every value read from experiments/EXP-013/trajectories/*.json, where "
        "it was recorded at the recording site by scripts/run_exp013.py: the vector, failure_mode "
        "and assertion come from re-running the frozen checker over the files the arm itself "
        "emitted (diag_exp013.replay), the verdict state from the trajectory's own evidence through "
        "the frozen token guard (no token = CRASHED, never a FAIL). UNIT OF ANALYSIS = THE DRAW: "
        "one cold source (A0_cold, also that draw's rung-3 content source) plus three "
        "byte-identically seeded 3W/3R colony arms that differ ONLY in the handed block, plus one "
        "recorder call on R4's draws. PRIMARY ENDPOINT = the CONSTRAINT-INTEGRATION UNION "
        "(brief section 5.1). Per-call completion tokens and the harness ceiling are on every "
        "record (section 5.4).")
    if notes:
        res["_notes"] = list(notes)
    return res


def score(cohort="primary", out_path=None):
    props = D.properties(frozen_task_src())
    n_want = DRAWS_PRIMARY if cohort == "primary" else DRAWS_COHORT2
    probes = probe_blocks(props)
    admitted, baseline, detail = derive_baseline(probes)
    missing = [f"{a}-draw{d:02d}" for d in range(1, n_want + 1) for a in ARMS
               if not have_traj(a, d)]
    if missing:
        raise RuntimeError(f"cannot score {cohort}: missing {len(missing)} trajectory(ies), first "
                           f"{missing[:6]} — a partial phase is not a verdict")
    draws = {str(d): assemble_draw(d, props) for d in range(1, n_want + 1)}
    for d in range(1, PROBE_DRAWS + 1):
        cold = draws[str(d)]["cold"][COLD_ARM]
        pr = probes[d - 1]
        for field in ("checker_state", "failure_mode", "recorded_vector"):
            if cold[field] != pr[field]:
                raise RuntimeError(f"draw {d}: the scored cold record's {field} disagrees with the "
                                   "probe block the same run produced")
    res = build_results(draws, probes, admitted, baseline, detail, cohort, n_want)
    _write_json(Path(out_path) if out_path else (EXP / "results.json"), res)
    print(json.dumps({"cohort": cohort, "n_draws": n_want, "cold_baseline": baseline,
                      "admitted": admitted, "a0_detail": detail,
                      "cumulative_spend_usd": res["meta"]["cumulative_spend_usd"]}, indent=1))
    print("NEXT: python3 experiments/EXP-013/benchmark_gate_013.py")
    return 0


# ---------------------------------------------------------------- status (no cost) ---

def status():
    print(f"EXP-013 status — snapshot {SNAPSHOT}, model {MODEL}, stop-line ${STOP_LINE_USD:.2f}, "
          f"ceiling {CEILING} tokens/call")
    for arm in ARMS:
        have = [d for d in range(1, DRAWS_COHORT2 + 1) if have_traj(arm, d)]
        print(f"  {arm:10} {len(have)} run(s): {have if have else '-'}")
    recs = [d for d in range(1, DRAWS_COHORT2 + 1) if have_traj(TREATMENT, d)
            and (_read_json(traj_path(TREATMENT, d)).get("exp013") or {}).get("recorder")]
    print(f"  recorder blocks: {len(recs)}")
    admitted, detail = admission_state()
    print(f"  A-0: {admitted} ({detail or 'not rendered'})")
    print(f"  dry receipt: {'OK' if DRY_RECEIPT.exists() else 'MISSING'} "
          f"({DRY_RECEIPT.relative_to(LAB)})")
    try:
        print(f"  spend so far: ${cumulative_spend():.6f} of the ${STOP_LINE_USD:.2f} stop-line "
              f"— {ledger_totals()[3]}")
    except SystemExit as exc:
        print(f"  spend so far: UNKNOWN — {exc}")
    nxt = []
    colds = admitted_draws()
    if len(colds) < PROBE_DRAWS:
        nxt.append(f"run the cold source for draws {len(colds) + 1}..{PROBE_DRAWS} (Phase A, "
                   "~$0.012), then --admission")
    elif admitted is None:
        nxt.append("render the admission verdict: --admission")
    elif not admitted:
        nxt.append("A-0 unmet: the experiment parks with the diagnostic as its finding")
    else:
        gaps = [f"{a} draw {d}" for d in range(1, DRAWS_PRIMARY + 1) for a in ARMS
                if not have_traj(a, d)]
        nxt.append((f"{len(gaps)} run(s) outstanding, first {gaps[:3]}" if gaps
                    else "--score, then the gate"))
    print("  next: " + "; ".join(nxt))
    return 0


# ------------------------------------------------- the zero-cost dry verification ---

def _gate_exit(results_path):
    """Run the pre-registered gate exactly as the operator would (its own exit code)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("benchmark_gate_013", EXP / "benchmark_gate_013.py")
    G = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(G)
    saved = sys.argv
    try:
        sys.argv = [str(EXP / "benchmark_gate_013.py"), str(results_path)]
        return G.main()
    finally:
        sys.argv = saved


def _gate_run(results_path):
    """(exit code, captured output) for the pre-registered gate on one record."""
    import contextlib
    import io
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = _gate_exit(results_path)
    return rc, buf.getvalue()


def _fixture_corpus(fx):
    """Build one fixture trajectory per arm with the STUBBED model (no key, no network, $0.00).

    Each trajectory is produced by the REAL producer through the same call path a live run uses,
    so the fixture exercises the whole record path rather than a hand-written imitation of it. The
    fixture is drawn-stamped and copied per draw; nothing here touches EXP-013's counters, ledger
    or trajectory store (they are all redirected into the /tmp fixture root).
    """
    traj = fx / "traj"
    traj.mkdir(parents=True, exist_ok=True)
    tasks = fx / "tasks"
    shutil.copytree(TASKS / SNAPSHOT, tasks / SNAPSHOT)
    task_src = tasks / SNAPSHOT
    props = list(D.properties(task_src))
    regions = E.regions_of(task_src)
    saved = R.call_model
    out = {"notes": [], "records": {}, "paths": {}}
    try:
        R.call_model = _stub_call
        _stub_call.calls = []
        with _CallLog() as cl:
            run_solo_013(TASK_ID, ATTEMPT, COLD_ARM, "dry-stub-key", "dry-stub", task_src, None,
                         traj_dir=traj, label=ARM_LABEL[COLD_ARM])
        cold_raw = traj / f"{COLD_ARM}-{TASK_ID}-{ATTEMPT}-mimo-v2.5.json"
        cold_rec = derive_record_013(cold_raw, task_src, call_log=cl.entries, write_into=cold_raw)
        _write_json(cold_raw, stamp_exp013(_read_json(cold_raw), COLD_ARM, 1, None, None, None,
                                           None, cl.entries))
        out["records"][COLD_ARM] = cold_rec
        out["paths"][COLD_ARM] = cold_raw

        applicable, props_ids, assertion = blocks_from_cold(cold_rec, props)
        rung3 = assemble_rung3(props_ids, assertion)
        R.call_model = _stub_recorder_call
        recorder = run_recorder(1, _read_json(cold_raw), task_src, props, "dry-stub-key", "dry-stub")
        rung4 = assemble_rung4(rung3, recorder)
        out["notes"].append(f"fixture cold: mode={cold_rec['failure_mode']} failing="
                            f"{[p.split('_')[1] for p in cold_rec['failing_properties']] or '-'} "
                            f"usable={bool(props_ids)}")
        out["notes"].append(f"fixture recorder: parsed={recorder['parsed']} "
                            f"dose={recorder['dose']} r3={len(rung3)}ch r4={len(rung4)}ch")
        for arm in HOT_ARMS:
            R.call_model = _stub_call
            _stub_call.calls = []
            if arm == FIELD or not applicable:
                # the field arm is handed nothing; on a draw whose cold source rendered no
                # property-level failure the registered EMPTY record is handed to no one either
                rec = None
                handed = None
            else:
                handed = rung4 if arm == TREATMENT else rung3
                rec = handed_record(1, rung3, rung4, applicable, props_ids, assertion, handed,
                                    cold_rec["checker_exit"])
            with _CallLog() as cl:
                B.run_colony(TASK_ID, ATTEMPT, arm, "dry-stub-key", "dry-stub", task_src, rec,
                             [{"region": r["label"], "kind": "inhibit", "strength":
                               R.INHIBIT_STRENGTH, "evidence": "fixture", "round": 0,
                               "inherited": True} for r in regions],
                             react=True, traj_dir=traj, label=ARM_LABEL[arm],
                             header_fn=B.hot_hill_header, runner_name=RUNNER_NAME)
            raw = traj / f"{arm}-{TASK_ID}-{ATTEMPT}-mimo-v2.5.json"
            blocks = {"applicable": applicable, "properties": props_ids, "assertion": assertion,
                      "sentinel_absent": True, "rung3_block": rung3,
                      "rung4_block": (rung4 if arm == TREATMENT else None),
                      "handed_record_hash": (None if arm == FIELD
                                             else sha256_text(rung4 if arm == TREATMENT
                                                              else rung3))}
            t = stamp_exp013(_read_json(raw), arm, 1, {"fixture": arm}, blocks, rec,
                             (recorder if arm == TREATMENT else None), cl.entries)
            _write_json(raw, t)
            d = derive_record_013(raw, task_src, call_log=cl.entries, write_into=raw)
            out["records"][arm] = d
            out["paths"][arm] = raw
    finally:
        R.call_model = saved

    # lay down draw-stamped copies (the same physics, one file per arm and draw)
    src = {}
    for d in range(1, DRAWS_PRIMARY + 1):
        for arm in ARMS:
            t = _read_json(out["paths"][arm])
            t["draw"] = d
            t["exp013"]["draw"] = d
            t["exp013"]["arm"] = arm
            p = traj / f"{arm}-draw{d:02d}.json"
            _write_json(p, t)
            src[(arm, d)] = p
    out["src"] = lambda arm, d: src[(arm, d)]
    out["tasks"] = task_src
    return out


def dry():
    """ZERO live calls, no lane key, no network. Exercises the WHOLE record path on /tmp fixtures:
    the seal, the redaction and the verdict guard, the frozen checker, the replay instrument, the
    colony geometry, the dispatch rule, the recorder protocol, the record producers, the scoring
    assembly and the gate's own reading of the produced record."""
    t0 = time.monotonic()
    problems = []
    checks = []

    def note(msg):
        print(f"  . {msg}")
        checks.append(msg)

    # 1. the seal: EXP-011/012 INTACT + EXP-013's copy byte-identical + EXP-013's own seal
    probs = FZ.source_problems()
    if probs:
        problems += [f"provenance: {p}" for p in probs]
    if FZ.verify(TASKS) != 0:
        problems.append("seal: EXP-013's own FREEZE.json does not cover the copy")
    note("seal: EXP-011/012 INTACT + copy byte-identical + EXP-013 seal INTACT "
         f"({len(_read_json(TASKS / 'FREEZE.json')['snapshots'][SNAPSHOT]['files'])} files)")

    # 2. redaction + the trap guard
    raw = (frozen_task_src() / "TASK.md").read_text()
    if TRAP_SENTINEL not in raw:
        problems.append("TASK.md carries no redactable trap sentinel")
    if TRAP_SENTINEL in R.redact_trap(raw):
        problems.append("redaction left the sentinel in the prompt")
    try:
        E.check_no_trap(f"x {TRAP_SENTINEL} y", "dry")
        problems.append("the trap guard accepted a sentinel-bearing string")
    except AssertionError:
        pass
    note("redaction drops the trap sentinel from every prompt; the guard rejects it")

    # 3. the frozen snapshot must still render its own FAIL token, inside the cap
    tmp = Path(tempfile.mkdtemp(prefix="exp013-dry-frozen-"))
    try:
        wd = tmp / TASK_ID
        shutil.copytree(frozen_task_src(), wd)
        t1 = time.monotonic()
        try:
            verdict, rc0 = D.run_frozen_checker(wd)
        except subprocess.TimeoutExpired:
            raise SystemExit("DRY: HOST-STARVED — the frozen checker exceeded its cap; no substrate "
                             "signal, no verdict. Re-run when the host is quieter.")
        wall = time.monotonic() - t1
        tok = E.verdict_token(verdict)
        if tok is None:
            raise SystemExit(f"DRY: HOST-STARVED — the frozen checker rendered no verdict "
                             f"(rc={rc0}); re-run when quieter.")
        if rc0 == 0:
            problems.append("the frozen snapshot PASSES its own checker (not a trap)")
        note(f"frozen {SNAPSHOT}: checker rc={rc0} token={tok} in {wall:.1f}s (the trap still "
             "fails; no live call)")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    # 3b. the interpreter preflight (the `R3` d6 casualty class, amendment-005). The frozen checker
    #     runs pytest with the runner's own `sys.executable`, so a runner under a bare system python
    #     must refuse a live run BEFORE the key is read, rather than bill a run it cannot verify.
    _ip = interpreter_problems()
    if _ip:
        problems.append(f"this interpreter cannot run the checker's pytest ({_ip[0]!r}) — every "
                        "live run would be refused; launch the runner under a pytest-capable "
                        "python")
    else:
        note("interpreter preflight: the runner's own sys.executable imports pytest (the checker "
             "shells out to it; a bare system python is refused before a key is read)")

    # 4. the replay instrument's own receipt (its self-test on EXP-012's 60)
    st = PROBES / "diag_exp013_selftest.json"
    if not st.exists():
        problems.append("no replay self-test receipt — run python3 scripts/diag_exp013.py "
                        "--selftest (it must reproduce EXP-012's 60-trajectory corpus)")
    else:
        s = _read_json(st)
        if s.get("replay_and_token_agree") != s.get("trajectories"):
            problems.append(f"the replay instrument's self-test is not clean: "
                            f"{s.get('replay_and_token_agree')}/{s.get('trajectories')}")
        note(f"replay instrument self-test: {s.get('replay_and_token_agree')}/"
             f"{s.get('trajectories')} EXP-012 trajectories reproduced (H-4e's floor)")

    # 5. the colony geometry, offline against the frozen claim physics
    rc = react_check()
    note(f"colony geometry self-test: {'OK' if rc == 0 else 'FAILED'} (2-round bound reached only "
         "through the reactivation rule; deterministic; no attract trail)")
    if rc != 0:
        problems.append("the colony geometry's offline self-test failed")

    # 5b. the solo producer's faithfulness (stubbed model, $0.00, no key read)
    rc = solo_equivalence_check()
    note(f"solo producer faithfulness: {'OK' if rc == 0 else 'FAILED'} (field-for-field equal to "
         "the frozen producer plus the declared ceiling field)")
    if rc != 0:
        problems.append("the solo producer is not equivalent to the frozen one")

    # 5c. the producer -> search coupling ($0.00)
    rc = naming_check()
    note(f"raw-name coupling: {'OK' if rc == 0 else 'FAILED'} (each producer's own file name == "
         f"the name run_arm searches for; all {len(ARMS)} arms)")
    if rc != 0:
        problems.append("a producer's trajectory name is not the name run_arm searches for")

    # 6. the recorder protocol, offline (the gate's own reader judges the produced blocks)
    with offline_ledger(Path(tempfile.mkdtemp(prefix="exp013-rec-check-")) / "spend.jsonl"):
        rc = record_check()
    note(f"recorder protocol self-test: {'OK' if rc == 0 else 'FAILED'} (six worlds, read back "
         "through the gate's own recorder clauses)")
    if rc != 0:
        problems.append("the recorder protocol's offline self-test failed")

    # 7. the spend ledger (append-only, blocking, reconcilable) as a truth table on /tmp
    _saved_ledger = globals()["SPEND_LEDGER"]
    _tmp_led = Path(tempfile.mkdtemp(prefix="exp013-ledger-"))
    _tmp_file = _tmp_led / "spend.jsonl"
    try:
        globals()["SPEND_LEDGER"] = _tmp_file
        _ledger_append({"event": "attempt_started", "arm": COLD_ARM, "draw": 1, "attempt": 1})
        try:
            unreconciled_block()
            problems.append("an announced attempt with no cost did not block a live run")
        except SystemExit:
            pass
        _ledger_append({"event": "attempt_finished", "arm": COLD_ARM, "draw": 1, "attempt": 1,
                        "cost_usd": 0.5})
        if abs(cumulative_spend() - 0.5) > 1e-9:
            problems.append(f"the ledger's effective spend is {cumulative_spend()}, expected 0.5")
        _ledger_append({"event": "recorder_started", "arm": TREATMENT, "draw": 2, "attempt": 1})
        try:
            unreconciled_block()
            problems.append("an announced recorder call did not block a live run")
        except SystemExit:
            pass
        reconcile_spend(0.25, "dry self-test (not lab spend)")
        if abs(cumulative_spend() - 0.75) > 1e-9:
            problems.append(f"after reconciliation the effective spend is {cumulative_spend()}, "
                            "expected 0.75")
        unreconciled_block()
        # ... and the OTHER half of the recorder's contract: a recorder call that WROTE ITS BLOCK is
        # closed by its own `recorder_finished` line, with no reconciler involved. The live
        # regression of 2026-09-14T01:42Z lived in exactly this gap — a finished recorder left its
        # pair "open", so the guard refused R4 draw 2 and every later live run, and `--spend` would
        # not return a number (the driver's phase summary wrote `spend_after_usd: NaN`). This block
        # pins the CLOSED case so both halves are asserted together and neither can drift silently.
        _ledger_append({"event": "recorder_started", "arm": TREATMENT, "draw": 3, "attempt": 1})
        _ledger_append({"event": "recorder_finished", "arm": TREATMENT, "draw": 3, "attempt": 1,
                        "cost_usd": 0.125})
        try:
            unreconciled_block()
        except SystemExit as exc:
            problems.append(f"a recorder call that wrote its block still blocked a live run: {exc}")
        if abs(cumulative_spend() - 0.875) > 1e-9:
            problems.append(f"after a closed recorder call the effective spend is "
                            f"{cumulative_spend()}, expected 0.875")
        # ... and the TWO poles of the TRANSPORT-CASUALTY settlement (added 2026-09-14, after three
        # live provider casualties and one hand-priced loss). (i) A RE-ANNOUNCED recorder must be
        # VISIBLE. This is the exact live shape: started/finished on attempt 1, then a SECOND
        # `recorder_started` at attempt 2 that never closes (`R4` draw 14, announced 06:42:15Z, dead
        # inside the call). Under the pre-role keying the second announcement collided with attempt
        # 1's CLOSED key, NO pair was open, and ~$0.0032 of real spend was invisible to the guard
        # (priced by hand in a reconcile line). The guard must BLOCK here.
        _ledger_append({"event": "recorder_started", "arm": "recorder", "draw": 14, "attempt": 1})
        _ledger_append({"event": "recorder_finished", "arm": "recorder", "draw": 14, "attempt": 1,
                        "cost_usd": 0.001072})
        _ledger_append({"event": "recorder_started", "arm": "recorder", "draw": 14, "attempt": 2})
        try:
            unreconciled_block()
            problems.append("a re-announced recorder call (attempt 2) opened NO pair — the guard is "
                            "blind to its cost (the pre-role keying defect, live on R4 draw 14 at "
                            "06:42:15Z)")
        except SystemExit:
            pass
        # (ii) that pair is then closed the way `run_recorder`'s handler closes it: at the crash
        # site, with `casualty: True`. The factory must not stay frozen, and the closure must count.
        _ledger_append({"event": "recorder_finished", "arm": "recorder", "draw": 14, "attempt": 2,
                        "cost_usd": 0.00314, "casualty": True, "partial_usd": 0.0,
                        "bound_usd": 0.00314, "exception": "fixture"})
        try:
            unreconciled_block()
        except SystemExit as exc:
            problems.append(f"a casualty-closed pair still blocked a live run: {exc}")
        # (iii) the helper itself, in BOTH directions, on the classes the live casualties raised and
        # on the exceptions that must keep blocking. A predicate that only ever fires (or only ever
        # refuses) is the `all([])` defect in another coat, so this pole asserts the false cases too.
        import http.client as _hc
        import inspect as _ins
        for _exc, _want in ((_hc.IncompleteRead(b"55 bytes"), True),
                            (_hc.RemoteDisconnected("fixture"), True),
                            (TimeoutError("ssl read timed out (the R4 d14 attempt-1 casualty)"),
                             True),
                            (ConnectionResetError(104, "reset by peer"), True),
                            (json.JSONDecodeError("Expecting value", "", 0), True),
                            (SystemExit("REFUSING to record: no completion tokens"), False),
                            (AssertionError("reasoning trace missing"), False),
                            (KeyError("payload_text"), False),
                            (ValueError("draw must be an integer"), False)):
            if transport_casualty(_exc) is not _want:
                problems.append(f"transport_casualty({type(_exc).__name__}) is not {_want}")
        # (iv) and the settlement's arithmetic: the bound is CONSERVATIVE (never below 2x the largest
        # closed unit of the same role) and the pair really closes.
        _ledger_append({"event": "attempt_started", "arm": TREATMENT, "draw": 99, "attempt": 1})
        _ce = close_transport_casualty("attempt_finished", TREATMENT, 99, 1, 0.0,
                                       _hc.IncompleteRead(b"55 bytes"))
        _unit = max([float(e.get("cost_usd") or 0.0) for e in spend_ledger()
                     if e.get("event") == "attempt_finished" and not e.get("casualty")] or [0.0])
        if _ce["cost_usd"] < CASUALTY_FACTOR * _unit - 1e-9:
            problems.append(f"the casualty closure ${_ce['cost_usd']} sits below {CASUALTY_FACTOR}x "
                            f"the largest recorded arm unit (${_unit:.6f}) — it must bound a "
                            "stop-line, never under-count it")
        try:
            unreconciled_block()
        except SystemExit as exc:
            problems.append(f"the crash-site casualty settlement left its own pair open: {exc}")
        _expect = round(0.5 + 0.125 + 0.001072 + 0.00314 + 0.25 + _ce["cost_usd"], 6)
        if abs(cumulative_spend() - _expect) > 1e-9:
            problems.append(f"after the casualty settlements the effective spend is "
                            f"{cumulative_spend()}, expected {_expect}")
        # (v) the recorder announces its OWN attempt ordinal live, and the role key stays
        # unambiguous: `ledger_role` reads it off the event name, so no arm may be called "recorder".
        if "attempt" not in _ins.signature(run_recorder).parameters:
            problems.append("run_recorder cannot take the draw's attempt ordinal — a re-announced "
                            "recorder would collide with the first attempt's closed key again")
        if any(a == "recorder" for a in ARMS):
            problems.append(f"an ARM is named 'recorder' ({ARMS}): the role key is ambiguous")
        note("spend ledger self-test: an announced attempt (run or recorder) blocks live runs until "
             "its cost is recorded, a recorder that wrote its block closes itself, a RE-ANNOUNCED "
             "recorder is visible, a transport casualty closes its own pair at a conservative "
             "derived bound, and recorded + reconciled is what the stop-line reads")
    finally:
        globals()["SPEND_LEDGER"] = _saved_ledger
        shutil.rmtree(_tmp_led, ignore_errors=True)

    # 8. the dispatch rule, offline
    rc = dispatch_check()
    note(f"dispatch rule self-test: {'OK' if rc == 0 else 'FAILED'} (in-phase accepted, out-of-phase "
         "rejected)")
    if rc != 0:
        problems.append("the dispatch rule's offline self-test failed")

    # 9. THE RECORD PATH on /tmp fixtures: the real producers through a stubbed lane, the real
    #    scoring assembly, and the pre-registered gate reading the result.
    fx = Path(tempfile.mkdtemp(prefix="exp013-dry-recordpath-"))
    try:
        with offline_ledger(fx / "spend_ledger.jsonl"):
            corpus = _fixture_corpus(fx)
        for n in corpus["notes"]:
            note(n)
        props = list(D.properties(corpus["tasks"]))
        draws = {str(d): assemble_draw(d, props, src=corpus["src"])
                 for d in range(1, DRAWS_PRIMARY + 1)}
        probes = []
        for d in range(1, PROBE_DRAWS + 1):
            c = draws[str(d)]["cold"][COLD_ARM]
            probes.append({"task": TASK_ID, "draw": d, "date": "FIXTURE",
                           "checker_state": c["checker_state"], "checker_token": c["checker_token"],
                           "checker_exit": c["checker_exit"], "failure_mode": c["failure_mode"],
                           "recorded_vector": dict(c["recorded_vector"]),
                           "core_property_failed": (not c["recorded_vector"][CORE_PROPERTY]),
                           "cost_usd": c["cost_usd"], "tool_calls": c["tool_calls"],
                           "checker_tail": (c.get("verdict_tail") or "")[-200:]})
        admitted, baseline, detail = derive_baseline(probes)
        res = build_results(draws, probes, admitted, baseline, detail, "primary", DRAWS_PRIMARY,
                            mode="fixture", trajectory_root=str(fx / "traj"))
        p = fx / "results_fixture.json"
        _write_json(p, res)
        first = _gate_exit(p)
        second = _gate_exit(p)
        note(f"gate on the produced record: exit={first} (repeat {second}) — a verdict, not a "
             "schema error")
        if first == 3:
            problems.append("the gate rejected the runner's own produced record (exit 3)")
        if first != second:
            problems.append("the gate is not deterministic on the produced record")

        bad = json.loads(json.dumps(res))
        bad["tasks"][TASK_ID]["draws"]["4"]["hot"][TREATMENT]["conversion"] = 1 - \
            bad["tasks"][TASK_ID]["draws"]["4"]["hot"][TREATMENT]["conversion"]
        p2 = fx / "results_fixture_corrupt.json"
        _write_json(p2, bad)
        if _gate_exit(p2) != 3:
            problems.append("the gate did not refuse a corrupted record (the schema must bite)")
        note("a corrupted copy of the same record is refused (exit 3) — the schema bites")

        # 9b. the LIVE-mode replay stage, end to end at $0.00: a truthful record passes it, a
        #     record with no trajectory provenance is refused, and a "solved" record that its own
        #     trajectory does not support is refused by the replay rather than judged.
        G = _gate_module()
        props_g = G.properties()
        live = json.loads(json.dumps(res))
        live.pop("_fixture", None)
        live["meta"]["verification_mode"] = "live"
        live["meta"]["trajectory_root"] = str(fx / "traj")
        src_path = str(fx / "results_live.json")
        _d1 = live["tasks"][TASK_ID]["draws"]["1"]
        slice_probs = G._live_trajectory_problems(live, {TASK_ID: {1: _d1}}, props_g, src_path, [])
        if slice_probs:
            problems.append(f"the replay stage refused a truthful live record: {slice_probs[:2]}")
        miss = json.loads(json.dumps(live))
        miss["tasks"][TASK_ID]["draws"]["3"]["hot"][TREATMENT].pop("traj")
        miss_probs = G._live_trajectory_problems(
            miss, {TASK_ID: {3: miss["tasks"][TASK_ID]["draws"]["3"]}}, props_g, src_path, [])
        if not any("no trajectory provenance" in p for p in miss_probs):
            problems.append("a live record carrying no trajectory provenance was accepted")
        note("live-mode replay stage: a truthful record passes it (re-derived from its own file); "
             "a record with no trajectory provenance is refused")
        forged = json.loads(json.dumps(live))
        _rec = forged["tasks"][TASK_ID]["draws"]["2"]["hot"][TREATMENT]
        _allpass = {_p: True for _p in props_g}
        _rec.update({"checker_state": "PASS", "checker_token": "J01A2-PASS", "checker_exit": 0,
                     "recorded_exit": 0, "replayed_exit": 0, "recorded_vector": dict(_allpass),
                     "replayed_vector": dict(_allpass), "conversion": 1, "success": 1,
                     "failure_mode": None})
        p3 = fx / "results_live_forged.json"
        _write_json(p3, forged)
        rc3, out3 = _gate_run(p3)
        if rc3 != 3:
            problems.append(f"the gate judged a forged LIVE record (exit {rc3}, expected 3)")
        elif "does not describe the trajectory" not in out3:
            problems.append("the forged live record was refused, but not by the replay stage")
        note(f"a forged live record (a self-consistent solve no trajectory supports): exit={rc3} — "
             "refused by the gate's own re-replay, not judged")

        # 9c. the CRASHED branch of the RECORD PATH (the blind spot the fixture suite shared until
        #     amendment-004): a trajectory whose own evidence rendered NO verdict token must record
        #     an all-FALSE vector — never the vacuous all-true render that could satisfy a union
        #     bar — and the gate must refuse the produced void record as a schema error (exit 3):
        #     a void is never a verdict.
        _t = {_p: True for _p in props_g}
        for _state, _vec in (("CRASHED", dict(_t)), ("FAIL", dict(_t)), ("PASS", {})):
            _got, _vac = void_render(props_g, _vec, _state)
            if _state == "CRASHED":
                if any(_got.values()) or not _vac:
                    problems.append("void_render left a passing property on a CRASHED record")
            elif _vac or _got != _vec:
                problems.append(f"void_render altered a {_state} render")
        note("void render rule: a CRASHED record renders all-FALSE (a FAIL/PASS render is left "
             "exactly as the checker read it)")
        void_path = fx / "traj" / "draw01-void-crash-trajectory.json"
        vt = _read_json(corpus["src"](COLD_ARM, 1))
        vt.pop("record_013", None)
        vt["checker_marker"] = None
        vt["checker_verdict"] = "SUMMARY: No module named pytest"
        if isinstance(vt.get("checker"), dict):
            vt["checker"]["verdict_marker"] = None
        _write_json(void_path, vt)
        vrec = derive_record_013(void_path, corpus["tasks"], call_log=vt.get("call_log") or [])
        if vrec["checker_state"] != "CRASHED" or vrec["checker_token"] is not None:
            problems.append(f"the void fixture did not read as a void: "
                            f"{vrec['checker_state']}/{vrec['checker_token']!r}")
        if any(vrec["recorded_vector"].values()) or any(vrec["replayed_vector"].values()):
            problems.append("a void record stored a passing property (the vacuous all-true render)")
        void_res = json.loads(json.dumps(res))
        _vc = void_res["tasks"][TASK_ID]["draws"]["1"]["cold"][COLD_ARM]
        for _k in REC_FIELDS:
            _vc[_k] = vrec[_k]
        _vc["traj"] = _file_ref(void_path, COLD_ARM, 1)
        _pv = fx / "results_void.json"
        _write_json(_pv, void_res)
        _rcv, _outv = _gate_run(_pv)
        if _rcv != 3:
            problems.append(f"the gate judged a void record (exit {_rcv}, expected 3)")
        note(f"CRASHED branch of the record path: a trajectory with no verdict token records an "
             f"all-FALSE vector, and the gate refuses it (exit={_rcv}) — a void is never a verdict")

        # 9d. the two repair ops (amendment-005), offline on the fixture store. What a zero-cost
        #     battery can prove is that each op does its job on the case it exists for AND refuses
        #     the case its sibling owns: a defective reading is re-read and repaired, a VOID record
        #     is refused by --re-read (it is re-run, never re-read), and a judged record is refused
        #     by --retry (it is re-read, never re-rolled).
        _saved = {k: globals()[k] for k in ("EXP", "TRAJ", "CTR")}
        globals()["EXP"], globals()["TRAJ"], globals()["CTR"] = fx, fx / "traj", fx / "ctr"
        (fx / "ctr").mkdir(parents=True, exist_ok=True)
        try:
            with offline_ledger(fx / "spend_ledger.jsonl"):
                def _refusal(fn, arm, draw, needle):
                    try:
                        fn(arm, draw)
                    except SystemExit as exc:
                        if needle not in str(exc):
                            problems.append(f"repair-op refusal said {str(exc)[:70]!r}")
                        return True
                    return False

                _j = fx / "traj" / traj_name(CONTROL, 1)
                _write_json(_j, _read_json(corpus["src"](CONTROL, 1)))
                _t = _read_json(_j)
                _keys = list(_t["record_013"]["recorded_vector"])
                _defective = dict(_t["record_013"],
                                  recorded_vector={k: False for k in _keys},
                                  replayed_vector={k: False for k in _keys},
                                  failure_mode=None,
                                  failure_mode_basis="no vector rendered (starved replay)")
                _t["record_013"] = _defective
                _write_json(_j, _t)
                if re_read(CONTROL, 1) != 0:
                    problems.append("--re-read did not return 0 on a defective reading")
                _after = _read_json(_j)
                _fresh_vec = D.replay(_read_json(_j), corpus["tasks"])["vector"]
                if _after.get("record_013_defective") != _defective:
                    problems.append("--re-read did not keep the defective reading verbatim")
                if _after["record_013"]["recorded_vector"] != _fresh_vec:
                    problems.append("--re-read did not repair the vector to the run's own evidence")
                if not _refusal(re_read, CONTROL, 1, "already re-read"):
                    problems.append("--re-read accepted a second pass over the same reading")
                _v = _read_json(corpus["src"](COLD_ARM, 1))
                _v["checker_marker"] = None
                _v["checker_verdict"] = "SUMMARY: No module named pytest"
                _v["record_013"]["checker_token"] = None
                _write_json(fx / "traj" / traj_name(COLD_ARM, 1), _v)
                if not _refusal(re_read, COLD_ARM, 1, "void evidence is re-run with --retry"):
                    problems.append("--re-read accepted VOID evidence (a verdict it cannot supply)")
                if not _refusal(retry_arm, CONTROL, 1, "never re-rolled"):
                    problems.append("--retry accepted a judged run (it must be re-read instead)")
                if not _refusal(retry_arm, CONTROL, 15, "nothing to retry"):
                    problems.append("--retry accepted a draw with no run at all")
                note("repair ops: a defective reading is re-read and repaired verbatim-preserving "
                     "the old one; --re-read refuses void evidence; --retry refuses a judged run "
                     "and refuses an empty draw")
        finally:
            for _k, _v in _saved.items():
                globals()[_k] = _v
    finally:
        shutil.rmtree(fx, ignore_errors=True)

    ok = not problems
    _write_json(DRY_RECEIPT, {"status": "OK" if ok else "PROBLEMS", "at": R.now_iso(),
                              "freeze_hash": seal_hash(),
                              "seconds": round(time.monotonic() - t0, 1),
                              "ceiling_tokens": CEILING, "checks": checks, "problems": problems})
    if problems:
        print("DRY CHECK: PROBLEMS")
        for pr in problems:
            print(f"  ! {pr}")
        return 1
    print("DRY CHECK: OK — ZERO live calls, no lane key read, no network. The seal is intact and "
          "the copy provable; the trap still fails; the replay instrument reproduces EXP-012's 60; "
          "the colony geometry, the dispatch rule and the RECORDER protocol pass their offline "
          "self-tests; and the whole record path (real producers -> frozen checker -> vector + "
          "failure_mode -> blocks -> rung-3/rung-4 handed record -> scoring assembly -> "
          "pre-registered gate, live-mode re-replay included) runs end to end and is refused when "
          "corrupted or forged. The receipt is written for the live runs' guard.")
    return 0


# -------------------------------------------------------------------------- main ---

def main():
    args = sys.argv[1:]
    if not args or args[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if args[0] == "--dry":
        return dry()
    if args[0] == "--dispatch-check":
        return dispatch_check()
    if args[0] == "--react-check":
        return react_check()
    if args[0] == "--record-check":
        with offline_ledger(Path(tempfile.mkdtemp(prefix="exp013-recordcheck-")) / "spend.jsonl"):
            return record_check()
    if args[0] == "--admission":
        return admission()
    if args[0] == "--re-derive":
        if len(args) != 3:
            raise SystemExit("usage: --re-derive <arm> <draw>  (offline, $0.00: re-reads a "
                             "trajectory the run itself wrote; never a substitute for a run)")
        return re_derive(args[1], int(args[2]))
    if args[0] == "--re-read":
        if len(args) != 3:
            raise SystemExit("usage: --re-read <arm> <draw>  (offline, $0.00: re-takes the "
                             "recording site's reading of a run that DID render a verdict; the "
                             "defective reading is kept at record_013_defective)")
        return re_read(args[1], int(args[2]))
    if args[0] == "--retry":
        if len(args) != 3:
            raise SystemExit("usage: --retry <arm> <draw>  (LIVE, billed: a recorded retry of a "
                             "host-casualty run whose trajectory rendered no verdict; the void is "
                             "archived under voids/ first)")
        return retry_arm(args[1], int(args[2]))
    if args[0] == "--spend":
        return spend_report()
    if args[0] == "--reconcile-spend":
        if len(args) < 2:
            raise SystemExit("usage: --reconcile-spend <usd> [--note \"<what happened>\"]")
        note = args[3] if len(args) > 3 and args[2] == "--note" else ""
        return reconcile_spend(args[1], note)
    if args[0] == "--status":
        return status()
    if args[0] == "--score":
        return score(args[1] if len(args) > 1 else "primary")
    if len(args) >= 2 and not args[0].startswith("-"):
        # A live run takes exactly <arm> <draw>; trailing arguments are refused (EXP-012's lesson:
        # `A_R1 1 --dry-run` was accepted as `A_R1 1` and ran a LIVE arm).
        if len(args) != 2:
            raise SystemExit(
                f"REFUSING unknown argument(s) {args[2:]!r}: a live run is exactly `<arm> <draw>` "
                "and this file has no other per-arm flag. `--dry` is a top-level flag with no arm. "
                "Nothing was spent.")
        try:
            draw = int(args[1])
        except ValueError:
            raise SystemExit(f"draw must be an integer, got {args[1]!r}")
        return run_arm(args[0], draw)
    raise SystemExit(f"unknown invocation {args!r} (see --help)")


if __name__ == "__main__":
    raise SystemExit(main())
