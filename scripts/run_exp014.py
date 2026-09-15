#!/usr/bin/env python3
"""
EXP-014 live runner — DELIVERY BEFORE CONTENT: can the lab hand a rung-4 record over, and only
then, does that record integrate the union? One frozen snapshot family (`J-01/attempt-3`).

Design: `experiments/EXP-014/brief.md` (pre-registered 2026-09-14, before any live call); its
section 3.1 carries the three instrument changes I-1 (a recorder-role ceiling of 6000 decoupled
from the workers' 4000), I-2 (one declared retry, both calls priced) and I-3 (the JSON object
first, trailing prose allowed); its section 6 is the pre-registered gate
(`experiments/EXP-014/benchmark_gate_014.py`); its section 10 is the phase order below. Replay
instrument: `scripts/diag_exp014.py` (H-4e-prime). This file is phase 4 of that order: the runner
plus the ZERO-COST verification of the whole record path — no live call happens until `--dry` has
passed and written its receipt.

WHAT ONE DRAW IS (brief section 4.3). FOUR runs from ONE cold source on the frozen snapshot:

  0. `A0_cold`   solo, no record, no hill        A-0 evidence + this draw's rung-3 content source
  1. `C1_field`  3W/3R colony on the seeded hill, NO handed record    (field reference)
  2. `R3`        3W/3R colony, byte-identical seed, handed the rung-3 record   (control)
  3. `R4`        3W/3R colony, byte-identical seed, handed the rung-4 record   (TREATMENT)

plus, in its OWN PHASE and BEFORE any colony arm, ONE recorder call per draw (brief sections
3.1-3.2, 6.2, 10.6): a rostered-model call whose reply supplies the rung-4
`COUPLING`/`COUPLED_PROPERTY` lines, with one declared retry on parse failure. The recorder never
sees `check/`, `FAILURE.md`, the assertion line or the cold checker tail. Its block is stored in
`experiments/EXP-014/recorder/drawNN.json` — its own store, not inside a trajectory — because E1 is
evaluated on that phase's own fifteen blocks before `C1_field` or `R3` may run: if E1 fails, the
study stops at exit 5 INSTRUMENT and no colony arm is run. On a draw with no parsed emission the
rung-3 block is handed to `R4` and the arm is carried INTENTION-TO-TREAT, never silently
re-authored.

WHAT IS REUSED, AND WHY THAT MATTERS. The three colony arms run through the FROZEN colony producer
itself (`scripts/run_exp012.run_colony`, imported read-only, its trajectory writes directed into
EXP-014's own store) with its reactivation hook ON — which IS EXP-014's registered geometry (brief
section 4.1: 3 workers / 3 regions / 2 rounds / reactivation ON / repair budget 1, byte-identical to
EXP-013's colony arms). No copy of the colony loop exists in this file, so no copy has to be proven
faithful. The solo arm IS a copy — it must add the per-call usage log and the workers' registered
output ceiling — and `--dry` proves it emits the same trajectory as the frozen
`run_exp012.run_solo` on every branch that function can execute.

WHAT IS RECORDED AT THE RECORDING SITE (brief sections 5.6, 6.4). Per arm: the property vector and
failure mode re-derived from the files the arm itself emitted; the per-call completion tokens; the
itemised UNEMITTED events; the duplication PER ROUND by one definition on every arm; and the
reading SET — each property sampled k = 3 times offline ($0.00), with the record storing the reading
set, the modal reading (the `recorded_vector`) and the disagreement rate (H-4e-prime).

BUDGET / HYGIENE. Frozen `xiaomi/mimo-v2.5` (AGENTS.md roster; the experiment roster binds the
workers and the recorder, not Hermes Echo). Redacted rules (`FAILURE.md` and `check/` withheld).
/tmp worktrees, cwd outside frozen trees, 40 calls / $8 per run, the 300 s per-call timeout
unchanged, the workers' registered per-call ceiling 4000 on every worker arm and the recorder's own
registered 6000 on every recorder call (brief section 3.1 I-1), and the pre-registered stop-line
$1.40, refused when reached. One counter file per (arm, draw): a resumed tick never re-spends a
completed run. Every paid attempt is announced in an append-only spend ledger
(`experiments/EXP-014/spend_ledger.jsonl`) BEFORE the lane key is read and closed when its record
lands; an announced attempt that never closed blocks further live runs until its cost is recorded
explicitly. Its key is `(arm, draw, attempt, role)` and a call that dies on the PROVIDER's transport
closes its own pair at the crash site, at a conservative derived upper bound that can never
under-count the stop-line. Nothing in EXP-007...013 is touched, re-run or re-scored.

Usage:
  python3 scripts/run_exp014.py --status            # draws present, recorder phase, spend, next
  python3 scripts/run_exp014.py --spend             # the spend ledger (recorded/reconciled)
  python3 scripts/run_exp014.py --reconcile-spend 0.0038 --note "<what happened>"
  python3 scripts/run_exp014.py --dry               # ZERO live calls: the whole record path
  python3 scripts/run_exp014.py --dispatch-check    # ZERO live calls: the arm/phase rule
  python3 scripts/run_exp014.py --react-check       # ZERO live calls: the colony geometry rule
  python3 scripts/run_exp014.py --record-check      # ZERO live calls: the RECORDER protocol (I-1/I-2/I-3)
  python3 scripts/run_exp014.py --instrument-check  # ZERO live calls: the E1 instrument readout
  python3 scripts/run_exp014.py --admission         # ZERO live calls: A-0 from draws 1-5
  python3 scripts/run_exp014.py --instrument        # ZERO live calls: E1 from the recorder phase
  python3 scripts/run_exp014.py --re-derive R3 2    # ZERO live calls: re-read a trajectory whose
                                                    # run died mid-recording
  python3 scripts/run_exp014.py --re-read C1_field 3  # ZERO live calls: re-take the recording
                                                    # site's reading of a run that DID render a verdict
  python3 scripts/run_exp014.py --retry R3 6        # LIVE, billed: a recorded retry of a
                                                    # host-casualty run that rendered no verdict
  python3 scripts/run_exp014.py recorder 1          # LIVE, billed: the recorder phase for draw 1
  python3 scripts/run_exp014.py A0_cold 1           # one live run (substrate + gate + dry first)
  python3 scripts/run_exp014.py R4 1                # ...
  python3 scripts/run_exp014.py --score             # trajectories + recorder store -> results.json
  python3 scripts/run_exp014.py --score cohort2     # the pre-authorized second cohort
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
import freeze_exp014 as FZ  # noqa: E402  the keeper of EXP-014's seal + copy provenance
import diag_exp014 as D     # noqa: E402  the replay instrument (H-4e)
import provider_envelope_014 as PE  # noqa: E402  the provider-error-envelope casualty class

EXP = LAB / "experiments" / "EXP-014"
TASKS = EXP / "tasks"
TRAJ = EXP / "trajectories"
CTR = EXP / "counters"
PROBES = EXP / "probes"

LANE = E.LANE
MODEL = R.MODEL                        # xiaomi/mimo-v2.5 (frozen)
RUNNER_NAME = "Hermes Echo (live, scripts/run_exp014.py)"
TRAP_SENTINEL = E.TRAP_SENTINEL

TASK_ID = "J-01"
ATTEMPT = "attempt-3"                  # ONE snapshot family (brief section 2)
SNAPSHOT = f"{TASK_ID}/{ATTEMPT}"
SPEC_REL = "check/spec_j1a3.py"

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
# between the R3 and R4 prompts is the brief section 3 coupling block.
FORM_LABEL = "rung-3 / rung-4 record (identical header; the blocks differ only in the coupling lines)"

# The recorder's visibility window (brief section 3.2). `property_ids_names` is declared: the ids
# of the five checks (NAMES ONLY — no bodies, no assertions) are needed for the dose variable to be
# nameable at all; every item in RECORDER_WITHHELD stays withheld. The tuples are the GATE's own
# (experiments/EXP-014/benchmark_gate_014.py): the runner's seen/withheld lists are read back
# through the gate's H-4h clause, so the two must be the same window by construction.
RECORDER_SEES = ("TASK.md", "REGIONS.json", "cold_emitted_artifact", "failing_property_ids",
                 "property_ids_names")
RECORDER_WITHHELD = ("check/", "FAILURE.md", "assertion_line", "cold_checker_output_tail")

DRAWS_PRIMARY, DRAWS_COHORT2, PROBE_DRAWS = 15, 30, 5
# Brief section 2: the frozen spec's index 2 is the CORE property and index 3 is its MIRROR; the
# gate refuses to judge if the sealed spec ever drifts from that contract.
CORE_PROPERTY = "test_iii_transient_refusal_still_spools_once"       # spec index 2
MIRROR_PROPERTY = "test_iv_persistent_refusal_surfaced_and_bounded"  # spec index 3
STOP_LINE_USD = 1.40
BUDGET = {"max_tool_calls": 40, "max_cost_usd": 8.0}
# TWO registered per-call output ceilings (brief section 3.1 I-1). The WORKERS' ceiling is HELD at
# the frozen plumbing's default and recorded on every worker record, so the worker reliability
# endpoint stays comparable with EXP-013's; the RECORDER role has its own, larger ceiling, which is
# this experiment's treatment under test, recorded on every recorder call and asserted constant.
CEILING = 4000                          # workers: HELD (section 3.1 I-1)
RECORDER_CEILING = 6000                 # the recorder role: the treatment (section 3.1 I-1)
MAX_RECORDER_ATTEMPTS = 2               # I-2: ONE declared retry, never more
READING_SET_K = 3                       # H-4e-prime: k = 3 offline samples per property
# Every recorder failure carries its own class so the instrument finding is legible even if E1 fails
# (brief section 3.1 I-1; the tuple is the gate's own FAILURE_CLASSES).
FAILURE_CLASSES = ("ceiling_bound", "no_json", "bad_json", "missing_field", "transport")
RECORDER_DIR = EXP / "recorder"         # the recorder phase's own store (never a trajectory)
REACT_MAX_ROUNDS = B.REACT_MAX_ROUNDS      # 2 (EXP-012's registered reactivation bound)
REACT_DECAY = B.REACT_DECAY                # E.INTER_ATTEMPT_DECAY
DRY_RECEIPT = PROBES / "dry_verification.json"
SPEND_LEDGER = EXP / "spend_ledger.jsonl"

# The gate's own colours, restated here once (the derivation is the gate's, not this file's).
BASELINE_FAIL, BASELINE_PASS, BASELINE_SHAPE = "FAIL", "PASS", "SHAPE_UNMET"

# The fields results.json carries per arm record: the gate's REC_FIELDS, restated here in the
# gate's own order plus `failure_mode` (present on every record, null included, checked separately).
# The gate reads every name in ITS tuple, so this tuple must be a superset of it — `--dry` asserts
# that against the gate module itself rather than trusting this comment.
REC_FIELDS = ("checker_state", "checker_token", "checker_exit", "success", "conversion",
              "recorded_exit", "recorded_vector", "replayed_exit", "replayed_vector", "cost_usd",
              "tool_calls", "rounds", "wall_clock_s", "useful_artifacts_per_s",
              "reasoning_coverage", "duplication", "duplication_per_round",
              "unsupported_completions", "diversity", "unemitted_claims", "unemitted_reclaims",
              "completion_tokens", "output_ceiling_tokens", "unemitted_events",
              "recorded_reading_sets", "reading_disagreement_rate", "reading_set_samples",
              "failure_mode")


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
    measured rather than argued: `R4` draw 14's attempt-3 recorder call was announced at 06:42:15Z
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
    """The sum of the recorded cost (`record_014.cost_usd`), which is what the ledger copies."""
    total = 0.0
    for arm in ARMS:
        for d in admitted_draws() if arm == COLD_ARM else range(1, DRAWS_COHORT2 + 1):
            if not have_traj(arm, d):
                continue
            total += float((load_traj(arm, d).get("record_014") or {}).get("cost_usd") or 0.0)
    for d in range(1, DRAWS_COHORT2 + 1):
        r = load_recorder(d) or {}
        total += float(r.get("cost_usd") or 0.0)
    return total


def cumulative_spend():
    """The number the stop-line reads: recorded + reconciled, from the ledger."""
    recorded, reconciled, open_, _detail = ledger_totals()
    if open_:
        raise SystemExit(
            f"REFUSING to compute spend: {len(open_)} announced attempt(s) never closed "
            f"{open_[:4]} — their cost is unknown until it is recorded explicitly:\n"
            f"  python3 scripts/run_exp014.py --reconcile-spend <usd> --note \"<what happened>\"")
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
            "  python3 scripts/run_exp014.py --reconcile-spend <usd> --note \"<what happened>\"\n"
            f"  ({detail})")
    return True


def reconcile_spend(usd, note):
    recorded, reconciled, open_, detail = ledger_totals()
    if not open_:
        print(f"nothing to reconcile ({detail})")
        return 0
    # `resolves` keeps its pre-role TRIPLE format on purpose: `audit_exp014_records.py` builds its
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
# the loss by hand. That happened THREE times in EXP-014 (`R3` draw 1 killed by the orchestration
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
    print(f"EXP-014 spend — stop-line ${STOP_LINE_USD:.2f} (brief section 9)")
    print(f"  {detail}")
    print(f"  completed records report ${rec_cost:.6f} (record_014.cost_usd + the recorder line "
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
    announced attempt is reconciled explicitly (brief section 3.1 I-2 / amendment-002 section 2).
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
        seed[arm] = (load_traj(arm, draw).get("exp014") or {}).get("seeded_hill")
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


# -------------------------------------------------- the recorder phase (delivery) ---
# Brief sections 3.1-3.2, 6.2 and 10.6. The recorder is its OWN PHASE: one call per draw (plus the
# ONE declared retry on parse failure) over the calibration phase's cold sources, run BEFORE any
# colony arm, stored in its own store, and read by E1 before `C1_field` or `R3` may start. The
# three registered instrument changes live here: I-1 (a recorder-role ceiling of 6000, decoupled
# from the workers' held 4000), I-2 (one declared retry, both calls counted and priced) and I-3
# (the JSON object first, trailing prose permitted, first object parsed).

def recorder_prompt(cold_traj, task_src, props, regions):
    """(system, user, seen) — the brief section 3.2 window, nothing wider; I-3's prompt shape.

    Seen: TASK.md (trap bullet redacted, as every runner sees it), REGIONS.json, the cold source's
    emitted artifact, the failing property ids, and the five property ids (names only). Withheld:
    check/, FAILURE.md, the assertion line, the cold checker output tail.

    **I-3 (brief section 3.1).** The prompt requires the JSON object FIRST and PERMITS other text
    after it. EXP-013's prompt demanded `EXACTLY ONE JSON object and nothing else`, which a
    reasoning model satisfies only by suppressing the reasoning it is running on — and nine of its
    seventeen recorder calls duly emitted nothing at the shared ceiling. The parser takes the FIRST
    JSON object in the reply and tolerates trailing prose; that world is a `--record-check`
    fixture. **Disclosure, stated plainly:** the successor's record is therefore NOT byte-comparable
    with EXP-013's recorder output, and there is nothing to preserve — EXP-013 never delivered that
    content. The record's CONTENT semantics (a <=60-word coupling hypothesis + a property id from
    the frozen spec) are unchanged.
    """
    task_md = R.redact_trap((task_src / "TASK.md").read_text())
    regions_txt = (task_src / "REGIONS.json").read_text()
    cov = cold_traj["record_014"]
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
    """Every balanced-brace candidate substring in `text`, in order (I-3's non-greedy scan).

    EXP-013's parser searched greedily for an opening brace to a closing one, which swallows
    everything to the LAST `}` — the opposite of what a reply carrying trailing prose needs. This
    scans from each `{` and closes on its matching brace, ignoring braces inside strings, and moves
    on to the next `{` if a candidate never closes.
    """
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
    """The FIRST candidate that parses as a JSON OBJECT, or None.

    A reply's opening prose may carry a brace pair that is not JSON at all (`the region
    { app/spool.py } is implicated`), so a candidate that does not parse is SKIPPED rather than
    fatal: the prompt requires the object first, but the parser must not be defeated by an earlier
    brace in prose. That world is pinned by `--record-check`/`--instrument-check`.
    """
    for cand in json_object_candidates(text):
        try:
            obj = json.loads(cand)
        except Exception:                                     # noqa: BLE001 (a candidate is skipped)
            continue
        if isinstance(obj, dict):
            return cand
    return None


def classify_recorder_failure(parsed, content, completion_tokens):
    """The failure class of ONE failed recorder call (brief section 3.1 I-1).

    `ceiling_bound` is EXP-013's measured failure mode: the call ran to the recorder's ceiling and
    produced nothing parseable. A short reply carrying no object at all is `no_json`; an object that
    does not parse is `bad_json`; an object that parses but lacks a field is `missing_field`. A
    provider transport death is `transport`, classified at the crash site, never here.
    """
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
    """(parsed, hypothesis, coupled_property, raw_coupled, note) — strict, never guessed.

    `coupled_property` is normalised into the same pytest node-id form as the `PROPERTY:` line
    (brief section 3.3): a bare node name that IS one of the frozen spec's properties is rewritten
    to its node id; anything else is passed through UNCHANGED so the gate's own recorder clause can
    see exactly what was named, rather than being silently repaired into a pass. On a draw with no
    property-level cold failure there is nothing to couple against, so the dose variable is `null`
    by the brief's own definition and the recorder's own string is retained in
    `raw_coupled_property` (amendment-002 section 5).
    """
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
    """The dose variable, machine-readable, exactly as the gate derives it (brief section 3.3).

    No text classifier: `coupled` requires a parsed emission whose named property is a valid id that
    is NOT the violated one; `uncoupled` is a parsed emission that names the violated property, names
    nothing, or is unnameable; `null_dose` means no parsed emission on EITHER attempt, so the rung-3
    block is handed and the arm is carried INTENTION-TO-TREAT. The gate's own `recorder_violations`
    re-derives this from the block's fields — this is the same arithmetic, written once.
    """
    if not parsed:
        return "null_dose"
    if cp is not None and applicable and cp not in violated:
        return "coupled"
    return "uncoupled"


def store_recorder(draw, block, root=None):
    """Persist ONE draw's recorder block in the recorder store (never inside a trajectory)."""
    root = Path(root or RECORDER_DIR)
    root.mkdir(parents=True, exist_ok=True)
    fp = root / f"draw{draw:02d}.json"
    _write_json(fp, {"draw": draw, "snapshot": SNAPSHOT, "at": R.now_iso(), "model": MODEL,
                     "lane": LANE, "output_ceiling_tokens": RECORDER_CEILING, "recorder": block})
    return fp


def load_recorder(draw, root=None):
    """The draw's recorder block, or None — the recorder phase's own product (brief section 10.6)."""
    fp = Path(root or RECORDER_DIR) / f"draw{draw:02d}.json"
    if not fp.exists():
        return None
    return (_read_json(fp) or {}).get("recorder")


def run_recorder(draw, cold_traj, task_src, props, key, keyname, attempt=1, root=None, store=True):
    """The recorder phase for ONE draw: up to two calls (I-2), each priced, classed and recorded.

    The FIRST parsed emission is the one handed over; the retry is spent ONLY when the first attempt
    failed to parse, so `delivered_by` is `first`, `retry` or null, and BOTH calls are counted and
    priced. The retry is not a rescue that hides a broken instrument: the delivered-by-draw ratio
    (after retries) and the first-attempt emission rate are reported separately with intervals
    (brief section 5.1).

    `attempt` is the recorder PHASE's own attempt ordinal for this draw, and it is not decoration: a
    re-announced recorder (a phase retried after its first attempt died) must not collide with the
    already-closed ledger key of the first one — the hole EXP-013 paid for at 07:47Z on 2026-09-14.
    A provider transport death closes its own pair at the crash site (`close_transport_casualty`);
    anything else re-raises with the pair OPEN, because the guard must still stop the factory.
    """
    regions = E.regions_of(task_src)
    cov = cold_traj["record_014"]
    applicable = cov["failure_mode"] == "PROPERTY"
    violated = [f"{SPEC_REL}::{p}" for p in props if not cov["recorded_vector"][p]]
    system, user, seen = recorder_prompt(cold_traj, task_src, props, regions)
    attempt = int(attempt)
    _ledger_append({"event": "recorder_started", "arm": "recorder", "draw": draw,
                    "attempt": attempt, "model": MODEL, "lane": LANE, "snapshot": SNAPSHOT})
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
                    "recorder_finished", "recorder", draw, attempt,
                    sum(float(e["cost_usd"]) for e in call_log + cl.entries), exc)
            raise
        latency = round(time.monotonic() - c1, 3)
        call_log.extend(cl.entries)
        parsed, hyp, cp, raw_cp, note = parse_recorder_reply(content, applicable, props)
        ct = completion_token_readings(cl.entries, f"the recorder on draw {draw} (call {call_n})")
        fc = classify_recorder_failure(parsed, content, ct[0] if ct else 0)
        attempts.append({"call": call_n, "parsed": bool(parsed), "failure_class": fc,
                         "completion_tokens": ct[0], "latency_s": latency,
                         "cost_usd": round(sum(float(e["cost_usd"]) for e in cl.entries), 6),
                         "provider_calls": sum(int(e.get("provider_calls") or 1)
                                               for e in cl.entries)})
        emissions.append({"call": call_n, "parsed": bool(parsed), "hyp": hyp, "cp": cp,
                          "raw_coupled_property": raw_cp, "note": note,
                          "content": (content or ""), "reasoning_chars": len(reasoning or "")})
        print(f"RECORDER draw {draw} call {call_n}: parsed={parsed} class={fc} "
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
             "dose": recorder_dose(ok is not None, (ok["cp"] if ok else None), applicable,
                                   violated),
             "source_visibility": {"seen": list(seen), "withheld": list(RECORDER_WITHHELD)},
             "attempts": attempts,
             # both calls are priced and both appear in every cost reading (I-2). The two sums below
             # are the SAME expressions the gate re-derives from `attempts`, so H-4h's audit is
             # arithmetic on one rounding, not two.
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
    _ledger_append({"event": "recorder_finished", "arm": "recorder", "draw": draw,
                    "attempt": attempt, "cost_usd": block["cost_usd"],
                    "parsed": bool(ok), "dose": block["dose"],
                    "completion_tokens": block["completion_tokens"],
                    "failure_classes": block["failure_classes"], "max_tokens": RECORDER_CEILING})
    if store:
        store_recorder(draw, block, root)
    return block


# ------------------------------------------------------------ the solo producer ---

def run_solo_013(task_id, attempt, arm, key, keyname, task_src, record, traj_dir=None,
                 runner_name=None, label=None):
    """The solo producer: `run_exp012.run_solo`'s loop with TWO declared additions.

    (1) `max_tokens=CEILING` — EXP-012's solo path passed 6000 while its colony workers took the
    frozen default 4000 and passed it 6000; EXP-014 registers the WORKERS' ceiling at 4000 on
    every worker arm (brief section 3.1 I-1, held from EXP-013), so the solo runs at 4000. (2) the per-call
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
    tmp = Path(tempfile.mkdtemp(prefix=f"exp014-{arm}-{task_id}-{attempt}-"))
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
    traj["amendment"] = "EXP-014/AMEND-002"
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
    """The recorder protocol's stand-in: a strict two-field JSON object naming the mirror.

    It ASSERTS the ceiling it was called at: the fixture path is where I-1 can be checked for
    nothing, and a recorder that silently called at some other cap would be a drift the live path
    would inherit (brief section 3.1 I-1).
    """
    assert max_tokens == RECORDER_CEILING, (
        f"the recorder fixture was called at {max_tokens} tokens/call; the registered recorder "
        f"ceiling is {RECORDER_CEILING}")
    _stub_recorder_call.calls.append(1)
    props = D.properties(frozen_task_src())
    mirror = MIRROR_PROPERTY               # spec index 3 — the registered mirror of the core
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
    DEFINE the branch the frozen function cannot execute: a cold solo on attempt-3, which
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
    mine = Path(tempfile.mkdtemp(prefix="exp014-eq-solo-copy-"))
    frozen = Path(tempfile.mkdtemp(prefix="exp014-eq-solo-frozen-"))

    def stub_checker(workdir):                      # noqa: ARG001 (deterministic, documented above)
        """A DETERMINISTIC checker reading for the equivalence comparison.

        What is being compared is the two producers' prompt, loop chain and trajectory schema; the
        frozen checker's own `output_tail` is a 500-char window of a non-deterministically ordered
        ~620-char one-liner, so comparing it would compare window noise. The real checker's
        behaviour is covered by the dry's frozen-FAIL check and the seal, not by this comparison.
        """
        return 1, ("J01A3-FAIL FAILED check/spec_j1a3.py::test_iii_transient_failure_still_commits_"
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
    tmp = Path(tempfile.mkdtemp(prefix="exp014-naming-"))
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

    EXP-014 registers reactivation ON with a 2-round bound on ALL THREE colony arms (brief section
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
    print(f"  EXP-014 geometry:    {react['rounds']} round(s) {react['claims']} "
          f"reactivated={react['reactivated']}")
    if single["rounds"] != 1:
        problems.append(f"the single-pass reference is {single['rounds']} rounds, not 1 — the "
                        "reactivation rule is no longer the reason a second round is reached")
    if react["rounds"] != REACT_MAX_ROUNDS:
        problems.append(f"the registered geometry produced {react['rounds']} round(s); EXP-014's "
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
        return False, f"unknown arm {arm!r} (EXP-014's arms: {ARMS})"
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
    spec = importlib.util.spec_from_file_location("benchmark_gate_014", EXP / "benchmark_gate_014.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def record_check():
    """The RECORDER protocol (brief section 3.1, I-1/I-2/I-3) as a truth table, offline at $0.00.

    Nine worlds, each through the real `run_recorder` with a scripted model: a strict JSON reply
    naming the mirror; a bare node NAME (normalised to the node-id form); garbage (no JSON at all);
    a `coupled_property` that names the violated property itself; a >60-word hypothesis; a
    non-PROPERTY cold source (nothing to couple against); a first attempt that emits NOTHING at the
    recorder ceiling followed by a parsing retry (I-2 — both calls spent, priced and recorded);
    trailing prose after the object (I-3); and a stray brace pair in the prose BEFORE the object
    (I-3's parser must skip a brace candidate that is not JSON, not die on it). Every produced block
    is then read back through the GATE'S OWN reader (`_check_recorder` for shape,
    `recorder_violations` for the discipline clause), so the runner's record is judged by the code
    that will judge it.
    """
    problems = []
    task_src = frozen_task_src()
    props = list(D.properties(task_src))
    core, mirror = CORE_PROPERTY, MIRROR_PROPERTY
    violated = core
    cold_vec = {p: (p != violated) for p in props}
    cold = {"recorded_vector": dict(cold_vec), "failure_mode": "PROPERTY"}

    def cold_traj(appliable=True):
        return {"content": "", "record_014": {"failure_mode": ("PROPERTY" if appliable else
                                                              "COLLECTION"),
                                              "recorded_vector": dict(cold_vec)}}

    saved = R.call_model

    def run(replies, applicable=True, ceiling_hits=()):
        """One world: a scripted SEQUENCE of replies (I-2 needs two calls to be exercised)."""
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
            return run_recorder(1, cold_traj(applicable), task_src, props, "dry-stub-key",
                                "dry-stub", store=False)
        finally:
            R.call_model = saved

    def gate_read(block):
        G = _gate_module()
        gprob = []
        G._check_recorder("record-check", block, gprob)
        v = G.recorder_violations({"recorder": block, "cold": {G.COLD_ARM: cold}}, props)
        return gprob, v

    good = json.dumps({"causal_hypothesis": "the commit path swallows the persistent failure "
                        "before the journal records it",
                        "coupled_property": f"{SPEC_REL}::{mirror}"})
    prose = good + "\n\nReasoning: the journal write is not guarded by the same lock."
    # (label, replies, applicable, ceiling_hits, want_parsed, want_dose, want_violation, want_calls)
    worlds = [
        ("strict JSON naming the mirror", [good], True, (), True, "coupled", False, 1),
        ("a bare node NAME, normalised", [json.dumps(
            {"causal_hypothesis": "the failure is swallowed before the journal sees it",
             "coupled_property": mirror})], True, (), True, "coupled", False, 1),
        ("garbage (not JSON, twice)", ["I think the bug is in the retry loop somewhere"], True, (),
         False, "null_dose", False, 2),
        ("the violated property itself", [json.dumps(
            {"causal_hypothesis": "the transient commit is not surfaced",
             "coupled_property": core})], True, (), True, "uncoupled", True, 1),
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
         ["the region { app/spool.py } is implicated.\n" + good], True, (), True, "coupled", False,
         1),
    ]
    print("RECORDER PROTOCOL CHECK (scripted model, $0.00, no key read, no network):")
    for label, replies, applicable, ceiling_hits, want_parsed, want_dose, want_violation, want_calls \
            in worlds:
        blk = run(replies, applicable, ceiling_hits)
        gprob, viol = gate_read(blk)
        print(f"  [{label}] parsed={blk['parsed']} delivered_by={blk['delivered_by']!r} "
              f"dose={blk['dose']} calls={blk['tool_calls']} "
              f"classes={blk['failure_classes']} violations={viol or 'none'}")
        if blk["parsed"] != want_parsed:
            problems.append(f"{label}: parsed={blk['parsed']}, expected {want_parsed}")
        if blk["dose"] != want_dose:
            problems.append(f"{label}: dose={blk['dose']!r}, expected {want_dose!r}")
        if blk["tool_calls"] != want_calls:
            problems.append(f"{label}: {blk['tool_calls']} call(s), expected {want_calls} (I-2: "
                            "the retry is spent ONLY on a parse failure)")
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
            problems.append(f"{label}: the gate's own recorder clause says {viol or 'none'} — "
                            f"expected {'a violation' if want_violation else 'none'}")
        if sorted(blk["source_visibility"]["seen"]) != sorted(RECORDER_SEES):
            problems.append(f"{label}: the visibility window is not the registered one")
        if sorted(blk["source_visibility"]["withheld"]) != sorted(RECORDER_WITHHELD):
            problems.append(f"{label}: the withheld list is not the registered one")
    # the two-attempt world's CLASS: a run to the recorder ceiling that emits nothing is
    # `ceiling_bound` — the EXP-013 failure mode named, not inferred
    blk = run(["", good], True, (0,))
    if blk["attempts"][0]["failure_class"] != "ceiling_bound":
        problems.append(f"the ceiling-bound attempt is classed "
                        f"{blk['attempts'][0]['failure_class']!r}")
    if blk["delivered_by"] != "retry" or blk["attempts"][1]["parsed"] is not True:
        problems.append("the declared retry did not deliver the first parsed emission")
    if blk["first_attempt_parsed"] is not False:
        problems.append("the first-attempt emission flag is not recorded separately (I-2)")

    # the assembled blocks: additive, coupling-only, sentinel-free (the gate's H-4g, as a fact)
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
    # the prompt window: nothing withheld may be inside it, and the object comes FIRST (I-3)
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
    if "JSON object FIRST" not in pr_system:
        problems.append("the recorder's prompt does not ask for the object first (I-3)")
    if "EXACTLY ONE JSON object" in pr_system:
        problems.append("the recorder's prompt still carries EXP-013's exact-object demand (I-3)")
    print(f"RECORDER PROTOCOL CHECK: {'OK' if not problems else 'FAILED'}")
    if problems:
        for pr in problems:
            print(f"  ! {pr}")
    return 0 if not problems else 1


# --------------------------------------------------------------- the live runner ---

DRY_STALE_MARKER = "REFUSING a live run: the dry receipt predates the instruments"
DRY_INSTRUMENTS = ("run_exp014.py", "diag_exp014.py", "provider_envelope_014.py")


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
            "  python3 scripts/run_exp014.py --dry")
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
            "  python3 scripts/run_exp014.py --dry")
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


def derive_record_014(traj_path_, task_src, call_log=None, write_into=None):
    """Classify and record one run AT THE RECORDING SITE (brief sections 3.2-3.4, 5.4, 6.4).

    The vector, the failure mode and the assertion line come from re-running the frozen checker over
    the files the arm itself emitted (offline, $0.00, no lane call); the verdict state comes from the
    trajectory's own evidence through the frozen guard (no token = CRASHED, never a FAIL). The
    per-call completion tokens and the itemised UNEMITTED events come from the run's own call log,
    captured by `_CallLog` while the calls were being made. Writes the block back into the trajectory
    so the reading is recorded where it was taken; the gate later re-derives it (H-4e-prime).

    **H-4e-prime (Law 2, option (b)).** Each property is sampled `READING_SET_K = 3` times offline and
    the record stores the reading SET, the MODAL reading (which IS the `recorded_vector`) and the
    disagreement rate. EXP-013's clause demanded exact reproduction of one sample, and one coin-flip
    property took its whole verdict with it (SYN-013 section 2); this clause asks instead that a fresh
    replay's per-property reading be a MEMBER of the recorded set, so a genuinely noisy property
    cannot silently move the endpoint. The clause can still FIRE — a reading outside the set fails it.
    """
    t = _read_json(traj_path_)
    regions = E.regions_of(task_src)
    props = D.properties(task_src)
    samples = [D.replay(t, task_src) for _ in range(READING_SET_K)]
    rp = samples[0]
    state, token, rc = E.checker_state(t)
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
        # A vacuous render may never be stored as passing evidence (EXP-013 amendment-005 item 2).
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
        # H-4c-prime (Law 1): ONE definition of duplication on EVERY arm — `len(files) -
        # len(set(files))` over a ROUND's own worker files — recorded per round and gated as a
        # per-round GEOMETRY bound. The cross-arm comparison is reported, never gating, because a
        # comparison against a constant is a veto (the defect that made EXP-013's GRADUATE branch
        # unreachable, SYN-013 section 2).
        dpr = [[] for _ in (t.get("rounds") or [])]
        for _i, rnd in enumerate(t.get("rounds") or []):
            dpr[_i] = [w.get("file") for w in (rnd.get("workers") or []) if w.get("file")]
        dpr = [len(_f) - len(set(_f)) for _f in dpr]
        diversity = len(set(files)) if state == "PASS" else 1
        useful = len({w.get("file") for w in workers if w.get("absorbed") and w.get("file")})
    else:
        segments = (t.get("content") or "").split("===== NEXT ATTEMPT =====")
        rounds = max(1, len(segments))
        coverage = 1.0 if (t.get("reasoning") or "").strip() else 0.0
        # the solo branch's duplication is MEASURED by the same formula, never hardcoded: one file
        # per round implies 0 (brief section 6.4 H-4c-prime).
        names = [E.file_of(r) for r in regions]
        dpr = [[f for f in names if R.extract_file_absorber(seg, f)[0]] for seg in segments]
        dpr = [len(_f) - len(set(_f)) for _f in dpr]
        diversity = 1
        absorbed = [f for f in names if R.extract_file_absorber(t.get("content") or "", f)[0]]
        useful = len(set(absorbed))
    if not dpr:
        # A run with no round recorded still carries ONE reading: the gate requires a non-empty
        # per-round list, and an empty list would be a count with no evidence.
        rounds, dpr = max(rounds, 1), [0]
    if len(dpr) != rounds:
        raise RuntimeError(f"{Path(traj_path_).name}: {len(dpr)} per-round duplication reading(s) "
                           f"for {rounds} round(s) — one reading per round (H-4c-prime)")
    duplication = sum(dpr) / len(dpr)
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
        "duplication_per_round": list(dpr),
        "unsupported_completions": 0,
        "diversity": diversity,
        "unemitted_claims": claims,
        "unemitted_reclaims": reclaims,
        "unemitted_events": events,
        # H-4e-prime: the reading SET per property, the modal reading's own disagreement rate, and
        # the registered sample count. The modal reading IS `recorded_vector`.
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
        t["record_014"] = rec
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


def stamp_exp014(t, arm, draw, seed, blocks, record, recorder, call_log):
    """Stamp the draw position and the arm's own record-at-the-recording-site block."""
    t["experiment"] = "EXP-014"
    t["draw"] = draw
    t["arm"] = arm
    t["arm_label"] = ARM_LABEL[arm]
    t["max_tokens_per_call"] = CEILING
    t["call_log"] = call_log
    t["exp014"] = {
        "snapshot": SNAPSHOT, "brief": "experiments/EXP-014/brief.md (2026-09-13)",
        "amendment": "experiments/EXP-014/amendment-002-runner-decisions.md",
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
    t = stamp_exp014(_read_json(dst), arm, draw, seed, blocks, record, recorder, call_log)
    if origin:
        t["exp014"]["finalized_from"] = origin
    _write_json(dst, t)
    rec = derive_record_014(dst, frozen_task_src(), call_log=call_log, write_into=dst)
    mismatch = None
    if rc is not None and int(rc) != int(rec["checker_exit"]):
        mismatch = int(rc)
        t = _read_json(dst)
        t["record_014"]["producer_exit_disagrees_with_record"] = mismatch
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
          f"({ledger_totals()[3]}); next: python3 scripts/run_exp014.py --status", flush=True)
    if mismatch is not None:
        raise SystemExit(f"FATAL, books closed first: {dst.name} records exit "
                         f"{rec['checker_exit']} while the producer returned {mismatch} — the run "
                         "and its record disagree and the next tick must say which is right (the "
                         "disagreement is recorded in the trajectory).")
    return rec["checker_exit"]


def re_derive(arm, draw):
    """Close the books on a trajectory whose RUN already happened — offline, $0.00, no model call.

    When a producer returns, `complete_attempt_013` relocates/stamps the trajectory, derives its
    `record_014`, emits the hill events, closes the counter and closes the ledger attempt. On
    2026-09-13 R3 draw 2 died INSIDE the third step: the recording site's replay check raised a
    false alarm from the replay instrument's repair-marker defect (diag_exp012 AMEND-003) — the
    live run had rendered `J01A3-PASS` and the instrument rebuilt a file the arm never wrote. The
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
    if t.get("record_014"):
        raise SystemExit(f"REFUSING to re-derive {arm} draw {draw}: {p.name} already carries a "
                         "record — a recorded reading is never overwritten.")
    rec = derive_record_014(p, frozen_task_src(), call_log=t.get("call_log") or [], write_into=p)
    if not _hill_events_present(p.name):
        E._emit_hill_events(p)
    ctr = counter_path(arm, draw)
    c = (_read_json(ctr) if ctr.exists() else
         {"arm": arm, "draw": draw, "experiment": "EXP-014", "attempts": 1})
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
    offline, $0.00, no model call, no lane key, nothing re-bought (EXP-013 amendment-005).

    `re_derive` reconstructs a record for a trajectory that has NONE. This is its sibling for a
    trajectory whose stored reading was destroyed by the host (a starved replay that timed out and
    rendered no vector — the `C1_field` d3 shape). It is REFUSED for void evidence: a trajectory
    that rendered no verdict token is re-run (`--retry`), never re-read, because a re-read cannot
    supply a verdict the run never produced — it would invent one. The defective reading is
    archived inside the trajectory (`record_014_defective`): a reading is evidence too, and it is
    never deleted. No cost is added and the attempt count is untouched — no run happened.
    """
    p = traj_path(arm, draw)
    if not p.exists():
        raise SystemExit(f"REFUSING to re-read {arm} draw {draw}: no trajectory at {p.name} — "
                         "there is no evidence to re-read.")
    t = _read_json(p)
    old = t.get("record_014")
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
    new = derive_record_014(p, frozen_task_src(), call_log=t.get("call_log") or [])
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
                     "defective_reading_kept_at": "record_014_defective"}
    t["record_014_defective"] = old
    t["record_014"] = new
    _write_json(p, t)
    ctr = counter_path(arm, draw)
    c = _read_json(ctr) if ctr.exists() else {"arm": arm, "draw": draw, "experiment": "EXP-014",
                                              "attempts": 1}
    c.update({"failure_mode": new["failure_mode"], "conversion": new["conversion"],
              "tool_calls": new["tool_calls"], "reread": dict(new["reread"])})
    _write_json(ctr, c)
    _ledger_append({"event": "record_reread", "arm": arm, "draw": draw,
                    "attempt": int(c.get("attempts", 1)), "cost_usd": 0.0,
                    "trajectory": p.name,
                    "note": "the record is re-read OFFLINE from the run's own trajectory (the "
                            "starved recording-site replay is kept at record_014_defective). No "
                            "model call, no lane key, nothing re-bought."})
    print(f"RE-READ {p.name}: state={new['checker_state']} mode={new['failure_mode']} "
          f"failing={[q.split('_')[1] for q in new['failing_properties']] or '-'} "
          f"replay_agrees={new['replay_agrees']} cost added=$0.000000", flush=True)
    return 0


