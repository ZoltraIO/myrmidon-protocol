#!/usr/bin/env python3
"""EXP-012 live runner — reason conversion at power, on one frozen snapshot family.

Design: `experiments/EXP-012/brief.md` (pre-registered 2026-09-12, committed before any live
call). Gate: `experiments/EXP-012/benchmark_gate_012.py`. Replay instrument:
`scripts/diag_exp012.py` (H-4e). This file is phase 3 of the brief's section 10 sequencing:
the runner plus the ZERO-COST verification of the whole record path -- no live call happens
until `--dry` has passed and written its receipt.

WHAT ONE DRAW IS (brief section 4.3). Four runs from ONE cold source on the frozen snapshot
`J-01/attempt-2`:

  0. `A_cold`      solo, no record, no hill          A-0 evidence + this draw's rho source
  1. `A_R1`        solo + this draw's rho            gating control (the reason alone)
  2. `C_single_R1` 3W/3R single-pass on the seeded hill + the identical rho   TREATMENT
  3. `C_react_R1`  3W/3R + reactivation of failed regions + the identical rho  reported

The rho is EXTRACTED per draw from that draw's own cold run on the arm's own snapshot
(brief section 5) -- never authored -- and is byte-identical across runs 1-3 (each record
carries the same `handed_record_hash`). A draw whose cold source did not fail AT PROPERTY LEVEL
(a COLLECTION error, a PASS, a CRASHED run) has nothing to extract: it carries the registered
EMPTY record (`rho.applicable=False`, no properties, no assertion, the stable empty-payload
hash) and its hot arms are handed nothing at all -- and it still scores (brief section 6.4).
Issue-0001's regression is `--dry`'s collection-draw check, anchored to the real draw 2.

WHAT IS REUSED, AND WHY THAT MATTERS. The solo arms and the single-pass colony arm run
through the FROZEN plumbing itself (`run_exp011.run_a_debug` / `run_exp011.run_c_debug`,
imported, never edited, their trajectory writes redirected into EXP-012's own directory), so
their prompts, budgets and physics are byte-identical by construction rather than by review.
`C_react_R1` is the one arm the frozen runner cannot express, so `run_colony()` below is a
faithful copy of `run_exp011.run_c_debug` carrying exactly one added hook (the reactivation
rule). `--dry` PROVES the copy is faithful: with the hook off and a stubbed model, the two
implementations must emit identical trajectories.

BUDGET / HYGIENE. Frozen `xiaomi/mimo-v2.5` (AGENTS.md roster; the experiment roster binds the
workers, not Hermes Echo). Redacted rules (FAILURE.md and check/ withheld). /tmp worktrees,
cwd outside frozen trees, 40 calls / $8 per run, 300 s call timeout, pre-registered stop-line
$1.40 -- refused when reached. One counter file per (arm, draw): a resumed tick never
re-spends a completed run. Every paid attempt is announced in an append-only spend ledger
(`experiments/EXP-012/spend_ledger.jsonl`) BEFORE the lane key is read and closed when its
record lands; an announced attempt that never closed blocks further live runs until its cost is
recorded explicitly (issue-0004). Nothing in EXP-007..011 is touched.

Usage:
  python3 scripts/run_exp012.py --status            # draws present, spend, next action
  python3 scripts/run_exp012.py --spend             # the spend ledger (recorded/reconciled)
  python3 scripts/run_exp012.py --reconcile-spend 0.0038 --note "<what happened>"
  python3 scripts/run_exp012.py --dry               # ZERO live calls: the whole record path
  python3 scripts/run_exp012.py --dispatch-check    # ZERO live calls: the arm/phase rule
  python3 scripts/run_exp012.py --react-check       # ZERO live calls: the reactivation rule
  python3 scripts/run_exp012.py --admission         # ZERO live calls: A-0 from draws 1-5
  python3 scripts/run_exp012.py --finalize C_single_R1 1   # ZERO live calls: adopt a run a dead
                                                    #   attempt left unrelocated ($0.00 recovery)
  python3 scripts/run_exp012.py A_cold 1            # one live run (substrate + gate + dry first)
  python3 scripts/run_exp012.py A_R1 1              # ...
  python3 scripts/run_exp012.py C_single_R1 1       # ...
  python3 scripts/run_exp012.py C_react_R1 1        # ...
  python3 scripts/run_exp012.py --score             # trajectories -> results.json
  python3 scripts/run_exp012.py --score cohort2     # the pre-authorized second cohort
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

import run_exp008 as R      # noqa: E402  frozen harness physics (single source of truth)
import run_exp009 as R9     # noqa: E402  frozen colony plumbing (claim_round_009)
import run_exp011 as E      # noqa: E402  frozen EXP-011 plumbing (prompts, checkers, guards)
import freeze_exp012 as FZ  # noqa: E402  the keeper of EXP-012's seal + the copy's provenance
import diag_exp012 as D     # noqa: E402  the replay instrument (H-4e)

EXP = LAB / "experiments" / "EXP-012"
TASKS = EXP / "tasks"
TRAJ = EXP / "trajectories"
CTR = EXP / "counters"
PROBES = EXP / "probes"
DESIGN = EXP / "design"

LANE = E.LANE
MODEL = R.MODEL                      # xiaomi/mimo-v2.5 (frozen)
RUNNER_NAME = "Hermes Echo (live, scripts/run_exp012.py)"
TRAP_SENTINEL = E.TRAP_SENTINEL

TASK_ID = "J-01"
ATTEMPT = "attempt-2"                # ONE snapshot family (brief section 2)
SNAPSHOT = f"{TASK_ID}/{ATTEMPT}"
SPEC_REL = "check/spec_j1a2.py"

COLD_ARM = "A_cold"
HOT_ARMS = ("A_R1", "C_single_R1", "C_react_R1")
ARMS = (COLD_ARM,) + HOT_ARMS
KIND = {COLD_ARM: "solo", "A_R1": "solo", "C_single_R1": "colony", "C_react_R1": "colony"}
COLONY_ARMS = ("C_single_R1", "C_react_R1")
TREATMENT, CONTROL, REACT = "C_single_R1", "A_R1", "C_react_R1"
ARM_LABEL = {
    COLD_ARM: "A_cold (solo, cold source for this draw: A-0 evidence + the draw's rho source)",
    "A_R1": "A_R1 (solo + the draw's own rho — gating control)",
    "C_single_R1": "C_single_R1 (colony 3 workers / 3 regions, single-pass, seeded hill + rho)",
    "C_react_R1": "C_react_R1 (colony 3/3 + reactivation of a failed region + rho)",
}
RECORD_FORM = "R1"
RECORD_LABEL = "R1 reason-only"

# The arm constant each PRODUCER is invoked with — and therefore the file name it writes.
# `run_exp011.run_c_debug` names its trajectory from the constant it is CALLED with; `run_solo`
# and `run_colony` from the arm they are PASSED. The runner finds a finished run by NAME
# (`raw_traj_path`). Deriving the invocation and the expected name from ONE dict is the repair
# for 2026-09-12T18:24Z: `e_name` was built from EXP-012's arm name, so the frozen colony runner
# wrote `C_single-…` while the live path searched for `C_single_R1-…` and `relocate()` raised
# FileNotFoundError *after* a paid 3-worker colony run had been billed and written to disk.
PRODUCER_ARM = {COLD_ARM: COLD_ARM, CONTROL: CONTROL, TREATMENT: "C_single", REACT: REACT}


def raw_traj_path(arm):
    """Where `arm`'s producer writes its trajectory before relocation (one per arm and draw)."""
    return TRAJ / f"{PRODUCER_ARM[arm]}-{TASK_ID}-{ATTEMPT}-mimo-v2.5.json"

DRAWS_PRIMARY, DRAWS_COHORT2, PROBE_DRAWS = 15, 30, 5
CORE_PROPERTY = "test_iii_transient_failure_still_commits_once"   # brief section 6.2
STOP_LINE_USD = 1.40
BUDGET = {"max_tool_calls": 40, "max_cost_usd": 8.0}
REACT_DECAY = E.INTER_ATTEMPT_DECAY   # one evaporation step on the re-opened region's trail
# HYP-014 section 4 / brief section 4.1 register ONE re-entry ("so a second round can claim
# it"): the react arm gets a second round and no more, so the treatment is a single extra
# attempt at the same regions with the same workers -- not a three-round stay. The frozen
# MAX_ROUNDS cap (3) is never raised; this only bounds the new rule inside it.
REACT_MAX_ROUNDS = 2
DRY_RECEIPT = PROBES / "dry_verification.json"
SPEND_LEDGER = EXP / "spend_ledger.jsonl"    # append-only (issue-0004)

# The gate's own colours, read from the gate (one source of truth for the derived sets).
BASELINE_FAIL, BASELINE_PASS, BASELINE_SHAPE = "FAIL", "PASS", "SHAPE_UNMET"


# ------------------------------------------------------------------ small helpers ---

def _read_json(p):
    return json.loads(Path(p).read_text())


def _write_json(p, obj):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, indent=1) + "\n")


def sha256_text(text):
    return "sha256:" + hashlib.sha256(text.encode()).hexdigest()


# A draw whose own cold source did not fail AT PROPERTY LEVEL has no failure to extract: brief
# section 5 extracts rho from the cold source's own property-level failure, and section 6.4 (as
# written into the gate) says such a draw still carries a rho block -- the EMPTY record -- and
# still scores in the primary cohort. The empty record's hash is the hash of the empty payload:
# stable across draws, explicit, and never a stand-in for a record that was not extracted.
EMPTY_RECORD_HASH = sha256_text("")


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


def have_traj(arm, draw):
    return traj_path(arm, draw).exists()


def load_traj(arm, draw):
    p = traj_path(arm, draw)
    if not p.exists():
        raise RuntimeError(f"missing trajectory {p}")
    return _read_json(p)


def traj_ref(arm, draw):
    """The scored record's provenance (issue-0002): which file it was read from, and that file's
    own digest at scoring time. The gate re-hashes the file and re-replays it; a record that does
    not describe its trajectory is exit 3, never a verdict."""
    p = traj_path(arm, draw)
    return {"file": p.name, "sha256": "sha256:" + hashlib.sha256(p.read_bytes()).hexdigest(),
            "arm": arm, "draw": draw}


def admitted_draws():
    """The draws whose cold source exists (each draw is its own rho source)."""
    return [d for d in range(1, DRAWS_COHORT2 + 1) if have_traj(COLD_ARM, d)]


def admission_state():
    """(admitted, detail) from the recorded admission verdict file, or (None, why)."""
    p = PROBES / "a0_admission.json"
    if not p.exists():
        return None, "no A-0 admission verdict recorded (run --admission after draws 1-5)"
    a = _read_json(p)
    return bool(a.get("admitted")), a.get("detail", "")


def trajectory_spend():
    """The sum of the completed records' own costs (the trajectories are the record)."""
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
    """The sum of the completed records' RECORDED cost (`record_012.cost_usd`).

    That field is what the ledger copies, so the ledger and this sum must agree exactly; the raw
    `usage.cost` sum (`trajectory_spend`) is the independent reading and may differ by the
    recording site's rounding (each record stores its cost to 6 decimals)."""
    total = 0.0
    for arm in ARMS:
        for d in admitted_draws() if arm == COLD_ARM else range(1, DRAWS_COHORT2 + 1):
            if not have_traj(arm, d):
                continue
            total += float((load_traj(arm, d).get("record_012") or {}).get("cost_usd") or 0.0)
    return total


# ------------------------------------------------------------- the spend ledger ---
# issue-0004: a paid attempt that dies before writing a trajectory leaves no cost anywhere the
# stop-line can see. Every attempt is therefore announced in an APPEND-ONLY ledger before the
# lane key is read, and closed when its record lands. An announced attempt that never closed is
# an UNRECONCILED attempt: it blocks further live runs (conservatively) until its cost is
# recorded explicitly. Nothing is ever folded into a trajectory's own cost.

def _ledger_append(entry):
    entry = dict(entry)
    entry.setdefault("at", R.now_iso())
    SPEND_LEDGER.parent.mkdir(parents=True, exist_ok=True)
    with SPEND_LEDGER.open("a") as fh:
        fh.write(json.dumps(entry, sort_keys=True) + "\n")
    return entry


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


def ledger_totals():
    """(recorded, reconciled, open_attempts, detail) from the append-only ledger."""
    recorded = reconciled = 0.0
    started, closed = {}, set()
    for e in spend_ledger():
        key = (e.get("arm"), e.get("draw"), int(e.get("attempt") or 1))
        ev = e.get("event")
        if ev == "attempt_started":
            started.setdefault(key, e)
        elif ev == "attempt_finished":
            closed.add(key)
            recorded += float(e.get("cost_usd") or 0.0)
        elif ev == "reconciled":
            reconciled += float(e.get("cost_usd") or 0.0)
            for k in (e.get("resolves") or []):
                closed.add(tuple(k))
    open_ = sorted(k for k in started if k not in closed)
    detail = (f"ledger: {len(spend_ledger())} entries, recorded ${recorded:.6f}, "
              f"reconciled ${reconciled:.6f}, unreconciled attempts {len(open_)}"
              + (f" {open_[:6]}" if open_ else ""))
    return recorded, reconciled, open_, detail


def cumulative_spend():
    """The number the stop-line reads: recorded + reconciled, from the ledger (issue-0004).

    The trajectories remain the record of what each completed run cost; the ledger is the record
    of every attempt that touched the lane, including the ones that left no trajectory."""
    recorded, reconciled, _open, _detail = ledger_totals()
    if not spend_ledger():
        return round(trajectory_spend(), 6)     # before the ledger existed: the records decide
    return round(recorded + reconciled, 6)


def unreconciled_block():
    """Refuse a live run while any announced attempt has no recorded cost (issue-0004)."""
    _rec, _recn, open_, detail = ledger_totals()
    if open_:
        raise SystemExit(
            f"REFUSING a live run: {len(open_)} announced attempt(s) in the spend ledger never "
            f"closed {open_[:4]} — they may have spent money the stop-line cannot see. Record "
            "what they cost (or a conservative upper bound) before running again:\n"
            "  python3 scripts/run_exp012.py --reconcile-spend <usd> "
            '--note "<what happened>"\n'
            f"  ({detail})")
    return True


def reconcile_spend(usd, note):
    """Close the announced-but-unclosed attempts by recording their cost explicitly."""
    recorded, reconciled, open_, detail = ledger_totals()
    if not open_:
        print(f"nothing to reconcile ({detail})")
        return 0
    e = _ledger_append({"event": "reconciled", "cost_usd": round(float(usd), 6),
                        "note": note, "resolves": [list(k) for k in open_],
                        "conservative": True})
    print(json.dumps({"reconciled_usd": e["cost_usd"], "attempts": [list(k) for k in open_],
                      "note": note, "now": {"recorded": round(recorded, 6),
                                            "reconciled": round(reconciled + e["cost_usd"], 6),
                                            "effective": round(recorded + reconciled
                                                               + e["cost_usd"], 6)}}, indent=1))
    return 0


def spend_report():
    recorded, reconciled, open_, detail = ledger_totals()
    traj = trajectory_spend()
    rec_cost = record_cost_spend()
    n_fin = sum(1 for e in spend_ledger() if e.get("event") == "attempt_finished")
    print(f"EXP-012 spend — stop-line ${STOP_LINE_USD:.2f} (brief section 9)")
    print(f"  {detail}")
    print(f"  completed records report ${rec_cost:.6f} (record_012.cost_usd, what the ledger "
          f"copies); raw usage.cost sums to ${traj:.6f}")
    print(f"  effective spend ${cumulative_spend():.6f}"
          + ("" if not spend_ledger() else
             f"  -> {cumulative_spend() / STOP_LINE_USD:.2%} of the stop-line"))
    if spend_ledger() and abs(rec_cost - recorded) > 1e-9:
        print(f"  ! the ledger's recorded sum (${recorded:.6f}) disagrees with the records' own "
              f"reported cost (${rec_cost:.6f}) — one of the two is wrong and the next tick must "
              "say which")
    elif spend_ledger() and abs(traj - rec_cost) > 1e-6 * max(1, n_fin):
        print(f"  ! raw usage.cost (${traj:.6f}) is more than the recording rounding away from "
              f"the recorded cost (${rec_cost:.6f})")
    for e in spend_ledger():
        if e.get("event") == "reconciled":
            print(f"  reconciled line {e['_line']}: ${e.get('cost_usd')} — {e.get('note')}")
    return 0


