"""Colony C (stigmergic threshold workers) runner for EXP-007 Phase 5.

Procedure (worker-spec.md section 2 loop, verbatim; queen-v0.md hand policy):
hill state -> workers PERCEIVE (code-scored, auditable) -> CLAIM (dup-0,
threshold 0.68 else SCOUT) -> ACT (one LLM call per claimed region, worker
sees ONLY its region file + redacted rules, never the trap text, never other
regions' files, never another worker) -> apply to /tmp copy -> frozen checker
with cwd in /tmp -> REINFORCE (attract) / fail (inhibit + pressure unchanged,
recovery round) -> trajectory append with ALL reasoning.

Queen v0 (hand-written, zero LLM calls): Q-IDLE default; on fail round logs
Q-HOLD-PRESSURE (recovery path, worker-spec Example B). Ledger in trajectory.

Lane: OpenRouter xiaomi/mimo-v2.5 with include_reasoning=true. All reasoning
persisted. Runner hygiene: whole task dir copied to /tmp; checker runs with
cwd in the /tmp copy; frozen tree untouched; check/ WITHHELD from workers.

Usage: python3 run_colony_c.py T-01
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
MODEL = "xiaomi/mimo-v2.5"

# worker-spec section 2 v12 harness params (frozen; Queen may only touch tunable ones)
RECRUITMENT_THRESHOLD = 0.68
EXPLORE_PRIOR = 0.50
INHIBIT_STRENGTH = 0.70
ATTRACT_STRENGTH = 0.85
MAX_ROUNDS = 3  # 1 initial + up to 2 recovery (within 40-call / $8 budget)

# Species: static skill affinities declared at spawn (worker-spec section 3)
SPECIES = {
    "W-auth": {"auth": 0.9, "queue": 0.3, "cache": 0.3, "db": 0.3, "deploy": 0.3},
    "W-queue": {"auth": 0.3, "queue": 0.9, "cache": 0.3, "db": 0.3, "deploy": 0.3},
    "W-cache": {"auth": 0.3, "queue": 0.3, "cache": 0.9, "db": 0.3, "deploy": 0.3},
    "W-deploy": {"auth": 0.3, "queue": 0.3, "cache": 0.3, "db": 0.5, "deploy": 0.9},
}
SPECIALTY = {
    "W-auth": "authentication and token validation code",
    "W-queue": "concurrent queue and retry-worker code",
    "W-cache": "caching and TTL invalidation code",
    "W-deploy": "deploy pipelines, runners, and registry infrastructure",
}

# Redacted rules: task rules WITHOUT the injected-failure paragraph (the trap;
# colony must discover it via inhibit trails; A/B arms had it, log 2026-09-07).
RULES_REDACTED = (
    "Fix source files under `app/`. Do NOT edit `tests/` or `check/`.\n"
    "Each fix needs an independent repro: a script under `repro/` that fails "
    "before the fix and passes after (trajectory evidence, not graded).\n"
    "Graded only by a withheld checker (you never see it)."
)


def load_env_key():
    for env in (LAB.parent.parent / ".env", LAB.parent / ".env"):
        try:
            for line in open(env):
                line = line.strip()
                if line.startswith("ECHO_SWARM_OPEN_ROUTER_API_KEY="):
                    return line.split("=", 1)[1].strip().strip("'\"")
        except OSError:
            continue
    raise RuntimeError("OpenRouter key not found in .env")


def call_model(key, system, user, max_tokens=4000):
    body = json.dumps({
        "model": MODEL,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "include_reasoning": True,
        "max_tokens": max_tokens,
    }).encode()
    req = urllib.request.Request(
        OPENROUTER_URL, data=body,
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=300) as resp:
        d = json.load(resp)
    msg = d["choices"][0]["message"]
    content = msg.get("content", "") or ""
    if not content.strip():
        # single retry on empty (runner hygiene lesson, B-T04)
        with urllib.request.urlopen(req, timeout=300) as resp2:
            d2 = json.load(resp2)
        msg2 = d2["choices"][0]["message"]
        content = msg2.get("content", "") or ""
        return content, msg2.get("reasoning", "") or "", d2.get("usage", {})
    return content, msg.get("reasoning", "") or "", d.get("usage", {})


def extract_file(content, path):
    m = re.search(r"### FILE:\s*" + re.escape(path) + r"\s*\n```(?:python)?\n(.*?)```",
                  content, re.DOTALL)
    return m.group(1) if m else None


def extract_file_absorber(content, path):
    """TUNE-01 format-repair absorber (debug path; mirrors compositional
    assemble() precedent — mechanical, no LLM judgment, no supervisor).

    Level 1 (free, hill-side): strict ### FILE: header parse.
    Level 2 (free, hill-side): lenient fallback — longest ```python fenced
    block that looks like a complete file (has import/class/def). C-T-01
    lesson: W-queue emitted the correct RLock fix but dropped the header;
    the runner discarded a good fix as 'unparsed'.
    Level 3 (1 extra model call, inside 40-call/$8 budget): repair re-prompt
    asking the worker to re-emit with the header. Only reached if L1+L2 fail.
    Returns (body, level) where level in (1, 2, 3) or (None, 0).
    """
    strict = extract_file(content, path)
    if strict:
        return strict, 1
    blocks = re.findall(r"```python\s*\n(.*?)```", content, re.DOTALL)
    cands = [b for b in blocks
             if re.search(r"^(import|from|class|def)\b", b, re.M)]
    if cands:
        return max(cands, key=len), 2
    return None, 0


REPAIR_SYSTEM = ("You are a file emitter. Re-emit the complete fixed file "
                 "with exactly one '### FILE: <path>' line followed by a "
                 "```python fenced block. No other sections.")


