"""H-01/H-02 Colony C (stigmergic threshold workers) runner for EXP-007 Phase 5.

Debug-task colony path (same harness as run_colony_c.py main(), frozen
worker-spec v12 params), but sourced from the SEALED holdout dir instead of
experiments/EXP-007/tasks/. Read-only on the sealed tree: whole task dir is
copied to /tmp; checker runs with cwd in the /tmp copy.

Colony blindness holds by construction: debug workers see ONLY the static
RULES_REDACTED + their own region file — never TASK.md, never the trap
paragraph, never check/. (H-01's trap is a bare line, not a dash bullet;
irrelevant here since TASK.md is never shown.)

Usage: python3 run_holdout_c.py H-01
Writes: experiments/EXP-007/trajectories/C-H-01-mimo-v2.5.json
"""
import json
import shutil
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(LAB / "scripts"))
import run_colony_c as C

HOLDOUT = Path("/Users/calebkotz/.hermes/myrmidon-holdout/EXP-007")


def main_holdout(task_id):
    key = C.load_env_key()
    task_src = HOLDOUT / task_id
    regions = json.loads((task_src / "REGIONS.json").read_text())["regions"]

    files = {}
    for r in regions:
        fname = r["claim_hint"].split()[0]
        files[r["label"]] = (fname, (task_src / fname).read_text())

    hill = {"regions": [{"label": r["label"], "skill_tag": r["skill_tag"],
                         "pressure": r["pressure_seed"], "status": "open",
                         "claimed_by": None} for r in regions],
            "trails": []}
    worker_ids = list(C.SPECIES)[:len(regions)]
    explore_budget = [len(regions)]
    usages, rounds, queen_ledger = [], [], []
    fixed = {}
    verdict, exit_code = "", 1
    tmp = Path(tempfile.mkdtemp(prefix=f"exp007-C-{task_id}-"))
    workdir = tmp / task_id
    shutil.copytree(task_src, workdir)
    checker = workdir / "check" / "check.py"
    assert checker.exists(), f"checker missing after copytree: {checker}"

    for rnd in range(1, C.MAX_ROUNDS + 1):
        rows = C.perceive(hill)
        claims = C.claim_round(hill, rows, worker_ids, explore_budget)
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
            if rnd > 1:
                fb = (f"\n\nHill state: a previous round FAILED the withheld checker "
                      f"({verdict}). A fresh inhibit trail (strength {C.INHIBIT_STRENGTH}) "
                      f"marks the failed approach on your region. Pressure unchanged — "
                      f"the region stays open (recovery path). Try a DIFFERENT method "
                      f"than the last attempt; do not repeat approach-A patterns "
                      f"(e.g. wrapping retries in extra locks, bumping counts).")
            w_system = (f"You are {w}, a threshold-responder worker in a stigmergic "
                        f"colony. Your specialty: {C.SPECIALTY[w]}. You perceive only "
                        f"your claimed region; you never see the mission plan, never "
                        f"assign work to others, never message other workers. Fix ONLY "
                        f"your file. Reply with exactly one '### FILE: <path>' section "
                        f"followed by a ```python fenced block with the COMPLETE fixed file.")
            w_user = (f"Claim: {region} via {cl['how']} (skill_tag {tag}).\n"
                      f"Task rules:\n{C.RULES_REDACTED}{fb}\n\n"
                      f"Your file: {fname}\nCurrent content:\n```python\n{src}\n```\n"
                      f"Fix the bug in {region}. Return the complete fixed file.")
            content, reasoning, usage = C.call_model(key, w_system, w_user)
            usages.append(usage)
            parsed = C.extract_file(content, fname)
            round_workers.append({"worker": w, "region": region,
                                  "claim_how": cl["how"], "file": fname,
                                  "content": content, "reasoning": reasoning,
                                  "usage": usage, "parsed": parsed is not None})
            if parsed:
                fixed[fname] = parsed
                files[region] = (fname, parsed)
        for fname, body in fixed.items():
            (workdir / fname).write_text(body)
        proc = subprocess.run([sys.executable, "check/check.py"], cwd=workdir,
                              capture_output=True, text=True, timeout=180)
        verdict = (proc.stdout + proc.stderr).strip()
        exit_code = proc.returncode
        passed = exit_code == 0
        if passed:
            for wres in round_workers:
                hill["trails"].append({"region": wres["region"], "kind": "attract",
                                      "strength": C.ATTRACT_STRENGTH,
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
                fname = wres["file"].lower()
                implicated = (tag in failed_toks or fname.split("/")[-1].split(".")[0]
                              in failed_toks or len(round_workers) == len(regions))
                if implicated:
                    hill["trails"].append({"region": wres["region"], "kind": "inhibit",
                                          "strength": C.INHIBIT_STRENGTH,
                                          "evidence": wres["worker"], "round": rnd})
            queen_ledger.append({"round": rnd, "action": "Q-HOLD-PRESSURE",
                                 "reason": f"checker FAIL ({verdict}); pressures "
                                           "unchanged, regions stay open"})
            for r in hill["regions"]:
                r["claimed_by"] = None
        rounds.append({"round": rnd, "claims": claims, "workers": round_workers,
                       "checker_verdict": verdict, "checker_exit": exit_code,
                       "hill_trails": list(hill["trails"]),
                       "queen": queen_ledger[-1], "at": C.now_iso()})
        if passed:
            break

    tool_calls = sum(len(r["workers"]) for r in rounds)
    total_cost = sum((u.get("cost", 0) or 0) for u in usages)
    total_tokens = sum((u.get("total_tokens", 0) or 0) for u in usages)
    n_reason = sum(1 for r in rounds for w in r["workers"] if w["reasoning"])
    n_w = sum(len(r["workers"]) for r in rounds)
    traj = {"arm": "C", "task": task_id, "model": C.MODEL, "lane": "openrouter",
            "date": str(date.today()), "runner": "Hermes Echo (live, run_holdout_c.py)",
            "budget": {"max_tool_calls": 40, "max_cost_usd": 8.0},
            "species": {w: {"skills": C.SPECIES[w], "specialty": C.SPECIALTY[w]}
                        for w in worker_ids},
            "harness": {"recruitment_threshold": C.RECRUITMENT_THRESHOLD,
                        "explore_prior": C.EXPLORE_PRIOR,
                        "inhibit_strength": C.INHIBIT_STRENGTH,
                        "attract_strength": C.ATTRACT_STRENGTH},
            "rounds": rounds, "tool_calls": tool_calls,
            "reasoning_coverage": (n_reason / n_w if n_w else 0),
            "usage_total": {"total_tokens": total_tokens, "cost": total_cost},
            "checker_verdict": verdict, "checker_exit": exit_code,
            "queen_ledger": queen_ledger}
    out = LAB / "experiments" / "EXP-007" / "trajectories" / f"C-{task_id}-mimo-v2.5.json"
    out.write_text(json.dumps(traj, indent=1))
    rc = " | ".join(f"{w['worker']}={len(w['reasoning'])}"
                    for r in rounds for w in r["workers"])
    print(f"task={task_id} rounds={len(rounds)} tool_calls={tool_calls} "
          f"cost={total_cost:.6f} tokens={total_tokens} exit={exit_code}")
    print(f"verdict: {verdict}")
    print(f"trajectory: {out} tmpdir: {tmp}")
    print(f"reasoning_chars: {rc}")


if __name__ == "__main__":
    main_holdout(sys.argv[1])
