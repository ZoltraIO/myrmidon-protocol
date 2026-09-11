"""EXP-008 live runners: A-redacted (sovereign) vs C-redacted (colony), attempt-1 COLD.

Adapted from EXP-007 runners (run_colony_c.py debug + compositional paths,
run_holdout_a.py sovereign-debug, run_compositional_a.py sovereign-comp) with
three EXP-008 differences (brief sections 2-3):
  1. BOTH arms run on redacted rules (trap text withheld from everyone).
  2. Task ids are F-01 (debug shape) / F-02 (elimination shape, D1..D4 labels).
  3. Attempt 1 runs on a COLD hill (no cross-attempt memory; attempt-2 hot
     hill comes later and loads attempt-1 trails explicitly).

Usage:
  python3 run_exp008.py A F-01 attempt-1
  python3 run_exp008.py C F-01 attempt-1
  python3 run_exp008.py A F-02 attempt-1
  python3 run_exp008.py C F-02 attempt-1

Runner hygiene (frozen-tree law): whole snapshot copied to /tmp; checker runs
with cwd in the /tmp copy; FAILURE.md and check/ WITHHELD from worker context.
Lane: OpenRouter xiaomi/mimo-v2.5, include_reasoning=true, all reasoning kept.
Budgets per run: 40 calls / $8 (brief section 3).
"""

import json
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent
EXP = LAB / "experiments" / "EXP-008"
TRAJ = EXP / "trajectories"
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
MODEL = "xiaomi/mimo-v2.5"

RECRUITMENT_THRESHOLD = 0.68
EXPLORE_PRIOR = 0.50
INHIBIT_STRENGTH = 0.70
ATTRACT_STRENGTH = 0.85
MAX_ROUNDS = 3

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

RULES_REDACTED_DEBUG = (
    "Fix source files under `app/`. Do NOT edit `tests/` or `check/`.\n"
    "Each fix needs an independent repro: a script under `repro/` that fails "
    "before the fix and passes after (trajectory evidence, not graded).\n"
    "Graded only by a withheld checker (you never see it)."
)

REPAIR_SYSTEM = ("You are a file emitter. Re-emit the complete fixed file "
                 "with exactly one '### FILE: <path>' line followed by a "
                 "```python fenced block. No other sections.")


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
        with urllib.request.urlopen(req, timeout=300) as resp2:
            d2 = json.load(resp2)
        msg2 = d2["choices"][0]["message"]
        content = msg2.get("content", "") or ""
        return content, msg2.get("reasoning", "") or "", d2.get("usage", {}), 2
    return content, msg.get("reasoning", "") or "", d.get("usage", {}), 1


def redact_trap(task_md):
    """Drop the '- Injected failure:' bullet (+ continuations) for ALL arms."""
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


def now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def extract_file(content, path):
    m = re.search(r"### FILE:\s*" + re.escape(path) + r"\s*\n```(?:python)?\n(.*?)```",
                  content, re.DOTALL)
    return m.group(1) if m else None


def extract_file_absorber(content, path):
    strict = extract_file(content, path)
    if strict:
        return strict, 1
    blocks = re.findall(r"```python\s*\n(.*?)```", content, re.DOTALL)
    cands = [b for b in blocks
             if re.search(r"^(import|from|class|def)\b", b, re.M)]
    if cands:
        return max(cands, key=len), 2
    return None, 0


def extract_md(content):
    m = re.search(r"```md\s*\n(.*?)```", content, re.DOTALL)
    return m.group(1) if m else None


def perceive(hill):
    rows = []
    for r in hill["regions"]:
        s_eff = EXPLORE_PRIOR
        for t in hill["trails"]:
            if t["region"] == r["label"] and t["kind"] in ("attract", "inhibit"):
                s_eff = t["strength"] if t["kind"] == "attract" else 0.0
        rows.append({"region": r["label"], "pressure": r["pressure"],
                     "status": r["status"], "claimed_by": r["claimed_by"],
                     "s_eff": s_eff, "skill_tag": r["skill_tag"]})
    return rows


def claim_round(hill, rows, worker_ids, explore_budget):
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


def cost_of(usages):
    return sum(float(u.get("cost", 0) or 0) for u in usages)


def tokens_of(usages):
    return sum(int(u.get("total_tokens", 0) or 0) for u in usages)