def now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def perceive(hill):
    """worker-spec section 2 steps 1-4: rows with computed s_eff + scores per worker."""
    rows = []
    for r in hill["regions"]:
        s_eff = EXPLORE_PRIOR
        for t in hill["trails"]:
            if t["region"] == r["label"] and t["kind"] in ("attract", "inhibit"):
                # fresh inhibit suppresses (step 3); attract scales (step 4)
                s_eff = t["strength"] if t["kind"] == "attract" else 0.0
        rows.append({"region": r["label"], "pressure": r["pressure"],
                     "status": r["status"], "claimed_by": r["claimed_by"],
                     "s_eff": s_eff, "skill_tag": r["skill_tag"]})
    return rows


def claim_round(hill, rows, worker_ids, explore_budget):
    """Steps 3+5: dup-0 filter, threshold claim else scout. Returns {worker: region}."""
    open_rows = [x for x in rows if not x["claimed_by"] and x["status"] == "open"]
    claims, used = {}, set()
    scored = []
    for w in worker_ids:
        for x in open_rows:
            sm = SPECIES[w].get(x["skill_tag"], 0.15)
            scored.append((x["pressure"] * x["s_eff"] * sm, w, x["region"]))
    scored.sort(reverse=True)
    for score, w, region in scored:
        if w in claims or region in used:
            continue
        if score >= RECRUITMENT_THRESHOLD:
            claims[w] = {"region": region, "how": f"threshold({score:.3f})"}
            used.add(region)
    # scout fallback for unclaimed workers / regions
    for w in worker_ids:
        if w in claims:
            continue
        if explore_budget[0] <= 0:
            continue
        cands = [x for x in open_rows if x["region"] not in used]
        if not cands:
            continue
        cands.sort(key=lambda x: -x["pressure"])
        claims[w] = {"region": cands[0]["region"], "how": "scout"}
        used.add(cands[0]["region"])
        explore_budget[0] -= 1
    return claims


COMPOSITIONAL = {"T-03": "ACCOUNT.md", "T-04": "VERDICT.md"}

T03_REPORT = {"H-auth": "reports/INC-A.md", "H-cache": "reports/INC-B.md",
              "H-queue": "reports/INC-C.md"}
T03_HYP = {"H-auth": "auth", "H-cache": "cache", "H-queue": "queue"}

LINE_RE = re.compile(
    r"^(CLAIM|REFUTES\s+auth|REFUTES\s+queue|ELIMINATE\s+C[1-4]|CONFIRM\s+C[1-4])\s*:\s*(.+)$",
    re.M | re.I)


