#!/usr/bin/env python3
"""diag_exp012.py — EXP-012's replay instrument (the generalised `test_iv` diagnostic).

WHY THIS EXISTS. EXP-012's gate clause H-4e is *blocking*: every trajectory's final state
must be re-derivable from the files the arm actually emitted, and the re-derivation must
agree with what the arm recorded (`replayed_exit == recorded_exit`,
`replayed_vector == recorded_vector`). This file is that re-derivation, and it is also the
only place the five-property vector is ever read off a live state: the frozen checker
(`check/check.py`) prints one verdict token and its own condensing summary, so the
per-property reading has to come from the frozen spec run directly.

WHAT IT DOES, per trajectory (read-only over the corpus):
  1. rebuilds the arm's FINAL file state in a /tmp copy, using the runner's own application
     order (solo arms: `run_exp011.replay_cold_files`; colony arms: every parsed worker
     emission across rounds, last write wins — identical to `run_exp011.run_c_debug`'s
     `fixed` dict);
  2. runs the snapshot's FROZEN `check/check.py` for the verdict line, then the SAME pytest
     invocation `check.py` uses internally (`<py> -m pytest check/spec_<tag>.py -q
     -p no:cacheprovider`) for the raw per-property result — the frozen checker's own
     printed summary carries no `E ` line;
  3. derives the five-property vector, extracts the first `E ` assertion line, and
     classifies `failure_mode` AT THE RECORDING SITE's terms (brief section 3.2):
       * COLLECTION — the output contains `ERROR collecting` / `Interrupted: N error during
         collection` (no per-property result rendered, so nothing is recorded as passing);
       * PROPERTY   — a token-bearing non-zero-exit run whose failing set names at least one
         of the frozen spec's own properties (the raw `E ` line is taken when available);
       * None       — a run with no verdict token stays CRASHED/VOID evidence (never a FAIL,
         the EXP-011 AMEND-001 guard), and a token-bearing FAIL that names no property is
         left UNCLASSIFIED rather than guessed into a mode (the gate's H-4d parks on it).

Zero model calls, no lane key, no network, no frozen tree written, nothing re-scored.
EXP-011's verdict is PARK and stays PARK: `--selftest` reads its trajectories as a corpus
to prove the instrument reproduces their recorded exits (the `diag_test_iv.py` 11/11 test),
and re-verifies EXP-011's seal INTACT before and after.

Usage:
  python3 scripts/diag_exp012.py --selftest          # EXP-011's 11 trajectories, 11/11 expected
  python3 scripts/diag_exp012.py --corpus EXP-011    # same replay, table only
  python3 scripts/diag_exp012.py --corpus EXP-012    # EXP-012's own corpus (after live runs)
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(LAB / "scripts"))

import run_exp008 as R   # noqa: E402  frozen absorber/extractors, single source of truth
import run_exp011 as E   # noqa: E402  frozen runner plumbing (application order)

EXP012 = LAB / "experiments" / "EXP-012"
TASKS012 = EXP012 / "tasks"
PROBES012 = EXP012 / "probes"

CORPORA = {
    "EXP-011": (LAB / "experiments" / "EXP-011" / "trajectories",
                LAB / "experiments" / "EXP-011" / "tasks"),
    "EXP-012": (EXP012 / "trajectories", TASKS012),
}

COLLECTION_RE = re.compile(r"ERROR collecting|Interrupted:\s*\d+\s*error during collection")
CHECKER_TIMEOUT_S = 200          # the frozen runner's own subprocess cap; unchanged


# ------------------------------------------------------------------ corpus paths ---

def speculation_specs(task_src):
    specs = sorted((task_src / "check").glob("spec_*.py"))
    if len(specs) != 1:
        raise RuntimeError(f"expected exactly one frozen spec under {task_src}/check, got {specs}")
    return specs[0]


def properties(task_src):
    """The frozen spec's property node names, in spec order (never typed by hand)."""
    names = re.findall(r"^def (test_\w+)", speculation_specs(task_src).read_text(), flags=re.M)
    if len(names) != 5:
        raise RuntimeError(f"frozen spec declares {len(names)} properties, expected 5: {names}")
    return names