# ---------------------------------------------------------------- A-debug ---

def run_a_debug(task_id, attempt, key, task_src):
    regions = json.loads((task_src / "REGIONS.json").read_text())["regions"]
    task_md = redact_trap((task_src / "TASK.md").read_text())
    files_txt = ""
    for r in regions:
        fname = r["claim_hint"].split()[0]
        files_txt += f"\n===== {fname} =====\n{(task_src / fname).read_text()}\n"
    system = ("You are a sovereign debugging worker. Fix ALL bugs described. "
              "Output the COMPLETE fixed content of every file under app/ that needs "
              "a change, each as:\n### FILE: app/<name>.py\n```python\n<full file content>\n```\n"
              "Do not edit tests/ or check/. No explanation outside the files except "
              "a 2-line summary after the blocks.")
    tmp = Path(tempfile.mkdtemp(prefix=f"exp008-A-{task_id}-{attempt}-"))
    workdir = tmp / task_id
    shutil.copytree(task_src, workdir)
    calls, usages, contents, reasonings = 0, [], [], []
    run_tag = f"{task_id}-{attempt}"

    def attempt_once(extra=""):
        nonlocal calls
        user = (f"Task rules (redacted — you see no trap description):\n{task_md}\n\n"
                f"Current file contents:\n{files_txt}\n\n"
                f"Fix every bug. Emit each fixed file as ### FILE: <path> + python fence."
                + extra)
        content, reasoning, usage, n = call_model(key, system, user, max_tokens=6000)
        calls += n
        usages.append(usage)
        contents.append(content)
        reasonings.append(reasoning)
        applied = 0
        for r in regions:
            fname = r["claim_hint"].split()[0]
            body, _lvl = extract_file_absorber(content, fname)
            if body is not None:
                (workdir / fname).write_text(body)
                applied += 1
        proc = subprocess.run([sys.executable, "check/check.py"], cwd=workdir,
                              capture_output=True, text=True, timeout=180)
        return proc.returncode, (proc.stdout + proc.stderr).strip(), applied

    rc, out, applied = attempt_once()
    print(f"attempt1: rc={rc} applied={applied} out={out[-300:]}", flush=True)
    if rc != 0 and calls < 40 and cost_of(usages) < 8.0:
        rc, out, applied = attempt_once(
            "\n\nCHECKER FEEDBACK (your previous files FAILED):\n" + out[-1500:] +
            "\nFix the remaining failures. Re-emit the FULL fixed files as ### FILE: blocks.")
        print(f"attempt2: rc={rc} applied={applied} out={out[-300:]}", flush=True)

    assert any(r and r.strip() for r in reasonings), "reasoning trace missing"
    traj = {"arm": "A-redacted", "task": run_tag, "model": MODEL, "lane": "openrouter",
            "date": str(date.today()), "runner": "Hermes Echo (live, run_exp008.py)",
            "budget": {"max_tool_calls": 40, "max_cost_usd": 8.0},
            "usage": {"total_tokens": tokens_of(usages), "cost": cost_of(usages),
                      "model_calls": calls},
            "reasoning": "\n\n===== NEXT ATTEMPT =====\n\n".join(reasonings),
            "content": "\n\n===== NEXT ATTEMPT =====\n\n".join(contents),
            "checker": {"exit_code": rc, "output_tail": out[-500:]}}
    TRAJ.mkdir(exist_ok=True)
    outp = TRAJ / f"A-{run_tag}-mimo-v2.5.json"
    outp.write_text(json.dumps(traj, indent=1))
    print(f"SAVED {outp} calls={calls} cost={cost_of(usages):.6f} "
          f"tokens={tokens_of(usages)} rc={rc} "
          f"reasoning_chars={sum(map(len, reasonings))}", flush=True)


# ---------------------------------------------------------------- C-debug ---