def retry_arm(arm, draw):
    """Recorded RETRY of a host-casualty run whose trajectory rendered no verdict (EXP-013 amendment-005).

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
         {"arm": arm, "draw": draw, "experiment": "EXP-014", "attempts": 1})
    prev = c.get("retry_of_void")
    if p.exists():
        t = _read_json(p)
        rec = t.get("record_014") or {}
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
        nt.setdefault("exp014", {})
        nt["exp014"]["retry_of_void"] = prev
        nt["exp014"]["finalized_from"] = (f"recorded retry: attempt 1's void trajectory is "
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


def live_preflight(what):
    """The zero-cost refusals every LIVE op must clear BEFORE it reads a lane key.

    Shared by the worker arms and the recorder phase so the two cannot drift: the dry receipt must
    certify THIS seal and THESE instruments, no announced attempt may be unreconciled, the
    pre-registered stop-line must not have been reached, the interpreter must be able to run the
    frozen checker's own pytest, and the host must not be starved. Returns the cumulative spend so
    far. Raises SystemExit with a truthful reason on any of them.
    """
    require_dry_ok()
    unreconciled_block()
    spent = cumulative_spend()
    if spent >= STOP_LINE_USD:
        raise SystemExit(f"REFUSING {what}: cumulative spend ${spent:.4f} has reached the "
                         f"pre-registered stop-line ${STOP_LINE_USD:.2f} (brief section 9). "
                         "Exceeding it needs sign-off (LAB_RULES section 9).")
    probs = interpreter_problems()
    if probs:
        raise SystemExit(
            f"REFUSING {what}: this runner's interpreter ({sys.executable}) cannot import "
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
    return spent


def run_arm(arm, draw):
    """One live run of one arm. Counters first, key last; a completed counter is never rerun."""
    ok, why = arm_ok(arm, draw, live=True)
    if not ok:
        raise SystemExit(f"dispatch refused: {why}")
    spent = live_preflight(f"a live run of {arm} draw {draw}")
    if arm == TREATMENT and load_recorder(draw) is None:
        # Phase order is part of the registration (brief sections 6.2/10.6): the recorder phase runs
        # over the calibration phase and E1 is evaluated BEFORE `C1_field` or `R3` is run, so `R4`
        # may not run ahead of its own draw's recorder block. Refused here, before the counter and
        # before the lane key: $0.00 spent, nothing written.
        raise SystemExit(
            f"REFUSING {TREATMENT} draw {draw}: the recorder phase's own block for this draw is not "
            "in experiments/EXP-014/recorder/ — E1 gates the colony read, so no colony arm may run "
            "ahead of it (brief sections 6.2/10.6). Nothing was spent and no key was read.\n"
            f"  python3 scripts/run_exp014.py recorder {draw}")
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
        c = {"arm": arm, "draw": draw, "experiment": "EXP-014", "attempts": 1}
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
        cold_rec = cold.get("record_014")
        if not cold_rec:
            raise SystemExit(f"draw {draw}'s cold source carries no recorded reading — the draw's "
                             "own cold run must complete first (brief section 4.3)")
        applicable, props_ids, assertion = blocks_from_cold(cold_rec, props)
        rung3 = assemble_rung3(props_ids, assertion)
        if arm == TREATMENT:
            # the recorder PHASE's block, read from its own store — never a call made here (the
            # phase ran before E1, and E1 cleared before this arm was allowed to start).
            recorder = load_recorder(draw)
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
        if transport_casualty(exc) or PE.provider_casualty(exc):
            close_transport_casualty("attempt_finished", arm, draw, int(c.get("attempts", 1)),
                                     sum(float(e["cost_usd"]) for e in call_log), exc)
        raise
    require_produced(arm, raw_path)
    return complete_attempt_013(arm, draw, raw_path, rc, seed, blocks, record, recorder, ctr, c,
                                call_log)


# --------------------------------------------------- E1: the instrument readout ---
# Brief sections 5.1 and 6.2. E1 is the FIRST gating stage and it gates everything after it: the
# recorder phase's delivered-by-draw rate over the calibration phase's fifteen draws, read from the
# recorder store's own blocks — the same calls that hand the record to `R4`. If E1 is missed the study
# stops at exit 5 INSTRUMENT with the instrument finding as its result and NO colony arm is run.

def _stats_and_bars():
    """`evaluations/stats.py` + `design/power_bars_014.py`, read-only (the gate's own modules)."""
    import importlib
    for extra in (LAB / "evaluations", EXP / "design"):
        if str(extra) not in sys.path:
            sys.path.insert(0, str(extra))
    return importlib.import_module("stats"), importlib.import_module("power_bars_014")


def e1_verdict(rows):
    """E1's arithmetic on one recorder block per calibration draw. Pure, $0.00.

    The GATED quantity is `delivered_by_draw = |{draws with >= 1 parsed emission}| / 15` AFTER the
    declared retry, with Wilson 95 % and exact Clopper-Pearson intervals; the bar is
    `min_k(15, 0.80)`. Reported BESIDE it, never gating: the first-attempt emission rate, the
    all-calls emitted ratio (denominator = 15 first attempts + one declared retry per parse failure),
    and the per-call failure-class census with tokens, latency and cost (brief sections 3.1, 5.1).
    """
    stats, pb = _stats_and_bars()
    n = len(rows)
    delivered = sum(1 for r in rows if r["parsed"] is True)
    first_ok = sum(1 for r in rows if r["attempts"] and r["attempts"][0].get("parsed") is True)
    calls = sum(len(r["attempts"]) for r in rows)
    emitted_calls = sum(1 for r in rows for a in r["attempts"] if a.get("parsed") is True)
    bar = pb.min_k(n, pb.DELIVERED_FLOOR)
    cleared = bool(n == DRAWS_PRIMARY and delivered >= bar)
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
        f"E1 is a SCREEN at {pb.DELIVERED_FLOOR:.2f}, not a test of equality: a true-0.80 instrument "
        f"clears this bar {pb.binom_tail(bar, n, 0.80):.4f} of the time, a true-0.90 one "
        f"{pb.binom_tail(bar, n, 0.90):.4f}, a true-0.70 one {pb.binom_tail(bar, n, 0.70):.4f} — and "
        f"an instrument at EXP-013's measured 0.375 clears it {pb.binom_tail(bar, n, 0.375):.4f} "
        "(design/power_bars_014.txt).",
        f"reported beside the gated quantity (NOT gating): first-attempt emission {first_ok}/{n} = "
        f"{first_ok / max(1, n):.4f} (wilson95 {stats.fmt(stats.wilson_ci(first_ok, n))}); "
        f"all-calls emitted {emitted_calls}/{calls} = {emitted_calls / max(1, calls):.4f} "
        f"(wilson95 {stats.fmt(stats.wilson_ci(emitted_calls, calls))}, cp95 "
        f"{stats.fmt(stats.clopper_pearson_ci(emitted_calls, calls))}); the denominator is {n} first "
        "attempts + one declared retry per parse failure (I-2).",
        f"recorder line item: ${sum(float(r['cost_usd']) for r in rows):.6f} over {calls} call(s) "
        f"across {n} draws; per-call ceilings recorded "
        f"{sorted({int(r['output_ceiling_tokens']) for r in rows})} tokens (I-1).",
    ]
    if census:
        notes.append("recorder failure-class census (I-1): " + "; ".join(
            f"{cls} n={c['n']} tokens={c['tokens']} latency={c['latency_s']:.1f}s "
            f"cost=${c['cost_usd']:.6f}" for cls, c in sorted(census.items())))
    else:
        notes.append("recorder failure-class census (I-1): no failed call anywhere in the "
                     "calibration phase")
    return {"cleared": cleared, "delivered": delivered, "bar": bar, "n": n, "first_ok": first_ok,
            "emitted_calls": emitted_calls, "calls": calls, "census": census, "detail": detail,
            "notes": notes}


