#!/usr/bin/env python3
"""diag_exp015.py — EXP-015's replay instrument (H-4e') and the corpus-agnostic re-derivation.

WHY THIS EXISTS. EXP-015's gate clause H-4e' is *blocking*, and in LIVE mode the gate does not
trust the replay fields it is handed: every scored record must name the trajectory it was read
from, the file must hash to that digest, its position (`exp015.instance/arm/draw`) must match
where it is scored, and a FRESH run of this instrument on the sealed instance must reproduce the
record's exit, token, vector and failure_mode, with every replayed per-property reading a member
of that property's recorded reading set (`benchmark_gate_015._live_trajectory_problems`). The
gate imports THIS module by name and calls `replay(traj, task_src)`: if this file is absent the
gate refuses a live record rather than inventing the ground truth it cannot derive.

MACHINERY, AND WHAT IS DELIBERATELY NOT REUSED. The reconstruction (rebuild the arm's FINAL file
state in the runner's own order, run the instance's frozen `check/check.py`, then the same pytest
invocation `check.py` runs internally, and classify `failure_mode` at the recording site's terms)
is the generalised instrument built for EXP-012, imported read-only. `rebuild`,
`run_frozen_checker`, `run_frozen_spec`, `failing_properties`, `classify` and `properties` are
taken from it verbatim; no copy of a 400-line instrument is kept in step with its original.

**THE ONE DELTA, AND WHY IT IS NOT OPTIONAL (measured 2026-09-16, $0.00).** The frozen token
guard is namespace-scoped: `run_exp011.VERDICT_TOKEN = re.compile(r"\\bJ01A\\d-(?:PASS|FAIL)\\b")`.
The F-01 family's frozen checker prints `F01-PASS` / `F01-FAIL <ids>` and the gate's own
`CHECKER_TOKENS = ("F01-PASS", "F01-FAIL")`. Pushed through the frozen reader, a rendered F-01
FAIL reads as **no token at all** — i.e. CRASHED / void evidence:

    $ <venv>/python check/check.py            # in a copy of tasks/F-01/x-01
    F01-FAIL FAILED check/spec_f01.py::test_iii_transient_refusal_still_commits_once | ...  (exit 1)
    run_exp011.verdict_token(<that verdict>)  ->  None

Every EXP-015 record would have been read as a void: a gate that refuses every record is not a
strict gate, it is a broken one. This instrument therefore carries its OWN `VERDICT_TOKEN_015`
reader over the F-01 namespace, and `--selftest` asserts the delta live on the family itself (all
30 sealed instances render `F01-FAIL` and the J01A guard reads `None` on every one of them) so it
can never silently stop being true. The frozen J01A pattern is tried only as a SECOND pattern, so
the two floor corpora (which recorded J01A tokens) can still be re-derived through this same
reader — a token comparison of `None == None` on both sides would prove nothing (see the note on
`TOKEN_PATTERNS`). Nothing frozen is edited: this is a NEW instrument with a documented scope, not
a change to `run_exp011`, and `run_exp015.py` must carry the same reader for the recording path (a
runner reading `E.checker_state` would record CRASHED for every paid draw — `run_exp014.run_solo_013`
sets `checker.verdict_marker` from `E.verdict_token`, and `derive_record_014` reads it back through
`E.checker_state`).

READ-ONLY. Zero model calls, no lane key, no network, no frozen tree written, nothing re-scored.
`--selftest` re-verifies the seal floor (EXP-011/012/013/014 seals + EXP-015's own seal and copy
manifest) before and after, and re-derives the recorded exits of the two frozen corpora the
brief's section 10.4 names: EXP-013's 60 and EXP-014's 60.

Usage:
  python3 scripts/diag_exp015.py --selftest          # EXP-013's 60 + EXP-014's 60 + the F-01 corpus
  python3 scripts/diag_exp015.py --corpus EXP-014    # same replay, table only
  python3 scripts/diag_exp015.py --corpus EXP-015    # EXP-015's own store (after live runs)
  python3 scripts/diag_exp015.py --token-check       # the F-01 read on all 30 sealed instances, $0.00
"""
from __future__ import annotations

import json
import re
import shutil
import sys
import tempfile
import time
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(LAB / "scripts"))

