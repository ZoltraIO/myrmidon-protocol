#!/usr/bin/env python3
"""diag_exp014.py — EXP-014's replay instrument (H-4e), and the corpus-agnostic re-derivation.

WHY THIS EXISTS. EXP-014's gate clause H-4e is *blocking*, and in LIVE mode the gate does not
trust the replay fields it is handed: every scored record must name the trajectory it was read
from, the file must hash to that digest, its position must match where it is scored, and a
FRESH run of this instrument on the sealed snapshot must reproduce the record's exit, token,
vector and failure_mode (`benchmark_gate_013._live_trajectory_problems`). This file is that
re-derivation. The machinery is the generalised replay instrument built for EXP-012
(`scripts/diag_exp012.py`: rebuild the arm's FINAL file state in the runner's own order, run the
snapshot's frozen `check/check.py`, then the SAME pytest invocation `check.py` uses internally
for the raw per-property result, and classify `failure_mode` at the recording site's terms).
That module is corpus-agnostic and is imported read-only — no copy of a 380-line instrument has
to be kept in step with its original.

WHAT THIS FILE ADDS: EXP-014's corpus and the pre-live self-test the brief's section 10.4 requires —
the instrument must reproduce **EXP-013's recorded exits on all 60** of its frozen trajectories
before a single EXP-014 draw is paid for, exactly as the gate's own H-4e-prime re-derives a live
record from its own file at gate time. EXP-013's corpus is read-only; nothing there is re-scored.

Zero model calls, no lane key, no network, no frozen tree written, nothing re-scored: EXP-011,
EXP-012 and EXP-014's verdicts/seals are only read. `--selftest` re-verifies the seal floor
"(EXP-013 INTACT + EXP-011/012's seals + EXP-014's own seal) before and after."

Usage:
  python3 scripts/diag_exp014.py --selftest        # EXP-013's 60 trajectories, 60/60 expected
  python3 scripts/diag_exp014.py --corpus EXP-013  # same replay, table only
  python3 scripts/diag_exp014.py --corpus EXP-014  # EXP-014's own corpus (after live runs)
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(LAB / "scripts"))

import diag_exp012 as D12   # noqa: E402  the corpus-agnostic replay machinery (read-only)
import freeze_exp014 as FZ  # noqa: E402  the keeper of EXP-014's seal + copy provenance

EXP014 = LAB / "experiments" / "EXP-014"
PROBES013 = EXP014 / "probes"

CORPORA = {
    "EXP-011": (LAB / "experiments" / "EXP-011" / "trajectories",
                LAB / "experiments" / "EXP-011" / "tasks"),
    "EXP-012": (LAB / "experiments" / "EXP-012" / "trajectories",
                LAB / "experiments" / "EXP-012" / "tasks"),
    "EXP-013": (LAB / "experiments" / "EXP-013" / "trajectories",
                LAB / "experiments" / "EXP-013" / "tasks"),
    "EXP-014": (EXP014 / "trajectories", EXP014 / "tasks"),
}

# The gate calls these two names on the imported module: `replay(traj, task_src)` for its own
# fresh re-derivation, and `properties(task_src)` nowhere (it reads the frozen spec itself) --
# re-exported anyway so the instrument's surface is complete for any caller.
replay = D12.replay
properties = D12.properties
run_frozen_checker = D12.run_frozen_checker


def seal_floor():
    """EXP-011/012/013 seals INTACT + EXP-014's own seal and copy provenance (the floor)."""
    return FZ.source_problems()


def run_corpus(name, verbose=True):
    traj_dir, tasks_root = CORPORA[name]
    files = sorted(traj_dir.glob("*.json"))
    out = []
    for p in files:
        t0 = time.monotonic()
        r = D12.replay_file(p, tasks_root)
        r["replay_seconds"] = round(time.monotonic() - t0, 2)
        out.append(r)
        if verbose:
            print(f"  {r['trajectory']:46} rec_exit={r['recorded_exit']} "
                  f"rep_exit={r['replayed_exit']} agree={r['replay_agrees']} "
                  f"mode={str(r['failure_mode']):10} "
                  f"failing={','.join(x.split('_')[1] for x in r['failing']) or '-'}")
    return out


