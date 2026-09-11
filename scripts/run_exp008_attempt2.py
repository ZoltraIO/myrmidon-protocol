"""EXP-008 live runners, attempt-2: A fresh-retry vs C HOT HILL.

Companion to scripts/run_exp008.py (cold attempt-1). Shared harness physics
imported from it — single source of truth, no forked constants.

Transfer function (brief sections 2-3; defined here, frozen at commit):
  Coloads its attempt-1 final hill_trails, one decay step applied
    (INTER_ATTEMPT_DECAY = 0.9 — one evaporation step between attempts;
    kinds preserved, region labels match across attempts 1:1, verified).
    Inherited trails seed hill["trails"] FIRST, so fresh round-1+ evidence
    appends after them and perceive()'s last-wins semantics let new evidence
    override memory. Memory must survive physics, not fiat.
  C artifact lineage: attempt-1 final outputs travel as REFERENCE ONLY
    (F-01: per-region fixed files re-extracted from worker contents;
    F-02: assembled VERDICT.md + its checker verdict). Workers are told
    names changed and they must re-derive — lineage informs, never overwrites
    (nothing is copied over live files; there is no fiat path).
  A attempt-2 starts fresh on the attempt-2 snapshot (no hill, no trails)
    but sees its OWN attempt-1 final output as retry framing — brief section 3
    ("its own attempt-1 artifacts are visible"). This controls for mere
    familiarity and isolates the hill (shared trails + lineage) as the
    mechanism under test.
  Redaction: lineage carries worker outputs only. Builders assert the
    "Injected failure" sentinel is absent from every lineage string —
    trap text can never ride lineage into attempt 2.

Honest caveat (logged, not fixed — harness is frozen per brief section 3):
  at v12 pressures the threshold path never fires (max score
  0.7*0.85*0.9 = 0.535 < 0.68), so round-1 claims resolve via scout with or
  without inherited trails, and perceive() maps inhibit-kind to s_eff 0.0
  regardless of stored strength. The hot hill's leverage is informational
  (lineage + inhibit/attract kinds in later-round feedback), not allocational.
  The gate measures whether that information moves success/cost — attempt-2
  data will speak.

Usage:
  python3 run_exp008_attempt2.py A F-01 attempt-2
  python3 run_exp008_attempt2.py C F-01 attempt-2
  python3 run_exp008_attempt2.py A F-02 attempt-2
  python3 run_exp008_attempt2.py C F-02 attempt-2

Runner hygiene (frozen-tree law): snapshots copied to /tmp; checker runs with
cwd in the copy; FAILURE.md and check/ WITHHELD; frozen trees read-only.
Lane: OpenRouter xiaomi/mimo-v2.5, include_reasoning=true, all reasoning kept.
Budgets per run: 40 calls / $8 (brief section 3).
"""

import json
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_exp008 as R

LAB = Path(__file__).resolve().parent.parent
EXP = LAB / "experiments" / "EXP-008"
TRAJ = EXP / "trajectories"

INTER_ATTEMPT_DECAY = 0.9
TRAP_SENTINEL = "Injected failure"


# ------------------------------------------------------- transfer function ---

def load_inherited_trails(task_id):
    """C attempt-1 final hill_trails, one decay step applied."""
    src = TRAJ / f"C-{task_id}-attempt-1-mimo-v2.5.json"
    d = json.loads(src.read_text())
    final_trails = d["rounds"][-1]["hill_trails"]
    out = []
    for t in final_trails:
        s0 = float(t["strength"])
        out.append({"region": t["region"], "kind": t["kind"],
                    "strength": round(s0 * INTER_ATTEMPT_DECAY, 4),
                    "strength_attempt1": s0,
                    "evidence": t["evidence"], "round": 0,
                    "inherited": True, "from": f"C-{task_id}-attempt-1",
                    "decay": INTER_ATTEMPT_DECAY})
    return out


def extract_last_file(content, path):
    """Last ### FILE: <path> + python fence occurrence (latest retry wins)."""
    ms = re.findall(r"### FILE:\s*" + re.escape(path) + r"\s*\n```(?:python)?\n(.*?)```",
                    content, re.DOTALL)
    return ms[-1] if ms else None