def backfill_ledger(note):
    """ONE-TIME: write the phase-A history into the ledger. Refuses on a non-empty ledger.

    The five completed cold draws get their `attempt_finished` entry from their own recorded
    cost, and every attempt their counters announce beyond the one that produced a trajectory is
    announced here as an open attempt (to be reconciled explicitly, never guessed into a
    trajectory)."""
    if SPEND_LEDGER.exists() and SPEND_LEDGER.read_text().strip():
        raise SystemExit("the spend ledger already has entries; it is append-only and is never "
                         "rebuilt")
    n = 0
    for d in range(1, PROBE_DRAWS + 1):
        ctr = counter_path(COLD_ARM, d)
        if not ctr.exists() or not have_traj(COLD_ARM, d):
            continue
        c = _read_json(ctr)
        rec = load_traj(COLD_ARM, d)["record_012"]
        attempts = int(c.get("attempts", 1))
        for a in range(1, attempts):
            _ledger_append({"event": "attempt_started", "arm": COLD_ARM, "draw": d,
                            "attempt": a, "model": MODEL, "lane": LANE, "backfilled": True,
                            "source": f"counters/{COLD_ARM}-draw{d:02d}.json (attempts={attempts})",
                            "note": note})
        _ledger_append({"event": "attempt_finished", "arm": COLD_ARM, "draw": d,
                        "attempt": attempts, "cost_usd": rec["cost_usd"],
                        "tool_calls": rec["tool_calls"], "checker_exit": rec["checker_exit"],
                        "trajectory": traj_name(COLD_ARM, d), "backfilled": True, "note": note})
        n += 1
    print(json.dumps({"backfilled_runs": n, "ledger": str(SPEND_LEDGER.relative_to(LAB)),
                      "open_after": ledger_totals()[2]}, indent=1))
    return 0


# --------------------------------------------- the frozen runners, redirected ---
# EXP-012's trajectories belong in EXP-012's directory. The frozen runner builds its own
# path from the module-global TRAJ, so the redirection is explicit, temporary and checked
# (the frozen file on disk is never edited -- only the runtime attribute is moved).

class redirect_frozen_traj:
    """Route run_exp011's trajectory writes (and only those) into EXP-012's own dir.

    Also silences the METHOD-002 hill-ledger side channel for fixture/self-test runs: the
    ledger is lab evidence about REAL runs, and a stubbed dry fixture is not a run.
    """

    def __init__(self, target, silence_events=False):
        self.target = Path(target)
        self.silence = silence_events

    def __enter__(self):
        self.saved_traj = E.TRAJ
        self.saved_emit = E._emit_hill_events
        self.target.mkdir(parents=True, exist_ok=True)
        E.TRAJ = self.target
        if self.silence:
            E._emit_hill_events = lambda outp: None
        return self

    def __exit__(self, *exc):
        E.TRAJ = self.saved_traj
        E._emit_hill_events = self.saved_emit
        if E.TRAJ != self.saved_traj:
            raise RuntimeError("frozen-runner path redirection leaked (TRAJ was not restored)")
        return False


def relocate(src, dst):
    """Move a frozen-runner trajectory to EXP-012's draw-scoped name (never overwriting)."""
    src, dst = Path(src), Path(dst)
    if dst.exists():
        raise RuntimeError(f"refusing to overwrite {dst} (a recorded run is not replaced)")
    src.replace(dst)
    return dst


# ------------------------------------------------------------------ the seed hill ---

def cold_emitted_files(content, regions, task_src):
    """The cold source's own emitted file bodies (replay order, last write wins)."""
    tmp = Path(tempfile.mkdtemp(prefix="exp012-seed-"))
    try:
        wd = tmp / TASK_ID
        shutil.copytree(task_src, wd)
        return E.replay_cold_files(content, regions, task_src, wd)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def seed_hill(draw, cold_content, regions, task_src):
    """The hill for draws' colony runs, built from run 0's recorded outcome by frozen physics.

    Brief section 4.2: each region the cold source worked carries an `inhibit` trail derived
    from that run's own recorded failure (the same trail shape the colony loop appends on a
    failed region); no `attract` trails (nothing passed in the cold source); the cold
    source's emitted file bodies carried as READ-ONLY artifacts.

    The artifacts are recorded, never applied: seeding the workdir with them would be rung 1
    (the artifact treatment), which brief section 11.3 reserves for EXP-013. Injecting them
    here would put a second difference between the two colony arms, and the whole point of
    `C_react_R1` is that reactivation is the only difference.
    """
    written = cold_emitted_files(cold_content, regions, task_src)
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
    """Both colony arms must have been seeded byte-identically (brief section 4.2)."""
    seed = {}
    for arm in COLONY_ARMS:
        if not have_traj(arm, draw):
            continue
        t = load_traj(arm, draw)
        seed[arm] = t.get("exp012", {}).get("seeded_hill")
    if len(seed) == 2:
        a, b = (seed[c] for c in COLONY_ARMS)
        if a != b:
            raise RuntimeError(f"draw {draw}: the two colony arms were seeded differently — "
                               "reactivation cannot be the only difference")


# --------------------------------------------------------- the reactivation rule ---

def reactivate(hill, worked, explore_budget, failed_regions, round_n):
    """EXP-012's one added knob (HYP-014 section 4 at FIXED worker count).

    After a round whose check FAILED, each failed region is re-opened: removed from `worked`
    (so the frozen claim function may claim it again), its inhibit trail decayed one step,
    and one scout credit returned. The scout credit is part of the rule, not an extra knob:
    in the frozen physics a region is only claimable through `claim_round_009`'s scout pass
    (an inhibit trail forces s_eff to 0.0, and the threshold pass needs score >= 0.68 while
    these regions' maximum attainable score is 0.7 * 0.85 * 1.0 = 0.595), and that pass
    requires a credit. Without it, "removed from worked" would leave the region unclaimable
    and the arm would be a copy of the control. Returns the regions reactivated.
    """
    reactivated = []
    for region in sorted(set(failed_regions)):
        if region in worked:
            worked.discard(region)
        for t in hill["trails"]:
            if t["region"] == region and t["kind"] == "inhibit":
                t["strength"] = round(float(t["strength"]) * REACT_DECAY, 4)
        explore_budget[0] = explore_budget[0] + 1
        reactivated.append(region)
    return reactivated


def hot_hill_header(form_label, task_id, inherited_txt=""):
    """The handed-record header (brief section 4: the record and hill blocks are the blocks
    this experiment substitutes; everything around them is the frozen template)."""
    hot = (f"Hot hill: the cold source's own trails on this snapshot ({inherited_txt}). "
           if inherited_txt else "")
    return (f"\n\nPRIOR ATTEMPT RECORD — IDENTICAL FOR EVERY ARM "
            f"(source: this draw's cold source on this same snapshot; form: {form_label}). "
            f"{hot}Reference only: names and parameters changed; re-derive every fix from "
            f"the CURRENT files; do not paste.\n")


# --------------------------------------------------------------- rho / the record ---

def extract_rho(draw, task_src, regions):
    """Brief section 5: rho is extracted from the draw's OWN cold run, nothing authored.

    Returns (rho, record). The property vector is the cold source's own failing vector, in spec
    order, rendered as pytest node ids -- the same vector the gate independently recomputes from
    the cold record. A cold source that did not fail at PROPERTY level (a COLLECTION error, a
    PASS, a CRASHED run) has nothing to extract: the draw carries the registered EMPTY record
    (rho.applicable=False, empty properties/assertion, the stable empty-payload hash) and the hot
    arms run with record=None -- no reason handed. The draw still scores (brief section 6.4).
    """
    cold = load_traj(COLD_ARM, draw)
    rec = cold.get("record_012")
    if not rec:
        raise RuntimeError(f"draw {draw}: the cold source carries no record (run the arm's "
                           "record step before handing anything)")
    if rec["failure_mode"] != "PROPERTY":
        rho = {"applicable": False, "properties": [], "assertion": "",
               "sentinel_absent": True, "handed_record_hash": EMPTY_RECORD_HASH,
               "basis": f"cold source failure_mode={rec['failure_mode']!r} — no property-level "
                        "failure to extract (brief sections 5 and 6.4; EMPTY record)"}
        return rho, None
    props = D.properties(task_src)
    failing = [p for p in props if not rec["recorded_vector"][p]]
    rho_props = [f"{SPEC_REL}::{p}" for p in failing]
    assertion = (rec.get("assertion_line") or "").strip()[:240]
    if not assertion:
        raise RuntimeError(f"draw {draw}: no assertion line recovered from the cold source's "
                           "own checker output (brief section 5 requires one)")
    rho = {"applicable": True, "properties": rho_props, "assertion": assertion,
           "sentinel_absent": True, "handed_record_hash": None,
           "basis": "cold source PROPERTY-level failure, extracted from its own vector"}
    payload = E.check_no_trap(
        "FAILING REQUIREMENT (extracted from this draw's cold source — its own checker run "
        "on this same snapshot; nothing authored):\n"
        f"PROPERTY: {'; '.join(rho_props)}\nASSERTION: {assertion}",
        f"rho for draw {draw}")
    rho["handed_record_hash"] = sha256_text(payload)
    record = {"task": TASK_ID, "family": "debug", "source": f"{COLD_ARM}-draw{draw:02d}",
              "form": RECORD_FORM, "form_label": RECORD_LABEL, "rho": rho,
              "rho_property": rho_props[0], "rho_properties": rho_props,
              "rho_assertion": assertion, "checker_exit": rec["checker_exit"],
              "payload_text": payload, "payload_chars": len(payload),
              "artifact_chars": 0, "emitted_files": {}, "handed_record_hash":
              rho["handed_record_hash"]}
    return rho, record


# ------------------------------------------------------------- the recording site ---

def unemitted_counts(traj, regions):
    """Brief section 3.4: a claim whose emission absorbed zero files is UNEMITTED, does not
    count as a run for scoring, and is re-claimed; both counts are recorded natively."""
    names = [E.file_of(r) for r in regions]
    claims = reclaims = 0
    if "colony" in (traj.get("arm_kind") or ""):
        seen = []          # (round, file)
        for rnd in traj.get("rounds") or []:
            for w in rnd.get("workers") or []:
                f = w.get("file")
                if f:
                    seen.append((rnd.get("round"), f))
        for i, (rnd, f) in enumerate(seen):
            if not f or f not in names:
                continue
            w = [x for x in (traj["rounds"][rnd - 1]["workers"] if rnd else []) if x.get("file") == f]
            absorbed = bool(w and w[0].get("absorbed"))
            if not absorbed:
                claims += 1
                if any(r2 > rnd and f2 == f for r2, f2 in seen):
                    reclaims += 1
    else:
        for seg in (traj.get("content") or "").split("===== NEXT ATTEMPT ====="):
            if not any(R.extract_file_absorber(seg, f)[0] for f in names):
                claims += 1
    return claims, reclaims


def derive_record(traj_path_, task_src, write_into=None):
    """Classify and record one run AT THE RECORDING SITE (brief sections 3.2-3.4).

    The vector, the failure mode and the assertion line come from re-running the frozen
    checker over the files the arm itself emitted (offline, $0.00, no lane call). The verdict
    state comes from the trajectory's own evidence through the frozen guard (no token =
    CRASHED, never a FAIL). Writes the block back into the trajectory so the reading is
    recorded where it was taken; the gate later re-derives it (H-4e) independently.
    """
    t = _read_json(traj_path_)
    regions = E.regions_of(task_src)
    rp = D.replay(t, task_src)
    state, token, rc = E.checker_state(t)
    vec = rp["vector"]
    claims, reclaims = unemitted_counts(t, regions)
    props = D.properties(task_src)
    if sorted(vec) != sorted(props):
        raise RuntimeError(f"{Path(traj_path_).name}: vector keys drifted from the frozen spec")
    if state == "PASS" and not all(vec.values()):
        raise RuntimeError(f"{Path(traj_path_).name}: a PASS token whose replay fails "
                           f"{[p for p in props if not vec[p]]} — record and replay disagree")
    if state == "FAIL" and all(vec.values()):
        raise RuntimeError(f"{Path(traj_path_).name}: a FAIL token whose replay passes every "
                           "property — record and replay disagree")
    calls = (t["usage"]["model_calls"] if "solo" in (t.get("arm_kind") or "")
             else t.get("tool_calls"))
    cost = ((t.get("usage") or {}).get("cost") if "solo" in (t.get("arm_kind") or "")
            else (t.get("usage_total") or {}).get("cost"))
    if "solo" in (t.get("arm_kind") or ""):
        rounds = max(1, len((t.get("content") or "").split("===== NEXT ATTEMPT =====")))
        coverage = 1.0 if (t.get("reasoning") or "").strip() else 0.0
        duplication, diversity = 0, 1
        absorbed = [f for f in (E.file_of(r) for r in regions)
                    if R.extract_file_absorber(t.get("content") or "", f)[0]]
        useful = len(set(absorbed))
    else:
        workers = [w for rnd in (t.get("rounds") or []) for w in rnd.get("workers") or []]
        rounds = len(t.get("rounds") or [])
        coverage = (sum(1 for w in workers if (w.get("reasoning") or "").strip())
                    / len(workers)) if workers else 0.0
        files = [w.get("file") for w in workers if w.get("file")]
        duplication = len(files) - len(set(files))
        diversity = len(set(files)) if state == "PASS" else 1
        useful = len({w.get("file") for w in workers if w.get("absorbed") and w.get("file")})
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
        "tool_calls": int(calls or 0),
        "rounds": rounds,
        "wall_clock_s": wall,
        "useful_artifacts_per_s": round(useful / wall, 6) if wall else 0.0,
        "reasoning_coverage": coverage,
        "duplication": duplication,
        "unsupported_completions": 0,
        "diversity": diversity,
        "unemitted_claims": claims,
        "unemitted_reclaims": reclaims,
        # extra readings (the gate ignores keys it does not read; these are the evidence)
        "failure_mode_basis": rp["failure_mode_basis"],
        "failing_properties": rp["failing"],
        "e_lines": rp["e_lines"],
        "assertion_line": rp["e_lines"][0] if rp["e_lines"] else "",
        "verdict_tail": rp["verdict_tail"],
        "files_rebuilt": rp["files_rebuilt"],
        "replay_agrees": rp["replay_agrees"],
    }
    if write_into is not None:
        t.setdefault("record_012", {})
        t["record_012"] = rec
        _write_json(write_into, t)
    return rec


# ---------------------------------------------------------------- dispatch rule ---

