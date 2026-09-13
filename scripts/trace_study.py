#!/usr/bin/env python3
"""trace_study.py — reasoning-trace instrument for the Myrmidon lab.

Standing assignment (Kail, 2026-09-12): study the reasoning traces of the
Myrmidon Echoes. This tool turns the frozen trajectory corpus into measurable
per-call trace anatomy so a claim about *how* a worker failed can be checked
instead of asserted.

It reads only `experiments/*/trajectories/*.json` and writes:
  - research/traces/trace_anatomy.json   (machine-readable, per call)
  - stdout                               (compact aggregate, for the journal)

No model calls, no lane key, no network. Read-only over the corpus.

Per-call metrics (all computed from the stored trace, never authored):
  reasoning_chars      size of the stored reasoning text
  reasoning_tokens     provider-reported reasoning_tokens (0 if the trace has none)
  completion_tokens    provider-reported completion_tokens
  cost_usd             provider-reported cost for the call
  shingle_rep          share of repeated 12-grams in the reasoning (loop score, 0..1)
  repeat_lines         reasoning lines appearing >= 3 times
  hedge_density        self-doubt phrases per 1k reasoning words
  absent_imports       emitted imports not present in the task snapshot / stdlib
  emitted              whether a parseable file body came back
  repair_calls         repair round-trips the call needed
  absorbed             how many emitted files this call represented

Usage:
  python3 scripts/trace_study.py                 # aggregate + write JSON
  python3 scripts/trace_study.py --csv           # one line per call
"""
from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent
TRAJ_GLOB = "experiments/*/trajectories/*.json"
OUT = LAB / "research" / "traces" / "trace_anatomy.json"

# Self-doubt / re-litigation phrases. These are the observable signature of a
# worker re-deriving the same decision instead of moving to emission.
HEDGES = [
    "wait, maybe", "but that's not the case", "but that is not the case",
    "given the ambiguity", "alternatively, maybe", "let me re-read",
    "i think the two bugs are", "actually, looking at the code",
    "but note that the", "however, note that",
]

STDLIB_OK = {
    "os", "sys", "re", "time", "json", "logging", "threading", "typing",
    "dataclasses", "collections", "itertools", "functools", "contextlib",
    "datetime", "math", "random", "uuid", "pathlib", "subprocess", "copy",
    "enum", "abc", "traceback", "hashlib", "sqlite3", "queue", "socket",
    "unittest", "pytest", "csv", "io", "struct", "base64", "textwrap",
}

IMPORT_RE = re.compile(r"^\s*(?:from\s+([A-Za-z_][\w.]*)\s+import|import\s+([A-Za-z_][\w.]*))", re.M)


def words(text: str) -> list[str]:
    return re.findall(r"[A-Za-z0-9_']+", text.lower())


def shingle_repetition(text: str, n: int = 12) -> float:
    """Share of repeated n-grams. 0.0 = every shingle unique (no loop),
    1.0 = pure repetition. A text shorter than n shingles scores 0.0."""
    w = words(text)
    if len(w) < n * 4:
        return 0.0
    sh = [tuple(w[i:i + n]) for i in range(len(w) - n + 1)]
    return 1.0 - (len(set(sh)) / len(sh))


def repeat_lines(text: str, min_len: int = 40, threshold: int = 3) -> int:
    c = Counter(l.strip() for l in text.splitlines() if len(l.strip()) >= min_len)
    return sum(1 for _, k in c.items() if k >= threshold)


def hedge_density(text: str) -> float:
    low = text.lower()
    n = max(len(words(text)), 1)
    hits = sum(low.count(p) for p in HEDGES)
    return hits / (n / 1000.0)


def absent_imports(content: str, snapshot_modules: set[str]) -> list[str]:
    out = []
    for m in IMPORT_RE.finditer(content):
        mod = (m.group(1) or m.group(2)).split(".")[0]
        if mod and mod not in STDLIB_OK and mod not in snapshot_modules:
            out.append(mod)
    return sorted(set(out))


def snapshot_modules(task_dir: Path) -> set[str]:
    """Module names defined by the frozen task snapshot: stems of its .py files
    plus any packages under it. Layouts differ per experiment
    (`tasks/<T>/attempt-1`, `tasks/<T>/attempt-1/snapshot`, `tasks/<T>`), so try
    each and union the result. Missing dir -> empty set (no hallucination claim
    is made for that task)."""
    mods: set[str] = set()
    # A task snapshot lives at the task root, or under `attempt-N/` (sometimes
    # `attempt-N/snapshot/`). Scanning only `attempt-1` missed the package dir of
    # a task that exists *only* as `attempt-2`: EXP-012's `app/` was absent from
    # the module set, so every `from app.… import` was reported as a hallucinated
    # module (68 calls, found 2026-09-13). Fixed by scanning every attempt-* tree.
    roots: list[Path] = [task_dir]
    if task_dir.is_dir():
        for att in sorted(task_dir.glob("attempt-*")):
            if not att.is_dir():
                continue
            roots.append(att)
            snap = att / "snapshot"
            if snap.is_dir():
                roots.append(snap)
            roots += [d for d in sorted(att.glob("*")) if d.is_dir()]
    for root in roots:
        if not root.is_dir():
            continue
        for p in root.rglob("*.py"):
            mods.add(p.stem)
            rel = p.relative_to(root)
            if len(rel.parts) > 1:
                mods.add(rel.parts[0])
    return mods