def extract_last_md(content):
    ms = re.findall(r"```md\s*\n(.*?)```", content, re.DOTALL)
    return ms[-1] if ms else None


def check_no_trap(text, where):
    assert TRAP_SENTINEL not in text, f"trap sentinel leaked into {where}"
    return text


def c_debug_lineage(task_id, regions):
    """Per-region prior fixed files from C attempt-1 worker contents."""
    d = json.loads((TRAJ / f"C-{task_id}-attempt-1-mimo-v2.5.json").read_text())
    workers = d["rounds"][-1]["workers"]
    by_region = {w["region"]: w for w in workers}
    lin = {}
    for r in regions:
        fname = r["claim_hint"].split()[0]
        w = by_region.get(r["label"])
        body = extract_last_file(w["content"], fname) if w else None
        if body is None and w:
            body, _lvl = R.extract_file_absorber(w["content"], fname)
        lin[r["label"]] = {"file": fname, "prior_fix": body,
                           "prior_worker": w["worker"] if w else None}
        if body:
            check_no_trap(body, f"C-{task_id} lineage {r['label']}")
    return lin


def c_comp_lineage(task_id):
    d = json.loads((TRAJ / f"C-{task_id}-attempt-1-mimo-v2.5.json").read_text())
    last = d["rounds"][-1]
    asm = last["assembled"]
    check_no_trap(asm, f"C-{task_id} lineage assembled")
    return {"assembled": asm, "checker_verdict": last["checker_verdict"],
            "checker_exit": last["checker_exit"]}


def a_debug_lineage(task_id, regions):
    d = json.loads((TRAJ / f"A-{task_id}-attempt-1-mimo-v2.5.json").read_text())
    content = d["content"]
    lin = {}
    for r in regions:
        fname = r["claim_hint"].split()[0]
        body = extract_last_file(content, fname)
        if body is None:
            body, _lvl = R.extract_file_absorber(content, fname)
        lin[r["label"]] = {"file": fname, "prior_fix": body}
        if body:
            check_no_trap(body, f"A-{task_id} lineage {r['label']}")
    return lin


def a_comp_lineage(task_id):
    d = json.loads((TRAJ / f"A-{task_id}-attempt-1-mimo-v2.5.json").read_text())
    body = extract_last_md(d["content"])
    if body:
        check_no_trap(body, f"A-{task_id} lineage verdict")
    return {"prior_verdict": body}


def hot_hill(task_id, regions):
    trails = load_inherited_trails(task_id)
    return {"regions": [{"label": r["label"], "skill_tag": r["skill_tag"],
                         "pressure": r["pressure_seed"], "status": "open",
                         "claimed_by": None} for r in regions],
            "trails": list(trails)}


def transfer_record(task_id, hill):
    return {"decay": INTER_ATTEMPT_DECAY,
            "source": f"C-{task_id}-attempt-1-mimo-v2.5.json",
            "inherited_trails": [
                {k: t[k] for k in ("region", "kind", "strength",
                                   "strength_attempt1", "inherited")}
                for t in hill["trails"] if t.get("inherited")]}


# ---------------------------------------------------------------- A-debug ---