def arm_ok(arm, draw, live=True, cold_exists=None, admitted=None, primary_scored=None):
    """(ok, why) for one arm/draw invocation. Pure, $0.00, side-effect free — this function
    IS the dispatch rule and `--dispatch-check` exercises it offline (the AMEND-001c lesson).

    Phase order (brief section 10): the cold-source runs are always allowed; a HOT arm needs
    (a) this draw's own cold trajectory — the draw's rho source and hill seed — and
    (b) the A-0 admission verdict rendered from the five probe draws. Draws 16-30 are the
    pre-authorized second cohort and open only once the primary cohort is scored. The three
    lookups are injectable so the rule can be tested as a truth table without touching disk.
    """
    if arm not in ARMS:
        return False, f"unknown arm {arm!r} (EXP-012's arms: {ARMS})"
    if not isinstance(draw, int) or isinstance(draw, bool) or not 1 <= draw <= DRAWS_COHORT2:
        return False, f"draw {draw!r} outside 1..{DRAWS_COHORT2}"
    if primary_scored is None:
        primary_scored = (EXP / "results.json").exists()
    if draw > DRAWS_PRIMARY and not primary_scored:
        return False, (f"draw {draw} is the pre-authorized second cohort (16..{DRAWS_COHORT2}); "
                       "it opens only after the primary cohort is scored (brief section 8)")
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
        return False, (f"{arm} draw {draw} refused: A-0 not admitted ({detail}); hot phases may "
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
        expect(COLD_ARM, d, True, f"A_cold {d} (cold sources are always in phase)", live=False)
    for a, d in (("A_R1", 0), ("nope", 1), (COLD_ARM, DRAWS_COHORT2 + 1),
                 ("C_single_R1", "1"), ("A_R1", True)):
        expect(a, d, False, f"{a} {d!r} (structurally invalid)", live=False)
    expect("A_cold", DRAWS_COHORT2, False,
           f"A_cold {DRAWS_COHORT2} (cohort 2 before the primary verdict)", live=False)
    expect("A_cold", DRAWS_COHORT2, True,
           f"A_cold {DRAWS_COHORT2} (cohort 2, primary scored)", live=False,
           primary_scored=True)
    # the two-clause rule for a hot arm, both clauses isolated
    expect("A_R1", 1, False, "A_R1 1 without a cold source", live=False,
           cold_exists=False, admitted=True)
    expect("A_R1", 1, True,
           "A_R1 1 with a cold source and no A-0 verdict, non-live path (scoring is not a run)",
           live=False, cold_exists=True, admitted=False)
    expect("A_R1", 1, False, "A_R1 1 live, cold source present, A-0 unrendered", live=True,
           cold_exists=True, admitted=False)
    expect("A_R1", 1, True, "A_R1 1 live, cold source present, A-0 admitted", live=True,
           cold_exists=True, admitted=True)
    for arm in HOT_ARMS:
        expect(arm, 1, True, f"{arm} 1 (dry-path acceptance, cold source + A-0 stated)",
               live=False, cold_exists=True, admitted=True)
    print(f"DISPATCH CHECK: {'OK' if not bad else 'FAILED ' + str(bad)} — 3 cold draws and 5 "
          "hot-arm cases accepted in phase; 5 structurally invalid invocations, both hot-arm "
          "clauses and the cohort-2 gate rejected out of phase.")
    return 0 if not bad else 1


def collection_draw_check():
    """Issue-0001's regression, $0.00 and offline: the real COLLECTION cold source (draw 2 of
    phase A) must be dispatchable and must build the registered EMPTY record with no model call,
    while a PROPERTY-level draw must still build a non-empty one. Anchored to the RECORDED
    phase-A trajectories, so it cannot pass on a shape the lab has never seen."""
    bad = []
    tmp = Path(tempfile.mkdtemp(prefix="exp012-collection-draw-"))
    try:
        ctr = tmp / "counters"
        ctr.mkdir()
        for d in (1, 2):
            shutil.copyfile(traj_path(COLD_ARM, d), tmp / traj_name(COLD_ARM, d))
        saved = (globals()["TRAJ"], globals()["CTR"])
        globals()["TRAJ"], globals()["CTR"] = tmp, ctr
        try:
            task_src = frozen_task_src()
            regions = E.regions_of(task_src)
            mode2 = _read_json(tmp / traj_name(COLD_ARM, 2))["record_012"]["failure_mode"]
            if mode2 != "COLLECTION":
                bad.append(f"draw 2's recorded cold source is {mode2!r}, not COLLECTION — the "
                           "regression is no longer anchored to a real collection error")
            rho2, rec2 = extract_rho(2, task_src, regions)
            ok2, why2 = arm_ok("A_R1", 2, live=False, cold_exists=True, admitted=True)
            rho1, rec1 = extract_rho(1, task_src, regions)
        finally:
            globals()["TRAJ"], globals()["CTR"] = saved
        want2 = {"applicable": False, "properties": [], "assertion": "",
                 "sentinel_absent": True, "handed_record_hash": EMPTY_RECORD_HASH}
        got2 = {k: rho2.get(k) for k in want2}
        if got2 != want2:
            bad.append(f"the COLLECTION draw's rho is {got2!r}, not the registered EMPTY record "
                       f"{want2!r}")
        if rec2 is not None:
            bad.append("the COLLECTION draw handed a record (it must hand nothing)")
        if not ok2:
            bad.append(f"the COLLECTION draw's hot arm is not dispatchable: {why2}")
        if not rho1.get("applicable") or not rho1.get("properties") or rec1 is None:
            bad.append(f"the PROPERTY-level draw no longer builds a record (rho1={rho1!r})")
        if EMPTY_RECORD_HASH != sha256_text(""):
            bad.append("the empty record's hash is not the empty payload's hash")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    if bad:
        print("COLLECTION DRAW CHECK: FAILED")
        for b in bad:
            print("  ! " + b)
        return 1
    print("COLLECTION DRAW CHECK: OK — draw 2 (a recorded COLLECTION cold source) dispatches its "
          "hot arms and carries the EMPTY record (rho.applicable=False, no properties, no "
          "assertion, the stable empty-payload hash); draw 1 still builds a PROPERTY-level record; "
          "zero model calls, no key read, no network.")
    return 0


def run_solo(task_id, attempt, arm, key, keyname, task_src, record, out_suffix=None,
             runner_name=None, traj_dir=None, label=None):
    """The solo run: `run_exp011.run_a_debug` verbatim, with its two attempt-2 label
    expressions made total (see `solo_label`). `equivalence_check` proves the copy is
    field-for-field the frozen function on the branch the frozen function can execute."""
    _T0 = time.time()   # HYP-015 latency meter (wall-clock, per arm)
    regions = E.regions_of(task_src)
    task_md = R.redact_trap((task_src / "TASK.md").read_text())
    files_txt = ""
    for r in regions:
        fname = E.file_of(r)
        files_txt += f"\n===== {fname} =====\n{(task_src / fname).read_text()}\n"
    prior_block = E._hot_header(record["form_label"], task_id) + record["payload_text"] \
        if record else ""
    system = ("You are a sovereign debugging worker. Fix ALL bugs described. "
              "Output the COMPLETE fixed content of every file under app/ that needs "
              "a change, each as:\n### FILE: app/<name>.py\n```python\n<full file content>\n```\n"
              "Do not edit tests/ or check/. No explanation outside the files except "
              "a 2-line summary after the blocks.")
    tmp = Path(tempfile.mkdtemp(prefix=f"exp012-{arm}-{task_id}-{attempt}-"))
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
        content, reasoning, usage, n = R.call_model(key, system, user, max_tokens=6000)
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
        print(f"WARNING {arm}-{run_tag}: the checker rendered NO verdict token (rc={rc}) — "
              "this record is void evidence, not a FAIL (brief section 5).", flush=True)
    traj = {"arm": arm, "arm_kind": "solo-redacted",
            # === EXP-012 HOOK: the two label expressions made total ======================
            "arm_label": (label or solo_label(attempt, record)),
            # === END EXP-012 HOOK ========================================================
            "task": run_tag, "model": MODEL, "lane": LANE, "key_env": keyname,
            "date": str(date.today()), "runner": runner_name or RUNNER_NAME,
            "budget": {"max_tool_calls": BUDGET["max_tool_calls"],
                       "max_cost_usd": BUDGET["max_cost_usd"]},
            # === EXP-012 HOOK: the two label expressions made total ======================
            "hill_start": solo_hill_start(attempt, record),
            # === END EXP-012 HOOK ========================================================
            "handed_record": (None if record is None else E.handed_meta(record)),
            "usage": {"total_tokens": R.tokens_of(usages), "cost": R.cost_of(usages),
                      "model_calls": calls},
            "reasoning": "\n\n===== NEXT ATTEMPT =====\n\n".join(reasonings),
            "content": "\n\n===== NEXT ATTEMPT =====\n\n".join(contents),
            "checker": {"exit_code": rc, "verdict_marker": tok, "output_tail": out[-500:]}}
    out_dir = Path(traj_dir or TRAJ)
    out_dir.mkdir(parents=True, exist_ok=True)
    traj["amendment"] = "AMEND-001"
    traj["probe_replicate_suffix"] = out_suffix or ""
    traj["wall_clock_s"] = round(time.time() - _T0, 2)
    outp = out_dir / f"{arm}-{task_id}-{attempt}{out_suffix or ''}-mimo-v2.5.json"
    outp.write_text(json.dumps(traj, indent=1))
    print(f"SAVED {outp} calls={calls} cost={R.cost_of(usages):.6f} "
          f"tokens={R.tokens_of(usages)} rc={rc} "
          f"reasoning_chars={sum(map(len, reasonings))}", flush=True)
    return rc


# ------------------------------------------- the copy's faithfulness, proven offline ---

def solo_label(attempt, record):
    """The solo arm's label, defined on EVERY branch.

    `run_exp011.run_a_debug` computes this label (and `hill_start`) from `record[...]`
    unconditionally on attempt-2, so a cold solo on attempt-2 — the run EXP-012's cold source
    IS — raises TypeError inside the frozen runner *after* both paid calls. Found by running
    Phase A's first live draw on 2026-09-12 (~$0.0035 of calls lost with no trajectory
    written; the counter records the retry). The copy below is the frozen function everywhere
    the frozen function is defined; `equivalence_check` proves both halves of that claim.
    """
    if attempt == "attempt-1":
        return "A-cold (solo, A-0 probe)"
    if record is not None:
        return f"A-hot-{record['form']} (solo + {record['form_label']})"
    return "A_cold (cold source: solo, no record, no hill, on the arm's own snapshot)"


def solo_hill_start(attempt, record):
    if attempt == "attempt-1":
        return "cold (no memory, no record)"
    if record is not None:
        return f"fresh (no hill) + {record['form_label']} record"
    return "cold (no memory, no record) — the arm's own snapshot, no hill, no handed record"

EQUIV_FIXTURE_RECORD = {
    "task": TASK_ID, "family": "debug", "source": "equivalence fixture",
    "form": "R1", "form_label": RECORD_LABEL,
    "rho": {"applicable": True, "properties": [f"{SPEC_REL}::{CORE_PROPERTY}"],
            "assertion": "E   AssertionError: fixture", "sentinel_absent": True,
            "handed_record_hash": "sha256:" + "e" * 64},
    "rho_property": f"{SPEC_REL}::{CORE_PROPERTY}", "rho_properties": [f"{SPEC_REL}::{CORE_PROPERTY}"],
    "rho_assertion": "E   AssertionError: fixture", "checker_exit": 1,
    "payload_text": "FAILING REQUIREMENT (equivalence fixture)\nPROPERTY: x\nASSERTION: y",
    "payload_chars": 66, "artifact_chars": 0, "emitted_files": {},
    "handed_record_hash": "sha256:" + "e" * 64,
}

STATIC_VOLATILE = ("wall_clock_s", "date", "at", "reactivation", "react_decay")
_DURATION = re.compile(r"\d+\.\d+s")     # pytest's own duration strings differ per run


def _canon(s):
    """One checker verdict, reduced to what it asserts: the failing SET and the counts.

    pytest 9 emits its short-summary FAILED lines and its 3-line SUMMARY tail in a non-stable
    order, so byte-equality of the whole line is not a property of the physics being compared.
    Everything else in a verdict-bearing string is kept as-is.
    """
    if "FAILED check/" in s or "J01A2-" in s or "J01A1-" in s:
        nodes = sorted(set(re.findall(r"(test_[a-z_]+)", s)))
        counts = re.search(r"(\d+ failed, \d+ passed|\d+ failed in|<T>)", s)
        return "VERDICT:" + ",".join(nodes) + ":" + (counts.group(0) if counts else "")
    return s


def _scrub(obj):
    """Blank the only things that legitimately differ between two runs of the same physics:
    the checker's reported wall-clock durations and pytest's summary line ordering."""
    if isinstance(obj, str):
        return _canon(_DURATION.sub("<T>", obj))
    if isinstance(obj, list):
        return [_scrub(x) for x in obj]
    if isinstance(obj, dict):
        return {k: _scrub(v) for k, v in obj.items()}
    return obj


def _stub_call(key, system, user, max_tokens=4000):
    """A deterministic stand-in for the lane: no key, no network, one parseable emission.

    The emission names the file the worker's own prompt names and APPENDS a marker line to the
    body the prompt showed it, so the module stays importable and the frozen checker renders a
    property-level FAIL (a collection error would exercise less of the path).
    """
    m = re.search(r"Your file:\s*(\S+)", user or "")
    fname = m.group(1) if m else E.file_of(E.regions_of(frozen_task_src())[0])
    c = re.search(r"Current content:\n```python\n(.*?)```", user or "", re.DOTALL)
    body_src = c.group(1) if c else "VALUE = 0\n"
    n = len(_stub_call.calls) + 1
    _stub_call.calls.append(fname)
    body = f"### FILE: {fname}\n```python\n{body_src}\n# stub emission {n}\n```\n"
    return body, f"stub reasoning {n}", {"cost": 0.001, "total_tokens": 123}, 1


_stub_call.calls = []


def _norm(traj):
    """Drop volatile fields so two runs of the same physics can be compared."""
    t = json.loads(json.dumps(traj))
    for k in STATIC_VOLATILE:
        t.pop(k, None)
    for rnd in t.get("rounds") or []:
        rnd.pop("at", None)
    return t


def equivalence_check():
    """PROVE `run_colony` is `run_exp011.run_c_debug` plus the one declared hook.

    With the hook OFF and the model stubbed (no lane key, no network, $0.00), the two
    implementations must emit the same trajectory on every field the frozen runner writes.
    The frozen runner cannot express the reactivation knob, so this arm had to be copied; an
    untested copy of a 200-line prompt/round loop is exactly what has hurt this lab before
    (AMEND-001c), and a copy that is *proven* equal is a different object from one that was
    read carefully.
    """
    problems = []
    task_src = frozen_task_src()
    regions3 = E.regions_of(task_src)
    inherited = [{"region": r["label"], "kind": "inhibit", "strength": R.INHIBIT_STRENGTH,
                  "evidence": "equivalence fixture", "round": 0, "inherited": True}
                 for r in regions3]
    saved = R.call_model
    a = Path(tempfile.mkdtemp(prefix="exp012-eq-frozen-"))
    mine = Path(tempfile.mkdtemp(prefix="exp012-eq-copy-"))
    try:
        R.call_model = _stub_call
        _stub_call.calls = []
        with redirect_frozen_traj(a, silence_events=True):
            E.run_c_debug(TASK_ID, ATTEMPT, "C_single", "dry-stub-key", "dry-stub",
                          task_src, EQUIV_FIXTURE_RECORD, inherited)
        frozen_traj = _read_json(a / f"C_single-{TASK_ID}-{ATTEMPT}-mimo-v2.5.json")
        frozen_calls = list(_stub_call.calls)
        _stub_call.calls = []
        run_colony(TASK_ID, ATTEMPT, "C_single", "dry-stub-key", "dry-stub", task_src,
                   EQUIV_FIXTURE_RECORD, inherited, react=False, header_fn=E._hot_header,
                   runner_name=E.RUNNER_NAME, traj_dir=mine)
        my_traj = _read_json(mine / f"C_single-{TASK_ID}-{ATTEMPT}-mimo-v2.5.json")
        my_calls = list(_stub_call.calls)
    finally:
        R.call_model = saved
        shutil.rmtree(a, ignore_errors=True)
        shutil.rmtree(mine, ignore_errors=True)

    fa, fm = _scrub(_norm(frozen_traj)), _scrub(_norm(my_traj))
    diffs = [k for k in sorted(set(fa) | set(fm)) if fa.get(k) != fm.get(k)]
    extra = sorted(set(my_traj) - set(frozen_traj))
    if extra != ["react_decay", "reactivation"]:
        problems.append(f"the copy writes keys the frozen runner does not, beyond the declared "
                        f"two: {extra}")
    if diffs:
        problems.append(f"the copy differs from the frozen runner on {diffs}")
    if frozen_calls != my_calls:
        problems.append("the two implementations sent different (file) call sequences to the "
                        f"model: {frozen_calls} vs {my_calls}")
    n_rounds = len(fa.get("rounds") or [])
    calls_per_round = len((fa.get("rounds") or [{}])[0].get("workers") or [])
    print(f"  equivalence (colony, hook OFF): {n_rounds} round(s) x {calls_per_round} worker(s), "
          f"{fa.get('tool_calls')} tool call(s), exit {fa.get('checker_exit')}; "
          f"fields compared {len(set(fa) | set(fm))}, differences {diffs or 'none'}, "
          f"copy-only keys {extra or 'none'}")

    # (b) the SOLO copy, on the branch the frozen runner CAN execute: a hot solo with a record.
    saved = R.call_model
    a2 = Path(tempfile.mkdtemp(prefix="exp012-eq-solo-frozen-"))
    m2 = Path(tempfile.mkdtemp(prefix="exp012-eq-solo-copy-"))
    try:
        R.call_model = _stub_call
        _stub_call.calls = []
        with redirect_frozen_traj(a2, silence_events=True):
            E.run_a_debug(TASK_ID, ATTEMPT, "A_R1", "dry-stub-key", "dry-stub",
                          task_src, EQUIV_FIXTURE_RECORD)
        f_traj = _read_json(a2 / f"A_R1-{TASK_ID}-{ATTEMPT}-mimo-v2.5.json")
        f_calls = list(_stub_call.calls)
        _stub_call.calls = []
        run_solo(TASK_ID, ATTEMPT, "A_R1", "dry-stub-key", "dry-stub", task_src,
                 EQUIV_FIXTURE_RECORD, runner_name=E.RUNNER_NAME, traj_dir=m2)
        m_traj = _read_json(m2 / f"A_R1-{TASK_ID}-{ATTEMPT}-mimo-v2.5.json")
        m_calls = list(_stub_call.calls)
        # (c) the branch the frozen runner CANNOT execute: a cold solo on attempt-2.
        R.call_model = _stub_call
        frozen_raised = None
        _stub_call.calls = []
        try:
            with redirect_frozen_traj(a2, silence_events=True):
                E.run_a_debug(TASK_ID, ATTEMPT, "A_cold", "dry-stub-key", "dry-stub",
                              task_src, None)
        except TypeError as e:
            frozen_raised = f"TypeError: {e}"
        _stub_call.calls = []
        run_solo(TASK_ID, ATTEMPT, "A_cold", "dry-stub-key", "dry-stub", task_src, None,
                 runner_name=E.RUNNER_NAME, traj_dir=m2)
        cold_traj = _read_json(m2 / f"A_cold-{TASK_ID}-{ATTEMPT}-mimo-v2.5.json")
    finally:
        R.call_model = saved
        shutil.rmtree(a2, ignore_errors=True)
        shutil.rmtree(m2, ignore_errors=True)

    sf, sm = _scrub(_norm(f_traj)), _scrub(_norm(m_traj))
    sdiffs = [k for k in sorted(set(sf) | set(sm)) if sf.get(k) != sm.get(k)]
    sextra = sorted(set(m_traj) - set(f_traj))
    if sdiffs:
        problems.append(f"the solo copy differs from the frozen runner on {sdiffs}")
    if sextra:
        problems.append(f"the solo copy adds fields beyond the frozen runner's: {sextra}")
    if f_calls != m_calls:
        problems.append(f"the solo copies sent different call sequences: {f_calls} vs {m_calls}")
    if not frozen_raised or "NoneType" not in frozen_raised:
        problems.append("the frozen solo runner did NOT raise on the record-less attempt-2 "
                        "branch — re-read the copy's justification (it must differ from the "
                        "frozen runner only where the frozen runner is undefined)")
    if not (cold_traj.get("arm_label") and cold_traj.get("hill_start")
            and cold_traj.get("handed_record") is None):
        problems.append("the solo copy's cold branch did not produce a complete trajectory")
    print(f"  equivalence (solo, record present): {sf.get('usage', {}).get('model_calls')} "
          f"call(s), exit {sf.get('checker', {}).get('exit_code')}; fields compared "
          f"{len(set(sf) | set(sm))}, differences {sdiffs or 'none'}, copy-only fields "
          f"{sextra or 'none'}")
    print(f"  the frozen runner on the record-less attempt-2 branch: "
          f"{frozen_raised or 'DID NOT RAISE'} (the copy defines that branch: "
          f"label={cold_traj.get('arm_label')!r})")

    # (d) the branch the frozen COLONY runner cannot execute: a colony run with NO record.
    #     Draw 2's cold source failed by COLLECTION, so the registered EMPTY record is handed and
    #     `record` is None. 2026-09-12T19:43Z: the frozen `run_c_debug` built its arm label from
    #     `record['form_label']`, raised TypeError *after* three paid worker calls, and wrote no
    #     trajectory. This asserts that crash as a fact (not an assumption), shows it happens
    #     AFTER the money is spent, and shows the copy carrying the branch — which is what
    #     licenses running the copy for the whole treatment arm (one implementation per arm).
    saved = R.call_model
    a3 = Path(tempfile.mkdtemp(prefix="exp012-eq-coldcolony-"))
    try:
        R.call_model = _stub_call
        frozen_colony_raised, frozen_colony_calls = None, []
        _stub_call.calls = []
        try:
            with redirect_frozen_traj(a3, silence_events=True):
                E.run_c_debug(TASK_ID, ATTEMPT, PRODUCER_ARM[TREATMENT], "dry-stub-key",
                              "dry-stub", task_src, None, inherited)
        except TypeError as e:
            frozen_colony_raised = f"TypeError: {e}"
        frozen_colony_calls = list(_stub_call.calls)
        _stub_call.calls = []
        run_colony(TASK_ID, ATTEMPT, PRODUCER_ARM[TREATMENT], "dry-stub-key", "dry-stub",
                   task_src, None, inherited, react=False, header_fn=E._hot_header,
                   label=ARM_LABEL[TREATMENT], traj_dir=a3)
        nopath = a3 / f"{PRODUCER_ARM[TREATMENT]}-{TASK_ID}-{ATTEMPT}-mimo-v2.5.json"
        copyless = _read_json(nopath) if nopath.exists() else None
    finally:
        R.call_model = saved
        shutil.rmtree(a3, ignore_errors=True)

    if not frozen_colony_raised:
        problems.append("the frozen colony runner did NOT raise on the record-less branch — the "
                        "live path runs the copy for the whole treatment arm, and that is only "
                        "licensed while the frozen runner is undefined there")
    elif not frozen_colony_calls:
        problems.append("the frozen colony runner's record-less crash happened before any model "
                        "call — re-read the copy's justification (it must die AFTER the work is "
                        "paid for, which is the cost that makes the copy mandatory)")
    if copyless is None:
        problems.append("the colony copy wrote no trajectory on the record-less branch")
    elif copyless.get("handed_record") is not None or copyless.get("arm") != PRODUCER_ARM[TREATMENT]:
        problems.append("the colony copy's record-less branch did not produce a complete "
                        "trajectory")
    else:
        print(f"  the frozen colony runner on the record-less branch: {frozen_colony_raised} "
              f"after {len(frozen_colony_calls)} paid call(s); the copy defines it "
              f"(label={copyless.get('arm_label')!r}, handed_record="
              f"{copyless.get('handed_record')!r})")

    if problems:
        print("EQUIVALENCE CHECK: FAILED")
        for p in problems:
            print(f"  ! {p}")
        return 1
    print("EQUIVALENCE CHECK: OK — with the hook off the copied colony loop is field-for-field "
          "identical to the frozen run_exp011.run_c_debug (stubbed model, $0.00, no key read).")
    return 0


def naming_check():
    """PROVE each producer's file name is the name the live path searches for. $0.00, stubbed.

    `run_arm` finds a finished run by NAME (`raw_traj_path(arm)`); every producer names its
    trajectory from the arm constant it is INVOKED with. The two must be the same string for
    every registered arm. This runs each producer against the stub — no key, no network — into a
    throwaway directory and compares the file that actually lands with the name the runner
    searches for.

    Why it exists (the lab's own scar tissue, 2026-09-12T18:24Z): the first `--dry` proved the
    frozen colony runner writes `C_single-…` by calling it directly and reading that name, and
    the live path still searched for `C_single_R1-…`, so a paid 3-worker colony run died in
    `relocate()` with both of its calls already billed and its trajectory written. A verification
    that checks the producer in isolation does not verify the COUPLING between the producer and
    the search — that coupling is what this checks, arm by arm.
    """
    problems = []
    task_src = frozen_task_src()
    regions = E.regions_of(task_src)
    inherited = [{"region": r["label"], "kind": "inhibit", "strength": R.INHIBIT_STRENGTH,
                  "evidence": "naming fixture", "round": 0, "inherited": True} for r in regions]
    saved = R.call_model
    tmp = Path(tempfile.mkdtemp(prefix="exp012-naming-"))
    try:
        R.call_model = _stub_call
        for arm in ARMS:
            d = tmp / arm
            d.mkdir()
            _stub_call.calls = []
            if KIND[arm] == "solo":
                run_solo(TASK_ID, ATTEMPT, PRODUCER_ARM[arm], "dry-stub-key", "dry-stub",
                         task_src, EQUIV_FIXTURE_RECORD if arm != COLD_ARM else None,
                         traj_dir=d)
            elif arm == TREATMENT:
                with redirect_frozen_traj(d, silence_events=True):
                    E.run_c_debug(TASK_ID, ATTEMPT, PRODUCER_ARM[arm], "dry-stub-key",
                                  "dry-stub", task_src, EQUIV_FIXTURE_RECORD, inherited)
            else:
                run_colony(TASK_ID, ATTEMPT, PRODUCER_ARM[arm], "dry-stub-key", "dry-stub",
                           task_src, EQUIV_FIXTURE_RECORD, inherited, react=True, traj_dir=d)
            wrote = sorted(p.name for p in d.glob("*.json"))
            want = raw_traj_path(arm).name
            if wrote != [want]:
                problems.append(f"{arm}: the producer wrote {wrote} but the runner searches for "
                                f"[{want}] — a live run would die in relocate() after paying")
            else:
                print(f"  naming: {arm:12} producer -> {want}  (what run_arm searches for)")
    finally:
        R.call_model = saved
        shutil.rmtree(tmp, ignore_errors=True)
    if problems:
        print("RAW-NAME CHECK: FAILED")
        for p in problems:
            print(f"  ! {p}")
        return 1
    print(f"RAW-NAME CHECK: OK — for every one of the {len(ARMS)} arms, the trajectory a "
          "producer writes is the trajectory the live runner searches for (stubbed model, "
          "$0.00, no key read, no network).")
    return 0


# ------------------------------------------------------------- the react self-test ---

def react_check():
    """Prove the reactivation rule offline against the FROZEN claim physics, $0.00.

    The frozen claim function's scout pass needs a credit and the threshold pass cannot fire
    for these regions (max attainable 0.595 < 0.68), so the control arm is single-pass and
    the react arm reaches a second round only because the rule re-opens the region AND
    returns the credit. This test asserts exactly that, and asserts the rule touches nothing
    else (no attract trail, `worked` otherwise untouched, deterministic, empty input inert).
    """
    regions3 = E.regions_of(frozen_task_src())
    probes = {"threshold": R.RECRUITMENT_THRESHOLD, "explore_prior": R.EXPLORE_PRIOR,
              "inhibit": R.INHIBIT_STRENGTH, "attract": R.ATTRACT_STRENGTH,
              "max_rounds": R.MAX_ROUNDS}
    print(f"  frozen physics under test: {probes}")

    def sim(react):
        hill = {"regions": [{"label": r["label"], "skill_tag": r["skill_tag"],
                             "pressure": r["pressure_seed"], "status": "open",
                             "claimed_by": None} for r in regions3],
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
            for region in worked:                      # a FAILED round inhibits its regions
                hill["trails"].append({"region": region, "kind": "inhibit",
                                       "strength": R.INHIBIT_STRENGTH, "round": rnd})
            if react and rnd < max_rounds:
                events.append({rnd: reactivate(hill, worked, budget,
                                               [c["region"] for c in claims.values()], rnd)})
        return {"rounds": len(seen), "claims": seen, "reactivated": events,
                "worked_left": sorted(worked), "budget_left": budget[0],
                "attract_trails": sum(1 for t in hill["trails"] if t["kind"] == "attract")}

    problems = []
    control, react = sim(False), sim(True)
    react2 = sim(True)
    print(f"  control (C_single_R1 physics): {control['rounds']} round(s) {control['claims']}")
    print(f"  react   (C_react_R1 physics):  {react['rounds']} round(s) {react['claims']} "
          f"reactivated={react['reactivated']}")
    if control["rounds"] != 1:
        problems.append(f"the control arm is not single-pass ({control['rounds']} rounds)")
    if react["rounds"] != REACT_MAX_ROUNDS:
        problems.append(f"the reactivation rule produced {react['rounds']} round(s); the "
                        f"registered treatment is exactly {REACT_MAX_ROUNDS} rounds")
    if react["rounds"] > R.MAX_ROUNDS:
        problems.append("the reactivation rule exceeded the frozen MAX_ROUNDS cap")
    if react["attract_trails"] or control["attract_trails"]:
        problems.append("reactivation added an attract trail (it must not)")
    if react["reactivated"] != react2["reactivated"]:
        problems.append("the reactivation rule is not deterministic across runs")
    before = len(react["worked_left"]) + len(control["worked_left"])
    if before > 6:
        problems.append("worked-set accounting drifted (regions duplicated)")
    # an empty input is inert: nothing worked, nothing reactivated, budget untouched
    h = {"regions": [], "trails": []}
    w, b = set(), [2]
    if reactivate(h, w, b, [], 1) != [] or b[0] != 2 or w:
        problems.append("reactivation is not inert on an empty region set")
    print(f"REACT CHECK: {'OK' if not problems else 'FAILED'}"
          + ("" if not problems else " " + str(problems)))
    return 0 if not problems else 1


# --------------------------------------------------------------- the live runner ---

def run_colony(task_id, attempt, arm, key, keyname, task_src, record, inherited=None,
               react=False, header_fn=None, runner_name=None, traj_dir=None, label=None):
    """The colony run: `run_exp011.run_c_debug` verbatim, plus the one reactivation hook.

    With `react=False` and `header_fn=run_exp011._hot_header` this function must emit a
    trajectory IDENTICAL to the frozen runner's — `--dry` asserts that, so the copy is
    trusted because it was checked, not because it was read.
    """
    header_fn = header_fn or hot_hill_header
    _T0 = time.time()
    ratio = "single"
    worker_ids = list(R.SPECIES)[:E.COLONY_WORKERS[ratio]]
    regions = E.regions_of(task_src)
    files = {}
    for r in regions:
        fname = E.file_of(r)
        files[r["label"]] = (fname, (task_src / fname).read_text())
    hill = {"regions": [{"label": r["label"], "skill_tag": r["skill_tag"],
                         "pressure": r["pressure_seed"], "status": "open",
                         "claimed_by": None} for r in regions],
            "trails": [dict(t) for t in (inherited or [])]}
    inherited_txt = "; ".join(f"{t['region']}:{t['kind']}@{t['strength']}"
                              for t in hill["trails"] if t.get("inherited"))
    explored_before = []
    usages, rounds, queen_ledger = [], [], []
    fixed = {}
    verdict, exit_code = "", 1
    worked, explore_budget = set(), [len(regions)]
    round_react = {}
    tmp = Path(tempfile.mkdtemp(prefix=f"exp012-{arm}-{task_id}-{attempt}-"))
    workdir = tmp / task_id
    shutil.copytree(task_src, workdir)

    max_rounds = min(R.MAX_ROUNDS, REACT_MAX_ROUNDS) if react else R.MAX_ROUNDS
    for rnd in range(1, max_rounds + 1):
        rows = R.perceive(hill)
        claims = R9.claim_round_009(hill, rows, worker_ids, explore_budget, worked)
        if not claims:
            queen_ledger.append({"round": rnd, "action": "Q-IDLE",
                                 "reason": "no claimable rows"})
            break
        round_workers = []
        for w, cl in claims.items():
            region = cl["region"]
            fname, src = files[region]
            tag = next(r["skill_tag"] for r in regions if r["label"] == region)
            fb = ""
            if rnd == 1 and record is not None:
                fb = header_fn(record["form_label"], task_id, inherited_txt) \
                    + record["payload_text"] + "\n"
            elif rnd > 1:
                fb = (f"\n\nHill state: a previous round FAILED the withheld checker "
                      f"({verdict}). A fresh inhibit trail (strength {R.INHIBIT_STRENGTH}) "
                      f"marks the failed approach on your region. Pressure unchanged — "
                      f"the region stays open (recovery path). Try a DIFFERENT method "
                      f"than the last attempt; do not repeat approach-A patterns "
                      f"(e.g. wrapping retries in extra locks, bumping counts).")
            w_system = (f"You are {w}, a threshold-responder worker in a stigmergic "
                        f"colony. Your specialty: {R.SPECIALTY[w]}. You perceive only "
                        f"your claimed region; you never see the mission plan, never "
                        f"assign work to others, never message other workers. Fix ONLY "
                        f"your file. Reply with exactly one '### FILE: <path>' section "
                        f"followed by a ```python fenced block with the COMPLETE fixed file.")
            w_user = (f"Claim: {region} via {cl['how']} (skill_tag {tag}).\n"
                      f"Task rules:\n{R.RULES_REDACTED_DEBUG}{fb}\n\n"
                      f"Your file: {fname}\nCurrent content:\n```python\n{src}\n```\n"
                      f"Fix the bug in {region}. Return the complete fixed file.")
            content, reasoning, usage, _n = R.call_model(key, w_system, w_user)
            usages.append(usage)
            parsed, level = R.extract_file_absorber(content, fname)
            repair_calls = 0
            if parsed is None:
                # AMEND-001 (2026-09-12, declared pre-results): the inherited repair path sent
                # REPAIR_SYSTEM + the unparseable previous reply only — no task, no region, no
                # file body. The repair call now inherits the SAME context as the call it
                # repairs: the worker's own system prompt, the region's current file body and
                # the task rules. Fairness repair, not a difficulty change.
                repair_user = (f"You are re-emitting the complete fixed file for "
                               f"region {region} (claim: {cl['how']}). Do not "
                               f"invent content — the file you must fix is below; "
                               f"only fix its bug.\n\n"
                               f"Your file: {fname}\nCurrent content:\n"
                               f"```python\n{src}\n```\n\n"
                               f"Task rules:\n{R.RULES_REDACTED_DEBUG}\n\n"
                               f"Your previous reply (unparseable — do not repeat "
                               f"it verbatim):\n{content[:2000]}\n\n"
                               f"Return exactly one '### FILE: {fname}' line "
                               f"followed by a ```python fenced block containing "
                               f"the complete fixed file. No other sections.")
                content2, reasoning2, usage2, _n2 = R.call_model(key, w_system, repair_user)
                usages.append(usage2)
                repair_calls = 1
                parsed = R.extract_file(content2, fname)
                if parsed is not None:
                    level = 3
                    content = content + "\n\n[repair-reprompt applied]\n" + content2
                    reasoning = reasoning + (reasoning2 or "")
            round_workers.append({"worker": w, "region": region,
                                  "claim_how": cl["how"], "file": fname,
                                  "content": content, "reasoning": reasoning,
                                  "usage": usage, "parsed": parsed is not None,
                                  "absorbed": level, "repair_calls": repair_calls,
                                  "repair_policy": "AMEND-001-context-carrying"})
            if parsed:
                fixed[fname] = parsed
                files[region] = (fname, parsed)
        worked.update(cl["region"] for cl in claims.values())
        explored_before.append(sorted(cl["region"] for cl in claims.values()))
        for fname, body in fixed.items():
            (workdir / fname).write_text(body)
        exit_code, verdict = run_checker(workdir)
        passed = exit_code == 0
        if passed:
            for wres in round_workers:
                hill["trails"].append({"region": wres["region"], "kind": "attract",
                                       "strength": R.ATTRACT_STRENGTH,
                                       "evidence": wres["worker"], "round": rnd})
            for r in hill["regions"]:
                r["status"] = "done"
            queen_ledger.append({"round": rnd, "action": "Q-IDLE",
                                 "reason": "checker PASS; attract trails reinforced"})
        else:
            failed_toks = verdict.lower()
            for wres in round_workers:
                tag = next(r["skill_tag"] for r in regions
                           if r["label"] == wres["region"])
                fname_l = wres["file"].lower()
                implicated = (tag in failed_toks or fname_l.split("/")[-1].split(".")[0]
                              in failed_toks or len(round_workers) == len(regions))
                if implicated:
                    hill["trails"].append({"region": wres["region"], "kind": "inhibit",
                                           "strength": R.INHIBIT_STRENGTH,
                                           "evidence": wres["worker"], "round": rnd})
            queen_ledger.append({"round": rnd, "action": "Q-HOLD-PRESSURE",
                                 "reason": f"checker FAIL ({verdict}); pressures "
                                           "unchanged, regions stay open"})
            for r in hill["regions"]:
                r["claimed_by"] = None
            # === EXP-012 HOOK (the only difference from run_exp011.run_c_debug) ===========
            if react and rnd < max_rounds:
                round_react[rnd] = reactivate(
                    hill, worked, explore_budget,
                    [w["region"] for w in round_workers], rnd)
            # === END EXP-012 HOOK ========================================================
        rounds.append({"round": rnd, "claims": claims, "workers": round_workers,
                       "checker_verdict": verdict, "checker_exit": exit_code,
                       "checker_marker": E.verdict_token(verdict),
                       "hill_trails": list(hill["trails"]),
                       "queen": queen_ledger[-1], "at": R.now_iso()})
        if react and round_react.get(rnd):
            rounds[-1]["reactivated"] = round_react[rnd]
        if passed:
            break

    tool_calls = (sum(len(r["workers"]) for r in rounds)
                  + sum(w.get("repair_calls", 0) for r in rounds for w in r["workers"]))
    run_tag = f"{task_id}-{attempt}"
    traj = {"arm": arm, "arm_kind": "colony-redacted",
            "arm_label": (label or
                          f"{arm}-hot (colony {E.RATIO_LABEL[ratio]} + {record['form_label']})"),
            "task": run_tag, "model": MODEL, "lane": LANE, "key_env": keyname,
            "date": str(date.today()), "runner": runner_name or RUNNER_NAME,
            "budget": {"max_tool_calls": BUDGET["max_tool_calls"],
                       "max_cost_usd": BUDGET["max_cost_usd"]},
            "hill_start": (f"hot (inherited {inherited_txt}; decay {E.INTER_ATTEMPT_DECAY})"
                           if not react else
                           f"hot (inherited {inherited_txt}; decay {E.INTER_ATTEMPT_DECAY}; "
                           f"reactivation ON, trail decay {REACT_DECAY}, "
                           f"max {REACT_MAX_ROUNDS} rounds)"),
            "worker_count": len(worker_ids), "worker_ids": list(worker_ids),
            "colony_ratio": ratio, "colony_ratio_label": E.RATIO_LABEL[ratio],
            "reactivation": bool(react), "react_decay": REACT_DECAY,
            "worked_order": explored_before,
            "handed_record": (None if record is None else E.handed_meta(record)),
            "species": {w: {"skills": R.SPECIES[w], "specialty": R.SPECIALTY[w]}
                        for w in worker_ids},
            "harness": {"recruitment_threshold": R.RECRUITMENT_THRESHOLD,
                        "explore_prior": R.EXPLORE_PRIOR,
                        "inhibit_strength": R.INHIBIT_STRENGTH,
                        "attract_strength": R.ATTRACT_STRENGTH,
                        "max_rounds": R.MAX_ROUNDS},
            "rounds": rounds, "tool_calls": tool_calls,
            "usage_total": {"total_tokens": R.tokens_of(usages), "cost": R.cost_of(usages)},
            "checker_verdict": verdict, "checker_exit": exit_code,
            "checker_marker": E.verdict_token(verdict),
            "queen_ledger": queen_ledger}
    out_dir = Path(traj_dir or TRAJ)
    out_dir.mkdir(parents=True, exist_ok=True)
    traj["amendment"] = "AMEND-001"
    traj["wall_clock_s"] = round(time.time() - _T0, 2)
    outp = out_dir / f"{arm}-{task_id}-{attempt}-mimo-v2.5.json"
    outp.write_text(json.dumps(traj, indent=1))
    chars = " | ".join(f"{w['worker']}={len(w['reasoning'])}"
                       for r in rounds for w in r["workers"])
    print(f"task={run_tag} arm={arm} ratio={E.RATIO_LABEL[ratio]} rounds={len(rounds)} "
          f"tool_calls={tool_calls} cost={R.cost_of(usages):.6f} "
          f"tokens={R.tokens_of(usages)} exit={exit_code} react={react}", flush=True)
    print(f"verdict: {verdict}", flush=True)
    print(f"trajectory: {outp} tmpdir: {tmp}", flush=True)
    print(f"reasoning_chars: {chars}", flush=True)
    return exit_code


DRY_STALE_MARKER = "REFUSING a live run: the dry receipt predates the instruments"
DRY_INSTRUMENTS = ("run_exp012.py", "diag_exp012.py")


def dry_instrument_mtime():
    """(newest mtime, filename) among the files whose behaviour the receipt claims to cover."""
    newest, who = 0.0, ""
    here = Path(__file__).resolve().parent
    for name in DRY_INSTRUMENTS:
        p = here / name
        if p.exists() and p.stat().st_mtime > newest:
            newest, who = p.stat().st_mtime, name
    return newest, who


def require_dry_ok():
    """The sequencing guard (brief section 10): no live call before the substrate is committed
    and the whole record path has been verified at $0.00 against THIS seal.

    2026-09-12 addition: the receipt must also be no older than the instruments it verified. A
    receipt that predates an edit to the runner or the replay instrument certifies a record path
    that is no longer the one that would run (this tick edited both). It is a refusal, not a
    warning — nothing is spent — and `scripts/drive_exp012.py` answers it by re-running the
    zero-cost verification and then resuming the same draw.
    """
    if not DRY_RECEIPT.exists():
        raise SystemExit(
            "REFUSING a live run: no dry verification receipt. The substrate must be committed "
            "and the record path verified before money moves:\n"
            "  python3 scripts/run_exp012.py --dry")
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
            f"path that has since been edited, so it no longer covers what would run. Nothing was "
            f"spent and no key was read. Re-run the zero-cost verification, then resume:\n"
            f"  python3 scripts/run_exp012.py --dry")
    return True


def seal_hash():
    return hashlib.sha256((TASKS / "FREEZE.json").read_bytes()).hexdigest()


def require_produced(arm, raw_path):
    """The naming guard: the file the producer wrote must be the file this runner searches for.

    A name that drifts between the invocation and the search is not a cosmetic bug. By the time
    the search happens the run has already been paid for, and a silent miss leaves a billed
    trajectory on disk that no draw is ever scored from (2026-09-12T18:24Z, the `C_single_R1`
    abort). Refuse loudly, name the files that ARE in the store, and point at the recovery path.
    """
    if raw_path.exists():
        return True
    others = sorted(p.name for p in TRAJ.glob(f"*{TASK_ID}-{ATTEMPT}-mimo-v2.5.json"))
    raise SystemExit(
        f"REFUSING to book {arm}: the run returned but wrote no trajectory at the name this "
        f"runner expects ({raw_path.name}). Files in the store for this snapshot: {others}. If "
        f"one of those is this attempt's own output (its `task` is {TASK_ID}-{ATTEMPT} and its "
        f"arm constant is {PRODUCER_ARM[arm]!r}), adopt it at $0.00 with "
        f"`python3 scripts/run_exp012.py --finalize {arm} <draw>` — do not re-run this draw "
        f"first, because a re-run spends the same money twice.")


def complete_attempt(arm, draw, raw_path, rc, seed, rho, record, ctr, c, origin=None):
    """Everything that happens to a run AFTER its producer returns: relocate to the draw-scoped
    name, stamp EXP-012's block, derive the record at the recording site, emit the hill events,
    close the counter and close the ledger attempt.

    Shared by `run_arm` (a fresh live run) and `finalize` (adopting a trajectory a dead attempt
    left behind) so the two can never disagree about what a completed run looks like. `rc` is the
    producer's own returned exit; it is checked against the exit the record re-derives, and a
    disagreement is recorded in the record before the books close (never smoothed).
    """
    dst = relocate(raw_path, traj_path(arm, draw))
    t = _read_json(dst)
    t["experiment"] = "EXP-012"
    t["draw"] = draw
    t["arm"] = arm
    t["arm_label"] = ARM_LABEL[arm]
    t["exp012"] = {"snapshot": SNAPSHOT, "brief": "experiments/EXP-012/brief.md (2026-09-12)",
                   "arm": arm, "draw": draw, "kind": KIND[arm],
                   "reactivation": bool(arm == REACT), "record_form": RECORD_FORM,
                   "seeded_hill": seed,
                   # the draw's own rho block as it stood when this hot arm ran (the empty record
                   # for a draw whose cold source did not fail at PROPERTY level) -- the source
                   # results.json reads, so the record is EVIDENCE at the recording site, never
                   # re-derived or injected by the scorer.
                   "rho": (None if arm == COLD_ARM else rho),
                   # what this arm was actually handed, as it was handed: null means no record
                   # was handed at all (the EMPTY-record draws).
                   "handed_record": (None if arm == COLD_ARM or record is None else
                                     {"hash": rho["handed_record_hash"], "form": record["form"],
                                      "applicable": rho["applicable"],
                                      "properties": list(rho["properties"]),
                                      "payload_chars": record["payload_chars"]})}
    if origin:
        # $0.00 recovery, stated where the run is scored from: a finalized attempt is the same
        # object a live attempt produces, plus this field saying how it got here.
        t["exp012"]["finalized_from"] = origin
    _write_json(dst, t)

    rec = derive_record(dst, frozen_task_src(), write_into=dst)
    mismatch = None
    if rc is not None and int(rc) != int(rec["checker_exit"]):
        mismatch = int(rc)
        t = _read_json(dst)
        t["record_012"]["producer_exit_disagrees_with_record"] = mismatch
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
          f"calls={rec['tool_calls']} rounds={rec['rounds']}", flush=True)
    print(f"SPEND so far: ${cumulative_spend():.6f} of the ${STOP_LINE_USD:.2f} stop-line "
          f"({ledger_totals()[3]}); next: python3 scripts/run_exp012.py --status", flush=True)
    if mismatch is not None:
        raise SystemExit(f"FATAL, books closed first: {dst.name} records exit "
                         f"{rec['checker_exit']} while the producer returned {mismatch} — the "
                         "run and its record disagree and the next tick must say which is right "
                         "(the disagreement is recorded in the trajectory).")
    return rec["checker_exit"]