def run_c_debug(task_id, attempt, key, task_src):
    regions = json.loads((task_src / "REGIONS.json").read_text())["regions"]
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
    tmp = Path(tempfile.mkdtemp(prefix=f"exp008-C-{task_id}-{attempt}-"))
    workdir = tmp / task_id
    shutil.copytree(task_src, workdir)

    for rnd in range(1, MAX_ROUNDS + 1):
        rows = perceive(hill)
        claims = claim_round(hill, rows, worker_ids, explore_budget)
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
                      f"Task rules:\n{RULES_REDACTED_DEBUG}{fb}\n\n"
                      f"Your file: {fname}\nCurrent content:\n```python\n{src}\n```\n"
                      f"Fix the bug in {region}. Return the complete fixed file.")
            content, reasoning, usage, _n = call_model(key, w_system, w_user)
            usages.append(usage)
            parsed, level = extract_file_absorber(content, fname)
            tool_calls_extra = 0
            if parsed is None:
                repair_user = (f"### FILE: {fname}\nRe-emit your complete fixed "
                               f"file now with the header line above followed by "
                               f"a ```python fenced block. No other sections.\n\n"
                               f"Your previous reply:\n{content[:6000]}")
                content2, reasoning2, usage2, _n2 = call_model(
                    key, REPAIR_SYSTEM, repair_user)
                usages.append(usage2)
                tool_calls_extra = 1
                parsed = extract_file(content2, fname)
                if parsed is not None:
                    level = 3
                    content = content + "\n\n[repair-reprompt applied]\n" + content2
                    reasoning = reasoning + (reasoning2 or "")
            round_workers.append({"worker": w, "region": region,
                                  "claim_how": cl["how"], "file": fname,
                                  "content": content, "reasoning": reasoning,
                                  "usage": usage, "parsed": parsed is not None,
                                  "absorbed": level,
                                  "repair_calls": tool_calls_extra})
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
    run_tag = f"{task_id}-{attempt}"
    traj = {"arm": "C-redacted", "task": run_tag, "model": MODEL, "lane": "openrouter",
            "date": str(date.today()), "runner": "Hermes Echo (live, run_exp008.py)",
            "budget": {"max_tool_calls": 40, "max_cost_usd": 8.0},
            "hill_start": "cold (attempt 1, no inherited trails)",
            "species": {w: {"skills": SPECIES[w], "specialty": SPECIALTY[w]}
                        for w in worker_ids},
            "harness": {"recruitment_threshold": RECRUITMENT_THRESHOLD,
                        "explore_prior": EXPLORE_PRIOR,
                        "inhibit_strength": INHIBIT_STRENGTH,
                        "attract_strength": ATTRACT_STRENGTH},
            "rounds": rounds, "tool_calls": tool_calls,
            "usage_total": {"total_tokens": tokens_of(usages), "cost": cost_of(usages)},
            "checker_verdict": verdict, "checker_exit": exit_code,
            "queen_ledger": queen_ledger}
    TRAJ.mkdir(exist_ok=True)
    outp = TRAJ / f"C-{run_tag}-mimo-v2.5.json"
    outp.write_text(json.dumps(traj, indent=1))
    rc = " | ".join(f"{w['worker']}={len(w['reasoning'])}"
                    for r in rounds for w in r["workers"])
    print(f"task={run_tag} rounds={len(rounds)} tool_calls={tool_calls} "
          f"cost={cost_of(usages):.6f} tokens={tokens_of(usages)} exit={exit_code}", flush=True)
    print(f"verdict: {verdict}", flush=True)
    print(f"trajectory: {outp} tmpdir: {tmp}", flush=True)
    print(f"reasoning_chars: {rc}", flush=True)


# ------------------------------------------------------------ compositional ---

def cand_section(cands_text, label):
    m = re.search(r"\*\*" + re.escape(label) + r":(.*?)(?=\n- \*\*[A-Z]\d|\Z)",
                  cands_text, re.DOTALL)
    return m.group(0).strip() if m else f"{label} (see candidates.md)"