def selftest():
    """PROVE the instrument reproduces EXP-013's recorded exits/tokens (60/60) before it is trusted
    on a single EXP-014 number. Read-only over EXP-013; writes only EXP-014's receipt."""
    problems = []
    before = seal_floor()
    if before:
        problems += [f"seal floor: {p}" for p in before]
    print("seal floor: EXP-011/012/013 seals + EXP-014's own seal and copy provenance "
          f"-> {'OK' if not before else 'FAILED'}")

    rows = run_corpus("EXP-013")
    if len(rows) != 60:
        problems.append(f"EXP-013 corpus has {len(rows)} trajectories; the recorded corpus has 60")
    for r in rows:
        if not r["replay_agrees"]:
            problems.append(f"{r['trajectory']}: replayed exit {r['replayed_exit']} != recorded "
                            f"{r['recorded_exit']}")
        if not r["token_agrees"]:
            problems.append(f"{r['trajectory']}: replayed token {r['replayed_token']!r} != "
                            f"recorded {r['recorded_token']!r}")
        want = properties(CORPORA["EXP-013"][1] / r["task_id"] / r["attempt"])
        if sorted(r["vector"]) != sorted(want):
            problems.append(f"{r['trajectory']}: vector keys are not the frozen spec's properties")
        if not r["files_rebuilt"]:
            problems.append(f"{r['trajectory']}: rebuild captured no emitted file")

    after = seal_floor()
    if after:
        problems += [f"seal floor after the run: {p}" for p in after]

    agree = sum(1 for r in rows if r["replay_agrees"] and r["token_agrees"])
    modes = {}
    for r in rows:
        modes[str(r["failure_mode"])] = modes.get(str(r["failure_mode"]), 0) + 1
    summary = {
        "instrument": "scripts/diag_exp014.py",
        "purpose": "H-4e-prime replay self-test on EXP-013's frozen 60-trajectory corpus "
                   "(read-only)",
        "corpus": "EXP-013", "trajectories": len(rows),
        "replay_and_token_agree": agree,
        "failure_mode_counts": modes,
        "seal_floor_before": "INTACT" if not before else "FAILED",
        "seal_floor_after": "INTACT" if not after else "FAILED",
        "problems": problems,
        "rows": rows,
    }
    PROBES013.mkdir(parents=True, exist_ok=True)
    outp = PROBES013 / "diag_exp014_selftest.json"
    outp.write_text(json.dumps(summary, indent=1) + "\n")
    print(f"\nSELFTEST: {agree}/{len(rows)} trajectories replay to their recorded exit AND token; "
          f"failure_mode counts {modes}; wrote {outp.relative_to(LAB)}")
    if problems:
        print("SELFTEST: PROBLEMS")
        for p in problems:
            print(f"  ! {p}")
        return 1
    print("SELFTEST: OK — the replay instrument reproduces EXP-013's whole frozen corpus "
          "(read-only: EXP-011/012/013/014 seals, verdicts and artifacts untouched).")
    return 0


def main():
    args = sys.argv[1:]
    if "-h" in args or "--help" in args:
        print(__doc__.strip())
        return 0
    if "--selftest" in args:
        if len(args) != 1:
            print(f"--selftest takes no further arguments (got {args[1:]})")
            return 2
        return selftest()
    corpus = "EXP-014"
    rest = list(args)
    if "--corpus" in rest:
        i = rest.index("--corpus")
        if i + 1 >= len(rest):
            print(f"--corpus needs a corpus name (known: {sorted(CORPORA)})")
            return 2
        corpus = rest[i + 1]
        del rest[i:i + 2]
    # An unrecognised argument must not fall through to a default corpus: a replay nobody asked
    # for must not run, least of all beside a paid draw (diag_exp012's lesson, 2026-09-13).
    if rest:
        print(f"unrecognised argument(s) {rest} — nothing was replayed. Usage:\n"
              "  python3 scripts/diag_exp014.py --selftest        # EXP-013's 60, 60/60 expected\n"
              "  python3 scripts/diag_exp014.py --corpus EXP-014  # EXP-014's own corpus")
        return 2
    if corpus not in CORPORA:
        print(f"unknown corpus {corpus!r} (known: {sorted(CORPORA)})")
        return 2
    rows = run_corpus(corpus)
    agree = sum(1 for r in rows if r["replay_agrees"] and r["token_agrees"])
    print(f"\n{corpus}: {agree}/{len(rows)} replay to their recorded exit and token")
    return 0 if agree == len(rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())
