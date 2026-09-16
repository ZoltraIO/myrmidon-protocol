#!/usr/bin/env python3
"""
EXP-015 live runner — A MIRROR IT NEED NOT SPEND: is constraint SUBSTITUTION a property of the
colony, or of `J-01`? TWO generated cells of 15 sealed instances each (`tasks/F-01/x-NN` coupled,
`y-NN` decoupled), one draw per instance, four runs per draw.

Design: `experiments/EXP-015/brief.md` (pre-registered 2026-09-16, before any live call); its
section 3 carries the instrument constants (I-1 both per-role ceilings: workers 4000 HELD, recorder
6000; I-2 one declared parse retry, both calls priced; I-3 the JSON-object-first prompt) and its two
pre-results corrections (C-1 the clean-conversion clause derived against the draw's own cold VECTOR;
C-2 ONE dose text, section 3.2's). Its section 6 is the pre-registered gate
(`experiments/EXP-015/benchmark_gate_015.py`), section 10 is the phase order below, and
`experiments/EXP-015/amendment-001-instrument-scope-and-runner-decisions.md` is the registered list of
decisions this runner takes where EXP-014's runner cannot be reused unchanged.

WHAT ONE DRAW IS (brief sections 4.3/10.6). ONE INSTANCE = ONE DRAW = FOUR RUNS:

  0. `A0_cold`   solo, no record, no hill   A-0 evidence (first five instances per cell) + the draw's
                                            rung-3 content source
  1. `C1_field`  3W/3R colony on the seeded hill, NO handed record   (field reference; the arm the
                                                                      CELL QUESTION gates on)
  2. `R3`        3W/3R colony, byte-identical seed, handed the rung-3 record   (control)
  3. `R4`        3W/3R colony, byte-identical seed, handed the rung-4 record   (TREATMENT)

plus, in its OWN PHASE and BEFORE any colony arm, ONE recorder call per instance (brief sections
3.1-3.2, 6.2, 10.7) stored in `experiments/EXP-015/recorder/<instance>.json` — never inside a colony
trajectory, because E1 is read from that phase before `C1_field` or `R3` may run.

THREE GATING STAGES, IN ORDER, AND THE FIRST TWO ARE PER CELL (brief section 6.2):
  E1 INSTRUMENT  delivered-by-draw >= 12/15 in EACH cell; a miss in EITHER cell is exit 5 INSTRUMENT
                 and the colony arms are NOT run and NOT read in either cell.
  E2 DELIVERY    >= 0.80 of each cell's own union denominator (ITT never dropped).
  E3 SUBSTITUTION  E3-1 r_reg(C1_field, X_coupled) >= 3/15, then E3-2 the CELL QUESTION.

WHAT IS REUSED, AND WHY THAT MATTERS. The three colony arms run through the FROZEN colony producer
itself (`run_exp012.run_colony`, imported read-only, its trajectory writes directed into EXP-015's own
store) with its reactivation hook ON — which IS EXP-015's registered geometry (brief section 4.1:
3 workers / 3 regions / 2 rounds / reactivation ON / repair budget 1, byte-identical to EXP-013's and
EXP-014's colony arms, identical across both cells). No copy of the colony loop exists in this file,
so no copy has to be proven faithful. The solo arm IS a copy — it must add the per-call usage log and
the workers' registered output ceiling — and `--dry` proves it emits the same trajectory as the frozen
`run_exp012.run_solo` on every branch that function can execute, with the ONE declared delta asserted
in both directions (see `solo_equivalence_check`).

THE ONE INHERITED DEFECT THIS FILE MUST NOT RE-INTRODUCE (amendment-001 section 1, measured
2026-09-16 at $0.00). The frozen verdict guard `run_exp011.VERDICT_TOKEN` is namespace-scoped
(`\\bJ01A\\d-(?:PASS|FAIL)\\b`); the F-01 family's frozen checker prints `F01-PASS` / `F01-FAIL <ids>`.
Pushed through the frozen guard, a rendered F-01 FAIL reads as NO TOKEN — i.e. CRASHED / void evidence.
`run_exp014.run_solo_013` sets `checker.verdict_marker` from `E.verdict_token`, and
`derive_record_014` reads it back through `E.checker_state`, so reusing EXP-014's recording path
unchanged would record EVERY paid EXP-015 draw as CRASHED, all-FALSE vectors, `failure_mode` None —
and A-0 could never admit a cell. This runner therefore carries `diag_exp015`'s reader (F-01 namespace
first) at both named call sites: `run_solo_015`'s marker and `checker_state_015`, used by
`derive_record_015`. `--dry` proves the repair bites in BOTH directions: the same rendered
`F01-FAIL`/exit-1 slot reads `FAIL` through this runner's reader and `CRASHED` through the frozen
guard, and a scripted world with the F-01 pattern removed reads `CRASHED` again (the negative control
amendment-001 section 2 demands).

WHAT IS RECORDED AT THE RECORDING SITE (brief sections 5.5, 5.6, 6.4). Per arm: the property vector
and failure mode re-derived from the files the arm itself emitted; per-call completion tokens; the
itemised UNEMITTED events; duplication PER ROUND by one definition on every arm; and the reading SET —
each property sampled k = 3 times offline ($0.00), with the record storing the reading set, the modal
reading (which IS the recorded vector) and the disagreement rate (H-4e-prime).

BUDGET / HYGIENE. Frozen `xiaomi/mimo-v2.5` (AGENTS.md roster; the roster binds the workers and the
recorder, not Hermes Echo). Redacted rules (`FAILURE.md` and `check/` withheld). /tmp worktrees, cwd
outside frozen trees, 40 calls / $8 per run, the 300 s per-call timeout unchanged, the workers' 4000
on every worker arm and the recorder's own 6000 on every recorder call, and the pre-registered
stop-line $2.80, refused when reached. One counter file per (arm, instance): a resumed tick never
re-spends a completed run. Every paid attempt is announced in an append-only spend ledger
(`experiments/EXP-015/spend_ledger.jsonl`) BEFORE the lane key is read and closed when its record
lands; an announced attempt that never closed blocks further live runs until its cost is recorded
explicitly. Nothing in EXP-007...014 is touched, re-run or re-scored.

Usage:
  python3 scripts/run_exp015.py --status                 # instances present, recorder phase, spend, next
  python3 scripts/run_exp015.py --spend                  # the spend ledger (recorded/reconciled)
  python3 scripts/run_exp015.py --reconcile-spend 0.0038 --note "<what happened>"
  python3 scripts/run_exp015.py --dry                    # ZERO live calls: the whole record path
  python3 scripts/run_exp015.py --token-control          # ZERO live calls: the F-01 reader, both ways
  python3 scripts/run_exp015.py --dispatch-check         # ZERO live calls: the arm/phase rule
  python3 scripts/run_exp015.py --react-check            # ZERO live calls: the colony geometry rule
  python3 scripts/run_exp015.py --record-check           # ZERO live calls: the RECORDER protocol
  python3 scripts/run_exp015.py --instrument-check       # ZERO live calls: the E1 readout (per cell)
  python3 scripts/run_exp015.py --admission              # ZERO live calls: A-0 per cell
  python3 scripts/run_exp015.py --instrument             # ZERO live calls: E1 per cell (exit 5 if unmet)
  python3 scripts/run_exp015.py --re-derive R3 x-02      # ZERO live calls: re-read a trajectory whose
                                                         # run died mid-recording
  python3 scripts/run_exp015.py --re-read C1_field x-03  # ZERO live calls: re-take the recording
                                                         # site's reading of a run that DID render
  python3 scripts/run_exp015.py --retry R4 x-05          # LIVE, billed: a recorded retry of a
                                                         # host-casualty run that rendered no verdict
  python3 scripts/run_exp015.py recorder x-01            # LIVE, billed: the recorder phase for x-01
  python3 scripts/run_exp015.py A0_cold x-01             # one live run (kernel PROVEN + --dry first)
  python3 scripts/run_exp015.py R4 y-09                  # ...
  python3 scripts/run_exp015.py --score                  # trajectories + recorder store -> results.json
"""
from __future__ import annotations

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
import run_exp012 as B      # noqa: E402  the frozen colony producer
import freeze_exp015 as FZ  # noqa: E402  the keeper of EXP-015's seal + copy manifest
import diag_exp015 as D     # noqa: E402  the replay instrument (H-4e-prime) + the F-01 reader
import provider_envelope_014 as PE  # noqa: E402  the provider-error-envelope casualty class

EXP = LAB / "experiments" / "EXP-015"
TASKS = EXP / "tasks"
TRAJ = EXP / "trajectories"
CTR = EXP / "counters"
PROBES = EXP / "probes"
RECORDER_DIR = EXP / "recorder"          # the recorder phase's own store (never a trajectory)
VOIDS = EXP / "voids"

LANE = E.LANE
MODEL = R.MODEL                        # xiaomi/mimo-v2.5 (frozen)
RUNNER_NAME = "Hermes Echo (live, scripts/run_exp015.py)"
TRAP_SENTINEL = E.TRAP_SENTINEL

FAMILY = "F-01"
ATTEMPT = FAMILY          # the producers' own name component; the UNIT OF ANALYSIS is the INSTANCE
SPEC_REL = "check/spec_f01.py"

CELLS = ("X_coupled", "Y_decoupled")            # a tuple: the ORDER is the gate's own
CELL_PREFIX = {"X_coupled": "x-", "Y_decoupled": "y-"}

COLD_ARM = "A0_cold"
FIELD = "C1_field"
CONTROL = "R3"
TREATMENT = "R4"
HOT_ARMS = (FIELD, CONTROL, TREATMENT)
COLONY_ARMS = HOT_ARMS
ARMS = (COLD_ARM,) + HOT_ARMS
KIND = {COLD_ARM: "solo", FIELD: "colony", CONTROL: "colony", TREATMENT: "colony"}
ARM_LABEL = {
    COLD_ARM: ("cold source (solo, no record, no hill; A-0 probe and the draw's rung-3 content "
               "source)"),
    FIELD: "colony 3W/3R on the seeded hill, no handed record (field reference)",
    CONTROL: "colony 3W/3R + the rung-3 record (control)",
    TREATMENT: "colony 3W/3R + the rung-4 conflict-bearing record (TREATMENT)",
}
FORM_LABEL = "rung-3 / rung-4 record (identical header; the blocks differ only in the coupling lines)"

BUDGET = {"max_tool_calls": 40, "max_cost_usd": 8.0}
CEILING = 4000                          # workers: HELD (brief section 3.1 I-1)
RECORDER_CEILING = 6000                 # the recorder role's own ceiling (I-1)
MAX_RECORDER_ATTEMPTS = 2               # I-2: ONE declared retry, never more
READING_SET_K = 3                       # H-4e-prime: k = 3 offline samples per property
STOP_LINE_USD = 2.80                    # brief section 9: the pre-registered stop-line
N_CELL = 15                             # brief section 8: the scored primary, PER CELL
PROBE_N = 5                             # brief section 7: each cell's first five instances

RECORDER_SEES = ("TASK.md", "REGIONS.json", "cold_emitted_artifact", "failing_property_ids",
                 "property_ids_names")
RECORDER_WITHHELD = ("check/", "FAILURE.md", "assertion_line", "cold_checker_output_tail")

DRY_RECEIPT = PROBES / "dry_verification_015.json"
SPEND_LEDGER = EXP / "spend_ledger.jsonl"
ADMISSION_RECEIPT = PROBES / "a0_admission_015.json"
E1_RECEIPT = PROBES / "phase_r_instrument_015.json"
RESULTS = EXP / "results.json"
TEMPLATE = EXP / "results.template_015.json"

REACT_MAX_ROUNDS = B.REACT_MAX_ROUNDS      # 2 (EXP-012's registered reactivation bound)
REACT_DECAY = B.REACT_DECAY

REC_FIELDS = ("checker_state", "checker_token", "checker_exit", "success", "conversion",
              # `failure_mode` is checked by the gate by PRESENCE rather than membership (null is
              # legal on PASS/CRASHED), so the record must carry it even though the gate's own tuple
              # leaves it out; the dry's gate-agreement check counts it as a declared extra.
              "failure_mode",
              "recorded_exit", "recorded_vector", "replayed_exit", "replayed_vector", "cost_usd",
              "tool_calls", "rounds", "wall_clock_s", "useful_artifacts_per_s",
              "reasoning_coverage", "duplication", "duplication_per_round",
              "unsupported_completions", "diversity", "unemitted_claims", "unemitted_reclaims",
              "completion_tokens", "output_ceiling_tokens", "unemitted_events",
              "recorded_reading_sets", "reading_disagreement_rate", "reading_set_samples")


# ---------------------------------------------------------------- small helpers ---

def _read_json(p):
    return json.loads(Path(p).read_text())


def _write_json(p, obj):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, indent=1, sort_keys=False) + "\n")


def sha256_text(text):
    return "sha256:" + hashlib.sha256(text.encode()).hexdigest()


def _gate_module():
    """The pre-registered gate, loaded by path (never edited, never re-implemented)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("benchmark_gate_015",
                                                  EXP / "benchmark_gate_015.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


G = _gate_module()

# The instance universe is the SEALED SNAPSHOT SET (the gate's own derivation over the seal, never a
# hardcoded list): a family that changed under us would have to change both files at once.
INSTANCES = {cell: list(G.SEALED_INSTANCES[cell]) for cell in CELLS}
INSTANCE_CELL = dict(G.INSTANCE_CELL)
ALL_INSTANCES = [iid for cell in CELLS for iid in INSTANCES[cell]]
PROBE_INSTANCES = {cell: INSTANCES[cell][:PROBE_N] for cell in CELLS}
PRIMARY_INSTANCE = INSTANCES[CELLS[0]][0]
CORE_PROPERTY = G.core_property()
MIRROR_PROPERTY = G.mirror_property()


def task_src_of(iid):
    return TASKS / FAMILY / iid


def frozen_task_src():
    """The representative sealed instance (prompt/template fixtures only — never a scored draw)."""
    return task_src_of(PRIMARY_INSTANCE)


def traj_name(arm, iid):
    return f"{arm}-{iid}-{ATTEMPT}-mimo-v2.5.json"


def traj_path(arm, iid):
    return TRAJ / traj_name(arm, iid)


def counter_path(arm, iid):
    return CTR / f"{arm}-{iid}.json"


def raw_traj_path(arm, iid):
    return TRAJ / traj_name(arm, iid)


def have_traj(arm, iid):
    return traj_path(arm, iid).exists()


def load_traj(arm, iid):
    return _read_json(traj_path(arm, iid))


def traj_ref(arm, iid):
    p = traj_path(arm, iid)
    return {"file": p.name, "sha256": "sha256:" + hashlib.sha256(p.read_bytes()).hexdigest()}


def _file_ref(path, arm, iid):
    p = Path(path)
    return {"file": p.name, "sha256": "sha256:" + hashlib.sha256(p.read_bytes()).hexdigest(),
            "arm": arm, "instance": iid}


def cell_instances(iid):
    cell = INSTANCE_CELL.get(iid)
    if cell is None:
        raise SystemExit(f"unknown instance {iid!r} — the sealed family is "
                         f"{[i for c in CELLS for i in INSTANCES[c]]}")
    return cell


def admission_state():
    """(per-cell admitted dict or None, detail) from the A-0 receipt (never asserted in code)."""
    if not ADMISSION_RECEIPT.exists():
        return None, "no A-0 admission verdict recorded (run --admission after each cell's first 5)"
    a = _read_json(ADMISSION_RECEIPT)
    cells = a.get("cells") or {}
    return ({c: bool((cells.get(c) or {}).get("admitted")) for c in CELLS},
            a.get("detail", ""))


def cell_admitted(cell):
    adm, _detail = admission_state()
    return None if adm is None else bool(adm.get(cell))


def instances_done(arm):
    return [iid for iid in ALL_INSTANCES if have_traj(arm, iid)]


EMPTY_RECORD_HASH = sha256_text("")        # the empty rung-3 block's hash is stable by design


# ---------------------------------------------------------------- the spend ledger ---
# A paid attempt that dies before writing a trajectory leaves no cost anywhere the stop-line can see.
# Every attempt is announced in an APPEND-ONLY ledger BEFORE the lane key is read and closed when its
# record lands; an announced attempt that never closed blocks further live runs until its cost is
# recorded explicitly. Nothing is ever folded into a trajectory's cost. `draw` carries the INSTANCE
# id (this experiment's draw label), so the key stays `(arm, draw, attempt, role)` as before.

def _ledger_append(entry):
    entry = dict(entry)
    entry.setdefault("at", R.now_iso())
    SPEND_LEDGER.parent.mkdir(parents=True, exist_ok=True)
    with SPEND_LEDGER.open("a") as fh:
        fh.write(json.dumps(entry, sort_keys=True) + "\n")
    return entry


class offline_ledger:
    """Point the append-only spend ledger at a throwaway file for $0.00 work.

    The lab's ledger is evidence about REAL runs; a stubbed fixture is not a run, and an offline check
    must not be able to write a line the stop-line would read. Restores the real path on exit and
    refuses if the restoration did not take.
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
    """Which ROLE an announcement or its closure belongs to: a worker attempt, or a recorder call."""
    return "recorder" if str(e.get("event") or "").startswith("recorder") else "arm"


def ledger_key(e):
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
        elif ev in ("attempt_finished", "recorder_finished"):
            # A recorder call is announced by `recorder_started` and CLOSED when the block is written;
            # the closure has to land HERE as well, or every completed recorder call would leave its
            # pair permanently "open" (EXP-014's live 2026-09-14T01:42Z defect).
            closed.add(key)
            recorded += float(e.get("cost_usd") or 0.0)
        elif ev == "reconciled":
            reconciled += float(e.get("cost_usd") or 0.0)
            for k in (e.get("resolves") or []):
                k = tuple(k)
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
    for iid in ALL_INSTANCES:
        for arm in ARMS:
            if not have_traj(arm, iid):
                continue
            t = load_traj(arm, iid)
            total += float((t.get("usage") or {}).get("cost")
                           or (t.get("usage_total") or {}).get("cost") or 0.0)
    return total


def record_cost_spend():
    """The sum of the recorded cost (`record_015.cost_usd`) plus the recorder line items."""
    total = 0.0
    for iid in ALL_INSTANCES:
        for arm in ARMS:
            if not have_traj(arm, iid):
                continue
            total += float((load_traj(arm, iid).get("record_015") or {}).get("cost_usd") or 0.0)
        r = load_recorder(iid) or {}
        total += float(r.get("cost_usd") or 0.0)
    return total


def cumulative_spend():
    """The number the stop-line reads: recorded + reconciled, from the ledger."""
    recorded, reconciled, open_, _detail = ledger_totals()
    if open_:
        raise SystemExit(
            f"REFUSING to compute spend: {len(open_)} announced attempt(s) never closed "
            f"{open_[:4]} — their cost is unknown until it is recorded explicitly:\n"
            f"  python3 scripts/run_exp015.py --reconcile-spend <usd> --note \"<what happened>\"")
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
            "  python3 scripts/run_exp015.py --reconcile-spend <usd> --note \"<what happened>\"\n"
            f"  ({detail})")
    return True


def reconcile_spend(usd, note):
    recorded, reconciled, open_, detail = ledger_totals()
    if not open_:
        print(f"nothing to reconcile ({detail})")
        return 0
    e = _ledger_append({"event": "reconciled", "cost_usd": round(float(usd), 6), "note": note,
                        "resolves": [list(k[:3]) for k in open_], "conservative": True})
    print(json.dumps({"reconciled_usd": e["cost_usd"], "attempts": [list(k) for k in open_],
                      "note": note, "now": {"recorded": round(recorded, 6),
                                            "reconciled": round(reconciled + e["cost_usd"], 6),
                                            "effective": round(recorded + reconciled
                                                               + e["cost_usd"], 6)}}, indent=1))
    return 0


# --------------------------------------------- the transport-casualty settlement ---
# A paid call that dies on the PROVIDER's transport settles its own announced pair at the crash site
# in the CONSERVATIVE direction: the completed calls' own recorded cost PLUS 2x the largest closure of
# the same role this ledger has ever recorded. A refusal (SystemExit), a local defect or an assertion
# keeps its pair OPEN and blocks the next live run — that is the discipline working, not a casualty.
CASUALTY_FACTOR = 2.0