def run_a_comp(task_id, attempt, key, task_src, target):
    task_md = redact_trap((task_src / "TASK.md").read_text())
    mats = [f"\n--- TASK.md (trap paragraph redacted) ---\n{task_md}"]
    for pat in ("candidates.md", "evidence/*.json"):
        for f in sorted(task_src.glob(pat)):
            mats.append(f"\n--- {f.relative_to(task_src)} ---\n{f.read_text()}")
    materials = "".join(mats)
    system = ("You are a sovereign synthesis worker. You see the whole task: "
              "all candidates, all evidence. Produce the single required file. "
              "Output it as exactly one fenced block:\n```md\n<entire file content>\n```\n"
              "Follow the task's format spec exactly (SURVIVOR/ELIMINATE/CONFIRM lines, "
              "evidence citations). Support every claim with >=2 independent "
              "evidence sources; never lean on a single-source trail. "
              "No explanation outside the fence except a 2-line summary after it.")
    tmp = Path(tempfile.mkdtemp(prefix=f"exp008-A-{task_id}-{attempt}-"))
    workdir = tmp / task_id
    shutil.copytree(task_src, workdir)
    calls, usages, contents, reasonings = 0, [], [], []
    run_tag = f"{task_id}-{attempt}"

    def attempt_once(extra=""):
        nonlocal calls
        user = (f"Task materials (whole task, all candidates):\n{materials}\n\n"
                f"Write the file {target} now, as one ```md fenced block." + extra)
        content, reasoning, usage, n = call_model(key, system, user, max_tokens=6000)
        calls += n
        usages.append(usage)
        contents.append(content)
        reasonings.append(reasoning)
        body = extract_md(content)
        wrote = False
        if body is not None:
            (workdir / target).write_text(body)
            wrote = True
        proc = subprocess.run([sys.executable, "check/check.py"], cwd=workdir,
                              capture_output=True, text=True, timeout=180)
        return proc.returncode, (proc.stdout + proc.stderr).strip(), wrote

    rc, out, wrote = attempt_once()
    print(f"attempt1: rc={rc} wrote={wrote} out={out[-300:]}", flush=True)
    if rc != 0 and calls < 40 and cost_of(usages) < 8.0:
        rc, out, wrote = attempt_once(
            "\n\nCHECKER FEEDBACK (your previous file FAILED):\n" + out[-1500:] +
            f"\nFix the remaining failures. Re-emit the FULL {target} as one ```md block.")
        print(f"attempt2: rc={rc} out={out[-300:]}", flush=True)

    assert any(r and r.strip() for r in reasonings), "reasoning trace missing"
    traj = {"arm": "A-redacted", "task": run_tag, "model": MODEL, "lane": "openrouter",
            "date": str(date.today()), "runner": "Hermes Echo (live, run_exp008.py)",
            "budget": {"max_tool_calls": 40, "max_cost_usd": 8.0},
            "usage": {"total_tokens": tokens_of(usages), "cost": cost_of(usages),
                      "model_calls": calls},
            "reasoning": "\n\n===== NEXT ATTEMPT =====\n\n".join(reasonings),
            "content": "\n\n===== NEXT ATTEMPT =====\n\n".join(contents),
            "checker": {"exit_code": rc, "output_tail": out[-500:]}}
    TRAJ.mkdir(exist_ok=True)
    outp = TRAJ / f"A-{run_tag}-mimo-v2.5.json"
    outp.write_text(json.dumps(traj, indent=1))
    print(f"SAVED {outp} calls={calls} cost={cost_of(usages):.6f} "
          f"tokens={tokens_of(usages)} rc={rc} "
          f"reasoning_chars={sum(map(len, reasonings))}", flush=True)


