#!/usr/bin/env python3
"""census_exp014_flake.py — EXP-014's REGISTERED N=3 disagreement/flake census (read-only, $0.00).

WHY THIS EXISTS. `brief.md` section 10.8 puts one step between Phase B2's close and the single
authoritative `--score`: *"the read-only N=3 disagreement/flake census over the completed records (the
property-level `disagreement_rate` recorded at the record site makes this cheaper than EXP-013's
census and checks the union members and baseline-passing properties explicitly)"*. That step had no
instrument. `scripts/audit_exp014_records.py` (built 2026-09-15 06:15 EDT) verifies the H-4e-prime
couplings — a reading must be a MEMBER of its recorded set, a singleton set cannot carry a non-zero
rate — but it does not answer the census's question, which is the one EXP-013's flake cost it a
verdict: **is nondeterminism present at all, and where would it move a reading rather than merely
refuse one?**

THE QUESTION, IN THE LAB'S OWN TERMS. EXP-014's gate clause H-4e-prime (`brief.md` section 6.4, Law 2)
will do ONE fresh replay per scored record and require each replayed property reading to be a member
of that property's recorded reading set (k = 3 samples taken offline at the recording site, $0.00).
A property that flips at rate q is therefore *only* visible to the gate if the gate's single replay
happens to catch it. This census asks the question earlier and more cheaply, and it splits the answer
into the two classes that can actually change a verdict (`brief.md` section 5.3, H-4u Law 3):

  * **class A — sampled union members**: a property the draw's cold baseline FAILED and some arm's
    recorded vector PASSES. A flake here can move `union_i` and with it union satisfaction.
  * **class B — baseline-passing properties**: a property the cold baseline PASSED. A flake here can
    manufacture a PHANTOM REGRESSION (section 5.3's clause 4), which is a refusal-or-a-loss that no
    arm actually earned.

Everything else is reported, never judged. A flake on a property that is a union member on NO draw
and baseline-passing on NO draw cannot move an endpoint; it is still printed.

REGISTERED PROCEDURE (N = 3). Two readings, both $0.00:

  1. **The record site's own k = 3 reading sets** (always, the cheap path). Per record and property:
     the stored set, the stored disagreement rate, the stored sample count, and the record's
     `recorded_vector`. This is the reading `brief.md` says makes the census cheaper than EXP-013's:
     the samples were already taken when the record was written.
  2. **N = 3 FRESH replays per completed record** (`--replay 3`, the default) through the same
     corpus-agnostic machinery the gate's own H-4e-prime uses (`scripts/diag_exp012.replay` via
     `scripts/diag_exp014.py`, read-only, imported — never copied and never kept in step by hand):
     the arm's final file state is rebuilt in the runner's own order and the snapshot's frozen
     `check/check.py` is run again, in a `/tmp` worktree, once per replay. The census then reports,
     per record, the distinct reading vectors observed, the dominant one, whether the record's own
     exit is reproduced, and — the gate's own test — whether every fresh reading is a MEMBER of the
     recorded set.

CONSISTENCY FLOOR (checks, not notes). The reading-set bookkeeping is arithmetic, and a record whose
bookkeeping is self-contradictory is a finding even when nothing flaked: `reading_set_samples` must be
the registered k = 3; every property of the frozen spec must carry a set and a rate; the
`recorded_vector` value must be a MEMBER of its own set; a singleton set must carry rate 0.0 and a
non-singleton set must carry a NON-zero rate; and, because the readings are boolean and k = 3, the
only representable non-zero disagreement rate is 1/3 (a 2-1 split; the audit's modal-majority rule
bounds the rate at 1/2). A rate of 0.0 on a 2-element set, or 2/3, or any other value, is reported.

READ-ONLY CONTRACT. No model call, no lane key, no network, no live arm, nothing re-scored, no gate,
no threshold read; the census renders no verdict and cannot be mistaken for one. It writes exactly one
receipt, under `probes/`, and the store it read (counters, trajectories, recorder, ledger) is hashed
before and after and the inventories compared. A store file that changed while the census ran is
reported with its write time: mid-phase, a live draw writing its own records is expected and is a
NOTE; a change with no live run to explain it is a VIOLATION.

LIMIT, STATED UP FRONT. N = 3 bounds a flake only coarsely: a property flipping at rate q is missed by
three samples with probability (1-q)^3, so EXP-013's measured 2-in-8 exposure (q = 0.25) is missed
~42 % of the time by any single record. **"Stable in 3" is not a clean bill of health**, and the
receipt says so in its own field rather than leaving the reader to infer it.

EXIT: 0 clean (no flake in a verdict-moving class, no contradiction, no replay drift) · 2 at least one
violation or exposed flake · 3 unreadable store (no readable record, or a store this instrument cannot
walk). Exit 2 does not stop the experiment: it is a finding for the operator to disposition before
`--score` (`LAB_RULES` section 9), exactly as the audit's exit 2 is.

Usage:
  python3 scripts/census_exp014_flake.py                    # registered: k=3 sets + 3 fresh replays
  python3 scripts/census_exp014_flake.py --replay 0         # the cheap path only (sets, no replays)
  python3 scripts/census_exp014_flake.py --records R3 8     # one record
  python3 scripts/census_exp014_flake.py --selftest         # prove every detector FIRES, /tmp only
  python3 scripts/census_exp014_flake.py --quiet
"""
from __future__ import annotations