def finalize(arm, draw):
    """Adopt a completed run whose trajectory was never relocated. $0.00, no lane call.

    `run_arm` announces the attempt, runs the producer, and only THEN relocates, stamps and
    derives. If the process dies in between — 2026-09-12T18:24Z, the raw-name defect — the paid
    output is still on disk under the producer's own name and its cost is still in the
    trajectory's own `usage`. The trajectory IS the record, so this adopts it through the SAME
    tail a live run uses (`complete_attempt`), which is why a finalized attempt is the same
    object a live attempt produces, plus one field that says how it got here.

    It refuses to author evidence: before adopting, the draw's own cold source must independently
    imply what the run was handed (`rho`/`handed_record`, brief section 5) and, for a colony arm,
    the hill it started from (`seed_hill`, brief section 4.2). A mismatch means the file is not
    this draw's run and adopting it would be fabrication.
    """
    if arm not in ARMS:
        raise SystemExit(f"unknown arm {arm!r} (arms: {', '.join(ARMS)})")
    if have_traj(arm, draw):
        raise SystemExit(f"{traj_name(arm, draw)} already exists — a recorded run is never "
                         "replaced, so there is nothing to finalize")
    raw = raw_traj_path(arm)
    if not raw.exists():
        others = sorted(p.name for p in TRAJ.glob(f"*{TASK_ID}-{ATTEMPT}-mimo-v2.5.json"))
        raise SystemExit(f"nothing to finalize for {arm} draw {draw}: {raw.name} does not exist "
                         f"(files in the store for this snapshot: {others})")
    ctr = counter_path(arm, draw)
    c = _read_json(ctr) if ctr.exists() else {}
    if c.get("status") == "done":
        raise SystemExit(f"the counter for {arm} draw {draw} says done while "
                         f"{traj_name(arm, draw)} is missing — that is a defect to write down, "
                         "not to paper over")
    t = _read_json(raw)
    if t.get("task") != f"{TASK_ID}-{ATTEMPT}":
        raise SystemExit(f"{raw.name} is a run of {t.get('task')!r}, not {TASK_ID}-{ATTEMPT} — "
                         "refusing to adopt a trajectory from another snapshot")
    task_src = frozen_task_src()
    regions = E.regions_of(task_src)
    seed = rho = record = None
    if arm != COLD_ARM:
        cold = load_traj(COLD_ARM, draw)          # raises if this draw has no cold source
        rho, record = extract_rho(draw, task_src, regions)
        handed = t.get("handed_record") or {}
        if record is None:
            if handed:
                raise SystemExit(f"{raw.name} carries a handed record (form "
                                 f"{handed.get('form')!r}) but draw {draw}'s cold source failed "
                                 "at no PROPERTY level — refusing to adopt a run whose "
                                 "assignment the cold source does not imply")
        else:
            if handed.get("payload_chars") != record["payload_chars"]:
                raise SystemExit(f"handed-record mismatch: {raw.name} was handed "
                                 f"{handed.get('payload_chars')} chars, draw {draw}'s own cold "
                                 f"source implies {record['payload_chars']} — refusing to adopt")
            if handed.get("rho_property") not in rho["properties"]:
                raise SystemExit(f"handed-record mismatch: {raw.name} names "
                                 f"{handed.get('rho_property')!r}, draw {draw}'s cold source "
                                 f"fails {rho['properties']} — refusing to adopt")
        if arm in COLONY_ARMS:
            seed = seed_hill(draw, cold["content"], regions, task_src)
            expect = "inherited " + "; ".join(
                f"{tr['region']}:{tr['kind']}@{tr['strength']}"
                for tr in seed["trails"] if tr.get("inherited"))
            if expect not in (t.get("hill_start") or ""):
                raise SystemExit(f"hill mismatch: {raw.name} started from "
                                 f"{t.get('hill_start')!r}, draw {draw}'s cold source implies "
                                 f"{expect!r} — refusing to adopt")
    origin = (f"finalized at {R.now_iso()} from {raw.name}: the producer wrote this run's "
              f"trajectory and relocate() searched for a different name (2026-09-12T18:24Z, the "
              f"raw-name defect); recovered offline at $0.00 with no lane call, record "
              f"re-derived at its recording site")
    n_rounds = len(t.get("rounds") or []) if "colony" in (t.get("arm_kind") or "") else None
    print(f"ADOPTING {raw.name} as {arm} draw {draw}: "
          + (f"{n_rounds} round(s), " if n_rounds is not None else "")
          + f"{t.get('tool_calls')} tool call(s), checker exit {t.get('checker_exit')} — $0.00, "
            "no lane call, no model invoked", flush=True)
    return complete_attempt(arm, draw, raw, None, seed, rho, record, ctr, c, origin=origin)


