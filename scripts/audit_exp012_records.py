#!/usr/bin/env python3
"""EXP-012 records reconciler — a READ-ONLY, $0.00 cross-check of everything a live phase has
written so far, so that a defect of the issue-0001..0004 / producer-branch class is caught at the
tick it appears rather than at the gate.

WHAT IT IS NOT. It is not the gate. It renders no verdict, reads no threshold, re-scores nothing,
and writes no file. `benchmark_gate_012.py` is the only thing that judges; this instrument only
asks whether the three records a run leaves behind -- the counter, the trajectory and the spend
ledger -- agree with each other, and whether the trajectory's own recorded readings are
internally consistent. A phase can be mid-flight: counters in `started` are reported as IN-FLIGHT
and are not violations.

THE COUPLING IT CHECKS (each of these has been a real defect in this lab):
  1. every `done` counter has a trajectory, and its arm/draw equal the trajectory's;
  2. counter.failure_mode == trajectory.record_012.failure_mode (issue-0001 class: a schema-valid
     record whose two copies disagree);
  3. counter.cost_usd == record_012.cost_usd == the ledger's attempt_finished cost (issue-0004
     class: a spend the stop-line cannot see);
  4. record_012.replayed_exit/vector == recorded_exit/vector and replay_agrees (H-4e);
  5. reasoning_coverage == 1.0 on every record (H-4a) and unsupported_completions == 0 (H-4b);
  6. failure_mode follows brief section 3.2 exactly: recorded ONLY for a token-verified FAIL, so a
     FAIL must carry PROPERTY or COLLECTION (PROPERTY implies a non-empty failing set) and a
     PASS/CRASHED run must carry null. (2026-09-13: the first exit-0 PASS in the corpus exposed
     this check as stricter than the frozen gate's H-4d, which exempts non-FAIL runs; the
     instrument now mirrors the gate rather than flagging a legitimate solve.)
  7. every announced attempt (ledger attempt_started) is either closed by an attempt_finished, or
     closed by a reconciled entry that resolves it (a run that died and had its cost booked as a
     conservative upper bound), or reported as in-flight; nothing is silently dropped;
  8. the draw's own rho/record coupling: for draws whose cold source failed at PROPERTY level,
     every hot arm of that draw carries the SAME handed_record hash as the draw's rho
     (brief section 5, byte-identity); for draws whose cold source did not (COLLECTION / PASS /
     CRASHED), every hot arm carries the registered EMPTY record and no properties.

EXIT: 0 clean (in-flight allowed) · 2 at least one coupling violation · 3 could not read the store.
"""
from __future__ import annotations

import argparse
import collections
import glob
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LAB = os.path.dirname(HERE)
EXP = os.path.join(LAB, "experiments", "EXP-012")
PROBLEMS: list[str] = []


def problem(msg: str) -> None:
    PROBLEMS.append(msg)


def load_json(path, default=None):
    try:
        with open(path) as fh:
            return json.load(fh)
    except Exception as exc:  # noqa: BLE001 - a store we cannot read is a finding, not a crash
        problem(f"unreadable {os.path.relpath(path, LAB)}: {exc}")
        return default


def collect():
    counters, trajs = {}, {}
    for path in glob.glob(os.path.join(EXP, "counters", "*.json")):
        d = load_json(path, {})
        if d:
            counters[(d.get("arm"), d.get("draw"))] = (d, os.path.relpath(path, LAB))
    for path in glob.glob(os.path.join(EXP, "trajectories", "*.json")):
        d = load_json(path, {})
        if d:
            trajs[(d.get("arm"), d.get("draw"))] = (d, os.path.basename(path))
    ledger = []
    led_path = os.path.join(EXP, "spend_ledger.jsonl")
    if os.path.exists(led_path):
        with open(led_path) as fh:
            for n, line in enumerate(fh, 1):
                if line.strip():
                    try:
                        ledger.append(json.loads(line))
                    except Exception as exc:  # noqa: BLE001
                        problem(f"ledger line {n} is not JSON: {exc}")
    return counters, trajs, ledger