import diag_exp012 as D12   # noqa: E402  the corpus-agnostic replay machinery (read-only)
import freeze_exp015 as FZ  # noqa: E402  the keeper of EXP-015's seal + copy manifest
import run_exp011 as E      # noqa: E402  read-only: the frozen (J01A-scoped) token guard

EXP015 = LAB / "experiments" / "EXP-015"
FAMILY = "F-01"
FAMILY_ROOT = EXP015 / "tasks" / FAMILY
PROBES = EXP015 / "probes"

CORPORA = {
    "EXP-011": (LAB / "experiments" / "EXP-011" / "trajectories",
                LAB / "experiments" / "EXP-011" / "tasks"),
    "EXP-012": (LAB / "experiments" / "EXP-012" / "trajectories",
                LAB / "experiments" / "EXP-012" / "tasks"),
    "EXP-013": (LAB / "experiments" / "EXP-013" / "trajectories",
                LAB / "experiments" / "EXP-013" / "tasks"),
    "EXP-014": (LAB / "experiments" / "EXP-014" / "trajectories",
                LAB / "experiments" / "EXP-014" / "tasks"),
    "EXP-015": (EXP015 / "trajectories", EXP015 / "tasks"),
}
# The two corpora the registration names as this instrument's floor (brief section 10.4).
FLOOR_CORPORA = ("EXP-013", "EXP-014")
FLOOR_N = 60

# ------------------------------------------------------------------ the token reader ---
# TWO namespaces, in this order. (1) EXP-015's own: the family's frozen checker prints
# `F01-PASS` / `F01-FAIL <ids>` and the gate's `CHECKER_TOKENS = ("F01-PASS", "F01-FAIL")`.
# (2) The frozen J01A scope (`run_exp011.VERDICT_TOKEN`), included for ONE reason: the floor
# corpora this instrument must reproduce (EXP-013's 60 and EXP-014's 60) recorded J01A tokens, and
# a self-test whose token comparison is `None == None` on both sides proves nothing at all — the
# `all([])` defect in another coat. Reading a J01A token here does not re-open or re-score
# EXP-013/014; it is the same replay with an honest reading of the namespace on disk.
#
# The delta that matters is asserted live on the family itself: pushed through the J01A scope
# ALONE, a rendered F-01 verdict reads as no token (CRASHED / void evidence). That is why the
# runner must carry this reader too — `run_exp014.run_solo_013` sets `checker.verdict_marker` from
# `E.verdict_token`, so a runner reusing it unchanged would record every EXP-015 draw as a void.
VERDICT_TOKEN_015 = re.compile(r"\bF01-(?:PASS|FAIL)\b")
TOKEN_PATTERNS = (VERDICT_TOKEN_015, E.VERDICT_TOKEN)


def verdict_token(*texts):
    """The checker's own verdict token from whichever namespace it was printed in, or None."""
    for t in texts:
        for pat in TOKEN_PATTERNS:
            m = pat.search(t or "")
            if m:
                return m.group(0)
    return None


def _verdict_text(d):
    """The trajectory's verdict text (both trajectory shapes; same fields as the frozen reader)."""
    return d["checker_verdict"] if "checker_verdict" in d else d["checker"]["output_tail"]


def _exit_code(d):
    """Solo trajectories carry `checker.exit_code`; ours carry `checker_exit` (frozen reader's own
    rule, restated because the frozen helper is J01A-adjacent only in the token sense)."""
    return d["checker_exit"] if "checker_exit" in d else d["checker"]["exit_code"]


def recorded_token(d):
    """The checker's verdict token as RECORDED in a trajectory slot (marker field first: a real
    FAIL line is ~600 chars and `checker.output_tail` keeps only the last 500)."""
    ck = d.get("checker")
    return verdict_token(d.get("checker_marker"),
                         ck.get("verdict_marker") if isinstance(ck, dict) else None,
                         _verdict_text(d))


# ---------------------------------------------------------------- the re-exported surface ---
# Read-only re-exports: the gate calls `replay` and `properties` (and the runner uses the rest).
rebuild = D12.rebuild
run_frozen_checker = D12.run_frozen_checker
run_frozen_spec = D12.run_frozen_spec
failing_properties = D12.failing_properties
classify = D12.classify
properties = D12.properties


