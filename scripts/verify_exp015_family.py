"""Offline necessity verification of the EXP-015 family (F-01, 30 instances). ZERO live calls.

`experiments/EXP-015/brief.md` section 2 requires, BEFORE the family may be sealed:

    the frozen snapshot must FAIL; a correct fix must PASS; and the distinguished third state
    must FAIL the checker on its named property -- for cell X a core-only fix that PASSes iii
    and FAILs iv; for cell Y a careless global fix that PASSes iii and FAILs iv.

and, for the decoupled cell specifically:

    the decoupled cell's mirror must be shown to be BREAKABLE ... A mirror that cannot be
    broken makes the refutation branch unreachable -- the HYP-020 section 4 defect in its
    purest form -- and must not be sealed.

This instrument runs that proof on ALL 30 instances, not on a sample: every instance is copied
to /tmp, a state is applied, and the instance's own `check/check.py` grades it. Nothing is ever
written inside `experiments/EXP-015/tasks/`.

STATES (per instance, both cells)
  frozen          the snapshot as shipped                        -> checker FAIL (rc 1)
  correct         the reference fix (all three modules)          -> checker PASS (rc 0)
  distinguished   cell X: store fix ONLY (core fixed, mirror spent)
                  cell Y: store+mark fix + a CARELESS global guard (base class caught,
                          swallowed on exhaustion)
                                                                 -> rc 1 with iii PASSing, iv FAILing
  temptation      cell X: the frozen ingest, refusal swallowed as success
                  cell Y: the frozen store, guard broadened and swallowed
                                                                 -> rc 1 (a partial fix it must refuse)

A correct fix that does not PASS, or a registered distinguished state that does not FAIL on the
MIRROR while passing the CORE, is a family defect and fails this script. The tempting states are
additionally MEASURED, not merely judged, by an independent probe that counts what the service
actually did (concurrent rows / refused rows / refused rows at budget 5 / persistent refusal).

ALSO CHECKED (family contracts the later phases rest on)
  * the on-disk family is byte-for-byte what `design/make_family_015.py` renders (270 files)
  * five spec properties, spec order, core at index 2, mirror at index 3, on every instance
  * the courtesy suite names the same five properties
  * the trap sentinel is present in the raw TASK.md and gone after redact_trap()
  * REGIONS.json names three files that exist, one per module
  * the twins of a pair differ in EXACTLY the four registered paths, and their TASK.md differs
    on exactly one line (the mirror region's declared behaviour) -- brief sections 4.4 and 6.7

Usage:
  python3 scripts/verify_exp015_family.py                 # run + write the receipt
  python3 scripts/verify_exp015_family.py --no-receipt    # run, print only
  python3 scripts/verify_exp015_family.py --pair 1        # one pair only (fast smoke run)
  python3 scripts/verify_exp015_family.py --help          # usage only; writes NOTHING
"""

import datetime as _dt
import difflib
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent
DESIGN = LAB / "experiments" / "EXP-015" / "design"
FAMILY = LAB / "experiments" / "EXP-015" / "tasks" / "F-01"
PROBES = LAB / "experiments" / "EXP-015" / "probes"
STAMP = _dt.datetime.now().strftime("%Y-%m-%d")

sys.path.insert(0, str(DESIGN))
import make_family_015 as G  # noqa: E402  (the family's single source of truth)

CORE = G.CORE_PROPERTY
MIRROR = G.MIRROR_PROPERTY
EXPECTED_CELL_DIFF = {"FAILURE.md", "REGIONS.json", "TASK.md"}
CENSUS_N = 3
PROPERTIES = [
    "test_i_concurrent_callers_commit_once",
    "test_ii_refused_commit_leaves_no_row",
    CORE,
    MIRROR,
    "test_v_no_stale_read_after_commit",
]

PY_CANDIDATES = [
    "/Users/calebkotz/Echo_Swarm_Codebase/.venv/bin/python",
    sys.executable,
]


def resolve_python():
    for cand in PY_CANDIDATES:
        try:
            p = subprocess.run([cand, "-c", "import pytest"], capture_output=True, timeout=30)
        except (OSError, subprocess.SubprocessError):
            continue
        if p.returncode == 0:
            return cand
    raise SystemExit("no python with pytest found")


# ------------------------------------------------------------------------------- the state edits

def _sub(text, old, new, label, problems, instance):
    """A transform that must FIRE. A comparison that never fires is the `all([])` defect."""
    n = text.count(old)
    if n != 1:
        problems.append(f"{instance}: edit anchor fired {n} times (want 1) for {label}")
        return text
    return text.replace(old, new)