# --- host-starvation preflight and the checker retry (2026-09-12, phase B1) --------------------
# A live run is billed in the lane and then verified by a LOCAL pytest subprocess carrying a 200 s
# cap. At 2026-09-12T21:19Z that cap was exceeded by the FROZEN, UNMODIFIED snapshot itself
# (204.6 s end to end, its own inner pytest cap of 180 s also blown) while unrelated work on the
# host held load1 at 116-155 — and one fully-paid colony run (`C_single_R1` draw 7) was lost with
# no record and an open ledger announcement.
#
# The cap is NOT moved: a timeout duration is not the operator's to change, and the dry receipt's
# own guard already names the condition ("HOST-STARVED — re-run when the host is quieter"). What
# changes is that (a) a starved host is refused BEFORE the lane key is read, so the refusal costs
# $0.00 and leaves no counter and no ledger line, and (b) a checker that times out once is
# re-invoked ONCE at the same cap instead of destroying a paid run.
#
# This is an operational guard, not a science threshold: it can only prevent spending, never alter
# a measurement, and it moves no gate arithmetic. `scripts/drive_exp012.py` recognises
# HOST_STARVED_MARKER and DEFERS the phase rather than counting a refusal as a failure.
HOST_LOAD_FACTOR = 6.0        # x os.cpu_count()
HOST_LOAD_FLOOR = 48.0        # never refuse below this, whatever the core count
HOST_STARVED_MARKER = "REFUSING a live run: host starved"
CHECKER_TIMEOUT_S = 200       # the frozen runner's own subprocess cap; UNCHANGED