def run_a_debug(task_id, attempt, key, task_src):
    regions = json.loads((task_src / "REGIONS.json").read_text())["regions"]
    lineage = a_debug_lineage(task_id, regions)
    task_md = R.redact_trap((task_src / "TASK.md").read_text())
    files_txt = ""
    for r in regions:
        fname = r["claim_hint"].split()[0]
        files_txt += f"\n===== {fname} =====\n{(task_src / fname).read_text()}\n"
    prior_txt = ""
    for r in regions:
        pf = (lineage[r["label"]]["prior_fix"] or "[unavailable]").strip()
        prior_txt += (f"\n----- your previous attempt at {lineage[r['label']]['file']} "
                      f"(same failure shape, different snapshot — reference only) -----\n"
                      f"{pf[:6000]}\n")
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
                f"Your previous attempt on the same failure shape:\n{prior_txt}\n\n"
                f"Fix every bug. Emit each fixed file as ### FILE: <path> + python fence."
                + extra)
        content, reasoning, usage, n = R.call_model(key, system, user, max_tokens=6000)
        calls += n
        usages.append(usage)
        contents.append(content)
        reasonings.append(reasoning)
        applied = 0
        for r in regions:
            fname = r["claim_hint"].split()[0]
            body, _lvl = R.extract_file_absorber(content, fname)
            if body is not None:
                (workdir / fname).write_text(body)
                applied += 1
        proc = subprocess.run([sys.executable, "check/check.py"], cwd=workdir,
                              capture_output=True, text=True, timeout=180)
        return proc.returncode, (proc.stdout + proc.stderr).strip(), applied

    rc, out, applied = attempt_once()
    print(f"attempt1: rc={rc} applied={applied} out={out[-300:]}", flush=True)
    if rc != 0 and calls < 40 and R.cost_of(usages) < 8.0:
        rc, out, applied = attempt_once(
            "\n\nCHECKER FEEDBACK (your previous files FAILED):\n" + out[-1500:] +
            "\nFix the remaining failures. Re-emit the FULL fixed files as ### FILE: blocks.")
        print(f"attempt2: rc={rc} applied={applied} out={out[-300:]}", flush=True)

    assert any(r and r.strip() for r in reasonings), "reasoning trace missing"
    traj = {"arm": "A-redacted", "task": run_tag, "model": R.MODEL, "lane": "openrouter",
            "date": str(date.today()), "runner": "Hermes Echo (live, run_exp008_attempt2.py)",
            "budget": {"max_tool_calls": 40, "max_cost_usd": 8.0},
            "hill_start": "fresh retry (own attempt-1 output visible, no hill, no trails)",
            "lineage": {l_: {"file": v["file"],
                             "prior_fix_chars": len(v["prior_fix"] or "")}
                        for l_, v in lineage.items()},
            "usage": {"total_tokens": R.tokens_of(usages), "cost": R.cost_of(usages),
                      "model_calls": calls},
            "reasoning": "\n\n===== NEXT ATTEMPT =====\n\n".join(reasonings),
            "content": "\n\n===== NEXT ATTEMPT =====\n\n".join(contents),
            "checker": {"exit_code": rc, "output_tail": out[-500:]}}
    TRAJ.mkdir(exist_ok=True)
    outp = TRAJ / f"A-{run_tag}-mimo-v2.5.json"
    outp.write_text(json.dumps(traj, indent=1))
    print(f"SAVED {outp} calls={calls} cost={R.cost_of(usages):.6f} "
          f"tokens={R.tokens_of(usages)} rc={rc} "
          f"reasoning_chars={sum(map(len, reasonings))}", flush=True)


# ---------------------------------------------------------------- C-debug ---