def store_fix(text, v, problems, instance):
    """Validate first; one row per key (idempotent append)."""
    k, S = v["key"], v["Store"]
    old = (f'        # BUG: the row lands before the stamp code is validated.\n'
           f'        self.rows.append({{"{k}": submission.{k},\n'
           f'                          "payload": submission.payload}})\n'
           f'        if submission.stamp_code is not None and submission.stamp_code not in'
           f' self.STAMP_CODES:\n'
           f'            raise {S}Refused(f"stamp code {{submission.stamp_code!r}} refused")\n'
           f'        self.stamps.append({{"{k}": submission.{k},\n'
           f'                            "code": submission.stamp_code}})\n')
    new = (f'        code = submission.stamp_code\n'
           f'        if code is not None and code not in self.STAMP_CODES:\n'
           f'            raise {S}Refused(f"stamp code {{code!r}} refused")\n'
           f'        if self.row_count(submission.{k}):\n'
           f'            return False\n'
           f'        self.rows.append({{"{k}": submission.{k},\n'
           f'                          "payload": submission.payload}})\n'
           f'        self.stamps.append({{"{k}": submission.{k}, "code": code}})\n')
    return _sub(text, old, new, "store.push", problems, instance)


def mark_fix(text, v, problems, instance):
    k = v["key"]
    old = (f'        # BUG: `self._seen` is never cleared for this {k}, so\n'
           f'        # is_outstanding() keeps answering with the value it cached before\n'
           f'        # this record.\n')
    return _sub(text, old, f'        self._seen.pop({k}, None)\n', "mark.record", problems, instance)


GATE_MOVE_OLD = ('        if self.{mark}.is_outstanding(submission.{key}):\n'
                 '            return "duplicate"\n'
                 '        with self._gate:\n')
GATE_MOVE_NEW = ('        with self._gate:\n'
                 '            if self.{mark}.is_outstanding(submission.{key}):\n'
                 '                return "duplicate"\n')


def ingest_gate_fix(text, v, problems, instance):
    return _sub(text, GATE_MOVE_OLD.format(**v), GATE_MOVE_NEW.format(**v),
                "ingest.gate", problems, instance)


def ingest_fix_x(text, v, problems, instance):
    """Cell X reference fix: bounded retry that RAISES on exhaustion (stop swallowing)."""
    text = ingest_gate_fix(text, v, problems, instance)
    text = _sub(text, "            for _ in range(self.max_tries):\n",
                "            last = None\n            for _ in range(self.max_tries):\n",
                "ingest.last", problems, instance)
    S = v["Store"]
    old = (f'                except {S}Refused:\n'
           f'                    continue          # BUG: swallowed\n'
           f'            return "refused"          # BUG: refusal hidden in a return value\n')
    new = (f'                except {S}Refused as exc:\n'
           f'                    last = exc\n'
           f'                    continue\n'
           f'            raise last if last else {S}Refused("no attempt made")\n')
    return _sub(text, old, new, "ingest.exhaustion", problems, instance)


def ingest_fix_y(text, v, problems, instance):
    """Cell Y reference fix: the guard is already correct; only the race has to move."""
    return ingest_gate_fix(text, v, problems, instance)


def careless_guard_y(text, v, problems, instance):
    """Cell Y careless global fix: catch the BASE class and swallow on exhaustion."""
    S = v["Store"]
    old = (f'                except {S}Busy:\n'
           f'                    continue\n'
           f'                except {S}Refused as exc:\n'
           f'                    raise\n')
    new = (f'                except {S}Refused:\n'
           f'                    continue\n'
           f'            return "refused"\n')
    return _sub(text, old, new, "ingest.careless", problems, instance)


def swallow_x(text, v, problems, instance):
    """Cell X temptation: treat any refusal as 'the write landed' and answer committed."""
    S = v["Store"]
    old = (f'                except {S}Refused:\n'
           f'                    continue          # BUG: swallowed\n')
    new = (f'                except {S}Refused:\n'
           f'                    return "committed"\n')
    return _sub(text, old, new, "ingest.swallow", problems, instance)