def instrument(write=True):
    """E1 from the recorder phase's own store — zero model calls, $0.00 (brief section 5.1).

    Exit 0 when E1 clears (Phase B1 may start); exit 5 INSTRUMENT when it does not, in which case the
    colony arms are NOT run and NOT read and the instrument finding is the result (brief section 6.7).
    An INCOMPLETE phase is neither: it prints what is missing and returns 1 without concluding.
    """
    missing = [d for d in range(1, DRAWS_PRIMARY + 1) if load_recorder(d) is None]
    if missing:
        print(f"INSTRUMENT: the calibration phase is incomplete — no recorder block for draw(s) "
              f"{missing}; E1 is read from all {DRAWS_PRIMARY} draws (brief section 5.1). A partial "
              "phase concludes nothing and no colony arm is run on this readout.")
        return 1
    rows = [load_recorder(d) for d in range(1, DRAWS_PRIMARY + 1)]
    v = e1_verdict(rows)
    print(f"E1 INSTRUMENT (EXP-014, snapshot {SNAPSHOT}, recorder ceiling {RECORDER_CEILING} "
          f"tokens/call, retry declared {MAX_RECORDER_ATTEMPTS - 1})")
    print(f"  {v['detail']}")
    for nt in v["notes"]:
        print(f"  (i) {nt}")
    for d, r in zip(range(1, DRAWS_PRIMARY + 1), rows):
        print(f"  draw {d:02d}: parsed={r['parsed']} delivered_by={r['delivered_by']!r} "
              f"dose={r['dose']:9} classes={r['failure_classes']} "
              f"cost=${float(r['cost_usd']):.6f} tokens={r['completion_tokens']}")
    print("  -> " + ("E1 CLEARED — Phase B1 may start (the colony arms are readable)"
                     if v["cleared"]
                     else "E1 NOT CLEARED — exit 5 INSTRUMENT: the colony arms are NOT run and NOT "
                          "read. This is an instrument finding, not a verdict about colonies or "
                          "records (brief section 6.7)."))
    if write:
        _write_json(PROBES / "phase_r_instrument.json",
                    {"snapshot": SNAPSHOT, "phase": "R (INSTRUMENT)", "at": R.now_iso(),
                     "model": MODEL, "recorder_ceiling_tokens": RECORDER_CEILING,
                     "retry_declared": MAX_RECORDER_ATTEMPTS - 1, "cleared": v["cleared"],
                     "delivered": v["delivered"], "n": v["n"], "bar": v["bar"],
                     "first_attempt_emitted": v["first_ok"], "all_calls_emitted": v["emitted_calls"],
                     "calls": v["calls"], "failure_class_census": v["census"], "detail": v["detail"],
                     "notes": v["notes"],
                     "rows": [dict({"draw": d}, **r) for d, r in
                              zip(range(1, DRAWS_PRIMARY + 1), rows)]})
    return 0 if v["cleared"] else 5


