"""H-02 Colony C (stigmergic threshold workers) runner for EXP-007 Phase 5.

Compositional colony path for the sealed H-02 holdout (T-03 family isomorphic:
3 regions, shared EVIDENCE.json, deterministic hill-side assembly into
ACCOUNT.md). Mirrors run_colony_c.main_compositional but generalized to H-02's
region labels / report files / vote vocabulary.

Colony blindness: each worker sees ONLY the redacted rules + its own region
report + shared hill evidence — never TASK.md's trap line, never other
regions' reports, never check/. Read-only on the sealed tree: whole task dir
is copied to /tmp; checker runs with cwd in the /tmp copy.

Usage: python3 run_holdout_c_h02.py
Writes: experiments/EXP-007/trajectories/C-H-02-mimo-v2.5.json
"""
import json
import re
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
TASK_ID = "H-02"
TARGET = "ACCOUNT.md"

H02_LINE_RE = re.compile(
    r"^(CLAIM|REFUTES\s+carrier|REFUTES\s+push)\s*:\s*(.+)$",
    re.M | re.I)


def redact_h02(task_md):
    """Drop the trap line ('Injected failure: ...', bare not bullet) + continuations."""
    out, skip = [], False
    for ln in task_md.splitlines():
        if "Injected failure:" in ln:
            skip = True
            continue
        if skip:
            if re.match(r"\s+\S", ln):
                continue
            skip = False
        out.append(ln)
    return "\n".join(out)


def region_report(task_src, claim_hint):
    rel = claim_hint.split()[0]
    return f"===== {rel} (your region's report; you see no other report) =====\n" \
        + (task_src / rel).read_text()


def h02_prompts(label, claim_how, rules_red, material, evidence_txt, fb):
    job = ("Draft your region's lines for the shared ACCOUNT.md file. "
           "If your report's claim is supported by >=2 INDEPENDENT evidence "
           "sources (distinct origins), write 1-2 CLAIM: lines, each citing "
           "its [S-0X] IDs. If your report's claim collapses (single-source "
           "or contradicted by its own cited evidence), write the REFUTES "
           "line for your hypothesis instead (P-carrier writes REFUTES "
           "carrier: citing S-03 plus >=1 more source; P-gateway writes "
           "REFUTES push: citing S-04 plus >=1 more source), citing its own "
           "central evidence plus >=1 more source. You may write both CLAIMs "
           "and your REFUTES line if the evidence supports both. Always "
           "include a 'CAUSE-VOTE: <gateway|template|carrier>' line naming "
           "the true root cause of the outage.")
    system = (f"You are a threshold-responder worker in a stigmergic colony. "
              f"You perceive only your claimed region; you never see the mission "
              f"plan, never assign work to others, never message other workers. "
              f"Reply with exactly one '### SECTION: {label}' section containing "
              f"your vote line plus your drafted file lines (plain markdown, "
              f"exact citation format per the task rules).")
    system = system.replace("You are a threshold-responder worker",
                            f"You are a threshold-responder worker ({label})")
    user = (f"Claim: {label} via {claim_how}.\nTask rules:\n{rules_red}{fb}\n\n"
            f"{material}\n\n===== shared hill evidence (same for all workers) =====\n"
            f"{evidence_txt}\n\n{job}")
    return system, user


def h02_assemble(ordered):
    """Deterministic assembly: majority CAUSE vote + regex lines in region order."""
    votes = []
    for _label, sec, _w in ordered:
        m = re.search(r"^CAUSE-VOTE:\s*(gateway|template|carrier)", sec, re.M | re.I)
        if m:
            votes.append(m.group(1).lower())
    winner = C.majority_first_order(votes)
    claims, refutes = [], {}
    for _label, sec, _w in ordered:
        for k, v in H02_LINE_RE.findall(sec):
            k2 = re.sub(r"\s+", " ", k.strip().upper())
            if k2 == "CLAIM":
                claims.append(f"CLAIM: {v.strip()}")
            elif k2.startswith("REFUTES") and k2 not in refutes:
                refutes[k2] = f"{k2}: {v.strip()}"
    parts = []
    if winner:
        parts.append(f"CAUSE: {winner} caused the outage "
                     f"(colony quorum vote {votes.count(winner)}/{len(ordered)})")
    parts += claims
    for h in ("REFUTES CARRIER", "REFUTES PUSH"):
        if h in refutes:
            parts.append(refutes[h])
    return "\n".join(parts) + "\n", {"votes": votes, "winner": winner,
                                     "n_claims": len(claims),
                                     "refutes": sorted(refutes)}