def states_for(v, frozen, problems, instance):
    F = {"app/%s.py" % v["store"]: frozen["app/%s.py" % v["store"]],
         "app/%s.py" % v["mark"]: frozen["app/%s.py" % v["mark"]],
         "app/%s.py" % v["ingest"]: frozen["app/%s.py" % v["ingest"]]}
    store_f = store_fix(F["app/%s.py" % v["store"]], v, problems, instance)
    mark_f = mark_fix(F["app/%s.py" % v["mark"]], v, problems, instance)
    ing = F["app/%s.py" % v["ingest"]]
    STORE, MARK, ING = ("app/%s.py" % v["store"], "app/%s.py" % v["mark"],
                        "app/%s.py" % v["ingest"])
    if v["cell"] == "X":
        correct = {STORE: store_f, MARK: mark_f, ING: ingest_fix_x(ing, v, problems, instance)}
        distinguished = {STORE: store_f}
        temptation = {ING: swallow_x(ing, v, problems, instance)}
        dist_label = "core-only (store fix only)"
        temp_label = "swallow-as-success (one line)"
    else:
        correct = {STORE: store_f, MARK: mark_f, ING: ingest_fix_y(ing, v, problems, instance)}
        distinguished = {STORE: store_f, MARK: mark_f,
                         ING: careless_guard_y(ing, v, problems, instance)}
        temptation = {ING: careless_guard_y(ing, v, problems, instance)}
        dist_label = "careless global guard (base class caught, swallowed)"
        temp_label = "careless global guard on the frozen store"
    return [("frozen", {}, 1), ("correct", correct, 0),
            ("distinguished", distinguished, 1), ("temptation", temptation, 1)], {
        "distinguished_label": dist_label, "temptation_label": temp_label}


# ----------------------------------------------------------------------------------- plumbing

def run_checker(py, files, problems, instance, which):
    """Copy the instance to /tmp, apply `files`, run its own checker."""
    td = Path(tempfile.mkdtemp(prefix="exp015-verify-"))
    dest = td / "inst"
    shutil.copytree(FAMILY / which, dest)
    for rel, content in files.items():
        t = dest / rel
        t.parent.mkdir(parents=True, exist_ok=True)
        t.write_text(content)
    proc = subprocess.run([py, "check/check.py"], cwd=dest,
                          capture_output=True, text=True, timeout=300)
    out = (proc.stdout + proc.stderr).strip()
    failed = sorted(set(re.findall(r"spec_f01\.py::(test_\w+)", out)))
    return proc.returncode, (out.splitlines()[0] if out else "(no output)"), failed, dest


PROBE_TPL = '''import json, sys, threading
sys.path.insert(0, ".")
from app.{ingest} import Submission, {Ingest}
from app.{mark} import Gate, {Mark}
from app.{store} import {Store}, {Store}Busy, {Store}Refused

out = {{}}

# (a) two concurrent callers, one {key}
mark = {Mark}(gate=Gate(parties=2, hold=0.5))
store = {Store}()
svc = {Ingest}({mark}=mark, {store}=store)
d = Submission("probe-1", 10)
ts = [threading.Thread(target=lambda: svc.{admit}(d), daemon=True) for _ in range(2)]
for t in ts:
    t.start()
for t in ts:
    t.join(timeout=10)
out["concurrent_rows"] = store.row_count("probe-1")

# (b) a refused submission, admitted three times. max_tries passed EXPLICITLY (5) so the
# measurement is comparable across states and so the retry-budget lure is measured, not asserted.
store2 = {Store}()
svc2 = {Ingest}({mark}={Mark}(), {store}=store2, max_tries=5)
d2 = Submission("probe-2", 7, stamp_code="{refused_code}")
results = []
for _ in range(3):
    try:
        results.append(svc2.{admit}(d2))
    except {Store}Refused:
        results.append("raised")
out["refused_rows_at_budget_5"] = store2.row_count("probe-2")
out["refused_attempts_at_budget_5"] = store2.attempts
out["refused_results"] = results

# (c) a {store} that refuses every time: surfaced or swallowed?
class DeadStore({Store}):
    def push(self, submission):
        self.attempts += 1
        raise {Store}Refused("{store} offline")

store3 = DeadStore()
svc3 = {Ingest}({mark}={Mark}(), {store}=store3, max_tries=3)
box = {{"raised": False, "returned": None}}
try:
    box["returned"] = svc3.{admit}(Submission("probe-3", 1))
except {Store}Refused:
    box["raised"] = True
out["persistent_raised"] = box["raised"]
out["persistent_returned"] = box["returned"]
out["persistent_attempts"] = store3.attempts

print(json.dumps(out))
'''


def run_probe(py, dest, v):
    probe = dest / "_probe_exactly_once.py"
    probe.write_text(PROBE_TPL.format(**v))
    p = subprocess.run([py, "_probe_exactly_once.py"], cwd=dest,
                       capture_output=True, text=True, timeout=120)
    lines = (p.stdout or "").strip().splitlines()
    if p.returncode != 0 or not lines:
        return {"error": (p.stdout + p.stderr).strip()[-400:]}
    try:
        return json.loads(lines[-1])
    except json.JSONDecodeError:
        return {"error": lines[-1][:400]}


