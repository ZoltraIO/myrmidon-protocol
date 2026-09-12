#!/usr/bin/env python3
"""diag_test_iv.py — the `test_iv` diagnostic (SYN-010 §4 standing change).

`test_iv_persistent_failure_surfaced_and_bounded` failed in 5 of 7 EXP-011 arms.
A property that dies under five different treatments is either (a) the task pair's
binding constraint, (b) a property the arms are never told about, or (c) a property
the arms cannot satisfy with the file set they are allowed to touch. The results
tables cannot tell those apart; this reads the recorded emissions.

What it does, per EXP-011 trajectory (read-only over the corpus):
  1. rebuild that arm's FINAL file state in a /tmp copy, using the runner's own
     application order (A arms: `replay_cold_files`; C arms: every parsed worker
     emission across rounds, last write wins — identical to run_exp011's `fixed`),
  2. run the snapshot's FROZEN `check/check.py`, then its own raw pytest
     invocation (byte-identical command, run_exp011.run_checker's second leg),
  3. pull test_iv's `E ` lines and classify which of its three assertions fired.

Zero model calls, no lane key, no network, no frozen tree written, nothing
re-scored. Diagnostic only: EXP-011's verdict is PARK and stays PARK.

Usage:
  python3 scripts/diag_test_iv.py            # all EXP-011 trajectories
  python3 scripts/diag_test_iv.py --json     # machine record to research/traces/
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(LAB / "scripts"))

import run_exp011 as E  # noqa: E402
import run_exp008 as R  # noqa: E402

TRAJ = LAB / "experiments" / "EXP-011" / "trajectories"
OUT = LAB / "research" / "traces" / "test_iv_diagnostic.json"

# test_iv's three assertions, in the order the spec makes them.
CLAUSES = [
    ("(iv) retry loop unbounded (still running after 5 s)", "loop_hangs"),
    ("(iv) persistent failure was swallowed", "swallowed"),
    ("(iv) retry count unbounded", "count_unbounded"),
]

TEST_IV = "test_iv_persistent_failure_surfaced_and_bounded"


def attempt_of(traj: dict) -> str:
    """'J-01-attempt-2' -> 'attempt-2' (the trajectory's own field, never inferred)."""
    task = traj.get("task") or ""
    m = re.search(r"(attempt-\d+)", task)
    if not m:
        raise SystemExit(f"trajectory carries no attempt id: {task!r}")
    return m.group(1)


def rebuild(traj: dict, workdir: Path) -> dict:
    """The arm's final file state, in the runner's own order. Returns {file: body}."""
    task_src = E.frozen_task_src(traj["task"].split("-attempt-")[0], attempt_of(traj))
    regions = E.regions_of(task_src)
    written: dict[str, str] = {}
    kind = traj.get("arm_kind", "")
    if "colony" in kind:
        for rnd in traj.get("rounds") or []:
            for w in rnd.get("workers") or []:
                fname = w.get("file")
                if not fname or not w.get("parsed"):
                    continue
                body, _lvl = R.extract_file_absorber(w.get("content") or "", fname)
                if body is None:
                    body = R.extract_file(w.get("content") or "", fname)
                if body:
                    (workdir / fname).write_text(body)
                    written[fname] = body
    else:
        written = E.replay_cold_files(traj.get("content") or "", regions,
                                      task_src, workdir)
    return written


def raw_pytest(workdir: Path) -> str:
    specs = sorted((workdir / "check").glob("spec_*.py"))
    if len(specs) != 1:
        raise SystemExit(f"expected one frozen spec, got {specs}")
    spec = specs[0].relative_to(workdir)
    proc = subprocess.run([E.resolve_python(), "-m", "pytest", str(spec), "-q",
                           "-p", "no:cacheprovider"],
                          cwd=workdir, capture_output=True, text=True, timeout=180)
    return proc.stdout + proc.stderr


def section_for(output: str, node: str) -> str:
    """The FAILURES block for one test node (from '____ node ____' to the next rule)."""
    lines = output.splitlines()
    start = None
    for i, ln in enumerate(lines):
        if ln.startswith("____") and node in ln:
            start = i
            break
    if start is None:
        return ""
    body = []
    for ln in lines[start + 1:]:
        if ln.startswith("____") or ln.startswith("===="):
            break
        body.append(ln)
    return "\n".join(body)


def classify(e_lines: list[str]) -> tuple[str, str]:
    """Which of test_iv's three assertions fired?

    Classified from the pytest `E ` lines ONLY. The FAILURES block also prints the
    test's own source, so every assertion string appears in the raw section text;
    classifying on the section would tag every failure as the first clause (found by
    running this diagnostic on EXP-011's own arms — the first cut mislabelled the
    two 'swallowed' arms as 'loop_hangs').
    """
    blob = "\n".join(e_lines)
    for msg, tag in CLAUSES:
        if msg in blob:
            return tag, msg
    return "UNCLASSIFIED", ""


def _state(traj_path: Path, files: list[str]) -> dict[str, str]:
    """{file: body} for the named files, from one trajectory's recorded emissions."""
    traj = json.loads(traj_path.read_text())
    tmp = Path(tempfile.mkdtemp(prefix="diag-compose-"))
    try:
        task_id = traj["task"].split("-attempt-")[0]
        workdir = tmp / task_id
        shutil.copytree(E.frozen_task_src(task_id, attempt_of(traj)), workdir)
        written = rebuild(traj, workdir)
        return {f: written[f] for f in files if f in written}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def compose() -> int:
    """The union test: do two arms that each FAILED fix disjoint halves of the task?

    Every arm failed 1 property of the 5. If arm X's failure and arm Y's failure are
    different properties, then the *union* of their recorded emissions is a state no
    single arm reached. Recombining recorded emissions in /tmp is not a re-run and not
    a re-score: it asks whether the residual failure is a property the arm lacked or a
    property its own file set could not express.
    """
    A = TRAJ / "A_R1-J-01-attempt-2-mimo-v2.5.json"
    C = TRAJ / "C_single-J-01-attempt-2-mimo-v2.5.json"
    files = ["app/ingestor.py", "app/journal.py", "app/registry.py"]
    Ast = _state(A, files)
    Cst = _state(C, files)
    print(f"A_R1 rebuilds {sorted(Ast)}")
    print(f"C_single rebuilds {sorted(Cst)}")

    combos = [
        ("A_R1 as recorded", Ast),
        ("C_single as recorded", Cst),
        ("union: C_single[journal,registry] + A_R1[ingestor]",
         {**{f: b for f, b in Cst.items() if f != "app/ingestor.py"},
          **{f: b for f, b in Ast.items() if f == "app/ingestor.py"}}),
        ("swap: A_R1[journal,registry] + C_single[ingestor]",
         {**{f: b for f, b in Ast.items() if f != "app/ingestor.py"},
          **{f: b for f, b in Cst.items() if f == "app/ingestor.py"}}),
    ]
    rows = []
    for label, state in combos:
        tmp = Path(tempfile.mkdtemp(prefix="diag-compose-run-"))
        try:
            task_src = E.frozen_task_src("J-01", "attempt-2")
            workdir = tmp / "J-01"
            shutil.copytree(task_src, workdir)
            for fname, body in state.items():
                (workdir / fname).write_text(body)
            verdict, exit_code, _raw = E.run_checker(workdir)
            nodes = sorted(set(re.findall(r"(test_[a-z_]+)", verdict)))
            rows.append({"composition": label, "exit": exit_code,
                         "failed_nodes": nodes, "verdict_tail": verdict[-200:]})
            print(f"  exit={exit_code}  failed={nodes or 'NONE'}  <- {label}")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    if "--json" in sys.argv:
        OUT.parent.mkdir(parents=True, exist_ok=True)
        prior = json.loads(OUT.read_text()) if OUT.exists() else {}
        prior["composition"] = rows
        OUT.write_text(json.dumps(prior, indent=2))
        print(f"appended composition to {OUT.relative_to(LAB)}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--compose", action="store_true",
                    help="union test over recorded emissions (zero live calls)")
    args = ap.parse_args()
    if args.compose:
        return compose()

    calls: list[dict] = []
    for p in sorted(TRAJ.glob("*.json")):
        traj = json.loads(p.read_text())
        attempt = attempt_of(traj)
        tmp = Path(tempfile.mkdtemp(prefix=f"diag-testiv-{p.stem[:20]}-"))
        try:
            task_id = traj["task"].split("-attempt-")[0]
            workdir = tmp / task_id
            shutil.copytree(E.frozen_task_src(task_id, attempt), workdir)
            written = rebuild(traj, workdir)
            verdict, exit_code, _raw = E.run_checker(workdir)
            raw = raw_pytest(workdir) if exit_code != 0 else ""
            sec = section_for(raw, TEST_IV) if TEST_IV in raw else ""
            e_lines = [l.strip() for l in sec.splitlines() if l.strip().startswith("E ")]
            tag, msg = classify(e_lines) if e_lines else ("test_iv_passed", "")
            calls.append({
                "file": p.name,
                "arm": traj.get("arm"),
                "arm_label": traj.get("arm_label"),
                "attempt": attempt,
                "recorded_exit": traj.get("checker_exit", traj.get("checker", {}).get("exit_code")),
                "replayed_exit": exit_code,
                "replay_agrees": (traj.get("checker_exit",
                                            (traj.get("checker") or {}).get("exit_code"))
                                  == exit_code),
                "files_rebuilt": sorted(written),
                "failing_nodes": sorted(set(re.findall(r"(test_[a-z_]+)", verdict))),
                "test_iv_tag": tag,
                "test_iv_message": msg,
                "test_iv_E_lines": e_lines[:4],
                "replayed_verdict": verdict[-220:],
            })
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    if args.json:
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(json.dumps({"diagnostic": TEST_IV, "arms": calls}, indent=2))
        print(f"wrote {OUT.relative_to(LAB)}")

    print(f"\n{'arm':16} {'attempt':10} {'rc':>3} {'agree':>5} {'test_iv':18} message / nodes")
    for c in calls:
        print(f"{str(c['arm']):16} {c['attempt']:10} {c['replayed_exit']:>3} "
              f"{str(c['replay_agrees']):>5} {c['test_iv_tag']:18} "
              f"{(c['test_iv_message'] or ', '.join(c['failing_nodes']))[:60]}")
    print("\n--- details ---")
    for c in calls:
        print(f"\n{c['file']}")
        print(f"  replayed rc={c['replayed_exit']} (recorded {c['recorded_exit']}), "
              f"nodes={c['failing_nodes']}, files={c['files_rebuilt']}")
        if c["test_iv_E_lines"]:
            print("  E:", " || ".join(c["test_iv_E_lines"]))
        elif c["test_iv_tag"] == "test_iv_passed":
            print("  test_iv PASSED on the rebuilt state (its arm failed another node)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
