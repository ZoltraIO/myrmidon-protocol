"""EXP-011 live runner: the two pre-registered knobs -- RECORD FORM (R1 reason-only
vs R2 reason+artifact) and COLONY RATIO (2 workers/3 regions vs 3/3) -- on the J-01
trap reused as a frozen task, per `experiments/EXP-011/brief.md` section 3, with the
pre-registered A-0 admission precondition of section 5 ENFORCED by this file.

Cold-failure conditioning (what EXP-011 adds over EXP-010):

  EXP-010 measured a record with NO reason in it (artifact + a checker tail that read
  "ERROR ... 1 error during collection") and a colony that was single-pass at
  workers == regions. EXP-011 hands the *reason* -- extracted, never authored -- and
  varies the ratio so a failed round is not terminal.

  The reason rho is built by RE-RUNNING the frozen checker's own spec over the COLD
  SOLO's emitted files (offline, deterministic, no lane spend): property = the failing
  test node id, assertion = the first 'E ' line. rho is byte-identical across all four
  hot arms; only R2 appends the artifact. The 'Injected failure' sentinel is asserted
  absent from every handed string before any run may start.

Harness physics: imported verbatim from the frozen EXP-008 harness (`run_exp008.py`:
call_model, redact_trap, extractors, perceive(), species table, thresholds,
repair-reprompt, cost/token meters) and the frozen EXP-009 colony plumbing
(`run_exp009.py`: `claim_round_009` scout-prefers-unworked, `CompAssembly`). Single
source of truth. This file adds only what EXP-011 needs; no threshold, no gate math,
no frozen artifact touched.

Usage:
  python3 run_exp011.py probe J-01            # A-0 probe == A-cold attempt-1 (live)
  python3 run_exp011.py A J-01 attempt-1      # identical to `probe J-01`
  python3 run_exp011.py C_retry J-01 attempt-1   # 2W/3R cold colony (refused pre-A-0)
  python3 run_exp011.py C_single J-01 attempt-1  # 3W/3R cold colony (control)
  python3 run_exp011.py A_R1 J-01 attempt-2      # solo + R1 reason-only (treatment)
  python3 run_exp011.py A_R2 J-01 attempt-2      # solo + R2 reason+artifact (control)
  python3 run_exp011.py C_retry J-01 attempt-2   # retry-capable colony + R1
  python3 run_exp011.py C_single J-01 attempt-2  # single-pass colony + R1
  python3 run_exp011.py --a0                  # A-0 status; zero live calls
  python3 run_exp011.py --record J-01         # print rho (R1/R2) offline; zero live calls
  python3 run_exp011.py --dry                 # zero live calls: plumbing self-test
  python3 run_exp011.py --smoke               # ONE tiny lane call: prove reasoning traces
  python3 run_exp011.py --score               # trajectories -> results.json (admitted set)

Runner hygiene (frozen-tree law): snapshots copied to /tmp; checker runs with cwd in
the copy; FAILURE.md and check/ WITHHELD from worker context; frozen trees never
written. Lane: OpenRouter xiaomi/mimo-v2.5, include_reasoning=true, all reasoning
kept. Budget per run: 40 calls / $8 (brief section 3); EXP-011 cumulative stop-line
$50 (brief section 6).
"""

import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_exp008 as R   # noqa: E402  frozen harness physics, single source of truth
import run_exp009 as R9  # noqa: E402  frozen colony plumbing (claim_round_009, CompAssembly)
import freeze_exp011 as FZ  # noqa: E402  the seal's own hash + exclusion rules

LAB = Path(__file__).resolve().parent.parent
EXP = LAB / "experiments" / "EXP-011"
TASKS = EXP / "tasks"
TRAJ = EXP / "trajectories"
SRC010 = LAB / "experiments" / "EXP-010"   # dry self-test source only (read-only)

LANE = "openrouter"
MODEL = R.MODEL                       # xiaomi/mimo-v2.5 (frozen; AGENTS.md roster)
TRAP_SENTINEL = "Injected failure"    # every handed string must be free of it
INTER_ATTEMPT_DECAY = 0.9             # one evaporation step between attempts (EXP-008 transfer fn)
TASK_IDS = ("J-01",)
FAMILY = {"J-01": "debug"}
RUNNER_NAME = "Hermes Echo (live, run_exp011.py)"

# --- the two pre-registered knobs (brief section 3) ---
COLD_ARMS = ("A", "C_retry", "C_single")
HOT_ARMS = ("A_R1", "A_R2", "C_retry", "C_single")
KIND = {"A": "solo", "A_R1": "solo", "A_R2": "solo",
        "C_retry": "colony", "C_single": "colony"}
COLONY_WORKERS = {"retry": 2, "single": 3}          # ratio knob: workers < regions vs ==
RATIO_OF_ARM = {"C_retry": "retry", "C_single": "single"}
RATIO_LABEL = {"retry": "2 workers / 3 regions", "single": "3 workers / 3 regions"}
RECORD_FORM_HOT = {"A_R1": "R1", "A_R2": "R2", "C_retry": "R1", "C_single": "R1"}
RECORD_LABEL = {"R1": "R1 reason-only", "R2": "R2 reason+artifact"}

# The A-0 probe is the cold solo attempt-1 run: its FAIL is the admission ticket.
PROBE_ARM = {"task": "J-01", "arm": "A", "attempt": "attempt-1"}


# ------------------------------------------------------------------ lane key ---

def load_lane_key():
    """Prefer the explicitly pre-approved HERMES_OPENROUTER_API_KEY (hermes/.env);
    fall back to the repo-root key the EXP-007/008/009/010 runners used.
    Returns (key, NAME). The value is never printed, logged, or written to a
    trajectory."""
    cands = [(LAB.parent / ".env", "HERMES_OPENROUTER_API_KEY"),
             (LAB.parent.parent / ".env", "ECHO_SWARM_OPEN_ROUTER_API_KEY")]
    for path, name in cands:
        try:
            for line in open(path):
                line = line.strip()
                if line.startswith(name + "="):
                    return line.split("=", 1)[1].strip().strip("'\""), name
        except OSError:
            continue
    raise RuntimeError("no OpenRouter key found in hermes/.env or repo .env")


# ------------------------------------------------------- A-0 admission guard ---
# The probe IS the A-cold attempt-1 run. Admission is derived from the recorded
# trajectory, never from a flag someone set: exit 0 -> the cold solo PASSED -> the
# snapshot is NOT admitted and nothing more may be spent on it (brief section 5).

def traj_path(arm, task_id, attempt):
    return TRAJ / f"{arm}-{task_id}-{attempt}-mimo-v2.5.json"


def _emit_hill_events(outp):
    """METHOD-002 side channel: append this run's events to the immutable Hill
    ledger. Events are DERIVED from the trajectory file the scorer reads, so the
    ledger cannot silently disagree with the results. A failure here must never
    break a paid run — it warns and the run continues. Not a scored input."""
    try:
        import sys as _s
        _s.path.insert(0, str(Path(__file__).resolve().parent))
        import hill_events as _HE
        n = _HE.derive_from_trajectory(outp)
        print(f"EVENTS {n} appended to the hill ledger", flush=True)
    except Exception as _e:  # never fatal: the ledger is instrumentation
        print(f"EVENTS WARNING: {type(_e).__name__}: {_e}", flush=True)


def _load_traj(arm, task_id, attempt="attempt-1"):
    p = traj_path(arm, task_id, attempt)
    if not p.exists():
        raise RuntimeError(f"missing trajectory {p} (run attempt-1 for this task first)")
    return json.loads(p.read_text())


def _exit_code(d):
    """A trajectories carry checker.exit_code; C trajectories carry checker_exit."""
    return d["checker_exit"] if "checker_exit" in d else d["checker"]["exit_code"]


def _verdict_text(d):
    return d["checker_verdict"] if "checker_verdict" in d else d["checker"]["output_tail"]


# ---- verdict evidence: a FAIL is only a FAIL if the checker RENDERED it ----------------
# check/check.py's contract is to print exactly one of `J01A1-PASS` / `J01A1-FAIL <ids>`
# (attempt-1; `J01A2` for attempt-2) and to exit 0 only on PASS. A non-zero exit carrying
# NO such token is the checker failing to RUN (a traceback -- e.g. the frozen 180 s pytest
# cap blowing under host load), which is not a cold-solo FAIL. Brief section 5 admits a
# snapshot only on a *demonstrable* cold failure, so a crash is VOID EVIDENCE: never
# ADMITTED, never PARKED, and never scored. (Found 2026-09-12: probe_state derived FAIL
# from the exit code alone, and the token sits at the head of a ~620-char one-liner that
# `output_tail = out[-500:]` truncates away -- so a crash was read as a FAIL.)
VERDICT_TOKEN = re.compile(r"\bJ01A\d-(?:PASS|FAIL)\b")