def audit(counters, trajs, ledger, verbose=True):
    finished = {(e.get("arm"), e.get("draw")): e for e in ledger if e.get("event") == "attempt_finished"}
    started = [e for e in ledger if e.get("event") == "attempt_started"]
    reconciled = [e for e in ledger if e.get("event") == "reconciled"]

    inflight, done = [], []
    for key in sorted(counters, key=lambda k: (str(k[0]), k[1] or 0)):
        arm, draw = key
        c, cpath = counters[key]
        t = trajs.get(key)
        if c.get("status") != "done":
            inflight.append((arm, draw, c.get("status"), bool(t)))
            continue
        done.append((arm, draw))

        if t is None:
            problem(f"{arm} d{draw}: counter is done but no trajectory exists")
            continue
        tpath = t[1]
        if t[0].get("arm") != arm or t[0].get("draw") != draw:
            problem(f"{arm} d{draw}: trajectory {tpath} records arm={t[0].get('arm')} draw={t[0].get('draw')}")
        r = (t[0].get("record_012") or {})
        if not r:
            problem(f"{arm} d{draw}: trajectory {tpath} carries no record_012 (incomplete write?)")
            continue

        if c.get("failure_mode") != r.get("failure_mode"):
            problem(f"{arm} d{draw}: counter mode {c.get('failure_mode')} != record mode {r.get('failure_mode')}")
        if abs((c.get("cost_usd") or 0) - (r.get("cost_usd") or 0)) > 1e-6:
            problem(f"{arm} d{draw}: counter cost {c.get('cost_usd')} != record cost {r.get('cost_usd')}")
        fin = finished.get(key)
        if fin is None:
            problem(f"{arm} d{draw}: done but no ledger attempt_finished")
        elif abs((fin.get("cost_usd") or 0) - (c.get("cost_usd") or 0)) > 1e-6:
            problem(f"{arm} d{draw}: ledger cost {fin.get('cost_usd')} != counter cost {c.get('cost_usd')}")
        if r.get("replayed_exit") != r.get("recorded_exit"):
            problem(f"{arm} d{draw}: replay exit {r.get('replayed_exit')} != recorded {r.get('recorded_exit')}")
        if r.get("replayed_vector") != r.get("recorded_vector"):
            problem(f"{arm} d{draw}: replay vector != recorded vector")
        if r.get("replay_agrees") is not True:
            problem(f"{arm} d{draw}: replay_agrees is {r.get('replay_agrees')!r}")
        if r.get("reasoning_coverage") != 1.0:
            problem(f"{arm} d{draw}: reasoning_coverage {r.get('reasoning_coverage')} (H-4a)")
        if (r.get("unsupported_completions") or 0) != 0:
            problem(f"{arm} d{draw}: unsupported_completions {r.get('unsupported_completions')} (H-4b)")
        mode = r.get("failure_mode")
        state = r.get("checker_state")
        if state == "FAIL":
            if mode not in ("PROPERTY", "COLLECTION"):
                problem(f"{arm} d{draw}: a FAIL carries failure_mode {mode!r} outside "
                        f"{{PROPERTY, COLLECTION}} (H-4d at the recording site)")
        elif mode is not None:
            problem(f"{arm} d{draw}: failure_mode {mode!r} on a {state!r} run — only a "
                    f"token-verified FAIL may carry a mode (brief section 3.2)")
        if mode == "PROPERTY" and not r.get("failing_properties"):
            problem(f"{arm} d{draw}: PROPERTY-level failure with an empty failing-property set")

    # 8. per-draw rho/record coupling across the arms of that draw
    by_draw = collections.defaultdict(dict)
    for (arm, draw), (t, _name) in trajs.items():
        ex = t.get("exp012") or {}
        by_draw[draw][arm] = ex
    for draw in sorted(by_draw, key=lambda x: x or 0):
        arms = by_draw[draw]
        cold = arms.get("A_cold") or {}
        cold_mode = ((counters.get(("A_cold", draw)) or ({}, ""))[0]).get("failure_mode")
        prop_level = cold_mode == "PROPERTY"
        hashes = {}
        for arm, ex in arms.items():
            if arm == "A_cold":
                if ex.get("handed_record") is not None:
                    problem(f"draw {draw}: the cold source carries a handed_record")
                continue
            rho = ex.get("rho") or {}
            hr = ex.get("handed_record")
            if bool(rho.get("applicable")) != (hr is not None):
                problem(f"draw {draw}/{arm}: rho.applicable={rho.get('applicable')} but handed_record={hr}")
            if hr is not None and rho.get("handed_record_hash") != hr.get("hash"):
                problem(f"draw {draw}/{arm}: rho hash != handed_record.hash")
            if prop_level and (hr is None or not hr.get("properties")):
                problem(f"draw {draw}/{arm}: the cold source failed at PROPERTY level but the hot arm "
                        f"carries {'no record (handed nothing)' if hr is None else 'an EMPTY record'}")
            if (not prop_level) and hr is not None:
                problem(f"draw {draw}/{arm}: cold source did not fail at PROPERTY level but a record was handed")
            h = (hr or {}).get("hash") or rho.get("handed_record_hash")
            if h:
                hashes[arm] = h
        if len(set(hashes.values())) > 1:
            problem(f"draw {draw}: the handed record is NOT byte-identical across the hot arms: "
                    + ", ".join(f"{k}={v[:16]}" for k, v in hashes.items()))

    # An announced attempt is closed by an `attempt_finished` (the run produced a record) OR by a
    # `reconciled` entry that resolves it (the run died and its cost was booked as an upper bound).
    # `run_exp012.ledger_totals` honors both; this listing must too, or a reconciled attempt reads
    # as still-open here and invites a second reconcile that would double-count the spend.
    resolved = {tuple(k) for e in reconciled for k in (e.get("resolves") or [])}
    unclosed = [(e.get("arm"), e.get("draw"), e.get("attempt")) for e in started
                if (e.get("arm"), e.get("draw")) not in finished
                and (e.get("arm"), e.get("draw"), e.get("attempt")) not in resolved]
    reconciled_vacant = sorted(r for r in resolved if (r[0], r[1]) not in finished)
    fsum = sum(e.get("cost_usd") or 0 for e in finished.values())
    rsum = sum(e.get("cost_usd") or 0 for e in reconciled)

    if verbose:
        print(f"EXP-012 records audit — {len(counters)} counter(s), {len(trajs)} trajectory(ies), "
              f"{len(ledger)} ledger entr(ies)")
        print(f"  done counters: {len(done)}   in-flight: {len(inflight)}")
        for arm in sorted({a for a, _ in done}):
            ds = sorted(d for a, d in done if a == arm)
            print(f"    {arm:<13} {len(ds):>3} done  draws {ds}")
        for arm, draw, status, has_traj in inflight:
            print(f"    IN-FLIGHT  {arm} d{draw}: counter status={status!r}, trajectory {'written (post-run tail pending)' if has_traj else 'not yet written'}")
        agg = collections.Counter()
        conv = collections.Counter()
        for (arm, draw) in done:
            r = (trajs.get((arm, draw), ({}, ""))[0].get("record_012") or {})
            agg[(arm, r.get("failure_mode"))] += 1
            conv[arm] += (r.get("conversion") or 0)
        print("  failure_mode by arm: " + ", ".join(f"{a}/{m}={n}" for (a, m), n in sorted(agg.items(), key=lambda kv: (str(kv[0][0]), str(kv[0][1])))))
        print("  conversions so far: " + ", ".join(f"{a}={n}/{sum(1 for x in done if x[0] == a)}" for a, n in sorted(conv.items())))
        print(f"  spend: finished {len(finished)} = ${fsum:.6f} | reconciled = ${rsum:.6f} | "
              f"effective ${fsum + rsum:.6f}")
        if reconciled_vacant:
            print(f"  reconciled with no trajectory (books closed; the draw is re-run, not re-scored): "
                  f"{reconciled_vacant}")
        if unclosed:
            print(f"  announced-but-unclosed attempts: {unclosed}")
        print(f"  violations: {len(PROBLEMS)}")
        for p in PROBLEMS:
            print(f"    ! {p}")
    return unclosed


def main() -> int:
    global EXP  # noqa: PLW0603 - the message formatter relativises against it
    ap = argparse.ArgumentParser(description="read-only cross-check of EXP-012's counters/trajectories/ledger")
    ap.add_argument("--quiet", action="store_true", help="print only violations and the exit code")
    ap.add_argument("--root", default=EXP,
                    help="experiment directory to audit (default: this repo's EXP-012). Used to prove the "
                         "detector fires, against a deliberately corrupted COPY in /tmp — never the live store.")
    args = ap.parse_args()
    EXP = os.path.abspath(args.root)

    for required in (EXP, os.path.join(EXP, "counters"), os.path.join(EXP, "trajectories")):
        if not os.path.isdir(required):
            print(f"FATAL: {required} is missing", file=sys.stderr)
            return 3

    counters, trajs, ledger = collect()
    audit(counters, trajs, ledger, verbose=not args.quiet)
    if PROBLEMS:
        if args.quiet:
            for p in PROBLEMS:
                print(f"! {p}")
        print(f"AUDIT FAILED — {len(PROBLEMS)} coupling violation(s)")
        return 2
    print("AUDIT CLEAN — counters, trajectories and ledger agree")
    return 0


if __name__ == "__main__":
    sys.exit(main())