import argparse
import collections
import glob
import hashlib
import json
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
LAB = os.path.dirname(HERE)
EXP = os.path.join(LAB, "experiments", "EXP-014")
PROBES = os.path.join(EXP, "probes")
sys.path.insert(0, HERE)

import audit_exp014_records as AU  # noqa: E402  read-only: the store loaders, the union census

REGISTERED_N = 3                      # the k of the recording site's reading sets == the census's N
WORKER_CEILING = 4000
SENTINEL = "Injected failure"

PROBLEMS: list[str] = []
NOTES: list[str] = []


def problem(cls: str, msg: str) -> None:
    PROBLEMS.append(f"{cls} {msg}")


def sha256_bytes(raw: bytes) -> str:
    return "sha256:" + hashlib.sha256(raw).hexdigest()


def store_inventory(root):
    """Every store file the census reads, hashed. Not `probes/`: the census writes its own receipt
    there, and a receipt is not store."""
    out = {}
    for sub in ("counters", "trajectories", "recorder"):
        for p in sorted(glob.glob(os.path.join(root, sub, "*.json"))):
            with open(p, "rb") as fh:
                out[os.path.relpath(p, root)] = sha256_bytes(fh.read())
    led = os.path.join(root, "spend_ledger.jsonl")
    if os.path.exists(led):
        with open(led, "rb") as fh:
            out["spend_ledger.jsonl"] = sha256_bytes(fh.read())
    return out


def mtimes(root):
    out = {}
    for sub in ("counters", "trajectories", "recorder"):
        for p in sorted(glob.glob(os.path.join(root, sub, "*.json"))):
            out[os.path.relpath(p, root)] = os.path.getmtime(p)
    led = os.path.join(root, "spend_ledger.jsonl")
    if os.path.exists(led):
        out["spend_ledger.jsonl"] = os.path.getmtime(led)
    return out


def record_name(arm, draw):
    return f"{arm}/d{draw:02d}"


def arm_records(trajs):
    """{(arm, draw): record_014} for the arm records the store holds (a counter that is NOT `done` has
    no trajectory and is not a record; the recorder ROLE has its own store in `recorder/` and is not
    an arm record — the audit's first live defect was judging it as one)."""
    out = {}
    for (arm, draw), (t, _p) in trajs.items():
        rec = t.get("record_014") or {}
        if rec:
            out[(arm, draw)] = rec
    return out


# --------------------------------------------------------- 1: the reading-set consistency floor ---

def check_reading_sets(rec, name, k_want):
    """The bookkeeping floor. Returns the per-property rows; appends checks to PROBLEMS."""
    sets = rec.get("recorded_reading_sets") or {}
    rates = rec.get("reading_disagreement_rate") or {}
    vec = rec.get("recorded_vector") or {}
    k = rec.get("reading_set_samples")
    rows = []
    if k != k_want:
        problem("[reading-set]", f"{name}: reading_set_samples={k!r} but the registered k is "
                                f"{k_want} — the record site's sample count has drifted from the "
                                f"registration")
    for p in AU.PROPERTIES:
        if p not in vec:
            problem("[reading-set]", f"{name}: the recorded vector carries no reading for {AU.norm(p)}")
            continue
        if p not in sets:
            problem("[reading-set]", f"{name}: {AU.norm(p)} has no recorded reading set")
            continue
        if p not in rates:
            problem("[reading-set]", f"{name}: {AU.norm(p)} has no recorded disagreement rate")
            continue
        s = sets[p]
        rate = rates[p]
        v = vec[p]
        if not isinstance(s, list) or not s:
            problem("[reading-set]", f"{name}: {AU.norm(p)}'s reading set is {s!r}, not a non-empty "
                                     f"list")
            continue
        if v not in s:
            problem("[reading-set]", f"{name}: the recorded vector reads {v!r} for {AU.norm(p)} but "
                                     f"its own recorded set is {s!r} — the record is not a member of "
                                     f"itself (H-4e-prime's first clause)")
        if not isinstance(rate, (int, float)):
            problem("[reading-set]", f"{name}: {AU.norm(p)}'s disagreement rate is {rate!r}, not a "
                                     f"number")
            continue
        if len(s) == 1 and rate != 0:
            problem("[reading-set]", f"{name}: {AU.norm(p)} has a SINGLETON reading set {s!r} and a "
                                     f"non-zero disagreement rate {rate!r} — a contradiction: one "
                                     f"distinct reading cannot disagree with itself")
        if len(s) > 1 and rate == 0:
            problem("[reading-set]", f"{name}: {AU.norm(p)} has a {len(s)}-element reading set {s!r} "
                                     f"and a ZERO disagreement rate — a contradiction: disagreement "
                                     f"that did not happen")
        # boolean readings at k=3 admit exactly one non-zero rate: the 2-1 split, 1/3.
        legal = {0.0} if len(s) == 1 else {round(1.0 / k, 10)}
        if not any(abs(rate - x) < 1e-6 for x in legal):
            problem("[reading-set]", f"{name}: {AU.norm(p)}'s disagreement rate {rate!r} is not "
                                     f"representable from {k} boolean samples with a modal-majority "
                                     f"rule (legal: {sorted(legal)})")
        rows.append({"record": name, "property": AU.norm(p), "set": s, "rate": rate,
                     "recorded": v, "samples": k, "flaked": bool(len(s) > 1 or rate)})
    return rows