def instance_of(traj):
    """The sealed instance this trajectory belongs to: its own stamped position, never inferred
    from a directory walk. The filename prefix is the fallback for a harness-written record."""
    pos = traj.get("exp015") or {}
    inst = pos.get("instance")
    if isinstance(inst, str) and inst:
        return inst
    m = re.match(r"([xy]-\d{2})-", Path(traj.get("_file", "")).name)
    if not m:
        raise RuntimeError(f"trajectory carries no instance (exp015.instance) and its name is not "
                           f"instance-prefixed: {Path(traj.get('_file', '')).name!r}")
    return m.group(1)


def instance_or_none(traj):
    """`instance_of` for a corpus that also carries the pre-EXP-015 (J-01) trajectories: those have
    no instance and are recorded as such, rather than the whole replay dying on a label. The floor
    corpora are replayed through THIS `replay`, so this must not be a special case at the call
    site — it is the same reading with an honestly absent field."""
    try:
        return instance_of(traj)
    except RuntimeError:
        return None


def replay(traj, task_src):
    """Re-derive one trajectory's final state off its own emitted files.

    A port of `diag_exp012.replay` with ONE delta: the verdict token is read from the F-01
    namespace (`VERDICT_TOKEN` above) instead of the frozen J01A-scoped guard. Everything else —
    the rebuild order, the frozen checker, the raw spec run, the property extraction, the
    failure-mode classification — is the shared instrument's own code, called, not copied.
    """
    props = properties(task_src)
    tmp = Path(tempfile.mkdtemp(prefix=f"diag015-{Path(traj.get('task', 'x')).name[:18]}-"))
    try:
        workdir = tmp / "task"
        shutil.copytree(task_src, workdir)
        written = rebuild(traj, task_src, workdir)
        verdict, exit_code = run_frozen_checker(workdir)
        raw = run_frozen_spec(workdir) if exit_code != 0 else ""
        tok = verdict_token(verdict, raw)
        failed = failing_properties(verdict, raw, props)
        mode, basis = classify(exit_code, tok, verdict, raw, failed, props)
        if tok is not None and tok.endswith("PASS"):
            vec = {p: True for p in props}
            failed = []
        elif mode == "COLLECTION":
            vec = {p: False for p in props}     # nothing rendered as passing
        elif tok is not None and tok.endswith("FAIL"):
            vec = {p: (p not in failed) for p in props}
        else:
            vec = {p: False for p in props}     # no verdict rendered: nothing is a pass
        return {
            "trajectory": Path(traj.get("_file", "")).name,
            "arm": traj.get("arm"),
            "instance": instance_or_none(traj),
            "recorded_exit": _exit_code(traj),
            "recorded_token": recorded_token(traj),
            "replayed_exit": exit_code,
            "replayed_token": tok,
            "replay_agrees": _exit_code(traj) == exit_code,
            "token_agrees": recorded_token(traj) == tok,
            "vector": vec,
            "failing": failed,
            "failure_mode": mode,
            "failure_mode_basis": basis,
            "files_rebuilt": sorted(written),
            "e_lines": [ln.strip() for ln in raw.splitlines() if ln.strip().startswith("E ")][:3],
            "verdict_tail": verdict[-240:],
        }
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def replay_file(path, tasks_root):
    """One trajectory file. EXP-015's store is instance-scoped (`tasks/F-01/<instance>`), so the
    instance comes from the trajectory's own stamped position; the J01A corpora keep the frozen
    `tasks/<task_id>/<attempt>` layout and are replayed through the same `replay`."""
    p = Path(path)
    traj = json.loads(p.read_text())
    traj["_file"] = str(p)
    if "exp015" in traj or re.match(r"[xy]-\d{2}-", p.name):
        task_src = Path(tasks_root) / FAMILY / instance_of(traj)
    else:
        task_src = Path(tasks_root) / D12.task_id_of(traj) / D12.attempt_of(traj)
    return replay(traj, task_src)


def seal_floor():
    """EXP-011/012/013/014 seals INTACT + EXP-015's own seal and copy manifest (the floor)."""
    return FZ.source_problems()


# ------------------------------------------------------------------- the F-01 token check ---