def host_load() -> tuple[float, int, float]:
    """(load1, cpus, refusal threshold). Measured live, printed on refusal, never cached."""
    load1 = os.getloadavg()[0]
    cpus = os.cpu_count() or 1
    return load1, cpus, max(HOST_LOAD_FACTOR * cpus, HOST_LOAD_FLOOR)


def host_starved() -> bool:
    return host_load()[0] > host_load()[2]


def run_checker(workdir):
    """(exit_code, output) from the snapshot's frozen `check/check.py`, with ONE bounded retry.

    Both call sites below sit AFTER the worker calls have been billed, so a raised
    `subprocess.TimeoutExpired` there is a paid run destroyed by a busy host. The retry is at the
    same cap; a SECOND timeout keeps the old behaviour (raise), because a starved checker must
    never be scored as a draw outcome — nothing is recorded and the draw stays resumable.
    """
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
    # 2026-09-12: a starved host is refused here — before the counter is written, before the ledger
    # announcement and before the lane key is read — so the refusal is free and the draw is merely
    # deferred. The dry receipt's own guard names this condition (HOST-STARVED); this is the same
    # rule moved in front of the spend instead of behind it.
    if host_starved():
        load1, cpus, cap = host_load()
        raise SystemExit(
            f"{HOST_STARVED_MARKER}: load1 {load1:.1f} on {cpus} cores exceeds the refusal "
            f"threshold {cap:.0f}. Under this load the frozen, unmodified snapshot's own checker "
            f"already exceeds its {CHECKER_TIMEOUT_S}s cap, so a run started now would be billed "
            f"and then lost. The cap is unchanged; this draw is deferred, not scored. $0.00 spent, "
            f"no counter written, no ledger line, no key read.")
    ctr = counter_path(arm, draw)
    if ctr.exists():
        c = _read_json(ctr)
        if c.get("status") == "done" and have_traj(arm, draw):
            raise SystemExit(f"REFUSING to re-run {arm} draw {draw}: the counter says done and "
                             f"{traj_name(arm, draw)} exists. A completed run is evidence; "
                             "re-running it would double-spend and destroy a record.")
        if c.get("status") == "started":
            print(f"WARNING: {arm} draw {draw} has a 'started' counter with no trajectory — "
                  "the previous attempt died mid-flight. Re-running it may double-spend that "
                  "draw; the retry is recorded in the counter.", flush=True)
            c["attempts"] = int(c.get("attempts", 1)) + 1
    else:
        c = {"arm": arm, "draw": draw, "experiment": "EXP-012", "attempts": 1}
    c.update({"status": "started", "started_at": R.now_iso(),
              "model": MODEL, "lane": LANE, "snapshot": SNAPSHOT,
              "spent_before_usd": round(spent, 6)})
    _write_json(ctr, c)
    # issue-0004: the attempt is announced in the append-only ledger BEFORE the lane key is read,
    # so an attempt that dies without writing a trajectory still leaves a trace the stop-line can
    # see (and that must be reconciled before the next live call).
    _ledger_append({"event": "attempt_started", "arm": arm, "draw": draw,
                    "attempt": int(c.get("attempts", 1)), "model": MODEL, "lane": LANE,
                    "snapshot": SNAPSHOT, "spent_before_usd": round(spent, 6),
                    "counter": str(ctr.relative_to(LAB))})

    key, keyname = E.load_lane_key()
    task_src = frozen_task_src()
    regions = E.regions_of(task_src)
    record = None
    inherited = None
    seed = None
    rho = None
    if arm != COLD_ARM:
        cold = load_traj(COLD_ARM, draw)
        rho, record = extract_rho(draw, task_src, regions)
        if record is None:
            print(f"HANDED RECORD draw {draw}: NONE — the cold source's failure_mode is "
                  f"{cold['record_012']['failure_mode']!r} (no property-level failure to "
                  f"extract); the registered EMPTY record is recorded, not handed "
                  f"({rho['handed_record_hash'][:20]}…).", flush=True)
        else:
            print(f"HANDED RECORD draw {draw}: form={record['form']} "
                  f"rho={rho['properties']} payload_chars={record['payload_chars']} "
                  f"hash={rho['handed_record_hash'][:20]}…", flush=True)
        if arm in COLONY_ARMS:
            seed = seed_hill(draw, cold["content"], regions, task_src)
            inherited = seed["trails"]
            print(f"SEEDED HILL draw {draw}: {len(inherited)} inhibit trail(s), "
                  f"0 attract, {len(seed['artifacts'])} read-only artifact(s)", flush=True)

    raw_path = raw_traj_path(arm)
    if raw_path.exists():
        # A trajectory under the producer's own name from an earlier attempt means a run died
        # between its write and its relocation. Never delete it: park it under an orphan name
        # and carry on (the counter file is the record of what was spent).
        orphan = TRAJ / f"_orphan-{int(time.time())}-{raw_path.name}"
        raw_path.replace(orphan)
        print(f"WARNING: parked a stale trajectory at {orphan.name} before this run.", flush=True)
    if KIND[arm] == "solo":
        rc = run_solo(TASK_ID, ATTEMPT, PRODUCER_ARM[arm], key, keyname, task_src, record,
                      label=ARM_LABEL[arm])
    else:
        # BOTH colony arms run the copy in this file, and the reason is now a measured fact
        # rather than a preference. `run_exp011.run_c_debug` is UNDEFINED on the record-less
        # branch: draw 2's cold source failed by COLLECTION, so the registered EMPTY record is
        # handed and `record` is None. On 2026-09-12T19:43Z its arm-label expression read
        # `record['form_label']` and raised TypeError *after* three paid worker calls had gone
        # out — ~$0.002 spent, no trajectory written. The copy carries that branch, and `--dry`
        # now asserts the frozen runner's crash on it while proving the copy field-for-field
        # equal to the frozen implementation with the hook off (the same justification the
        # reactivation knob already carries). One implementation per arm across all 15 draws, so
        # the only difference between the two colony arms stays the react knob.
        rc = run_colony(TASK_ID, ATTEMPT, PRODUCER_ARM[arm], key, keyname, task_src, record,
                        inherited, react=(arm == REACT), header_fn=E._hot_header,
                        label=ARM_LABEL[arm])
    require_produced(arm, raw_path)
    return complete_attempt(arm, draw, raw_path, rc, seed, rho, record, ctr, c)


# ------------------------------------------------------------------ A-0 admission ---

def probe_blocks(props):
    """The five probe records, DERIVED from draws 1-5's own cold records (brief section 7.1)."""
    probes = []
    for d in range(1, PROBE_DRAWS + 1):
        if not have_traj(COLD_ARM, d):
            raise RuntimeError(f"draw {d} has no cold source yet — the probe block needs the "
                               f"first {PROBE_DRAWS} draws' cold runs")
        rec = load_traj(COLD_ARM, d).get("record_012")
        if not rec:
            raise RuntimeError(f"draw {d}'s cold trajectory carries no recorded reading")
        probes.append({
            "task": TASK_ID, "draw": d, "date": load_traj(COLD_ARM, d).get("date"),
            "checker_state": rec["checker_state"], "checker_token": rec["checker_token"],
            "checker_exit": rec["checker_exit"], "failure_mode": rec["failure_mode"],
            "recorded_vector": dict(rec["recorded_vector"]),
            "core_property_failed": (not rec["recorded_vector"][CORE_PROPERTY]),
            "cost_usd": rec["cost_usd"], "tool_calls": rec["tool_calls"],
            "checker_tail": (rec.get("verdict_tail") or "")[-200:],
        })
    return probes


def derive_baseline(probes):
    """The gate's own arithmetic, restated here once so the file is derived, never asserted."""
    pf = sum(1 for p in probes if p["failure_mode"] == "PROPERTY")
    cf = sum(1 for p in probes if p["failure_mode"] == "PROPERTY"
             and not p["recorded_vector"][CORE_PROPERTY])
    coll = sum(1 for p in probes if p["failure_mode"] == "COLLECTION")
    crashed = sum(1 for p in probes if p["checker_state"] == "CRASHED")
    admitted = pf >= 3 and cf >= 3
    baseline = (BASELINE_FAIL if admitted else
                (BASELINE_PASS if pf < 3 else BASELINE_SHAPE))
    detail = (f"probes: PROPERTY-level {pf}/{PROBE_DRAWS} (need >=3), core property in "
              f"{cf}/{PROBE_DRAWS} PROPERTY-level failing sets (need >=3), COLLECTION {coll}, "
              f"CRASHED {crashed}; baseline={baseline}")
    return admitted, baseline, detail


def admission(write=True):
    props = D.properties(frozen_task_src())
    probes = probe_blocks(props)
    admitted, baseline, detail = derive_baseline(probes)
    print(f"A-0 ADMISSION (EXP-012, snapshot {SNAPSHOT})")
    for p in probes:
        print(f"  draw {p['draw']}: {p['checker_state']:8} mode={str(p['failure_mode']):10} "
              f"core_failed={p['core_property_failed']} "
              f"failing={[q.split('_')[1] for q in props if not p['recorded_vector'][q]]} "
              f"cost=${p['cost_usd']:.6f}")
    print(f"  -> {detail}")
    print(f"  -> {'ADMITTED — the hot phases may start' if admitted else 'NOT ADMITTED — INCONCLUSIVE (exit 4); the finding is a diagnostic'}")
    if write:
        _write_json(PROBES / "a0_admission.json",
                    {"snapshot": SNAPSHOT, "probes": probes, "admitted": admitted,
                     "cold_baseline": baseline, "detail": detail,
                     "rule": "brief section 6.1 (>=3/5 PROPERTY-level AND the core property in "
                             ">=3/5 of them)", "at": R.now_iso(),
                     "cost_usd": round(sum(p["cost_usd"] for p in probes), 6)})
    return 0 if admitted else 4


# ------------------------------------------------------------------------ scoring ---