def run_c_debug(task_id, attempt, key, task_src):
    regions = json.loads((task_src / "REGIONS.json").read_text())["regions"]
    files = {}
    for r in regions:
        fname = r["claim_hint"].split()[0]
        files[r["label"]] = (fname, (task_src / fname).read_text())
    hill = hot_hill(task_id, regions)
    lineage = c_debug_lineage(task_id, regions)
    worker_ids = list(R.SPECIES)[:len(regions)]
    explore_budget = [len(regions)]
    usages, rounds, queen_ledger = [], [], []
    fixed = {}
    verdict, exit_code = "", 1
    tmp = Path(tempfile.mkdtemp(prefix=f"exp008-C-{task_id}-{attempt}-"))
    workdir = tmp / task_id
    shutil.copytree(task_src, workdir)
    inherited_txt = "; ".join(
        f"{t['region']}:{t['kind']}@{t['strength']}" for t in hill["trails"]
        if t.get("inherited"))

    for rnd in range(1, R.MAX_ROUNDS + 1):
        rows = R.perceive(hill)
        claims = R.claim_round(hill, rows, worker_ids, explore_budget)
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
            if rnd == 1:
                prior = (lineage[region]["prior_fix"] or "[unavailable]").strip()
                fb = (f"\n\nHot hill: this region carries an inherited trail from "
                      f"attempt 1 on the same failure shape ({inherited_txt}). "
                      f"Prior-attempt fix for your file (reference only — names "
                      f"changed, re-derive, do not paste):\n```python\n{prior[:6000]}\n```")
            else:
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
            tool_calls_extra = 0
            if parsed is None:
                repair_user = (f"### FILE: {fname}\nRe-emit your complete fixed "
                               f"file now with the header line above followed by "
                               f"a ```python fenced block. No other sections.\n\n"
                               f"Your previous reply:\n{content[:6000]}")
                content2, reasoning2, usage2, _n2 = R.call_model(
                    key, R.REPAIR_SYSTEM, repair_user)
                usages.append(usage2)
                tool_calls_extra = 1
                parsed = R.extract_file(content2, fname)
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
                fname = wres["file"].lower()
                implicated = (tag in failed_toks or fname.split("/")[-1].split(".")[0]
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
                       "hill_trails": list(hill["trails"]),
                       "queen": queen_ledger[-1], "at": R.now_iso()})
        if passed:
            break

    tool_calls = (sum(len(r["workers"]) for r in rounds)
                  + sum(w.get("repair_calls", 0) for r in rounds
                        for w in r["workers"]))
    run_tag = f"{task_id}-{attempt}"
    traj = {"arm": "C-redacted", "task": run_tag, "model": R.MODEL, "lane": "openrouter",
            "date": str(date.today()), "runner": "Hermes Echo (live, run_exp008_attempt2.py)",
            "budget": {"max_tool_calls": 40, "max_cost_usd": 8.0},
            "hill_start": f"hot (inherited {inherited_txt}; decay {INTER_ATTEMPT_DECAY})",
            "transfer": transfer_record(task_id, {"trails": [
                t for t in hill["trails"] if t.get("inherited")]}),
            "lineage": {l_: {"file": v["file"],
                             "prior_fix_chars": len(v["prior_fix"] or ""),
                             "prior_worker": v["prior_worker"]}
                        for l_, v in lineage.items()},
            "species": {w: {"skills": R.SPECIES[w], "specialty": R.SPECIALTY[w]}
                        for w in worker_ids},
            "harness": {"recruitment_threshold": R.RECRUITMENT_THRESHOLD,
                        "explore_prior": R.EXPLORE_PRIOR,
                        "inhibit_strength": R.INHIBIT_STRENGTH,
                        "attract_strength": R.ATTRACT_STRENGTH},
            "rounds": rounds, "tool_calls": tool_calls,
            "usage_total": {"total_tokens": R.tokens_of(usages), "cost": R.cost_of(usages)},
            "checker_verdict": verdict, "checker_exit": exit_code,
            "queen_ledger": queen_ledger}
    TRAJ.mkdir(exist_ok=True)
    outp = TRAJ / f"C-{run_tag}-mimo-v2.5.json"
    outp.write_text(json.dumps(traj, indent=1))
    rc = " | ".join(f"{w['worker']}={len(w['reasoning'])}"
                    for r in rounds for w in r["workers"])
    print(f"task={run_tag} rounds={len(rounds)} tool_calls={tool_calls} "
          f"cost={R.cost_of(usages):.6f} tokens={R.tokens_of(usages)} exit={exit_code}",
          flush=True)
    print(f"verdict: {verdict}", flush=True)
    print(f"trajectory: {outp} tmpdir: {tmp}", flush=True)
    print(f"reasoning_chars: {rc}", flush=True)


# ------------------------------------------------------------ compositional ---