def token_check(verbose=True):
    """All 30 sealed instances: the frozen checker renders the F-01 token, and the frozen
    (J01A-scoped) guard reads None on it. $0.00, /tmp copies only, no trajectory required.

    This is the negative control for the whole instrument: it exercises the token namespace
    end to end on the family the experiment actually runs, so the delta recorded in this file's
    docstring is a live assertion rather than a paragraph.
    """
    rows, problems = [], []
    for snap in FZ.SNAPSHOTS:
        instance = snap.split("/", 1)[1]
        src = FAMILY_ROOT / instance
        if not (src / "check" / "check.py").exists():
            problems.append(f"{instance}: no frozen checker")
            continue
        tmp = Path(tempfile.mkdtemp(prefix=f"diag015-token-{instance}-"))
        try:
            wd = tmp / "task"
            shutil.copytree(src, wd)
            verdict, rc = run_frozen_checker(wd)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        ours = verdict_token(verdict)
        theirs = E.verdict_token(verdict)
        rows.append({"instance": instance, "exit": rc, "token": ours,
                     "frozen_j01a_reader": theirs,
                     "e_lines": [ln.strip() for ln in verdict.splitlines()
                                 if ln.strip().startswith("E ")][:1],
                     "tail": verdict[-160:]})
        if rc != 1:
            problems.append(f"{instance}: the frozen instance exits {rc}, expected 1 (it must FAIL)")
        if ours != "F01-FAIL":
            problems.append(f"{instance}: this reader reads token {ours!r}, expected 'F01-FAIL'")
        if theirs is not None:
            problems.append(f"{instance}: the frozen J01A guard read {theirs!r} on an F-01 "
                            "verdict — the delta this instrument carries is no longer the one "
                            "measured on 2026-09-16")
        if verbose:
            print(f"  {instance:6} exit={rc} token={ours!r:10} frozen_reader={theirs!r}")
    return rows, problems


# ------------------------------------------------------------------------- the corpora ---

def run_corpus(name, verbose=True):
    traj_dir, tasks_root = CORPORA[name]
    files = sorted(traj_dir.glob("*.json"))
    out = []
    for p in files:
        t0 = time.monotonic()
        r = replay_file(p, tasks_root)
        r["replay_seconds"] = round(time.monotonic() - t0, 2)
        out.append(r)
        if verbose:
            print(f"  {r['trajectory']:46} rec_exit={r['recorded_exit']} "
                  f"rep_exit={r['replayed_exit']} agree={r['replay_agrees']} "
                  f"tok_agree={r['token_agrees']} mode={str(r['failure_mode']):10} "
                  f"failing={','.join(x.split('_')[1] for x in r['failing']) or '-'}")
    return out


