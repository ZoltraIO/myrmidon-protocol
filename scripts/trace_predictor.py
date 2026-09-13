#!/usr/bin/env python3
"""trace_predictor.py — pathology prediction from traces AND from portable proxies.

Echo review (2026-09-12, part 2, item 2) made the point that matters:

    "Use reasoning traces as scientific microscopy, not foundational runtime physics.
     Not every future model will expose comparable traces, and verbal reasoning is not
     guaranteed to be a faithful causal record. The trace can tell us what to look for;
     the harness should ideally survive without privileged access to private reasoning."

So every signal here is computed twice:

  PORTABLE  — survives a model that exposes no reasoning at all:
              output-cap saturation, no-emission, repeated repair calls, tool-loop
              repetition, no-progress rounds, tokens per absorbed file, wall-clock.
  PRIVILEGED — needs the private reasoning text: 12-gram repetition, hedge density.

The scientific claim under test is that the portable set predicts the same pathologies
the privileged set does. If it does, the lab's early-warning instrument works on any
model and on any provider that hides reasoning.

FREEZE (Echo item 3): the feature definitions and thresholds below are hashed into
`research/traces/PREDICTOR-FREEZE-001.json` BEFORE EXP-012's outcomes are read. If this
file's SPEC no longer matches the frozen hash the script reports PREDICTOR DRIFT and
refuses to score, because a predictor edited after seeing outcomes is not a predictor.
Tuning it is legitimate — it just requires a new freeze file, dated, with the reason.

CLI:
  python3 scripts/trace_predictor.py --verify-freeze     # $0, no corpus read
  python3 scripts/trace_predictor.py --corpus EXP-012    # score a corpus, portable vs privileged
  python3 scripts/trace_predictor.py --corpus all
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(LAB / "scripts"))
FREEZE = LAB / "research" / "traces" / "PREDICTOR-FREEZE-001.json"
OUT = LAB / "research" / "traces" / "predictor_scores.json"

# ---------------------------------------------------------------------------
# SPEC — every threshold the predictor uses, in one place, hashed as-is.
# Changing any value here changes the hash and trips PREDICTOR DRIFT.
# ---------------------------------------------------------------------------
SPEC = {
    "version": 1,
    "frozen_at": "2026-09-12",
    "frozen_before": "EXP-012 B2 verdict (B2 was mid-flight; no DRAW VERDICT had been read)",
    "fit_on": ["EXP-007", "EXP-008", "EXP-009", "EXP-010", "EXP-011"],
    "prospective_on": ["EXP-012"],
    "output_cap_tokens": 4000,
    "cap_saturation_ratio": 0.95,
    "max_repair_calls_ok": 1,
    "shingle_n": 12,
    "loop_repeat_threshold": 0.05,
    "hedge_phrases": [
        "wait, maybe", "but that's not the case", "but that is not the case",
        "given the ambiguity", "alternatively, maybe", "let me re-read",
        "i think the two bugs are", "actually, looking at the code",
        "but note that the", "however, note that",
    ],
    "portable_features": [
        "cap_saturated", "no_emission", "repeated_repair", "tool_loop_repeat",
        "no_progress_round", "tokens_per_absorbed_file_gt_4000",
    ],
    "privileged_features": ["loop_repeat", "hedge_dense"],
    "outcome_keys": ["checker_exit", "failure_mode", "conversion"],
}

DRIFT_EXIT = 2


def spec_hash() -> str:
    return hashlib.sha256(json.dumps(SPEC, sort_keys=True).encode()).hexdigest()


def verify_freeze(write_if_missing: bool = False) -> tuple[bool, str]:
    if not FREEZE.exists():
        if write_if_missing:
            FREEZE.parent.mkdir(parents=True, exist_ok=True)
            FREEZE.write_text(json.dumps({
                "spec_sha256": spec_hash(), "spec": SPEC,
                "note": "Frozen before EXP-012's verdict was read (Echo item 3). "
                        "Any change to SPEC in scripts/trace_predictor.py after this "
                        "point trips PREDICTOR DRIFT and requires a new, dated freeze.",
            }, indent=1, sort_keys=True) + "\n")
            return True, f"freeze written ({spec_hash()[:16]})"
        return False, "no freeze file (run with --freeze to create it)"
    frozen = json.loads(FREEZE.read_text())
    if frozen.get("spec_sha256") != spec_hash():
        return False, (f"PREDICTOR DRIFT: spec hash {spec_hash()[:16]} != frozen "
                       f"{str(frozen.get('spec_sha256'))[:16]} — do not score with a "
                       f"post-hoc-edited predictor")
    return True, f"frozen spec matches ({spec_hash()[:16]})"


# ---------------------------------------------------------------------------
# feature extraction — portable first, privileged second
# ---------------------------------------------------------------------------
def _import_trace_metrics():
    try:
        import trace_study as TS  # privileged-text metrics, one implementation
        return TS
    except Exception:  # portable features must not depend on it
        return None


def _worker_rows(traj: dict) -> list[dict]:
    """Every model call in a trajectory, whichever shape it has."""
    rows: list[dict] = []
    if traj.get("rounds"):
        for rnd in traj["rounds"]:
            for w in rnd.get("workers", []) or []:
                rows.append({**w, "round": rnd.get("round")})
    else:
        rows.append({"worker": traj.get("arm_label", "solo"), "region": "(whole task)",
                     "reasoning": traj.get("reasoning"), "content": traj.get("content"),
                     "usage": traj.get("usage"), "absorbed": 1, "repair_calls": 0,
                     "round": 1})
    return rows


def features(traj: dict, TS=None) -> dict:
    cap = SPEC["output_cap_tokens"]
    rows = _worker_rows(traj)
    out: dict = {"calls": len(rows), "portable": {}, "privileged": {}}

    bodies: list[str] = []
    tokens, absorbed_files = 0, 0
    cap_hits = no_emit = repeated_repair = loop_repeat = 0
    for w in rows:
        u = w.get("usage") or {}
        ct = int(u.get("completion_tokens") or 0)
        tokens += ct
        if ct >= cap * SPEC["cap_saturation_ratio"]:
            cap_hits += 1
        content = w.get("content") or ""
        emitted = bool(content.strip())
        parsed = w.get("parsed", emitted)
        if not (emitted and parsed):
            no_emit += 1
        else:
            absorbed_files += int(w.get("absorbed") or 1)
        if int(w.get("repair_calls") or 0) > SPEC["max_repair_calls_ok"]:
            repeated_repair += 1
        if content.strip():
            bodies.append(hashlib.sha256(content.encode()).hexdigest())
        r = w.get("reasoning") or ""
        if len(r) > 200:
            if TS is not None and TS.shingle_repetition(r, SPEC["shingle_n"]) >= SPEC["loop_repeat_threshold"]:
                loop_repeat += 1
            else:
                # portable fallback: identical 200-char prefix repeated inside one call
                if r.count(r[:200]) > 1:
                    loop_repeat += 1

    by_hash = {}
    for b in bodies:
        by_hash[b] = by_hash.get(b, 0) + 1
    tool_loop = sum(1 for _, n in by_hash.items() if n > 1)

    rounds = traj.get("rounds") or []
    no_progress = 0
    if rounds:
        for rnd in rounds:
            ws = rnd.get("workers") or []
            if ws and not any((w.get("content") or "").strip() for w in ws):
                no_progress += 1

    out["portable"] = {
        "cap_saturated": cap_hits > 0,
        "cap_saturated_calls": cap_hits,
        "no_emission": no_emit > 0,
        "no_emission_calls": no_emit,
        "repeated_repair": repeated_repair > 0,
        "tool_loop_repeat": tool_loop > 0,
        "no_progress_round": no_progress > 0,
        "no_progress_rounds": no_progress,
        "tokens_per_absorbed_file_gt_4000": (tokens / max(absorbed_files, 1)) > 4000,
        "tokens_total": tokens,
        "absorbed_files": absorbed_files,
        "wall_clock_s": traj.get("wall_clock_s"),
    }
    hd = 0.0
    if TS is not None:
        dens = [TS.hedge_density(w.get("reasoning") or "") for w in rows]
        hd = max(dens) if dens else 0.0
    out["privileged"] = {
        "loop_repeat": loop_repeat > 0,
        "loop_repeat_calls": loop_repeat,
        "max_hedge_density": round(hd, 2),
        "hedge_dense": hd > 5.0,
    }
    return out


def outcome(traj: dict) -> dict:
    ex = traj.get("checker_exit")
    if isinstance(traj.get("checker"), dict):
        ex = traj["checker"].get("exit_code", ex)
    return {"checker_exit": ex,
            "failure_mode": traj.get("failure_mode"),
            "conversion": traj.get("conversion")}


def corpus_paths(which: str) -> list[Path]:
    if which == "all":
        return sorted(LAB.glob("experiments/*/trajectories/*.json"))
    return sorted((LAB / "experiments" / which / "trajectories").glob("*.json"))


def score(which: str) -> int:
    ok, note = verify_freeze()
    print(f"freeze: {note}")
    if not ok:
        print("refusing to score a drifting predictor (Echo item 3). "
              "Re-freeze deliberately with --freeze --reason ...")
        return DRIFT_EXIT
    TS = _import_trace_metrics()
    rows = []
    for p in corpus_paths(which):
        try:
            traj = json.loads(p.read_text())
        except Exception:
            continue
        f = features(traj, TS)
        rows.append({"file": p.name, "experiment": p.parts[-3],
                     "arm": traj.get("arm"), "outcome": outcome(traj), **f})
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"spec_sha256": spec_hash(), "corpus": which,
                               "rows": rows}, indent=1))

    def rate(feat, group, pred=lambda v: v):
        pos = [r for r in rows if pred(r[group][feat])]
        if not pos:
            return None
        fails = sum(1 for r in pos if (r["outcome"]["checker_exit"] not in (0, None)))
        return len(pos), fails

    print(f"\nTRACE PREDICTOR — corpus {which}, {len(rows)} trajectories "
          f"(spec {spec_hash()[:12]})\n")
    print(f"{'channel':11} {'feature':34} {'n':>4} {'failed':>7} {'fail_rate':>9}")
    for group in ("portable", "privileged"):
        for feat in SPEC[f"{group}_features"]:
            r = rate(feat, group)
            if r:
                n, f_ = r
                print(f"{group:11} {feat:34} {n:>4} {f_:>7} {f_/n:>9.2f}")
    # the scientific question: do portable and privileged agree on the same runs?
    agree = disagree = 0
    for r in rows:
        pv = any(r["portable"][f] for f in SPEC["portable_features"])
        qv = any(r["privileged"][f] for f in SPEC["privileged_features"])
        if pv and qv:
            agree += 1
        elif pv != qv:
            disagree += 1
    print(f"\nportable vs privileged on the same calls: both flag {agree}, "
          f"disagree {disagree} (of {len(rows)})")
    print("A disagreement is the interesting case: the portable channel woke up while "
          "the private-reasoning channel stayed quiet, or vice versa.")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--verify-freeze", action="store_true")
    ap.add_argument("--freeze", action="store_true")
    ap.add_argument("--corpus", default="EXP-012")
    a = ap.parse_args()
    if a.freeze:
        ok, note = verify_freeze(write_if_missing=True)
        print(note)
        return 0 if ok else 1
    if a.verify_freeze:
        ok, note = verify_freeze()
        print(note)
        return 0 if ok else DRIFT_EXIT
    return score(a.corpus)


if __name__ == "__main__":
    raise SystemExit(main())