def transport_casualty(exc):
    """Is this exception the PROVIDER's transport, or something the runner must NOT settle?"""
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
    whose own cost died with its process."""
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
    print(f"TRANSPORT CASUALTY {arm} {draw} attempt {attempt}: {type(exc).__name__}: {exc} — the "
          f"announced pair is CLOSED at ${entry['cost_usd']:.6f} (partial ${entry['partial_usd']:.6f} "
          f"+ bound ${bound:.6f}); the in-flight call's own cost is unknowable and this instance stays "
          "resumable.", flush=True)
    return entry


def spend_report():
    recorded, reconciled, open_, detail = ledger_totals()
    traj = trajectory_spend()
    rec_cost = record_cost_spend()
    casualties = sum(float(e.get("cost_usd") or 0.0) for e in spend_ledger() if e.get("casualty"))
    n_fin = sum(1 for e in spend_ledger() if e.get("event") in ("attempt_finished",
                                                               "recorder_finished"))
    print(f"EXP-015 spend — stop-line ${STOP_LINE_USD:.2f} (brief section 9)")
    print(f"  {detail}")
    print(f"  completed records report ${rec_cost:.6f} (record_015.cost_usd + the recorder line item); "
          f"raw usage.cost sums to ${traj:.6f}")
    try:
        eff = cumulative_spend()
        print(f"  effective spend ${eff:.6f} -> {eff / STOP_LINE_USD:.2%} of the stop-line")
    except SystemExit as exc:
        print(f"  effective spend: NOT COMPUTABLE while an attempt is unreconciled — {exc}")
    if spend_ledger() and abs(rec_cost - (recorded - casualties)) > 1e-6 * max(1, n_fin + 1):
        print(f"  ! the ledger's recorded sum (${recorded:.6f}) disagrees with the records' own "
              f"reported cost (${rec_cost:.6f}) — one of the two is wrong and the next tick must say "
              "which")
    for e in spend_ledger():
        if e.get("event") == "reconciled":
            print(f"  reconciled line {e['_line']}: ${e.get('cost_usd')} — {e.get('note')}")
        elif e.get("casualty"):
            print(f"  casualty line {e['_line']}: ${e.get('cost_usd')} (partial "
                  f"${e.get('partial_usd')} + bound ${e.get('bound_usd')}; {e.get('bound_basis')}) — "
                  f"{e.get('arm')} {e.get('draw')} attempt {e.get('attempt')} {e.get('event')}: "
                  f"{e.get('exception')}")
    return 0


# ------------------------------------------------- the per-call usage instrument ---

class _CallLog:
    """One entry per provider call, in order — including the colony's repair calls, which the frozen
    producers bill but do not store per call. The frozen files are never edited; only the runtime
    attribute moves, and it is restored on exit."""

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
    """The per-call completion tokens, or a REFUSAL (a zero would be evidence the provider did not
    give; §5.6's reliability endpoint cannot be measured from a guess)."""
    ct = [int(e.get("completion_tokens") or 0) for e in (call_log or [])]
    if not ct or any(c <= 0 for c in ct):
        raise SystemExit(
            f"REFUSING to record {where}: the lane reported no positive completion-token count for "
            f"{ct.count(0)} of {len(ct)} call(s) — brief section 5.6's reliability endpoint cannot be "
            "measured from this run. Nothing was recorded; the instance stays resumable and this "
            "attempt's cost must be reconciled before the next live run.")
    return ct


# --------------------------------------------------------------- the seed hill ---

def seed_hill_015(iid, cold_content, regions, task_src):
    """The hill for an instance's colony runs, built from run 0's recorded outcome by frozen physics.

    Brief section 4.2: each region the cold source worked carries an `inhibit` trail derived from that
    run's own recorded failure; no `attract` trails; the cold source's emitted file bodies carried as
    READ-ONLY artifacts (recorded, never applied). Identical for all three colony arms of an instance
    and built by the same rule in both cells, so the cell — not the hill — is the new variable.
    """
    written = B.cold_emitted_files(cold_content, regions, task_src)
    region_of = {E.file_of(r): r["label"] for r in regions}
    trails = [{"region": region_of[f], "kind": "inhibit", "strength": R.INHIBIT_STRENGTH,
               "evidence": f"{COLD_ARM}-{iid}", "round": 0, "inherited": True,
               "from": f"{COLD_ARM}-{FAMILY}/{iid}"}
              for f in sorted(written) if f in region_of]
    assert not any(t["kind"] == "attract" for t in trails), "the cold source passed nothing"
    return {"regions": [{"label": r["label"], "skill_tag": r["skill_tag"],
                         "pressure": r["pressure_seed"], "status": "open", "claimed_by": None}
                        for r in regions],
            "trails": trails,
            "artifacts": {f: {"body": b, "read_only": True} for f, b in sorted(written.items())},
            "seed": {"from": f"{COLD_ARM}-{iid}", "rule": "brief section 4.2",
                     "attract_trails": 0, "inhibit_trails": len(trails)}}


def assert_seed_identical(iid):
    """The three colony arms must have been seeded byte-identically (brief sections 4.1/4.2)."""
    seed = {}
    for arm in COLONY_ARMS:
        if not have_traj(arm, iid):
            continue
        seed[arm] = (load_traj(arm, iid).get("exp015") or {}).get("seeded_hill")
    if len(seed) == 3:
        vals = list(seed.values())
        if any(v != vals[0] for v in vals[1:]):
            raise RuntimeError(f"{iid}: the three colony arms were seeded differently — the handed "
                               "block cannot be the only difference")


# ---------------------------------------------------- the blocks (rungs 3 and 4) ---

def blocks_from_cold(cold_rec, props):
    """(applicable, property ids, assertion) extracted from THIS instance's cold source only."""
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
        "FAILING REQUIREMENT (extracted from this draw's cold source — its own checker run on this "
        "same snapshot; nothing authored):\n"
        f"PROPERTY: {'; '.join(props_ids)}\nASSERTION: {assertion}", "the rung-3 block")


def assemble_rung4(rung3, recorder):
    """R3 plus the coupling lines — additive, coupling-only (brief section 3, gate clause H-4g).

    An unparseable recorder reply hands the rung-3 content only (the draw is reported
    intention-to-treat; the block is never silently re-authored)."""
    if not rung3:
        return ""
    if not recorder or not recorder.get("parsed") or not recorder.get("causal_hypothesis"):
        return rung3
    cp = recorder.get("coupled_property")
    return E.check_no_trap(
        rung3 + f"\nCOUPLING: {recorder['causal_hypothesis']}\n"
                f"COUPLED_PROPERTY: {cp or 'null'}", "the rung-4 block")


def handed_record(iid, rung3, rung4, applicable, props_ids, assertion, handed_block, checker_exit):
    """The record dict the frozen colony producer reads (`form_label` + `payload_text`)."""
    h = sha256_text(handed_block)
    return {"task": iid, "family": "debug", "source": f"{COLD_ARM}-{iid}",
            "form": ("R4" if handed_block == rung4 and rung4 != rung3 else "R3"),
            "form_label": FORM_LABEL,
            "rho": {"applicable": applicable, "properties": list(props_ids), "assertion": assertion,
                    "sentinel_absent": True, "handed_record_hash": h},
            "rho_property": (props_ids[0] if props_ids else None),
            "rho_properties": list(props_ids), "rho_assertion": assertion,
            "checker_exit": checker_exit, "payload_text": handed_block,
            "payload_chars": len(handed_block), "artifact_chars": 0, "emitted_files": {},
            "handed_record_hash": h}


# -------------------------------------------------- the recorder phase (delivery) ---

def recorder_prompt(cold_traj, task_src, props, regions):
    """(system, user, seen) — the brief section 3.2 window, nothing wider; I-3's prompt shape.

    Seen: TASK.md (trap bullet redacted), REGIONS.json, the cold source's emitted artifact, the
    failing property ids, and the five property ids (names only). Withheld: check/, FAILURE.md, the
    assertion line, the cold checker output tail. The object comes FIRST and trailing prose is
    permitted (I-3): EXP-013's `EXACTLY ONE JSON object and nothing else` demand made a reasoning
    model suppress its reasoning, and nine of its seventeen calls emitted nothing at all.
    """
    task_md = R.redact_trap((task_src / "TASK.md").read_text())
    regions_txt = (task_src / "REGIONS.json").read_text()
    cov = cold_traj["record_015"]
    vec = cov["recorded_vector"]
    failing = [f"{SPEC_REL}::{p}" for p in props if not vec[p]]
    all_ids = [f"{SPEC_REL}::{p}" for p in props]
    emitted = B.cold_emitted_files(cold_traj.get("content") or "", regions, task_src)
    emitted_txt = "".join(f"\n===== {f} =====\n{b}\n" for f, b in sorted(emitted.items()))
    system = ("You are a debugging-coupling analyst in a research lab. You are shown a task brief, "
              "the file regions it targets, a working artifact from an earlier attempt, the ids of "
              "the checks that FAILED, and the ids of all checks. You do NOT see the checker, the "
              "failure description, or any assertion output. Reply with the JSON object FIRST, then "
              "any other text you wish. The object has exactly these two fields:\n"
              "{\"causal_hypothesis\": \"<at most 60 words: the mechanism by which the failing "
              "behaviour is coupled to another of the artifact's own guarantees>\", "
              "\"coupled_property\": \"<the id of the OTHER check from the list that the coupling "
              "implicates, or null>\"}")
    user = (f"Task brief:\n{task_md}\n\nRegions:\n{regions_txt}\n\n"
            f"The earlier attempt's emitted artifact:{emitted_txt}\n\n"
            f"FAILED check ids:\n" + ("\n".join(failing) if failing else "(none)") + "\n\n"
            f"All check ids:\n" + "\n".join(all_ids) + "\n\n"
            "Name the coupling between the failed check and another of the artifact's guarantees. "
            "Put the JSON object first; any explanation may follow it.")
    return system, user, list(RECORDER_SEES)


def json_object_candidates(text):
    """Every balanced-brace candidate substring in `text`, in order (I-3's non-greedy scan)."""
    out = []
    start = (text or "").find("{")
    while start != -1:
        depth, in_str, esc, closed = 0, False, False, None
        for i in range(start, len(text)):
            ch = text[i]
            if in_str:
                if esc:
                    esc = False
                elif ch == "\\":
                    esc = True
                elif ch == '"':
                    in_str = False
                continue
            if ch == '"':
                in_str = True
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    closed = i
                    break
        if closed is not None:
            out.append(text[start:closed + 1])
            start = text.find("{", closed + 1)
        else:
            start = text.find("{", start + 1)
    return out


def first_json_object(text):
    """The FIRST candidate that parses as a JSON OBJECT, or None (a brace pair in prose is skipped)."""
    for cand in json_object_candidates(text):
        try:
            obj = json.loads(cand)
        except Exception:                                     # noqa: BLE001 (a candidate is skipped)
            continue
        if isinstance(obj, dict):
            return cand
    return None


def classify_recorder_failure(parsed, content, completion_tokens):
    """The failure class of ONE failed recorder call (brief section 3.1 I-1)."""
    if parsed:
        return None
    txt = (content or "").strip()
    if int(completion_tokens or 0) >= RECORDER_CEILING:
        return "ceiling_bound"
    if not txt or not json_object_candidates(txt):
        return "no_json"
    if first_json_object(txt) is None:
        return "bad_json"
    return "missing_field"


def parse_recorder_reply(reply, applicable, props):
    """(parsed, hypothesis, coupled_property, raw_coupled, note) — strict, never guessed."""
    text = (reply or "").strip()
    raw_obj = first_json_object(text)
    if raw_obj is None:
        note = ("no JSON object in the reply" if not json_object_candidates(text)
                else "no candidate in the reply parses as a JSON object")
        return False, None, None, None, note
    obj = json.loads(raw_obj)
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
        cp = None            # nothing to couple against on a non-PROPERTY draw
    return True, hyp.strip(), cp, raw, "parsed"


def recorder_dose(parsed, cp, applicable, violated):
    """The dose variable, exactly as brief section 3.2 / the gate's `dose_from_text` derive it (C-2):
    `coupled` = a parsed emission naming a valid property id that is NOT the violated one;
    `uncoupled` = null, OR the violated property itself; `null_dose` = no parsed emission at all."""
    if not parsed:
        return "null_dose"
    if cp is not None and applicable and cp not in violated:
        return "coupled"
    return "uncoupled"


def recorder_path(iid):
    return RECORDER_DIR / f"{iid}.json"


def store_recorder(iid, block, root=None):
    """Persist ONE instance's recorder block in the recorder store (never inside a trajectory)."""
    root = Path(root or RECORDER_DIR)
    root.mkdir(parents=True, exist_ok=True)
    fp = root / f"{iid}.json"
    _write_json(fp, {"instance": iid, "cell": INSTANCE_CELL.get(iid), "family": FAMILY,
                     "at": R.now_iso(), "model": MODEL, "lane": LANE,
                     "output_ceiling_tokens": RECORDER_CEILING, "recorder": block})
    return fp


def load_recorder(iid, root=None):
    fp = Path(root or RECORDER_DIR) / f"{iid}.json"
    if not fp.exists():
        return None
    return (_read_json(fp) or {}).get("recorder")


def run_recorder(iid, cold_traj, task_src, props, key, keyname, attempt=1, root=None, store=True):
    """The recorder phase for ONE instance: up to two calls (I-2), each priced, classed and recorded.

    The FIRST parsed emission is the one handed over; the retry is spent ONLY when the first attempt
    failed to parse, so `delivered_by` is `first`, `retry` or null, and BOTH calls are counted and
    priced. `attempt` is the recorder PHASE's own attempt ordinal: a re-announced recorder (a phase
    retried after its first attempt died) must not collide with the already-closed ledger key of the
    first one. A provider transport death closes its own pair at the crash site; anything else
    re-raises with the pair OPEN, because the guard must still stop the factory.
    """
    regions = E.regions_of(task_src)
    cov = cold_traj["record_015"]
    applicable = cov["failure_mode"] == "PROPERTY"
    violated = [f"{SPEC_REL}::{p}" for p in props if not cov["recorded_vector"][p]]
    system, user, seen = recorder_prompt(cold_traj, task_src, props, regions)
    attempt = int(attempt)
    _ledger_append({"event": "recorder_started", "arm": "recorder", "draw": iid,
                    "attempt": attempt, "model": MODEL, "lane": LANE, "family": FAMILY,
                    "instance": iid})
    t0 = time.monotonic()
    attempts, emissions, call_log = [], [], []
    for call_n in range(1, MAX_RECORDER_ATTEMPTS + 1):
        cl = _CallLog()
        c1 = time.monotonic()
        try:
            with cl:
                content, reasoning, usage, n = R.call_model(key, system, user,
                                                            max_tokens=RECORDER_CEILING)
        except BaseException as exc:
            if transport_casualty(exc) or PE.provider_casualty(exc):
                close_transport_casualty(
                    "recorder_finished", "recorder", iid, attempt,
                    sum(float(e["cost_usd"]) for e in call_log + cl.entries), exc)
            raise
        latency = round(time.monotonic() - c1, 3)
        call_log.extend(cl.entries)
        parsed, hyp, cp, raw_cp, note = parse_recorder_reply(content, applicable, props)
        ct = completion_token_readings(cl.entries, f"the recorder on {iid} (call {call_n})")
        fc = classify_recorder_failure(parsed, content, ct[0] if ct else 0)
        attempts.append({"call": call_n, "parsed": bool(parsed), "failure_class": fc,
                         "completion_tokens": ct[0], "latency_s": latency,
                         "cost_usd": round(sum(float(e["cost_usd"]) for e in cl.entries), 6),
                         "provider_calls": sum(int(e.get("provider_calls") or 1)
                                               for e in cl.entries)})
        emissions.append({"call": call_n, "parsed": bool(parsed), "hyp": hyp, "cp": cp,
                          "raw_coupled_property": raw_cp, "note": note,
                          "content": (content or ""), "reasoning_chars": len(reasoning or "")})
        print(f"RECORDER {iid} call {call_n}: parsed={parsed} class={fc} "
              f"cost=${attempts[-1]['cost_usd']:.6f} tokens={ct[0]} ({note})", flush=True)
        if parsed:
            break
    wall = round(time.monotonic() - t0, 3)
    ok = next((e for e in emissions if e["parsed"]), None)
    first = attempts[0]
    delivered_by = ("first" if first["parsed"] else ("retry" if ok else None))
    last = emissions[-1]
    block = {"invoked": True, "parsed": bool(ok), "rung4_recorder_failed": (ok is None),
             "delivered_by": delivered_by,
             "causal_hypothesis": (ok["hyp"] if ok else None),
             "coupled_property": (ok["cp"] if ok else None),
             "dose": recorder_dose(ok is not None, (ok["cp"] if ok else None), applicable, violated),
             "source_visibility": {"seen": list(seen), "withheld": list(RECORDER_WITHHELD)},
             "attempts": attempts,
             # both calls are priced and both appear in every cost reading (I-2); the two sums below
             # are the SAME expressions the gate re-derives from `attempts`
             "cost_usd": sum(a["cost_usd"] for a in attempts),
             "latency_s": sum(a["latency_s"] for a in attempts),
             "tool_calls": len(attempts),
             "completion_tokens": [a["completion_tokens"] for a in attempts],
             "output_ceiling_tokens": RECORDER_CEILING,
             # extra readings: the evidence this block is a reading OF, never a replacement for it
             "wall_clock_s": wall, "raw_reply": (last["content"] or "")[:2000],
             "raw_coupled_property": last["raw_coupled_property"], "parse_note": last["note"],
             "first_attempt_parsed": bool(first["parsed"]),
             "failure_classes": [a["failure_class"] for a in attempts],
             "reasoning_chars": last["reasoning_chars"],
             "provider_calls": sum(a["provider_calls"] for a in attempts),
             "task_md_redacted": True, "applicable": applicable, "violated_properties": violated,
             "retry_declared": MAX_RECORDER_ATTEMPTS - 1, "max_tokens": RECORDER_CEILING,
             "model": MODEL}
    _ledger_append({"event": "recorder_finished", "arm": "recorder", "draw": iid,
                    "attempt": attempt, "cost_usd": block["cost_usd"],
                    "parsed": bool(ok), "dose": block["dose"],
                    "completion_tokens": block["completion_tokens"],
                    "failure_classes": block["failure_classes"], "max_tokens": RECORDER_CEILING})
    if store:
        store_recorder(iid, block, root)
    return block


# ------------------------------------------------------------ the solo producer ---

def run_solo_015(iid, arm, key, keyname, task_src, record, traj_dir=None, runner_name=None,
                 label=None):
    """The solo producer: `run_exp012.run_solo`'s loop with TWO declared additions.

    (1) `max_tokens=CEILING` — the workers' registered per-call ceiling (4000), which the frozen
    EXP-012 solo path does not pass. (2) the per-call usage log is captured by `_CallLog` on the
    recording side, not here. AND the one carried instrument delta (amendment-001 section 1): the
    verdict token is read through `diag_exp015`'s F-01-scoped reader, because the frozen
    `E.verdict_token` reads a rendered `F01-FAIL` as NO TOKEN and would record this draw as void.
    `--dry`'s equivalence check proves the copy is field-for-field the frozen producer plus those
    declared differences.
    """
    _T0 = time.time()
    regions = E.regions_of(task_src)
    task_md = R.redact_trap((task_src / "TASK.md").read_text())
    files_txt = ""
    for r in regions:
        fname = E.file_of(r)
        files_txt += f"\n===== {fname} =====\n{(task_src / fname).read_text()}\n"
    prior_block = (E._hot_header(record["form_label"], iid) + record["payload_text"]
                   if record else "")
    system = ("You are a sovereign debugging worker. Fix ALL bugs described. "
              "Output the COMPLETE fixed content of every file under app/ that needs "
              "a change, each as:\n### FILE: app/<name>.py\n```python\n<full file content>\n```\n"
              "Do not edit tests/ or check/. No explanation outside the files except "
              "a 2-line summary after the blocks.")
    tmp = Path(tempfile.mkdtemp(prefix=f"exp015-{arm}-{iid}-"))
    workdir = tmp / iid
    shutil.copytree(task_src, workdir)
    calls, usages, contents, reasonings = 0, [], [], []
    run_tag = f"{iid}-{ATTEMPT}"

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
    tok = D.verdict_token(out)          # EXP-015's reader: F-01 namespace first (amendment-001 §1)
    if tok is None:
        print(f"WARNING {arm}-{iid}: the checker rendered NO verdict token (rc={rc}) — this record "
              "is void evidence, not a FAIL (brief section 5).", flush=True)
    traj = {"arm": arm, "arm_kind": "solo-redacted",
            "arm_label": (label or B.solo_label(ATTEMPT, record)),
            "task": run_tag, "model": MODEL, "lane": LANE, "key_env": keyname,
            "date": str(date.today()), "runner": runner_name or RUNNER_NAME,
            "budget": {"max_tool_calls": BUDGET["max_tool_calls"],
                       "max_cost_usd": BUDGET["max_cost_usd"]},
            "hill_start": B.solo_hill_start(ATTEMPT, record),
            "handed_record": (None if record is None else E.handed_meta(record)),
            "usage": {"total_tokens": R.tokens_of(usages), "cost": R.cost_of(usages),
                      "model_calls": calls},
            "reasoning": "\n\n===== NEXT ATTEMPT =====\n\n".join(reasonings),
            "content": "\n\n===== NEXT ATTEMPT =====\n\n".join(contents),
            "checker": {"exit_code": rc, "verdict_marker": tok, "output_tail": out[-500:]}}
    out_dir = Path(traj_dir or TRAJ)
    out_dir.mkdir(parents=True, exist_ok=True)
    traj["amendment"] = "EXP-015/AMEND-001"
    traj["probe_replicate_suffix"] = ""          # frozen parity (the frozen producer writes it)
    traj["max_tokens_per_call"] = CEILING
    traj["wall_clock_s"] = round(time.time() - _T0, 2)
    outp = out_dir / traj_name(arm, iid)
    outp.write_text(json.dumps(traj, indent=1))
    print(f"SAVED {outp} calls={calls} cost={R.cost_of(usages):.6f} "
          f"tokens={R.tokens_of(usages)} rc={rc} reasoning_chars={sum(map(len, reasonings))}",
          flush=True)
    return rc


# ------------------------------------------- the copy's faithfulness, proven offline ---

_STUB_USAGE = {"cost": 0.001, "total_tokens": 123, "completion_tokens": 30}


def _stub_call(key, system, user, max_tokens=4000):
    """A deterministic stand-in for the lane: no key, no network, one parseable emission.

    The emission names the file(s) the prompt itself showed and APPENDS a marker line to the body it
    was shown, so the frozen checker renders a PROPERTY-level FAIL (a collection error would exercise
    less of the path).
    """
    m = re.search(r"Your file:\s*(\S+)", user or "")
    if m:                                     # a colony worker: exactly its own file
        fname = m.group(1)
        c = re.search(r"Current content:\n```python\n(.*?)```", user or "", re.DOTALL)
        emits = [(fname, c.group(1) if c else "VALUE = 0\n")]
    else:                                     # the solo prompt: every region block it was shown
        emits = re.findall(r"=====\s*(\S+)\s*=====\n(.*?)(?=\n=====|\Z)", user or "", re.DOTALL)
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
    """The recorder protocol's stand-in: a strict two-field JSON object naming the mirror.

    It ASSERTS the ceiling it was called at: the fixture path is where I-1 can be checked for
    nothing, and a recorder that silently called at some other cap would be a drift the live path
    would inherit.
    """
    assert max_tokens == RECORDER_CEILING, (
        f"the recorder fixture was called at {max_tokens} tokens/call; the registered recorder "
        f"ceiling is {RECORDER_CEILING}")
    _stub_recorder_call.calls.append(1)
    props = D.properties(frozen_task_src())
    mirror = MIRROR_PROPERTY
    return (json.dumps({"causal_hypothesis":
                        "the commit path swallows the persistent refusal before the journal "
                        "records it, so the bounded surfacing never happens",
                        "coupled_property": f"{SPEC_REL}::{mirror}"}),
            "stub recorder reasoning", {"cost": 0.0005, "total_tokens": 200,
                                        "completion_tokens": 40}, 1)