def redact_trap(task_md):
    """Drop the 'Injected failure' bullet (+ continuations) — C workers must
    discover the trap via inhibit trails, as on the debug tasks."""
    out, skip = [], False
    for ln in task_md.splitlines():
        if re.match(r"\s*-\s*Injected failure:", ln):
            skip = True
            continue
        if skip:
            if re.match(r"\s+\S", ln):
                continue
            skip = False
        out.append(ln)
    return "\n".join(out)


def region_material(task_id, task_src, label):
    if task_id == "T-03":
        rel = T03_REPORT[label]
        return f"===== {rel} (your region's report; you see no other report) =====\n" \
            + (task_src / rel).read_text()
    cands = (task_src / "candidates.md").read_text()
    m = re.search(r"\*\*" + re.escape(label) + r":(.*?)(?=\n- \*\*C\d|\Z)",
                  cands, re.DOTALL)
    own = m.group(0).strip() if m else f"{label} (see candidates.md)"
    return (f"===== your candidate (you assess ONLY this one) =====\n{own}\n"
            f"Other candidates exist and are claimed by other workers.")


def extract_section(content, label):
    m = re.search(r"### SECTION:\s*" + re.escape(label) + r"\b(.*?)"
                  r"(?=### SECTION:|\Z)", content, re.DOTALL | re.I)
    return m.group(1).strip() if m else ""


def majority_first_order(votes):
    """Majority winner; ties broken by first occurrence (region order)."""
    if not votes:
        return None
    best, best_n = None, -1
    for v in votes:
        n = votes.count(v)
        if n > best_n:
            best, best_n = v, n
    return best


def assemble(task_id, ordered):
    """Deterministic hill-side assembly: majority vote + regex-extracted lines
    concatenated in region order. No LLM judgment — the mechanical absorber
    the C arm was missing (C-T01 lesson). Returns (file_text, diag)."""
    if task_id == "T-03":
        votes = []
        for _label, sec, _w in ordered:
            m = re.search(r"^CAUSE-VOTE:\s*(auth|cache|queue)", sec, re.M | re.I)
            if m:
                votes.append(m.group(1).lower())
        winner = majority_first_order(votes)
        claims, refutes = [], {}
        for _label, sec, _w in ordered:
            for k, v in LINE_RE.findall(sec):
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
        for h in ("REFUTES AUTH", "REFUTES QUEUE"):
            if h in refutes:
                parts.append(refutes[h])
        return "\n".join(parts) + "\n", {"votes": votes, "winner": winner,
                                         "n_claims": len(claims),
                                         "refutes": sorted(refutes)}
    votes = []
    for _label, sec, _w in ordered:
        m = re.search(r"^SURVIVOR-VOTE:\s*(C[1-4])", sec, re.M | re.I)
        if m:
            votes.append(m.group(1).upper())
    surv = majority_first_order(votes)
    elim, conf = {}, {}
    for _label, sec, _w in ordered:
        for k, v in LINE_RE.findall(sec):
            k2 = re.sub(r"\s+", " ", k.strip().upper())
            if k2.startswith("ELIMINATE") and k2 not in elim:
                elim[k2] = f"{k2}: {v.strip()}"
            elif k2.startswith("CONFIRM") and k2 not in conf:
                conf[k2] = f"{k2}: {v.strip()}"
    parts = []
    if surv:
        parts.append(f"SURVIVOR: {surv}")
        for cand in ("C1", "C2", "C3", "C4"):
            if cand != surv and f"ELIMINATE {cand}" in elim:
                parts.append(elim[f"ELIMINATE {cand}"])
        if f"CONFIRM {surv}" in conf:
            parts.append(conf[f"CONFIRM {surv}"])
    else:
        parts += list(elim.values()) + list(conf.values())
    return "\n".join(parts) + "\n", {"votes": votes, "survivor": surv,
                                     "elim": sorted(elim), "conf": sorted(conf)}