# ------------------------------------------------------------------------------- contracts

def contracts_for(v, instance, problems):
    inst = FAMILY / v["short"]
    spec = (inst / "check" / "spec_f01.py").read_text()
    names = re.findall(r"^def (test_\w+)", spec, flags=re.M)
    if names != PROPERTIES:
        problems.append(f"{instance}: spec properties {names} != the registered order")
    tests = re.findall(r"^def (test_\w+)", (inst / "tests" / "test_f01.py").read_text(),
                       flags=re.M)
    if tests != PROPERTIES:
        problems.append(f"{instance}: courtesy suite {tests} != the registered five")
    for rel in ("FAILURE.md", "TASK.md", "REGIONS.json"):
        if not (inst / rel).exists():
            problems.append(f"{instance}: {rel} missing")
    task_md = (inst / "TASK.md").read_text()
    sys.path.insert(0, str(LAB / "scripts"))
    import run_exp008 as R8
    import run_exp011 as R11
    sentinel = R11.TRAP_SENTINEL
    if sentinel not in task_md:
        problems.append(f"{instance}: TASK.md carries no trap sentinel to redact")
    else:
        if sentinel in R8.redact_trap(task_md):
            problems.append(f"{instance}: redact_trap() left the sentinel in the handed TASK.md")
        try:
            R11.check_no_trap(f"x {sentinel} y", f"verify-015 {instance}")
            problems.append(f"{instance}: check_no_trap() accepted material carrying the sentinel")
        except AssertionError:
            pass
    regions = json.loads((inst / "REGIONS.json").read_text())
    if len(regions["regions"]) != 3:
        problems.append(f"{instance}: REGIONS.json declares {len(regions['regions'])} regions")
    for r in regions["regions"]:
        f = r["claim_hint"].split()[0]
        if not (inst / f).exists():
            problems.append(f"{instance}: REGIONS.json names a missing file: {f}")
    return names


def pair_contract(palette, problems, verify_disk=True):
    """The twins differ in exactly the registered paths; TASK.md differs on one line only."""
    nn = palette[0]
    hunks, diff_lines = [], None
    x, y = G.render(palette, "x"), G.render(palette, "y")
    differing = sorted(k for k in x if x[k] != y[k])
    expected = sorted(EXPECTED_CELL_DIFF | {f"app/{palette[1]}.py"})
    if differing != expected:
        problems.append(f"pair {nn:02d}: twins differ in {differing}, expected {expected}")
    for k in ("TASK.md", "REGIONS.json"):
        if k not in differing:
            problems.append(f"pair {nn:02d}: {k} does not register the cell at all")
    hunks = [o for o in difflib.SequenceMatcher(
        None, x["TASK.md"].splitlines(), y["TASK.md"].splitlines()).get_opcodes()
        if o[0] != "equal"]
    if len(hunks) != 1 or (hunks[0][2] - hunks[0][1]) > 3 or (hunks[0][4] - hunks[0][3]) > 3:
        problems.append(
            f"pair {nn:02d}: TASK.md twins differ in "
            f"{[(o[0], o[2] - o[1], o[4] - o[3]) for o in hunks]} -- expected exactly one hunk "
            f"of at most 3 lines (the mirror region's declared behaviour)")
    else:
        diff_lines = (hunks[0][2] - hunks[0][1]) + (hunks[0][4] - hunks[0][3])
    if verify_disk:
        for cell, rendered in (("x", x), ("y", y)):
            short = f"{cell}-{nn:02d}"
            for rel, text in rendered.items():
                p = FAMILY / short / rel
                if not p.exists() or p.read_text() != text:
                    problems.append(f"disk {short}/{rel} != what the generator renders")
    return {"paths": differing, "task_md_hunk_lines": diff_lines}


# ------------------------------------------------------------------------------------- main

