#!/usr/bin/env python3
"""EXP-015 phase driver — resumable, logged, ZERO physics of its own.

`scripts/run_exp015.py` takes ONE op per process (`<arm> <instance>`, `recorder <instance>`, or a
`--` flag). Phases are therefore driven from here. This file owns **no** threshold, no arm, no
geometry and no verdict: it invokes the frozen runner and records exactly what the runner returned.

Rules carried from the lab's own lessons:
  * A child that exits 1 is a legitimate harness result (a token-verified FAIL) — the phase continues.
    A live-run loop must NEVER `|| break` on a FAIL.
  * A child that prints a refusal is a registration guard firing, not a run result — the phase STOPS
    with the refusal quoted, so the next action is preserved instead of being hammered 30 times.
  * A child that runs past its per-child timeout is a casualty, not a run of record: the phase stops
    (the runner's own counter will read `started`; the resume path is `--retry`/`--re-derive`).
  * A completed counter (`status: done` + its trajectory on disk) is skipped without invoking the
    runner, so a resumed tick never double-spends a draw.

Phases (brief section 10):
  --phase a            Phase A in two parts: the first FIVE instances of each cell, then the
                       zero-cost A-0 admission per cell, then the remaining TEN of each cell ONLY if
                       both cells admitted (exit 4 stops the phase, exactly as the registration says)
  --phase a1           the first five of each cell only
  --phase a2           the remaining ten of each cell only
  --phase admission    the zero-cost A-0 readout per cell
  --phase r            the recorder phase over all 30 cold sources, then the zero-cost E1 readout
  --phase b1           `C1_field` then `R3` per instance, both cells
  --phase b2           `R4` per instance, both cells
  --phase instrument   the zero-cost E1 readout only
  --status             the runner's own status readout
  --spend              the runner's own spend ledger readout

Log: `experiments/EXP-015/probes/drive_015_<phase>.log` (append-only; every line is a fact about a
child invocation — command, exit code, seconds, and the child's own last non-empty output line).
"""
import subprocess
import sys
import time
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent
EXP = LAB / "experiments" / "EXP-015"
PROBES = EXP / "probes"
TASKS = EXP / "tasks" / "F-01"
RUNNER = LAB / "scripts" / "run_exp015.py"
COUNTERS = EXP / "counters"
TRAJECTORIES = EXP / "trajectories"

FAMILY = "F-01"
COLD_ARM = "A0_cold"
CELLS = {"X_coupled": "x", "Y_decoupled": "y"}
HOT_STEPS = {"b1": ("C1_field", "R3"), "b2": ("R4",)}
COLD_TIMEOUT_S = 900          # a solo run realised 91-209 s in EXP-014; 900 s is 4x the maximum
HOT_TIMEOUT_S = 2700          # a colony run realised up to 1798 s in EXP-014


def instances(prefix):
    return sorted(p.name for p in TASKS.iterdir() if p.is_dir() and p.name.startswith(prefix + "-"))


def traj_name(arm, iid):
    return f"{arm}-{iid}-{FAMILY}-mimo-v2.5.json"


def already_done(arm, iid):
    ctr = COUNTERS / f"{arm}-{iid}.json"
    if not ctr.exists() or not (TRAJECTORIES / traj_name(arm, iid)).exists():
        return False
    try:
        import json
        return json.loads(ctr.read_text()).get("status") == "done"
    except Exception:
        return False


class Log:
    def __init__(self, phase):
        PROBES.mkdir(parents=True, exist_ok=True)
        self.path = PROBES / f"drive_015_{phase}.log"
        self.fh = self.path.open("a")

    def __call__(self, line):
        stamp = time.strftime("%Y-%m-%dT%H:%M:%S%z")
        text = f"[{stamp}] {line}"
        print(text, flush=True)
        self.fh.write(text + "\n")
        self.fh.flush()

    def close(self):
        self.fh.close()


def call(log, args, timeout_s):
    """Run one op of the frozen runner. Returns (rc, seconds, output)."""
    t0 = time.monotonic()
    try:
        proc = subprocess.run([sys.executable, str(RUNNER), *args], cwd=str(LAB),
                              capture_output=True, text=True, timeout=timeout_s)
        rc, out = proc.returncode, (proc.stdout or "") + (proc.stderr or "")
    except subprocess.TimeoutExpired as exc:
        raw = exc.stdout
        out = raw.decode("utf-8", "replace") if isinstance(raw, bytes) else (raw or "")
        return None, round(time.monotonic() - t0, 1), out
    return rc, round(time.monotonic() - t0, 1), out


def last_line(out):
    for line in reversed([ln for ln in out.splitlines() if ln.strip()]):
        return line.strip()[:400]
    return "(no output)"


def classify(rc, out):
    if rc is None:
        return "TIMEOUT"
    low = out
    if "REFUSING to re-run" in low:
        return "SKIP"
    if "REFUSING" in low or "dispatch refused" in low:
        return "REFUSE"
    if rc in (0, 1):
        return "OK" if rc == 0 else "FAIL"
    return "STOP"