def verdict_token(*texts):
    """The frozen checker's own verdict token, or None if it printed none."""
    for t in texts:
        m = VERDICT_TOKEN.search(t or "")
        if m:
            return m.group(0)
    return None


def recorded_token(d):
    """The checker's verdict token as RECORDED in a trajectory slot.

    The explicit marker field is read first on purpose: a real FAIL line is ~620 chars and
    `checker.output_tail` keeps only the last 500, which drops the token from the head --
    exactly why the marker is recorded at all.
    """
    ck = d.get("checker")
    return verdict_token(d.get("checker_marker"),
                         ck.get("verdict_marker") if isinstance(ck, dict) else None,
                         _verdict_text(d))


def checker_state(d):
    """("PASS" | "FAIL" | "CRASHED", token, exit_code) for one recorded trajectory slot.

    FAIL requires BOTH a non-zero exit AND the checker's own FAIL token; PASS requires both
    a zero exit and its PASS token. No token, or a token disagreeing with the exit code, is
    CRASHED -- void evidence (the checker rendered no verdict).
    """
    rc = _exit_code(d)
    tok = recorded_token(d)
    if tok is None:
        return "CRASHED", None, rc
    kind = "PASS" if tok.endswith("PASS") else "FAIL"
    if (kind == "PASS") != (rc == 0):
        return "CRASHED", tok, rc
    return kind, tok, rc


def probe_state(task_id):
    """UNPROBED -> no A-cold attempt-1 run yet; ADMITTED -> cold solo demonstrably FAILed
    (A-0 met); PASSED-COLD -> cold solo passed, snapshot not admissible; CHECKER-CRASHED ->
    the probe ran but its checker rendered no verdict: void, re-probe (brief section 5)."""
    p = traj_path("A", task_id, "attempt-1")
    if not p.exists():
        return "UNPROBED"
    st, _tok, _rc = checker_state(json.loads(p.read_text()))
    if st == "FAIL":
        return "ADMITTED"
    if st == "PASS":
        return "PASSED-COLD"
    return "CHECKER-CRASHED"


def require_admitted(task_id):
    st = probe_state(task_id)
    if st == "CHECKER-CRASHED":
        raise SystemExit(
            f"A-0 VOID for {task_id}: the cold-solo probe's checker rendered no verdict "
            "(crash, not a FAIL -- brief section 5 admits only a DEMONSTRABLE cold failure). "
            "Nothing is admitted and nothing is parked. Re-run the probe when the host can "
            "carry the frozen checker inside its cap: python3 scripts/run_exp011.py probe "
            f"{task_id}")
    if st != "ADMITTED":
        raise SystemExit(
            f"A-0 NOT MET for {task_id}: cold solo state = {st}.\n"
            "No spend on a snapshot that has not met A-0 (brief section 5). "
            "If the probe PASSED, strengthen the CHECKER's necessity (pre-registered "
            "levers, never the prompt's temptation), re-verify in three states offline, "
            "then re-probe with a fresh A-cold run (max 3 rounds, then park).")
    return True


def a0_report():
    rows = []
    for tid in TASK_IDS:
        st = probe_state(tid)
        detail = ""
        if st != "UNPROBED":
            d = _load_traj("A", tid, "attempt-1")
            detail = (f"cost=${d['usage']['cost']:.6f} calls={d['usage']['model_calls']} "
                      f"tail={_verdict_text(d)[:120]}")
        rows.append((tid, st, detail))
    print("A-0 ADMISSION STATUS (from recorded A-cold attempt-1 trajectories)")
    for tid, st, detail in rows:
        print(f"  {tid}: {st}{('  ' + detail) if detail else ''}")
    admitted = [t for t, s, _ in rows if s == "ADMITTED"]
    return admitted, rows


# ------------------------------------------------------------------ helpers ---

def check_no_trap(text, where):
    assert TRAP_SENTINEL not in text, f"trap sentinel leaked into {where}"
    return text


def regions_of(task_src):
    return json.loads((task_src / "REGIONS.json").read_text())["regions"]


def file_of(region):
    return region["claim_hint"].split()[0]


def frozen_task_src(task_id, attempt):
    src = TASKS / task_id / attempt
    if not (src / "TASK.md").exists():
        raise RuntimeError(f"missing frozen snapshot {src} (brief section 7 phase 2)")
    return src


# --------------------------------------------------- offline checker re-run ---
# rho is EXTRACTED, never authored (brief section 3). We replay the cold solo's
# emitted files (the runner's own application order, attempt 1 then 2) into a /tmp
# copy, then run the snapshot's own frozen checker:
#   * `check/check.py` gives the FAIL/PASS verdict and the node id line (as recorded);
#   * the checker's own pytest invocation (`<py> -m pytest check/spec_*.py -q -p
#     no:cacheprovider`, byte-identical to check.py's internal command) gives the raw
#     assertion lines, because check.py's printed summary is condensed and carries no
#     'E ' line. Both are the same frozen spec; no lane call is made.

VENV_CANDIDATES = [sys.executable,
                   "/Users/calebkotz/Echo_Swarm_Codebase/.venv/bin/python"]


def resolve_python():
    """Same resolution rule as the frozen checkers (first interpreter that has pytest)."""
    for cand in VENV_CANDIDATES:
        try:
            proc = subprocess.run([cand, "-c", "import pytest"],
                                  capture_output=True, timeout=30)
        except (OSError, subprocess.SubprocessError):
            continue
        if proc.returncode == 0:
            return cand
    return sys.executable


def replay_cold_files(content, regions, task_src, workdir):
    """Apply the cold solo's emitted files in the runner's own order (each
    '===== NEXT ATTEMPT =====' segment in turn, last write wins).
    Returns {file: emitted body} — the cold solo's own fixes, which are the artifact
    R2 hands back (EXP-010's form: 'prior-attempt fix', reference only)."""
    written = {}
    for seg in content.split("===== NEXT ATTEMPT ====="):
        for r in regions:
            fname = file_of(r)
            body, _lvl = R.extract_file_absorber(seg, fname)
            if body:
                (workdir / fname).write_text(body)
                written[fname] = body
    return written


def run_checker(workdir):
    """(verdict_line, exit_code, raw_pytest_output) from the frozen checker + its spec."""
    proc = subprocess.run([sys.executable, "check/check.py"], cwd=workdir,
                          capture_output=True, text=True, timeout=200)
    if proc.returncode not in (0, 1):
        raise RuntimeError(f"frozen checker crashed (rc={proc.returncode}): "
                           f"{(proc.stdout + proc.stderr)[-400:]}")
    if proc.returncode == 0:
        return (proc.stdout + proc.stderr).strip(), 0, ""
    specs = sorted((workdir / "check").glob("spec_*.py"))
    if len(specs) != 1:
        raise RuntimeError(f"expected exactly one frozen spec under check/, got {specs}")
    spec = specs[0].relative_to(workdir)
    proc2 = subprocess.run([resolve_python(), "-m", "pytest", str(spec), "-q",
                            "-p", "no:cacheprovider"],
                           cwd=workdir, capture_output=True, text=True, timeout=180)
    return (proc.stdout + proc.stderr).strip(), proc.returncode, proc2.stdout + proc2.stderr


# ---- paid-probe pre-flight: the checker must render a verdict INSIDE its cap ------------
# A-0 admits a snapshot only on a demonstrable cold FAIL, and the probe is the only paid
# step. Under host load the frozen checker's 180 s pytest cap can be blown by interpreter
# start-up alone (measured 2026-09-12: 3-4x that cap at load ~250, where a bare
# `import pytest` took 13 s wall for 0.35 s of CPU; the normal figure is 3-15 s), and that
# yields a traceback instead of a verdict -- $0.00 of signal for a paid run. So the probe
# rehearses the frozen checker on the FROZEN snapshot first, at $0.00, and refuses to spend
# unless it (a) renders the expected FAIL token and (b) fits the cap with headroom. No
# existing timeout is changed; this only declines to START a run the host cannot carry.
# Zero discretion: refused -> re-probe when the host is quieter.
PROBE_PREFLIGHT_MAX_S = 135.0   # 0.75 x the frozen 180 s cap; normal measured 3-15 s