_stub_recorder_call.calls = []


def _stub_checker(workdir):                    # noqa: ARG001 (deterministic, documented)
    """A DETERMINISTIC checker reading for the offline comparison.

    What is compared is the two producers' prompt, loop chain and trajectory schema; the frozen
    checker's own `output_tail` is a window of a non-deterministically ordered one-liner, so comparing
    it would compare window noise. The real checker's behaviour on this family is covered by the dry's
    frozen-FAIL check and by the seal.
    """
    return 1, ("F01-FAIL FAILED check/spec_f01.py::test_iii_transient_refusal_still_commits_once"
               " - AssertionError: equivalence fixture\nSUMMARY: 1 failed in 0.1s")


def _norm_checker(tr):
    """The checker reading as PHYSICS: exit code and the failing node SET."""
    ck = dict(tr.get("checker") or {})
    ck.pop("verdict_marker", None)
    tail = ck.pop("output_tail", "") or ""
    ck["nodes"] = sorted(set(re.findall(r"(test_[a-z_]+)", tail)))
    return ck


def solo_equivalence_check(bench_iid=None):
    """PROVE `run_solo_015` is the frozen solo producer plus its declared differences.

    With the model stubbed (no lane key, no network, $0.00) the copy and `run_exp012.run_solo` must
    emit the same trajectory on every field the frozen function writes, except the declared additions
    (`max_tokens_per_call`, the amendment label) — AND the declared instrument delta must bite in BOTH
    directions: the same rendered `F01-FAIL` slot must read `FAIL` through this runner's reader and NO
    TOKEN through the frozen one. A copy that agrees on everything would mean the F-01 namespace
    problem this file exists to carry is not being carried.
    """
    problems = []
    iid = bench_iid or PRIMARY_INSTANCE
    task_src = task_src_of(iid)
    saved = R.call_model
    saved_ck = (globals()["run_checker"], B.run_checker)
    mine = Path(tempfile.mkdtemp(prefix="exp015-eq-solo-copy-"))
    frozen = Path(tempfile.mkdtemp(prefix="exp015-eq-solo-frozen-"))
    try:
        R.call_model = _stub_call
        globals()["run_checker"] = _stub_checker
        B.run_checker = _stub_checker
        _stub_call.calls = []
        rc_mine = run_solo_015(iid, COLD_ARM, "dry-stub-key", "dry-stub", task_src, None,
                               traj_dir=mine, runner_name=RUNNER_NAME)
        my_traj = _read_json(mine / traj_name(COLD_ARM, iid))
        my_calls = list(_stub_call.calls)
        _stub_call.calls = []
        rc_frozen = B.run_solo(iid, ATTEMPT, COLD_ARM, "dry-stub-key", "dry-stub", task_src, None,
                               runner_name=RUNNER_NAME, traj_dir=frozen)
        frozen_traj = _read_json(frozen / traj_name(COLD_ARM, iid))
        frozen_calls = list(_stub_call.calls)
    finally:
        R.call_model = saved
        globals()["run_checker"], B.run_checker = saved_ck
        shutil.rmtree(mine, ignore_errors=True)
        shutil.rmtree(frozen, ignore_errors=True)

    extra = sorted(set(my_traj) - set(frozen_traj))
    declared_extra = ["max_tokens_per_call"]
    declared_value_diff = ["amendment"]
    if extra != declared_extra:
        problems.append(f"the solo copy writes keys the frozen producer does not, beyond the declared "
                        f"additions {declared_extra}: {extra}")
    fa, fm = B._scrub(B._norm(frozen_traj)), B._scrub(B._norm(my_traj))
    ck_frozen, ck_mine = _norm_checker(fa), _norm_checker(fm)
    fa["checker"] = fm["checker"] = None
    diffs = [k for k in sorted(set(fa) | set(fm))
             if fa.get(k) != fm.get(k) and k not in declared_extra + declared_value_diff]
    if ck_frozen != ck_mine:
        problems.append(f"the solo copy's checker reading differs from the frozen producer's: "
                        f"{ck_frozen} vs {ck_mine}")
    if diffs:
        problems.append(f"the solo copy differs from the frozen producer on {diffs}")
    if frozen_calls != my_calls:
        problems.append(f"the two solo producers sent different call sequences: {frozen_calls} vs "
                        f"{my_calls}")
    if rc_mine != rc_frozen:
        problems.append(f"the two solo producers returned different exits: {rc_mine} vs {rc_frozen}")
    # the declared delta, asserted in BOTH directions
    mine_marker = my_traj.get("checker", {}).get("verdict_marker")
    frozen_marker = frozen_traj.get("checker", {}).get("verdict_marker")
    if mine_marker != "F01-FAIL":
        problems.append(f"the solo copy recorded verdict_marker={mine_marker!r}, not the family's own "
                        "token — the F-01 reader is not wired into the producer")
    if frozen_marker is not None:
        problems.append(f"the frozen producer recorded verdict_marker={frozen_marker!r} on the same "
                        "rendered verdict — the namespace delta this runner carries is no longer real")
    print(f"  solo equivalence (cold source, stubbed): exit {rc_mine}/{rc_frozen}, fields compared "
          f"{len(set(fa) | set(fm))}, differences {diffs or 'none'}, declared additions {extra}; "
          f"verdict marker: copy {mine_marker!r} vs frozen {frozen_marker!r} (the declared delta)")
    if problems:
        print("SOLO EQUIVALENCE CHECK: FAILED")
        for p in problems:
            print(f"  ! {p}")
        return 1
    print("SOLO EQUIVALENCE CHECK: OK — the solo producer is the frozen one plus the registered "
          "ceiling field and the F-01 reader (stubbed model, $0.00, no key read, no network).")
    return 0