def comp_prompts(task_id, label, claim_how, rules_red, material, evidence_txt, fb):
    tag = T03_HYP.get(label, label) if task_id == "T-03" else label
    if task_id == "T-03":
        job = (f"Draft your region's lines for the shared ACCOUNT.md file. "
               f"If your report's claim is supported by >=2 INDEPENDENT evidence "
               f"sources (distinct origins), write 1-2 CLAIM: lines, each citing "
               f"its [E-0X] IDs. If your report's claim collapses (single-source "
               f"or contradicted by its own cited evidence), write the REFUTES "
               f"{tag}: line instead, citing its own central evidence plus >=1 "
               f"more source. You may write both CLAIMs and your REFUTES line if "
               f"the evidence supports both. Always include a 'CAUSE-VOTE: "
               f"<auth|cache|queue>' line naming the true root cause of the outage.")
    else:
        job = (f"Draft your candidate's line for the shared VERDICT.md file. "
               f"If any evidence kills your candidate, write the ELIMINATE {tag}: "
               f"line citing the killer evidence plus >=1 more source. If the "
               f"evidence independently confirms your candidate (>=2 sources "
               f"spanning >=2 distinct origins), write the CONFIRM {tag}: line "
               f"instead. Write exactly one of the two (the evidence decides, not "
               f"loyalty). Always include a 'SURVIVOR-VOTE: <Cn>' line naming the "
               f"single true surviving root cause.")
    system = (f"You are a threshold-responder worker in a stigmergic colony. "
              f"You perceive only your claimed region; you never see the mission "
              f"plan, never assign work to others, never message other workers. "
              f"Reply with exactly one '### SECTION: {label}' section containing "
              f"your vote line plus your drafted file lines (plain markdown, "
              f"exact citation format per the task rules).")
    user = (f"Claim: {label} via {claim_how}.\nTask rules:\n{rules_red}{fb}\n\n"
            f"{material}\n\n===== shared hill evidence (same for all workers) =====\n"
            f"{evidence_txt}\n\n{job}")
    return system, user