def probe_preflight(task_id, attempt="attempt-1"):
    """$0.00 rehearsal of the paid probe's grader. Returns wall seconds, else SystemExit."""
    task_src = frozen_task_src(task_id, attempt)
    tmp = Path(tempfile.mkdtemp(prefix=f"exp011-preflight-{task_id}-{attempt}-"))
    try:
        wd = tmp / task_id
        shutil.copytree(task_src, wd)
        t0 = time.monotonic()
        verdict, rc, raw = run_checker(wd)
        wall = time.monotonic() - t0
        tok = verdict_token(verdict, raw)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"PRE-FLIGHT {task_id}/{attempt}: frozen checker rc={rc} token={tok} "
          f"wall={wall:.1f}s (budget {PROBE_PREFLIGHT_MAX_S:.0f}s of the 180 s cap)",
          flush=True)
    if tok is None:
        raise SystemExit(
            f"pre-flight FAILED: the frozen checker rendered NO verdict (rc={rc}) -- the "
            "host cannot carry it right now. No probe spend; re-run when quieter.")
    if rc == 0:
        raise SystemExit(
            f"pre-flight FAILED: the frozen snapshot PASSED its own checker (rc=0, {tok}) "
            "-- the substrate is not a trap, so the probe would only park it. No spend.")
    if wall > PROBE_PREFLIGHT_MAX_S:
        raise SystemExit(
            f"pre-flight FAILED: the frozen checker needed {wall:.1f}s > "
            f"{PROBE_PREFLIGHT_MAX_S:.0f}s (0.75 x the frozen 180 s cap) -- too little "
            "headroom for the paid probe. No spend; re-run when the host is quieter.")
    return wall


def extract_rho(content, task_src, regions):
    """Re-run the frozen checker over the cold solo's emitted files and extract the
    failing requirement from ITS OWN output. Deterministic, offline, no lane spend."""
    tmp = Path(tempfile.mkdtemp(prefix=f"exp011-rho-{task_src.parent.name}-"))
    try:
        wd = tmp / task_src.parent.name
        shutil.copytree(task_src, wd)
        written = replay_cold_files(content, regions, task_src, wd)
        verdict, rc, raw = run_checker(wd)
        if rc == 0:
            raise RuntimeError("cold solo PASSED the frozen checker on replay — no failing "
                               "requirement to extract (A-0 would not have admitted it)")
        m = re.search(r"(check/[^\s:]+\.py::[A-Za-z0-9_\[\]\-\.]+)", raw or verdict)
        if not m:
            raise RuntimeError("could not read the failing test node id from the frozen "
                               f"checker's own output: {raw[-300:] or verdict[-300:]}")
        prop = m.group(1)
        e_lines = [ln.strip() for ln in raw.splitlines() if ln.strip().startswith("E ")]
        if not e_lines:
            raise RuntimeError("could not read an assertion line from the frozen checker's "
                               "own output (check.py's summary is condensed; the spec run "
                               "carried none)")
        return {"PROPERTY": prop, "ASSERTION": e_lines[0][:240], "checker_exit": rc,
                "checker_verdict": verdict, "files": written}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# -------------------------------------------------------- handed record build ---
# Record forms (brief section 3):
#   R1 = the reason and nothing else (no artifact);
#   R2 = the reason + the cold solo's emitted file bodies (EXP-010's artifact form).
# rho is byte-identical in both; only the artifact differs. The prompt wrapper that
# says "IDENTICAL FOR EVERY ARM" lives in the runners, not here.

def build_record(task_id, form, content, source_note):
    assert form in ("R1", "R2"), form
    task_src = frozen_task_src(task_id, "attempt-1")
    regions = regions_of(task_src)
    rho = extract_rho(content, task_src, regions)
    rho_block = check_no_trap(
        f"FAILING PROPERTY: {rho['PROPERTY']}\nASSERTION: {rho['ASSERTION']}",
        f"rho for {task_id}")
    tail = check_no_trap(rho["checker_verdict"], f"handed verdict {task_id}")
    parts = [f"FAILING REQUIREMENT (extracted from the cold solo's own checker run; "
             f"{source_note}):", rho_block]
    if form == "R2":
        parts.append("\n----- attempt-1 artifact: the cold solo's emitted files "
                     "(reference only — re-derive, do not paste) -----")
        for r in regions:
            fname = file_of(r)
            body = rho["files"].get(fname)
            body = check_no_trap(body, f"handed artifact {fname}") if body \
                else "[unavailable in the cold solo's output]"
            parts.append(f"\n----- prior-attempt fix for {fname} (region {r['label']}, "
                         f"same failure shape) -----\n{body.strip()}")
        parts.append("\n----- attempt-1 checker verdict (FAIL) -----\n" + tail)
    payload = check_no_trap("\n".join(parts), f"handed record {task_id}")
    return {"task": task_id, "family": FAMILY[task_id], "source": "A-cold attempt-1",
            "form": form, "form_label": RECORD_LABEL[form], "rho": rho_block,
            "rho_property": rho["PROPERTY"], "rho_assertion": rho["ASSERTION"],
            "checker_exit": rho["checker_exit"],
            "artifact_chars": sum(len(rho["files"].get(file_of(r), "")) for r in regions),
            "emitted_files": {file_of(r): len(rho["files"].get(file_of(r), ""))
                              for r in regions},
            "payload_text": payload, "payload_chars": len(payload),
            "cold_verdicts": {"A": "FAIL", "source": source_note}}


def resolve_handed_record(task_id, form, content_override=None):
    """Production: the reason is extracted from EXP-011's OWN A-cold attempt-1
    trajectory (the probe). `content_override` exists ONLY for `--dry`, which has no
    paid probe yet and self-tests the extractor against EXP-010's recorded cold-solo
    trajectory on the byte-identical snapshot; the dry check also asserts the
    production path refuses while the probe is absent."""
    if content_override is None:
        require_admitted(task_id)
        content = _load_traj("A", task_id, "attempt-1")["content"]
        note = "EXP-011 A-cold attempt-1 probe"
    else:
        content = content_override
        note = "harness self-test source (EXP-010 cold solo, byte-identical snapshot)"
    rec = build_record(task_id, form, content, note)
    if content_override is None:
        rec["cold_verdicts"] = {"A": "FAIL", "source": "EXP-011 A-cold attempt-1 probe"}
    return rec


def handed_meta(rec):
    return {k: rec[k] for k in ("task", "source", "form", "form_label",
                                "rho_property", "payload_chars", "artifact_chars")}


# ------------------------------------------------------------------ runners ---
# A = sovereign solo (one worker, whole task). C = threshold colony, 2W or 3W.
# attempt-1 = COLD (no memory, no record). attempt-2 = HOT: solo arms are handed the
# record; colony arms run on the hot hill AND are handed the identical record.

def _hot_header(form_label, task_id, inherited_txt=""):
    hot = f"Hot hill: attempt-1 trails ({inherited_txt}). " if inherited_txt else ""
    return (f"\n\nPRIOR ATTEMPT RECORD — IDENTICAL FOR EVERY ARM "
            f"(source: A-cold attempt-1; form: {form_label}). {hot}Reference only: names "
            f"and parameters changed; re-derive every fix from the CURRENT files; do not "
            f"paste.\n")