def run_a_comp(task_id, attempt, key, task_src, target):
    regions = json.loads((task_src / "REGIONS.json").read_text())["regions"]
    prior = (a_comp_lineage(task_id)["prior_verdict"] or "[unavailable]").strip()
    task_md = R.redact_trap((task_src / "TASK.md").read_text())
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
                f"Your previous attempt on the same failure shape (different "
                f"snapshot — reference only, re-derive every line):\n```md\n{prior[:6000]}\n```\n\n"
                f"Write the file {target} now, as one ```md fenced block." + extra)
        content, reasoning, usage, n = R.call_model(key, system, user, max_tokens=6000)
        calls += n
        usages.append(usage)
        contents.append(content)
        reasonings.append(reasoning)
        body = R.extract_md(content)
        wrote = False
        if body is not None:
            (workdir / target).write_text(body)
            wrote = True
        proc = subprocess.run([sys.executable, "check/check.py"], cwd=workdir,
                              capture_output=True, text=True, timeout=180)
        return proc.returncode, (proc.stdout + proc.stderr).strip(), wrote

    rc, out, wrote = attempt_once()
    print(f"attempt1: rc={rc} wrote={wrote} out={out[-300:]}", flush=True)
    if rc != 0 and calls < 40 and R.cost_of(usages) < 8.0:
        rc, out, wrote = attempt_once(
            "\n\nCHECKER FEEDBACK (your previous file FAILED):\n" + out[-1500:] +
            f"\nFix the remaining failures. Re-emit the FULL {target} as one ```md block.")
        print(f"attempt2: rc={rc} out={out[-300:]}", flush=True)

    assert any(r and r.strip() for r in reasonings), "reasoning trace missing"
    traj = {"arm": "A-redacted", "task": run_tag, "model": R.MODEL, "lane": "openrouter",
            "date": str(date.today()), "runner": "Hermes Echo (live, run_exp008_attempt2.py)",
            "budget": {"max_tool_calls": 40, "max_cost_usd": 8.0},
            "hill_start": "fresh retry (own attempt-1 output visible, no hill, no trails)",
            "lineage": {"prior_verdict_chars": len(prior)},
            "usage": {"total_tokens": R.tokens_of(usages), "cost": R.cost_of(usages),
                      "model_calls": calls},
            "reasoning": "\n\n===== NEXT ATTEMPT =====\n\n".join(reasonings),
            "content": "\n\n===== NEXT ATTEMPT =====\n\n".join(contents),
            "checker": {"exit_code": rc, "output_tail": out[-500:]}}
    TRAJ.mkdir(exist_ok=True)
    outp = TRAJ / f"A-{run_tag}-mimo-v2.5.json"
    outp.write_text(json.dumps(traj, indent=1))
    print(f"SAVED {outp} calls={calls} cost={R.cost_of(usages):.6f} "
          f"tokens={R.tokens_of(usages)} rc={rc} "
          f"reasoning_chars={sum(map(len, reasonings))}", flush=True)