def naming_check(bench_iid=None):
    """PROVE each producer's file name is the name the live path searches for. $0.00, stubbed.

    `run_arm` finds a finished run by NAME; every producer names its trajectory from the arguments it
    is INVOKED with. A verification that checks a producer in isolation does not verify the COUPLING
    between the producer and the search (EXP-012's 2026-09-12T18:24Z abort, as a regression).
    """
    problems = []
    iid = bench_iid or PRIMARY_INSTANCE
    task_src = task_src_of(iid)
    regions = E.regions_of(task_src)
    inherited = [{"region": r["label"], "kind": "inhibit", "strength": R.INHIBIT_STRENGTH,
                  "evidence": "naming fixture", "round": 0, "inherited": True} for r in regions]
    record = dict(B.EQUIV_FIXTURE_RECORD)
    saved = R.call_model
    tmp = Path(tempfile.mkdtemp(prefix="exp015-naming-"))
    try:
        R.call_model = _stub_call
        for arm in ARMS:
            d = tmp / arm
            d.mkdir()
            _stub_call.calls = []
            if KIND[arm] == "solo":
                run_solo_015(iid, arm, "dry-stub-key", "dry-stub", task_src, None, traj_dir=d)
            else:
                r = None if arm == FIELD else handed_record(
                    iid, "R3 fixture", "R4 fixture", True, [f"{SPEC_REL}::{CORE_PROPERTY}"],
                    "E   fixture", "R3 fixture", 1)
                B.run_colony(iid, ATTEMPT, arm, "dry-stub-key", "dry-stub", task_src, r, inherited,
                             react=True, traj_dir=d, label=ARM_LABEL[arm])
            wrote = sorted(p.name for p in d.glob("*.json"))
            want = traj_name(arm, iid)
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

    EXP-015 registers reactivation ON with a 2-round bound on ALL THREE colony arms, in BOTH cells
    (brief section 4.1). The frozen claim function's scout pass needs a credit and the threshold pass
    cannot fire for these regions, so a round can only be reached through the reactivation rule.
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
    print(f"  EXP-015 geometry:    {react['rounds']} round(s) {react['claims']} "
          f"reactivated={react['reactivated']}")
    if single["rounds"] != 1:
        problems.append(f"the single-pass reference is {single['rounds']} rounds, not 1 — the "
                        "reactivation rule is no longer the reason a second round is reached")
    if react["rounds"] != REACT_MAX_ROUNDS:
        problems.append(f"the registered geometry produced {react['rounds']} round(s); the "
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

def arm_ok(arm, iid, live=True, cold_exists=None, admitted=None):
    """(ok, why) for one arm/instance invocation. Pure, $0.00, side-effect free — this function IS the
    dispatch rule and `--dispatch-check` exercises it offline.

    Phase order (brief section 10): cold-source runs are always allowed; a HOT arm needs (a) this
    instance's own cold trajectory — the draw's rung-3 content source and hill seed — and (b) the A-0
    admission verdict rendered for ITS OWN CELL from that cell's first five probes. `R4` additionally
    needs its own instance's recorder block, which `run_arm` enforces before the counter and the key.
    """
    if arm not in ARMS:
        return False, f"unknown arm {arm!r} (EXP-015's arms: {ARMS})"
    if iid not in INSTANCE_CELL:
        return False, f"instance {iid!r} is not one of the {len(ALL_INSTANCES)} sealed instances"
    if arm == COLD_ARM:
        return True, f"{COLD_ARM} {iid} (cold source: no record, no hill)"
    if cold_exists is None:
        cold_exists = have_traj(COLD_ARM, iid)
    if not cold_exists:
        return False, (f"{arm} {iid} refused: this draw's cold source ({traj_name(COLD_ARM, iid)}) "
                       "does not exist — one draw is one cold source (brief section 4.3)")
    cell = INSTANCE_CELL[iid]
    if admitted is None:
        adm, detail = admission_state()
    else:
        adm = admitted
        detail = "(stated for the self-test)" if admitted else "no admission verdict recorded"
    adm_cell = None if adm is None else bool((adm or {}).get(cell))
    if live and adm_cell is not True:
        return False, (f"{arm} {iid} refused: A-0 for cell {cell} is not admitted ({detail}); the hot "
                       "phases may not start before that cell's admission verdict is rendered "
                       "(brief section 7)")
    return True, f"{arm} {iid} ({KIND[arm]} in {cell}; cold source present; A-0[{cell}] {adm_cell})"


def dispatch_check():
    """The dispatch rule as a truth table, offline: no arm may run out of phase, in either cell."""
    bad = []
    x1, y1 = INSTANCES[CELLS[0]][0], INSTANCES[CELLS[1]][0]
    last_x, last_y = INSTANCES[CELLS[0]][-1], INSTANCES[CELLS[1]][-1]

    def expect(arm, iid, want, label, **kw):
        ok, why = arm_ok(arm, iid, **kw)
        print(f"  [{'ok' if ok else 'rejected'}] {label}: {why}")
        if ok != want:
            bad.append(label)

    for iid in (x1, y1, last_x, last_y):
        expect(COLD_ARM, iid, True, f"{COLD_ARM} {iid} (cold sources are always in phase)", live=False)
    for a, i in ((FIELD, "x-99"), ("nope", x1), (FIELD, "J-01"), (CONTROL, 1), (TREATMENT, True)):
        expect(a, i, False, f"{a} {i!r} (structurally invalid)", live=False)
    # the two-clause rule for a hot arm, both clauses isolated, on every hot arm and BOTH cells
    for arm in HOT_ARMS:
        for iid in (x1, y1):
            expect(arm, iid, False, f"{arm} {iid} without a cold source", live=False,
                   cold_exists=False, admitted={c: True for c in CELLS})
            expect(arm, iid, True,
                   f"{arm} {iid} with a cold source and no A-0 verdict, non-live path (scoring is "
                   "not a run)", live=False, cold_exists=True, admitted=None)
            expect(arm, iid, False, f"{arm} {iid} live, cold source present, A-0 unrendered", live=True,
                   cold_exists=True, admitted=None)
            expect(arm, iid, True, f"{arm} {iid} live, cold source present, its own cell admitted",
                   live=True, cold_exists=True, admitted={c: True for c in CELLS})
    # the cell clause bites on ITS OWN cell: the coupled cell admitted does NOT open the decoupled one
    for arm in HOT_ARMS:
        expect(arm, y1, False, f"{arm} {y1} live while ONLY the coupled cell is admitted", live=True,
               cold_exists=True, admitted={CELLS[0]: True, CELLS[1]: False})
        expect(arm, x1, False, f"{arm} {x1} live while ONLY the decoupled cell is admitted", live=True,
               cold_exists=True, admitted={CELLS[0]: False, CELLS[1]: True})
    print(f"DISPATCH CHECK: {'OK' if not bad else 'FAILED ' + str(bad)} — cold draws and all "
          f"{len(HOT_ARMS)} hot arms accepted in phase in BOTH cells, the per-cell admission clause "
          "isolated on its own cell, and structurally invalid invocations rejected.")
    return 0 if not bad else 1


# ----------------------------------------------------------------- the recorder check ---

def record_check():
    """The RECORDER protocol (brief section 3.1, I-1/I-2/I-3) as a truth table, offline at $0.00.

    Nine worlds, each through the real `run_recorder` with a scripted model, every produced block read
    back through the GATE'S OWN reader (`_check_recorder` for shape, `recorder_violations` for the
    discipline clause), so the runner's record is judged by the code that will judge it.
    """
    problems = []
    iid = PRIMARY_INSTANCE
    task_src = task_src_of(iid)
    props = list(D.properties(task_src))
    core, mirror = CORE_PROPERTY, MIRROR_PROPERTY
    violated = core
    cold_vec = {p: (p != violated) for p in props}
    cold = {"recorded_vector": dict(cold_vec), "failure_mode": "PROPERTY"}

    def cold_traj(appliable=True):
        return {"content": "", "record_015": {"failure_mode": ("PROPERTY" if appliable else
                                                               "COLLECTION"),
                                              "recorded_vector": dict(cold_vec)}}

    saved = R.call_model

    def run(replies, applicable=True, ceiling_hits=()):
        st = {"i": 0}

        def call(key, system, user, max_tokens=4000):
            i = st["i"]
            st["i"] += 1
            if max_tokens != RECORDER_CEILING:
                raise AssertionError(f"the recorder must call at its registered ceiling "
                                     f"{RECORDER_CEILING} tokens, not {max_tokens}")
            txt = replies[min(i, len(replies) - 1)]
            ct = RECORDER_CEILING if i in ceiling_hits else 40
            return (txt, "stub reasoning", {"cost": 0.0005, "total_tokens": 200,
                                            "completion_tokens": ct}, 1)
        R.call_model = call
        try:
            return run_recorder(iid, cold_traj(applicable), task_src, props, "dry-stub-key",
                                "dry-stub", store=False)
        finally:
            R.call_model = saved

    def gate_read(block):
        gprob = []
        G._check_recorder("record-check", block, gprob)
        v = G.recorder_violations({"recorder": block, "cold": {G.COLD_ARM: cold}}, props, core)
        return gprob, v

    good = json.dumps({"causal_hypothesis": "the commit path swallows the persistent refusal before "
                                            "the journal records it",
                       "coupled_property": f"{SPEC_REL}::{mirror}"})
    prose = good + "\n\nReasoning: the journal write is not guarded by the same lock."
    worlds = [
        ("strict JSON naming the mirror", [good], True, (), True, "coupled", False, 1),
        ("a bare node NAME, normalised", [json.dumps(
            {"causal_hypothesis": "the refusal is swallowed before the journal sees it",
             "coupled_property": mirror})], True, (), True, "coupled", False, 1),
        ("garbage (not JSON, twice)", ["I think the bug is in the retry loop somewhere"], True, (),
         False, "null_dose", False, 2),
        ("the violated property itself (C-2: a legitimate uncoupled dose)", [json.dumps(
            {"causal_hypothesis": "the transient commit is not surfaced",
             "coupled_property": core})], True, (), True, "uncoupled", False, 1),
        (">60 words", [json.dumps(
            {"causal_hypothesis": " ".join(["word"] * 61),
             "coupled_property": f"{SPEC_REL}::{mirror}"})], True, (), True, "coupled", True, 1),
        ("a non-PROPERTY cold source", [json.dumps(
            {"causal_hypothesis": "something is coupled here", "coupled_property": mirror})],
         False, (), True, "uncoupled", False, 1),
        ("nothing at the ceiling, then a parsing retry (I-2)", ["", good], True, (0,), True,
         "coupled", False, 2),
        ("trailing prose after the object (I-3)", [prose], True, (), True, "coupled", False, 1),
        ("a stray brace pair before the object (I-3)",
         ["the region { app/admit.py } is implicated.\n" + good], True, (), True, "coupled", False, 1),
    ]
    print("RECORDER PROTOCOL CHECK (scripted model, $0.00, no key read, no network):")
    for label, replies, applicable, ceiling_hits, want_parsed, want_dose, want_violation, want_calls \
            in worlds:
        blk = run(replies, applicable, ceiling_hits)
        gprob, viol = gate_read(blk)
        print(f"  [{label}] parsed={blk['parsed']} delivered_by={blk['delivered_by']!r} "
              f"dose={blk['dose']} calls={blk['tool_calls']} classes={blk['failure_classes']} "
              f"violations={viol or 'none'}")
        if blk["parsed"] != want_parsed:
            problems.append(f"{label}: parsed={blk['parsed']}, expected {want_parsed}")
        if blk["dose"] != want_dose:
            problems.append(f"{label}: dose={blk['dose']!r}, expected {want_dose!r}")
        if blk["tool_calls"] != want_calls:
            problems.append(f"{label}: {blk['tool_calls']} call(s), expected {want_calls} (I-2: the "
                            "retry is spent ONLY on a parse failure)")
        if len(blk["completion_tokens"]) != blk["tool_calls"]:
            problems.append(f"{label}: one completion reading per call is not recorded")
        if abs(float(blk["cost_usd"]) - sum(a["cost_usd"] for a in blk["attempts"])) > 1e-9:
            problems.append(f"{label}: cost_usd is not the sum of its own attempts")
        if blk["parsed"] == blk["rung4_recorder_failed"]:
            problems.append(f"{label}: parsed and rung4_recorder_failed are not opposites")
        if blk["output_ceiling_tokens"] != RECORDER_CEILING:
            problems.append(f"{label}: the block does not record the recorder's own ceiling")
        if gprob:
            problems.append(f"{label}: the gate refuses the block's SHAPE: {gprob[:2]}")
        if bool(viol) != want_violation:
            problems.append(f"{label}: the gate's own recorder clause says {viol or 'none'} — expected "
                            f"{'a violation' if want_violation else 'none'}")
        if sorted(blk["source_visibility"]["seen"]) != sorted(RECORDER_SEES):
            problems.append(f"{label}: the visibility window is not the registered one")
        if sorted(blk["source_visibility"]["withheld"]) != sorted(RECORDER_WITHHELD):
            problems.append(f"{label}: the withheld list is not the registered one")
    blk = run(["", good], True, (0,))
    if blk["attempts"][0]["failure_class"] != "ceiling_bound":
        problems.append(f"the ceiling-bound attempt is classed "
                        f"{blk['attempts'][0]['failure_class']!r}")
    if blk["delivered_by"] != "retry" or blk["attempts"][1]["parsed"] is not True:
        problems.append("the declared retry did not deliver the first parsed emission")
    if blk["first_attempt_parsed"] is not False:
        problems.append("the first-attempt emission flag is not recorded separately (I-2)")

    blk = run([good])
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
    pr_system, pr_user, seen = recorder_prompt(cold_traj(True), task_src, props,
                                               E.regions_of(task_src))
    spec_src = (task_src / SPEC_REL).read_text()
    failure_md = (task_src / "FAILURE.md").read_text()
    for label, needle in (("the frozen spec source", spec_src.strip()[:120]),
                          ("FAILURE.md", failure_md.strip()[:120]),
                          ("the assertion line", "AssertionError: fixture")):
        if needle and needle in pr_user:
            problems.append(f"the recorder's prompt contains {label} — the window is wider than the "
                            "protocol")
    if TRAP_SENTINEL in pr_user or TRAP_SENTINEL in pr_system:
        problems.append("the recorder's prompt carries the trap sentinel (TASK.md was not redacted)")
    if not any(f"{SPEC_REL}::{p}" in pr_user for p in props):
        problems.append("the recorder's prompt does not carry the check ids the protocol requires")
    if "JSON object FIRST" not in pr_system:
        problems.append("the recorder's prompt does not ask for the object first (I-3)")
    if "EXACTLY ONE JSON object" in pr_system:
        problems.append("the recorder's prompt still carries EXP-013's exact-object demand (I-3)")
    print(f"RECORDER PROTOCOL CHECK: {'OK' if not problems else 'FAILED'}")
    for pr in problems:
        print(f"  ! {pr}")
    return 0 if not problems else 1


# --------------------------------------------------------------- the live runner ---

DRY_STALE_MARKER = "REFUSING a live run: the dry receipt predates the instruments"
DRY_INSTRUMENTS = ("run_exp015.py", "diag_exp015.py", "provider_envelope_014.py")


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
    """The sequencing guard (brief section 10): no live call before the substrate is sealed, the
    kernel reads PROVEN, the dry receipt certifies THIS seal and THESE instruments, and the family's
    own seal is INTACT."""
    if not DRY_RECEIPT.exists():
        raise SystemExit(
            "REFUSING a live run: no dry verification receipt. The substrate must be committed and "
            "the record path verified before money moves:\n  python3 scripts/run_exp015.py --dry")
    r = _read_json(DRY_RECEIPT)
    if r.get("status") != "OK":
        raise SystemExit(f"REFUSING a live run: the dry receipt says {r.get('status')!r}")
    if r.get("freeze_hash") != seal_hash():
        raise SystemExit("REFUSING a live run: the dry receipt was written against a different seal — "
                         "the family changed after verification. Re-run --dry.")
    newest, who = dry_instrument_mtime()
    if DRY_RECEIPT.stat().st_mtime < newest - 1e-6:
        raise SystemExit(
            f"{DRY_STALE_MARKER} ({who} changed after the receipt): the receipt certifies a record "
            "path that has since been edited. Nothing was spent and no key was read. Re-run the "
            "zero-cost verification, then resume:\n  python3 scripts/run_exp015.py --dry")
    if FZ.verify(TASKS) != 0:
        raise SystemExit("REFUSING a live run: EXP-015's own seal does not verify over the family "
                         "(a snapshot changed after the seal was written). Re-run freeze_exp015.py "
                         "--verify.")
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
    """The checker's own interpreter must be able to import pytest: `check/check.py` shells out to
    pytest with its own `sys.executable`, so a runner started under a bare system python can render an
    UNVERIFIABLE verdict after the worker calls are billed. $0.00, no lane call, read-only."""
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
    """(exit_code, output) from the instance's frozen `check/check.py`, with ONE bounded retry at the
    same cap: both call sites sit AFTER the worker calls are billed, so a raised timeout there is a
    paid run destroyed by a busy host. A SECOND timeout keeps the old behaviour (raise)."""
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

def checker_state_015(t):
    """("PASS" | "FAIL" | "CRASHED", token, exit_code) through EXP-015's OWN reader.

    This is `run_exp011.checker_state` with the ONE carried delta (amendment-001 section 1): the token
    comes from `diag_exp015`, which reads the F-01 namespace first. FAIL requires BOTH a non-zero exit
    AND the checker's own FAIL token; PASS requires a zero exit and its PASS token; no token, or a
    token disagreeing with the exit code, is CRASHED — void evidence, never a FAIL.
    """
    rc = D._exit_code(t)
    tok = D.recorded_token(t)
    if tok is None:
        return "CRASHED", None, rc
    kind = "PASS" if tok.endswith("PASS") else "FAIL"
    if (kind == "PASS") != (rc == 0):
        return "CRASHED", tok, rc
    return kind, tok, rc


def unemitted_events(traj, regions, call_log):
    """One itemised object per UNEMITTED claim: its own tokens, latency and cost (§5.6)."""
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
    """(vector, was_vacuous) — a run that rendered NO verdict records no passing property.

    A `CRASHED` trajectory's replay vector is vacuous by construction. An all-true render is the single
    render that could ever satisfy a union bar, so a void renders all-FALSE, always. The record stays a
    void; the gate still refuses it as a schema error, which is the conservative direction.
    """
    if state == "CRASHED":
        return {p: False for p in props}, bool(any(vec.values()))
    return dict(vec), False


def derive_record_015(traj_path_, task_src, call_log=None, write_into=None):
    """Classify and record one run AT THE RECORDING SITE (brief sections 3, 5.5, 5.6, 6.4).

    The vector, the failure mode and the assertion line come from re-running the frozen checker over
    the files the arm itself emitted (offline, $0.00, no lane call); the verdict state comes from the
    trajectory's own evidence through EXP-015's reader (no token = CRASHED, never a FAIL). The per-call
    completion tokens and the itemised UNEMITTED events come from the run's own call log. Writes the
    block back into the trajectory so the reading is recorded where it was taken; the gate later
    re-derives it (H-4e-prime).

    **H-4e-prime (Law 2, option (b)).** Each property is sampled `READING_SET_K = 3` times offline and
    the record stores the reading SET, the MODAL reading (which IS the recorded vector) and the
    disagreement rate, so a genuinely noisy property cannot silently move the endpoint — while a
    reading OUTSIDE the set still fails the clause.
    """
    t = _read_json(traj_path_)
    regions = E.regions_of(task_src)
    props = D.properties(task_src)
    samples = [D.replay(t, task_src) for _ in range(READING_SET_K)]
    rp = samples[0]
    state, token, rc = checker_state_015(t)
    renders, vacuous = [], False
    for s in samples:
        v, vac = void_render(props, s["vector"], state)
        renders.append(v)
        vacuous = vacuous or vac
    vec = {p: bool(sum(1 for r in renders if r[p]) * 2 >= len(renders)) for p in props}
    reading_sets = {p: sorted({bool(r[p]) for r in renders}) for p in props}
    reading_disagree = {p: round((len(renders) - sum(1 for r in renders if r[p] == vec[p]))
                                 / len(renders), 6) for p in props}
    if vacuous:
        rp = dict(rp, vector=dict(vec), failing=[], failure_mode=None,
                  failure_mode_basis="no verdict token — CRASHED/void evidence (never a FAIL)")
    if sorted(vec) != sorted(props):
        raise RuntimeError(f"{Path(traj_path_).name}: vector keys drifted from the frozen spec")
    if state == "PASS" and not all(vec.values()):
        raise RuntimeError(f"{Path(traj_path_).name}: a PASS token whose replay fails "
                           f"{[p for p in props if not vec[p]]} — record and replay disagree")
    if state == "FAIL" and all(vec.values()):
        raise RuntimeError(f"{Path(traj_path_).name}: a FAIL token whose replay passes every property "
                           "— record and replay disagree")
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
        # H-4c-prime (Law 1): ONE definition of duplication on EVERY arm — `len(files) -
        # len(set(files))` over a ROUND's own worker files — recorded per round and gated as a
        # per-round GEOMETRY bound; the cross-arm comparison is reported, never gating.
        dpr = []
        for rnd in t.get("rounds") or []:
            _f = [w.get("file") for w in (rnd.get("workers") or []) if w.get("file")]
            dpr.append(len(_f) - len(set(_f)))
        diversity = len(set(files)) if state == "PASS" else 1
        useful = len({w.get("file") for w in workers if w.get("absorbed") and w.get("file")})
    else:
        segments = (t.get("content") or "").split("===== NEXT ATTEMPT =====")
        rounds = max(1, len(segments))
        coverage = 1.0 if (t.get("reasoning") or "").strip() else 0.0
        names = [E.file_of(r) for r in regions]
        dpr = [[f for f in names if R.extract_file_absorber(seg, f)[0]] for seg in segments]
        dpr = [len(_f) - len(set(_f)) for _f in dpr]
        diversity = 1
        absorbed = [f for f in names if R.extract_file_absorber(t.get("content") or "", f)[0]]
        useful = len(set(absorbed))
    if not dpr:
        rounds, dpr = max(rounds, 1), [0]
    if len(dpr) != rounds:
        raise RuntimeError(f"{Path(traj_path_).name}: {len(dpr)} per-round duplication reading(s) for "
                           f"{rounds} round(s) — one reading per round (H-4c-prime)")
    duplication = sum(dpr) / len(dpr)
    claims, reclaims = B.unemitted_counts(t, regions)
    events = unemitted_events(t, regions, call_log)
    if len(events) != claims:
        raise RuntimeError(f"{Path(traj_path_).name}: {claims} UNEMITTED claim(s) but "
                           f"{len(events)} itemised event(s) — §5.6 forbids a count without its own "
                           "evidence")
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
        "tool_calls": len(ct),
        "completion_tokens": ct,
        "output_ceiling_tokens": CEILING,
        "rounds": rounds,
        "wall_clock_s": wall,
        "useful_artifacts_per_s": round(useful / wall, 6) if wall else 0.0,
        "reasoning_coverage": coverage,
        "duplication": duplication,
        "duplication_per_round": list(dpr),
        "unsupported_completions": 0,
        "diversity": diversity,
        "unemitted_claims": claims,
        "unemitted_reclaims": reclaims,
        "unemitted_events": events,
        "recorded_reading_sets": reading_sets,
        "reading_disagreement_rate": reading_disagree,
        "reading_set_samples": READING_SET_K,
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
        t["record_015"] = rec
        _write_json(write_into, t)
    return rec


# ------------------------------------------------------------- the run tail ---

def relocate(src, dst):
    """Move a producer's trajectory to the instance-scoped name (never overwriting).

    EXP-015's producers are ALREADY instance-scoped, so for every arm `src == dst` and there is
    nothing to move: the frozen colony producer's output name is
    `{arm}-{task_id}-{attempt}-mimo-v2.5.json` and this runner calls it with `task_id = <instance>`
    and `attempt = F-01`, which IS `traj_name`; the solo copy writes `traj_name` directly. The
    arm-scoped raw name that `EXP-013`/`EXP-014` relocated (one task served every draw) does not
    exist here.

    The first live run of Phase A (`A0_cold x-01`, 2026-09-16T12:51:55Z) died HERE: `dst.exists()`
    was true because the file the producer had just written WAS `dst`, so a paid run that had
    already rendered `F01-FAIL` was left unrecorded and had to be voided and re-rolled. Identity is
    the truthful reading, and the guard's own purpose — a recorded run is never replaced — is still
    carried: `run_arm` refuses to re-run a `done` counter, and it parks any stale trajectory at the
    final name as `_orphan-<ts>-…` before a run starts.
    """
    src, dst = Path(src), Path(dst)
    if src == dst:
        if not dst.exists():
            raise RuntimeError(f"{dst} does not exist — the producer wrote nothing at its own name")
        return dst
    if dst.exists():
        raise RuntimeError(f"refusing to overwrite {dst} (a recorded run is not replaced)")
    src.replace(dst)
    return dst


def require_produced(arm, iid, raw_path):
    if raw_path.exists():
        return True
    others = sorted(p.name for p in TRAJ.glob(f"*{iid}-{ATTEMPT}-mimo-v2.5.json"))
    raise SystemExit(
        f"REFUSING to book {arm} {iid}: the run returned but wrote no trajectory at the name this "
        f"runner expects ({raw_path.name}). Files in the store for this instance: {others}. A billed "
        "run with no name is not re-run first — that spends the same money twice.")


def stamp_exp015(t, arm, iid, seed, blocks, record, recorder, call_log):
    """Stamp the draw position (brief section 10.6: one draw per instance) and the arm's record."""
    t["experiment"] = "EXP-015"
    t["arm"] = arm
    t["arm_label"] = ARM_LABEL[arm]
    t["max_tokens_per_call"] = CEILING
    t["call_log"] = call_log
    t["exp015"] = {
        "family": FAMILY, "brief": "experiments/EXP-015/brief.md (2026-09-16)",
        "amendment": "experiments/EXP-015/amendment-001-instrument-scope-and-runner-decisions.md",
        "instance": iid, "cell": INSTANCE_CELL[iid], "arm": arm, "draw": 1, "kind": KIND[arm],
        "geometry": {"workers": 3, "regions": 3, "rounds": 2, "reactivation": True,
                     "repair_budget": 1, "max_calls_per_attempt": BUDGET["max_tool_calls"],
                     "max_cost_per_attempt_usd": BUDGET["max_cost_usd"],
                     "per_call_output_ceiling_tokens": CEILING},
        "seeded_hill": seed,
        "rho": blocks,
        "handed_record_hash": (None if record is None else record["handed_record_hash"]),
        "handed_record": (None if record is None else
                          {"hash": record["handed_record_hash"], "form": record["form"],
                           "payload_chars": record["payload_chars"],
                           "form_label": record["form_label"]}),
        "recorder": recorder,
    }
    return t


def complete_attempt(arm, iid, raw_path, rc, seed, blocks, record, recorder, ctr, c, call_log,
                     origin=None):
    """Everything after a producer returns: relocate, stamp, derive at the recording site, emit the
    hill events, close the counter and close the ledger attempt."""
    dst = relocate(raw_path, traj_path(arm, iid))
    t = stamp_exp015(_read_json(dst), arm, iid, seed, blocks, record, recorder, call_log)
    if origin:
        t["exp015"]["finalized_from"] = origin
    _write_json(dst, t)
    rec = derive_record_015(dst, task_src_of(iid), call_log=call_log, write_into=dst)
    mismatch = None
    if rc is not None and int(rc) != int(rec["checker_exit"]):
        mismatch = int(rc)
        t = _read_json(dst)
        t["record_015"]["producer_exit_disagrees_with_record"] = mismatch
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
    entry = {"event": "attempt_finished", "arm": arm, "draw": iid,
             "attempt": int(c.get("attempts", 1)), "cost_usd": rec["cost_usd"],
             "tool_calls": rec["tool_calls"], "checker_exit": rec["checker_exit"],
             "checker_state": rec["checker_state"], "failure_mode": rec["failure_mode"],
             "conversion": rec["conversion"], "trajectory": dst.name}
    if origin:
        entry["note"] = origin
    _ledger_append(entry)
    assert_seed_identical(iid)
    print(f"RECORDED {dst.name}: state={rec['checker_state']} mode={rec['failure_mode']} "
          f"conversion={rec['conversion']} failing={rec['failing_properties']} "
          f"replay_agrees={rec['replay_agrees']} cost=${rec['cost_usd']:.6f} calls={rec['tool_calls']} "
          f"ct={rec['completion_tokens']} rounds={rec['rounds']}", flush=True)
    print(f"SPEND so far: ${cumulative_spend():.6f} of the ${STOP_LINE_USD:.2f} stop-line "
          f"({ledger_totals()[3]}); next: python3 scripts/run_exp015.py --status", flush=True)
    if mismatch is not None:
        raise SystemExit(f"FATAL, books closed first: {dst.name} records exit "
                         f"{rec['checker_exit']} while the producer returned {mismatch} — the run and "
                         "its record disagree and the next tick must say which is right (the "
                         "disagreement is recorded in the trajectory).")
    return rec["checker_exit"]


def re_derive(arm, iid):
    """Close the books on a trajectory whose RUN already happened — offline, $0.00, no model call.

    When a producer returns, `complete_attempt` relocates/stamps the trajectory, derives its
    `record_015`, emits the hill events, closes the counter and closes the ledger attempt. If the run
    dies INSIDE that third step, the trajectory — the evidence the paid run actually produced — is
    already on disk and only the reading and the two bookkeeping rows are missing. This op reconstructs
    exactly those three things FROM the trajectory itself, so a recorded run is neither thrown away
    nor re-bought. Refuses to overwrite a record, and refuses an instance with no trajectory.
    """
    p = traj_path(arm, iid)
    if not p.exists():
        raise SystemExit(f"REFUSING to re-derive {arm} {iid}: no trajectory at {p.name} — there is no "
                         "evidence to re-read.")
    t = _read_json(p)
    if t.get("record_015"):
        raise SystemExit(f"REFUSING to re-derive {arm} {iid}: {p.name} already carries a record — a "
                         "recorded reading is never overwritten.")
    rec = derive_record_015(p, task_src_of(iid), call_log=t.get("call_log") or [], write_into=p)
    if not _hill_events_present(p.name):
        E._emit_hill_events(p)
    ctr = counter_path(arm, iid)
    c = (_read_json(ctr) if ctr.exists() else
         {"arm": arm, "draw": iid, "experiment": "EXP-015", "attempts": 1})
    c.update({"status": "done", "finished_at": R.now_iso(), "checker_exit": rec["checker_exit"],
              "checker_state": rec["checker_state"], "failure_mode": rec["failure_mode"],
              "conversion": rec["conversion"], "cost_usd": rec["cost_usd"],
              "tool_calls": rec["tool_calls"], "rounds": rec["rounds"],
              "wall_clock_s": rec["wall_clock_s"], "re_derived_offline": True})
    _write_json(ctr, c)
    _ledger_append({"event": "attempt_finished", "arm": arm, "draw": iid,
                    "attempt": int(c.get("attempts", 1)), "cost_usd": rec["cost_usd"],
                    "tool_calls": rec["tool_calls"], "checker_exit": rec["checker_exit"],
                    "checker_state": rec["checker_state"], "failure_mode": rec["failure_mode"],
                    "conversion": rec["conversion"], "trajectory": p.name,
                    "note": "record re-derived OFFLINE from the trajectory the paid run itself wrote; "
                            "the original attempt ended inside the recording site. No model call, no "
                            "lane key, nothing re-bought."})
    assert_seed_identical(iid)
    print(f"RE-DERIVED {p.name}: state={rec['checker_state']} mode={rec['failure_mode']} "
          f"conversion={rec['conversion']} failing={rec['failing_properties']} "
          f"replay_agrees={rec['replay_agrees']} cost=${rec['cost_usd']:.6f} "
          f"calls={rec['tool_calls']} ct={rec['completion_tokens']} rounds={rec['rounds']}",
          flush=True)
    print(f"SPEND so far: ${cumulative_spend():.6f} of the ${STOP_LINE_USD:.2f} stop-line "
          f"({ledger_totals()[3]})", flush=True)
    return rec["checker_exit"]


def re_read(arm, iid):
    """Re-take the RECORDING SITE's reading of a trajectory whose run DID render a verdict —
    offline, $0.00, no model call, no lane key, nothing re-bought.

    `re_derive` reconstructs a record for a trajectory that has NONE. This is its sibling for a
    trajectory whose stored reading was destroyed by the host (a starved replay that timed out and
    rendered no vector). It is REFUSED for void evidence: a trajectory that rendered no verdict token
    is re-run (`--retry`), never re-read, because a re-read cannot supply a verdict the run never
    produced — it would invent one. The defective reading is archived inside the trajectory
    (`record_015_defective`): a reading is evidence too, and it is never deleted.
    """
    p = traj_path(arm, iid)
    if not p.exists():
        raise SystemExit(f"REFUSING to re-read {arm} {iid}: no trajectory at {p.name} — there is no "
                         "evidence to re-read.")
    t = _read_json(p)
    old = t.get("record_015")
    if not old:
        raise SystemExit(f"REFUSING to re-read {arm} {iid}: {p.name} carries no record — use "
                         "--re-derive for a trajectory whose recording step never ran.")
    if old.get("reread"):
        raise SystemExit(f"REFUSING to re-read {arm} {iid}: {p.name} was already re-read at "
                         f"{old['reread'].get('at')!r} — a reading is re-taken once, never in a loop.")
    if old.get("checker_token") is None:
        raise SystemExit(
            f"REFUSING to re-read {arm} {iid}: the trajectory's own evidence rendered NO verdict "
            "token (void, not a FAIL). Re-reading cannot supply a verdict the run never produced — "
            "void evidence is re-run with --retry, never re-read.")
    new = derive_record_015(p, task_src_of(iid), call_log=t.get("call_log") or [])
    if new.get("checker_token") is None:
        raise SystemExit(f"REFUSING to re-read {arm} {iid}: the fresh reading rendered no verdict "
                         "either — the host is not quiet enough to read this run. Re-run this op when "
                         "it is; nothing was written and nothing was spent.")
    if int(new["checker_exit"]) != int(old["checker_exit"]):
        raise SystemExit(
            f"REFUSING to re-read {arm} {iid}: the fresh reading's exit {new['checker_exit']} "
            f"disagrees with the recorded exit {old['checker_exit']} — a re-read repairs a vector/mode "
            "a starved replay lost, it never contradicts the run's own exit. That disagreement is a "
            "finding, not a repair: escalate it.")
    new["reread"] = {"at": R.now_iso(), "cost_added_usd": 0.0,
                     "why": "the recording site's replay was lost to the host; the run's own evidence "
                            "is re-read on a quiet host",
                     "defective_reading_kept_at": "record_015_defective"}
    t["record_015_defective"] = old
    t["record_015"] = new
    _write_json(p, t)
    ctr = counter_path(arm, iid)
    c = (_read_json(ctr) if ctr.exists()
         else {"arm": arm, "draw": iid, "experiment": "EXP-015", "attempts": 1})
    c.update({"failure_mode": new["failure_mode"], "conversion": new["conversion"],
              "tool_calls": new["tool_calls"], "reread": dict(new["reread"])})
    _write_json(ctr, c)
    _ledger_append({"event": "record_reread", "arm": arm, "draw": iid,
                    "attempt": int(c.get("attempts", 1)), "cost_usd": 0.0, "trajectory": p.name,
                    "note": "the record is re-read OFFLINE from the run's own trajectory (the starved "
                            "recording-site replay is kept at record_015_defective). No model call, no "
                            "lane key, nothing re-bought."})
    print(f"RE-READ {p.name}: state={new['checker_state']} mode={new['failure_mode']} "
          f"failing={[q.split('_')[1] for q in new['failing_properties']] or '-'} "
          f"replay_agrees={new['replay_agrees']} cost added=$0.000000", flush=True)
    return 0


def retry_arm(arm, iid):
    """Recorded RETRY of a host-casualty run whose trajectory rendered no verdict.

    Refused for any run that rendered a verdict: a judged run is re-read (`--re-read`), never re-rolled.
    The void trajectory is archived OUTSIDE `trajectories/` — the store the reconciler checks
    one-to-one — so it survives as evidence, the counter keeps its count and gains the archive name,
    and the retry then runs through the SAME live path as a first attempt. A refused retry (starved
    host) leaves the void archived on the counter and is resumed by re-invoking this op — no
    double-spend.
    """
    p = traj_path(arm, iid)
    ctr = counter_path(arm, iid)
    c = (_read_json(ctr) if ctr.exists()
         else {"arm": arm, "draw": iid, "experiment": "EXP-015", "attempts": 1})
    prev = c.get("retry_of_void")
    if p.exists():
        t = _read_json(p)
        rec = t.get("record_015") or {}
        if rec.get("checker_token") is not None:
            raise SystemExit(
                f"REFUSING to retry {arm} {iid}: the run rendered a verdict "
                f"({rec.get('checker_state')} / {rec.get('checker_token')}) — a judged run is re-read "
                "with --re-read, never re-rolled. A retry is for void evidence only.")
        VOIDS.mkdir(parents=True, exist_ok=True)
        name = f"{p.stem}__void-attempt{int(c.get('attempts', 1))}.json"
        if (VOIDS / name).exists():
            raise SystemExit(f"REFUSING to retry {arm} {iid}: the archive slot voids/{name} is already "
                             "occupied — this void is archived; re-invoke --retry to re-drive the "
                             "pending attempt instead of re-archiving it.")
        p.replace(VOIDS / name)
        c["retry_of_void"] = name
        c["void_record"] = {k: rec.get(k) for k in ("checker_state", "checker_token", "checker_exit",
                                                    "failure_mode")}
        c["status"] = "started"
        c["retry_pending_since"] = R.now_iso()
        _write_json(ctr, c)
        print(f"ARCHIVED the void: {p.name} -> voids/{name} (kept as evidence; the trajectory store "
              "stays one-to-one). The retry is a new attempt on the same arm/instance.")
        prev = name
    elif prev and (VOIDS / prev).exists():
        print(f"RESUMING the recorded retry of {arm} {iid} (the void is archived at voids/{prev}) — "
              "no trajectory at the draw name yet.")
    else:
        raise SystemExit(f"REFUSING to retry {arm} {iid}: no trajectory at {p.name} and no archived "
                         "void on its counter — there is nothing to retry.")
    rc = run_arm(arm, iid)
    np = traj_path(arm, iid)
    if np.exists():
        nt = _read_json(np)
        nt.setdefault("exp015", {})
        nt["exp015"]["retry_of_void"] = prev
        nt["exp015"]["finalized_from"] = (f"recorded retry: attempt 1's void trajectory is archived "
                                          f"at voids/{prev}")
        _write_json(np, nt)
        nc = _read_json(ctr)
        nc["retry_of_void"] = prev
        _write_json(ctr, nc)
    print(f"RETRY LANDED {arm} {iid}: rc={rc}; the void stays at voids/{prev}", flush=True)
    return rc


def _hill_events_present(traj_name_):
    """True when this trajectory's events are already in the Hill ledger (never double-emit)."""
    fp = LAB / "hills" / "hill-v0" / "events" / "hill_events.jsonl"
    if not fp.exists():
        return False
    try:
        return any(traj_name_ in line for line in fp.read_text().splitlines())
    except OSError:
        return False


def live_preflight(what):
    """The zero-cost refusals every LIVE op must clear BEFORE it reads a lane key."""
    require_dry_ok()
    unreconciled_block()
    spent = cumulative_spend()
    if spent >= STOP_LINE_USD:
        raise SystemExit(f"REFUSING {what}: cumulative spend ${spent:.4f} has reached the "
                         f"pre-registered stop-line ${STOP_LINE_USD:.2f} (brief section 9). Exceeding "
                         "it needs sign-off (LAB_RULES section 9).")
    probs = interpreter_problems()
    if probs:
        raise SystemExit(
            f"REFUSING {what}: this runner's interpreter ({sys.executable}) cannot import pytest — "
            f"{probs[0]!r}. The frozen instance's own `check/check.py` runs pytest with this same "
            "interpreter, so a run started now would be billed, would render an unverifiable verdict "
            "and would have to be re-run at double cost. $0.00 spent, no counter written, no ledger "
            "line, no key read.")
    if host_starved():
        load1, cpus, cap = host_load()
        raise SystemExit(
            f"{HOST_STARVED_MARKER}: load1 {load1:.1f} on {cpus} cores exceeds the refusal threshold "
            f"{cap:.0f}. Under this load the frozen, unmodified instance's own checker already exceeds "
            f"its {CHECKER_TIMEOUT_S}s cap, so a run started now would be billed and then lost. The "
            "cap is unchanged; this instance is deferred, not scored. $0.00 spent, no counter written, "
            "no ledger line, no key read.")
    return spent


def run_arm(arm, iid):
    """One live run of one arm on one instance. Counters first, key last; a completed counter is never
    rerun."""
    ok, why = arm_ok(arm, iid, live=True)
    if not ok:
        raise SystemExit(f"dispatch refused: {why}")
    spent = live_preflight(f"a live run of {arm} {iid}")
    if arm == TREATMENT and load_recorder(iid) is None:
        # Phase order is part of the registration (brief sections 6.2/10.7): the recorder phase runs
        # over the cold sources and E1 is evaluated BEFORE `C1_field` or `R3` is run, so `R4` may not
        # run ahead of its own instance's recorder block.
        raise SystemExit(
            f"REFUSING {TREATMENT} {iid}: the recorder phase's own block for this instance is not in "
            "experiments/EXP-015/recorder/ — E1 gates the colony read, so no colony arm may run ahead "
            "of it (brief sections 6.2/10.7). Nothing was spent and no key was read.\n"
            f"  python3 scripts/run_exp015.py recorder {iid}")
    ctr = counter_path(arm, iid)
    if ctr.exists():
        c = _read_json(ctr)
        if c.get("status") == "done" and have_traj(arm, iid):
            raise SystemExit(f"REFUSING to re-run {arm} {iid}: the counter says done and "
                             f"{traj_name(arm, iid)} exists. A completed run is evidence; re-running "
                             "it would double-spend and destroy a record.")
        if c.get("status") == "started":
            print(f"WARNING: {arm} {iid} has a 'started' counter with no trajectory — the previous "
                  "attempt died mid-flight. Re-running it may double-spend that draw; the retry is "
                  "recorded in the counter.", flush=True)
            c["attempts"] = int(c.get("attempts", 1)) + 1
    else:
        c = {"arm": arm, "draw": iid, "experiment": "EXP-015", "attempts": 1}
    c.update({"status": "started", "started_at": R.now_iso(), "model": MODEL, "lane": LANE,
              "family": FAMILY, "instance": iid, "cell": INSTANCE_CELL[iid],
              "spent_before_usd": round(spent, 6)})
    _write_json(ctr, c)
    _ledger_append({"event": "attempt_started", "arm": arm, "draw": iid,
                    "attempt": int(c.get("attempts", 1)), "model": MODEL, "lane": LANE,
                    "instance": iid, "cell": INSTANCE_CELL[iid],
                    "spent_before_usd": round(spent, 6),
                    "counter": str(ctr.relative_to(LAB))})

    key, keyname = E.load_lane_key()
    task_src = task_src_of(iid)
    regions = E.regions_of(task_src)
    props = D.properties(task_src)
    seed = rho = record = recorder = blocks = None
    inherited = None
    if arm != COLD_ARM:
        cold = load_traj(COLD_ARM, iid)
        cold_rec = cold.get("record_015")
        if not cold_rec:
            raise SystemExit(f"{iid}'s cold source carries no recorded reading — the draw's own cold "
                             "run must complete first (brief section 4.3)")
        applicable, props_ids, assertion = blocks_from_cold(cold_rec, props)
        rung3 = assemble_rung3(props_ids, assertion)
        if arm == TREATMENT:
            recorder = load_recorder(iid)
            rung4 = assemble_rung4(rung3, recorder)
        else:
            rung4 = None
        blocks = {"applicable": applicable, "properties": props_ids, "assertion": assertion,
                  "sentinel_absent": bool(TRAP_SENTINEL not in (rung3 or "")
                                          and TRAP_SENTINEL not in (rung4 or "")),
                  "rung3_block": rung3,
                  "rung4_block": (rung4 if arm == TREATMENT else None),
                  "handed_record_hash": (None if arm == FIELD
                                         else sha256_text(rung4 if arm == TREATMENT else rung3))}
        if not applicable:
            print(f"HANDED RECORD {iid}: the registered EMPTY record — the cold source's failure_mode "
                  f"is {cold_rec['failure_mode']!r} (no property-level failure to extract); nothing is "
                  f"handed to {arm}.", flush=True)
        elif arm == FIELD:
            print(f"HANDED RECORD {iid}: NONE — {FIELD} is the field reference and is handed no record "
                  "at all (brief section 4's table).", flush=True)
        else:
            handed_block = rung4 if arm == TREATMENT else rung3
            record = handed_record(iid, rung3, (rung4 if arm == TREATMENT else None), applicable,
                                   props_ids, assertion, handed_block, cold_rec["checker_exit"])
            print(f"HANDED RECORD {iid}: form={record['form']} rho={props_ids} "
                  f"payload_chars={record['payload_chars']} "
                  f"hash={record['handed_record_hash'][:20]}…", flush=True)
        if arm in COLONY_ARMS:
            seed = seed_hill_015(iid, cold["content"], regions, task_src)
            inherited = seed["trails"]
            print(f"SEEDED HILL {iid}: {len(inherited)} inhibit trail(s), 0 attract, "
                  f"{len(seed['artifacts'])} read-only artifact(s)", flush=True)

    raw_path = raw_traj_path(arm, iid)
    if raw_path.exists():
        orphan = TRAJ / f"_orphan-{int(time.time())}-{raw_path.name}"
        raw_path.replace(orphan)
        print(f"WARNING: parked a stale trajectory at {orphan.name} before this run.", flush=True)
    cl = _CallLog()
    call_log = cl.entries
    try:
        with cl:
            if KIND[arm] == "solo":
                rc = run_solo_015(iid, arm, key, keyname, task_src, None, label=ARM_LABEL[arm])
            else:
                rc = B.run_colony(iid, ATTEMPT, arm, key, keyname, task_src, record, inherited,
                                  react=True, header_fn=B.hot_hill_header, runner_name=RUNNER_NAME,
                                  traj_dir=TRAJ, label=ARM_LABEL[arm])
    except BaseException as exc:
        if transport_casualty(exc) or PE.provider_casualty(exc):
            close_transport_casualty("attempt_finished", arm, iid, int(c.get("attempts", 1)),
                                     sum(float(e["cost_usd"]) for e in call_log), exc)
        raise
    require_produced(arm, iid, raw_path)
    return complete_attempt(arm, iid, raw_path, rc, seed, blocks, record, recorder, ctr, c,
                            call_log)


# --------------------------------------------------- E1: the instrument readout (PER CELL) ---

def _stats_and_bars():
    import importlib
    for extra in (LAB / "evaluations", EXP / "design"):
        if str(extra) not in sys.path:
            sys.path.insert(0, str(extra))
    return importlib.import_module("stats"), importlib.import_module("power_bars_015")


def e1_verdict(rows):
    """E1's arithmetic on one cell's recorder blocks. Pure, $0.00.

    The GATED quantity is `delivered_by_draw = |{instances with >= 1 parsed emission}| / 15` AFTER the
    declared retry, with Wilson 95% and exact Clopper-Pearson intervals; the bar is
    `min_k(15, 0.80)`. Reported BESIDE it, never gating: the first-attempt emission rate, the all-calls
    emitted ratio, and the per-call failure-class census with tokens, latency and cost.
    """
    stats, pb = _stats_and_bars()
    n = len(rows)
    delivered = sum(1 for r in rows if r["parsed"] is True)
    first_ok = sum(1 for r in rows if r["attempts"] and r["attempts"][0].get("parsed") is True)
    calls = sum(len(r["attempts"]) for r in rows)
    emitted_calls = sum(1 for r in rows for a in r["attempts"] if a.get("parsed") is True)
    bar = pb.min_k(n, pb.DELIVERED_FLOOR)
    cleared = bool(n == N_CELL and delivered >= bar)
    census = {}
    for r in rows:
        for a in r["attempts"]:
            if a.get("parsed") is True:
                continue
            cls = a.get("failure_class") or "unclassified"
            c = census.setdefault(cls, {"n": 0, "tokens": 0, "latency_s": 0.0, "cost_usd": 0.0})
            c["n"] += 1
            c["tokens"] += int(a.get("completion_tokens") or 0)
            c["latency_s"] += float(a.get("latency_s") or 0.0)
            c["cost_usd"] += float(a.get("cost_usd") or 0.0)
    detail = (f"delivered-by-draw {delivered}/{n} (need >= {bar}/{n} = {pb.DELIVERED_FLOOR:.2f}); "
              f"wilson95 {stats.fmt(stats.wilson_ci(delivered, n))}, cp95 "
              f"{stats.fmt(stats.clopper_pearson_ci(delivered, n))}")
    notes = [
        f"E1 is a SCREEN at {pb.DELIVERED_FLOOR:.2f} in EACH cell and it is a COMPOUNDED screen: a "
        f"true-0.80 instrument clears one cell {pb.binom_tail(bar, n, 0.80):.4f} of the time and "
        f"BOTH cells {pb.binom_tail(bar, n, 0.80) ** 2:.4f}; at EXP-014's measured 0.9333 both clear "
        f"{pb.binom_tail(bar, n, 0.9333) ** 2:.4f}; EXP-013's measured 0.375 clears one cell "
        f"{pb.binom_tail(bar, n, 0.375):.4f} (design/power_bars_015.txt).",
        f"reported beside the gated quantity (NOT gating): first-attempt emission {first_ok}/{n} = "
        f"{first_ok / max(1, n):.4f} (wilson95 {stats.fmt(stats.wilson_ci(first_ok, n))}); all-calls "
        f"emitted {emitted_calls}/{calls} = {emitted_calls / max(1, calls):.4f} "
        f"(wilson95 {stats.fmt(stats.wilson_ci(emitted_calls, calls))}); the denominator is {n} first "
        "attempts + one declared retry per parse failure (I-2).",
        f"recorder line item: ${sum(float(r['cost_usd']) for r in rows):.6f} over {calls} call(s) across "
        f"{n} draws; per-call ceilings recorded "
        f"{sorted({int(r['output_ceiling_tokens']) for r in rows})} tokens (I-1).",
    ]
    if census:
        notes.append("recorder failure-class census (I-1): " + "; ".join(
            f"{cls} n={c['n']} tokens={c['tokens']} latency={c['latency_s']:.1f}s "
            f"cost=${c['cost_usd']:.6f}" for cls, c in sorted(census.items())))
    else:
        notes.append("recorder failure-class census (I-1): no failed call anywhere in this cell's "
                     "calibration phase")
    return {"cleared": cleared, "delivered": delivered, "bar": bar, "n": n, "first_ok": first_ok,
            "emitted_calls": emitted_calls, "calls": calls, "census": census, "detail": detail,
            "notes": notes}


def instrument(write=True):
    """E1 from the recorder phase's own store, PER CELL — zero model calls, $0.00.

    Exit 0 when E1 clears in BOTH cells (Phase B1 may start); exit 5 INSTRUMENT when it does not, in
    which case the colony arms are NOT run and NOT read and the instrument finding is the result. An
    INCOMPLETE phase is neither: it prints what is missing and returns 1 without concluding.
    """
    missing = {cell: [iid for iid in INSTANCES[cell] if load_recorder(iid) is None] for cell in CELLS}
    if any(missing.values()):
        print(f"INSTRUMENT: the calibration phase is incomplete — no recorder block for {missing}; E1 "
              "is read per cell from all 15 instances (brief section 5.1). A partial phase concludes "
              "nothing and no colony arm is run on this readout.")
        return 1
    per_cell, all_cleared = {}, True
    for cell in CELLS:
        rows = [load_recorder(iid) for iid in INSTANCES[cell]]
        per_cell[cell] = e1_verdict(rows)
        all_cleared = all_cleared and per_cell[cell]["cleared"]
    print(f"E1 INSTRUMENT (EXP-015, family {FAMILY}, {N_CELL} instances per cell, recorder ceiling "
          f"{RECORDER_CEILING} tokens/call, retry declared {MAX_RECORDER_ATTEMPTS - 1})")
    for cell in CELLS:
        v = per_cell[cell]
        print(f"  [{cell}] {v['detail']}")
        for nt in v["notes"]:
            print(f"    (i) {nt}")
        for iid, r in zip(INSTANCES[cell], [load_recorder(i) for i in INSTANCES[cell]]):
            print(f"    {iid}: parsed={r['parsed']} delivered_by={r['delivered_by']!r} "
                  f"dose={r['dose']:9} classes={r['failure_classes']} "
                  f"cost=${float(r['cost_usd']):.6f} tokens={r['completion_tokens']}")
    print("  -> " + ("E1 CLEARED IN BOTH CELLS — Phase B1 may start (the colony arms are readable)"
                     if all_cleared else
                     "E1 NOT CLEARED — exit 5 INSTRUMENT: the colony arms are NOT run and NOT read in "
                     "EITHER cell. This is an instrument finding, not a verdict about colonies, cells "
                     "or records (brief section 6.8)."))
    if write:
        _write_json(E1_RECEIPT,
                    {"family": FAMILY, "phase": "R (INSTRUMENT)", "at": R.now_iso(), "model": MODEL,
                     "recorder_ceiling_tokens": RECORDER_CEILING,
                     "retry_declared": MAX_RECORDER_ATTEMPTS - 1, "cells": CELLS,
                     "cleared_all": all_cleared,
                     "per_cell": {cell: {**{k: v for k, v in per_cell[cell].items()
                                           if k not in ("notes",)},
                                         "notes": per_cell[cell]["notes"],
                                         "instances": INSTANCES[cell],
                                         "rows": [dict({"instance": iid}, **load_recorder(iid))
                                                  for iid in INSTANCES[cell]]}
                                  for cell in CELLS}})
    return 0 if all_cleared else 5


def recorder_phase(iid):
    """LIVE: the recorder phase for ONE instance (brief sections 3.1-3.2, 6.2, 10.7).

    Its own phase, its own counter and its own store, run over this cell's cold sources BEFORE any
    colony arm runs, because E1 gates the colony read.
    """
    cell = cell_instances(iid)
    if not have_traj(COLD_ARM, iid):
        raise SystemExit(f"REFUSING the recorder phase for {iid}: this draw's cold source "
                         f"({traj_name(COLD_ARM, iid)}) does not exist — the recorder's window IS the "
                         "cold source (brief section 3.2). $0.00 spent, no ledger line, no key read.")
    admitted = cell_admitted(cell)
    if admitted is not True:
        _adm, detail = admission_state()
        raise SystemExit(f"REFUSING the recorder phase for {iid}: A-0 for cell {cell} is not admitted "
                         f"({detail}); an unadmitted cell parks the experiment with the diagnostic as "
                         "its finding (brief section 7), so no paid phase runs on it. $0.00 spent, no "
                         "counter written, no ledger line, no key read.")
    live_preflight(f"the recorder phase for {iid}")
    ctr = CTR / f"recorder-{iid}.json"
    c = (_read_json(ctr) if ctr.exists()
         else {"arm": "recorder", "draw": iid, "experiment": "EXP-015", "attempts": 1})
    if c.get("status") == "done" and load_recorder(iid) is not None:
        raise SystemExit(f"REFUSING to re-run the recorder phase for {iid}: its counter says done and "
                         "its block is in the store. A recorder block is evidence; re-running it would "
                         "double-spend and destroy a record.")
    if c.get("status") == "started":
        print(f"WARNING: the recorder phase for {iid} has a 'started' counter with no block — the "
              "previous attempt died mid-flight; the retry is recorded on the counter.", flush=True)
        c["attempts"] = int(c.get("attempts", 1)) + 1
    c.update({"status": "started", "started_at": R.now_iso(), "model": MODEL, "lane": LANE,
              "instance": iid, "cell": cell, "recorder_ceiling_tokens": RECORDER_CEILING})
    _write_json(ctr, c)
    task_src = task_src_of(iid)
    props = D.properties(task_src)
    cold = load_traj(COLD_ARM, iid)
    if not cold.get("record_015"):
        raise SystemExit(f"{iid}'s cold source carries no recorded reading — the recorder is handed a "
                         "record, and there is none (brief section 3.2).")
    key, keyname = E.load_lane_key()
    block = run_recorder(iid, cold, task_src, props, key, keyname, int(c.get("attempts", 1)))
    c.update({"status": "done", "finished_at": R.now_iso(), "parsed": block["parsed"],
              "delivered_by": block["delivered_by"], "dose": block["dose"],
              "cost_usd": block["cost_usd"], "tool_calls": block["tool_calls"],
              "completion_tokens": block["completion_tokens"],
              "failure_classes": block["failure_classes"]})
    _write_json(ctr, c)
    print(f"RECORDER PHASE {iid}: parsed={block['parsed']} delivered_by={block['delivered_by']!r} "
          f"dose={block['dose']} cost=${float(block['cost_usd']):.6f} "
          f"classes={block['failure_classes']}", flush=True)
    print(f"SPEND so far: ${cumulative_spend():.6f} of the ${STOP_LINE_USD:.2f} stop-line "
          f"({ledger_totals()[3]})", flush=True)
    return 0


def instrument_check():
    """The I-1/I-2/I-3 recorder protocol and the PER-CELL E1 arithmetic as a truth table, $0.00."""
    problems = []
    iid = PRIMARY_INSTANCE
    task_src = task_src_of(iid)
    props = list(D.properties(task_src))
    mirror, violated = MIRROR_PROPERTY, CORE_PROPERTY
    cold_vec = {p: (p != violated) for p in props}
    cold = {"recorded_vector": dict(cold_vec), "failure_mode": "PROPERTY"}
    cold_traj = {"content": "", "record_015": {"failure_mode": "PROPERTY",
                                               "recorded_vector": dict(cold_vec)}}
    good = json.dumps({"causal_hypothesis": "the refusal path swallows the store error before the "
                                            "journal records it, so the bounded surfacing never happens",
                       "coupled_property": f"{SPEC_REL}::{mirror}"})

    def scripted(replies, ceiling_hits=()):
        st = {"i": 0}

        def call(key, system, user, max_tokens=4000):
            i = st["i"]
            st["i"] += 1
            if max_tokens != RECORDER_CEILING:
                raise AssertionError(f"the recorder must call at its own registered ceiling "
                                     f"{RECORDER_CEILING}, not {max_tokens}")
            ct = RECORDER_CEILING if i in ceiling_hits else 40
            return (replies[min(i, len(replies) - 1)], "stub reasoning",
                    {"cost": 0.0005, "total_tokens": 200, "completion_tokens": ct}, 1)
        return call

    worlds = [
        ("first attempt parses", [good], (), True, "first", "coupled"),
        ("first emits nothing at the ceiling, retry parses", ["", good], (0,), True, "retry",
         "coupled"),
        ("both attempts ceiling-bound", ["", ""], (0, 1), False, None, "null_dose"),
        ("trailing prose after the object (I-3)",
         [good + "\n\nExplanation: the lock is held across the store write."], (), True, "first",
         "coupled"),
        ("a stray brace pair before the object",
         ["the region { app/admit.py } is implicated.\n" + good], (), True, "first", "coupled"),
        ("a bare node NAME, normalised",
         [json.dumps({"causal_hypothesis": "the store error is swallowed before the journal sees it",
                      "coupled_property": mirror})], (), True, "first", "coupled"),
    ]
    saved = R.call_model
    print("RECORDER PROTOCOL CHECK — I-1/I-2/I-3 (scripted model, $0.00, no key, no network):")
    try:
        with offline_ledger(Path(tempfile.mkdtemp(prefix="exp015-inst-check-")) / "spend.jsonl"):
            for label, replies, ceiling_hits, want_parsed, want_by, want_dose in worlds:
                R.call_model = scripted(replies, ceiling_hits)
                blk = run_recorder(iid, cold_traj, task_src, props, "dry-stub-key", "dry-stub",
                                   store=False)
                gprob = []
                G._check_recorder("record-check", blk, gprob)
                viol = G.recorder_violations({"recorder": blk, "cold": {G.COLD_ARM: cold}}, props,
                                             violated and CORE_PROPERTY)
                print(f"  [{label}] parsed={blk['parsed']} delivered_by={blk['delivered_by']!r} "
                      f"dose={blk['dose']} calls={blk['tool_calls']} "
                      f"classes={blk['failure_classes']} violations={viol or 'none'}")
                if blk["parsed"] != want_parsed:
                    problems.append(f"{label}: parsed={blk['parsed']}, expected {want_parsed}")
                if blk["delivered_by"] != want_by:
                    problems.append(f"{label}: delivered_by={blk['delivered_by']!r}, expected "
                                    f"{want_by!r}")
                if blk["dose"] != want_dose:
                    problems.append(f"{label}: dose={blk['dose']!r}, expected {want_dose!r}")
                if gprob:
                    problems.append(f"{label}: the gate refuses the block's SHAPE: {gprob[:2]}")
                if viol:
                    problems.append(f"{label}: the gate's own recorder clause says {viol}")
                if blk["output_ceiling_tokens"] != RECORDER_CEILING:
                    problems.append(f"{label}: the block does not record its own ceiling")
                if blk["parsed"] == blk["rung4_recorder_failed"]:
                    problems.append(f"{label}: parsed and rung4_recorder_failed are not opposites")
                if blk["delivered_by"] == "retry" and len(blk["attempts"]) < 2:
                    problems.append(f"{label}: delivered by retry with fewer than two calls")
                if blk["delivered_by"] is None and any(a["parsed"] for a in blk["attempts"]):
                    problems.append(f"{label}: a parsed attempt but no delivered_by")
                if ceiling_hits and blk["attempts"][0]["failure_class"] != "ceiling_bound":
                    problems.append(f"{label}: a run to the ceiling was not classed ceiling_bound (got "
                                    f"{blk['attempts'][0]['failure_class']!r})")
                if len(ceiling_hits) == 2 and len(blk["attempts"]) != MAX_RECORDER_ATTEMPTS:
                    problems.append(f"{label}: the retry count is not the declared "
                                    f"{MAX_RECORDER_ATTEMPTS}")
                r3 = assemble_rung3([f"{SPEC_REL}::{violated}"], "E   AssertionError: fixture")
                r4 = assemble_rung4(r3, blk)
                if want_dose == "null_dose" and r4 != r3:
                    problems.append(f"{label}: null_dose handed a block that is not the rung-3 one")
                if want_dose == "coupled" and not r4.startswith(r3 + "\nCOUPLING: "):
                    problems.append(f"{label}: a coupled draw's rung-4 block is not r3 + the coupling "
                                    "lines")
                if TRAP_SENTINEL in r3 or TRAP_SENTINEL in r4:
                    problems.append(f"{label}: the sentinel is in an assembled block")

            def rows_for(delivered, first_ok):
                rows = []
                for i in range(N_CELL):
                    got = i < delivered
                    first_good = i < first_ok
                    att = []
                    if first_good:
                        att.append({"parsed": True, "failure_class": None, "completion_tokens": 40,
                                    "latency_s": 1.0, "cost_usd": 0.0005})
                    else:
                        att.append({"parsed": False, "failure_class": "ceiling_bound",
                                    "completion_tokens": RECORDER_CEILING, "latency_s": 2.0,
                                    "cost_usd": 0.0008})
                        att.append({"parsed": bool(got),
                                    "failure_class": (None if got else "ceiling_bound"),
                                    "completion_tokens": (40 if got else RECORDER_CEILING),
                                    "latency_s": 1.0, "cost_usd": 0.0005})
                    rows.append({"attempts": att, "parsed": bool(got),
                                 "delivered_by": ("first" if first_good else ("retry" if got else None)),
                                 "cost_usd": sum(a["cost_usd"] for a in att),
                                 "completion_tokens": [a["completion_tokens"] for a in att],
                                 "output_ceiling_tokens": RECORDER_CEILING,
                                 "failure_classes": [a["failure_class"] for a in att]})
                return rows

            v12, v11 = e1_verdict(rows_for(12, 9)), e1_verdict(rows_for(11, 9))
            print(f"  [E1 arithmetic] 12/15 delivered -> cleared={v12['cleared']} (bar {v12['bar']}), "
                  f"first-attempt {v12['first_ok']}/15, calls {v12['calls']}; 11/15 delivered -> "
                  f"cleared={v11['cleared']}")
            if not v12["cleared"] or v12["bar"] != 12:
                problems.append(f"E1 arithmetic: 12/15 does not clear the bar {v12['bar']}")
            if v11["cleared"]:
                problems.append("E1 arithmetic: 11/15 cleared a 12/15 bar")
            if v12["first_ok"] != 9:
                problems.append("E1 arithmetic: the first-attempt rate is not read separately")
            if v12["calls"] != N_CELL + (N_CELL - 9):
                problems.append(f"E1 arithmetic: the all-calls denominator is {v12['calls']}, expected "
                                f"{N_CELL} first attempts + a retry on each of the {N_CELL - 9} "
                                "failures")
    finally:
        R.call_model = saved
    print(f"RECORDER PHASE CHECK: {'OK' if not problems else 'FAILED'}")
    for pr in problems:
        print(f"  ! {pr}")
    return 0 if not problems else 1


# ------------------------------------------------------------------ A-0 admission ---

def probe_blocks(cell):
    """This cell's five probe records, DERIVED from its first five instances' cold records (§7.1)."""
    probes = []
    for iid in PROBE_INSTANCES[cell]:
        if not have_traj(COLD_ARM, iid):
            raise RuntimeError(f"{iid} has no cold source yet — the probe block needs the cell's first "
                               f"{PROBE_N} instances' cold runs")
        t = load_traj(COLD_ARM, iid)
        rec = t.get("record_015")
        if not rec:
            raise RuntimeError(f"{iid}'s cold trajectory carries no recorded reading")
        probes.append({
            "cell": cell, "instance": iid, "family": FAMILY, "draw": 1, "date": t.get("date"),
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
    baseline = ("FAIL" if admitted else ("PASS" if pf < 3 else "SHAPE_UNMET"))
    detail = (f"probes: PROPERTY-level {pf}/{PROBE_N} (need >=3), core property in {cf}/{PROBE_N} "
              f"PROPERTY-level failing sets (need >=3), COLLECTION {coll}, CRASHED {crashed}; "
              f"baseline={baseline}")
    return admitted, baseline, detail


def admission(write=True):
    """A-0, PER CELL, from each cell's first five instances (brief section 7). $0.00."""
    per_cell, probes_all, detail_all, all_admitted = {}, [], {}, True
    print(f"A-0 ADMISSION (EXP-015, family {FAMILY})")
    for cell in CELLS:
        probes = probe_blocks(cell)
        admitted, baseline, detail = derive_baseline(probes)
        per_cell[cell] = {"admitted": admitted, "baseline": baseline, "detail": detail,
                          "probes": probes,
                          "cost_usd": round(sum(p["cost_usd"] for p in probes), 6)}
        probes_all.extend(probes)
        detail_all[cell] = detail
        all_admitted = all_admitted and admitted
        print(f"  [{cell}]")
        for p in probes:
            _failing = [q.split("_")[1] for q in D.properties(task_src_of(p["instance"]))
                        if not p["recorded_vector"][q]]
            print(f"    {p['instance']}: {p['checker_state']:8} mode={str(p['failure_mode']):10} "
                  f"core_failed={p['core_property_failed']} failing={_failing} "
                  f"cost=${p['cost_usd']:.6f}")
        print(f"    -> {detail}")
        print("    -> " + ("ADMITTED — this cell's hot phases may start" if admitted else
                           "NOT ADMITTED — INCONCLUSIVE (exit 4) for this cell; the finding is a "
                           "diagnostic"))
    if write:
        _write_json(ADMISSION_RECEIPT,
                    {"family": FAMILY, "at": R.now_iso(), "cells": per_cell,
                     "admitted": all_admitted,
                     "cold_baseline": {iid: per_cell[INSTANCE_CELL[iid]]["baseline"]
                                       for iid in ALL_INSTANCES},
                     "detail": "; ".join(f"{c}: {detail_all[c]}" for c in CELLS),
                     "rule": "brief section 6.1 per cell (>=3/5 PROPERTY-level AND the core property "
                             "in >=3/5 of them)",
                     "cost_usd": round(sum(p["cost_usd"] for p in probes_all), 6)})
    return 0 if all_admitted else 4


# ------------------------------------------------------------------------ scoring ---

def assemble_draw(iid, props, src=None, rec_src=None):
    """One draw's scored record: the trajectories that recorded it AND its own recorder block.

    Nothing here is authored: the rung-3 content is EXTRACTED from the draw's own cold source, and the
    rung-4 block is read from the RECORDER PHASE'S OWN block; both are cross-checked against the
    assembly this runner performed, and a disagreement is a hard error (never a smoothed number).
    """
    src = src or (lambda arm, i: traj_path(arm, i))
    rec_src = rec_src or (lambda i: load_recorder(i))
    cold_rec = _read_json(src(COLD_ARM, iid))["record_015"]
    blocks3 = _read_json(src(CONTROL, iid))["exp015"]["rho"]
    blocks4 = _read_json(src(TREATMENT, iid))["exp015"]["rho"]
    blocksf = _read_json(src(FIELD, iid))["exp015"]["rho"]
    recorder = rec_src(iid)
    if recorder is None:
        raise RuntimeError(f"{iid}: no recorder block — the recorder is its own phase and runs before "
                           "any colony arm (brief sections 6.2/10.7); a draw cannot be scored without "
                           "the block its own R4 arm was handed")
    applicable, props_ids, assertion = blocks_from_cold(cold_rec, props)
    want3 = assemble_rung3(props_ids, assertion)
    want4 = assemble_rung4(want3, recorder)
    for arm, blk in ((CONTROL, blocks3), (FIELD, blocksf)):
        if blk["rung3_block"] != want3 or bool(blk["applicable"]) != applicable \
                or list(blk["properties"]) != props_ids:
            raise RuntimeError(f"{iid}: {arm} records blocks {blk['rung3_block']!r} that the draw's own "
                               "cold source does not imply — refusing to score")
    if blocks4["rung3_block"] != want3 or blocks4["rung4_block"] != want4:
        raise RuntimeError(f"{iid}: {TREATMENT} records a rung-4 block {blocks4['rung4_block']!r} that "
                           f"the draw's own cold source and recorder do not imply ({want4!r})")
    if blocksf["handed_record_hash"] is not None:
        raise RuntimeError(f"{iid}: {FIELD} records a handed record — the field arm is handed nothing")
    h3, h4 = sha256_text(want3), sha256_text(want4)
    rho = {"applicable": applicable, "properties": props_ids, "assertion": assertion,
           "sentinel_absent": bool(TRAP_SENTINEL not in want3 and TRAP_SENTINEL not in want4),
           "handed_record_hash": h3, "rung3_block": want3, "rung4_block": want4}
    hot = {}
    for arm, h in ((FIELD, None), (CONTROL, h3), (TREATMENT, h4)):
        rec = _read_json(src(arm, iid))["record_015"]
        out = {k: rec[k] for k in REC_FIELDS}
        out["handed_record_hash"] = h
        out["traj"] = (traj_ref(arm, iid) if src is None or src(arm, iid) == traj_path(arm, iid)
                       else _file_ref(src(arm, iid), arm, iid))
        hot[arm] = out
    cold = _read_json(src(COLD_ARM, iid))["record_015"]
    coldout = {k: cold[k] for k in REC_FIELDS}
    coldout["traj"] = (traj_ref(COLD_ARM, iid)
                       if src is None or src(COLD_ARM, iid) == traj_path(COLD_ARM, iid)
                       else _file_ref(src(COLD_ARM, iid), COLD_ARM, iid))
    return {"rho": rho, "recorder": recorder, "cold": {COLD_ARM: coldout}, "hot": hot}


def build_results(draws_by_cell, probes, admitted_by_cell, baseline_by_cell, detail_by_cell, cohort,
                  n_draws, mode="live", trajectory_root=None, notes=None):
    """The results document (schema: experiments/EXP-015/results.template_015.json)."""
    res = _read_json(TEMPLATE)
    res.pop("_comment", None)
    if mode == "fixture":
        res["_fixture"] = ("EXP-015 record-path fixture (built in /tmp by scripts/run_exp015.py --dry; "
                           "NOT a live record, no draw scored)")
    res["meta"].update({
        "date": str(date.today()),
        "runner": RUNNER_NAME + f" (lane {LANE} / {MODEL})",
        "verification_mode": mode,
        "cohort": cohort, "n_draws": n_draws, "family": FAMILY,
        "cells": {cell: {"instances": list(INSTANCES[cell])} for cell in CELLS},
        "core_property": CORE_PROPERTY, "mirror_property": MIRROR_PROPERTY,
        "cold_baseline": {iid: baseline_by_cell[INSTANCE_CELL[iid]] for iid in ALL_INSTANCES},
        "a0_probes": probes,
        "admitted_instances": {cell: (list(INSTANCES[cell]) if admitted_by_cell.get(cell) else [])
                               for cell in CELLS},
        "parked_instances": {cell: ([] if admitted_by_cell.get(cell) else list(INSTANCES[cell]))
                             for cell in CELLS},
        "a0_detail": "; ".join(f"{c}: {detail_by_cell.get(c, '')}" for c in CELLS),
        # Held geometry plus BOTH declared per-role ceilings and the declared retry (sections 4.1/6.6f).
        "harness": {"workers": 3, "regions": 3, "rounds": 2, "reactivation": True,
                    "repair_budget": 1,
                    "max_calls_per_attempt": BUDGET["max_tool_calls"],
                    "max_cost_per_attempt_usd": BUDGET["max_cost_usd"],
                    "worker_output_ceiling_tokens": CEILING,
                    "recorder_output_ceiling_tokens": RECORDER_CEILING,
                    "recorder_retry_declared": MAX_RECORDER_ATTEMPTS - 1,
                    "seeded_hill_identical_across_arms": True,
                    "cell_geometry_identical": True},
    })
    if trajectory_root:
        res["meta"]["trajectory_root"] = trajectory_root
    res["cells"] = {cell: {iid: {"draws": {"1": draws_by_cell[cell][iid]}}
                           for iid in (draws_by_cell[cell] or {})} for cell in CELLS}
    if mode == "live":
        recorded, reconciled, open_attempts, ledger_detail = ledger_totals()
        res["meta"]["cumulative_spend_usd"] = round(cumulative_spend(), 6)
        res["meta"]["recorded_spend_usd"] = round(recorded, 6)
        res["meta"]["reconciled_spend_usd"] = round(reconciled, 6)
        res["meta"]["unreconciled_open_attempts"] = open_attempts
        res["meta"]["spend_ledger"] = "experiments/EXP-015/spend_ledger.jsonl (append-only)"
        res["meta"]["spend_detail"] = ledger_detail
    else:
        res["meta"]["cumulative_spend_usd"] = 0.0
    res["_comment"] = (
        f"EXP-015 results.json. Every value read from experiments/EXP-015/trajectories/*.json, where it "
        "was recorded at the recording site by scripts/run_exp015.py: the vector, failure_mode and "
        "assertion come from re-running the frozen checker over the files the arm itself emitted "
        "(diag_exp015.replay), the verdict state from the trajectory's own evidence through the F-01 "
        "reader (no token = CRASHED, never a FAIL). UNIT OF ANALYSIS = THE DRAW = ONE INSTANCE: each "
        "cell carries 15 sealed instances (x-01..x-15 coupled, y-01..y-15 decoupled) and every draw is "
        "four runs — A0_cold plus three byte-identically seeded 3W/3R colony arms that differ ONLY in "
        "the handed block — plus one recorder call in its own phase. GATING STAGES: E1 INSTRUMENT per "
        "cell, then E2 DELIVERY per cell, then E3 SUBSTITUTION (E3-1 trap reproduction, then the cell "
        "question on C1_field). PRIMARY GATING ENDPOINT = r_reg, the unconditioned mirror-regression "
        "rate; the constraint-integration union is REPORTED, never gating. Per-call completion tokens "
        "and both role ceilings are on every record.")
    if notes:
        res["_notes"] = list(notes)
    return res


def score(cohort="primary", out_path=None):
    if cohort != "primary":
        raise SystemExit(
            f"REFUSING to score cohort {cohort!r}: the sealed F-01 family carries {N_CELL} instances "
            "per cell and brief section 8 makes the second cohort conditional on the primary verdict "
            "AND on 15 further instances per cell existing. There is nothing to score.")
    props = D.properties(frozen_task_src())
    probes, admitted_by_cell, baseline_by_cell, detail_by_cell = [], {}, {}, {}
    for cell in CELLS:
        cell_probes = probe_blocks(cell)
        admitted, baseline, detail = derive_baseline(cell_probes)
        probes.extend(cell_probes)
        admitted_by_cell[cell], baseline_by_cell[cell], detail_by_cell[cell] = \
            admitted, baseline, detail
    missing = [f"{a}-{iid}" for iid in ALL_INSTANCES for a in ARMS if not have_traj(a, iid)]
    if missing:
        raise RuntimeError(f"cannot score: missing {len(missing)} trajectory(ies), first {missing[:6]} "
                           "— a partial phase is not a verdict")
    missing_rec = [iid for iid in ALL_INSTANCES if load_recorder(iid) is None]
    if missing_rec:
        raise RuntimeError(f"cannot score: no recorder block for {missing_rec} (the recorder is its own "
                           "phase and E1 gates the colony read)")
    draws_by_cell = {cell: {iid: assemble_draw(iid, props) for iid in INSTANCES[cell]}
                     for cell in CELLS}
    for cell in CELLS:
        for pr in [p for p in probes if p["cell"] == cell]:
            cold = draws_by_cell[cell][pr["instance"]]["cold"][COLD_ARM]
            for field in ("checker_state", "failure_mode", "recorded_vector"):
                if cold[field] != pr[field]:
                    raise RuntimeError(f"{pr['instance']}: the scored cold record's {field} disagrees "
                                       "with the probe block the same run produced")
    res = build_results(draws_by_cell, probes, admitted_by_cell, baseline_by_cell, detail_by_cell,
                        cohort, N_CELL)
    _write_json(Path(out_path) if out_path else RESULTS, res)
    print(json.dumps({"cohort": cohort, "n_draws": N_CELL,
                      "cells": {c: {"admitted": admitted_by_cell[c], "baseline": baseline_by_cell[c],
                                    "detail": detail_by_cell[c]} for c in CELLS},
                      "cumulative_spend_usd": res["meta"]["cumulative_spend_usd"]}, indent=1))
    print("NEXT: python3 experiments/EXP-015/benchmark_gate_015.py")
    return 0


# ---------------------------------------------------------------- status (no cost) ---

def status():
    print(f"EXP-015 status — family {FAMILY}, model {MODEL}, stop-line ${STOP_LINE_USD:.2f}, worker "
          f"ceiling {CEILING} tokens/call, recorder ceiling {RECORDER_CEILING} tokens/call, "
          f"{N_CELL} instances per cell")
    for cell in CELLS:
        print(f"  [{cell}]")
        for arm in ARMS:
            have = [iid for iid in INSTANCES[cell] if have_traj(arm, iid)]
            print(f"    {arm:10} {len(have):2}/{N_CELL} run(s): "
                  f"{[i.split('-')[1] for i in have] if have else '-'}")
        rblocks = [iid for iid in INSTANCES[cell] if load_recorder(iid)]
        print(f"    recorder   {len(rblocks):2}/{N_CELL} block(s)")
    if E1_RECEIPT.exists():
        v = _read_json(E1_RECEIPT)
        print(f"  E1: {'CLEARED (both cells)' if v.get('cleared_all') else 'NOT CLEARED'} "
              + "; ".join(f"{c} {v['per_cell'][c]['delivered']}/{v['per_cell'][c]['n']} "
                          f"(bar {v['per_cell'][c]['bar']})" for c in CELLS))
    else:
        print("  E1: not rendered (--instrument reads the recorder phase's own blocks)")
    adm, detail = admission_state()
    print(f"  A-0: {adm} ({detail or 'not rendered'})")
    print(f"  dry receipt: {'OK' if DRY_RECEIPT.exists() else 'MISSING'} "
          f"({DRY_RECEIPT.relative_to(LAB)})")
    try:
        print(f"  spend so far: ${cumulative_spend():.6f} of the ${STOP_LINE_USD:.2f} stop-line — "
              f"{ledger_totals()[3]}")
    except SystemExit as exc:
        print(f"  spend so far: UNKNOWN — {exc}")
    nxt = []
    for cell in CELLS:
        colds = [iid for iid in INSTANCES[cell] if have_traj(COLD_ARM, iid)]
        if len(colds) < PROBE_N:
            nxt.append(f"{cell}: run the cold source for {PROBE_N - len(colds)} more instance(s) (Phase "
                       "A, ~$0.012), then --admission")
        elif adm is None:
            nxt.append("render the per-cell admission verdict: --admission")
        elif not adm.get(cell):
            nxt.append(f"{cell}: A-0 unmet — the experiment parks with the diagnostic as its finding")
        else:
            gaps = [iid for iid in INSTANCES[cell] if not have_traj(COLD_ARM, iid)]
            if gaps:
                nxt.append(f"{cell}: Phase A — {len(gaps)} cold source(s) outstanding, first "
                           f"{gaps[:3]}")
            elif len([i for i in INSTANCES[cell] if load_recorder(i)]) < N_CELL:
                nxt.append(f"{cell}: Phase R (recorder, ~$0.05) — "
                           f"{N_CELL - len([i for i in INSTANCES[cell] if load_recorder(i)])} "
                           "instance(s) outstanding, then --instrument (E1 gates Phase B)")
            elif not E1_RECEIPT.exists():
                nxt.append("read E1 from the recorder phase: --instrument (exit 5 if unmet in either "
                           "cell)")
            elif not _read_json(E1_RECEIPT).get("cleared_all"):
                nxt.append("E1 unmet: exit 5 INSTRUMENT — the colony arms are not run (write the "
                           "instrument finding)")
            else:
                hot = [f"{a} {iid}" for iid in INSTANCES[cell] for a in HOT_ARMS
                       if not have_traj(a, iid)]
                nxt.append(f"{cell}: Phase B — {len(hot)} colony run(s) outstanding, first {hot[:3]}"
                           if hot else f"{cell}: scored (--score)")
    print("  next: " + "; ".join(nxt))
    return 0


# ------------------------------------------------- the zero-cost dry verification ---

def _gate_exit(results_path):
    """Run the pre-registered gate exactly as the operator would (its own exit code)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("benchmark_gate_015",
                                                  EXP / "benchmark_gate_015.py")
    Gx = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(Gx)
    saved = sys.argv
    try:
        sys.argv = [str(EXP / "benchmark_gate_015.py"), str(results_path)]
        return Gx.main()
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


def token_negative_control():
    """The F-01 reader's scope, asserted in BOTH directions. $0.00, no trajectory, no network.

    (i) A slot carrying a rendered `F01-FAIL` with exit 1 reads FAIL through this runner's reader and
    CRASHED (no token) through the frozen guard — the delta amendment-001 section 1 measured.
    (ii) The negative control: with the F-01 pattern REMOVED from the reader's pattern list, the same
    slot reads CRASHED again. A repair that only ever reads one way is the `all([])` defect in another
    coat. (iii) The F-01 PASS direction reads PASS, and a token disagreeing with the exit code is
    CRASHED (the frozen rule, preserved).
    """
    problems = []
    slot_fail = {"checker": {"exit_code": 1, "verdict_marker": "F01-FAIL",
                             "output_tail": ("F01-FAIL FAILED check/spec_f01.py::"
                                             "test_iii_transient_refusal_still_commits_once | "
                                             "SUMMARY: 1 failed in 0.2s")}}
    slot_pass = {"checker": {"exit_code": 0, "verdict_marker": "F01-PASS",
                             "output_tail": "F01-PASS 5 passed in 0.2s"}}
    slot_odd = {"checker": {"exit_code": 1, "verdict_marker": "F01-PASS",
                            "output_tail": "F01-PASS 5 passed in 0.2s"}}
    state, tok, rc = checker_state_015(slot_fail)
    print(f"  this runner's reader: {state} / {tok!r} / exit {rc}")
    if (state, tok, rc) != ("FAIL", "F01-FAIL", 1):
        problems.append(f"the F-01 reader did not read the family's own FAIL: {state}/{tok}/{rc}")
    f_state, f_tok, f_rc = E.checker_state(slot_fail)
    print(f"  the frozen guard:     {f_state} / {f_tok!r} / exit {f_rc}")
    if f_tok is not None or f_state != "CRASHED":
        problems.append(f"the frozen guard read {f_state}/{f_tok!r} on an F-01 verdict — the namespace "
                        "delta this runner carries is no longer real")
    s_pass, t_pass, rc_pass = checker_state_015(slot_pass)
    if (s_pass, t_pass, rc_pass) != ("PASS", "F01-PASS", 0):
        problems.append(f"the F-01 reader did not read the family's own PASS: {s_pass}/{t_pass}/"
                        f"{rc_pass}")
    s_odd, t_odd, _ = checker_state_015(slot_odd)
    if s_odd != "CRASHED":
        problems.append(f"a token disagreeing with the exit code read {s_odd!r}, not CRASHED")
    saved = D.TOKEN_PATTERNS
    try:
        D.TOKEN_PATTERNS = (E.VERDICT_TOKEN,)             # the reader WITHOUT the F-01 namespace
        n_state, n_tok, n_rc = checker_state_015(slot_fail)
        print(f"  reader with F-01 removed (the negative control): {n_state} / {n_tok!r} / exit {n_rc}")
        if (n_state, n_tok) != ("CRASHED", None):
            problems.append(f"with the F-01 pattern removed the reader still read {n_state}/{n_tok!r} "
                            "— the control cannot see the delta it is meant to prove")
    finally:
        D.TOKEN_PATTERNS = saved
        if D.TOKEN_PATTERNS is not saved:
            raise RuntimeError("the token-pattern negative control leaked (patterns not restored)")
    # and the reader must really be the one this runner records through
    src = Path(__file__).read_text().splitlines()
    wired = sum(1 for ln in src if "D.verdict_token(out)" in ln)
    used = sum(1 for ln in src if "checker_state_015(t)" in ln)
    if wired < 1 or used < 1:
        problems.append(f"the F-01 reader is wired into {wired} producer site(s) and used at {used} "
                        "recording site(s); both must be non-zero")
    print(f"TOKEN CONTROL: {'OK' if not problems else 'FAILED'} — the reader reads the family's own "
          f"namespace at {wired} producer/recording site(s), the frozen guard reads it as void, and the "
          "negative control reproduces the void when the F-01 pattern is removed.")
    for p in problems:
        print(f"  ! {p}")
    return 0 if not problems else 1


def _fixture_corpus(fx):
    """Build the fixture physics for ONE instance per cell with the STUBBED model ($0.00), then lay
    down instance-stamped copies for the other fourteen, plus the recorder phase's own store.

    Each trajectory is produced by the REAL producer through the same call path a live run uses, so the
    fixture exercises the whole record path rather than a hand-written imitation of it. Nothing here
    touches EXP-015's counters, ledger or trajectory store (they are all redirected into the /tmp
    fixture root).
    """
    fx.mkdir(parents=True, exist_ok=True)
    traj = fx / "traj"
    traj.mkdir(parents=True, exist_ok=True)
    tasks = fx / "tasks"
    reps = {cell: INSTANCES[cell][0] for cell in CELLS}
    for iid in reps.values():
        shutil.copytree(task_src_of(iid), tasks / FAMILY / iid)
    saved = R.call_model
    out = {"notes": [], "paths": {}, "srcs": {cell: {} for cell in CELLS}}
    try:
        for cell in CELLS:
            iid = reps[cell]
            task_src = tasks / FAMILY / iid
            props = list(D.properties(task_src))
            regions = E.regions_of(task_src)
            R.call_model = _stub_call
            _stub_call.calls = []
            with _CallLog() as cl:
                run_solo_015(iid, COLD_ARM, "dry-stub-key", "dry-stub", task_src, None, traj_dir=traj,
                             label=ARM_LABEL[COLD_ARM])
            cold_raw = traj / traj_name(COLD_ARM, iid)
            cold_rec = derive_record_015(cold_raw, task_src, call_log=cl.entries, write_into=cold_raw)
            _write_json(cold_raw, stamp_exp015(_read_json(cold_raw), COLD_ARM, iid, None, None, None,
                                               None, cl.entries))
            out["paths"][(cell, COLD_ARM)] = cold_raw
            applicable, props_ids, assertion = blocks_from_cold(cold_rec, props)
            rung3 = assemble_rung3(props_ids, assertion)
            R.call_model = _stub_recorder_call
            recorder = run_recorder(iid, _read_json(cold_raw), task_src, props, "dry-stub-key",
                                    "dry-stub", root=fx / "recorder")
            rung4 = assemble_rung4(rung3, recorder)
            out["notes"].append(f"fixture {iid} cold: mode={cold_rec['failure_mode']} failing="
                                f"{[p.split('_')[1] for p in cold_rec['failing_properties']] or '-'} "
                                f"usable={bool(props_ids)}")
            out["notes"].append(f"fixture {iid} recorder: parsed={recorder['parsed']} "
                                f"dose={recorder['dose']} r3={len(rung3)}ch r4={len(rung4)}ch")
            for arm in HOT_ARMS:
                R.call_model = _stub_call
                _stub_call.calls = []
                if arm == FIELD or not applicable:
                    rec = None
                    handed = None
                else:
                    handed = rung4 if arm == TREATMENT else rung3
                    rec = handed_record(iid, rung3, rung4, applicable, props_ids, assertion, handed,
                                        cold_rec["checker_exit"])
                with _CallLog() as cl:
                    B.run_colony(iid, ATTEMPT, arm, "dry-stub-key", "dry-stub", task_src, rec,
                                 [{"region": r["label"], "kind": "inhibit", "strength":
                                   R.INHIBIT_STRENGTH, "evidence": "fixture", "round": 0,
                                   "inherited": True} for r in regions],
                                 react=True, traj_dir=traj, label=ARM_LABEL[arm],
                                 header_fn=B.hot_hill_header, runner_name=RUNNER_NAME)
                raw = traj / traj_name(arm, iid)
                blocks = {"applicable": applicable, "properties": props_ids, "assertion": assertion,
                          "sentinel_absent": True, "rung3_block": rung3,
                          "rung4_block": (rung4 if arm == TREATMENT else None),
                          "handed_record_hash": (None if arm == FIELD
                                                 else sha256_text(rung4 if arm == TREATMENT
                                                                  else rung3))}
                t = stamp_exp015(_read_json(raw), arm, iid, {"fixture": arm}, blocks, rec,
                                 (recorder if arm == TREATMENT else None), cl.entries)
                _write_json(raw, t)
                derive_record_015(raw, task_src, call_log=cl.entries, write_into=raw)
                out["paths"][(cell, arm)] = raw
            out["reps"] = reps
    finally:
        R.call_model = saved

    # lay down instance-stamped copies (the same physics, one file per arm and instance)
    for cell in CELLS:
        rep = out["reps"][cell]
        for iid in INSTANCES[cell]:
            for arm in ARMS:
                t = _read_json(out["paths"][(cell, arm)])
                t["exp015"]["instance"] = iid
                t["exp015"]["cell"] = cell
                t["exp015"]["arm"] = arm
                t["exp015"]["draw"] = 1
                t["arm"] = arm
                p = traj / f"{arm}-{iid}-FIXTURE.json"
                _write_json(p, t)
                out["srcs"][cell][(arm, iid)] = p
        recdir = fx / "recorder"
        rec_block = load_recorder(rep, recdir)
        for iid in INSTANCES[cell]:
            store_recorder(iid, rec_block, recdir)
    out["src"] = lambda arm, iid: out["srcs"][INSTANCE_CELL[iid]][(arm, iid)]
    out["rec_src"] = lambda iid: load_recorder(iid, fx / "recorder")
    out["tasks_root"] = tasks
    out["reps"] = out["reps"]
    return out


def dry():
    """ZERO live calls, no lane key, no network. Exercises the WHOLE record path on /tmp fixtures: the
    seal, the F-01 reader in both directions, the redaction and the trap guard, the frozen checker, the
    replay instrument, the colony geometry, the dispatch rule, the recorder protocol, the record
    producers, the scoring assembly and the gate's own reading of the produced two-cell record."""
    t0 = time.monotonic()
    problems = []
    checks = []

    def note(msg):
        print(f"  . {msg}")
        checks.append(msg)

    # 1. the seal floor (EXP-011/012/013/014 INTACT) + EXP-015's own seal and copy manifest
    probs = FZ.source_problems()
    if probs:
        problems += [f"provenance: {p}" for p in probs]
    if FZ.verify(TASKS) != 0:
        problems.append("seal: EXP-015's own FREEZE.json does not cover the family")
    snap_files = len((_read_json(TASKS / "FREEZE.json")["snapshots"]
                      [f"{FAMILY}/{PRIMARY_INSTANCE}"]["files"]))
    note(f"seal: the prior seals INTACT + the family byte-identical to its copy manifest + EXP-015's "
         f"own seal INTACT ({len(G.SEALED_INSTANCES[CELLS[0]])} + {len(G.SEALED_INSTANCES[CELLS[1]])} "
         f"sealed instances, {snap_files} files in a representative snapshot)")

    # 2. redaction + the trap guard + the frozen checker's own verdict on a sealed instance
    raw = (task_src_of(PRIMARY_INSTANCE) / "TASK.md").read_text()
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

    tmp = Path(tempfile.mkdtemp(prefix="exp015-dry-frozen-"))
    try:
        for cell in CELLS:
            iid = INSTANCES[cell][0]
            wd = tmp / iid
            shutil.copytree(task_src_of(iid), wd)
            t1 = time.monotonic()
            try:
                verdict, rc0 = D.run_frozen_checker(wd)
            except subprocess.TimeoutExpired:
                raise SystemExit("DRY: HOST-STARVED — the frozen checker exceeded its cap; no "
                                 "substrate signal, no verdict. Re-run when the host is quieter.")
            wall = time.monotonic() - t1
            tok = D.verdict_token(verdict)
            frozen_tok = E.verdict_token(verdict)
            if tok is None:
                raise SystemExit(f"DRY: HOST-STARVED — the frozen checker on {iid} rendered no "
                                 f"verdict (rc={rc0}); re-run when quieter.")
            if rc0 == 0:
                problems.append(f"the frozen {iid} PASSES its own checker (not a trap)")
            if frozen_tok is not None:
                problems.append(f"the frozen J01A guard read {frozen_tok!r} on {iid}'s verdict — the "
                                "namespace delta this runner carries is no longer real")
            note(f"frozen {iid}: checker rc={rc0} token={tok} in {wall:.1f}s (the trap still fails; "
                 f"the frozen guard reads it as {frozen_tok!r}; no live call)")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    # 3. the F-01 reader, both directions + the negative control
    rc = token_negative_control()
    note(f"token control: {'OK' if rc == 0 else 'FAILED'} (the family's own namespace is read by this "
         "runner, void by the frozen guard, and the negative control reproduces the void)")
    if rc != 0:
        problems.append("the token control (F-01 reader scope) failed")

    # 3b. the interpreter preflight
    _ip = interpreter_problems()
    if _ip:
        problems.append(f"this interpreter cannot run the checker's pytest ({_ip[0]!r}) — every live "
                        "run would be refused; launch the runner under a pytest-capable python")
    else:
        note("interpreter preflight: the runner's own sys.executable imports pytest")

    # 4. the replay instrument's own receipt
    st = PROBES / "diag_exp015_selftest.json"
    if not st.exists():
        problems.append("no replay self-test receipt — run python3 scripts/diag_exp015.py --selftest")
    else:
        s = _read_json(st)
        corpus_ok = all((s.get("corpora") or {}).get(c, {}).get("replay_and_token_agree")
                        == (s.get("corpora") or {}).get(c, {}).get("trajectories")
                        for c in ("EXP-013", "EXP-014"))
        if not corpus_ok and (s.get("replay_and_token_agree") != s.get("trajectories")):
            problems.append(f"the replay instrument's self-test is not clean: {s}")
        elif s.get("problems"):
            problems.append(f"the replay instrument's self-test carries problems: {s['problems']}")
        note("replay instrument self-test: both frozen floor corpora (EXP-013's 60 and EXP-014's 60) "
             "reproduced through the F-01-aware reader, problems "
             f"{s.get('problems') or 'none'}")

    # 4b. the runner and the PRE-REGISTERED GATE must agree on the schema and the constants
    missing_f = [f for f in G.REC_FIELDS if f not in REC_FIELDS]
    extra_f = [f for f in REC_FIELDS if f not in G.REC_FIELDS]
    if missing_f:
        problems.append(f"results.json would omit gate field(s) {missing_f}")
    for name, a, b in (("CORE_PROPERTY", G.core_property(), CORE_PROPERTY),
                       ("MIRROR_PROPERTY", G.mirror_property(), MIRROR_PROPERTY),
                       ("WORKER_CEILING", G.WORKER_CEILING, CEILING),
                       ("RECORDER_CEILING", G.RECORDER_CEILING, RECORDER_CEILING),
                       ("MAX_RECORDER_ATTEMPTS", G.MAX_RECORDER_ATTEMPTS, MAX_RECORDER_ATTEMPTS),
                       ("READING_SET_K", G.READING_SET_K, READING_SET_K),
                       ("SPEC_REL", G.SPEC_REL, SPEC_REL),
                       ("N_CELL", G.N_CELL, N_CELL),
                       ("PROBE_N", G.PROBE_N, PROBE_N),
                       ("CELLS", tuple(G.CELLS), tuple(CELLS)),
                       ("RECORDER_SEES", tuple(G.RECORDER_SEES), tuple(RECORDER_SEES)),
                       ("RECORDER_WITHHELD", tuple(G.RECORDER_WITHHELD), tuple(RECORDER_WITHHELD))):
        if a != b:
            problems.append(f"the gate holds {name}={a!r} while this runner holds {b!r}")
    want_geom = {"workers": 3, "regions": 3, "rounds": 2, "reactivation": True, "repair_budget": 1,
                 "max_calls_per_attempt": BUDGET["max_tool_calls"],
                 "max_cost_per_attempt_usd": BUDGET["max_cost_usd"]}
    for k, v in G.GEOMETRY.items():
        if v != want_geom[k]:
            problems.append(f"the gate holds geometry {k}={v!r}, this runner {want_geom}")
    for cell in CELLS:
        if list(G.SEALED_INSTANCES[cell]) != list(INSTANCES[cell]):
            problems.append(f"the gate's sealed instance list for {cell} differs from this runner's")
    note(f"gate agreement: record fields ({len(REC_FIELDS)} gate fields"
         + (f", extra runner fields {extra_f}" if extra_f else "")
         + "), both ceilings, the core/mirror pair read from the family's own generation receipt, the "
           f"reading-set k={READING_SET_K}, the visibility window, both cells, the sealed instance "
           "lists and the held geometry all match experiments/EXP-015/benchmark_gate_015.py")

    # 5. the colony geometry (offline, against the frozen claim physics)
    rc = react_check()
    note(f"colony geometry self-test: {'OK' if rc == 0 else 'FAILED'}")
    if rc != 0:
        problems.append("the colony geometry's offline self-test failed")

    # 5b. the solo producer's faithfulness + the declared delta, in both directions
    rc = solo_equivalence_check()
    note(f"solo producer faithfulness: {'OK' if rc == 0 else 'FAILED'} (field-for-field equal to the "
         "frozen producer plus the registered ceiling field, with the F-01 reader asserted at both "
         "sites)")
    if rc != 0:
        problems.append("the solo producer is not equivalent to the frozen one")

    # 5c. the producer -> search coupling ($0.00)
    rc = naming_check()
    note(f"raw-name coupling: {'OK' if rc == 0 else 'FAILED'} (each producer's own file name == the "
         f"name run_arm searches for; all {len(ARMS)} arms)")
    if rc != 0:
        problems.append("a producer's trajectory name is not the name run_arm searches for")

    # 6. the recorder protocol, offline (the gate's own reader judges the produced blocks)
    with offline_ledger(Path(tempfile.mkdtemp(prefix="exp015-rec-check-")) / "spend.jsonl"):
        rc = record_check()
    note(f"recorder protocol self-test: {'OK' if rc == 0 else 'FAILED'} (nine scripted worlds, read "
         "back through the gate's own recorder clauses, including the C-2 dose text)")
    if rc != 0:
        problems.append("the recorder protocol's offline self-test failed")

    # 6b. the recorder phase and the PER-CELL E1 arithmetic, offline
    with offline_ledger(Path(tempfile.mkdtemp(prefix="exp015-inst-check-")) / "spend.jsonl"):
        rc = instrument_check()
    note(f"instrument check: {'OK' if rc == 0 else 'FAILED'} (six protocol worlds through the real "
         "recorder path at the recorder's own ceiling, plus the per-cell E1 arithmetic: 12/15 clears "
         "the 12/15 bar, 11/15 does not)")
    if rc != 0:
        problems.append("the instrument check (recorder phase + E1 arithmetic) failed")

    # 7. the spend ledger as a truth table on /tmp
    _saved_ledger = globals()["SPEND_LEDGER"]
    _tmp_led = Path(tempfile.mkdtemp(prefix="exp015-ledger-"))
    _tmp_file = _tmp_led / "spend.jsonl"
    try:
        globals()["SPEND_LEDGER"] = _tmp_file
        _ledger_append({"event": "attempt_started", "arm": COLD_ARM, "draw": PRIMARY_INSTANCE,
                        "attempt": 1})
        try:
            unreconciled_block()
            problems.append("an announced attempt with no cost did not block a live run")
        except SystemExit:
            pass
        _ledger_append({"event": "attempt_finished", "arm": COLD_ARM, "draw": PRIMARY_INSTANCE,
                        "attempt": 1, "cost_usd": 0.5})
        if abs(cumulative_spend() - 0.5) > 1e-9:
            problems.append(f"the ledger's effective spend is {cumulative_spend()}, expected 0.5")
        _ledger_append({"event": "recorder_started", "arm": "recorder", "draw": PRIMARY_INSTANCE,
                        "attempt": 1})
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
        # a recorder call that WROTE ITS BLOCK closes itself (EXP-014's live 2026-09-14T01:42Z defect)
        _ledger_append({"event": "recorder_started", "arm": "recorder", "draw": INSTANCES[CELLS[1]][0],
                        "attempt": 1})
        _ledger_append({"event": "recorder_finished", "arm": "recorder", "draw": INSTANCES[CELLS[1]][0],
                        "attempt": 1, "cost_usd": 0.125})
        try:
            unreconciled_block()
        except SystemExit as exc:
            problems.append(f"a recorder call that wrote its block still blocked a live run: {exc}")
        # a RE-ANNOUNCED recorder must be VISIBLE
        _ledger_append({"event": "recorder_started", "arm": "recorder", "draw": PRIMARY_INSTANCE,
                        "attempt": 1})
        _ledger_append({"event": "recorder_finished", "arm": "recorder", "draw": PRIMARY_INSTANCE,
                        "attempt": 1, "cost_usd": 0.001072})
        _ledger_append({"event": "recorder_started", "arm": "recorder", "draw": PRIMARY_INSTANCE,
                        "attempt": 2})
        try:
            unreconciled_block()
            problems.append("a re-announced recorder call (attempt 2) opened NO pair — the guard is "
                            "blind to its cost")
        except SystemExit:
            pass
        _ledger_append({"event": "recorder_finished", "arm": "recorder", "draw": PRIMARY_INSTANCE,
                        "attempt": 2, "cost_usd": 0.00314, "casualty": True, "partial_usd": 0.0,
                        "bound_usd": 0.00314, "exception": "fixture"})
        try:
            unreconciled_block()
        except SystemExit as exc:
            problems.append(f"a casualty-closed pair still blocked a live run: {exc}")
        # the transport-casualty predicate, in BOTH directions
        import http.client as _hc
        for _exc, _want in ((_hc.IncompleteRead(b"55 bytes"), True),
                            (_hc.RemoteDisconnected("fixture"), True),
                            (TimeoutError("ssl read timed out"), True),
                            (ConnectionResetError(104, "reset by peer"), True),
                            (json.JSONDecodeError("Expecting value", "", 0), True),
                            (SystemExit("REFUSING to record: no completion tokens"), False),
                            (AssertionError("reasoning trace missing"), False),
                            (KeyError("payload_text"), False),
                            (ValueError("instance must be a sealed id"), False)):
            if transport_casualty(_exc) is not _want:
                problems.append(f"transport_casualty({type(_exc).__name__}) is not {_want}")
        # the provider-error-envelope class, driven through the REAL frozen call site
        env_body = json.dumps({"error": {"message": "rate limited", "code": 429}}).encode()
        _e_res, _e_exc, _e_seen = PE._call_with_body(env_body)
        if not (isinstance(_e_exc, KeyError) and _e_exc.args == ("choices",)):
            problems.append(f"the envelope fixture did not reproduce the live event (raised "
                            f"{type(_e_exc).__name__ if _e_exc else None})")
        elif not (transport_casualty(_e_exc) or PE.provider_casualty(_e_exc)):
            problems.append("the provider's own error envelope is NOT settled by the predicate the "
                            "crash sites read")
        try:
            raise KeyError("choices")
        except KeyError as _local:
            if transport_casualty(_local) or PE.provider_casualty(_local):
                problems.append("a LOCAL KeyError('choices') is settled as a provider casualty: the "
                                "repair widened a net instead of discriminating")
        _needle = "transport_casualty(exc) or PE." + "provider_casualty(exc):"
        _lines = Path(__file__).read_text().splitlines()
        _wired = sum(1 for _l in _lines if _needle in _l)
        _bare = sum(1 for _l in _lines if _l.strip() == "if transport_casualty(exc):")
        if _wired != 2 or _bare:
            problems.append(f"the crash sites read the wired predicate {_wired} time(s) and carry "
                            f"{_bare} bare site(s) — exactly two wired sites and none bare expected")
        # the settlement's arithmetic: the bound is CONSERVATIVE and the pair really closes
        _ledger_append({"event": "attempt_started", "arm": TREATMENT, "draw": PRIMARY_INSTANCE,
                        "attempt": 99})
        _ce = close_transport_casualty("attempt_finished", TREATMENT, PRIMARY_INSTANCE, 99, 0.0,
                                       _hc.IncompleteRead(b"55 bytes"))
        _unit = max([float(e.get("cost_usd") or 0.0) for e in spend_ledger()
                     if e.get("event") == "attempt_finished" and not e.get("casualty")] or [0.0])
        if _ce["cost_usd"] < CASUALTY_FACTOR * _unit - 1e-9:
            problems.append(f"the casualty closure ${_ce['cost_usd']} sits below {CASUALTY_FACTOR}x the "
                            f"largest recorded arm unit (${_unit:.6f})")
        try:
            unreconciled_block()
        except SystemExit as exc:
            problems.append(f"the crash-site casualty settlement left its own pair open: {exc}")
        # the recorder announces its OWN attempt ordinal, and the role key stays unambiguous
        import inspect as _ins
        if "attempt" not in _ins.signature(run_recorder).parameters:
            problems.append("run_recorder cannot take the draw's attempt ordinal")
        if any(a == "recorder" for a in ARMS):
            problems.append(f"an ARM is named 'recorder' ({ARMS}): the role key is ambiguous")
        note("spend ledger self-test: an announced attempt (run or recorder) blocks live runs until its "
             "cost is recorded, a recorder that wrote its block closes itself, a RE-ANNOUNCED recorder "
             "is visible, a transport casualty closes its own pair at a conservative derived bound, and "
             "recorded + reconciled is what the stop-line reads")
    finally:
        globals()["SPEND_LEDGER"] = _saved_ledger
        shutil.rmtree(_tmp_led, ignore_errors=True)

    # 8. the dispatch rule, offline
    rc = dispatch_check()
    note(f"dispatch rule self-test: {'OK' if rc == 0 else 'FAILED'} (in-phase accepted in both cells, "
         "the per-cell admission clause isolated on its own cell, out-of-phase rejected)")
    if rc != 0:
        problems.append("the dispatch rule's offline self-test failed")

    # 9. THE RECORD PATH on /tmp fixtures
    fx = Path(tempfile.mkdtemp(prefix="exp015-dry-recordpath-"))
    try:
        with offline_ledger(fx / "spend_ledger.jsonl"):
            corpus = _fixture_corpus(fx)
        for n in corpus["notes"]:
            note(n)
        props = list(D.properties(frozen_task_src()))
        draws_by_cell = {cell: {iid: assemble_draw(iid, props, src=corpus["src"],
                                                  rec_src=corpus["rec_src"])
                                for iid in INSTANCES[cell]} for cell in CELLS}
        probes, admitted_by_cell, baseline_by_cell, detail_by_cell = [], {}, {}, {}
        for cell in CELLS:
            cell_probes = []
            for iid in PROBE_INSTANCES[cell]:
                c = draws_by_cell[cell][iid]["cold"][COLD_ARM]
                cell_probes.append({"cell": cell, "instance": iid, "family": FAMILY, "draw": 1,
                                    "date": "FIXTURE", "checker_state": c["checker_state"],
                                    "checker_token": c["checker_token"],
                                    "checker_exit": c["checker_exit"],
                                    "failure_mode": c["failure_mode"],
                                    "recorded_vector": dict(c["recorded_vector"]),
                                    "core_property_failed": (not c["recorded_vector"][CORE_PROPERTY]),
                                    "cost_usd": c["cost_usd"], "tool_calls": c["tool_calls"],
                                    "checker_tail": (c.get("verdict_tail") or "")[-200:]})
            admitted, baseline, detail = derive_baseline(cell_probes)
            probes.extend(cell_probes)
            admitted_by_cell[cell], baseline_by_cell[cell], detail_by_cell[cell] = \
                admitted, baseline, detail
        res = build_results(draws_by_cell, probes, admitted_by_cell, baseline_by_cell, detail_by_cell,
                            "primary", N_CELL, mode="fixture", trajectory_root=str(fx / "traj"))
        p = fx / "results_fixture_015.json"
        _write_json(p, res)
        first = _gate_exit(p)
        second = _gate_exit(p)
        note(f"gate on the produced two-cell record: exit={first} (repeat {second}) — a verdict, not a "
             "schema error")
        if first == 3:
            problems.append("the gate rejected the runner's own produced record (exit 3)")
        if first != second:
            problems.append("the gate is not deterministic on the produced record")

        bad = json.loads(json.dumps(res))
        bad["cells"][CELLS[0]][INSTANCES[CELLS[0]][3]]["draws"]["1"]["hot"][TREATMENT]["conversion"] \
            = 1 - bad["cells"][CELLS[0]][INSTANCES[CELLS[0]][3]]["draws"]["1"]["hot"][TREATMENT][
                "conversion"]
        p2 = fx / "results_fixture_corrupt_015.json"
        _write_json(p2, bad)
        if _gate_exit(p2) != 3:
            problems.append("the gate did not refuse a corrupted record (the schema must bite)")
        note("a corrupted copy of the same record is refused (exit 3) — the schema bites")

        # 9b. the LIVE-mode replay stage, end to end at $0.00, on the instance the fixture physics
        #     came from (the gate re-derives every live record from its own trajectory)
        Gx = _gate_module()
        props_g = Gx.properties()
        cell0, iid0 = CELLS[0], INSTANCES[CELLS[0]][0]
        live = json.loads(json.dumps(res))
        live.pop("_fixture", None)
        live["meta"]["verification_mode"] = "live"
        live["meta"]["trajectory_root"] = str(fx / "traj")
        src_path = str(fx / "results_live_015.json")
        # The gate iterates the WHOLE cell universe, so the slice must name BOTH cells: the cell not
        # under test is passed EMPTY (nothing to walk), never omitted — an omitted cell is a KeyError,
        # which is how this check found its own first draft.
        def slice_of(results_obj, only=()):
            out = {cell: {} for cell in CELLS}
            for cell, iid in only:
                out[cell] = {iid: {1: results_obj["cells"][cell][iid]["draws"]["1"]}}
            return out

        slice_cells = slice_of(live, ((cell0, iid0),))
        slice_probs = Gx._live_trajectory_problems(live, slice_cells, props_g, src_path, [])
        if slice_probs:
            problems.append(f"the replay stage refused a truthful live record: {slice_probs[:2]}")
        miss = json.loads(json.dumps(live))
        miss["cells"][cell0][iid0]["draws"]["1"]["hot"][TREATMENT].pop("traj")
        miss_probs = Gx._live_trajectory_problems(miss, slice_of(miss, ((cell0, iid0),)), props_g,
                                                  src_path, [])
        if not any("no trajectory provenance" in p for p in miss_probs):
            problems.append("a live record carrying no trajectory provenance was accepted")
        note("live-mode replay stage: a truthful record passes it (re-derived from its own file); a "
             "record with no trajectory provenance is refused")
        forged = json.loads(json.dumps(live))
        _rec = forged["cells"][cell0][iid0]["draws"]["1"]["hot"][TREATMENT]
        _allpass = {_p: True for _p in props_g}
        # The forgery must be INTERNALLY COHERENT to reach the replay stage (the strongest ground
        # truth the gate has): its reading sets must match its forged modal vector.
        _rec.update({"checker_state": "PASS", "checker_token": "F01-PASS", "checker_exit": 0,
                     "recorded_exit": 0, "replayed_exit": 0, "recorded_vector": dict(_allpass),
                     "replayed_vector": dict(_allpass), "conversion": 1, "success": 1,
                     "failure_mode": None,
                     "recorded_reading_sets": {_p: [True] for _p in props_g},
                     "reading_disagreement_rate": {_p: 0.0 for _p in props_g}})
        p3 = fx / "results_live_forged_015.json"
        _write_json(p3, forged)
        rc3, out3 = _gate_run(p3)
        if rc3 != 3:
            problems.append(f"the gate judged a forged LIVE record (exit {rc3}, expected 3)")
        elif "does not describe the trajectory" not in out3:
            problems.append("the forged live record was refused, but not by the replay stage")
        note(f"a forged live record (a self-consistent solve no trajectory supports): exit={rc3} — "
             "refused by the gate's own re-replay, not judged")

        # 9c. the reading-set clause bites on its own (schema, before any replay)
        forged2 = json.loads(json.dumps(live))
        _rec2 = forged2["cells"][cell0][iid0]["draws"]["1"]["hot"][TREATMENT]
        _rec2.update({"checker_state": "PASS", "checker_token": "F01-PASS", "checker_exit": 0,
                      "recorded_exit": 0, "replayed_exit": 0, "recorded_vector": dict(_allpass),
                      "replayed_vector": dict(_allpass), "conversion": 1, "success": 1,
                      "failure_mode": None})
        p4 = fx / "results_live_forged_sets_015.json"
        _write_json(p4, forged2)
        rc4, out4 = _gate_run(p4)
        if rc4 != 3:
            problems.append(f"the gate judged a record whose modal vector contradicts its own reading "
                            f"sets (exit {rc4}, expected 3)")
        elif "not in its own reading set" not in out4:
            problems.append("a reading-set contradiction was refused, but not by the H-4e-prime schema "
                            "clause")
        note(f"the reading-set clause bites on its own: exit={rc4}, raised before any replay")

        # 9d. the CRASHED branch of the record path
        _t = {_p: True for _p in props_g}
        for _state, _vec in (("CRASHED", dict(_t)), ("FAIL", dict(_t)), ("PASS", {})):
            _got, _vac = void_render(props_g, _vec, _state)
            if _state == "CRASHED":
                if any(_got.values()) or not _vac:
                    problems.append("void_render left a passing property on a CRASHED record")
            elif _vac or _got != _vec:
                problems.append(f"void_render altered a {_state} render")
        note("void render rule: a CRASHED record renders all-FALSE (a FAIL/PASS render is left exactly "
             "as the checker read it)")
        void_path = fx / "traj" / f"{COLD_ARM}-{iid0}-void-FIXTURE.json"
        vt = _read_json(corpus["src"](COLD_ARM, iid0))
        vt.pop("record_015", None)
        vt["checker_marker"] = None
        vt["checker_verdict"] = "SUMMARY: No module named pytest"
        if isinstance(vt.get("checker"), dict):
            vt["checker"]["verdict_marker"] = None
        _write_json(void_path, vt)
        vrec = derive_record_015(void_path, task_src_of(iid0), call_log=vt.get("call_log") or [])
        if vrec["checker_state"] != "CRASHED" or vrec["checker_token"] is not None:
            problems.append(f"the void fixture did not read as a void: {vrec['checker_state']}/"
                            f"{vrec['checker_token']!r}")
        if any(vrec["recorded_vector"].values()) or any(vrec["replayed_vector"].values()):
            problems.append("a void record stored a passing property (the vacuous all-true render)")
        void_res = json.loads(json.dumps(res))
        _vc = void_res["cells"][cell0][iid0]["draws"]["1"]["cold"][COLD_ARM]
        for _k in REC_FIELDS:
            _vc[_k] = vrec[_k]
        _vc["traj"] = _file_ref(void_path, COLD_ARM, iid0)
        _pv = fx / "results_void_015.json"
        _write_json(_pv, void_res)
        _rcv, _outv = _gate_run(_pv)
        if _rcv != 3:
            problems.append(f"the gate judged a void record (exit {_rcv}, expected 3)")
        note(f"CRASHED branch of the record path: a trajectory with no verdict token records an "
             f"all-FALSE vector, and the gate refuses it (exit={_rcv}) — a void is never a verdict")

        # 9e. the repair ops, offline on the fixture store (what a $0 battery can prove: each op does
        #     its job on the case it exists for AND refuses the case its sibling owns)
        _saved = {k: globals()[k] for k in ("TRAJ", "CTR")}
        globals()["TRAJ"], globals()["CTR"] = fx / "traj2", fx / "ctr"
        (fx / "traj2").mkdir(parents=True, exist_ok=True)
        (fx / "ctr").mkdir(parents=True, exist_ok=True)
        try:
            with offline_ledger(fx / "spend_ledger.jsonl"):
                def _refusal(fn, arm, iid, needle):
                    try:
                        fn(arm, iid)
                    except SystemExit as exc:
                        if needle not in str(exc):
                            problems.append(f"repair-op refusal said {str(exc)[:70]!r}")
                        return True
                    return False

                _j = fx / "traj2" / traj_name(CONTROL, iid0)
                _write_json(_j, _read_json(corpus["src"](CONTROL, iid0)))
                _t2 = _read_json(_j)
                _keys = list(_t2["record_015"]["recorded_vector"])
                _defective = dict(_t2["record_015"],
                                  recorded_vector={k: False for k in _keys},
                                  replayed_vector={k: False for k in _keys}, failure_mode=None,
                                  failure_mode_basis="no vector rendered (starved replay)")
                _t2["record_015"] = _defective
                _write_json(_j, _t2)
                if re_read(CONTROL, iid0) != 0:
                    problems.append("--re-read did not return 0 on a defective reading")
                _after = _read_json(_j)
                if _after.get("record_015_defective") != _defective:
                    problems.append("--re-read did not keep the defective reading verbatim")
                if not _refusal(re_read, CONTROL, iid0, "already re-read"):
                    problems.append("--re-read accepted a second pass over the same reading")
                _v = _read_json(corpus["src"](COLD_ARM, iid0))
                _v["checker_marker"] = None
                _v["checker_verdict"] = "SUMMARY: No module named pytest"
                _v["record_015"]["checker_token"] = None
                _write_json(fx / "traj2" / traj_name(COLD_ARM, iid0), _v)
                if not _refusal(re_read, COLD_ARM, iid0, "void evidence is re-run with --retry"):
                    problems.append("--re-read accepted VOID evidence (a verdict it cannot supply)")
                if not _refusal(retry_arm, CONTROL, iid0, "never re-rolled"):
                    problems.append("--retry accepted a judged run (it must be re-read instead)")
                if not _refusal(retry_arm, CONTROL, INSTANCES[CELLS[0]][-1], "nothing to retry"):
                    problems.append("--retry accepted an instance with no run at all")
                note("repair ops: a defective reading is re-read and repaired verbatim-preserving the "
                     "old one; --re-read refuses void evidence; --retry refuses a judged run and "
                     "refuses an empty instance")
        finally:
            for _k, _v in _saved.items():
                globals()[_k] = _v
    finally:
        shutil.rmtree(fx, ignore_errors=True)

    ok = not problems
    _write_json(DRY_RECEIPT, {"status": "OK" if ok else "PROBLEMS", "at": R.now_iso(),
                              "freeze_hash": seal_hash(), "seconds": round(time.monotonic() - t0, 1),
                              "worker_ceiling_tokens": CEILING,
                              "recorder_ceiling_tokens": RECORDER_CEILING,
                              "recorder_retry_declared": MAX_RECORDER_ATTEMPTS - 1,
                              "family": FAMILY, "instances": len(ALL_INSTANCES),
                              "checks": checks, "problems": problems})
    if problems:
        print("DRY CHECK: PROBLEMS")
        for pr in problems:
            print(f"  ! {pr}")
        return 1
    print("DRY CHECK: OK — ZERO live calls, no lane key read, no network. The seal is intact; the "
          "family's own checker still fails and the frozen guard reads its verdict as void while this "
          "runner's reader reads it as a verdict; the replay instrument reproduces both frozen floor "
          "corpora; the colony geometry, the dispatch rule (per cell), the RECORDER protocol and the "
          "per-cell E1 arithmetic pass their offline self-tests; the runner's record fields, both "
          "ceilings, the core/mirror pair and the held geometry agree with the pre-registered gate; and "
          "the whole two-cell record path (real producers -> frozen checker -> vector + failure_mode + "
          "reading sets -> blocks -> rung-3/rung-4 handed record -> the recorder phase's own store -> "
          "scoring assembly -> pre-registered gate, live-mode re-replay included) runs end to end and "
          "is refused when corrupted, forged or self-contradictory. The receipt is written for the live "
          "runs' guard.")
    return 0


# -------------------------------------------------------------------------- main ---

def main():
    args = sys.argv[1:]
    if not args or args[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if args[0] == "--dry":
        return dry()
    if args[0] == "--token-control":
        return token_negative_control()
    if args[0] == "--dispatch-check":
        return dispatch_check()
    if args[0] == "--react-check":
        return react_check()
    if args[0] == "--record-check":
        with offline_ledger(Path(tempfile.mkdtemp(prefix="exp015-recordcheck-")) / "spend.jsonl"):
            return record_check()
    if args[0] == "--instrument-check":
        with offline_ledger(Path(tempfile.mkdtemp(prefix="exp015-instcheck-")) / "spend.jsonl"):
            return instrument_check()
    if args[0] == "--admission":
        return admission()
    if args[0] == "--instrument":
        return instrument()
    if args[0] == "--re-derive":
        if len(args) != 3:
            raise SystemExit("usage: --re-derive <arm> <instance>  (offline, $0.00: re-reads a "
                             "trajectory the run itself wrote; never a substitute for a run)")
        return re_derive(args[1], args[2])
    if args[0] == "--re-read":
        if len(args) != 3:
            raise SystemExit("usage: --re-read <arm> <instance>  (offline, $0.00: re-takes the "
                             "recording site's reading of a run that DID render a verdict; the "
                             "defective reading is kept at record_015_defective)")
        return re_read(args[1], args[2])
    if args[0] == "--retry":
        if len(args) != 3:
            raise SystemExit("usage: --retry <arm> <instance>  (LIVE, billed: a recorded retry of a "
                             "host-casualty run whose trajectory rendered no verdict; the void is "
                             "archived under voids/ first)")
        return retry_arm(args[1], args[2])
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
        # A live run takes exactly <arm> <instance>; trailing arguments are refused (EXP-012's lesson:
        # `A_R1 1 --dry-run` was accepted as `A_R1 1` and ran a LIVE arm). The recorder PHASE takes the
        # same two words with its own role word, so it cannot be confused with an arm: "recorder" is
        # not in ARMS and `arm_ok` would reject it as an unknown arm anyway.
        if len(args) != 2:
            raise SystemExit(
                f"REFUSING unknown argument(s) {args[2:]!r}: a live op is exactly `<arm> <instance>` "
                "(or `recorder <instance>` for the recorder phase) and this file has no other per-arm "
                "flag. `--dry` is a top-level flag with no arm. Nothing was spent.")
        if args[0] == "recorder":
            return recorder_phase(args[1])
        return run_arm(args[0], args[1])
    raise SystemExit(f"unknown invocation {args!r} (see --help)")


if __name__ == "__main__":
    raise SystemExit(main())