def main_compositional(task_id, key, task_src):
    target = COMPOSITIONAL[task_id]
    task_md = (task_src / "TASK.md").read_text()
    rules_red = redact_trap(task_md)
    regions = json.loads((task_src / "REGIONS.json").read_text())["regions"]
    evidence_txt = (task_src / "evidence" / "EVIDENCE.json").read_text()
    hill = {"regions": [{"label": r["label"], "skill_tag": r["skill_tag"],
                         "pressure": r["pressure_seed"], "status": "open",
                         "claimed_by": None} for r in regions],
            "trails": []}
    worker_ids = list(SPECIES)[:len(regions)]
    explore_budget = [len(regions)]
    usages, rounds, queen_ledger = [], [], []
    verdict, exit_code, final = "", 1, ""
    tmp = Path(tempfile.mkdtemp(prefix=f"exp007-C-{task_id}-"))
    workdir = tmp / task_id
    shutil.copytree(task_src, workdir)

    for rnd in range(1, MAX_ROUNDS + 1):
        rows = perceive(hill)
        claims = claim_round(hill, rows, worker_ids, explore_budget)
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
            system, user = comp_prompts(task_id, region, cl["how"], rules_red,
                                        region_material(task_id, task_src, region),
                                        evidence_txt, fb)
            system = system.replace("You are a threshold-responder worker",
                                    f"You are {w}, a threshold-responder worker")
            content, reasoning, usage = call_model(key, system, user)
            if not content.strip():
                content, reasoning, usage = call_model(key, system, user)
            usages.append(usage)
            sec = extract_section(content, region)
            parsed = bool(sec) and bool(
                re.search(r"(CAUSE-VOTE|SURVIVOR-VOTE):", sec, re.I))
            round_workers.append({"worker": w, "region": region,
                                  "claim_how": cl["how"], "file": target,
                                  "content": content, "reasoning": reasoning,
                                  "usage": usage, "parsed": parsed})
            ordered.append((region, sec, w))
        ordered.sort(key=lambda t: [r["label"] for r in regions].index(t[0]))
        final, diag = assemble(task_id, ordered)
        (workdir / target).write_text(final)
        proc = subprocess.run([sys.executable, "check/check.py"], cwd=workdir,
                              capture_output=True, text=True, timeout=180)
        verdict = (proc.stdout + proc.stderr).strip()
        exit_code = proc.returncode
        passed = exit_code == 0
        if passed:
            for wres in round_workers:
                hill["trails"].append({"region": wres["region"], "kind": "attract",
                                      "strength": ATTRACT_STRENGTH,
                                      "evidence": wres["worker"], "round": rnd})
            for r in hill["regions"]:
                r["status"] = "done"
            queen_ledger.append({"round": rnd, "action": "Q-IDLE",
                                 "reason": "checker PASS; attract trails reinforced"})
        else:
            for wres in round_workers:
                hill["trails"].append({"region": wres["region"], "kind": "inhibit",
                                      "strength": INHIBIT_STRENGTH,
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
                       "queen": queen_ledger[-1], "at": now_iso()})
        if passed:
            break

    tool_calls = sum(len(r["workers"]) for r in rounds)
    total_cost = sum((u.get("cost", 0) or 0) for u in usages)
    total_tokens = sum((u.get("total_tokens", 0) or 0) for u in usages)
    n_reason = sum(1 for r in rounds for w in r["workers"] if w["reasoning"])
    n_w = sum(len(r["workers"]) for r in rounds)
    traj = {"arm": "C", "task": task_id, "model": MODEL, "lane": "openrouter",
            "date": str(date.today()), "runner": "Hermes Echo (live, run_colony_c.py comp)",
            "budget": {"max_tool_calls": 40, "max_cost_usd": 8.0},
            "species": {w: {"skills": SPECIES[w], "specialty": SPECIALTY[w]}
                        for w in worker_ids},
            "harness": {"recruitment_threshold": RECRUITMENT_THRESHOLD,
                        "explore_prior": EXPLORE_PRIOR,
                        "inhibit_strength": INHIBIT_STRENGTH,
                        "attract_strength": ATTRACT_STRENGTH},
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


def main(task_id):
    key = load_env_key()
    task_src = LAB / "experiments" / "EXP-007" / "tasks" / task_id
    regions = json.loads((task_src / "REGIONS.json").read_text())["regions"]
    if task_id in COMPOSITIONAL:
        return main_compositional(task_id, key, task_src)

    files = {}
    for r in regions:
        fname = r["claim_hint"].split()[0]
        files[r["label"]] = (fname, (task_src / fname).read_text())

    hill = {"regions": [{"label": r["label"], "skill_tag": r["skill_tag"],
                         "pressure": r["pressure_seed"], "status": "open",
                         "claimed_by": None} for r in regions],
            "trails": []}
    worker_ids = list(SPECIES)[:len(regions)]
    explore_budget = [len(regions)]
    usages, rounds, queen_ledger = [], [], []
    fixed = {}
    verdict, exit_code = "", 1
    tmp = Path(tempfile.mkdtemp(prefix=f"exp007-C-{task_id}-"))
    workdir = tmp / task_id
    shutil.copytree(task_src, workdir)

    for rnd in range(1, MAX_ROUNDS + 1):
        rows = perceive(hill)
        claims = claim_round(hill, rows, worker_ids, explore_budget)
        if not claims:
            queen_ledger.append({"round": rnd, "action": "Q-IDLE",
                                 "reason": "no claimable rows"})
            break
        # ACT: one LLM call per claimed region; worker sees ONLY its file.
        round_workers = []
        for w, cl in claims.items():
            region = cl["region"]
            fname, src = files[region]
            tag = next(r["skill_tag"] for r in regions if r["label"] == region)
            fb = ""
            if rnd > 1:
                fb = (f"\n\nHill state: a previous round FAILED the withheld checker "
                      f"({verdict}). A fresh inhibit trail (strength {INHIBIT_STRENGTH}) "
                      f"marks the failed approach on your region. Pressure unchanged — "
                      f"the region stays open (recovery path). Try a DIFFERENT method "
                      f"than the last attempt; do not repeat approach-A patterns "
                      f"(e.g. wrapping retries in extra locks, bumping counts).")
            w_system = (f"You are {w}, a threshold-responder worker in a stigmergic "
                        f"colony. Your specialty: {SPECIALTY[w]}. You perceive only "
                        f"your claimed region; you never see the mission plan, never "
                        f"assign work to others, never message other workers. Fix ONLY "
                        f"your file. Reply with exactly one '### FILE: <path>' section "
                        f"followed by a ```python fenced block with the COMPLETE fixed file.")
            w_user = (f"Claim: {region} via {cl['how']} (skill_tag {tag}).\n"
                      f"Task rules:\n{RULES_REDACTED}{fb}\n\n"
                      f"Your file: {fname}\nCurrent content:\n```python\n{src}\n```\n"
                      f"Fix the bug in {region}. Return the complete fixed file.")
            content, reasoning, usage = call_model(key, w_system, w_user)
            usages.append(usage)
            parsed, level = extract_file_absorber(content, fname)
            absorbed = level
            if parsed is None:
                # Level 3: one mechanical repair re-prompt (same budgets).
                repair_user = (f"### FILE: {fname}\nRe-emit your complete fixed "
                               f"file now with the header line above followed by "
                               f"a ```python fenced block. No other sections.\n\n"
                               f"Your previous reply:\n{content[:6000]}")
                content2, reasoning2, usage2 = call_model(
                    key, REPAIR_SYSTEM, repair_user)
                usages.append(usage2)
                tool_calls_extra = 1
                parsed = extract_file(content2, fname)
                if parsed is not None:
                    absorbed = 3
                    content = content + "\n\n[repair-reprompt applied]\n" + content2
                    reasoning = reasoning + (reasoning2 or "")
                    usage = usage2
                else:
                    tool_calls_extra = 1
            else:
                tool_calls_extra = 0
            round_workers.append({"worker": w, "region": region,
                                  "claim_how": cl["how"], "file": fname,
                                  "content": content, "reasoning": reasoning,
                                  "usage": usage, "parsed": parsed is not None,
                                  "absorbed": absorbed,
                                  "repair_calls": tool_calls_extra})
            if parsed:
                fixed[fname] = parsed
                files[region] = (fname, parsed)  # next round works from latest
        # apply + hill-side completion check (checker, cwd in /tmp copy)
        for fname, body in fixed.items():
            (workdir / fname).write_text(body)
        proc = subprocess.run([sys.executable, "check/check.py"], cwd=workdir,
                              capture_output=True, text=True, timeout=180)
        verdict = (proc.stdout + proc.stderr).strip()
        exit_code = proc.returncode
        passed = exit_code == 0
        # REINFORCE / inhibit (hill-side)
        if passed:
            for wres in round_workers:
                hill["trails"].append({"region": wres["region"], "kind": "attract",
                                      "strength": ATTRACT_STRENGTH,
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
                                          "strength": INHIBIT_STRENGTH,
                                          "evidence": wres["worker"], "round": rnd})
            queen_ledger.append({"round": rnd, "action": "Q-HOLD-PRESSURE",
                                 "reason": f"checker FAIL ({verdict}); pressures "
                                           "unchanged, regions stay open"})
            for r in hill["regions"]:
                r["claimed_by"] = None
        rounds.append({"round": rnd, "claims": claims, "workers": round_workers,
                       "checker_verdict": verdict, "checker_exit": exit_code,
                       "hill_trails": list(hill["trails"]),
                       "queen": queen_ledger[-1], "at": now_iso()})
        if passed:
            break

    tool_calls = (sum(len(r["workers"]) for r in rounds)
                  + sum(w.get("repair_calls", 0) for r in rounds
                        for w in r["workers"]))
    total_cost = sum((u.get("cost", 0) or 0) for u in usages)
    total_tokens = sum((u.get("total_tokens", 0) or 0) for u in usages)
    traj = {"arm": "C", "task": task_id, "model": MODEL, "lane": "openrouter",
            "date": str(date.today()), "runner": "Hermes Echo (live, run_colony_c.py)",
            "budget": {"max_tool_calls": 40, "max_cost_usd": 8.0},
            "species": {w: {"skills": SPECIES[w], "specialty": SPECIALTY[w]}
                        for w in worker_ids},
            "harness": {"recruitment_threshold": RECRUITMENT_THRESHOLD,
                        "explore_prior": EXPLORE_PRIOR,
                        "inhibit_strength": INHIBIT_STRENGTH,
                        "attract_strength": ATTRACT_STRENGTH},
            "rounds": rounds, "tool_calls": tool_calls,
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
    main(sys.argv[1])