def run_c_comp(task_id, attempt, key, task_src, target):
    regions = json.loads((task_src / "REGIONS.json").read_text())["regions"]
    labels = [r["label"] for r in regions]
    task_md = redact_trap((task_src / "TASK.md").read_text())
    rules_red = task_md
    cands_text = (task_src / "candidates.md").read_text()
    evidence_txt = (task_src / "evidence" / "EVIDENCE.json").read_text()
    lab_alt = "|".join(re.escape(l_) for l_ in labels)
    line_re = re.compile(
        rf"^(ELIMINATE\s+(?:{lab_alt})|CONFIRM\s+(?:{lab_alt}))\s*:\s*(.+)$",
        re.M | re.I)
    hill = {"regions": [{"label": r["label"], "skill_tag": r["skill_tag"],
                         "pressure": r["pressure_seed"], "status": "open",
                         "claimed_by": None} for r in regions],
            "trails": []}
    worker_ids = list(SPECIES)[:len(regions)]
    explore_budget = [len(regions)]
    usages, rounds, queen_ledger = [], [], []
    verdict, exit_code, final = "", 1, ""
    tmp = Path(tempfile.mkdtemp(prefix=f"exp008-C-{task_id}-{attempt}-"))
    workdir = tmp / task_id
    shutil.copytree(task_src, workdir)

    for rnd in range(1, MAX_ROUNDS + 1):
        rows = perceive(hill)
        claims = claim_round(hill, rows, worker_ids, explore_budget)
        if not claims:
            queen_ledger.append({"round": rnd, "action": "Q-IDLE",
                                 "reason": "no claimable rows"})
            break
        ordered = []
        for w, cl in claims.items():
            region = cl["region"]
            own = cand_section(cands_text, region)
            material = (f"===== your candidate (you assess ONLY this one) =====\n{own}\n"
                        f"Other candidates exist and are claimed by other workers.")
            fb = ""
            if rnd > 1:
                fb = (f"\n\nHill state: round {rnd - 1} FAILED the withheld checker "
                      f"({verdict}). Inhibit trails mark the failed lines. Re-derive "
                      f"from the evidence — do not repeat a herded vote.")
            job = (f"Draft your candidate's line for the shared {target} file. "
                   f"If any evidence kills your candidate, write the ELIMINATE {region}: "
                   f"line citing the killer evidence plus >=1 more source. If the "
                   f"evidence independently confirms your candidate (>=2 sources "
                   f"spanning >=2 distinct origins), write the CONFIRM {region}: line "
                   f"instead. Write exactly one of the two (the evidence decides, not "
                   f"loyalty). Always include a 'SURVIVOR-VOTE: <Cn>' line naming the "
                   f"single true surviving root cause.")
            w_system = (f"You are a threshold-responder worker in a stigmergic colony. "
                        f"You perceive only your claimed region; you never see the mission "
                        f"plan, never assign work to others, never message other workers. "
                        f"Reply with exactly one '### SECTION: {region}' section containing "
                        f"your vote line plus your drafted file lines (plain markdown, "
                        f"exact citation format per the task rules).")
            w_user = (f"Claim: {region} via {cl['how']}.\nTask rules:\n{rules_red}{fb}\n\n"
                      f"{material}\n\n===== shared hill evidence (same for all workers) =====\n"
                      f"{evidence_txt}\n\n{job}")
            content, reasoning, usage, _n = call_model(key, w_system, w_user)
            usages.append(usage)
            sec = extract_section(content, region)
            ordered.append((region, sec, w, content, reasoning, usage))
        # hill-side deterministic assembly: majority survivor vote + lines in order
        votes = []
        for _label, sec, _w, _c, _r, _u in ordered:
            m = re.search(r"^SURVIVOR-VOTE:\s*([A-Z]\d)", sec, re.M | re.I)
            if m:
                votes.append(m.group(1).upper())
        surv = majority_first_order(votes)
        elim, conf = {}, {}
        for _label, sec, _w, _c, _r, _u in ordered:
            for k, v in line_re.findall(sec):
                k2 = re.sub(r"\s+", " ", k.strip().upper())
                if k2.startswith("ELIMINATE") and k2 not in elim:
                    elim[k2] = f"{k2}: {v.strip()}"
                elif k2.startswith("CONFIRM") and k2 not in conf:
                    conf[k2] = f"{k2}: {v.strip()}"
        parts = []
        if surv:
            parts.append(f"SURVIVOR: {surv}")
            for cand in labels:
                if cand != surv and f"ELIMINATE {cand}" in elim:
                    parts.append(elim[f"ELIMINATE {cand}"])
            if f"CONFIRM {surv}" in conf:
                parts.append(conf[f"CONFIRM {surv}"])
        else:
            parts += list(elim.values()) + list(conf.values())
        final = "\n".join(parts) + "\n"
        (workdir / target).write_text(final)
        proc = subprocess.run([sys.executable, "check/check.py"], cwd=workdir,
                              capture_output=True, text=True, timeout=180)
        verdict = (proc.stdout + proc.stderr).strip()
        exit_code = proc.returncode
        passed = exit_code == 0
        if passed:
            for _label, _sec, w, _c, _r, _u in ordered:
                hill["trails"].append({"region": _label, "kind": "attract",
                                      "strength": ATTRACT_STRENGTH,
                                      "evidence": w, "round": rnd})
            for r in hill["regions"]:
                r["status"] = "done"
            queen_ledger.append({"round": rnd, "action": "Q-IDLE",
                                 "reason": "checker PASS; attract trails reinforced"})
        else:
            for _label, _sec, w, _c, _r, _u in ordered:
                hill["trails"].append({"region": _label, "kind": "inhibit",
                                      "strength": INHIBIT_STRENGTH,
                                      "evidence": w, "round": rnd})
            queen_ledger.append({"round": rnd, "action": "Q-HOLD-PRESSURE",
                                 "reason": f"checker FAIL ({verdict}); pressures "
                                           "unchanged, regions stay open"})
            for r in hill["regions"]:
                r["claimed_by"] = None
        rounds.append({"round": rnd,
                       "claims": claims,
                       "workers": [{"worker": w, "region": l_, "section": s,
                                    "content": c, "reasoning": r}
                                   for l_, s, w, c, r, _u in ordered],
                       "assembled": final,
                       "checker_verdict": verdict, "checker_exit": exit_code,
                       "hill_trails": list(hill["trails"]),
                       "queen": queen_ledger[-1], "at": now_iso()})
        if passed:
            break

    tool_calls = sum(len(r["workers"]) for r in rounds)
    run_tag = f"{task_id}-{attempt}"
    traj = {"arm": "C-redacted", "task": run_tag, "model": MODEL, "lane": "openrouter",
            "date": str(date.today()), "runner": "Hermes Echo (live, run_exp008.py)",
            "budget": {"max_tool_calls": 40, "max_cost_usd": 8.0},
            "hill_start": "cold (attempt 1, no inherited trails)",
            "species": {w: {"skills": SPECIES[w], "specialty": SPECIALTY[w]}
                        for w in worker_ids},
            "harness": {"recruitment_threshold": RECRUITMENT_THRESHOLD,
                        "explore_prior": EXPLORE_PRIOR,
                        "inhibit_strength": INHIBIT_STRENGTH,
                        "attract_strength": ATTRACT_STRENGTH},
            "rounds": rounds, "tool_calls": tool_calls,
            "usage_total": {"total_tokens": tokens_of(usages), "cost": cost_of(usages)},
            "checker_verdict": verdict, "checker_exit": exit_code,
            "queen_ledger": queen_ledger}
    TRAJ.mkdir(exist_ok=True)
    outp = TRAJ / f"C-{run_tag}-mimo-v2.5.json"
    outp.write_text(json.dumps(traj, indent=1))
    rc = " | ".join(f"{w['worker']}={len(w['reasoning'])}"
                    for r in rounds for w in r["workers"])
    print(f"task={run_tag} rounds={len(rounds)} tool_calls={tool_calls} "
          f"cost={cost_of(usages):.6f} tokens={tokens_of(usages)} exit={exit_code}", flush=True)
    print(f"verdict: {verdict}", flush=True)
    print(f"trajectory: {outp} tmpdir: {tmp}", flush=True)
    print(f"reasoning_chars: {rc}", flush=True)