def op_args(arm, iid):
    """The runner op for one arm+instance. An instance whose counter carries an archived void is
    re-driven through the registered retry op (so the linkage is recorded), never by a bare re-run."""
    ctr = COUNTERS / f"{arm}-{iid}.json"
    if arm != "recorder" and ctr.exists():
        try:
            import json
            if json.loads(ctr.read_text()).get("retry_of_void"):
                return ["--retry", arm, iid]
        except Exception:
            pass
    return [arm, iid]


def run_ops(log, ops, timeout_s, phase_name):
    """Drive a list of (arm_word, instance) ops. Returns (verdict, stopped_on)."""
    done = skipped = failed = 0
    for arm, iid in ops:
        if already_done(arm, iid):
            skipped += 1
            log(f"SKIP  {arm} {iid} — the counter says done and its trajectory is on disk")
            continue
        args = op_args(arm, iid)
        rc, secs, out = call(log, args, timeout_s)
        kind = classify(rc, out)
        log(f"{kind:7} {' '.join(args)} rc={rc} {secs}s | {last_line(out)}")
        if kind in ("REFUSE", "STOP", "TIMEOUT"):
            log(f"PHASE {phase_name} STOPPED on {arm} {iid} ({kind}); next action preserved — "
                f"re-invoke this phase to resume from the counter store.")
            return "stopped", (arm, iid, kind)
        if kind == "FAIL":
            failed += 1
        else:
            done += 1
    log(f"PHASE {phase_name} COMPLETE — {done} run(s) exited 0, {failed} token-verified FAIL(s) "
        f"(legitimate results, not errors), {skipped} skipped as already done.")
    return "complete", None


def cold_ops(part):
    first, rest = [], []
    for _cell, prefix in CELLS.items():
        ids = instances(prefix)
        first.extend((COLD_ARM, iid) for iid in ids[:5])
        rest.extend((COLD_ARM, iid) for iid in ids[5:])
    return first if part == "a1" else rest


def hot_ops(phase):
    ops = []
    for _cell, prefix in CELLS.items():
        for iid in instances(prefix):
            ops.extend((arm, iid) for arm in HOT_STEPS[phase])
    return ops


def recorder_ops():
    return [("recorder", iid) for _cell, prefix in CELLS.items() for iid in instances(prefix)]


def main():
    args = sys.argv[1:]
    if not args or args[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if args[0] == "--status":
        proc = subprocess.run([sys.executable, str(RUNNER), "--status"], cwd=str(LAB),
                              capture_output=True, text=True, timeout=600)
        print(proc.stdout + proc.stderr)
        return proc.returncode
    if args[0] == "--spend":
        proc = subprocess.run([sys.executable, str(RUNNER), "--spend"], cwd=str(LAB),
                              capture_output=True, text=True, timeout=600)
        print(proc.stdout + proc.stderr)
        return proc.returncode
    if args[0] != "--phase" or len(args) < 2:
        raise SystemExit(f"unknown invocation {args!r} (see --help)")
    phase = args[1]

    if phase == "admission":
        log = Log(phase)
        rc, secs, out = call(log, ["--admission"], 900)
        log(f"ADMISSION rc={rc} {secs}s")
        for line in out.splitlines():
            log("  | " + line)
        log.close()
        return 0 if rc == 0 else (4 if rc == 4 else rc)

    log = Log(phase)
    try:
        if phase in ("a", "a1", "a2"):
            parts = ["a1", "a2"] if phase == "a" else [phase]
            for part in parts:
                if part == "a1":
                    verdict, _ = run_ops(log, cold_ops("a1"), COLD_TIMEOUT_S, "A1")
                    if verdict != "complete":
                        return 1
                if phase == "a":
                    rc, secs, out = call(log, ["--admission"], 900)
                    log(f"ADMISSION rc={rc} {secs}s | {last_line(out)}")
                    for line in out.splitlines():
                        if "ADMITTED" in line or "probes:" in line:
                            log("  | " + line)
                    if rc != 0:
                        log("PHASE A STOPPED: A-0 did not admit every cell (exit 4) — the remaining "
                            "cold sources are not run; the cell finding is a diagnostic, and no paid "
                            "phase runs on a cell that did not admit (brief section 7).")
                        return 4
                if part == "a2":
                    verdict, _ = run_ops(log, cold_ops("a2"), COLD_TIMEOUT_S, "A2")
                    if verdict != "complete":
                        return 1
        elif phase == "r":
            verdict, _ = run_ops(log, recorder_ops(), COLD_TIMEOUT_S, "R")
            if verdict != "complete":
                return 1
            rc, secs, out = call(log, ["--instrument"], 900)
            log(f"E1 INSTRUMENT rc={rc} {secs}s")
            for line in out.splitlines():
                if line.startswith("  [") or "->" in line:
                    log("  | " + line)
            return rc
        elif phase == "instrument":
            rc, secs, out = call(log, ["--instrument"], 900)
            log(f"E1 INSTRUMENT rc={rc} {secs}s")
            for line in out.splitlines():
                log("  | " + line)
            return rc
        elif phase in HOT_STEPS:
            verdict, _ = run_ops(log, hot_ops(phase), HOT_TIMEOUT_S, phase.upper())
            return 0 if verdict == "complete" else 1
        else:
            raise SystemExit(f"unknown phase {phase!r} (see --help)")
    finally:
        log.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