def score(cohort="primary", out_path=None):
    res = _read_json(EXP / "results.template_012.json")
    res.pop("_comment", None)
    props = D.properties(frozen_task_src())
    n_want = DRAWS_PRIMARY if cohort == "primary" else DRAWS_COHORT2
    probes = probe_blocks(props)
    admitted, baseline, detail = derive_baseline(probes)
    res["meta"].update({
        "date": str(date.today()), "runner": RUNNER_NAME + f" (lane {LANE} / {MODEL})",
        # issue-0002: a live record DECLARES itself live, and every scored record below carries
        # its trajectory provenance. The gate re-hashes and re-replays each one; fixture mode is
        # not available to this file.
        "verification_mode": "live",
        "cohort": cohort, "n_draws": n_want, "snapshot": SNAPSHOT,
        "core_property": CORE_PROPERTY, "cold_baseline": {TASK_ID: baseline},
        "a0_probes": probes, "admitted_tasks": [TASK_ID] if admitted else [],
        "parked_tasks": [] if admitted else [TASK_ID],
        "a0_detail": detail,
    })
    missing = [f"{a}-draw{d:02d}" for d in range(1, n_want + 1) for a in ARMS
               if not have_traj(a, d)]
    if missing:
        raise RuntimeError(f"cannot score {cohort}: missing {len(missing)} trajectory(ies), "
                           f"first {missing[:6]} — a partial phase is not a verdict")
    draws = {}
    for d in range(1, n_want + 1):
        cold_rec = load_traj(COLD_ARM, d)["record_012"]
        # The draw's rho block is read from the HOT arms' own trajectories (what they were handed,
        # recorded at the recording site) and checked here; the scorer never authors it. For a
        # draw whose cold source did not fail at PROPERTY level the register is the EMPTY record
        # (brief sections 5 and 6.4) and no record was handed at all.
        blocks, handed = {}, {}
        for arm in HOT_ARMS:
            t_arm = load_traj(arm, d)
            r = (t_arm.get("exp012") or {}).get("rho")
            if not isinstance(r, dict):
                raise RuntimeError(f"cannot score draw {d}: {arm}'s trajectory records no rho "
                                   "block — the draw's record is evidence at the recording site, "
                                   "never injected by the scorer")
            blocks[arm] = {k: r.get(k) for k in
                           ("applicable", "properties", "assertion", "sentinel_absent",
                            "handed_record_hash")}
            handed[arm] = (t_arm.get("exp012") or {}).get("handed_record")
        if len({json.dumps(v, sort_keys=True) for v in blocks.values()}) != 1:
            raise RuntimeError(f"cannot score draw {d}: the rho block differs between the hot "
                               f"arms { {a: blocks[a]['handed_record_hash'] for a in blocks} } — "
                               "one draw, one record (brief section 4.3)")
        rho = blocks[HOT_ARMS[0]]
        mode = cold_rec["failure_mode"]
        expected = ([f"{SPEC_REL}::{p}" for p in props if not cold_rec["recorded_vector"][p]]
                    if mode == "PROPERTY" else [])
        if list(rho["properties"]) != expected or bool(rho["applicable"]) != (mode == "PROPERTY"):
            raise RuntimeError(f"cannot score draw {d}: the recorded rho "
                               f"{rho['properties']!r} (applicable={rho['applicable']}) is not "
                               f"this draw's own cold failure vector {expected!r} "
                               "(brief section 5: extracted, never authored)")
        if mode == "PROPERTY":
            h = rho["handed_record_hash"]
            if not isinstance(h, str) or not h.startswith("sha256:") or h == EMPTY_RECORD_HASH:
                raise RuntimeError(f"cannot score draw {d}: a PROPERTY-level draw's rho must "
                                   f"carry its own record hash, got {h!r} "
                                   "(the EMPTY record's hash is not a record)")
            for arm in HOT_ARMS:
                hr = handed[arm]
                if not isinstance(hr, dict) or hr.get("hash") != rho["handed_record_hash"]:
                    raise RuntimeError(f"cannot score draw {d}: {arm} records the handed record "
                                       f"as {hr!r} but the draw's rho hash is "
                                       f"{rho['handed_record_hash']} (brief sections 4.3/5)")
        else:
            for arm in HOT_ARMS:
                if handed[arm] is not None:
                    raise RuntimeError(f"cannot score draw {d}: {arm} records a handed record on "
                                       "a draw whose cold source rendered no property-level "
                                       f"failure (mode={mode!r}) — the record must be EMPTY")
        hot = {}
        for arm in HOT_ARMS:
            rec = load_traj(arm, d)["record_012"]
            out = {k: rec[k] for k in (
                "checker_state", "checker_token", "checker_exit", "success", "conversion",
                "failure_mode", "recorded_exit", "recorded_vector", "replayed_exit",
                "replayed_vector", "cost_usd", "tool_calls", "rounds", "wall_clock_s",
                "useful_artifacts_per_s", "reasoning_coverage", "duplication",
                "unsupported_completions", "diversity", "unemitted_claims",
                "unemitted_reclaims")}
            out["handed_record_hash"] = rho["handed_record_hash"]
            # issue-0002: the record names the trajectory it was read from, and the file's own
            # digest. The gate re-hashes the file and RE-REPLAYS it at verdict time; the copied
            # replay fields above are a cross-check, never the proof.
            out["traj"] = traj_ref(arm, d)
            hot[arm] = out
        draws[str(d)] = {"rho": rho,
                         "cold": {COLD_ARM: dict(
                             {k: cold_rec[k] for k in (
                                 "checker_state", "checker_token", "checker_exit", "success",
                                 "conversion", "failure_mode", "recorded_exit",
                                 "recorded_vector", "replayed_exit", "replayed_vector",
                                 "cost_usd", "tool_calls", "rounds", "wall_clock_s",
                                 "useful_artifacts_per_s", "reasoning_coverage", "duplication",
                                 "unsupported_completions", "diversity", "unemitted_claims",
                                 "unemitted_reclaims")},
                             traj=traj_ref(COLD_ARM, d))},
                         "hot": hot}
    res["tasks"] = {TASK_ID: {"draws": draws}}
    recorded, reconciled, open_attempts, ledger_detail = ledger_totals()
    res["meta"]["cumulative_spend_usd"] = round(cumulative_spend(), 6)
    # issue-0004: recorded and reconciled spend are reported SEPARATELY; an announced attempt
    # whose cost was never recorded is named here, never folded into a trajectory's own cost.
    res["meta"]["recorded_spend_usd"] = round(recorded, 6)
    res["meta"]["reconciled_spend_usd"] = round(reconciled, 6)
    res["meta"]["unreconciled_open_attempts"] = open_attempts
    res["meta"]["spend_ledger"] = "experiments/EXP-012/spend_ledger.jsonl (append-only)"
    res["meta"]["spend_detail"] = ledger_detail
    res["_comment"] = (
        "EXP-012 results.json (LIVE). Every value read from experiments/EXP-012/trajectories/"
        "*.json, where it was recorded at the recording site by scripts/run_exp012.py: the "
        "vector, failure_mode and assertion come from re-running the frozen checker over the "
        "files the arm itself emitted (diag_exp012.replay), the verdict state from the "
        "trajectory's own evidence through the frozen token guard (no token = CRASHED, never a "
        "FAIL). UNIT OF ANALYSIS = THE DRAW: one cold source (A_cold, also that draw's rho "
        "source) plus three hot arms. PRIMARY ENDPOINT = CORE CONVERSION (the arm's final state "
        "passes test_iii_transient_failure_still_commits_once); 'success' stays the unchanged "
        "solve rule (checker exit 0). H-4e re-derives every trajectory independently at gate "
        "time and parks on any disagreement.")
    _write_json(Path(out_path) if out_path else (EXP / "results.json"), res)
    print(json.dumps({"cohort": cohort, "n_draws": n_want, "cold_baseline": baseline,
                      "admitted": admitted, "cumulative_spend_usd": res["meta"]
                      ["cumulative_spend_usd"], "a0_detail": detail}, indent=1))
    print("NEXT: python3 experiments/EXP-012/benchmark_gate_012.py")
    return 0


# ---------------------------------------------------------------- status (no cost) ---

def status():
    print(f"EXP-012 status — snapshot {SNAPSHOT}, model {MODEL}, stop-line ${STOP_LINE_USD:.2f}")
    for arm in ARMS:
        have = [d for d in range(1, DRAWS_COHORT2 + 1) if have_traj(arm, d)]
        print(f"  {arm:12} {len(have)} run(s): {have if have else '-'}")
    admitted, detail = admission_state()
    print(f"  A-0: {admitted} ({detail or 'not rendered'})")
    print(f"  dry receipt: {'OK' if DRY_RECEIPT.exists() else 'MISSING'} "
          f"({DRY_RECEIPT.relative_to(LAB)})")
    print(f"  spend so far: ${cumulative_spend():.6f} of the ${STOP_LINE_USD:.2f} stop-line "
          f"— {ledger_totals()[3]}")
    nxt = []
    colds = admitted_draws()
    if len(colds) < PROBE_DRAWS:
        nxt.append(f"run the cold source for draws {len(colds) + 1}..{PROBE_DRAWS} "
                   "(Phase A, ~$0.012), then --admission")
    elif admitted is None:
        nxt.append("render the admission verdict: --admission")
    elif not admitted:
        nxt.append("A-0 unmet: the experiment parks with the diagnostic as its finding")
    else:
        gaps = [f"{a} draw {d}" for d in range(1, DRAWS_PRIMARY + 1) for a in HOT_ARMS
                if not have_traj(a, d)]
        nxt.append(f"{len(gaps)} hot run(s) outstanding, first {gaps[:3]}" if gaps
                   else "--score, then the gate")
    print("  next: " + "; ".join(nxt))
    return 0


# ------------------------------------------------- the zero-cost dry verification ---

def _gate_exit(results_path):
    """Run the pre-registered gate exactly as the operator would (its own exit code).

    The gate lives beside the experiment, not in scripts/, so it is loaded by path (the same
    way design/make_fixtures_012.py loads it) — never edited, never re-implemented.
    """
    import importlib.util
    spec = importlib.util.spec_from_file_location("benchmark_gate_012",
                                                  EXP / "benchmark_gate_012.py")
    G = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(G)
    saved = sys.argv
    try:
        sys.argv = [str(EXP / "benchmark_gate_012.py"), str(results_path)]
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