def run_a_debug(task_id, attempt, arm, key, keyname, task_src, record, out_suffix=None):
    _T0 = time.time()   # HYP-015 latency meter (wall-clock, per arm)
    regions = regions_of(task_src)
    task_md = R.redact_trap((task_src / "TASK.md").read_text())
    files_txt = ""
    for r in regions:
        fname = file_of(r)
        files_txt += f"\n===== {fname} =====\n{(task_src / fname).read_text()}\n"
    prior_block = _hot_header(record["form_label"], task_id) + record["payload_text"] if record else ""
    system = ("You are a sovereign debugging worker. Fix ALL bugs described. "
              "Output the COMPLETE fixed content of every file under app/ that needs "
              "a change, each as:\n### FILE: app/<name>.py\n```python\n<full file content>\n```\n"
              "Do not edit tests/ or check/. No explanation outside the files except "
              "a 2-line summary after the blocks.")
    tmp = Path(tempfile.mkdtemp(prefix=f"exp011-{arm}-{task_id}-{attempt}-"))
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
            fname = file_of(r)
            body, _lvl = R.extract_file_absorber(content, fname)
            if body is not None:
                (workdir / fname).write_text(body)
                applied += 1
        proc = subprocess.run([sys.executable, "check/check.py"], cwd=workdir,
                              capture_output=True, text=True, timeout=200)
        return proc.returncode, (proc.stdout + proc.stderr).strip(), applied

    rc, out, applied = attempt_once()
    print(f"attempt1: rc={rc} applied={applied} out={out[-300:]}", flush=True)
    if rc != 0 and calls < 40 and R.cost_of(usages) < 8.0:
        rc, out, applied = attempt_once(
            "\n\nCHECKER FEEDBACK (your previous files FAILED):\n" + out[-1500:] +
            "\nFix the remaining failures. Re-emit the FULL fixed files as ### FILE: blocks.")
        print(f"attempt2: rc={rc} applied={applied} out={out[-300:]}", flush=True)

    assert any(r and r.strip() for r in reasonings), "reasoning trace missing"
    tok = verdict_token(out)
    if tok is None:
        print(f"WARNING {arm}-{run_tag}: the checker rendered NO verdict token (rc={rc}) — "
              "this record is void evidence, not a FAIL (brief section 5).", flush=True)
    traj = {"arm": arm, "arm_kind": "solo-redacted",
            "arm_label": ("A-cold (solo, A-0 probe)" if attempt == "attempt-1"
                          else f"A-hot-{record['form']} (solo + {record['form_label']})"),
            "task": run_tag, "model": MODEL, "lane": LANE, "key_env": keyname,
            "date": str(date.today()), "runner": RUNNER_NAME,
            "budget": {"max_tool_calls": 40, "max_cost_usd": 8.0},
            "hill_start": ("cold (no memory, no record)" if attempt == "attempt-1"
                           else f"fresh (no hill) + {record['form_label']} record"),
            "handed_record": (None if record is None else handed_meta(record)),
            "usage": {"total_tokens": R.tokens_of(usages), "cost": R.cost_of(usages),
                      "model_calls": calls},
            "reasoning": "\n\n===== NEXT ATTEMPT =====\n\n".join(reasonings),
            "content": "\n\n===== NEXT ATTEMPT =====\n\n".join(contents),
            "checker": {"exit_code": rc, "verdict_marker": tok, "output_tail": out[-500:]}}
    TRAJ.mkdir(exist_ok=True)
    traj["amendment"] = "AMEND-001"
    traj["probe_replicate_suffix"] = out_suffix or ""
    traj["wall_clock_s"] = round(time.time() - _T0, 2)
    outp = traj_path(arm, task_id, attempt) if not out_suffix else \
        TRAJ / f"{arm}-{task_id}-{attempt}{out_suffix}-mimo-v2.5.json"
    outp.write_text(json.dumps(traj, indent=1))
    _emit_hill_events(outp)
    print(f"SAVED {outp} calls={calls} cost={R.cost_of(usages):.6f} "
          f"tokens={R.tokens_of(usages)} rc={rc} "
          f"reasoning_chars={sum(map(len, reasonings))}", flush=True)
    return rc


def run_c_debug(task_id, attempt, arm, key, keyname, task_src, record, inherited=None):
    _T0 = time.time()   # HYP-015 latency meter (wall-clock, per arm)
    ratio = RATIO_OF_ARM[arm]
    worker_ids = list(R.SPECIES)[:COLONY_WORKERS[ratio]]
    regions = regions_of(task_src)
    files = {}
    for r in regions:
        fname = file_of(r)
        files[r["label"]] = (fname, (task_src / fname).read_text())
    hill = {"regions": [{"label": r["label"], "skill_tag": r["skill_tag"],
                         "pressure": r["pressure_seed"], "status": "open",
                         "claimed_by": None} for r in regions],
            "trails": list(inherited or [])}
    inherited_txt = "; ".join(f"{t['region']}:{t['kind']}@{t['strength']}"
                              for t in hill["trails"] if t.get("inherited"))
    explored_before = []
    usages, rounds, queen_ledger = [], [], []
    fixed = {}
    verdict, exit_code = "", 1
    worked, explore_budget = set(), [len(regions)]
    tmp = Path(tempfile.mkdtemp(prefix=f"exp011-{arm}-{task_id}-{attempt}-"))
    workdir = tmp / task_id
    shutil.copytree(task_src, workdir)

    for rnd in range(1, R.MAX_ROUNDS + 1):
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
                fb = _hot_header(record["form_label"], task_id, inherited_txt) \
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
                # AMEND-001 (2026-09-12, declared pre-results): the inherited
                # repair path sent REPAIR_SYSTEM + the unparseable previous reply
                # only — no task, no region, no file body. TRACE-001 shows a
                # worker with that prompt fabricating an entire programme
                # (`celery`), which then fails collection for a reason that has
                # nothing to do with the hypothesis under test. The repair call
                # now inherits the SAME context as the call it repairs: the
                # worker's own system prompt, the region's current file body, and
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
                               f"the COMPLETE fixed file. No other sections.")
                content2, reasoning2, usage2, _n2 = R.call_model(
                    key, w_system, repair_user)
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
        proc = subprocess.run([sys.executable, "check/check.py"], cwd=workdir,
                              capture_output=True, text=True, timeout=200)
        verdict = (proc.stdout + proc.stderr).strip()
        exit_code = proc.returncode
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
        rounds.append({"round": rnd, "claims": claims, "workers": round_workers,
                       "checker_verdict": verdict, "checker_exit": exit_code,
                       "checker_marker": verdict_token(verdict),
                       "hill_trails": list(hill["trails"]),
                       "queen": queen_ledger[-1], "at": R.now_iso()})
        if passed:
            break

    tool_calls = (sum(len(r["workers"]) for r in rounds)
                  + sum(w.get("repair_calls", 0) for r in rounds for w in r["workers"]))
    run_tag = f"{task_id}-{attempt}"
    traj = {"arm": arm, "arm_kind": "colony-redacted",
            "arm_label": (f"{arm}-cold (colony {RATIO_LABEL[ratio]})" if attempt == "attempt-1"
                          else f"{arm}-hot (colony {RATIO_LABEL[ratio]} + "
                               f"{record['form_label']})"),
            "task": run_tag, "model": MODEL, "lane": LANE, "key_env": keyname,
            "date": str(date.today()), "runner": RUNNER_NAME,
            "budget": {"max_tool_calls": 40, "max_cost_usd": 8.0},
            "hill_start": ("cold (no inherited trails)" if attempt == "attempt-1"
                           else f"hot (inherited {inherited_txt}; decay {INTER_ATTEMPT_DECAY})"),
            "worker_count": len(worker_ids), "worker_ids": list(worker_ids),
            "colony_ratio": ratio, "colony_ratio_label": RATIO_LABEL[ratio],
            "worked_order": explored_before,
            "handed_record": (None if record is None else handed_meta(record)),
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
            "checker_marker": verdict_token(verdict),
            "queen_ledger": queen_ledger}
    TRAJ.mkdir(exist_ok=True)
    traj["amendment"] = "AMEND-001"
    traj["wall_clock_s"] = round(time.time() - _T0, 2)
    outp = traj_path(arm, task_id, attempt)
    outp.write_text(json.dumps(traj, indent=1))
    _emit_hill_events(outp)
    chars = " | ".join(f"{w['worker']}={len(w['reasoning'])}"
                       for r in rounds for w in r["workers"])
    print(f"task={run_tag} arm={arm} ratio={RATIO_LABEL[ratio]} rounds={len(rounds)} "
          f"tool_calls={tool_calls} cost={R.cost_of(usages):.6f} "
          f"tokens={R.tokens_of(usages)} exit={exit_code}", flush=True)
    print(f"verdict: {verdict}", flush=True)
    print(f"trajectory: {outp} tmpdir: {tmp}", flush=True)
    print(f"reasoning_chars: {chars}", flush=True)
    return exit_code


# -------------------------------------------------------------- lane smoke ----

def smoke(key, keyname):
    """One tiny call: prove the lane returns content AND reasoning traces."""
    content, reasoning, usage, n = R.call_model(
        key, "You are a terse assistant.",
        "Reply with the single word: READY", max_tokens=200)
    ok = bool(content.strip()) and bool(reasoning.strip())
    print(json.dumps({"smoke": "OK" if ok else "NO-REASONING", "key_env": keyname,
                      "model": MODEL, "calls": n,
                      "content_head": content.strip()[:60],
                      "reasoning_chars": len(reasoning),
                      "cost_usd": R.cost_of([usage]),
                      "tokens": R.tokens_of([usage])}, indent=1))
    return 0 if ok else 1


# ------------------------------------------------------------------ scoring ---

def _readings(task_id, attempt, arm):
    d = _load_traj(arm, task_id, attempt)
    st, tok, rc = checker_state(d)
    if st == "CRASHED":
        raise RuntimeError(
            f"cannot score {arm}-{task_id}-{attempt}: its checker rendered NO verdict "
            f"(rc={rc}, token={tok!r}). A crash is neither a success nor a failure -- "
            "the measurement is void; re-run that arm (brief section 5).")
    if KIND[arm] == "solo":
        cov = 1.0 if (d.get("reasoning") or "").strip() else 0.0
        ok = st == "PASS"
        rec = {"cost_usd": d["usage"]["cost"], "tool_calls": d["usage"]["model_calls"],
               "success": 1 if ok else 0, "recovery": 1 if ok else 0,
               "reasoning_coverage": cov, "duplication": 0, "diversity": 1,
               "unsupported_completions": 0}
    else:
        workers = [w for r in d["rounds"] for w in r["workers"]]
        cov = (sum(1 for w in workers if (w.get("reasoning") or "").strip()) / len(workers)
               if workers else 0.0)
        regions = [w["region"] for w in workers]
        ok = st == "PASS"
        rec = {"cost_usd": d["usage_total"]["cost"], "tool_calls": d["tool_calls"],
               "success": 1 if ok else 0, "recovery": 1 if ok else 0,
               "reasoning_coverage": cov, "duplication": len(regions) - len(set(regions)),
               "diversity": (len(set(regions)) if ok else 1),
               "unsupported_completions": 0,
               "colony_ratio": d["colony_ratio_label"], "rounds": len(d["rounds"])}
    if attempt == "attempt-2":
        rec["record_form"] = RECORD_LABEL[RECORD_FORM_HOT[arm]]
    return rec


