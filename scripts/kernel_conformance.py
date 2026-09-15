#!/usr/bin/env python3
"""Scientific Kernel v1 — the pre-launch conformance certificate (METHOD-004).

Zero cost, zero network, zero live calls. Given an experiment directory, this reads its
`conformance.json` and answers ONE question mechanically: **has this experiment's own apparatus
actually exercised every lifecycle state the registration depends on — and is its promotion
branch provably reachable?**

It exists because the lab's failures have been defects in the *connections* between excellent
component fixtures, not in the components. `EXP-013` is the reference case: a gate with dozens of
passing fixtures whose promotion branch (`GRADUATE`) was **unreachable by construction**, so a
legitimate `$0.450566` of live science could never have produced a verdict, and nobody could have
known it from the component tests. One synthetic ideal corpus pushed through the frozen gate before
the first paid call would have caught it for free.

The kernel does not re-implement any experiment's science. It is a **certificate**, and it
deliberately spans the whole pipeline by accepting two kinds of evidence:

  * **gate cases** — a fixture run through the experiment's own frozen gate, with the exit code and
    verdict the registration declares (`fixture` + `expect_exit` + `expect_verdict`);
  * **receipts** — a file the *runner* writes on its zero-cost path (`probes/dry_verification.json`,
    a fixture battery log, a self-test). A receipt is evidence of a traversal the gate cannot see:
    model -> artifact -> checker -> trajectory.

A state with neither is **NOT PROVEN** and blocks the certificate. A state an experiment genuinely
does not have may be declared `"status": "na"` **with a written reason** — a waiver is disclosed and
counted, never silently a pass (the same discipline HYP-020 Law 3 applies to an empty union).

Exit codes:
  0  PROVEN      — every required state is proven; the promotion branch is reachable.
  1  MISMATCH    — a declared expectation is wrong, or the promotion branch is not reachable.
                   **Do not spend.**
  2  INCOMPLETE  — a required state is neither proven nor waived. **Do not spend.**
  3  BAD MANIFEST — the manifest is missing or malformed (a schema error, not a finding).

Usage:
  python3 scripts/kernel_conformance.py --exp EXP-014
  python3 scripts/kernel_conformance.py --exp EXP-014 --json experiments/EXP-014/probes/kernel_conformance.json
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import importlib.util
import io
import json
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent

# The lifecycle catalogue. An experiment's manifest must name every one of these ids exactly once,
# either with evidence or with a written waiver. Adding a state here raises the bar for every
# future experiment; that is the point of pinning it in code rather than in prose.
CATALOGUE: list[tuple[str, str, str]] = [
    ("PROMOTION_REACHABLE", "gate",
     "Does a synthetic ideal corpus actually reach the promotion branch under the registered "
     "geometry, with every blocking clause passing?"),
    ("NEGATIVE_CONTROL_NO_FALSE_PROMOTION", "gate",
     "Does a corpus at/below the bar refuse to promote (a gate that cannot say no is not a gate)?"),
    ("STAGE_STOP", "gate",
     "Does a study-lifetime gate stage stop the study before the downstream read it guards?"),
    ("KILL_AND_REFUTATION", "gate",
     "Do the registered kill and refutation routes terminate the study instead of promoting it?"),
    ("STOCHASTIC_PROPERTY", "gate",
     "Is a genuinely nondeterministic property represented as a distribution (reading set / modal "
     "+ disagreement) in BOTH directions - a member passes, an outside reading fails?"),
    ("NULL_DOSE_OR_NULL_TREATMENT", "gate",
     "When the treatment is never delivered, does the analysis score the fallback rather than "
     "invent an effect?"),
    ("UNEMITTED", "gate",
     "Is a worker that burns its ceiling and emits nothing a first-class, counted state with its "
     "own evidence rather than a silent zero?"),
    ("SCHEMA_ERROR_CENSUS", "gate",
     "Do malformed records raise and exit non-zero instead of reaching a verdict?"),
    ("UNPINNED_TEMPLATE", "gate",
     "Does the un-pinned template refuse to yield a verdict?"),
    ("TAMPERED_SEAL", "gate",
     "Does a one-bit change to a sealed artifact refuse, with no verdict printed?"),
    ("CHECKER_NECESSITY", "runner",
     "Does the task checker distinguish frozen-FAIL / correct-PASS / every tempting partial fix?"),
    ("RECORD_PATH_DRY", "runner",
     "Has the whole record path - trajectory -> results -> gate - been exercised end to end at $0 "
     "on fixtures before any paid call?"),
    ("COLD_ADMISSION_PROBE", "runner",
     "Is the cold baseline's admission verdict derived from a recorded cold run rather than "
     "asserted?"),
    ("REPLAY_INSTRUMENT", "runner",
     "Does the replay instrument reproduce a closed experiment's recorded exits, exactly?"),
    ("TRANSPORT_OR_TIMEOUT_CASUALTY", "runner",
     "Is a call that dies in transport or timeout priced and recorded at its crash site instead of "
     "vanishing from the store?"),
]


def load_manifest(exp_dir: Path) -> dict:
    p = exp_dir / "conformance.json"
    if not p.exists():
        raise SystemExit(f"BAD MANIFEST: {p} does not exist")
    try:
        m = json.loads(p.read_text())
    except json.JSONDecodeError as e:  # noqa: BLE001
        raise SystemExit(f"BAD MANIFEST: {p} is not valid JSON: {e}") from e
    for key in ("experiment", "gate", "promotion_branch", "states"):
        if key not in m:
            raise SystemExit(f"BAD MANIFEST: {p} has no {key!r}")
    seen = [s.get("id") for s in m["states"]]
    dupes = {i for i in seen if seen.count(i) > 1}
    if dupes:
        raise SystemExit(f"BAD MANIFEST: duplicate state id(s) {sorted(dupes)}")
    unknown = sorted(set(seen) - {c[0] for c in CATALOGUE})
    if unknown:
        raise SystemExit(f"BAD MANIFEST: state id(s) not in the METHOD-004 catalogue: {unknown}")
    return m


def load_gate(gate_path: Path):
    if str(LAB / "scripts") not in sys.path:
        sys.path.insert(0, str(LAB / "scripts"))
    spec = importlib.util.spec_from_file_location(gate_path.stem, gate_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run_gate_main(gate, path: Path) -> int:
    buf, old = io.StringIO(), sys.argv
    sys.argv = [str(path.parent / "benchmark_gate.py"), str(path)]
    try:
        with contextlib.redirect_stdout(buf):
            rc = gate.main()
    finally:
        sys.argv = old
    return rc


def check_case(gate, fixtures: Path, exp_dir: Path, case: dict) -> tuple[bool, str, str]:
    """Returns (ok, detail, severity) where severity is 'mismatch' or 'ok'."""
    fp = (exp_dir / case["path"]) if "path" in case else (fixtures / case["fixture"])
    label = case.get("path", case.get("fixture"))
    if not fp.exists():
        return False, f"{label} not found", "mismatch"
    verdict = None
    if "expect_verdict" in case:
        try:
            _g, verdict, _n = gate.evaluate(json.loads(fp.read_text()))
        except Exception as e:  # noqa: BLE001
            return False, f"gate raised {type(e).__name__}: {e}", "mismatch"
    rc = run_gate_main(gate, fp)
    want_rc = case["expect_exit"]
    bits = [f"exit {rc} (want {want_rc})"]
    ok = rc == want_rc
    if "expect_verdict" in case:
        bits.append(f"verdict {verdict} (want {case['expect_verdict']})")
        ok = ok and verdict == case["expect_verdict"]
    return ok, "; ".join(bits), "ok" if ok else "mismatch"


def check_receipt(path: Path, entry: dict) -> tuple[bool, str]:
    if not path.exists():
        return False, f"receipt {path.name} absent"
    raw = path.read_text(errors="replace")
    if not raw.strip():
        return False, f"receipt {path.name} is empty"
    missing = [s for s in entry.get("must_contain", []) if s not in raw]
    if missing:
        return False, f"receipt {path.name} lacks {missing!r}"
    bits = [f"receipt {path.name} ({len(raw)} chars)"]
    if "expect_status" in entry:
        try:
            st = json.loads(raw).get("status")
        except json.JSONDecodeError:
            st = None
        if st != entry["expect_status"]:
            return False, f"receipt {path.name} status={st!r} (want {entry['expect_status']!r})"
        bits.append(f"status {st}")
    return True, "; ".join(bits)


def main() -> int:
    ap = argparse.ArgumentParser(description="Scientific Kernel v1 conformance certificate")
    ap.add_argument("--exp", default="EXP-014", help="experiment directory name under experiments/")
    ap.add_argument("--exp-dir", default=None,
                    help="override the experiment directory (used by the kernel's own negative "
                         "controls, which live in /tmp and touch nothing in the lab)")
    ap.add_argument("--json", default=None, help="write the receipt to this path")
    a = ap.parse_args()

    exp_dir = Path(a.exp_dir) if a.exp_dir else (LAB / "experiments" / a.exp)
    if not exp_dir.is_dir():
        raise SystemExit(f"BAD MANIFEST: {exp_dir} is not a directory")
    manifest = load_manifest(exp_dir)
    fixtures = exp_dir / manifest.get("fixtures_dir", "fixtures")
    promotion = manifest["promotion_branch"]
    gate_file = manifest.get("gate_path") or manifest["gate"]
    gate_path = Path(gate_file)
    if not gate_path.is_absolute():
        gate_path = (LAB / gate_file) if manifest.get("gate_path") else (exp_dir / gate_file)

    print(f"SCIENTIFIC KERNEL v1 - conformance certificate  ({manifest['experiment']})")
    print(f"  method        : METHOD-004")
    print(f"  gate          : {manifest['gate']}")
    print(f"  promotion     : {promotion}")
    print(f"  required      : {len(CATALOGUE)} lifecycle states\n")

    try:
        gate = load_gate(gate_path)
        exit_map = dict(getattr(gate, "VERDICT_EXIT", {}) or {})
        print(f"  gate exit map : {exit_map}\n")
    except Exception as e:  # noqa: BLE001
        print(f"MISMATCH: the gate could not be imported: {type(e).__name__}: {e}")
        return 1

    by_id = {s["id"]: s for s in manifest["states"]}
    results, mismatches, unproven, waived, proven = [], 0, 0, 0, 0

    for sid, layer, question in CATALOGUE:
        entry = by_id.get(sid)
        if entry is None:
            unproven += 1
            results.append({"id": sid, "layer": layer, "status": "NOT_PROVEN",
                            "detail": "no manifest entry", "question": question})
            print(f"[NOT PROVEN] {sid} ({layer}) - no manifest entry")
            continue
        if entry.get("status") == "na":
            waived += 1
            why = entry.get("why") or "(no reason given)"
            results.append({"id": sid, "layer": layer, "status": "WAIVED", "detail": why,
                            "question": question})
            print(f"[WAIVED    ] {sid} ({layer}) - {why}")
            continue

        ok, details = True, []
        for case in entry.get("cases", []):
            c_ok, d, _sev = check_case(gate, fixtures, exp_dir, case)
            ok = ok and c_ok
            details.append(d)
        n_receipts = 0
        for r in entry.get("receipts", []):
            path = exp_dir / r["path"]
            r_ok, d = check_receipt(path, r)
            ok = ok and r_ok
            n_receipts += 1
            details.append(d + f" sha256:{hashlib.sha256(path.read_bytes()).hexdigest()[:12]}"
                            if path.exists() and path.read_bytes() else d)
        if not entry.get("cases") and not n_receipts:
            ok, details = False, ["manifest entry carries no cases and no receipts"]

        status = "PROVEN" if ok else "NOT_PROVEN"
        if ok:
            proven += 1
        else:
            unproven += 1
        if sid == "PROMOTION_REACHABLE" and entry.get("cases") and not ok:
            mismatches += 1
            status = "MISMATCH"
            details.append(f"HARD LAW (LAB_RULES 10): the {promotion} branch is not reachable")
        results.append({"id": sid, "layer": layer, "status": status,
                        "detail": "; ".join(str(d) for d in details), "question": question})
        print(f"[{'PROVEN    ' if ok else 'NOT PROVEN'}] {sid} ({layer}) - " +
              "; ".join(str(d) for d in details))

    # A promotion branch that no case reaches is a mismatch, not merely incomplete: the whole
    # experiment is unreadable by construction. Catch it even if no case ran.
    reach = next(r for r in results if r["id"] == "PROMOTION_REACHABLE")
    if reach["status"] == "PROVEN":
        reached = [c.get("expect_verdict") for c in by_id["PROMOTION_REACHABLE"].get("cases", [])]
        if promotion not in reached:
            mismatches += 1
            reach["status"] = "MISMATCH"
            reach["detail"] += (f"; no case declares the promotion branch {promotion!r} "
                                f"(declared: {reached})")
            print(f"[MISMATCH  ] PROMOTION_REACHABLE - no case declares verdict {promotion!r}")

    verdict = "PROVEN" if not mismatches and not unproven else \
              "MISMATCH" if mismatches else "INCOMPLETE"
    code = {"PROVEN": 0, "MISMATCH": 1, "INCOMPLETE": 2}[verdict]
    print(f"\ncoverage: {proven} proven / {unproven} not proven / {waived} waived "
          f"of {len(CATALOGUE)} required states")
    print(f"KERNEL: {verdict}")
    if verdict != "PROVEN":
        print("  DO NOT SPEND: a paid call before this certificate is PROVEN buys a run the lab "
              "cannot read.")
    if waived:
        print("  waived states (disclosed, NOT passes): " +
              ", ".join(r["id"] for r in results if r["status"] == "WAIVED"))

    if a.json:
        payload = {"experiment": manifest["experiment"], "method": "METHOD-004",
                   "gate": manifest["gate"], "promotion_branch": promotion,
                   "verdict": verdict, "exit": code, "proven": proven,
                   "not_proven": unproven, "waived": waived, "states": results}
        Path(a.json).parent.mkdir(parents=True, exist_ok=True)
        Path(a.json).write_text(json.dumps(payload, indent=2) + "\n")
        print(f"  receipt written: {a.json}")

    return code


if __name__ == "__main__":
    sys.exit(main())