def main():
    key = C.load_env_key()
    task_src = HOLDOUT / TASK_ID
    task_md = (task_src / "TASK.md").read_text()
    rules_red = redact_h02(task_md)
    assert "Injected failure" not in rules_red, "trap leaked into redacted rules"
    regions = json.loads((task_src / "REGIONS.json").read_text())["regions"]
    evidence_txt = (task_src / "evidence" / "EVIDENCE.json").read_text()
    materials = {r["label"]: region_report(task_src, r["claim_hint"]) for r in regions}

    hill = {"regions": [{"label": r["label"], "skill_tag": r["skill_tag"],
                         "pressure": r["pressure_seed"], "status": "open",
                         "claimed_by": None} for r in regions],
            "trails": []}
    worker_ids = list(C.SPECIES)[:len(regions)]
    explore_budget = [len(regions)]
    usages, rounds, queen_ledger = [], [], []
    verdict, exit_code, final = "", 1, ""
    tmp = Path(tempfile.mkdtemp(prefix=f"exp007-C-{TASK_ID}-"))
    workdir = tmp / TASK_ID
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
        ordered, round_workers = [], []
        for w, cl in claims.items():
            region = cl["region"]
            fb = ""
            if rnd > 1:
                fb = (f"\n\nHill state: a previous round FAILED the withheld checker "
                      f"({verdict}). Pressure unchanged — the region stays open "
                      f"(recovery path). Redraft your section fixing the cited "
                      f"problems; keep the same vote+lines format.")
            system, user = h02_prompts(region, cl["how"], rules_red,
                                       materials[region], evidence_txt, fb)
            content, reasoning, usage = C.call_model(key, system, user)
            if not content.strip():
                content, reasoning, usage = C.call_model(key, system, user)
            usages.append(usage)
            sec = C.extract_section(content, region)
            parsed = bool(sec) and bool(
                re.search(r"CAUSE-VOTE:", sec, re.I))
            round_workers.append({"worker": w, "region": region,
                                  "claim_how": cl["how"], "file": TARGET,
                                  "content": content, "reasoning": reasoning,
                                  "usage": usage, "parsed": parsed})
            ordered.append((region, sec, w))
        ordered.sort(key=lambda t: [r["label"] for r in regions].index(t[0]))
        final, diag = h02_assemble(ordered)
        (workdir / TARGET).write_text(final)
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
            for wres in round_workers:
                hill["trails"].append({"region": wres["region"], "kind": "inhibit",
                                      "strength": C.INHIBIT_STRENGTH,
                                      "evidence": wres["worker"], "round": rnd})
            queen_ledger.append({"round": rnd, "action": "Q-HOLD-PRESSURE",
                                 "reason": f"checker FAIL ({verdict}); pressures "
                                           "unchanged, regions stay open"})
            for r in hill["regions"]:
                r["claimed_by"] = None
        rounds.append({"round": rnd, "claims": claims, "workers": round_workers,
                       "assembly": {"deterministic": True, "diag": diag,
                                    "file": final},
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
    assert n_w and n_reason == n_w, "reasoning trace missing — lane violates traces rule"
    traj = {"arm": "C", "task": TASK_ID, "model": C.MODEL, "lane": "openrouter",
            "date": str(date.today()), "runner": "Hermes Echo (live, run_holdout_c_h02.py)",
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
    out = LAB / "experiments" / "EXP-007" / "trajectories" / f"C-{TASK_ID}-mimo-v2.5.json"
    out.write_text(json.dumps(traj, indent=1))
    rc = " | ".join(f"{w['worker']}={len(w['reasoning'])}"
                    for r in rounds for w in r["workers"])
    print(f"task={TASK_ID} rounds={len(rounds)} tool_calls={tool_calls} "
          f"cost={total_cost:.6f} tokens={total_tokens} exit={exit_code}")
    print(f"verdict: {verdict}")
    print(f"trajectory: {out} tmpdir: {tmp}")
    print(f"reasoning_chars: {rc}")


if __name__ == "__main__":
    main()