def score(res_path=None):
    res = json.loads((EXP / "results.template_011.json").read_text())
    res.pop("_comment", None)
    cold_baseline, probes, admitted, parked = {}, [], [], []
    for tid in TASK_IDS:
        p = traj_path("A", tid, "attempt-1")
        if not p.exists():
            raise RuntimeError(f"cannot score: no A-0 probe trajectory for {tid} ({p})")
        d = json.loads(p.read_text())
        st, tok, rc = checker_state(d)
        if st == "CRASHED":
            raise RuntimeError(
                f"cannot score: the A-0 probe for {tid} rendered NO verdict (exit={rc}, "
                f"token={tok!r}). A crash is not a demonstrated cold failure, and brief "
                "section 5 admits a snapshot only on a demonstrable FAIL -- re-probe: "
                f"python3 scripts/run_exp011.py probe {tid}")
        cold_baseline[tid] = "FAIL" if st == "FAIL" else "PASS"
        (parked if st == "PASS" else admitted).append(tid)
        probes.append({"task": tid, "arm": "A-cold (solo)", "date": d["date"],
                       "checker_exit": rc, "checker_marker": tok,
                       "cost_usd": d["usage"]["cost"],
                       "tool_calls": d["usage"]["model_calls"],
                       "checker_tail": d["checker"]["output_tail"][-300:]})
    res["_comment"] = (
        "EXP-011 results.json (LIVE). Every value read from "
        "experiments/EXP-011/trajectories/*.json by scripts/run_exp011.py --score. "
        "ADMITTED SET (brief section 5 park-and-continue): meta.cold_baseline is "
        "derived from the attempt-1 SOLO probe record (never from a flag) -- 'FAIL' iff "
        "the cold solo's checker BOTH exited non-zero AND printed its own J01A1-FAIL token "
        "(ADMITTED, scored), 'PASS' iff it exited zero with its J01A1-PASS token (PARKED, "
        "not run, omitted from tasks{}). A run whose checker rendered NO verdict (crash -- "
        "e.g. the frozen 180 s pytest cap blowing under host load) is VOID: the scorer "
        "refuses and nothing is admitted or parked. meta.admitted_tasks/"
        "meta.parked_tasks restate the derived sets; the gate errors (exit 3) if they "
        "disagree. The reason rho handed to every hot arm is EXTRACTED from the cold "
        "solo's own re-run checker output (property = failing test node id, assertion = "
        "first 'E ' line); R1 carries the reason only, R2 the reason plus the artifact. "
        "Scoring rule (identical to EXP-008/009/010, applied uniformly): success = "
        "checker exit 0; recovery = success; unsupported_completions = 0 (every "
        "completion checker-graded); duplication = claimed regions beyond the first per "
        "run (solo -> 0); diversity = 1 for a solo, distinct contributing regions for a "
        "colony pass, 1 for a colony fail; reasoning_coverage = fraction of that run's "
        "workers with persisted reasoning. Costs are usage.cost verbatim; colony costs "
        "are usage_total.cost. tool_calls: solo = model calls, colony = trajectory "
        "tool_calls.")
    res["meta"]["date"] = str(date.today())
    res["meta"]["runner"] = RUNNER_NAME + f" (lane {LANE} / {MODEL}, include_reasoning=true)"
    res["meta"]["cold_baseline"] = cold_baseline
    res["meta"]["admitted_tasks"] = admitted
    res["meta"]["parked_tasks"] = parked
    res["meta"]["a0_probes"] = probes
    handed = {}
    for tid in admitted:
        try:
            rec = build_record(tid, "R1", _load_traj("A", tid, "attempt-1")["content"],
                               "EXP-011 A-cold attempt-1 probe")
            handed[tid] = {"source": rec["source"], "form": rec["form"],
                           "rho_property": rec["rho_property"],
                           "rho_chars": len(rec["rho"]),
                           "payload_chars_R1": rec["payload_chars"]}
        except RuntimeError as e:
            handed[tid] = {"error": str(e)}
    for tid in parked:
        handed[tid] = {"parked": "cold solo PASSed the frozen checker (A-0 unmeetable); "
                                 "no attempt-2 run, no handed record"}
    res["meta"]["handed_records"] = handed
    res["meta"]["lineage_void_tasks"] = []
    res["tasks"] = {tid: res["tasks"][tid] for tid in admitted} if admitted else {}
    if admitted:
        missing = ([f"{a}-{t}-attempt-1" for t in admitted for a in COLD_ARMS
                    if not traj_path(a, t, "attempt-1").exists()]
                   + [f"{a}-{t}-attempt-2" for t in admitted for a in HOT_ARMS
                      if not traj_path(a, t, "attempt-2").exists()])
        if missing:
            raise RuntimeError(f"cannot score: missing trajectories {missing}")
        for tid in admitted:
            t = res["tasks"][tid]
            t["cold"] = {"A": _readings(tid, "attempt-1", "A"),
                         "C_retry": _readings(tid, "attempt-1", "C_retry"),
                         "C_single": _readings(tid, "attempt-1", "C_single")}
            t["hot"] = {a: _readings(tid, "attempt-2", a) for a in HOT_ARMS}
            t["colony_rounds"] = {
                "C_retry_cold": len(_load_traj("C_retry", tid, "attempt-1")["rounds"]),
                "C_retry_hot": len(_load_traj("C_retry", tid, "attempt-2")["rounds"]),
                "C_single_cold": len(_load_traj("C_single", tid, "attempt-1")["rounds"]),
                "C_single_hot": len(_load_traj("C_single", tid, "attempt-2")["rounds"])}
        res["meta"]["cumulative_spend_usd"] = round(
            sum(res["tasks"][t][ph][a]["cost_usd"] for t in admitted
                for ph, arms in (("cold", ("A", "C_retry", "C_single")),
                                 ("hot", HOT_ARMS)) for a in arms), 9)
        spend = res["meta"]["cumulative_spend_usd"]
        if spend > res["meta"]["cumulative_spend_stop_line_usd"]:
            print(f"WARNING: cumulative spend ${spend:.4f} exceeds the pre-approved "
                  f"stop-line ${res['meta']['cumulative_spend_stop_line_usd']} — "
                  "brief section 6 requires a Kail decision before more spend")
    out = Path(res_path) if res_path else (EXP / "results.json")
    out.write_text(json.dumps(res, indent=1))
    print(f"WROTE {out}")
    print(json.dumps({"cold_baseline": cold_baseline, "admitted": admitted,
                      "parked": parked,
                      "cumulative_spend_usd": res["meta"].get("cumulative_spend_usd"),
                      "handed_records": handed}, indent=1))
    return 0


# ---------------------------------------------------------------- dry check ----
# Zero live calls, no key loaded. The dry check exercises the whole substrate except
# the lane: redaction, seal, the offline checker re-run, rho extraction + the two
# record forms, the ratio knob's round arithmetic, and the A-0 guard. It uses
# EXP-010's RECORDED cold-solo trajectory as the extractor's input because EXP-011's
# own probe has not been paid for yet -- against EXP-011's own frozen snapshot, which
# the seal proves is byte-identical to the one that run was scored on.


class HostStarved(RuntimeError):
    """The host cannot carry the frozen checker inside its cap (load), so the dry check
    has no substrate signal. Reported as its own state -- never as a substrate problem,
    and never as a FAIL. The paid probe is protected by probe_preflight."""