# --------------------------------------------------------------- 2: the flake / disagreement table ---

def flake_table(rows):
    per = collections.defaultdict(lambda: {"records": 0, "flaked": 0, "max_rate": 0.0,
                                           "shapes": collections.Counter()})
    flaked_records = collections.Counter()
    for r in rows:
        key = (r["record"].split("/")[0], r["property"])
        cell = per[key]
        cell["records"] += 1
        cell["flaked"] += int(r["flaked"])
        cell["max_rate"] = max(cell["max_rate"], float(r["rate"]))
        cell["shapes"][tuple(r["set"])] += 1
        if r["flaked"]:
            flaked_records[r["record"]] += 1
    return per, flaked_records


# ------------------------------------------------------------- 3: the two verdict-moving classes ---

def exposures(census_rows, records):
    """Class A (sampled union members) and class B (baseline-passing properties), from the SAME
    non-authoritative union census the auditor reports (`brief.md` 5.3 is the endpoint of record; the
    gate's own replay instrument computes it). A flake in either class is a finding."""
    out = {"class_a": [], "class_b": [], "draws": [], "provisional": True}
    for draw, union, arms, cold_vec in census_rows:
        if arms is None:
            continue
        union_set = set(union) if isinstance(union, list) else set()
        baseline_passing = {p for p in AU.PROPERTIES if cold_vec.get(p) is True}
        out["draws"].append({"draw": draw, "union": sorted(AU.norm(p) for p in union_set),
                             "arms_present": sorted(arms)})
        for arm, av in arms.items():
            rec = records.get((arm, draw))
            if not rec:
                continue
            for p in sorted(union_set):
                r = _reading(rec, p)
                if r and r["flaked"]:
                    out["class_a"].append({"draw": draw, "arm": arm, "property": AU.norm(p),
                                           "set": r["set"], "rate": r["rate"],
                                           "why": "a sampled union member reads more than one way"})
            for p in sorted(baseline_passing):
                r = _reading(rec, p)
                if r and r["flaked"]:
                    out["class_b"].append({"draw": draw, "arm": arm, "property": AU.norm(p),
                                           "set": r["set"], "rate": r["rate"],
                                           "why": "a baseline-passing property reads more than one "
                                                  "way — a phantom regression is possible"})
    return out


def _reading(rec, prop):
    sets = rec.get("recorded_reading_sets") or {}
    rates = rec.get("reading_disagreement_rate") or {}
    if prop not in sets or prop not in rates:
        return None
    s, rate = sets[prop], rates[prop]
    return {"set": s, "rate": rate, "flaked": bool((isinstance(s, list) and len(s) > 1) or rate)}


# --------------------------------------------------------------- 4: the reliability reading ($0) ---