def selftest():
    """PROVE the instrument on the corpora the brief's section 10.4 names, at $0.00, before a
    single EXP-015 draw is paid for: EXP-013's 60 and EXP-014's 60 recorded exits/tokens, plus the
    F-01 token namespace asserted live on all 30 sealed instances."""
    t0 = time.monotonic()
    problems = []
    before = seal_floor()
    if before:
        problems += [f"seal floor: {p}" for p in before]
    print("seal floor: EXP-011/012/013/014 seals + EXP-015's own seal and copy manifest "
          f"-> {'OK' if not before else 'FAILED'}")

    summary = {"instrument": "scripts/diag_exp015.py",
               "purpose": "H-4e' replay self-test: EXP-013's 60 and EXP-014's 60 frozen "
                          "trajectories re-derived to their recorded exit AND token, plus the "
                          "F-01 token namespace asserted on the sealed family (read-only)",
               "token_namespace": VERDICT_TOKEN_015.pattern,
               "token_patterns_tried": [p.pattern for p in TOKEN_PATTERNS],
               "frozen_reader_pattern": E.VERDICT_TOKEN.pattern,
               "corpora": {}, "problems": []}

    # 1-2. the two floor corpora
    for name in FLOOR_CORPORA:
        rows = run_corpus(name)
        if len(rows) != FLOOR_N:
            problems.append(f"{name} corpus has {len(rows)} trajectories; the recorded corpus "
                            f"has {FLOOR_N}")
        for r in rows:
            if not r["replay_agrees"]:
                problems.append(f"{name}/{r['trajectory']}: replayed exit {r['replayed_exit']} != "
                                f"recorded {r['recorded_exit']}")
            if not r["token_agrees"]:
                problems.append(f"{name}/{r['trajectory']}: replayed token "
                                f"{r['replayed_token']!r} != recorded {r['recorded_token']!r}")
            if not r["files_rebuilt"]:
                problems.append(f"{name}/{r['trajectory']}: rebuild captured no emitted file")
        agree = sum(1 for r in rows if r["replay_agrees"] and r["token_agrees"])
        toks = sum(1 for r in rows if r["recorded_token"] is not None)
        summary["corpora"][name] = {"trajectories": len(rows), "replay_and_token_agree": agree,
                                    "recorded_tokens_read": toks, "rows": rows}
        if toks == 0:
            problems.append(f"{name}: NOT ONE recorded token was read — the token comparison in "
                            f"this corpus is vacuous (None == None), which is not a self-test")
        print(f"\n{name}: {agree}/{len(rows)} replay to their recorded exit AND token "
              f"(floor: {FLOOR_N}/{FLOOR_N}); {toks}/{len(rows)} carried a readable recorded token")

    # 3. the F-01 namespace, live on the family this experiment runs
    print("\nF-01 TOKEN CHECK (all 30 sealed instances; the frozen J01A guard must read None):")
    rows, tprobs = token_check()
    summary["f01_token_check"] = {
        "instances": len(rows), "rendered_f01_fail": sum(1 for r in rows if r["token"] == "F01-FAIL"),
        "frozen_reader_none": sum(1 for r in rows if r["frozen_j01a_reader"] is None), "rows": rows}
    problems += tprobs
    if len(rows) != 30:
        problems.append(f"the F-01 token check ran on {len(rows)} instances, expected 30")

    after = seal_floor()
    if after:
        problems += [f"seal floor after the run: {p}" for p in after]

    summary["seal_floor_before"] = "INTACT" if not before else "FAILED"
    summary["seal_floor_after"] = "INTACT" if not after else "FAILED"
    summary["seconds"] = round(time.monotonic() - t0, 1)
    summary["problems"] = problems
    PROBES.mkdir(parents=True, exist_ok=True)
    outp = PROBES / "diag_exp015_selftest.json"
    outp.write_text(json.dumps(summary, indent=1) + "\n")
    print(f"\nSELFTEST: EXP-013 {summary['corpora'].get('EXP-013', {}).get('replay_and_token_agree')}/"
          f"{FLOOR_N}, EXP-014 {summary['corpora'].get('EXP-014', {}).get('replay_and_token_agree')}/"
          f"{FLOOR_N} reproduced; F-01 token on "
          f"{summary['f01_token_check']['rendered_f01_fail']}/30 sealed instances "
          f"(frozen guard None on {summary['f01_token_check']['frozen_reader_none']}/30); wrote "
          f"{outp.relative_to(LAB)} in {summary['seconds']}s")
    if problems:
        print("SELFTEST: PROBLEMS")
        for p in problems[:40]:
            print(f"  ! {p}")
        return 1
    print("SELFTEST: OK — the replay instrument reproduces both frozen floor corpora "
          "(60/60 each) and reads the F-01 namespace the family actually emits. Read-only: "
          "EXP-007…014 seals, verdicts and artifacts untouched.")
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
    if "--token-check" in args:
        rows, probs = token_check()
        print(f"\nF-01 token check: {len(rows)} instance(s), "
              f"{sum(1 for r in rows if r['token'] == 'F01-FAIL')} rendered F01-FAIL, "
              f"{sum(1 for r in rows if r['frozen_j01a_reader'] is None)} with the frozen J01A "
              f"reader reading None")
        for p in probs:
            print(f"  ! {p}")
        return 0 if not probs else 1
    corpus = "EXP-015"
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
              "  python3 scripts/diag_exp015.py --selftest        # EXP-013's 60 + EXP-014's 60 + F-01\n"
              "  python3 scripts/diag_exp015.py --corpus EXP-015  # EXP-015's own corpus\n"
              "  python3 scripts/diag_exp015.py --token-check     # the F-01 read, 30 instances")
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