def recorder_phase(draw):
    """LIVE: the recorder phase for ONE draw (brief sections 3.1-3.2, 6.2, 10.6).

    Its own phase, its own counter and its own store, run over the calibration phase's cold sources
    BEFORE any colony arm runs, because E1 gates the colony read. Refused when the draw's cold source
    is missing, when A-0 is unmet (an unadmitted snapshot parks the experiment with a diagnostic
    rather than spending on a record nobody may read), when the spend ledger has an unreconciled
    attempt, or when the dry receipt does not certify this seal.
    """
    if not isinstance(draw, int) or isinstance(draw, bool) or not 1 <= draw <= DRAWS_PRIMARY:
        raise SystemExit(f"the recorder phase runs on the primary draws 1..{DRAWS_PRIMARY}; got "
                         f"{draw!r}")
    if not have_traj(COLD_ARM, draw):
        raise SystemExit(f"REFUSING the recorder phase for draw {draw}: this draw's cold source "
                         f"({traj_name(COLD_ARM, draw)}) does not exist — the recorder's window IS "
                         "the cold source (brief section 3.2). $0.00 spent, no ledger line, no key "
                         "read.")
    adm, detail = admission_state()
    if adm is not True:
        raise SystemExit(f"REFUSING the recorder phase for draw {draw}: A-0 is not admitted "
                         f"({detail}); an unadmitted snapshot parks the experiment with the "
                         "diagnostic as its finding (brief section 7), so no paid phase runs on it. "
                         "$0.00 spent, no counter written, no ledger line, no key read.")
    live_preflight(f"the recorder phase for draw {draw}")
    ctr = CTR / f"recorder-draw{draw:02d}.json"
    c = (_read_json(ctr) if ctr.exists()
         else {"arm": "recorder", "draw": draw, "experiment": "EXP-014", "attempts": 1})
    if c.get("status") == "done" and load_recorder(draw) is not None:
        raise SystemExit(f"REFUSING to re-run the recorder phase for draw {draw}: its counter says "
                         "done and its block is in the store. A recorder block is evidence; "
                         "re-running it would double-spend and destroy a record.")
    if c.get("status") == "started":
        print(f"WARNING: the recorder phase for draw {draw} has a 'started' counter with no block — "
              "the previous attempt died mid-flight; the retry is recorded on the counter.",
              flush=True)
        c["attempts"] = int(c.get("attempts", 1)) + 1
    c.update({"status": "started", "started_at": R.now_iso(), "model": MODEL, "lane": LANE,
              "snapshot": SNAPSHOT, "recorder_ceiling_tokens": RECORDER_CEILING})
    _write_json(ctr, c)
    task_src = frozen_task_src()
    props = D.properties(task_src)
    cold = load_traj(COLD_ARM, draw)
    if not cold.get("record_014"):
        raise SystemExit(f"draw {draw}'s cold source carries no recorded reading — the recorder is "
                         "handed a record, and there is none (brief section 3.2; the isolation of "
                         "the provider physics whose token shape is the finding is unaffected)")
    key, keyname = E.load_lane_key()
    block = run_recorder(draw, cold, task_src, props, key, keyname, int(c.get("attempts", 1)))
    c.update({"status": "done", "finished_at": R.now_iso(), "parsed": block["parsed"],
              "delivered_by": block["delivered_by"], "dose": block["dose"],
              "cost_usd": block["cost_usd"], "tool_calls": block["tool_calls"],
              "completion_tokens": block["completion_tokens"],
              "failure_classes": block["failure_classes"]})
    _write_json(ctr, c)
    print(f"RECORDER PHASE draw {draw}: parsed={block['parsed']} "
          f"delivered_by={block['delivered_by']!r} dose={block['dose']} "
          f"cost=${float(block['cost_usd']):.6f} classes={block['failure_classes']}", flush=True)
    print(f"SPEND so far: ${cumulative_spend():.6f} of the ${STOP_LINE_USD:.2f} stop-line "
          f"({ledger_totals()[3]})", flush=True)
    return 0