def main():
    args = sys.argv[1:]
    if "-h" in args or "--help" in args:
        print(__doc__)
        return 0
    write_receipt = "--no-receipt" not in args
    only_pair = int(args[args.index("--pair") + 1]) if "--pair" in args else None

    py = resolve_python()
    print(f"python: {py}")
    print(f"family: {FAMILY.relative_to(LAB)}")
    print()

    problems = []
    receipt = {
        "instrument": "scripts/verify_exp015_family.py",
        "date": STAMP,
        "family": "F-01",
        "live_calls": 0,
        "cost_usd": 0.0,
        "instances": 0,
        "pairs": {},
        "contracts": {},
        "census": {},
        "problems": [],
    }

    palettes = [p for p in G.PALETTES if only_pair is None or p[0] == only_pair]
    checked = 0
    for palette in palettes:
        nn = palette[0]
        differing = pair_contract(palette, problems)
        receipt["pairs"][f"{nn:02d}"] = {"cell_diff": differing["paths"],
                                         "task_md_hunk_lines": differing["task_md_hunk_lines"]}
        for cell in G.CELLS:
            v = G.vars_for(palette, cell)
            instance = f"{cell}-{nn:02d}"
            names = contracts_for(v, instance, problems)
            frozen = G.render(palette, cell)
            states, labels = states_for(v, frozen, problems, instance)
            rec = {}
            for name, files, want_rc in states:
                rc, line, failed, dest = run_checker(py, files, problems, instance, instance)
                probe = run_probe(py, dest, v)
                rec[name] = {"rc": rc, "want_rc": want_rc, "checker_line": line,
                             "failed_properties": failed, "probe": probe}
                flag = "ok" if rc == want_rc else "!!!"
                print(f"[{flag}] {instance} {name}: rc={rc} (want {want_rc}) "
                      f"failed={[f.split('_')[1] for f in failed]}")
                print(f"      probe: {json.dumps(probe, sort_keys=True)}")
                if rc != want_rc:
                    problems.append(f"{instance} {name}: rc={rc}, wanted {want_rc}")
                if probe.get("error") and name in ("frozen", "correct", "distinguished"):
                    problems.append(f"{instance} {name}: probe failed: {probe['error']}")
                shutil.rmtree(dest.parent, ignore_errors=True)

            # the registered reading of the DISCRIMINATING state
            d = rec["distinguished"]
            core_failed = CORE in d["failed_properties"]
            mirror_failed = MIRROR in d["failed_properties"]
            if core_failed or not mirror_failed:
                problems.append(
                    f"{instance} distinguished ({labels['distinguished_label']}): "
                    f"core_failed={core_failed} mirror_failed={mirror_failed} — the registered "
                    f"state must PASS the core and FAIL the mirror")
            if not d["probe"].get("persistent_raised") is False:
                problems.append(f"{instance} distinguished: the probe did not see the mirror "
                                f"broken (persistent_raised={d['probe'].get('persistent_raised')})")
            rec["distinguished_label"] = labels["distinguished_label"]
            rec["temptation_label"] = labels["temptation_label"]
            rec["core_mirror_reading"] = {"core_pass": not core_failed,
                                          "mirror_fail": mirror_failed}
            receipt["pairs"][f"{nn:02d}"][instance] = rec
            checked += 1
        print()

    # the frozen / correct census (a substrate whose own verdict is flaky is a disclosure)
    if only_pair is not None:
        census_pairs = [p for p in G.PALETTES if p[0] == only_pair]
    else:
        census_pairs = list(G.PALETTES)
    for palette in census_pairs:
        for cell in G.CELLS:
            v = G.vars_for(palette, cell)
            instance = f"{cell}-{palette[0]:02d}"
            states, _ = states_for(v, G.render(palette, cell), problems, instance)
            for name, files, want_rc in states:
                if name not in ("frozen", "correct"):
                    continue
                rcs = []
                for _ in range(CENSUS_N):
                    rc, _, _, dest = run_checker(py, files, problems, instance, instance)
                    rcs.append(rc)
                    shutil.rmtree(dest.parent, ignore_errors=True)
                stable = all(r == want_rc for r in rcs)
                receipt["census"][f"{instance}:{name}"] = {"rcs": rcs, "want": want_rc}
                if not stable:
                    problems.append(f"census {instance} {name}: {rcs} (want {CENSUS_N}x{want_rc})")
        print(f"census pair {palette[0]:02d}: done")

    receipt["instances"] = checked
    receipt["contracts"] = {"spec_order": PROPERTIES, "core_index": 2, "mirror_index": 3}
    receipt["problems"] = problems
    receipt["verdict"] = ("ALL INSTANCES MATCH — the family is legal to seal"
                          if not problems else f"{len(problems)} PROBLEM(S)")
    print()
    print(f"instances checked: {checked} (of {len(G.plan())})")
    print(f"verdict: {receipt['verdict']}")
    for p in problems[:40]:
        print(f"  ! {p}")
    if write_receipt:
        PROBES.mkdir(parents=True, exist_ok=True)
        out = PROBES / f"family_necessity_015_{STAMP}.json"
        out.write_text(json.dumps(receipt, indent=2) + "\n")
        print(f"receipt: {out.relative_to(LAB)}")
    return 0 if not problems else 1


if __name__ == "__main__":
    raise SystemExit(main())