def dry():
    problems = []

    def note(msg):
        print(f"  . {msg}")

    # 1. seal: no seal / tampered seal = no run
    try:
        seal = json.loads((TASKS / "FREEZE.json").read_text())
        for snap in FZ.SNAPSHOTS:
            _, dh = FZ.digest_dir(TASKS / snap)
            if dh != seal["snapshots"][snap]["hash"]:
                problems.append(f"{snap}: seal mismatch (snapshot edited after freeze?)")
        note(f"seal INTACT over {len(FZ.SNAPSHOTS)} snapshots "
             f"({sum(len(v['files']) for v in seal['snapshots'].values())} files)")
    except (FileNotFoundError, json.JSONDecodeError) as e:
        problems.append(f"seal unreadable: {e}")

    # 2. redaction + the trap guard
    for tid in TASK_IDS:
        for at in ("attempt-1", "attempt-2"):
            raw = (TASKS / tid / at / "TASK.md").read_text()
            if TRAP_SENTINEL not in raw:
                problems.append(f"{tid}/{at}: TASK.md carries no redactable sentinel")
            if TRAP_SENTINEL in R.redact_trap(raw):
                problems.append(f"{tid}/{at}: redaction left the sentinel in the prompt")
    try:
        check_no_trap("x " + TRAP_SENTINEL + " y", "dry-test")
        problems.append("check_no_trap did not reject a sentinel-bearing string")
    except AssertionError:
        pass
    note("redaction drops the sentinel from every prompt; the guard rejects it")

    # 2b. verdict evidence: a checker CRASH is never a FAIL (host-load hazard, 2026-09-12).
    #     Pure Python on purpose -- it must hold even when the host cannot run the checker,
    #     so it sits ahead of every step that needs one.
    crash_tail = "Traceback (most recent call last): subprocess.TimeoutExpired: 180 s"
    cases = [({"checker": {"exit_code": 1, "verdict_marker": "J01A1-FAIL",
                           "output_tail": "J01A1-FAIL FAILED x"}}, "FAIL"),
             ({"checker": {"exit_code": 0, "verdict_marker": "J01A1-PASS",
                           "output_tail": "J01A1-PASS"}}, "PASS"),
             ({"checker": {"exit_code": 1, "verdict_marker": "J01A1-FAIL",
                           "output_tail": "z" * 620}}, "FAIL"),  # token only in the field
             ({"checker": {"exit_code": 1, "verdict_marker": None,
                           "output_tail": crash_tail}}, "CRASHED"),
             ({"checker": {"exit_code": 1, "verdict_marker": None,
                           "output_tail": "J01A1-PASS"}}, "CRASHED"),
             ({"checker": {"exit_code": 0, "verdict_marker": "J01A1-FAIL",
                           "output_tail": "J01A1-FAIL x"}}, "CRASHED"),
             ({"checker_exit": 1, "checker_verdict": "J01A2-FAIL FAILED y"}, "FAIL"),
             ({"checker_exit": 0, "checker_verdict": "J01A2-PASS"}, "PASS"),
             ({"checker_exit": 0, "checker_verdict": crash_tail}, "CRASHED")]
    for i, (d_i, want) in enumerate(cases):
        got, _tok, _rc = checker_state(d_i)
        if got != want:
            problems.append(f"verdict-evidence case {i}: checker_state -> {got}, want {want}")
    long_line = "J01A2-FAIL " + " | ".join(f"FAILED check/spec_j1a2.py::t{k}"
                                           for k in range(20))
    if verdict_token(long_line) != "J01A2-FAIL":
        problems.append("verdict_token lost the token on a long checker line")
    if verdict_token(long_line[-500:]) is not None:
        problems.append("premise check: a 500-char tail now still carries the token — the "
                        "truncation premise behind `verdict_marker` changed; re-read it")
    for tid2 in TASK_IDS:
        for at2, tag in (("attempt-1", "J01A1"), ("attempt-2", "J01A2")):
            src_chk = (TASKS / tid2 / at2 / "check" / "check.py").read_text()
            if f'TAG = "{tag}"' not in src_chk:
                problems.append(f"{tid2}/{at2}: frozen checker TAG is not {tag}")
            if '"-PASS"' not in src_chk or '"-FAIL "' not in src_chk:
                problems.append(f"{tid2}/{at2}: frozen checker does not print both "
                                f"{tag} verdict tokens")
    if not 0 < PROBE_PREFLIGHT_MAX_S < 180:
        problems.append("PROBE_PREFLIGHT_MAX_S is not inside the frozen 180 s cap")
    note("verdict evidence: FAIL/PASS require the checker's OWN token; no token (or a "
         "token/exit disagreement) is CRASHED and never scored; pre-flight budget "
         f"{PROBE_PREFLIGHT_MAX_S:.0f}s < the 180 s cap")

    # 3. every frozen snapshot still demonstrably FAILs its own checker in a /tmp copy.
    #    A checker that cannot render a verdict inside its frozen cap is a HOST symptom
    #    (raised as HostStarved -> main reports it), never a substrate signal.
    rc_by = {}
    for tid in TASK_IDS:
        for at in ("attempt-1", "attempt-2"):
            tmp = Path(tempfile.mkdtemp(prefix=f"exp011-dry-{tid}-{at}-"))
            t0 = time.monotonic()
            try:
                wd = tmp / tid
                shutil.copytree(TASKS / tid / at, wd)
                try:
                    verdict, rc, _raw = run_checker(wd)
                except subprocess.TimeoutExpired as e:
                    raise HostStarved(
                        f"{tid}/{at}: the frozen checker rendered no verdict within its cap "
                        f"after {time.monotonic() - t0:.0f}s ({type(e).__name__})")
                if verdict_token(verdict, _raw) is None:
                    raise HostStarved(
                        f"{tid}/{at}: the frozen checker crashed without a verdict token "
                        f"(rc={rc}) -- the substrate was not exercised")
                rc_by[(tid, at)] = rc
                if rc == 0:
                    problems.append(f"{tid}/{at}: frozen snapshot PASSED its checker")
            finally:
                shutil.rmtree(tmp, ignore_errors=True)
    note("frozen snapshots FAIL (verdict token present): " +
         ", ".join(f"{t}/{a}=rc{rc_by[(t, a)]}" for (t, a) in sorted(rc_by)))

    # 4. replay fidelity: re-applying the RECORDED cold-solo output reproduces the
    #    recorded A-0 failure on EXP-011's own frozen snapshot (offline).
    tid, at = "J-01", "attempt-1"
    src010 = SRC010 / "trajectories" / f"A-{tid}-{at}-mimo-v2.5.json"
    if not src010.exists():
        problems.append(f"dry source trajectory missing: {src010}")
        cold_content, recorded = "", None
    else:
        d010 = json.loads(src010.read_text())
        cold_content, recorded = d010["content"], d010["checker"]["exit_code"]
        tmp = Path(tempfile.mkdtemp(prefix="exp011-dry-replay-"))
        try:
            wd = tmp / tid
            shutil.copytree(TASKS / tid / at, wd)
            written = replay_cold_files(cold_content, regions_of(TASKS / tid / at), TASKS / tid / at, wd)
            verdict, rc, _raw = run_checker(wd)
            if rc != recorded:
                problems.append(f"replay of the recorded cold solo gives rc={rc}, "
                                f"recorded {recorded} — substrate or extractor drifted")
            if not written:
                problems.append("replay applied no files from the recorded cold solo")
            note(f"replay of EXP-010's cold solo on EXP-011's snapshot: rc={rc} "
                 f"(recorded {recorded}), files={sorted(written)}")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    # 5. rho extraction + the two record forms
    if cold_content:
        rho_a = extract_rho(cold_content, TASKS / tid / at, regions_of(TASKS / tid / at))
        rho_b = extract_rho(cold_content, TASKS / tid / at, regions_of(TASKS / tid / at))
        if rho_a["PROPERTY"] != rho_b["PROPERTY"] or rho_a["ASSERTION"] != rho_b["ASSERTION"]:
            problems.append("rho extraction is not deterministic across two offline runs")
        if not rho_a["PROPERTY"].startswith("check/") or "::" not in rho_a["PROPERTY"]:
            problems.append(f"rho PROPERTY is not a test node id: {rho_a['PROPERTY']!r}")
        if not rho_a["ASSERTION"].startswith("E "):
            problems.append(f"rho ASSERTION is not an 'E ' line: {rho_a['ASSERTION']!r}")
        if TRAP_SENTINEL in rho_a["ASSERTION"] or TRAP_SENTINEL in rho_a["PROPERTY"]:
            problems.append("rho carries the trap sentinel")
        note(f"rho (offline, deterministic): {rho_a['PROPERTY']} | "
             f"{rho_a['ASSERTION'][:90]}…")
        r1 = build_record(tid, "R1", cold_content, "harness self-test source")
        r2 = build_record(tid, "R2", cold_content, "harness self-test source")
        if r1["rho"] != r2["rho"]:
            problems.append("rho differs between R1 and R2 (it must be byte-identical)")
        emitted = rho_a["files"].get("app/ledger.py", "")
        frozen = (TASKS / tid / at / "app" / "ledger.py").read_text()
        if not emitted:
            problems.append("replay captured no emitted body for app/ledger.py")
        if emitted.strip() == frozen.strip():
            problems.append("the emitted artifact equals the frozen snapshot body — the "
                            "artifact must be the cold solo's own fix, not the original")
        if emitted and emitted.strip() not in r2["payload_text"]:
            problems.append("R2 (reason+artifact) is missing the cold solo's emitted body")
        if emitted and emitted.strip() in r1["payload_text"]:
            problems.append("R1 (reason-only) carries the artifact body")
        if r1["payload_chars"] >= r2["payload_chars"]:
            problems.append("R1 payload is not smaller than R2 "
                            f"({r1['payload_chars']} vs {r2['payload_chars']})")
        if TRAP_SENTINEL in r1["payload_text"] or TRAP_SENTINEL in r2["payload_text"]:
            problems.append("a handed record carries the trap sentinel")
        note(f"record forms: R1 {r1['payload_chars']} chars (reason only) vs "
             f"R2 {r2['payload_chars']} chars (reason + {r2['artifact_chars']} chars artifact); "
             f"rho identical in both; sentinel absent")
    else:
        problems.append("no recorded cold-solo content available for the rho self-test")

    # 6. the ratio knob's round arithmetic, on J-01's own 3 regions
    regions3 = regions_of(TASKS / "J-01" / "attempt-1")
    rounds_by_ratio = {}
    for ratio, n in sorted(COLONY_WORKERS.items()):
        ids = list(R.SPECIES)[:n]
        hill = {"regions": [{"label": r["label"], "skill_tag": r["skill_tag"],
                             "pressure": r["pressure_seed"], "status": "open",
                             "claimed_by": None} for r in regions3], "trails": []}
        worked, budget, seen = set(), [len(regions3)], []
        for _rnd in range(1, R.MAX_ROUNDS + 1):
            c = R9.claim_round_009(hill, R.perceive(hill), ids, budget, worked)
            if not c:
                break
            seen.append(sorted(v["region"] for v in c.values()))
            worked.update(v["region"] for v in c.values())
            for region in worked:                       # a failed round inhibits its region
                hill["trails"].append({"region": region, "kind": "inhibit",
                                       "strength": R.INHIBIT_STRENGTH, "round": _rnd})
        rounds_by_ratio[ratio] = (len(seen), seen)
    if rounds_by_ratio["retry"][0] < 2:
        problems.append(f"2W/3R colony did not reach a retry round: {rounds_by_ratio['retry']}")
    if rounds_by_ratio["single"][0] != 1:
        problems.append(f"3W/3R colony is not single-pass: {rounds_by_ratio['single']}")
    note("ratio knob offline (frozen physics): " +
         "; ".join(f"{RATIO_LABEL[k]} -> {v[0]} round(s) {v[1]}" for k, v in
                   sorted(rounds_by_ratio.items())))

    # 7. the A-0 guard refuses anything but a recorded cold FAIL
    for tid2 in TASK_IDS:
        st = probe_state(tid2)
        if st == "ADMITTED":
            note(f"A-0 guard: {tid2} ADMITTED (probe recorded) — live arms are runnable")
            continue
        try:
            require_admitted(tid2)
            problems.append(f"A-0 guard did not refuse {tid2} in state {st}")
        except SystemExit:
            note(f"A-0 guard refuses {tid2} in state {st} (no spend before A-0)")

    # 8. production rho requires EXP-011's OWN probe (no override before it exists)
    if probe_state(tid) != "ADMITTED":
        try:
            resolve_handed_record(tid, "R1")
            problems.append("resolve_handed_record produced a record without EXP-011's "
                            "own A-cold probe (the override leaked into production)")
        except SystemExit:
            pass

    # 9. the results template carries every cell the scorer fills
    tmpl = json.loads((EXP / "results.template_011.json").read_text())
    for arm in COLD_ARMS:
        for field in ("success", "cost_usd", "tool_calls", "reasoning_coverage",
                      "duplication", "unsupported_completions", "diversity", "recovery"):
            if field not in tmpl["tasks"]["J-01"]["cold"][arm]:
                problems.append(f"template cold.{arm} missing {field}")
    for arm in HOT_ARMS:
        for field in ("success", "cost_usd", "tool_calls", "reasoning_coverage",
                      "duplication", "unsupported_completions", "diversity", "recovery",
                      "record_form"):
            if field not in tmpl["tasks"]["J-01"]["hot"][arm]:
                problems.append(f"template hot.{arm} missing {field}")
    note("results template carries every cell the scorer fills")

    if problems:
        print("DRY CHECK: PROBLEMS")
        for p in problems:
            print(f"  ! {p}")
        return 1
    print("DRY CHECK: OK — seal intact; redaction clean; trap guard live; verdict evidence "
          "requires the checker's own token (a crash is never a FAIL); both frozen snapshots "
          "still FAIL; the recorded cold solo replays to the same FAIL on "
          "EXP-011's own snapshot; rho extraction is offline and deterministic (property "
          "+ assertion, sentinel-free); R1 carries the reason alone and R2 the reason plus "
          "artifact with identical rho; the ratio knob yields 2 rounds at 2W/3R and 1 at "
          "3W/3R; the A-0 guard refuses every unadmitted arm; the scorer's template cells "
          "all exist. Zero live calls, no key loaded.")
    return 0