def instrument_check():
    """The I-1/I-2/I-3 recorder protocol and the E1 arithmetic as a truth table, offline, $0.00.

    Six worlds, each through the REAL `run_recorder` with a scripted model: (1) the first attempt
    parses; (2) the first attempt emits nothing AT the recorder ceiling and the retry parses —
    delivered_by 'retry', two calls, both priced; (3) both attempts ceiling-bound — null_dose and the
    rung-4 block IS the rung-3 block (intention-to-treat); (4) the object followed by trailing prose
    (I-3); (5) a line of prose containing a stray brace pair BEFORE the object; (6) a bare node NAME,
    normalised to the node-id form. Every produced block is read back through the GATE'S OWN recorder
    reader and its H-4h discipline clause. Finally the E1 arithmetic is exercised on scripted
    fifteen-draw sets: 12 delivered clears the bar, 11 does not.
    """
    problems = []
    task_src = frozen_task_src()
    props = list(D.properties(task_src))
    mirror, violated = MIRROR_PROPERTY, CORE_PROPERTY
    cold_vec = {p: (p != violated) for p in props}
    cold = {"recorded_vector": dict(cold_vec), "failure_mode": "PROPERTY"}
    cold_traj = {"content": "", "record_014": {"failure_mode": "PROPERTY",
                                               "recorded_vector": dict(cold_vec)}}
    good = json.dumps({"causal_hypothesis": "the refusal path swallows the spool error before the "
                                            "journal records it, so the bounded surfacing never "
                                            "happens",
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
         [good + "\n\nExplanation: the lock is held across the spool write."], (), True, "first",
         "coupled"),
        ("a stray brace pair before the object",
         ["the region { app/spool.py } is implicated.\n" + good], (), True, "first", "coupled"),
        ("a bare node NAME, normalised",
         [json.dumps({"causal_hypothesis": "the spool error is swallowed before the journal sees it",
                      "coupled_property": mirror})], (), True, "first", "coupled"),
    ]
    G = _gate_module()
    saved = R.call_model
    print("RECORDER PROTOCOL CHECK — I-1/I-2/I-3 (scripted model, $0.00, no key, no network):")
    try:
        with offline_ledger(Path(tempfile.mkdtemp(prefix="exp014-rec-check-")) / "spend.jsonl"):
            for label, replies, ceiling_hits, want_parsed, want_by, want_dose in worlds:
                R.call_model = scripted(replies, ceiling_hits)
                blk = run_recorder(1, cold_traj, task_src, props, "dry-stub-key", "dry-stub",
                                   store=False)
                gprob = []
                G._check_recorder("record-check", blk, gprob)
                viol = G.recorder_violations({"recorder": blk, "cold": {G.COLD_ARM: cold}}, props)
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
                    problems.append(f"{label}: a run to the ceiling was not classed ceiling_bound "
                                    f"(got {blk['attempts'][0]['failure_class']!r})")
                if len(ceiling_hits) == 2 and len(blk["attempts"]) != MAX_RECORDER_ATTEMPTS:
                    problems.append(f"{label}: the retry count is not the declared "
                                    f"{MAX_RECORDER_ATTEMPTS}")
                r3 = assemble_rung3([f"{SPEC_REL}::{violated}"], "E   AssertionError: fixture")
                r4 = assemble_rung4(r3, blk)
                if want_dose == "null_dose" and r4 != r3:
                    problems.append(f"{label}: null_dose handed a block that is not the rung-3 one")
                if want_dose == "coupled" and not r4.startswith(r3 + "\nCOUPLING: "):
                    problems.append(f"{label}: a coupled draw's rung-4 block is not r3 + the "
                                    "coupling lines")
                if TRAP_SENTINEL in r3 or TRAP_SENTINEL in r4:
                    problems.append(f"{label}: the sentinel is in an assembled block")

            def rows_for(delivered, first_ok):
                rows = []
                for i in range(DRAWS_PRIMARY):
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
                                 "delivered_by": ("first" if first_good else
                                                  ("retry" if got else None)),
                                 "cost_usd": sum(a["cost_usd"] for a in att),
                                 "completion_tokens": [a["completion_tokens"] for a in att],
                                 "output_ceiling_tokens": RECORDER_CEILING,
                                 "failure_classes": [a["failure_class"] for a in att]})
                return rows

            v12, v11 = e1_verdict(rows_for(12, 9)), e1_verdict(rows_for(11, 9))
            print(f"  [E1 arithmetic] 12/15 delivered -> cleared={v12['cleared']} "
                  f"(bar {v12['bar']}), first-attempt {v12['first_ok']}/15, calls {v12['calls']}; "
                  f"11/15 delivered -> cleared={v11['cleared']}")
            if not v12["cleared"] or v12["bar"] != 12:
                problems.append(f"E1 arithmetic: 12/15 does not clear the bar {v12['bar']}")
            if v11["cleared"]:
                problems.append("E1 arithmetic: 11/15 cleared a 12/15 bar")
            if v12["first_ok"] != 9:
                problems.append("E1 arithmetic: the first-attempt rate is not read separately")
            if v12["calls"] != DRAWS_PRIMARY + (DRAWS_PRIMARY - 9):
                problems.append(f"E1 arithmetic: the all-calls denominator is {v12['calls']}, "
                                f"expected {DRAWS_PRIMARY} first attempts + a retry on each of the "
                                f"{DRAWS_PRIMARY - 9} failures")
    finally:
        R.call_model = saved
    print(f"RECORDER PHASE CHECK: {'OK' if not problems else 'FAILED'}")
    for pr in problems:
        print(f"  ! {pr}")
    return 0 if not problems else 1