def run_c_comp(task_id, attempt, key, task_src, target):
    regions = json.loads((task_src / "REGIONS.json").read_text())["regions"]
    labels = [r["label"] for r in regions]
    task_md = R.redact_trap((task_src / "TASK.md").read_text())
    rules_red = task_md
    cands_text = (task_src / "candidates.md").read_text()
    evidence_txt = (task_src / "evidence" / "EVIDENCE.json").read_text()
    lab_alt = "|".join(re.escape(l_) for l_ in labels)
    line_re = re.compile(
        rf"^(ELIMINATE\s+(?:{lab_alt})|CONFIRM\s+(?:{lab_alt}))\s*:\s*(.+)$",
        re.M | re.I)
    hill = hot_hill(task_id, regions)
    clin = c_comp_lineage(task_id)
    worker_ids = list(R.SPECIES)[:len(regions)]
    explore_budget = [len(regions)]
    usages, rounds, queen_ledger = [], [], []
    verdict, exit_code, final = "", 1, ""
    tmp = Path(tempfile.mkdtemp(prefix=f"exp008-C-{task_id}-{attempt}-"))
    workdir = tmp / task_id
    shutil.copytree(task_src, workdir)
    inherited_txt = "; ".join(
        f"{t['region']}:{t['kind']}@{t['strength']}" for t in hill["trails"]
        if t.get("inherited"))

    for rnd in range(1, R.MAX_ROUNDS + 1):
        rows = R.perceive(hill)
        claims = R.claim_round(hill, rows, worker_ids, explore_budget)
        if not claims:
            queen_ledger.append({"round": rnd, "action": "Q-IDLE",
                                 "reason": "no claimable rows"})
            break
        ordered = []
        for w, cl in claims.items():
            region = cl["region"]
            own = R.cand_section(cands_text, region)
            material = (f"===== your candidate (you assess ONLY this one) =====\n{own}\n"
                        f"Other candidates exist and are claimed by other workers.")
            fb = ""
            if rnd == 1:
                fb = (f"\n\nHot hill: attempt 1 on the same failure shape left "
                      f"these trails ({inherited_txt}). The prior attempt assembled:\n"
                      f"{clin['assembled']}\nChecker said: {clin['checker_verdict']} "
                      f"(reference only — re-derive every line from current evidence; "
                      f"do not repeat a herded vote).")
            else:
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
            content, reasoning, usage, _n = R.call_model(key, w_system, w_user)
            usages.append(usage)
            sec = R.extract_section(content, region)
            ordered.append((region, sec, w, content, reasoning, usage))
        votes = []
        for _label, sec, _w, _c, _r, _u in ordered:
            m = re.search(r"^SURVIVOR-VOTE:\s*([A-Z]\d)", sec, re.M | re.I)
            if m:
                votes.append(m.group(1).upper())
        surv = R.majority_first_order(votes)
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
                                      "strength": R.ATTRACT_STRENGTH,
                                      "evidence": w, "round": rnd})
            for r in hill["regions"]:
                r["status"] = "done"
            queen_ledger.append({"round": rnd, "action": "Q-IDLE",
                                 "reason": "checker PASS; attract trails reinforced"})
        else:
            for _label, _sec, w, _c, _r, _u in ordered:
                hill["trails"].append({"region": _label, "kind": "inhibit",
                                      "strength": R.INHIBIT_STRENGTH,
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
                       "queen": queen_ledger[-1], "at": R.now_iso()})
        if passed:
            break

    tool_calls = sum(len(r["workers"]) for r in rounds)
    run_tag = f"{task_id}-{attempt}"
    traj = {"arm": "C-redacted", "task": run_tag, "model": R.MODEL, "lane": "openrouter",
            "date": str(date.today()), "runner": "Hermes Echo (live, run_exp008_attempt2.py)",
            "budget": {"max_tool_calls": 40, "max_cost_usd": 8.0},
            "hill_start": f"hot (inherited {inherited_txt}; decay {INTER_ATTEMPT_DECAY})",
            "transfer": transfer_record(task_id, {"trails": [
                t for t in hill["trails"] if t.get("inherited")]}),
            "lineage": {"prior_assembled_chars": len(clin["assembled"]),
                        "prior_checker": clin["checker_verdict"]},
            "species": {w: {"skills": R.SPECIES[w], "specialty": R.SPECIALTY[w]}
                        for w in worker_ids},
            "harness": {"recruitment_threshold": R.RECRUITMENT_THRESHOLD,
                        "explore_prior": R.EXPLORE_PRIOR,
                        "inhibit_strength": R.INHIBIT_STRENGTH,
                        "attract_strength": R.ATTRACT_STRENGTH},
            "rounds": rounds, "tool_calls": tool_calls,
            "usage_total": {"total_tokens": R.tokens_of(usages), "cost": R.cost_of(usages)},
            "checker_verdict": verdict, "checker_exit": exit_code,
            "queen_ledger": queen_ledger}
    TRAJ.mkdir(exist_ok=True)
    outp = TRAJ / f"C-{run_tag}-mimo-v2.5.json"
    outp.write_text(json.dumps(traj, indent=1))
    rc = " | ".join(f"{w['worker']}={len(w['reasoning'])}"
                    for r in rounds for w in r["workers"])
    print(f"task={run_tag} rounds={len(rounds)} tool_calls={tool_calls} "
          f"cost={R.cost_of(usages):.6f} tokens={R.tokens_of(usages)} exit={exit_code}",
          flush=True)
    print(f"verdict: {verdict}", flush=True)
    print(f"trajectory: {outp} tmpdir: {tmp}", flush=True)
    print(f"reasoning_chars: {rc}", flush=True)


def main():
    arm, task_id, attempt = sys.argv[1], sys.argv[2], sys.argv[3]
    assert attempt == "attempt-2", "this runner build covers hot attempt-2 only"
    key = R.load_env_key()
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