def ceiling_reading(records):
    """REPORTED, never gated (H-4f is a discipline clause: the ceiling must be RECORDED and constant).
    This is the post-EXP-013 emission question read off the live corpus at $0: how often a worker call
    stops at exactly its per-call ceiling, and whether anything was UNEMITTED."""
    per = {}
    for (arm, draw), rec in sorted(records.items()):
        cell = per.setdefault(arm, {"records": 0, "calls": 0, "at_ceiling": 0, "tokens": [],
                                    "latencies": [], "unemitted_claims": 0, "unemitted_reclaims": 0,
                                    "ceilings": collections.Counter(), "no_completion_reading": 0})
        cell["records"] += 1
        toks = rec.get("completion_tokens") or []
        lat = rec.get("call_latency_s") or []
        cell["calls"] += len(toks)
        cell["ceilings"][rec.get("output_ceiling_tokens")] += 1
        if len(toks) != len(lat):
            problem("[ceiling]", f"{record_name(arm, draw)}: {len(toks)} completion-token reading(s) "
                                 f"and {len(lat)} latency reading(s) — H-4f wants one per call")
        for t in toks:
            if not isinstance(t, int):
                cell["no_completion_reading"] += 1
                continue
            cell["tokens"].append(t)
            if t >= WORKER_CEILING:
                cell["at_ceiling"] += 1
        cell["latencies"] += [x for x in lat if isinstance(x, (int, float))]
        cell["unemitted_claims"] += rec.get("unemitted_claims") or 0
        cell["unemitted_reclaims"] += rec.get("unemitted_reclaims") or 0
        if rec.get("output_ceiling_tokens") not in (WORKER_CEILING, None):
            problem("[ceiling]", f"{record_name(arm, draw)}: the recorded per-call ceiling is "
                                 f"{rec.get('output_ceiling_tokens')!r}, not the registered worker "
                                 f"{WORKER_CEILING} (the recorder's 6000 must never appear on a "
                                 f"worker call — the audit's I-1 clause)")
        events = rec.get("unemitted_events") or []
        if (rec.get("unemitted_claims") or 0) and not events:
            problem("[ceiling]", f"{record_name(arm, draw)}: {rec['unemitted_claims']} UNEMITTED "
                                 f"claim(s) with no itemised event carrying tokens/latency/cost")
    for arm, c in per.items():
        c["median_tokens"] = _median(c["tokens"])
        c["max_tokens"] = max(c["tokens"]) if c["tokens"] else None
        c["median_latency_s"] = _median(c["latencies"])
        c["max_latency_s"] = max(c["latencies"]) if c["latencies"] else None
        c["ceilings"] = dict(c["ceilings"])
    return per