def record_report(task_id):
    """Print the handed record (both forms) at zero live calls. Production source only."""
    out = {}
    for form in ("R1", "R2"):
        rec = resolve_handed_record(task_id, form)
        out[form] = {"form_label": rec["form_label"], "source": rec["source"],
                     "rho": rec["rho"], "payload_chars": rec["payload_chars"],
                     "artifact_chars": rec["artifact_chars"]}
    print(json.dumps(out, indent=1))
    print(f"rho byte-identical across forms: {out['R1']['rho'] == out['R2']['rho']}")
    return 0


def probe5(task_id, n=5, plan_only=False):
    """AMEND-001 (2026-09-12, declared before the first paid call): run the cold
    solo N times and record every outcome.

    Why: the inherited A-0 admission rule admits a task on a SINGLE recorded cold
    FAIL, which selects on noise — regression to the mean on the hot run then
    looks like memory (Echo review addition 3). EXP-011's admission criterion is
    NOT changed: replicate 1 writes the canonical `attempt-1` trajectory that the
    pre-registered gate already reads. Replicates 2..N are recorded evidence about
    the trap's reliability, published with the results either way. From EXP-012
    the >=3/5 rule is the pre-registered criterion (HYP-015 section 3).
    """
    assert task_id in TASK_IDS, f"unknown task {task_id}"
    canonical = traj_path("A", task_id, "attempt-1")
    have_canonical = canonical.exists()
    if plan_only:  # zero spend: print exactly what a real run would do
        print(json.dumps({
            "task": task_id, "n": n,
            "canonical_attempt_1_exists": have_canonical,
            "replicate_1_action": ("record from the existing file, do NOT re-run"
                                   if have_canonical else "RUN (writes canonical attempt-1)"),
            "replicates_that_would_run": list(range(1 if not have_canonical else 2, n + 1)),
            "est_cost_usd": round((n - (1 if have_canonical else 0)) * 0.0021, 4),
            "a0_criterion": "unchanged; replicate 1 (canonical) is the gate's input",
        }, indent=1))
        return 0
    key, keyname = load_lane_key()
    task_src = frozen_task_src(task_id, "attempt-1")
    out = {"task": task_id, "amendment": "AMEND-001", "model": MODEL, "lane": LANE,
           "purpose": "cold-baseline reliability evidence (Echo add. 3); "
                      "does NOT change EXP-011's pre-registered A-0 rule",
           "n": n, "replicates": []}
    # EVIDENCE PRESERVATION: if the canonical attempt-1 cold probe already exists
    # (one was run and committed by a concurrent lab tick on 2026-09-12), it IS
    # replicate 1 and must NOT be overwritten. It is recorded from the file as-is
    # and the remaining replicates are run fresh. Re-running it would destroy a
    # recorded A-0 artifact — allowed only via probe5_force(task_id).
    canonical = traj_path("A", task_id, "attempt-1")
    fails = 0
    first = 1
    if have_canonical:
        d0 = json.loads(canonical.read_text())
        rc0 = _exit_code(d0)
        out["replicates"].append({
            "replicate": 1, "out_suffix": "(existing canonical attempt-1 — recorded, NOT re-run)",
            "checker_exit": rc0, "cold_fail": rc0 != 0,
            "cost_usd": round(float((d0.get("usage") or {}).get("cost") or 0.0), 6),
            "reasoning_chars": len(d0.get("reasoning") or ""),
            "wall_clock_s": d0.get("wall_clock_s"),
            "verdict_tail": str((d0.get("checker") or {}).get("output_tail", ""))[-160:],
        })
        fails += 0 if rc0 == 0 else 1
        first = 2
    for k in range(first, n + 1):
        suffix = "" if k == 1 else f"-rep{k}"
        probe_preflight(task_id, "attempt-1")
        rc = run_a_debug(task_id, "attempt-1", "A", key, keyname, task_src, None,
                         out_suffix=suffix)
        d = _load_traj("A", task_id, "attempt-1" + suffix)
        out["replicates"].append({
            "replicate": k,
            "out_suffix": suffix or "(canonical attempt-1 — the A-0 gate's input)",
            "checker_exit": rc, "cold_fail": rc != 0,
            "cost_usd": round(float((d.get("usage") or {}).get("cost") or 0.0), 6),
            "reasoning_chars": len(d.get("reasoning") or ""),
            "wall_clock_s": d.get("wall_clock_s"),
            "verdict_tail": str((d.get("checker") or {}).get("output_tail", ""))[-160:],
        })
        fails += 0 if rc == 0 else 1
    out["cold_fails"] = fails
    out["observed_cold_fail_rate"] = round(fails / n, 3)
    out["gate_input"] = "replicate 1 IS the canonical attempt-1 trajectory read by A-0"
    out["a0_criterion_unchanged"] = True
    if fails == n:
        out["reading"] = (f"{fails}/{n} cold FAILs — trap is reliable; the A-0 admission "
                          f"now rests on {fails} independent failures, not one")
    elif fails == 0:
        out["reading"] = (f"cold solo PASSES all {n} replicates — not load-bearing; do NOT "
                          f"spend on this task")
    else:
        out["reading"] = (f"UNSTABLE cold baseline ({fails}/{n}) — selection-on-noise risk; "
                          f"publish this with the results; >=3/5 is law from EXP-012")
    p = EXP / "probes"
    p.mkdir(parents=True, exist_ok=True)
    (p / "cold_probe_replicates.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != "replicates"}, indent=1))
    print(f"PROBE5 {task_id}: {fails}/{n} cold FAILs -> {out['reading']}")
    return 0


# ---- arm/attempt dispatch (AMEND-001c, 2026-09-12) -----------------------------------------
# The brief's seven runs use SEVEN arm names but eight invocations: the colony arms carry the
# SAME name across attempts (C_retry/C_single attempt-1 = the cold colony; attempt-2 = the hot
# colony that inherits its hill, brief section 3 arms 2/3 and 6/7), while the solo arms have one
# fixed attempt each (A = cold, A_R1/A_R2 = hot).
# The first cut derived "cold" from `arm in COLD_ARMS` and therefore REJECTED attempt-2 for
# C_retry/C_single -- making two of the seven pre-registered arms unrunnable. Found 2026-09-12 by
# running the phase-4 driver at $0.00 (the assertion fires before any lane key is read). No
# verdict math, no threshold, no treatment and no record content is touched by this fix.

VALID_INVOCATIONS = (
    ("A", "attempt-1"), ("C_retry", "attempt-1"), ("C_single", "attempt-1"),
    ("A_R1", "attempt-2"), ("A_R2", "attempt-2"),
    ("C_retry", "attempt-2"), ("C_single", "attempt-2"),
)


def arm_attempt_ok(arm, attempt):
    """(ok, why) for one arm/attempt invocation. $0.00 and side-effect free: this function IS the
    dispatch rule, and it is exercised offline by `--dispatch-check`."""
    if arm not in COLD_ARMS + HOT_ARMS:
        return False, f"unknown arm {arm!r} (rostered: {COLD_ARMS + HOT_ARMS})"
    if attempt not in ("attempt-1", "attempt-2"):
        return False, f"unknown attempt {attempt!r}"
    if KIND[arm] == "solo":
        expected = "attempt-1" if arm == "A" else "attempt-2"
        if attempt != expected:
            return False, (f"arm {arm} is a solo arm fixed to {expected}; got {attempt} "
                           f"(A = the cold solo, A_R1/A_R2 = the hot solos)")
        return True, f"{arm} {attempt} (solo)"
    return True, (f"{arm} {attempt} ({'cold' if attempt == 'attempt-1' else 'hot'} colony, "
                  f"{RATIO_LABEL[RATIO_OF_ARM[arm]]})")


def main():
    if len(sys.argv) >= 2 and sys.argv[1] == "--dispatch-check":
        bad = []
        for a, att in VALID_INVOCATIONS:
            ok, why = arm_attempt_ok(a, att)
            print(f"  [{'ok' if ok else 'REJECTED'}] {a} {att}: {why}")
            if not ok:
                bad.append((a, att))
        for a, att in (("A", "attempt-2"), ("A_R1", "attempt-1"),
                       ("C_retry", "attempt-3"), ("nope", "attempt-1")):
            ok, why = arm_attempt_ok(a, att)
            print(f"  [{'ACCEPTED (BUG)' if ok else 'rejected'}] {a} {att}: {why}")
            if ok:
                bad.append((a, att))
        print(f"DISPATCH CHECK: {'OK' if not bad else 'FAILED ' + str(bad)} "
              f"({len(VALID_INVOCATIONS)} valid invocations accepted, 4 invalid rejected)")
        return 0 if not bad else 1
    if len(sys.argv) >= 3 and sys.argv[1] == "probe5":
        return probe5(sys.argv[2])
    if len(sys.argv) >= 3 and sys.argv[1] == "probe5-plan":
        return probe5(sys.argv[2], plan_only=True)
    if len(sys.argv) >= 2 and sys.argv[1] == "--dry":
        try:
            return dry()
        except HostStarved as e:
            print(f"DRY CHECK: HOST-STARVED — {e}. No substrate signal and no verdict; the "
                  "substrate is not implicated and no live spend is at risk (probe_preflight "
                  "refuses any paid probe until the host can carry the checker). Re-run the "
                  "dry check when the host is quieter.")
            return 3
        except subprocess.TimeoutExpired as e:
            print(f"DRY CHECK: HOST-STARVED — a frozen checker exceeded its cap during the "
                  f"dry run ({str(e)[:160]}). No substrate signal; re-run when quieter.")
            return 3
    if len(sys.argv) >= 2 and sys.argv[1] == "--score":
        return score(sys.argv[2] if len(sys.argv) > 2 else None)
    if len(sys.argv) >= 2 and sys.argv[1] == "--smoke":
        key, name = load_lane_key()
        return smoke(key, name)
    if len(sys.argv) >= 2 and sys.argv[1] == "--a0":
        admitted, _rows = a0_report()
        return 0 if admitted else 1
    if len(sys.argv) >= 2 and sys.argv[1] == "--record":
        return record_report(sys.argv[2])

    if len(sys.argv) >= 3 and sys.argv[1] == "probe":
        arm, task_id, attempt = "A", sys.argv[2], "attempt-1"
    else:
        arm, task_id, attempt = sys.argv[1], sys.argv[2], sys.argv[3]
        ok, why = arm_attempt_ok(arm, attempt)
        assert ok, why
        assert task_id in TASK_IDS, f"unknown task {task_id}"

    # A-0 gate: the A-cold attempt-1 run IS the probe and is always allowed; every
    # other run for a task requires that probe to have FAILed (brief section 5).
    is_probe = (arm == "A" and attempt == "attempt-1")
    if not is_probe:
        require_admitted(task_id)
    else:
        # $0.00 rehearsal of the grader before the only paid step (see probe_preflight):
        # the frozen checker must render its FAIL token inside the 180 s cap, or no spend.
        probe_preflight(task_id, attempt)

    key, keyname = load_lane_key()
    task_src = frozen_task_src(task_id, attempt)
    record = None
    if attempt == "attempt-2":
        record = resolve_handed_record(task_id, RECORD_FORM_HOT[arm])
        print(f"HANDED RECORD {task_id}: form={record['form']} "
              f"rho={record['rho_property']} payload_chars={record['payload_chars']} "
              f"artifact_chars={record['artifact_chars']}", flush=True)
    inherited = None
    if attempt == "attempt-2" and KIND[arm] == "colony":
        d = _load_traj(arm, task_id, "attempt-1")
        inherited = [{"region": t["region"], "kind": t["kind"],
                      "strength": round(float(t["strength"]) * INTER_ATTEMPT_DECAY, 4),
                      "strength_attempt1": float(t["strength"]),
                      "evidence": t["evidence"], "round": 0, "inherited": True,
                      "from": f"{arm}-{task_id}-attempt-1", "decay": INTER_ATTEMPT_DECAY}
                     for t in d["rounds"][-1]["hill_trails"]]
    if KIND[arm] == "solo":
        rc = run_a_debug(task_id, attempt, arm, key, keyname, task_src, record)
    else:
        rc = run_c_debug(task_id, attempt, arm, key, keyname, task_src, record, inherited)
    if is_probe:
        st = probe_state(task_id)
        print(f"A-0 PROBE {task_id}: checker rc={rc} -> admission state {st}", flush=True)
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