def resolve_modules(exp_dir: Path, task: str) -> tuple[set[str], str]:
    """Resolve the frozen modules for a trajectory's task. The `task` field is
    not always the directory name (EXP-010 stores `J-01-attempt-1`), so try the
    literal name, the base name before `-attempt`, then fall back to every .py
    under the experiment's `tasks/` tree. Returns (modules, basis) so the report
    can say which basis a hallucination claim rests on."""
    cands = [task]
    if "-attempt" in task:
        cands.append(task.split("-attempt")[0])
    for c in cands:
        d = exp_dir / "tasks" / c
        if d.is_dir():
            m = snapshot_modules(d)
            if m:
                return m, f"tasks/{c}"
    whole = snapshot_modules(exp_dir / "tasks")
    return whole, "tasks/**" if whole else "none"


def classify_calls(traj: dict, exp: str, path: Path) -> list[dict]:
    """Flatten one trajectory into per-model-call records. Sovereign arms store
    one top-level reasoning string; colony arms store one per worker per round."""
    calls: list[dict] = []
    arm = traj.get("arm", "?")
    task = traj.get("task", "?")
    model = traj.get("model", "?")
    snap, basis = resolve_modules(path.parent.parent, str(task))

    def exit_of(t):
        ch = t.get("checker")
        if isinstance(ch, dict):
            return ch.get("exit_code", t.get("checker_exit"))
        return t.get("checker_exit")

    def mk(worker, region, reasoning, content, usage, absorbed, repairs, rounds_key):
        u = usage or {}
        det = (u.get("completion_tokens_details") or {})
        os_ = (u.get("cost_details") or {})
        return {
            "exp": exp, "arm": arm, "task": task, "model": model,
            "worker": worker, "region": region, "rounds_key": rounds_key,
            "reasoning_chars": len(reasoning or ""),
            "reasoning_tokens": int(det.get("reasoning_tokens") or 0),
            "completion_tokens": int(u.get("completion_tokens") or 0),
            "prompt_tokens": int(u.get("prompt_tokens") or 0),
            "cost_usd": float(u.get("cost") or os_.get("upstream_inference_cost") or 0.0),
            "shingle_rep": round(shingle_repetition(reasoning or ""), 4),
            "repeat_lines": repeat_lines(reasoning or ""),
            "hedge_density": round(hedge_density(reasoning or ""), 2),
            "absent_imports": absent_imports(content or "", snap),
            "snapshot_basis": basis,
            "emitted": bool(content and content.strip()),
            "absorbed": absorbed, "repair_calls": repairs,
            "checker_exit": exit_of(traj),
        }

    # sovereign shape
    if isinstance(traj.get("reasoning"), str) or traj.get("content") is not None:
        calls.append(mk(traj.get("arm_label", "solo"), "(whole task)",
                        traj.get("reasoning"), traj.get("content"),
                        traj.get("usage"), 1, 0, "single"))
    # colony shape
    for rnd in traj.get("rounds", []) or []:
        for w in rnd.get("workers", []) or []:
            calls.append(mk(w.get("worker", "?"), w.get("region", "?"),
                            w.get("reasoning"), w.get("content"), w.get("usage"),
                            w.get("absorbed", 1), w.get("repair_calls", 0),
                            f"round{rnd.get('round')}"))
    return calls


def collect() -> list[dict]:
    calls: list[dict] = []
    for p in sorted(LAB.glob(TRAJ_GLOB)):
        exp = p.parts[-3]
        try:
            traj = json.loads(p.read_text())
        except Exception as e:  # a corrupt trace is a finding, not a crash
            print(f"WARN unreadable {p}: {e}", file=sys.stderr)
            continue
        got = classify_calls(traj, exp, p)
        for c in got:
            c["file"] = p.name
        calls.extend(got)
    return calls


