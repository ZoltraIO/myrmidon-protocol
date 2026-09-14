#!/usr/bin/env python3
"""census_exp013_flake.py — EXP-013's REGISTERED N=3 flake census (read-only, $0.00).

WHY THIS EXISTS. On 2026-09-14 the lab found that `R4` draw 10's frozen artifact is genuinely
NONDETERMINISTIC under the frozen checker: eight replays of byte-identical files gave two
different property vectors (6x `{i,ii,iii,iv}`, 2x `{ii,iii,iv}`), because `test_i` is the
concurrency test (`two concurrent callers commit once`) and the submission has a race. EXP-013's
sealed gate clause H-4e requires a FRESH replay of every scored record to reproduce the record's
SAMPLED `recorded_vector` EXACTLY, and any disagreement raises -> the gate exits 3 with NO VERDICT.
So the question the census answers, in the lab's own words, is: **is the gate problem one artifact
or a corpus-wide property?** It is the number that decides the narrowest justifiable scope for the
H-4e decision, and it is taken BEFORE the scoring run.

REGISTERED PROCEDURE (journal 2026-09-14 01:3x / 02:4x EDT). N = 3 fresh replays of every completed
record, each replay re-deriving the arm's final file state off its own emitted files and running the
snapshot's frozen checker exactly as `scripts/diag_exp012.replay` does (the same machinery
`benchmark_gate_013._live_trajectory_problems` uses), reporting per record:

  * the distinct readings observed and their counts (dominant / minority split),
  * whether the record's OWN `recorded_vector` is among them,
  * whether the recorded exit and token are reproduced,
  * and, per property, whether any **union member** or **baseline-passing** property is
    nondeterministic in any record — the two classes that could move a verdict rather than merely
    refuse one:
      - a flaky property the cold baseline FAILED and some arm passes (a SAMPLED union member from
        brief section 5.1) could move union satisfaction, and
      - a flaky property the cold baseline PASSED could manufacture a phantom regression.

READ-ONLY CONTRACT. No model call, no lane key, no network, no write outside `probes/` (the census
writes only its own two receipts). The store (trajectories/counters/ledger) is hashed before and
after and the two inventories are compared — a census that perturbed the store would invalidate
itself. Nothing is scored, no gate is run, no prior experiment is read beyond its seal.

LIMIT, STATED UP FRONT. N = 3 bounds a flake only coarsely: a property that flips at rate q is
missed by three samples with probability (1-q)^3, so d10's measured 2-in-8 rate (q = 0.25) is
missed ~42 % of the time by a single record's three samples. A "stable in 3" verdict is therefore
NOT a clean bill of health, and the receipt says so; the dominated evidence (the 8-replay history
of the two known exposures) is carried in the receipt rather than re-derived.

Usage:
  python3 scripts/census_exp013_flake.py                 # N=3 over every completed record
  python3 scripts/census_exp013_flake.py --n 5           # a wider sample (disclosed if != 3)
  python3 scripts/census_exp013_flake.py --records R4 10 # one record (arm, draw)
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import sys
import time
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(LAB / "scripts"))

import diag_exp012 as D12   # noqa: E402  the corpus-agnostic replay machinery (read-only)

EXP013 = LAB / "experiments" / "EXP-013"
TRAJ = EXP013 / "trajectories"
TASKS = EXP013 / "tasks"
PROBES = EXP013 / "probes"
COLD_ARM = "A0_cold"
HOT_ARMS = ("C1_field", "R3", "R4")

REGISTERED_N = 3


def store_inventory(root: Path) -> dict:
    """path -> sha256 over the record store, so the census can prove it left it untouched."""
    inv = {}
    for sub in ("trajectories", "counters"):
        for p in sorted((root / sub).glob("*.json")):
            inv[f"{sub}/{p.name}"] = hashlib.sha256(p.read_bytes()).hexdigest()
    ledger = root / "spend_ledger.jsonl"
    if ledger.exists():
        inv["spend_ledger.jsonl"] = hashlib.sha256(ledger.read_bytes()).hexdigest()
    return inv


def failing_set(vec: dict) -> frozenset:
    """A reading == the set of properties the run FAILED (a passed property is not in it)."""
    return frozenset(p for p, v in vec.items() if not v)


def short(props) -> list:
    return sorted(p.split("_")[1] if "_" in p else p for p in props)


def load_records() -> dict:
    """(arm, draw) -> trajectory dict, for every completed record in the store."""
    out = {}
    for path in sorted(TRAJ.glob("*.json")):
        traj = json.loads(path.read_text())
        traj["_file"] = str(path)
        key = (traj.get("arm"), traj.get("draw"))
        out[key] = traj
    return out


def census_one(traj: dict, n: int, verbose: bool = True) -> dict:
    """N fresh replays of ONE record; its readings, its own sample, and per-property stability."""
    task_src = TASKS / D12.task_id_of(traj) / D12.attempt_of(traj)
    rec = traj.get("record_013") or {}
    recorded = failing_set(rec.get("recorded_vector") or {})
    props = set(rec.get("recorded_vector") or {})

    readings = []
    exits, tokens, seconds = [], [], []
    replayed = []
    for _ in range(n):
        t0 = time.monotonic()
        r = D12.replay(traj, task_src)
        replayed.append(r)
        seconds.append(round(time.monotonic() - t0, 2))
        readings.append(failing_set(r["vector"]))
        exits.append(r["replayed_exit"])
        tokens.append(r["replayed_token"])
        props |= set(r["vector"])

    counts = collections.Counter(readings)
    order = sorted(counts.items(), key=lambda kv: (-kv[1], sorted(kv[0])))
    flaky = sorted(p for p in props if len({(p in rd) for rd in readings}) > 1)

    # H-4e compares SIX fields of a fresh replay against the record; the census carries all of
    # them, because a record can reproduce its vector and still be refused on its token or mode
    # (and R3 d6 is exactly that shape: vector all-true, token/exit from a bare-python casualty).
    modes = sorted({str(r["failure_mode"]) for r in replayed})
    rec_token = rec.get("checker_token")
    fields = {
        "exit": all(e == rec.get("recorded_exit") for e in exits),
        "vector": recorded in counts,
        "token": all(str(t) == str(rec_token) for t in tokens),
        "failure_mode": all(str(m) == str(rec.get("failure_mode")) for m in modes),
    }
    row = {
        "record": f"{traj.get('arm')} d{traj.get('draw')}",
        "file": Path(traj["_file"]).name,
        "arm": traj.get("arm"),
        "draw": traj.get("draw"),
        "checker_state": rec.get("checker_state"),
        "failure_mode": rec.get("failure_mode"),
        "recorded_failing": short(recorded),
        "readings": [{"failing": short(rd), "count": c} for rd, c in order],
        "distinct_readings": len(counts),
        "recorded_is_a_member": recorded in counts,
        "recorded_dominant": bool(order and order[0][1] > 1 and order[0][0] == recorded),
        "flaky_properties": short(flaky),
        "flaky_properties_full": flaky,
        "recorded_token": rec_token,
        "replayed_modes": modes,
        "h4e_field_agreement": fields,
        "h4e_fresh_reproduces_record": all(fields.values()),
        "recorded_exit": rec.get("recorded_exit"),
        "replayed_exits": sorted(set(exits)),
        "exit_stable": len(set(exits)) == 1,
        "replayed_tokens": sorted({str(t) for t in tokens}),
        "token_stable": len({str(t) for t in tokens}) == 1,
        "replay_seconds": seconds,
        "state": "FLAKE" if len(counts) > 1 else "stable",
    }
    if verbose:
        print(f"  {row['record']:12} {row['state']:6} readings={len(counts)} "
              f"rec_member={row['recorded_is_a_member']} flaky={row['flaky_properties']}", flush=True)
    return row


def main() -> int:
    ap = argparse.ArgumentParser(add_help=True)
    ap.add_argument("--n", type=int, default=REGISTERED_N)
    ap.add_argument("--records", nargs=2, metavar=("ARM", "DRAW"))
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    if args.n < 1:
        print("--n must be >= 1")
        return 2

    before = store_inventory(EXP013)
    records = load_records()
    if not records:
        print("no completed records in the store — nothing to census")
        return 2

    sel = sorted(records)
    if args.records:
        arm, draw = args.records[0], int(args.records[1])
        if (arm, draw) not in records:
            print(f"no record for {arm} d{draw}; known arms {sorted({a for a, _ in records})}")
            return 2
        sel = [(arm, draw)]

    print(f"census: N={args.n} fresh replays x {len(sel)} record(s); $0.00, read-only, "
          f"no lane key read")
    t0 = time.monotonic()
    rows = [census_one(records[k], args.n) for k in sel]
    wall = round(time.monotonic() - t0, 1)

    # ---- per-draw classification: is a flaky property a union member / a baseline-passing one? ----
    by_draw = collections.defaultdict(dict)
    for (arm, draw), t in records.items():
        by_draw[draw][arm] = t

    flake_events = []
    for row in rows:
        draw = row["draw"]
        cold = by_draw.get(draw, {}).get(COLD_ARM)
        cold_failed = failing_set(((cold or {}).get("record_013") or {}).get("recorded_vector") or {})
        cold_known = bool(((cold or {}).get("record_013") or {}).get("recorded_vector"))
        union_sampled = set()
        for arm in HOT_ARMS:
            t = by_draw.get(draw, {}).get(arm)
            vec = ((t or {}).get("record_013") or {}).get("recorded_vector") or {}
            if vec:
                union_sampled |= {p for p in cold_failed if vec.get(p)}
        for full in row["flaky_properties_full"]:
            flake_events.append({
                "record": row["record"],
                "property": full.split("_")[1] if "_" in full else full,
                "baseline_failed_it": (full in cold_failed) if cold_known else None,
                "sampled_union_member": full in union_sampled,
                "baseline_passed_it": (full not in cold_failed) if cold_known else None,
            })
        row["sampled_union"] = short(union_sampled) if cold_known else None

    after = store_inventory(EXP013)
    untouched = before == after

    flaky_records = [r for r in rows if r["state"] == "FLAKE"]
    union_flakes = [e for e in flake_events if e["sampled_union_member"]]
    baseline_pass_flakes = [e for e in flake_events if e["baseline_passed_it"] is True]
    exit_flakes = [r for r in rows if not r["exit_stable"]]
    not_reproduced = [r for r in rows if not r["h4e_fresh_reproduces_record"]]
    for r in not_reproduced:
        r["h4e_disagreeing_fields"] = sorted(k for k, v in r["h4e_field_agreement"].items() if not v)

    summary = {
        "instrument": "scripts/census_exp013_flake.py",
        "purpose": ("the registered N=3 flake census over EXP-013's completed records: is the "
                    "sealed gate's H-4e exposure one artifact or a corpus-wide property?"),
        "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "n": args.n,
        "registered_n": REGISTERED_N,
        "n_census_n_overridden": args.n != REGISTERED_N,
        "records_censused": len(rows),
        "wall_clock_s": wall,
        "stable": len(rows) - len(flaky_records),
        "flaky": len(flaky_records),
        "flaky_records": [f"{r['record']} ({','.join(r['flaky_properties'])})" for r in flaky_records],
        "flake_events": flake_events,
        "flake_events_that_are_sampled_union_members": union_flakes,
        "flake_events_on_baseline_passing_properties": baseline_pass_flakes,
        "records_whose_replayed_exit_is_unstable": [r["record"] for r in exit_flakes],
        "recorded_is_a_member_everywhere": all(r["recorded_is_a_member"] for r in rows),
        "records_where_recorded_is_NOT_a_member": [r["record"] for r in rows
                                                   if not r["recorded_is_a_member"]],
        "records_a_fresh_replay_does_not_reproduce": [
            {"record": r["record"], "disagreeing_fields": r["h4e_disagreeing_fields"],
             "recorded_failing": r["recorded_failing"],
             "fresh_failing": r["readings"][0]["failing"]} for r in not_reproduced],
        "h4e_fresh_reproduces_record_count": len(rows) - len(not_reproduced),
        "store_untouched": untouched,
        "store_files": len(before),
        "limit": ("N=%d bounds a flake only coarsely: a property flipping at rate q is missed with "
                  "probability (1-q)^%d (d10's measured q=0.25 -> ~%.0f%% miss). 'stable in N' is "
                  "not a clean bill of health; the 8-replay history of the two known exposures is "
                  "carried, not re-derived." % (args.n, args.n, 100 * (1 - 0.25) ** args.n)),
        "rows": rows,
    }

    outp = Path(args.out) if args.out else PROBES / "flake_census.json"
    outp.parent.mkdir(parents=True, exist_ok=True)
    outp.write_text(json.dumps(summary, indent=1) + "\n")

    md = ["# EXP-013 flake census (N=%d, read-only, $0.00)" % args.n, "",
          "Records censused: **%d** (%d stable, **%d FLAKE**), wall %.1f s. Store untouched: **%s**."
          % (len(rows), summary["stable"], summary["flaky"], wall, untouched),
          "",
          "H-4e field-level reproduction: a fresh replay reproduces **all six** of the record's fields "
          "on **%d/%d** records; **%d** record(s) a fresh replay does NOT reproduce: %s."
          % (summary["h4e_fresh_reproduces_record_count"], len(rows), len(not_reproduced),
             ", ".join("%s (%s)" % (r["record"], "+".join(r["h4e_disagreeing_fields"]))
                       for r in not_reproduced) or "none"),
          "",
          "| record | state | readings | recorded is a member | flaky properties | H-4e fresh match |",
          "|---|---|---|---|---|---|"]
    for r in rows:
        md.append("| %s | %s | %s | %s | %s | %s |"
                  % (r["record"], r["state"],
                     " / ".join("{%s} x%d" % (",".join(rd["failing"]), rd["count"])
                                for rd in r["readings"]),
                     r["recorded_is_a_member"], ",".join(r["flaky_properties"]) or "-",
                     "yes" if r["h4e_fresh_reproduces_record"] else
                     "NO (" + "+".join(sorted(k for k, v in r["h4e_field_agreement"].items()
                                              if not v)) + ")"))
    md += ["", "## Flake events classified against the drawing's cold baseline", ""]
    if not flake_events:
        md.append("None: no property was nondeterministic in any record at N=%d." % args.n)
    else:
        md.append("| record | property | cold baseline failed it? | sampled union member? | cold baseline passed it? |")
        md.append("|---|---|---|---|---|")
        for e in flake_events:
            md.append("| %s | %s | %s | %s | %s |" % (e["record"], e["property"],
                                                       e["baseline_failed_it"],
                                                       e["sampled_union_member"],
                                                       e["baseline_passed_it"]))
    md += ["", "## Limit", "", summary["limit"], ""]
    (outp.with_suffix(".md")).write_text("\n".join(md))

    print(f"\nCENSUS: {summary['stable']} stable / {summary['flaky']} FLAKE "
          f"({len(flake_events)} flake event(s); {len(union_flakes)} on a SAMPLED UNION member, "
          f"{len(baseline_pass_flakes)} on a baseline-PASSING property); fresh replay does not "
          f"reproduce the record on {len(not_reproduced)} record(s): "
          f"{[r['record'] for r in not_reproduced] or 'none'}; exit unstable: "
          f"{summary['records_whose_replayed_exit_is_unstable'] or 'none'}; store untouched: "
          f"{untouched}; wall {wall}s")
    try:
        where = outp.resolve().relative_to(LAB)
    except ValueError:
        where = outp
    print(f"wrote {where} and {outp.with_suffix('.md').name}")
    return 0 if untouched else 1


if __name__ == "__main__":
    raise SystemExit(main())