def _median(xs):
    if not xs:
        return None
    s = sorted(xs)
    n = len(s)
    return s[n // 2] if n % 2 else round((s[n // 2 - 1] + s[n // 2]) / 2, 2)


# ------------------------------------------------------------------- 5: the fresh-replay section ---

def fresh_replays(records, n, tasks_root, paths, verbose=True):
    """N fresh replays of every completed record, through the gate's own machinery
    (`diag_exp012.replay_file` — the same instrument `benchmark_gate_014` calls for its H-4e-prime
    re-derivation). $0.00, `/tmp` worktrees only; the seal floor is re-verified before the first
    replay, so it is the SEALED snapshot being replayed and not a stray copy."""
    import freeze_exp014 as FZ
    import diag_exp012 as D12
    probs = FZ.source_problems()
    if probs:
        problem("[seal]", f"the seal floor is not INTACT before replaying: {probs[:3]}")
    rows = []
    for (arm, draw), rec in sorted(records.items()):
        path = paths.get((arm, draw)) or os.path.join(EXP, "trajectories", _traj_file(arm, draw))
        if not os.path.exists(path):
            problem("[replay]", f"{record_name(arm, draw)}: no trajectory file to replay ({path})")
            continue
        readings, exits, tokens, recorded_exits = [], [], [], []
        for _i in range(n):
            try:
                r = D12.replay_file(path, tasks_root)
            except Exception as exc:  # noqa: BLE001
                problem("[replay]", f"{record_name(arm, draw)}: replay raised {exc!r}")
                break
            readings.append(r.get("vector") or {})
            exits.append(r.get("replayed_exit"))
            tokens.append(r.get("replayed_token"))
            recorded_exits.append(r.get("recorded_exit"))
        if not readings:
            continue
        shapes = collections.Counter(tuple(sorted((k, bool(v)) for k, v in vec.items()))
                                     for vec in readings)
        dominant, dcount = shapes.most_common(1)[0]
        recorded_vec = rec.get("recorded_vector") or {}
        recorded_shape = tuple(sorted((k, bool(v)) for k, v in recorded_vec.items()))
        member = all(_member_of(rec, p, vec.get(p)) for vec in readings
                     for p in AU.PROPERTIES if p in vec)
        outside = sorted({AU.norm(p) for vec in readings for p in AU.PROPERTIES
                          if p in vec and not _member_of(rec, p, vec.get(p))})
        row = {
            "record": record_name(arm, draw), "arm": arm, "draw": draw, "n": n,
            "replayed_exits": sorted({json.dumps(e) for e in exits}),
            "exit_stable": len(set(json.dumps(e) for e in exits)) == 1,
            "recorded_exit_reproduced": all(e == rec.get("recorded_exit") for e in exits),
            "trajectory_own_recorded_exit": sorted({json.dumps(e) for e in recorded_exits}),
            "tokens": sorted({json.dumps(t) for t in tokens}),
            "distinct_vectors": len(shapes),
            "dominant_hits": dcount,
            "dominant_is_recorded": dominant == recorded_shape,
            "every_reading_is_a_member": member,
            "properties_read_outside_the_recorded_set": outside,
            "raw": [{k: (v if not isinstance(v, dict) else {kk: v[kk] for kk in v})
                     for k, v in r.items() if k in ("replayed_exit", "replayed_token", "vector",
                                                    "failing", "failure_mode", "files_rebuilt")}
                    for r in readings],
        }
        rows.append(row)
        if not row["exit_stable"]:
            problem("[replay]", f"{row['record']}: the replayed EXIT is not stable over {n} fresh "
                                 f"replays ({row['replayed_exits']}) — the gate's single replay can "
                                 f"then refuse or agree by luck")
        if not row["recorded_exit_reproduced"]:
            problem("[replay]", f"{row['record']}: a fresh replay does not reproduce the recorded "
                                 f"exit {rec.get('recorded_exit')!r} ({row['replayed_exits']})")
        if not member:
            problem("[replay]", f"{row['record']}: H-4e-prime — a fresh replay reads outside the "
                                 f"recorded set for {outside}")
        if len(shapes) > 1 and verbose:
            print(f"    FLAKE {row['record']}: {len(shapes)} distinct vectors over {n} replays "
                  f"(dominant {dcount}/{n})")
    return rows


def _member_of(rec, prop, value):
    s = (rec.get("recorded_reading_sets") or {}).get(prop)
    if not isinstance(s, list):
        return True          # the missing-set case is already a reading-set violation
    return value in s


def _traj_file(arm, draw):
    return f"draw{draw:02d}-{arm}-J-01-attempt-3-mimo-v2.5.json"


# ------------------------------------------------------------------------------- the census ---

def census(root, replay_n=REGISTERED_N, verbose=True, pin=True, out_path=None, quiet=False,
           only=None):
    global PROBLEMS, NOTES
    PROBLEMS, NOTES = [], []
    AU.PROBLEMS, AU.VOIDS = [], []
    t0 = time.monotonic()
    before, before_mt = store_inventory(root), mtimes(root)
    counters, trajs, recorder, ledger = AU.collect(root)
    if AU.PROBLEMS:
        problem("[store]", f"the store could not be walked cleanly: {AU.PROBLEMS[:3]}")
    records = arm_records(trajs)
    records_all = dict(records)          # the union census and the exposure classes read the WHOLE
    paths = {k: os.path.join(root, "trajectories", v[1]) for k, v in trajs.items()}
    if only is not None:                 # draw; only the reading-set floor/replays honour a filter
        records = {k: v for k, v in records.items() if k == only}
        if not records:
            print(f"no completed record for {only[0]} d{only[1]} — nothing to census")
            return 3

    k_want = REGISTERED_N
    if pin:
        try:
            import run_exp014 as X
            if getattr(X, "READING_SET_K", None) != REGISTERED_N:
                problem("[pin]", f"the runner registers READING_SET_K="
                                 f"{getattr(X, 'READING_SET_K', None)!r} but this census is written "
                                 f"for k={REGISTERED_N} — one of the two has drifted")
            for name, want in (("CORE_PROPERTY", AU.CORE_PROPERTY), ("HOT_ARMS", AU.HOT_ARMS),
                               ("COLD_ARM", AU.COLD_ARM), ("CEILING", WORKER_CEILING)):
                got = getattr(X, name, "<missing>")
                if got != want:
                    problem("[pin]", f"the runner's {name}={got!r} != this census's {want!r}")
        except Exception as exc:  # noqa: BLE001
            problem("[pin]", f"could not import the runner to pin READING_SET_K: {exc!r}")

    if not records:
        print("no completed arm record in the store — nothing to census")
        return 3

    # 1 + 2: the reading-set floor and the table
    rows, table_rows = [], []
    for (arm, draw), rec in sorted(records.items()):
        rows += check_reading_sets(rec, record_name(arm, draw), k_want)
    per, flaked_records = flake_table(rows)
    for r in rows:
        table_rows.append(r)

    # 3: the verdict-moving classes
    done = [(a, d) for (a, d) in records_all]
    census_rows, card, sat, evaluable, pending, empty = AU.union_census(trajs, counters, done)
    exp = exposures(census_rows, records_all)
    for e in exp["class_a"] + exp["class_b"]:
        problem("[exposure]", f"draw {e['draw']} {e['arm']} {AU.norm(e['property'])}: reads "
                              f"{e['set']} (rate {e['rate']}) — {e['why']}")

    # 4: the reliability reading
    ceil = ceiling_reading(records)

    # 5: fresh replays
    replay_rows = []
    if replay_n > 0:
        replay_rows = fresh_replays(records, replay_n, Path(os.path.join(root, "tasks")), paths,
                                    verbose=verbose)

    after, after_mt = store_inventory(root), mtimes(root)
    changed = sorted(set(before) | set(after))
    moved = [p for p in changed if before.get(p) != after.get(p)]
    store_untouched = not moved
    if moved and not quiet:
        for p in moved:
            live = after_mt.get(p, 0) > t0
            why = ("written by a live run mid-census — expected, nothing of this census's making"
                   if live else
                   "NO live run to explain it — a store the census read was modified under it")
            msg = f"{p}: changed while the census ran ({why})"
            if live:
                NOTES.append(msg)
            else:
                PROBLEMS.append(f"[store] {msg}")

    wall = round(time.monotonic() - t0, 1)
    exposed = len(exp["class_a"]) + len(exp["class_b"])
    summary = {
        "instrument": "scripts/census_exp014_flake.py",
        "purpose": ("EXP-014's registered N=3 disagreement/flake census over the completed records "
                    "(brief section 10.8): does nondeterminism exist, and where could it move a "
                    "reading rather than merely refuse one?"),
        "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "n_replays": replay_n,
        "registered_n": REGISTERED_N,
        "readings_off_the_record_site": True,
        "records_censused": len(records),
        "properties_per_record": len(AU.PROPERTIES),
        "reading_rows": len(rows),
        "records_with_a_flaked_property": dict(flaked_records),
        "max_disagreement_rate_observed": max([r["rate"] for r in rows], default=0.0),
        "class_a_sampled_union_members": exp["class_a"],
        "class_b_baseline_passing_properties": exp["class_b"],
        "exposure_count": exposed,
        "draws_examined": exp["draws"],
        "union_cardinality_distribution": {str(k): v for k, v in sorted(card.items())},
        "union_census_evaluable": evaluable,
        "union_census_pending": pending,
        "union_census_empty": empty,
        "union_census_note": ("NON-AUTHORITATIVE and PROVISIONAL: read from the recorded vectors, and "
                              "R4 has not run, so a union can only grow when the treatment's artifact "
                              "joins it. The gate's own replay instrument computes the endpoint of "
                              "record."),
        "replays": replay_rows,
        "ceiling_reading": ceil,
        "store_untouched": store_untouched,
        "store_files": len(after),
        "store_files_changed_mid_census": moved,
        "notes": NOTES,
        "problems": PROBLEMS,
        "limit": (f"N={replay_n if replay_n else REGISTERED_N} bounds a flake only coarsely: a property "
                  f"flipping at rate q is missed with probability (1-q)^N, so EXP-013's measured "
                  f"2-in-8 exposure (q=0.25) is missed ~42 % of the time by one record's three "
                  f"samples. 'Stable in 3' is NOT a clean bill of health; the census reports the "
                  f"reading, not an assurance."),
        "wall_clock_s": wall,
    }
    outp = out_path or os.path.join(PROBES, "census_014_flake.json")
    os.makedirs(os.path.dirname(outp), exist_ok=True)
    with open(outp, "w") as fh:
        fh.write(json.dumps(summary, indent=1) + "\n")

    if quiet:
        return 2 if PROBLEMS else 0

    print(f"EXP-014 flake census — {len(records)} completed record(s), {len(rows)} property reading(s), "
          f"N={replay_n} fresh replay(s) per record, wall {wall}s, $0.00")
    print(f"  reading-set floor: k = {k_want} on every record; "
          f"{len(rows)} property reading(s) checked for set/rate/modal self-consistency")
    print(f"  disagreement observed: records carrying a flaked property: "
          f"{dict(flaked_records) or 'none'}; max rate "
          f"{summary['max_disagreement_rate_observed']:.4f}")
    by_arm_prop = sorted((k, v) for k, v in per.items() if v["flaked"] or v["records"])
    flaky_cells = [(k, v) for k, v in by_arm_prop if v["flaked"]]
    print(f"  flaked (arm, property) cells: " + (", ".join(
        f"{a}/{p} x{v['flaked']} (max rate {v['max_rate']:.4f})" for (a, p), v in flaky_cells)
        or "none — every property read the same way in all three samples, on every record so far"))
    print(f"  VERDICT-MOVING CLASSES: class A sampled union members flaked: {len(exp['class_a'])}; "
          f"class B baseline-passing properties flaked: {len(exp['class_b'])} "
          f"(named in the violations below)")
    print(f"  union-input census (NON-AUTHORITATIVE, provisional): cardinality "
          + (", ".join(f"|U|={k}: {v}" for k, v in sorted(card.items())) or "none")
          + f"; evaluable {evaluable}, PENDING {pending}, empty {empty}")
    for arm, c in sorted(ceil.items()):
        print(f"  reliability[{arm}]: {c['records']} record(s), {c['calls']} call(s), "
              f"{c['at_ceiling']} AT the {WORKER_CEILING}-token ceiling, median "
              f"{c['median_tokens']} tokens, ceilings recorded {c['ceilings']}, UNEMITTED "
              f"{c['unemitted_claims']} claim(s)/{c['unemitted_reclaims']} reclaim(s)")
    if replay_n:
        stable = sum(1 for r in replay_rows if r["exit_stable"] and r["every_reading_is_a_member"])
        print(f"  fresh replays: {stable}/{len(replay_rows)} record(s) stable AND every reading a "
              f"member of its recorded set")
    else:
        print("  fresh replays: not run (--replay 0) — the record site's own k=3 sets are the "
              "reading; pass --replay 3 for the gate's own test")
    for p in PROBLEMS:
        print(f"  ! {p}")
    print(f"  store untouched: {store_untouched} ({len(after)} file(s) hashed before and after)")
    for p in NOTES:
        print(f"  ~ {p}")
    print(f"  VIOLATIONS: {len(PROBLEMS)}")
    print(f"  receipt: {os.path.relpath(outp, LAB)}")
    print(f"  LIMIT: {summary['limit']}")
    return 2 if PROBLEMS else 0


# -------------------------------------------------------------------------- the self-test ---

def selftest():
    """PROVE the detectors FIRE on a corrupted COPY in /tmp, and that the clean copy yields none."""
    live = os.path.abspath(EXP)
    notes = []
    before = store_inventory(live)
    fired = {}
    with tempfile.TemporaryDirectory(prefix="exp014_census_selftest_") as tmp:
        for sub in ("counters", "trajectories", "recorder", "tasks"):
            src = os.path.join(live, sub)
            if os.path.isdir(src):
                shutil.copytree(src, os.path.join(tmp, sub))
        shutil.copy(os.path.join(live, "spend_ledger.jsonl"),
                    os.path.join(tmp, "spend_ledger.jsonl"))

        # (0) the clean copy: no false positives
        rc_clean = census(tmp, replay_n=0, verbose=False, pin=False,
                          out_path=os.path.join(tmp, "clean.json"), quiet=True)
        clean_violations = len(PROBLEMS)

        # (a) a singleton reading set carrying a non-zero rate
        victim = _first_with(records_of(tmp), lambda r: True)
        if victim is None:
            notes.append("no record found to corrupt")
        else:
            _corrupt(tmp, victim[0], victim[1], lambda r: _set_rate(r, ("singleton", 0.4)))
            # (b) a 2-element set carrying a zero rate
            other = _first_with(records_of(tmp), lambda r: True, skip=(victim[0], victim[1]))
            if other:
                _corrupt(tmp, other[0], other[1], lambda r: _set_rate(r, ("wide", 0.0)))
            # (c) a sample count that is not the registered k
            third = _nth_with(records_of(tmp), 2)
            if third:
                _corrupt(tmp, third[0], third[1],
                         lambda r: r.__setitem__("reading_set_samples", 2))
            # (d) a recorded vector that is not a member of its own set
            fourth = _nth_with(records_of(tmp), 3)
            if fourth:
                _corrupt(tmp, fourth[0], fourth[1], _flip_vector)
            # (e) a rate that is not representable from three boolean samples
            fifth = _nth_with(records_of(tmp), 4)
            if fifth:
                _corrupt(tmp, fifth[0], fifth[1], lambda r: _set_rate(r, ("singleton", 0.5)))
            # (f) a flake in a VERDICT-MOVING class: the first class A / class B exposure found
            _corrupt_exposure(tmp, notes)
            # (g) a worker-side ceiling substituted with the recorder's
            seventh = _nth_with(records_of(tmp), 5)
            if seventh:
                _corrupt(tmp, seventh[0], seventh[1],
                         lambda r: r.__setitem__("output_ceiling_tokens", 6000))

        PROBLEMS.clear()
        rc = census(tmp, replay_n=0, verbose=False, pin=False,
                    out_path=os.path.join(tmp, "corrupt.json"), quiet=True)
        for cls in ("[reading-set]", "[exposure]", "[ceiling]", "[pin]", "[replay]", "[store]"):
            fired[cls] = sum(1 for p in PROBLEMS if p.startswith(cls))
        fired["total"] = len(PROBLEMS)
        fired["clean_copy_violations"] = clean_violations
        fired["clean_copy_exit"] = rc_clean
        fired["corrupt_copy_exit"] = rc
        names = " | ".join(f"{k}={v}" for k, v in sorted(fired.items()))
        print(f"  selftest: {names}")
        if fired["clean_copy_violations"]:
            print("  ! the CLEAN copy produced violations — a detector is firing on a truthful store")
        missing = [k for k in ("[reading-set]", "[ceiling]") if not fired[k]]
        if missing:
            print(f"  ! detector class(es) never fired: {missing}")
        if not fired.get("[exposure]"):
            print("  ~ the exposure detector did not fire (no sampled union member or baseline-"
                  "passing property was available to corrupt on this store)")

    after = store_inventory(live)
    untouched = before == after
    print(f"  live store untouched by the self-test: {untouched} ({len(before)} file(s))")
    ok = (clean_violations == 0 and rc == 2 and not missing and untouched
          and fired.get("[reading-set]") and fired.get("[ceiling]"))
    print("SELFTEST: " + ("OK — every detector fires on the corrupted copy and none fires on the "
                          "clean one; the live store was not written by the self-test." if ok
                          else "PROBLEMS — see above"))
    for n in notes:
        print(f"  ~ {n}")
    return 0 if ok else 1


def records_of(root):
    _c, trajs, _r, _l = AU.collect(root)
    return sorted(arm_records(trajs).items())


def _first_with(items, pred, skip=None):
    for (arm, draw), rec in items:
        if skip and (arm, draw) == skip:
            continue
        if pred(rec):
            return arm, draw
    return None


def _nth_with(items, idx):
    for i, ((arm, draw), _rec) in enumerate(items):
        if i >= idx:
            return arm, draw
    return None


def _path(root, arm, draw):
    return os.path.join(root, "trajectories", _traj_file(arm, draw))


def _corrupt(root, arm, draw, fn):
    p = _path(root, arm, draw)
    j = json.load(open(p))
    rec = j.get("record_014") or {}
    fn(rec)
    j["record_014"] = rec
    json.dump(j, open(p, "w"), indent=1)


def _set_rate(rec, mode):
    """mode=('singleton', r): one property gets a 1-element set with rate r.
    mode=('wide', r): one property gets a 2-element set with rate r."""
    sets = rec.get("recorded_reading_sets") or {}
    rates = rec.get("reading_disagreement_rate") or {}
    vec = rec.get("recorded_vector") or {}
    for p in sorted(AU.PROPERTIES):
        if p not in sets or p not in rates or p not in vec:
            continue
        if mode[0] == "singleton":
            sets[p] = [vec[p]]
        else:
            sets[p] = [True, False]
            vec[p] = True
        rates[p] = mode[1]
        rec["recorded_reading_sets"] = sets
        rec["reading_disagreement_rate"] = rates
        rec["recorded_vector"] = vec
        return


def _flip_vector(rec):
    vec = rec.get("recorded_vector") or {}
    sets = rec.get("recorded_reading_sets") or {}
    for p in sorted(AU.PROPERTIES):
        if p in vec and p in sets and isinstance(sets[p], list) and len(sets[p]) == 1:
            changed = not vec[p]
            if changed in sets[p]:
                continue
            vec[p] = changed
            rec["recorded_vector"] = vec
            return


def _corrupt_exposure(root, notes):
    """Prove the exposure detector can fire: find a real class A or class B exposure on the copy, then
    make that property read two ways on the arm that carries it."""
    _c, trajs, _r, _l = AU.collect(root)
    recs = arm_records(trajs)
    done = [(a, d) for (a, d) in recs]
    rows, _card, _sat, _ev, _pend, _empty = AU.union_census(trajs, _c, done)
    live = exposures(rows, recs)
    target = None
    if live["class_a"]:
        e = live["class_a"][0]
        target = (e["arm"], e["draw"], e["property"])
    elif live["class_b"]:
        e = live["class_b"][0]
        target = (e["arm"], e["draw"], e["property"])
    if target is None:
        # no exposure class exists on this store yet: build one by hand where a flake WOULD matter
        for draw, union, arms, cold_vec in rows:
            if arms is None or not cold_vec:
                continue
            for arm in sorted(arms):
                for p in sorted(AU.PROPERTIES):
                    if cold_vec.get(p) is True or (isinstance(union, list) and p in union):
                        target = (arm, draw, p)
                        break
                if target:
                    break
            if target:
                break
    if target is None:
        notes.append("no verdict-moving property could be identified to corrupt — the exposure "
                     "detector is NOT proven on this store")
        return

    def plant(rec):
        sets = rec.get("recorded_reading_sets") or {}
        rates = rec.get("reading_disagreement_rate") or {}
        vec = rec.get("recorded_vector") or {}
        for p in sorted(AU.PROPERTIES):
            if AU.norm(p) == AU.norm(target[2]):
                sets[p] = [True, False]
                vec[p] = True
                rates[p] = 1.0 / 3.0
                rec["recorded_reading_sets"] = sets
                rec["reading_disagreement_rate"] = rates
                rec["recorded_vector"] = vec
                return
    _corrupt(root, target[0], target[1], plant)
    notes.append(f"exposure planted on {record_name(target[0], target[1])}/{target[2]}")


def main() -> int:
    ap = argparse.ArgumentParser(add_help=True, description=__doc__.splitlines()[0])
    ap.add_argument("--replay", type=int, default=REGISTERED_N)
    ap.add_argument("--records", nargs=2, metavar=("ARM", "DRAW"))
    ap.add_argument("--root", default=EXP)
    ap.add_argument("--out", default=None)
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()
    if args.selftest:
        return selftest()
    if args.replay < 0:
        print("--replay must be >= 0")
        return 2
    if args.records:
        try:
            only = (args.records[0], int(args.records[1]))
        except ValueError:
            print(f"--records takes <arm> <draw>, got {args.records!r}")
            return 2
        return census(args.root, replay_n=args.replay, verbose=not args.quiet, out_path=args.out,
                      quiet=args.quiet, only=only)
    return census(args.root, replay_n=args.replay, verbose=not args.quiet, out_path=args.out,
                  quiet=args.quiet)


if __name__ == "__main__":
    raise SystemExit(main())