def med(xs):
    xs = [x for x in xs if x is not None]
    return round(statistics.median(xs), 4) if xs else None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", action="store_true")
    args = ap.parse_args()

    calls = collect()
    if args.csv:
        cols = ["exp", "arm", "task", "worker", "region", "reasoning_chars",
                "reasoning_tokens", "completion_tokens", "cost_usd", "shingle_rep",
                "repeat_lines", "hedge_density", "absent_imports", "emitted",
                "repair_calls", "checker_exit", "file"]
        print(",".join(cols))
        for c in calls:
            print(",".join(str(c.get(k, "")) for k in cols))
        return 0

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"calls": calls}, indent=2))

    print(f"TRACE ANATOMY — {len(calls)} model calls from "
          f"{len({c['file'] for c in calls})} trajectories\n")
    print(f"{'exp':9} {'arm':4} {'worker':10} {'rtok':>6} {'shingle':>7} "
          f"{'rptln':>5} {'hedge':>6} {'cost':>9} {'rc':>3}")
    for c in sorted(calls, key=lambda x: -x["shingle_rep"]):
        print(f"{c['exp']:9} {c['arm']:4} {c['worker'][:10]:10} "
              f"{c['reasoning_tokens']:>6} {c['shingle_rep']:>7.3f} "
              f"{c['repeat_lines']:>5} {c['hedge_density']:>6} "
              f"{c['cost_usd']:>9.6f} {c['repair_calls']:>3}")

    print("\n--- by arm ---")
    byarm = defaultdict(list)
    for c in calls:
        byarm[c["arm"]].append(c)
    for arm, cs in sorted(byarm.items()):
        loops = [c["shingle_rep"] for c in cs if c["shingle_rep"] > 0.02]
        print(f"{arm:4} n={len(cs):2}  cost=${sum(c['cost_usd'] for c in cs):.6f}  "
              f"med_shingle={med([c['shingle_rep'] for c in cs])}  "
              f"looping_calls={len(loops)}/{len(cs)}  "
              f"emitted={sum(1 for c in cs if c['emitted'])}/{len(cs)}")

    hi = [c for c in calls if c["shingle_rep"] >= 0.05]
    print(f"\n--- degenerate-reasoning calls (shingle_rep >= 0.05): {len(hi)} ---")
    for c in sorted(hi, key=lambda x: -x["shingle_rep"])[:10]:
        print(f"  {c['exp']} {c['arm']} {c['worker']} rep={c['shingle_rep']:.3f} "
              f"rtok={c['reasoning_tokens']} rptln={c['repeat_lines']} "
              f"absent={c['absent_imports']} rc={c['repair_calls']} "
              f"exit={c['checker_exit']} emitted={c['emitted']}")

    # reasoning-token vs outcome: does more thinking buy success?
    print("\n--- reasoning tokens vs checker outcome (colony calls) ---")
    for ok in (0, 1):
        cs = [c for c in calls if c["checker_exit"] == ok and c["arm"].startswith("C")]
        if cs:
            print(f"  checker_exit={ok}: n={len(cs)} "
                  f"med_reasoning_tokens={med([c['reasoning_tokens'] for c in cs])} "
                  f"med_shingle={med([c['shingle_rep'] for c in cs])} "
                  f"med_cost={med([c['cost_usd'] for c in cs])}")

    halluc = [c for c in calls if c["absent_imports"]]
    print(f"\n--- calls emitting a module absent from the snapshot: {len(halluc)} ---")
    for c in halluc:
        print(f"  {c['exp']} {c['arm']} {c['worker']} -> {c['absent_imports']} "
              f"(exp={c['file']})")

    # Where does thinking actually go? If one worker/region absorbs nearly all
    # reasoning tokens, the colony's cost is not "distributed" at all.
    col = [c for c in calls if c["arm"].startswith("C")]
    tot = sum(c["reasoning_tokens"] for c in col) or 1
    print(f"\n--- reasoning concentration, colony calls (total {tot} rtok) ---")
    for key, label in (("worker", "worker"), ("region", "region")):
        agg = defaultdict(int)
        n = Counter()
        for c in col:
            agg[c[key]] += c["reasoning_tokens"]
            n[c[key]] += 1
        for k, v in sorted(agg.items(), key=lambda kv: -kv[1])[:6]:
            print(f"  {label} {k:12} rtok={v:>6} ({100*v/tot:4.1f}%) over {n[k]} calls")

    cap = [c for c in calls if c["completion_tokens"] >= 3900]
    print(f"\n--- calls hitting the output cap (completion_tokens >= 3900): {len(cap)} ---")
    for c in cap:
        print(f"  {c['exp']} {c['arm']} {c['worker']} ctok={c['completion_tokens']} "
              f"rtok={c['reasoning_tokens']} shingle={c['shingle_rep']:.3f} "
              f"emitted={c['emitted']} exit={c['checker_exit']} cap={c['file']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