def attempt_of(traj):
    """'J-01-attempt-2' -> 'attempt-2' (the trajectory's own field, never inferred)."""
    m = re.search(r"(attempt-\d+)", traj.get("task") or "")
    if not m:
        raise RuntimeError(f"trajectory carries no attempt id: {traj.get('task')!r}")
    return m.group(1)


def task_id_of(traj):
    return (traj.get("task") or "").split("-attempt-")[0]


# ------------------------------------------------------------------ the replay ---

# AMEND-003 (2026-09-13, instrument-only, declared BEFORE any EXP-013 result and changing no
# threshold, no verdict, no gate clause). The repair-reprompt marker the frozen harness writes
# between a worker's unparseable first reply and the reply it re-prompts:
#   run_exp011/run_exp012:  content = content + "\n\n[repair-reprompt applied]\n" + content2
# THE DEFECT THIS NAMES. The runner does NOT materialise that concatenation: on the repair path
# it writes `parsed = R.extract_file(content2, fname)` -- the SECOND reply alone. A trajectory
# therefore records a text the arm never wrote, and extracting from it is not the same
# extraction: `extract_file`'s regex is non-greedy, so an unterminated fence inside the first
# reply runs across the marker and closes inside the second, swallowing the marker into the file
# body -- a syntax error the live run never had. Every corpus that has ever carried the marker
# (EXP-011 x1, EXP-012 x17, and EXP-013's first repaired PASS) recorded a FAIL, so the
# `replayed_exit == recorded_exit` clause agreed BY ACCIDENT (1 == 1) and the divergence stayed
# invisible until the first repaired run PASSED (2026-09-13, EXP-013 R3 draw 2: live
# `J01A2-PASS` exit 0, replayed `J01A2-FAIL` exit 1 with the marker printed at journal.py line
# 34). This is the same defect family as the two instruments EXP-012's first exit-0 PASS
# exposed: a reading that had only ever been taken on failures.
# THE REPAIR: on a marker-bearing worker, extract from the POST-marker segment -- the text the
# runner actually parsed -- with the same strict call the runner used (NOT the absorber fallback,
# which the runner does not apply on this path).
REPAIR_MARKER = "[repair-reprompt applied]"


def rebuild(traj, task_src, workdir):
    """The arm's final file state, in the runner's own order. Returns {file: body}."""
    regions = E.regions_of(task_src)
    written = {}
    kind = traj.get("arm_kind", "")
    if "colony" in kind:
        for rnd in traj.get("rounds") or []:
            for w in rnd.get("workers") or []:
                fname = w.get("file")
                if not fname or not w.get("parsed"):
                    continue
                content = w.get("content") or ""
                if REPAIR_MARKER in content:
                    # the runner's repair path: `parsed = R.extract_file(content2, fname)`
                    body = R.extract_file(content.split(REPAIR_MARKER)[-1], fname)
                else:
                    body, _lvl = R.extract_file_absorber(content, fname)
                    if body is None:
                        body = R.extract_file(content, fname)
                if body:
                    (workdir / fname).write_text(body)
                    written[fname] = body
    else:
        written = E.replay_cold_files(traj.get("content") or "", regions, task_src, workdir)
    return written