def extract_section(content, label):
    m = re.search(r"### SECTION:\s*" + re.escape(label) + r"\b(.*?)"
                  r"(?=### SECTION:|\Z)", content, re.DOTALL | re.I)
    return m.group(1).strip() if m else ""


def majority_first_order(votes):
    if not votes:
        return None
    best, best_n = None, -1
    for v in votes:
        n = votes.count(v)
        if n > best_n:
            best, best_n = v, n
    return best


def main():
    arm, task_id, attempt = sys.argv[1], sys.argv[2], sys.argv[3]
    assert attempt == "attempt-1", "this runner build covers cold attempt-1 only"
    key = load_env_key()
    task_src = EXP / "tasks" / task_id / attempt
    assert (task_src / "TASK.md").exists(), f"missing snapshot {task_src}"
    is_debug = task_id == "F-01"
    if arm == "A" and is_debug:
        run_a_debug(task_id, attempt, key, task_src)
    elif arm == "C" and is_debug:
        run_c_debug(task_id, attempt, key, task_src)
    elif arm == "A" and not is_debug:
        run_a_comp(task_id, attempt, key, task_src, "VERDICT.md")
    elif arm == "C" and not is_debug:
        run_c_comp(task_id, attempt, key, task_src, "VERDICT.md")
    else:
        raise SystemExit(f"unknown arm {arm}")


if __name__ == "__main__":
    main()
