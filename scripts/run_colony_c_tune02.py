"""EXP-007 Phase 5 — tuning pass 2 (diagnostic; pre-committed NON-PROMOTING).

One knob: per-worker output cap, max_tokens 4000 -> 1200, on the two
compositional tasks only (T-03 ACCOUNT.md, T-04 VERDICT.md).

Why this knob (cost anatomy, measured from the frozen pass-1 trajectories):
  C's spend is one LLM call per region with LARGE completions
  (ct 2737-3839 on compositional vs 385-832 on T-01/T-02); the two
  compositional tasks carry 81% of arm C's spend ($0.009662 of $0.011917).
  Worker COUNT does not drive cost: a region always receives exactly one call
  (threshold claim, else scout fallback in claim_round), so trimming the
  species roster changes concurrency, not calls. Inside the frozen task shape
  the only remaining cost lever is per-call output size.

What it measures:
  cost, checker success, and reasoning volume under a hard output cap.
  Pre-committed reading: this is a cost/diversity curve point, NOT a promotion
  attempt. The gate verdicts PARK on pass exhaustion (passes_used >= 2)
  regardless of these numbers, and the gate is not edited.

Hygiene:
  frozen trees untouched (runs in /tmp copies, cwd outside the repo);
  pass-1 baseline trajectories are backed up and restored, so the variant
  trajectories land under distinct filenames;
  results.json is NOT re-scored by this script (separate deliberate step).

Usage: python3 scripts/run_colony_c_tune02.py
"""

import json
import shutil
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
LAB = SCRIPTS.parent
sys.path.insert(0, str(SCRIPTS))

import run_colony_c as rc  # noqa: E402

OUT_CAP = 1200
TASKS = ("T-03", "T-04")
TRAJ = LAB / "experiments" / "EXP-007" / "trajectories"
BACKUP = Path("/tmp/exp007-pass1-backup")
_orig_call_model = rc.call_model


def capped_call_model(key, system, user, max_tokens=4000):
    """The single knob: hard output cap. Reasoning is still persisted verbatim
    (possibly truncated by the cap) — trace volume is part of what we measure."""
    return _orig_call_model(key, system, user, max_tokens=OUT_CAP)


def main():
    BACKUP.mkdir(parents=True, exist_ok=True)
    saved = {}
    for t in TASKS:
        src = TRAJ / f"C-{t}-mimo-v2.5.json"
        dst = BACKUP / src.name
        shutil.copy2(src, dst)
        saved[t] = (src, dst)
        print(f"backed up pass-1 baseline: {src.name} -> {dst}")

    rc.call_model = capped_call_model
    print(f"\nKNOB: worker output cap max_tokens=4000 -> {OUT_CAP} (compositional only)")
    print(f"lane: {rc.MODEL} via {rc.OPENROUTER_URL}\n")

    summary = {}
    try:
        for t in TASKS:
            print(f"--- running {t} (2 of 2 tune-02 runs) ---")
            rc.main(t)
            produced = TRAJ / f"C-{t}-mimo-v2.5.json"
            traj = json.loads(produced.read_text())
            cts = [w.get("usage", {}).get("completion_tokens") or 0
                   for r in traj["rounds"] for w in r["workers"]]
            rchars = [len(w.get("reasoning") or "")
                      for r in traj["rounds"] for w in r["workers"]]
            summary[t] = {
                "rounds": len(traj["rounds"]),
                "tool_calls": traj["tool_calls"],
                "cost_usd": round(traj["usage_total"]["cost"], 6),
                "total_tokens": traj["usage_total"]["total_tokens"],
                "checker_exit": traj["checker_exit"],
                "completion_tokens_per_call": cts,
                "reasoning_chars_per_call": rchars,
                "reasoning_coverage": traj["reasoning_coverage"],
            }
            variant = TRAJ / f"C-{t}-tune02-cap{OUT_CAP}.json"
            produced.replace(variant)
            print(f"variant trajectory kept: {variant.name}\n")
    finally:
        for t, (src, dst) in saved.items():
            shutil.copy2(dst, src)
            print(f"restored pass-1 baseline: {src.name}")

    out = Path("/tmp/exp007-tune02-summary.json")
    out.write_text(json.dumps(summary, indent=2))
    print("\n==== TUNE-02 SUMMARY ====")
    print(json.dumps(summary, indent=2))
    print(f"\nwrote {out}")


if __name__ == "__main__":
    main()