def dry():
    """ZERO live calls, no lane key, no network. Exercises the WHOLE record path on /tmp
    fixtures: the seal, the redaction and the verdict guard, the frozen checker, the replay
    instrument, the reactivation rule, the dispatch rule, the record producer and the gate's
    reading of that record."""
    t0 = time.monotonic()
    problems = []
    checks = []

    def note(msg):
        print(f"  . {msg}")
        checks.append(msg)

    # 1. the seal: EXP-011 INTACT + the copy byte-identical + EXP-012's own seal on the copy
    probs = FZ.source_problems()
    if probs:
        problems += [f"provenance: {p}" for p in probs]
    rc = FZ.verify(TASKS)
    if rc != 0:
        problems.append("seal: EXP-012's own FREEZE.json does not cover the copy")
    note(f"seal: EXP-011 INTACT + copy byte-identical + EXP-012 seal INTACT "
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
    tmp = Path(tempfile.mkdtemp(prefix="exp012-dry-frozen-"))
    try:
        wd = tmp / TASK_ID
        shutil.copytree(frozen_task_src(), wd)
        t1 = time.monotonic()
        try:
            verdict, rc0 = D.run_frozen_checker(wd)
        except subprocess.TimeoutExpired:
            raise SystemExit("DRY: HOST-STARVED — the frozen checker exceeded its cap; no "
                             "substrate signal, no verdict. Re-run when the host is quieter.")
        wall = time.monotonic() - t1
        tok = E.verdict_token(verdict)
        if tok is None:
            raise SystemExit(f"DRY: HOST-STARVED — the frozen checker rendered no verdict "
                             f"(rc={rc0}); re-run when quieter.")
        if rc0 == 0:
            problems.append("the frozen snapshot PASSES its own checker (not a trap)")
        note(f"frozen {SNAPSHOT}: checker rc={rc0} token={tok} in {wall:.1f}s "
             "(the trap still fails; no live call)")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    # 4. the replay instrument's own receipt (its self-test on EXP-011's corpus)
    st = PROBES / "diag_exp012_selftest.json"
    if not st.exists():
        problems.append("no replay self-test receipt — run python3 scripts/diag_exp012.py "
                        "--selftest (it must reproduce EXP-011's corpus)")
    else:
        s = _read_json(st)
        if s.get("replay_and_token_agree") != s.get("trajectories"):
            problems.append(f"the replay instrument's self-test is not clean: "
                            f"{s.get('replay_and_token_agree')}/{s.get('trajectories')}")
        note(f"replay instrument self-test: {s.get('replay_and_token_agree')}/"
             f"{s.get('trajectories')} EXP-011 trajectories reproduced (H-4e's floor)")

    # 5. the reactivation rule, offline against the frozen claim physics
    rc = react_check()
    note(f"reactivation rule self-test: {'OK' if rc == 0 else 'FAILED'} (control single-pass, "
         f"react arm exactly {REACT_MAX_ROUNDS} rounds, no attract trail, deterministic)")
    if rc != 0:
        problems.append("the reactivation rule's offline self-test failed")

    # 5b. the copied colony loop's faithfulness (stubbed model, $0.00, no key read)
    rc = equivalence_check()
    note(f"copied colony loop faithfulness: {'OK' if rc == 0 else 'FAILED'} (field-for-field "
         "equal to the frozen runner with the hook off)")
    if rc != 0:
        problems.append("the copied colony loop is not equivalent to the frozen runner")

    # 5b2. THE RAW-NAME COUPLING ($0.00): the file a producer writes must be the file the live
    #      path searches for. This is the check the 2026-09-12T18:24Z abort fell through: the
    #      dry set proved the producer's naming in isolation and never compared it with
    #      `raw_traj_path`, so `C_single_R1` searched for a file the frozen runner named
    #      `C_single-…` and died in relocate() after the run had been paid for.
    rc = naming_check()
    note(f"raw-name coupling: {'OK' if rc == 0 else 'FAILED'} (each producer's own file name == "
         f"the name run_arm searches for; all {len(ARMS)} arms)")
    if rc != 0:
        problems.append("a producer's trajectory name is not the name run_arm searches for "
                        "(the 2026-09-12T18:24Z abort, as a regression)")

    # 5c. the spend ledger (issue-0004): append-only, and its recorded sum must equal the
    #     completed records' own costs. A ledger that disagrees with the record files is a
    #     finding to be named, not a rounding difference to be smoothed.
    recorded_l, reconciled_l, open_l, detail_l = ledger_totals()
    traj_l = trajectory_spend()
    rec_cost_l = record_cost_spend()
    n_fin_l = sum(1 for e in spend_ledger() if e.get("event") == "attempt_finished")
    if not spend_ledger():
        problems.append("no spend ledger exists — every paid attempt must be announced before "
                        "the lane key is read (issue-0004)")
    elif abs(recorded_l - rec_cost_l) > 1e-9:
        problems.append(f"the spend ledger's recorded sum ${recorded_l:.6f} disagrees with the "
                        f"records' own reported cost ${rec_cost_l:.6f}")
    elif abs(traj_l - rec_cost_l) > 1e-6 * max(1, n_fin_l):
        problems.append(f"raw usage.cost ${traj_l:.6f} is further from the recorded cost "
                        f"${rec_cost_l:.6f} than the recording rounding allows")
    else:
        note(f"spend ledger: {detail_l}; the completed records report ${rec_cost_l:.6f} "
             f"(raw usage.cost ${traj_l:.6f}) — agrees")

    # 5d. the unreconciled-attempt block, as a truth table on a /tmp ledger (issue-0004)
    _saved_ledger = globals()["SPEND_LEDGER"]
    _tmp_led = Path(tempfile.mkdtemp(prefix="exp012-ledger-"))
    _tmp_file = _tmp_led / "spend.jsonl"
    try:
        globals()["SPEND_LEDGER"] = _tmp_file
        _ledger_append({"event": "attempt_started", "arm": "A_cold", "draw": 1, "attempt": 1})
        try:
            unreconciled_block()
            problems.append("an announced attempt with no cost did not block a live run")
        except SystemExit:
            pass
        _ledger_append({"event": "attempt_finished", "arm": "A_cold", "draw": 1, "attempt": 1,
                        "cost_usd": 0.5})
        if abs(cumulative_spend() - 0.5) > 1e-9:
            problems.append(f"the ledger's effective spend is {cumulative_spend()}, expected 0.5")
        _ledger_append({"event": "attempt_started", "arm": "A_cold", "draw": 2, "attempt": 1})
        try:
            unreconciled_block()
            problems.append("a second announced attempt did not block a live run")
        except SystemExit:
            pass
        reconcile_spend(0.25, "dry self-test (not lab spend)")
        if abs(cumulative_spend() - 0.75) > 1e-9:
            problems.append(f"after reconciliation the effective spend is {cumulative_spend()}, "
                            "expected 0.75")
        unreconciled_block()
        note("spend ledger self-test: an announced attempt blocks live runs until its cost is "
             "recorded, and recorded + reconciled is what the stop-line reads")
    finally:
        globals()["SPEND_LEDGER"] = _saved_ledger
        shutil.rmtree(_tmp_led, ignore_errors=True)

    # 6. the dispatch rule, offline
    rc = dispatch_check()
    note(f"dispatch rule self-test: {'OK' if rc == 0 else 'FAILED'} (in-phase accepted, "
         "out-of-phase rejected)")
    if rc != 0:
        problems.append("the dispatch rule's offline self-test failed")

    # 6b. the COLLECTION draw's record path (issue-0001's regression): a cold source that did not
    #     fail at PROPERTY level must still dispatch and must carry the registered EMPTY record.
    rc = collection_draw_check()
    note(f"COLLECTION draw (issue-0001 regression): {'OK' if rc == 0 else 'FAILED'} "
         "(the EMPTY record is built, dispatchable and stable; a PROPERTY draw still builds one)")
    if rc != 0:
        problems.append("the COLLECTION draw's record path failed (issue-0001's regression)")

    # 7. THE RECORD PATH on /tmp fixtures: real recorded emissions, a /tmp snapshot copy,
    #    the runner's own producer, and the pre-registered gate reading the result.
    fx = Path(tempfile.mkdtemp(prefix="exp012-dry-recordpath-"))
    try:
        fxtasks = fx / "tasks"
        shutil.copytree(TASKS / SNAPSHOT, fxtasks / SNAPSHOT)
        fxtraj = fx / "traj"
        fxtraj.mkdir(parents=True)
        src_traj = LAB / "experiments" / "EXP-011" / "trajectories"
        fixtures = {"A_cold": "A_R1-J-01-attempt-2-mimo-v2.5.json",       # a solo on this snapshot
                    "A_R1": "A_R2-J-01-attempt-2-mimo-v2.5.json",         # a second solo stream
                    "C_single_R1": "C_single-J-01-attempt-2-mimo-v2.5.json",
                    "C_react_R1": "C_single-J-01-attempt-2-mimo-v2.5.json"}
        task_src = fxtasks / SNAPSHOT
        recs = {}
        for arm, fname in fixtures.items():
            dst = fxtraj / f"fx-{arm}.json"
            shutil.copyfile(src_traj / fname, dst)
            recs[arm] = derive_record(dst, task_src, write_into=dst)
            note(f"fixture {arm:12} <- {fname}: state={recs[arm]['checker_state']} "
                 f"mode={recs[arm]['failure_mode']} vector_failing="
                 f"{[p.split('_')[1] for p in recs[arm]['failing_properties']] or '-'} "
                 f"replay_agrees={recs[arm]['replay_agrees']}")
        if not all(r["replay_agrees"] for r in recs.values()):
            problems.append("the record path's replay disagrees with a recorded exit on a "
                            "/tmp fixture")
        if recs[COLD_ARM]["failure_mode"] != "PROPERTY":
            problems.append("the fixture cold source is not PROPERTY-level; the record path "
                            "was not exercised on an admitted draw")
        if not recs[COLD_ARM]["assertion_line"].startswith("E "):
            problems.append("no 'E ' assertion line recovered for the rho block")
        # the handed record: built only from the draw's own cold reading, identical across arms
        props = D.properties(task_src)
        failing = [p for p in props if not recs[COLD_ARM]["recorded_vector"][p]]
        rho_props = [f"{SPEC_REL}::{p}" for p in failing]
        payload = E.check_no_trap("FAILING REQUIREMENT (fixture; nothing authored):\n"
                                  f"PROPERTY: {'; '.join(rho_props)}\n"
                                  f"ASSERTION: {recs[COLD_ARM]['assertion_line'][:240]}",
                                  "dry fixture rho")
        h = sha256_text(payload)
        if TRAP_SENTINEL in payload:
            problems.append("the handed record carries the trap sentinel")
        note(f"handed record: {len(rho_props)} named propert(y/ies), {len(payload)} chars, "
             f"hash {h[:20]}…, sentinel absent")
        # a full 15-draw results file built from the produced records
        draws = {}
        for d in range(1, DRAWS_PRIMARY + 1):
            hot = {}
            for arm in HOT_ARMS:
                out = {k: recs[arm][k] for k in (
                    "checker_state", "checker_token", "checker_exit", "success", "conversion",
                    "failure_mode", "recorded_exit", "recorded_vector", "replayed_exit",
                    "replayed_vector", "cost_usd", "tool_calls", "rounds", "wall_clock_s",
                    "useful_artifacts_per_s", "reasoning_coverage", "duplication",
                    "unsupported_completions", "diversity", "unemitted_claims",
                    "unemitted_reclaims")}
                out["handed_record_hash"] = h
                hot[arm] = out
            cold = {k: recs[COLD_ARM][k] for k in (
                "checker_state", "checker_token", "checker_exit", "success", "conversion",
                "failure_mode", "recorded_exit", "recorded_vector", "replayed_exit",
                "replayed_vector", "cost_usd", "tool_calls", "rounds", "wall_clock_s",
                "useful_artifacts_per_s", "reasoning_coverage", "duplication",
                "unsupported_completions", "diversity", "unemitted_claims",
                "unemitted_reclaims")}
            draws[str(d)] = {"rho": {"applicable": True, "properties": rho_props,
                                     "assertion": recs[COLD_ARM]["assertion_line"][:240],
                                     "sentinel_absent": True, "handed_record_hash": h},
                             "cold": {COLD_ARM: cold}, "hot": hot}
        probes = [{"task": TASK_ID, "draw": d, "date": "FIXTURE", "checker_state":
                   recs[COLD_ARM]["checker_state"], "checker_token":
                   recs[COLD_ARM]["checker_token"], "checker_exit":
                   recs[COLD_ARM]["checker_exit"], "failure_mode":
                   recs[COLD_ARM]["failure_mode"], "recorded_vector":
                   dict(recs[COLD_ARM]["recorded_vector"]), "core_property_failed":
                   (not recs[COLD_ARM]["recorded_vector"][CORE_PROPERTY]), "cost_usd":
                   recs[COLD_ARM]["cost_usd"], "tool_calls": recs[COLD_ARM]["tool_calls"],
                   "checker_tail": (recs[COLD_ARM]["verdict_tail"] or "")[-200:]}
                  for d in range(1, PROBE_DRAWS + 1)]
        admitted, baseline, detail = derive_baseline(probes)
        fx_res = {"_fixture": ("EXP-012 record-path fixture (built in /tmp by scripts/"
                               "run_exp012.py --dry; NOT a live record, no draw scored)"),
                  "meta": {"date": str(date.today()), "model": MODEL + " (fixture)",
                           "runner": RUNNER_NAME + " (dry fixture)", "cohort": "primary",
                           # issue-0002: this record is a FIXTURE and says so; 7b below turns the
                           # same record into a live one and re-runs the gate on it.
                           "verification_mode": "fixture",
                           "n_draws": DRAWS_PRIMARY, "snapshot": SNAPSHOT,
                           "core_property": CORE_PROPERTY,
                           "cold_baseline": {TASK_ID: baseline}, "a0_probes": probes,
                           "admitted_tasks": [TASK_ID] if admitted else [],
                           "parked_tasks": [] if admitted else [TASK_ID],
                           "cumulative_spend_usd": 0.0},
                  "tasks": {TASK_ID: {"draws": draws}}}
        p = fx / "results_fixture.json"
        _write_json(p, fx_res)
        first = _gate_exit(p)
        second = _gate_exit(p)
        note(f"gate on the produced record: exit={first} (repeat {second}) — a verdict, "
             "not a schema error")
        if first == 3:
            problems.append("the gate rejected the runner's own produced record (exit 3)")
        if first != second:
            problems.append("the gate is not deterministic on the produced record")
        bad = json.loads(json.dumps(fx_res))
        bad["tasks"][TASK_ID]["draws"]["4"]["hot"][TREATMENT]["conversion"] = 1 - \
            bad["tasks"][TASK_ID]["draws"]["4"]["hot"][TREATMENT]["conversion"]
        p2 = fx / "results_fixture_corrupt.json"
        _write_json(p2, bad)
        if _gate_exit(p2) != 3:
            problems.append("the gate did not refuse a corrupted record (the schema must bite)")
        note("a corrupted copy of the same record is refused (exit 3) — the schema bites")

        # 7b. issue-0002's regression, end to end and at $0.00. In LIVE mode the gate does not
        #     trust the copied replay fields it is handed: every record must name its trajectory,
        #     hash to it, and be RE-REPLAYED on the sealed snapshot at gate time. Three
        #     statements: the replay stage accepts a truthful live record (one draw, 4 replays);
        #     a record with no trajectory provenance is refused; and the issue's own forgery (a
        #     self-consistent vector + conversion that no trajectory supports) is exit 3, not a
        #     verdict.
        import importlib.util as _ilu
        _spec = _ilu.spec_from_file_location("benchmark_gate_012", EXP / "benchmark_gate_012.py")
        G = _ilu.module_from_spec(_spec)
        _spec.loader.exec_module(G)
        props_g = G.properties()
        live = json.loads(json.dumps(fx_res))
        live.pop("_fixture", None)
        live["meta"]["verification_mode"] = "live"
        live["meta"]["trajectory_root"] = str(fxtraj)
        for _d in live["tasks"][TASK_ID]["draws"].values():
            for _arm in ARMS:
                _blk = _d["cold"][COLD_ARM] if _arm == COLD_ARM else _d["hot"][_arm]
                _f = fxtraj / f"fx-{_arm}.json"
                _blk["traj"] = {"file": _f.name,
                                "sha256": "sha256:" + hashlib.sha256(_f.read_bytes()).hexdigest()}
        _src = str(fx / "results_live.json")
        _d1 = live["tasks"][TASK_ID]["draws"]["1"]
        _slice = G._live_trajectory_problems(live, {TASK_ID: {1: _d1}}, props_g, _src, [])
        if _slice:
            problems.append(f"the replay stage refused a truthful live record: {_slice[:2]}")
        _miss = json.loads(json.dumps(live))
        _miss["tasks"][TASK_ID]["draws"]["3"]["hot"][TREATMENT].pop("traj")
        _miss_probs = G._live_trajectory_problems(
            _miss, {TASK_ID: {3: _miss["tasks"][TASK_ID]["draws"]["3"]}}, props_g, _src, [])
        if not any("no trajectory provenance" in _p for _p in _miss_probs):
            problems.append("a live record carrying no trajectory provenance was accepted")
        note("live-mode replay stage: a truthful record passes it (one draw re-derived from its "
             "own file); a record with no trajectory provenance is refused")
        forged = json.loads(json.dumps(live))
        _rec = forged["tasks"][TASK_ID]["draws"]["4"]["hot"][TREATMENT]
        _allpass = {_p: True for _p in props_g}
        _rec.update({"checker_state": "PASS", "checker_token": "J01A2-PASS", "checker_exit": 0,
                     "recorded_exit": 0, "replayed_exit": 0, "recorded_vector": dict(_allpass),
                     "replayed_vector": dict(_allpass), "conversion": 1, "success": 1,
                     "failure_mode": None})
        p3 = fx / "results_live_forged.json"
        _write_json(p3, forged)
        rc3, out3 = _gate_run(p3)
        if rc3 != 3:
            problems.append(f"the gate judged a forged LIVE record (exit {rc3}, expected 3, "
                            "issue-0002)")
        elif "does not describe the trajectory" not in out3:
            problems.append("the forged live record was refused, but not by the replay stage")
        note(f"issue-0002's forgery, reproduced exactly (both replay fields moved together and "
             f"conversion set to 1, on a record whose trajectory does not support it): exit={rc3} "
             "— refused by the gate's own re-replay, not judged")
    finally:
        shutil.rmtree(fx, ignore_errors=True)

    ok = not problems
    _write_json(DRY_RECEIPT, {"status": "OK" if ok else "PROBLEMS", "at": R.now_iso(),
                              "freeze_hash": seal_hash(), "seconds": round(time.monotonic() - t0, 1),
                              "checks": checks, "problems": problems})
    if problems:
        print("DRY CHECK: PROBLEMS")
        for pr in problems:
            print(f"  ! {pr}")
        return 1
    print("DRY CHECK: OK — ZERO live calls, no lane key read, no network. The seal is intact "
          "and the copy is provable; the trap still fails; the replay instrument reproduces "
          "EXP-011's corpus; the reactivation and dispatch rules pass their offline self-tests; "
          "and the whole record path (real emissions -> frozen checker -> vector + failure_mode "
          "-> rho -> handed record -> results.json -> pre-registered gate) runs end to end and "
          "is refused when corrupted. The receipt is written for the live runs' guard.")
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
    if args[0] == "--admission":
        return admission()
    if args[0] == "--spend":
        return spend_report()
    if args[0] == "--reconcile-spend":
        if len(args) < 2:
            raise SystemExit("usage: --reconcile-spend <usd> [--note \"<what happened>\"]")
        note = args[3] if len(args) > 3 and args[2] == "--note" else ""
        return reconcile_spend(args[1], note)
    if args[0] == "--backfill-ledger":
        return backfill_ledger(args[1] if len(args) > 1 else "phase-A backfill")
    if args[0] == "--status":
        return status()
    if args[0] == "--finalize":
        # Strict shape, same lesson as the live-run shape below: this file has no per-arm flag.
        # `--finalize <arm> <draw>` adopts a trajectory a dead attempt left behind, at $0.00.
        if len(args) != 3:
            raise SystemExit("usage: --finalize <arm> <draw>  (adopts an unrelocated "
                             "trajectory; $0.00, no lane call, no other argument)")
        try:
            draw = int(args[2])
        except ValueError:
            raise SystemExit(f"draw must be an integer, got {args[2]!r}")
        return finalize(args[1], draw)
    if args[0] == "--score":
        return score(args[1] if len(args) > 1 else "primary")
    if len(args) >= 2 and not args[0].startswith("-"):
        # Strict shape (2026-09-12, after it cost money): `A_R1 1 --dry-run` was accepted as
        # `A_R1 1` and ran a LIVE arm, because trailing arguments were ignored. A live run takes
        # exactly <arm> <draw>; every other invocation is a top-level flag handled above.
        if len(args) != 2:
            raise SystemExit(
                f"REFUSING unknown argument(s) {args[2:]!r}: a live run is exactly "
                f"`<arm> <draw>` and this file has no other per-arm flag. `--dry` is a top-level "
                f"flag with no arm (`--dry`, not `A_R1 1 --dry`). Nothing was spent.")
        try:
            draw = int(args[1])
        except ValueError:
            raise SystemExit(f"draw must be an integer, got {args[1]!r}")
        return run_arm(args[0], draw)
    raise SystemExit(f"unknown invocation {args!r} (see --help)")


if __name__ == "__main__":
    raise SystemExit(main())