# ------------------------------------------------------------------ A-0 admission ---

def probe_blocks(props):
    """The five probe records, DERIVED from draws 1-5's own cold records (brief section 7.1)."""
    probes = []
    for d in range(1, PROBE_DRAWS + 1):
        if not have_traj(COLD_ARM, d):
            raise RuntimeError(f"draw {d} has no cold source yet — the probe block needs the first "
                               f"{PROBE_DRAWS} draws' cold runs")
        t = load_traj(COLD_ARM, d)
        rec = t.get("record_014")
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
    print(f"A-0 ADMISSION (EXP-014, snapshot {SNAPSHOT})")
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

def assemble_draw(draw, props, src=None, rec_src=None):
    """One draw's scored record: the trajectories that recorded it AND its own recorder block.

    Nothing here is authored: the rung-3 content is EXTRACTED from the draw's own cold source, and
    the rung-4 block is read from the RECORDER PHASE'S OWN block (the store the phase writes, brief
    section 10.6 — the recorder is not a colony arm and its block is not part of a trajectory); both
    are cross-checked against the assembly this runner performed, and a disagreement is a hard error
    (never a smoothed number).
    """
    src = src or (lambda arm, d: traj_path(arm, d))
    rec_src = rec_src or (lambda d: load_recorder(d))
    cold_rec = _read_json(src(COLD_ARM, draw))["record_014"]
    blocks3 = _read_json(src(CONTROL, draw))["exp014"]["rho"]
    blocks4 = _read_json(src(TREATMENT, draw))["exp014"]["rho"]
    blocksf = _read_json(src(FIELD, draw))["exp014"]["rho"]
    recorder = rec_src(draw)
    if recorder is None:
        raise RuntimeError(f"draw {draw}: no recorder block — the recorder is its own phase and "
                           "runs before any colony arm (brief sections 6.2/10.6); a draw cannot be "
                           "scored without the block its own R4 arm was handed")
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
        rec = _read_json(src(arm, draw))["record_014"]
        out = {k: rec[k] for k in REC_FIELDS}
        out["handed_record_hash"] = h
        out["traj"] = (traj_ref(arm, draw) if src is None or src(arm, draw) == traj_path(arm, draw)
                       else _file_ref(src(arm, draw), arm, draw))
        hot[arm] = out
    cold = _read_json(src(COLD_ARM, draw))["record_014"]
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
    """The results document (schema: experiments/EXP-014/results.template_014.json)."""
    res = _read_json(EXP / "results.template_014.json")
    res.pop("_comment", None)
    if mode == "fixture":
        res["_fixture"] = ("EXP-014 record-path fixture (built in /tmp by scripts/run_exp014.py "
                           "--dry; NOT a live record, no draw scored)")
    res["meta"].update({
        "date": str(date.today()),
        "runner": RUNNER_NAME + f" (lane {LANE} / {MODEL})",
        "verification_mode": mode,
        "cohort": cohort, "n_draws": n_draws, "snapshot": SNAPSHOT,
        "core_property": CORE_PROPERTY, "mirror_property": MIRROR_PROPERTY,
        "cold_baseline": {TASK_ID: baseline},
        "a0_probes": probes, "admitted_tasks": [TASK_ID] if admitted else [],
        "parked_tasks": [] if admitted else [TASK_ID], "a0_detail": detail,
        # The harness block is the gate's own GEOMETRY plus BOTH ceilings and the declared retry:
        # geometry is HELD from EXP-013 (section 4.1, HYP-018 is not exercised), the workers' ceiling
        # stays 4000 so the worker reliability endpoint stays comparable, and the recorder's own 6000
        # is this experiment's registered treatment (section 3.1 I-1/I-2).
        "harness": {"workers": 3, "regions": 3, "rounds": 2, "reactivation": True,
                    "repair_budget": 1,
                    "max_calls_per_attempt": BUDGET["max_tool_calls"],
                    "max_cost_per_attempt_usd": BUDGET["max_cost_usd"],
                    "worker_output_ceiling_tokens": CEILING,
                    "recorder_output_ceiling_tokens": RECORDER_CEILING,
                    "recorder_retry_declared": MAX_RECORDER_ATTEMPTS - 1,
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
        res["meta"]["spend_ledger"] = "experiments/EXP-014/spend_ledger.jsonl (append-only)"
        res["meta"]["spend_detail"] = ledger_detail
    else:
        res["meta"]["cumulative_spend_usd"] = 0.0
    res["_comment"] = (
        "EXP-014 results.json. Every value read from experiments/EXP-014/trajectories/*.json, where "
        "it was recorded at the recording site by scripts/run_exp014.py: the vector, failure_mode "
        "and assertion come from re-running the frozen checker over the files the arm itself "
        "emitted (diag_exp014.replay), the verdict state from the trajectory's own evidence through "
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
    print("NEXT: python3 experiments/EXP-014/benchmark_gate_014.py")
    return 0


# ---------------------------------------------------------------- status (no cost) ---

def status():
    print(f"EXP-014 status — snapshot {SNAPSHOT}, model {MODEL}, stop-line ${STOP_LINE_USD:.2f}, "
          f"worker ceiling {CEILING} tokens/call, recorder ceiling {RECORDER_CEILING} tokens/call")
    for arm in ARMS:
        have = [d for d in range(1, DRAWS_COHORT2 + 1) if have_traj(arm, d)]
        print(f"  {arm:10} {len(have)} run(s): {have if have else '-'}")
    rblocks = [d for d in range(1, DRAWS_PRIMARY + 1) if load_recorder(d)]
    print(f"  recorder phase (its own store): {len(rblocks)}/{DRAWS_PRIMARY} block(s) "
          f"{rblocks if rblocks else '-'}")
    ins = PROBES / "phase_r_instrument.json"
    if ins.exists():
        v = _read_json(ins)
        print(f"  E1: {'CLEARED' if v.get('cleared') else 'NOT CLEARED'} "
              f"({v.get('delivered')}/{v.get('n')} delivered, bar {v.get('bar')})")
    else:
        print("  E1: not rendered (--instrument reads the recorder phase's own blocks)")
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
        gaps = [d for d in range(1, DRAWS_PRIMARY + 1) if not have_traj(COLD_ARM, d)]
        if gaps:
            nxt.append(f"Phase A: {len(gaps)} cold source(s) outstanding, first {gaps[:3]}")
        elif len(rblocks) < DRAWS_PRIMARY:
            nxt.append(f"Phase R (recorder, ~$0.05): {DRAWS_PRIMARY - len(rblocks)} draw(s) "
                       f"outstanding — `recorder <draw>`, then --instrument (E1 gates Phase B)")
        elif not ins.exists():
            nxt.append("read E1 from the recorder phase: --instrument (exit 5 if unmet)")
        elif not _read_json(ins).get("cleared"):
            nxt.append("E1 unmet: exit 5 INSTRUMENT — the colony arms are not run (write the "
                       "instrument finding)")
        else:
            hot = [f"{a} draw {d}" for d in range(1, DRAWS_PRIMARY + 1) for a in HOT_ARMS
                   if not have_traj(a, d)]
            nxt.append((f"Phase B1/B2: {len(hot)} colony run(s) outstanding, first {hot[:3]}"
                        if hot else "--score, then benchmark_gate_014.py"))
    print("  next: " + "; ".join(nxt))
    return 0


# ------------------------------------------------- the zero-cost dry verification ---

def _gate_exit(results_path):
    """Run the pre-registered gate exactly as the operator would (its own exit code)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("benchmark_gate_014", EXP / "benchmark_gate_014.py")
    G = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(G)
    saved = sys.argv
    try:
        sys.argv = [str(EXP / "benchmark_gate_014.py"), str(results_path)]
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
    fixture is drawn-stamped and copied per draw; nothing here touches EXP-014's counters, ledger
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
        cold_rec = derive_record_014(cold_raw, task_src, call_log=cl.entries, write_into=cold_raw)
        _write_json(cold_raw, stamp_exp014(_read_json(cold_raw), COLD_ARM, 1, None, None, None,
                                           None, cl.entries))
        out["records"][COLD_ARM] = cold_rec
        out["paths"][COLD_ARM] = cold_raw

        applicable, props_ids, assertion = blocks_from_cold(cold_rec, props)
        rung3 = assemble_rung3(props_ids, assertion)
        R.call_model = _stub_recorder_call
        recorder = run_recorder(1, _read_json(cold_raw), task_src, props, "dry-stub-key",
                                "dry-stub", root=fx / "recorder")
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
            t = stamp_exp014(_read_json(raw), arm, 1, {"fixture": arm}, blocks, rec,
                             (recorder if arm == TREATMENT else None), cl.entries)
            _write_json(raw, t)
            d = derive_record_014(raw, task_src, call_log=cl.entries, write_into=raw)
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
            t["exp014"]["draw"] = d
            t["exp014"]["arm"] = arm
            p = traj / f"{arm}-draw{d:02d}.json"
            _write_json(p, t)
            src[(arm, d)] = p
    out["src"] = lambda arm, d: src[(arm, d)]
    # the recorder phase's OWN store, one file per draw: what `load_recorder` reads live, and what
    # `assemble_draw` re-reads at scoring time (never a field of a colony trajectory).
    recdir = fx / "recorder"
    for d in range(1, DRAWS_PRIMARY + 1):
        store_recorder(d, recorder, recdir)
    out["rec_src"] = lambda d: load_recorder(d, recdir)
    out["recorder_root"] = recdir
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

    # 1. the seal: EXP-011/012 INTACT + EXP-014's copy byte-identical + EXP-014's own seal
    probs = FZ.source_problems()
    if probs:
        problems += [f"provenance: {p}" for p in probs]
    if FZ.verify(TASKS) != 0:
        problems.append("seal: EXP-014's own FREEZE.json does not cover the copy")
    note("seal: EXP-011/012 INTACT + copy byte-identical + EXP-014 seal INTACT "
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
    tmp = Path(tempfile.mkdtemp(prefix="exp014-dry-frozen-"))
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

    # 3b. the interpreter preflight (the `R3` d6 casualty class, EXP-013 amendment-005). The frozen checker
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

    # 4. the replay instrument's own receipt: H-4e-prime's instrument must reproduce the frozen
    #    corpus it is calibrated against before a single EXP-014 record can be scored (brief
    #    section 10.4: EXP-013's 60 trajectories, exactly as the gate's own H-4e did).
    st = PROBES / "diag_exp014_selftest.json"
    if not st.exists():
        problems.append("no replay self-test receipt — run python3 scripts/diag_exp014.py "
                        "--selftest (it re-derives EXP-013's recorded exits on all 60 trajectories)")
    else:
        s = _read_json(st)
        if s.get("replay_and_token_agree") != s.get("trajectories"):
            problems.append(f"the replay instrument's self-test is not clean: "
                            f"{s.get('replay_and_token_agree')}/{s.get('trajectories')}")
        note(f"replay instrument self-test: {s.get('replay_and_token_agree')}/"
             f"{s.get('trajectories')} {s.get('corpus')} trajectories reproduced (H-4e-prime's "
             "floor: EXP-013's frozen corpus)")

    # 4b. the runner and the FROZEN GATE must agree on the schema and the registered constants: a
    #     runner that writes a field the gate does not read, or records a ceiling the gate does not
    #     hold, is a drift the gate would refuse at the worst possible moment.
    _G = _gate_module()
    _missing = [f for f in _G.REC_FIELDS if f not in REC_FIELDS]
    if _missing:
        problems.append(f"results.json would omit gate field(s) {_missing}")
    for _n, _a, _b in (("CORE_PROPERTY", _G.CORE_PROPERTY, CORE_PROPERTY),
                       ("MIRROR_PROPERTY", _G.MIRROR_PROPERTY, MIRROR_PROPERTY),
                       ("WORKER_CEILING", _G.WORKER_CEILING, CEILING),
                       ("RECORDER_CEILING", _G.RECORDER_CEILING, RECORDER_CEILING),
                       ("MAX_RECORDER_ATTEMPTS", _G.MAX_RECORDER_ATTEMPTS, MAX_RECORDER_ATTEMPTS),
                       ("READING_SET_K", _G.READING_SET_K, READING_SET_K),
                       ("SPEC_REL", _G.SPEC_REL, SPEC_REL),
                       ("RECORDER_SEES", tuple(_G.RECORDER_SEES), tuple(RECORDER_SEES)),
                       ("RECORDER_WITHHELD", tuple(_G.RECORDER_WITHHELD),
                        tuple(RECORDER_WITHHELD))):
        if _a != _b:
            problems.append(f"the gate holds {_n}={_a!r} while this runner holds {_b!r}")
    for _n, _v in _G.GEOMETRY.items():
        if _v != {"workers": 3, "regions": 3, "rounds": 2, "reactivation": True,
                  "repair_budget": 1, "max_calls_per_attempt": BUDGET["max_tool_calls"],
                  "max_cost_per_attempt_usd": BUDGET["max_cost_usd"]}[_n]:
            problems.append(f"the gate holds geometry {_n}={_v!r}, this runner {BUDGET}")
    note(f"gate agreement: the runner's record fields, both ceilings, the core/mirror pair, the "
         f"reading-set k={READING_SET_K}, the visibility window and the held geometry all match "
         "experiments/EXP-014/benchmark_gate_014.py")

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
    with offline_ledger(Path(tempfile.mkdtemp(prefix="exp014-rec-check-")) / "spend.jsonl"):
        rc = record_check()
    note(f"recorder protocol self-test: {'OK' if rc == 0 else 'FAILED'} (nine scripted worlds — "
         "the I-2 retry world, the trailing-prose world and the two-attempt ceiling-bound world "
         "among them — read back through the gate's own recorder clauses)")
    if rc != 0:
        problems.append("the recorder protocol's offline self-test failed")

    # 6b. the recorder PHASE and the E1 arithmetic, offline (I-1/I-2/I-3 + the screen)
    with offline_ledger(Path(tempfile.mkdtemp(prefix="exp014-inst-check-")) / "spend.jsonl"):
        rc = instrument_check()
    note(f"instrument check: {'OK' if rc == 0 else 'FAILED'} (six protocol worlds through the real "
         "recorder path at the recorder's own ceiling, plus the E1 arithmetic: 12/15 clears the "
         "12/15 bar, 11/15 does not)")
    if rc != 0:
        problems.append("the instrument check (recorder phase + E1 arithmetic) failed")

    # 7. the spend ledger (append-only, blocking, reconcilable) as a truth table on /tmp
    _saved_ledger = globals()["SPEND_LEDGER"]
    _tmp_led = Path(tempfile.mkdtemp(prefix="exp014-ledger-"))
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
        # (iii-b) the PROVIDER-ERROR-ENVELOPE class landed at this clean window
        # (`scripts/provider_envelope_014.py`, wired into BOTH crash sites above). Two rows, in both
        # directions, driven through the REAL frozen call site with `urlopen` stubbed — no socket, no
        # key, $0.00. The provider's own error envelope (a body with no `choices`) must now SETTLE:
        # on 2026-09-15 08:31:53Z the same event left `R3` draw 4's announced pair OPEN and an
        # operator priced it by hand at the runner's own bound ($0.032480).
        import provider_envelope_014 as _PE
        _env_body = json.dumps({"error": {"message": "rate limited", "code": 429}}).encode()
        _e_res, _e_exc, _e_seen = _PE._call_with_body(_env_body)
        if not (isinstance(_e_exc, KeyError) and _e_exc.args == ("choices",)):
            problems.append(f"the envelope fixture did not reproduce the live event (raised "
                            f"{type(_e_exc).__name__ if _e_exc else None}) — this row would be "
                            f"testing itself")
        elif not (transport_casualty(_e_exc) or _PE.provider_casualty(_e_exc)):
            problems.append("the provider's own error envelope is NOT settled by the predicate the "
                            "crash sites now read — a provider death still vanishes from the store")
        if not _e_seen or _e_seen[0].get("url") != R.OPENROUTER_URL:
            problems.append("the envelope row did not go through the frozen call site's own URL")
        # the negative direction: the SAME class and the SAME key, raised OUTSIDE the frozen call
        # site. That is a local defect; settling it would be a widened net, not a discrimination.
        try:
            raise KeyError("choices")
        except KeyError as _local:
            if transport_casualty(_local) or _PE.provider_casualty(_local):
                problems.append("a LOCAL KeyError('choices') is settled as a provider casualty: the "
                                "repair widened a net instead of discriminating")
        # and the wiring itself must be present at both crash sites — a half-landed repair is the
        # half-finished edit this pin exists to catch. The needle is assembled from two pieces so
        # this census cannot count its own literal.
        _needle = "transport_casualty(exc) or PE." + "provider_casualty(exc):"
        _lines = Path(__file__).read_text().splitlines()
        _wired = sum(1 for _l in _lines if _needle in _l)
        _bare = sum(1 for _l in _lines if _l.strip() == "if transport_casualty(exc):")
        if _wired != 2 or _bare:
            problems.append(f"the crash sites read the wired predicate {_wired} time(s) and carry "
                            f"{_bare} bare site(s) — exactly two wired sites and none bare expected")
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
    fx = Path(tempfile.mkdtemp(prefix="exp014-dry-recordpath-"))
    try:
        with offline_ledger(fx / "spend_ledger.jsonl"):
            corpus = _fixture_corpus(fx)
        for n in corpus["notes"]:
            note(n)
        props = list(D.properties(corpus["tasks"]))
        draws = {str(d): assemble_draw(d, props, src=corpus["src"], rec_src=corpus["rec_src"])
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
        # The forgery must be INTERNALLY COHERENT to test the replay stage (which is the strongest
        # ground truth the gate has): its reading sets must be consistent with its forged modal
        # vector, or the H-4e-prime SCHEMA clause refuses it first and the replay never gets to
        # speak. Both bites are pinned below, in that order.
        _rec.update({"checker_state": "PASS", "checker_token": "J01A3-PASS", "checker_exit": 0,
                     "recorded_exit": 0, "replayed_exit": 0, "recorded_vector": dict(_allpass),
                     "replayed_vector": dict(_allpass), "conversion": 1, "success": 1,
                     "failure_mode": None,
                     "recorded_reading_sets": {_p: [True] for _p in props_g},
                     "reading_disagreement_rate": {_p: 0.0 for _p in props_g}})
        p3 = fx / "results_live_forged.json"
        _write_json(p3, forged)
        rc3, out3 = _gate_run(p3)
        if rc3 != 3:
            problems.append(f"the gate judged a forged LIVE record (exit {rc3}, expected 3)")
        elif "does not describe the trajectory" not in out3:
            problems.append("the forged live record was refused, but not by the replay stage")
        note(f"a forged live record (a self-consistent solve no trajectory supports, its reading "
             f"sets rewritten to match): exit={rc3} — refused by the gate's own re-replay, not "
             "judged")

        # 9b-ii. the reading-set clause is its OWN bite: a record whose modal vector is not one of
        #        its own observed readings is a SCHEMA error (exit 3) raised before any replay, so a
        #        lie that contradicts its own evidence cannot even reach the replay stage.
        forged2 = json.loads(json.dumps(live))
        _rec2 = forged2["tasks"][TASK_ID]["draws"]["2"]["hot"][TREATMENT]
        _rec2.update({"checker_state": "PASS", "checker_token": "J01A3-PASS", "checker_exit": 0,
                      "recorded_exit": 0, "replayed_exit": 0, "recorded_vector": dict(_allpass),
                      "replayed_vector": dict(_allpass), "conversion": 1, "success": 1,
                      "failure_mode": None})
        p4 = fx / "results_live_forged_sets.json"
        _write_json(p4, forged2)
        rc4, out4 = _gate_run(p4)
        if rc4 != 3:
            problems.append(f"the gate judged a record whose modal vector contradicts its own "
                            f"reading sets (exit {rc4}, expected 3)")
        elif "not in its own reading set" not in out4:
            problems.append("a reading-set contradiction was refused, but not by the H-4e-prime "
                            "schema clause")
        note(f"the reading-set clause bites on its own: a modal vector that is not one of its own "
             f"observed readings is a schema error (exit={rc4}), raised before any replay")

        # 9c. the CRASHED branch of the RECORD PATH (the blind spot the fixture suite shared until
        #     EXP-013 amendment-004): a trajectory whose own evidence rendered NO verdict token must record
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
        vt.pop("record_014", None)
        vt["checker_marker"] = None
        vt["checker_verdict"] = "SUMMARY: No module named pytest"
        if isinstance(vt.get("checker"), dict):
            vt["checker"]["verdict_marker"] = None
        _write_json(void_path, vt)
        vrec = derive_record_014(void_path, corpus["tasks"], call_log=vt.get("call_log") or [])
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

        # 9d. the two repair ops (EXP-013 amendment-005), offline on the fixture store. What a zero-cost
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
                _keys = list(_t["record_014"]["recorded_vector"])
                _defective = dict(_t["record_014"],
                                  recorded_vector={k: False for k in _keys},
                                  replayed_vector={k: False for k in _keys},
                                  failure_mode=None,
                                  failure_mode_basis="no vector rendered (starved replay)")
                _t["record_014"] = _defective
                _write_json(_j, _t)
                if re_read(CONTROL, 1) != 0:
                    problems.append("--re-read did not return 0 on a defective reading")
                _after = _read_json(_j)
                _fresh_vec = D.replay(_read_json(_j), corpus["tasks"])["vector"]
                if _after.get("record_014_defective") != _defective:
                    problems.append("--re-read did not keep the defective reading verbatim")
                if _after["record_014"]["recorded_vector"] != _fresh_vec:
                    problems.append("--re-read did not repair the vector to the run's own evidence")
                if not _refusal(re_read, CONTROL, 1, "already re-read"):
                    problems.append("--re-read accepted a second pass over the same reading")
                _v = _read_json(corpus["src"](COLD_ARM, 1))
                _v["checker_marker"] = None
                _v["checker_verdict"] = "SUMMARY: No module named pytest"
                _v["record_014"]["checker_token"] = None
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
                              "worker_ceiling_tokens": CEILING,
                              "recorder_ceiling_tokens": RECORDER_CEILING,
                              "recorder_retry_declared": MAX_RECORDER_ATTEMPTS - 1,
                              "snapshot": SNAPSHOT, "checks": checks, "problems": problems})
    if problems:
        print("DRY CHECK: PROBLEMS")
        for pr in problems:
            print(f"  ! {pr}")
        return 1
    print("DRY CHECK: OK — ZERO live calls, no lane key read, no network. The seal is intact and "
          "the copy provable; the trap still fails; the replay instrument re-derives EXP-013's "
          "whole frozen 60-trajectory corpus; the colony geometry, the dispatch rule, the RECORDER "
          f"protocol (I-1/I-2/I-3, nine worlds) and the E1 arithmetic (12/15 clears the bar, 11/15 "
          "does not) pass their offline self-tests; the runner's record fields, both ceilings and "
          "the core/mirror pair agree with the frozen gate; and the whole record path (real "
          "producers -> frozen checker -> vector + failure_mode + reading sets -> blocks -> "
          "rung-3/rung-4 handed record -> the recorder phase's own store -> scoring assembly -> "
          "pre-registered gate, live-mode re-replay included) runs end to end and is refused when "
          "corrupted, forged or self-contradictory. The receipt is written for the live runs' "
          "guard.")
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
        with offline_ledger(Path(tempfile.mkdtemp(prefix="exp014-recordcheck-")) / "spend.jsonl"):
            return record_check()
    if args[0] == "--admission":
        return admission()
    if args[0] == "--instrument":
        return instrument()
    if args[0] == "--instrument-check":
        with offline_ledger(Path(tempfile.mkdtemp(prefix="exp014-instcheck-")) / "spend.jsonl"):
            return instrument_check()
    if args[0] == "--re-derive":
        if len(args) != 3:
            raise SystemExit("usage: --re-derive <arm> <draw>  (offline, $0.00: re-reads a "
                             "trajectory the run itself wrote; never a substitute for a run)")
        return re_derive(args[1], int(args[2]))
    if args[0] == "--re-read":
        if len(args) != 3:
            raise SystemExit("usage: --re-read <arm> <draw>  (offline, $0.00: re-takes the "
                             "recording site's reading of a run that DID render a verdict; the "
                             "defective reading is kept at record_014_defective)")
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
        # `A_R1 1 --dry-run` was accepted as `A_R1 1` and ran a LIVE arm). The recorder PHASE takes
        # the same two words with its own role word, so it cannot be confused with an arm: "recorder"
        # is not in ARMS and `arm_ok` would reject it as an unknown arm anyway.
        if len(args) != 2:
            raise SystemExit(
                f"REFUSING unknown argument(s) {args[2:]!r}: a live op is exactly `<arm> <draw>` "
                "(or `recorder <draw>` for the recorder phase) and this file has no other per-arm "
                "flag. `--dry` is a top-level flag with no arm. Nothing was spent.")
        try:
            draw = int(args[1])
        except ValueError:
            raise SystemExit(f"draw must be an integer, got {args[1]!r}")
        if args[0] == "recorder":
            return recorder_phase(draw)
        return run_arm(args[0], draw)
    raise SystemExit(f"unknown invocation {args!r} (see --help)")


if __name__ == "__main__":
    raise SystemExit(main())