def _run(argv, cwd, timeout=CHECKER_TIMEOUT_S):
    """A checker invocation with ONE bounded retry at the SAME cap (2026-09-12).

    Measured on the frozen, unmodified snapshot under unrelated host load: the checker took
    204.6 s against its 200 s cap, so one invocation can be starved and the next finish. The cap
    is not moved; a second timeout propagates exactly as before, so a starved replay is never
    silently read as a differing verdict.
    """
    try:
        return subprocess.run(argv, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return subprocess.run(argv, cwd=cwd, capture_output=True, text=True, timeout=timeout)


def run_frozen_checker(workdir):
    """(output, exit_code) from the snapshot's own frozen `check/check.py`.

    Unlike `run_exp011.run_checker` this does NOT raise on an unexpected exit code: the
    replay instrument's job is to report what the frozen checker rendered, including a
    render it cannot classify.
    """
    proc = _run([sys.executable, "check/check.py"], workdir)
    return (proc.stdout + proc.stderr).strip(), proc.returncode


def run_frozen_spec(workdir):
    """The raw pytest output, from the byte-identical command check.py runs internally."""
    spec = speculation_specs(workdir).relative_to(workdir)
    proc = _run([E.resolve_python(), "-m", "pytest", str(spec), "-q", "-p", "no:cacheprovider"],
                workdir)
    return proc.stdout + proc.stderr


def failing_properties(verdict, raw, props):
    """Which of the frozen spec's properties the checker/its pytest run named as failing.

    Read from the checker's own FAILED lines (`check.py` prints
    `J01A2-FAIL FAILED check/spec_j1a2.py::<prop> | ...`) and from the raw pytest summary;
    anything that is not one of the frozen spec's properties is discarded, so a worker's
    invented test name can never enter the vector.
    """
    found = []
    for text in (verdict, raw):
        for m in re.finditer(r"(test_[a-z_]+)", text or ""):
            if m.group(1) in props and m.group(1) not in found:
                found.append(m.group(1))
    return [p for p in props if p in found]      # spec order


def classify(exit_code, token, verdict, raw, failed, props):
    """(failure_mode, basis) — brief section 3.2, decided at the recording site.

    Returns mode None when the run rendered no verdict token (CRASHED: void evidence, never
    a FAIL) or when a token-bearing FAIL names none of the snapshot's own properties
    (UNCLASSIFIED — the gate's H-4d discipline clause parks on it; the mode is never guessed).
    """
    if token is None:
        return None, "no verdict token — CRASHED/void evidence (never a FAIL)"
    if token.endswith("PASS") and exit_code == 0:
        return None, "PASS — a mode is recorded only for a token-verified FAIL"
    if not token.endswith("FAIL"):
        return None, f"token {token!r} disagrees with exit {exit_code} — CRASHED/void"
    if COLLECTION_RE.search(raw or "") or COLLECTION_RE.search(verdict or ""):
        return "COLLECTION", "output carries a collection error — no per-property result"
    e_lines = [ln.strip() for ln in (raw or "").splitlines() if ln.strip().startswith("E ")]
    if failed and e_lines:
        return "PROPERTY", (f"token-verified FAIL naming {len(failed)} of the frozen spec's "
                            f"properties, with an 'E ' assertion line")
    if failed:
        return "PROPERTY", (f"token-verified FAIL naming {len(failed)} of the frozen spec's "
                            f"properties (no 'E ' line recovered from the tail)")
    return None, "token-verified FAIL naming none of the frozen spec's properties — UNCLASSIFIED"


def replay(traj, task_src):
    """Re-derive one trajectory's final state off its own emitted files.

    Returns a dict with the recorded readings (as the arm wrote them), the replayed
    readings (this instrument's own run of the frozen checker), the five-property vector,
    the failure mode, the files rebuilt and the raw evidence tail.
    """
    props = properties(task_src)
    tmp = Path(tempfile.mkdtemp(prefix=f"diag012-{Path(traj.get('task', 'x')).name[:18]}-"))
    try:
        workdir = tmp / "task"
        shutil.copytree(task_src, workdir)
        written = rebuild(traj, task_src, workdir)
        verdict, exit_code = run_frozen_checker(workdir)
        raw = run_frozen_spec(workdir) if exit_code != 0 else ""
        tok = E.verdict_token(verdict, raw)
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
        rec_exit = E._exit_code(traj)
        rec_tok = E.recorded_token(traj)
        return {
            "trajectory": Path(traj.get("_file", "")).name,
            "arm": traj.get("arm"),
            "task_id": task_id_of(traj),
            "attempt": attempt_of(traj),
            "recorded_exit": rec_exit,
            "recorded_token": rec_tok,
            "replayed_exit": exit_code,
            "replayed_token": tok,
            "replay_agrees": rec_exit == exit_code,
            "token_agrees": rec_tok == tok,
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
    traj = json.loads(Path(path).read_text())
    traj["_file"] = str(path)
    return replay(traj, tasks_root / task_id_of(traj) / attempt_of(traj))


def seal_state():
    """EXP-011's seal INTACT + EXP-012's copy byte-identical (the instrument's own floor)."""
    import freeze_exp012 as FZ
    return FZ.source_problems()


# ------------------------------------------------------------------ CLI ---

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
                  f"mode={str(r['failure_mode']):10} failing={','.join(x.split('_')[1] for x in r['failing']) or '-'}")
    return out


def selftest():
    """PROVE the instrument reproduces EXP-011's recorded exits (11/11) before it is trusted
    on a single EXP-012 number. Read-only over EXP-011; writes only EXP-012's own probe file."""
    problems = []
    before = seal_state()
    if before:
        problems += [f"seal floor: {p}" for p in before]
    print(f"seal floor: EXP-011 INTACT + EXP-012 copy byte-identical -> {'OK' if not before else 'FAILED'}")

    rows = run_corpus("EXP-011")
    if len(rows) != 11:
        problems.append(f"EXP-011 corpus has {len(rows)} trajectories, the recorded corpus has 11")
    for r in rows:
        if not r["replay_agrees"]:
            problems.append(f"{r['trajectory']}: replayed exit {r['replayed_exit']} != recorded "
                            f"{r['recorded_exit']}")
        if not r["token_agrees"]:
            problems.append(f"{r['trajectory']}: replayed token {r['replayed_token']!r} != "
                            f"recorded {r['recorded_token']!r}")
        if sorted(r["vector"]) != sorted(properties(
                CORPORA['EXP-011'][1] / r["task_id"] / r["attempt"])):
            problems.append(f"{r['trajectory']}: vector keys are not the frozen spec's properties")
        if (r["replayed_token"] and r["replayed_token"].endswith("FAIL")
                and not r["failing"] and r["failure_mode"] != "COLLECTION"):
            problems.append(f"{r['trajectory']}: a FAIL that names no property and is not "
                            f"classified COLLECTION")
        if not r["files_rebuilt"]:
            problems.append(f"{r['trajectory']}: rebuild captured no emitted file")

    after = seal_state()
    if after:
        problems += [f"seal floor after the run: {p}" for p in after]

    agree = sum(1 for r in rows if r["replay_agrees"] and r["token_agrees"])
    modes = {}
    for r in rows:
        modes[str(r["failure_mode"])] = modes.get(str(r["failure_mode"]), 0) + 1
    summary = {
        "instrument": "scripts/diag_exp012.py",
        "purpose": "H-4e replay self-test on EXP-011's frozen corpus (read-only)",
        "corpus": "EXP-011", "trajectories": len(rows),
        "replay_and_token_agree": agree,
        "failure_mode_counts": modes,
        "seal_floor_before": "INTACT" if not before else "FAILED",
        "seal_floor_after": "INTACT" if not after else "FAILED",
        "problems": problems,
        "rows": rows,
    }
    PROBES012.mkdir(parents=True, exist_ok=True)
    outp = PROBES012 / "diag_exp012_selftest.json"
    outp.write_text(json.dumps(summary, indent=1) + "\n")
    print(f"\nSELFTEST: {agree}/{len(rows)} trajectories replay to their recorded exit AND token; "
          f"failure_mode counts {modes}; wrote {outp.relative_to(LAB)}")
    if problems:
        print("SELFTEST: PROBLEMS")
        for p in problems:
            print(f"  ! {p}")
        return 1
    print("SELFTEST: OK — the replay instrument reproduces EXP-011's recorded corpus "
          "(read-only: EXP-011's verdict, artifacts and seal untouched).")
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
    corpus = "EXP-012"
    rest = list(args)
    if "--corpus" in rest:
        i = rest.index("--corpus")
        if i + 1 >= len(rest):
            print("--corpus needs a corpus name (known: EXP-011, EXP-012)")
            return 2
        corpus = rest[i + 1]
        del rest[i:i + 2]
    # 2026-09-13: an unrecognised argument used to fall through to the default corpus and
    # silently replay all 58 trajectories ("--help" launched the whole corpus). Refuse instead:
    # a replay the operator did not ask for must not run, least of all beside a paid draw.
    if rest:
        print(f"unrecognised argument(s) {rest} — nothing was replayed. Usage:\n"
              "  python3 scripts/diag_exp012.py --selftest           # EXP-011's 11, 11/11 expected\n"
              "  python3 scripts/diag_exp012.py --corpus EXP-011     # same replay, table only\n"
              "  python3 scripts/diag_exp012.py --corpus EXP-012     # EXP-012's own corpus")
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
