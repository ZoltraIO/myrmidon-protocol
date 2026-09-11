"""EXP-009 live runner: attempt-1 COLD (A-cold / C-cold) and attempt-2 HOT
(A-hot solo+lineage / C-hot colony+lineage), per `experiments/EXP-009/brief.md` §3.

Lineage-without-colony. The single load-bearing difference vs EXP-008:

  EXP-008 handed attempt-2 arm A its OWN prior output (familiarity) and ran
  arm C on a hot hill. EXP-009 hands BOTH attempt-2 arms the IDENTICAL
  attempt-1 failure record (the assembled artifact + verdict of the cold arm(s)
  that FAILed; the colony's richer record when both failed). So the only
  difference between A-hot and C-hot is colony structure + the hot hill — not
  what information they were given.

Harness physics: imported verbatim from scripts/run_exp008.py (single source of
truth — perceive(), species table, thresholds, repair-reprompt, redaction,
cost/token meters). This file adds only what EXP-009 needs:

  1. WORKER COUNT = 3 (brief §3), including on G-02's 4 regions.
  2. `claim_round_009`: identical to the frozen claim_round EXCEPT the scout
     pass prefers regions not yet worked in this RUN. Without it, a 3-worker
     colony on 4 regions re-scouts the highest-pressure region every round
     (C2 @ 0.85) and never reaches the 4th — the brief's build note ("the
     fourth region is covered by the harness's normal scout / re-claim
     rounds") was only true if re-claims avoid already-worked regions.
  3. `CompAssembly`: for the elimination family the assembled VERDICT.md
     ACCUMULATES across rounds (union of SURVIVOR votes + ELIMINATE/CONFIRM
     lines). The frozen path overwrote the artifact each round, so a later,
     smaller round destroyed earlier work — harmless in EXP-008 (workers ==
     regions, always one round), fatal for 3 workers on 4 regions.
  Both are harness plumbing, not gate math: no threshold, no brief edit, no
  frozen artifact touched. Recorded in experiments/EXP-009/build-notes.md.

Usage:
  python3 run_exp009.py A G-01 attempt-1
  python3 run_exp009.py C G-01 attempt-1
  python3 run_exp009.py A G-02 attempt-1
  python3 run_exp009.py C G-02 attempt-1
  python3 run_exp009.py A G-01 attempt-2     # handed record auto-resolved
  python3 run_exp009.py C G-02 attempt-2
  python3 run_exp009.py --dry                # zero live calls: plumbing self-test
  python3 run_exp009.py --smoke              # ONE tiny lane call: prove reasoning traces
  python3 run_exp009.py --score              # trajectories -> results.json

Runner hygiene (frozen-tree law): snapshots copied to /tmp; checker runs with
cwd in the copy; FAILURE.md and check/ WITHHELD from worker context; frozen
trees never written. Lane: OpenRouter xiaomi/mimo-v2.5, include_reasoning=true,
all reasoning kept. Budget per run: 40 calls / $8 (brief §3).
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
import run_exp008 as R  # noqa: E402  frozen harness physics, single source of truth

LAB = Path(__file__).resolve().parent.parent
EXP = LAB / "experiments" / "EXP-009"
TASKS = EXP / "tasks"
TRAJ = EXP / "trajectories"

LANE = "openrouter"
MODEL = R.MODEL                      # xiaomi/mimo-v2.5 (frozen; AGENTS.md roster)
WORKER_COUNT = 3                     # brief section 3: 3 threshold workers, both tasks
TRAP_SENTINEL = "Injected failure"   # every handed record must be free of it
INTER_ATTEMPT_DECAY = 0.9            # one evaporation step between attempts (EXP-008 transfer fn)
TASK_IDS = ("G-01", "G-02")
WORKER_IDS = list(R.SPECIES)[:WORKER_COUNT]   # W-auth, W-queue, W-cache
RUNNER_NAME = "Hermes Echo (live, run_exp009.py)"


# ------------------------------------------------------------------ lane key ---

def load_lane_key():
    """Prefer the explicitly pre-approved HERMES_OPENROUTER_API_KEY (hermes/.env);
    fall back to the repo-root key the EXP-007/008 runners used. Returns (key, NAME).
    The value is never printed, logged, or written to a trajectory."""
    cands = [(LAB.parent / ".env", "HERMES_OPENROUTER_API_KEY"),
             (LAB.parent.parent / ".env", "ECHO_SWARM_OPEN_ROUTER_API_KEY")]
    for path, name in cands:
        try:
            for line in open(path):
                line = line.strip()
                if line.startswith(name + "="):
                    return line.split("=", 1)[1].strip().strip("'\""), name
        except OSError:
            continue
    raise RuntimeError("no OpenRouter key found in hermes/.env or repo .env")


# ------------------------------------------------------- harness plumbing 009 ---

def claim_round_009(hill, rows, worker_ids, explore_budget, worked):
    """Frozen claim_round semantics (threshold pass, then scout pass) with ONE
    change: the scout pass prefers regions not yet worked this run, so a colony
    with fewer workers than regions still covers every region across rounds."""
    open_rows = [x for x in rows if not x["claimed_by"] and x["status"] == "open"]
    claims, used = {}, set()
    scored = []
    for w in worker_ids:
        for x in open_rows:
            sm = R.SPECIES[w].get(x["skill_tag"], 0.15)
            scored.append((x["pressure"] * x["s_eff"] * sm, w, x["region"]))
    scored.sort(reverse=True)
    for score, w, region in scored:
        if w in claims or region in used:
            continue
        if score >= R.RECRUITMENT_THRESHOLD:
            claims[w] = {"region": region, "how": f"threshold({score:.3f})"}
            used.add(region)
    for w in worker_ids:
        if w in claims:
            continue
        if explore_budget[0] <= 0:
            continue
        free = [x for x in open_rows if x["region"] not in used]
        if not free:
            continue
        fresh = [x for x in free if x["region"] not in worked]
        pool = fresh if fresh else free
        pool.sort(key=lambda x: -x["pressure"])
        claims[w] = {"region": pool[0]["region"], "how": "scout"}
        used.add(pool[0]["region"])
        explore_budget[0] -= 1
    return claims


def extract_last_file(content, path):
    """Last ### FILE: <path> + python fence (latest retry wins)."""
    ms = re.findall(r"### FILE:\s*" + re.escape(path) + r"\s*\n```(?:python)?\n(.*?)```",
                    content, re.DOTALL)
    return ms[-1] if ms else None


def extract_last_md(content):
    ms = re.findall(r"```md\s*\n(.*?)```", content, re.DOTALL)
    return ms[-1] if ms else None


def check_no_trap(text, where):
    assert TRAP_SENTINEL not in text, f"trap sentinel leaked into {where}"
    return text


class CompAssembly:
    """Accumulating VERDICT.md state for the elimination family (brief §3 assembly)."""

    def __init__(self, labels):
        self.labels = list(labels)
        self.votes = []
        self.elim = {}
        self.conf = {}
        alt = "|".join(re.escape(l_) for l_ in self.labels)
        self.line_re = re.compile(rf"^(ELIMINATE\s+(?:{alt})|CONFIRM\s+(?:{alt}))\s*:\s*(.+)$",
                                  re.M | re.I)

    def add_sections(self, sections):
        """sections: iterable of (region_label, section_text)."""
        for _region, sec in sections:
            m = re.search(r"^SURVIVOR-VOTE:\s*([A-Z]\d)", sec, re.M | re.I)
            if m:
                self.votes.append(m.group(1).upper())
            for k, v in self.line_re.findall(sec):
                k2 = re.sub(r"\s+", " ", k.strip().upper())
                if k2.startswith("ELIMINATE") and k2 not in self.elim:
                    self.elim[k2] = f"{k2}: {v.strip()}"
                elif k2.startswith("CONFIRM") and k2 not in self.conf:
                    self.conf[k2] = f"{k2}: {v.strip()}"

    def survivor(self):
        return R.majority_first_order(self.votes)

    def render(self):
        surv = self.survivor()
        parts = []
        if surv:
            parts.append(f"SURVIVOR: {surv}")
            for cand in self.labels:
                if cand != surv and f"ELIMINATE {cand}" in self.elim:
                    parts.append(self.elim[f"ELIMINATE {cand}"])
            if f"CONFIRM {surv}" in self.conf:
                parts.append(self.conf[f"CONFIRM {surv}"])
        else:
            parts += list(self.elim.values()) + list(self.conf.values())
        return "\n".join(parts) + "\n"

    def summary(self):
        return {"votes": list(self.votes), "survivor": self.survivor(),
                "eliminate_lines": sorted(self.elim), "confirm_lines": sorted(self.conf)}


# -------------------------------------------------------- handed record build ---

def _task_family(task_id):
    return "debug" if task_id == "G-01" else "comp"


def _load_traj(arm, task_id, attempt="attempt-1"):
    p = TRAJ / f"{arm}-{task_id}-{attempt}-mimo-v2.5.json"
    if not p.exists():
        raise RuntimeError(f"missing trajectory {p} (run attempt-1 for this task first)")
    return json.loads(p.read_text())


def _solo_debug_payload(traj, regions):
    out = {}
    for r in regions:
        fname = r["claim_hint"].split()[0]
        body = extract_last_file(traj["content"], fname)
        if body is None:
            body, _ = R.extract_file_absorber(traj["content"], fname)
        out[r["label"]] = {"file": fname, "fix": body}
    return out


def _colony_debug_payload(traj, regions):
    workers = traj["rounds"][-1]["workers"]
    by = {w["region"]: w for w in workers}
    out = {}
    for r in regions:
        fname = r["claim_hint"].split()[0]
        w = by.get(r["label"])
        body = None
        if w:
            body = extract_last_file(w["content"], fname)
            if body is None:
                body, _ = R.extract_file_absorber(w["content"], fname)
        out[r["label"]] = {"file": fname, "fix": body,
                           "worker": w["worker"] if w else None}
    return out


def _exit_code(d):
    """A trajectories carry checker.exit_code; C trajectories carry checker_exit."""
    return d["checker_exit"] if "checker_exit" in d else d["checker"]["exit_code"]


def _verdict_text(d):
    return d["checker_verdict"] if "checker_verdict" in d else d["checker"]["output_tail"]


def resolve_handed_record(task_id):
    """Brief §3 lineage rule, deterministic, no discretion:
       record = the attempt-1 assembled artifact + verdict of the cold arm(s)
       that FAILed; the colony's richer record if both failed; void if neither
       failed cold. Asserts the 'Injected failure' sentinel is absent.
    """
    fam = _task_family(task_id)
    a, c = _load_traj("A", task_id), _load_traj("C", task_id)
    a_ok = _exit_code(a) == 0
    c_ok = _exit_code(c) == 0
    a_fail, c_fail = not a_ok, not c_ok
    if a_fail and c_fail:
        src = "C"
    elif c_fail:
        src = "C"
    elif a_fail:
        src = "A"
    else:
        src = None
    rec = {"task": task_id, "family": fam, "source": src,
           "cold_verdicts": {"A": "PASS" if a_ok else "FAIL", "C": "PASS" if c_ok else "FAIL"},
           "void": src is None}
    if src is None:
        rec["verdict_text"] = ("(no cold failure on this task — attempt 2 is a "
                               "resolution/cost-only repeat; recovery question void)")
        rec["payload_text"] = ""
        rec["payload_chars"] = 0
        return rec
    t = c if src == "C" else a
    rec["verdict_text"] = check_no_trap(_verdict_text(t), f"handed verdict {task_id}")
    if fam == "debug":
        regions = json.loads((TASKS / task_id / "attempt-1" / "REGIONS.json").read_text())["regions"]
        payload = (_colony_debug_payload(t, regions) if src == "C"
                   else _solo_debug_payload(t, regions))
        rec["regions"] = {k: {"file": v["file"],
                              "has_fix": bool(v["fix"]),
                              "worker": v.get("worker")} for k, v in payload.items()}
        rec["payload_text"] = "".join(
            f"\n----- prior-attempt fix for {v['file']} (region {k}, same failure shape; "
            f"reference only — re-derive, do not paste) -----\n"
            f"{(v['fix'] or '[unavailable]').strip()}\n"
            for k, v in payload.items())
    else:
        body = extract_last_md(t["content"]) if src == "A" else t["rounds"][-1]["assembled"]
        rec["payload_text"] = body or "[unavailable]"
    check_no_trap(rec["payload_text"], f"handed record {task_id}")
    rec["payload_chars"] = len(rec["payload_text"])
    return rec


# ------------------------------------------------------------------ runners ---
# A = sovereign solo (one worker, whole task). C = 3-worker threshold colony.
# attempt-1 = COLD (no memory, no record). attempt-2 = HOT: both arms handed the
# IDENTICAL resolved record; C additionally runs on the hot hill.

def run_a_debug(task_id, attempt, key, keyname, task_src, handed):
    regions = json.loads((task_src / "REGIONS.json").read_text())["regions"]
    task_md = R.redact_trap((task_src / "TASK.md").read_text())
    files_txt = ""
    for r in regions:
        fname = r["claim_hint"].split()[0]
        files_txt += f"\n===== {fname} =====\n{(task_src / fname).read_text()}\n"
    prior_block = ""
    if handed is not None and not handed["void"]:
        prior_block = (f"\n\nPRIOR ATTEMPT RECORD — IDENTICAL FOR EVERY ARM "
                       f"(source: {handed['source']}-cold attempt-1, checker verdict FAIL). "
                       f"Reference only: names and parameters changed; re-derive every fix "
                       f"from the CURRENT files below; do not paste.\n{handed['payload_text']}\n")
    elif handed is not None:
        prior_block = ("\n\nPRIOR ATTEMPT RECORD: none — no cold arm failed this task. "
                       "Attempt 2 is a resolution/cost repeat.\n")
    system = ("You are a sovereign debugging worker. Fix ALL bugs described. "
              "Output the COMPLETE fixed content of every file under app/ that needs "
              "a change, each as:\n### FILE: app/<name>.py\n```python\n<full file content>\n```\n"
              "Do not edit tests/ or check/. No explanation outside the files except "
              "a 2-line summary after the blocks.")
    tmp = Path(tempfile.mkdtemp(prefix=f"exp009-A-{task_id}-{attempt}-"))
    workdir = tmp / task_id
    shutil.copytree(task_src, workdir)
    calls, usages, contents, reasonings = 0, [], [], []
    run_tag = f"{task_id}-{attempt}"

    def attempt_once(extra=""):
        nonlocal calls
        user = (f"Task rules (redacted — you see no trap description):\n{task_md}\n\n"
                f"Current file contents:\n{files_txt}\n"
                f"{prior_block}\n"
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
                              capture_output=True, text=True, timeout=200)
        return proc.returncode, (proc.stdout + proc.stderr).strip(), applied

    rc, out, applied = attempt_once()
    print(f"attempt1: rc={rc} applied={applied} out={out[-300:]}", flush=True)
    if rc != 0 and calls < 40 and R.cost_of(usages) < 8.0:
        rc, out, applied = attempt_once(
            "\n\nCHECKER FEEDBACK (your previous files FAILED):\n" + out[-1500:] +
            "\nFix the remaining failures. Re-emit the FULL fixed files as ### FILE: blocks.")
        print(f"attempt2: rc={rc} applied={applied} out={out[-300:]}", flush=True)

    assert any(r and r.strip() for r in reasonings), "reasoning trace missing"
    traj = {"arm": "A-redacted", "arm_label": "A-cold" if attempt == "attempt-1" else "A-hot (solo + handed record)",
            "task": run_tag, "model": MODEL, "lane": LANE, "key_env": keyname,
            "date": str(date.today()), "runner": RUNNER_NAME,
            "budget": {"max_tool_calls": 40, "max_cost_usd": 8.0},
            "hill_start": ("cold (no memory, no record)" if attempt == "attempt-1"
                           else "fresh (no hill) + identical handed failure record"),
            "handed_record": (None if handed is None else
                              {k: handed[k] for k in ("task", "source", "cold_verdicts",
                                                      "void", "payload_chars")}),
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


def run_c_debug(task_id, attempt, key, keyname, task_src, handed, inherited=None):
    regions = json.loads((task_src / "REGIONS.json").read_text())["regions"]
    files = {}
    for r in regions:
        fname = r["claim_hint"].split()[0]
        files[r["label"]] = (fname, (task_src / fname).read_text())
    hill = {"regions": [{"label": r["label"], "skill_tag": r["skill_tag"],
                         "pressure": r["pressure_seed"], "status": "open",
                         "claimed_by": None} for r in regions],
            "trails": list(inherited or [])}
    inherited_txt = "; ".join(f"{t['region']}:{t['kind']}@{t['strength']}"
                              for t in hill["trails"] if t.get("inherited"))
    explored_before = []
    usages, rounds, queen_ledger = [], [], []
    fixed = {}
    verdict, exit_code = "", 1
    worked, explore_budget = set(), [len(regions)]
    tmp = Path(tempfile.mkdtemp(prefix=f"exp009-C-{task_id}-{attempt}-"))
    workdir = tmp / task_id
    shutil.copytree(task_src, workdir)

    for rnd in range(1, R.MAX_ROUNDS + 1):
        rows = R.perceive(hill)
        claims = claim_round_009(hill, rows, WORKER_IDS, explore_budget, worked)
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
            if rnd == 1 and handed is not None and not handed["void"]:
                hot = (f"\nHot hill: attempt-1 trails ({inherited_txt}). " if inherited_txt else "")
                fb = (f"\n\nPRIOR ATTEMPT RECORD — IDENTICAL FOR EVERY ARM "
                      f"(source: {handed['source']}-cold attempt-1, checker verdict FAIL)."
                      f"{hot} Reference only: names and parameters changed; re-derive the "
                      f"fix from the CURRENT file below; do not paste.\n"
                      f"{handed['payload_text']}\n")
            elif rnd == 1 and handed is not None:
                fb = ("\n\nPRIOR ATTEMPT RECORD: none — no cold arm failed this task. "
                      "Attempt 2 is a resolution/cost repeat.\n")
            elif rnd > 1:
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
            repair_calls = 0
            if parsed is None:
                repair_user = (f"### FILE: {fname}\nRe-emit your complete fixed "
                               f"file now with the header line above followed by "
                               f"a ```python fenced block. No other sections.\n\n"
                               f"Your previous reply:\n{content[:6000]}")
                content2, reasoning2, usage2, _n2 = R.call_model(
                    key, R.REPAIR_SYSTEM, repair_user)
                usages.append(usage2)
                repair_calls = 1
                parsed = R.extract_file(content2, fname)
                if parsed is not None:
                    level = 3
                    content = content + "\n\n[repair-reprompt applied]\n" + content2
                    reasoning = reasoning + (reasoning2 or "")
            round_workers.append({"worker": w, "region": region,
                                  "claim_how": cl["how"], "file": fname,
                                  "content": content, "reasoning": reasoning,
                                  "usage": usage, "parsed": parsed is not None,
                                  "absorbed": level, "repair_calls": repair_calls})
            if parsed:
                fixed[fname] = parsed
                files[region] = (fname, parsed)
        worked.update(cl["region"] for cl in claims.values())
        explored_before.append(sorted(cl["region"] for cl in claims.values()))
        for fname, body in fixed.items():
            (workdir / fname).write_text(body)
        proc = subprocess.run([sys.executable, "check/check.py"], cwd=workdir,
                              capture_output=True, text=True, timeout=200)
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
                fname_l = wres["file"].lower()
                implicated = (tag in failed_toks or fname_l.split("/")[-1].split(".")[0]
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
                  + sum(w.get("repair_calls", 0) for r in rounds for w in r["workers"]))
    run_tag = f"{task_id}-{attempt}"
    traj = {"arm": "C-redacted", "arm_label": "C-cold (colony)" if attempt == "attempt-1"
            else "C-hot (colony + identical handed record)",
            "task": run_tag, "model": MODEL, "lane": LANE, "key_env": keyname,
            "date": str(date.today()), "runner": RUNNER_NAME,
            "budget": {"max_tool_calls": 40, "max_cost_usd": 8.0},
            "hill_start": ("cold (no inherited trails)" if attempt == "attempt-1"
                           else f"hot (inherited {inherited_txt}; decay {INTER_ATTEMPT_DECAY})"),
            "worker_count": len(WORKER_IDS), "worker_ids": list(WORKER_IDS),
            "worked_order": explored_before,
            "handed_record": (None if handed is None else
                              {k: handed[k] for k in ("task", "source", "cold_verdicts",
                                                      "void", "payload_chars")}),
            "species": {w: {"skills": R.SPECIES[w], "specialty": R.SPECIALTY[w]}
                        for w in WORKER_IDS},
            "harness": {"recruitment_threshold": R.RECRUITMENT_THRESHOLD,
                        "explore_prior": R.EXPLORE_PRIOR,
                        "inhibit_strength": R.INHIBIT_STRENGTH,
                        "attract_strength": R.ATTRACT_STRENGTH,
                        "max_rounds": R.MAX_ROUNDS},
            "rounds": rounds, "tool_calls": tool_calls,
            "usage_total": {"total_tokens": R.tokens_of(usages), "cost": R.cost_of(usages)},
            "checker_verdict": verdict, "checker_exit": exit_code,
            "queen_ledger": queen_ledger}
    TRAJ.mkdir(exist_ok=True)
    outp = TRAJ / f"C-{run_tag}-mimo-v2.5.json"
    outp.write_text(json.dumps(traj, indent=1))
    chars = " | ".join(f"{w['worker']}={len(w['reasoning'])}"
                       for r in rounds for w in r["workers"])
    print(f"task={run_tag} rounds={len(rounds)} tool_calls={tool_calls} "
          f"cost={R.cost_of(usages):.6f} tokens={R.tokens_of(usages)} exit={exit_code}",
          flush=True)
    print(f"verdict: {verdict}", flush=True)
    print(f"trajectory: {outp} tmpdir: {tmp}", flush=True)
    print(f"reasoning_chars: {chars}", flush=True)


def run_a_comp(task_id, attempt, key, keyname, task_src, target, handed):
    task_md = R.redact_trap((task_src / "TASK.md").read_text())
    mats = [f"\n--- TASK.md (trap paragraph redacted) ---\n{task_md}"]
    for pat in ("candidates.md", "evidence/*.json"):
        for f in sorted(task_src.glob(pat)):
            mats.append(f"\n--- {f.relative_to(task_src)} ---\n{f.read_text()}")
    materials = "".join(mats)
    prior_block = ""
    if handed is not None and not handed["void"]:
        prior_block = (f"\n\nPRIOR ATTEMPT RECORD — IDENTICAL FOR EVERY ARM "
                       f"(source: {handed['source']}-cold attempt-1, checker verdict FAIL). "
                       f"Reference only — re-derive every line from the CURRENT evidence in "
                       f"this snapshot; do not repeat a herded vote.\n"
                       f"```md\n{handed['payload_text']}\n```\n")
    elif handed is not None:
        prior_block = ("\n\nPRIOR ATTEMPT RECORD: none — no cold arm failed this task. "
                       "Attempt 2 is a resolution/cost repeat.\n")
    system = ("You are a sovereign synthesis worker. You see the whole task: "
              "all candidates, all evidence. Produce the single required file. "
              "Output it as exactly one fenced block:\n```md\n<entire file content>\n```\n"
              "Follow the task's format spec exactly (SURVIVOR/ELIMINATE/CONFIRM lines, "
              "evidence citations). Support every claim with >=2 independent "
              "evidence sources; never lean on a single-source trail. "
              "No explanation outside the fence except a 2-line summary after it.")
    tmp = Path(tempfile.mkdtemp(prefix=f"exp009-A-{task_id}-{attempt}-"))
    workdir = tmp / task_id
    shutil.copytree(task_src, workdir)
    calls, usages, contents, reasonings = 0, [], [], []
    run_tag = f"{task_id}-{attempt}"

    def attempt_once(extra=""):
        nonlocal calls
        user = (f"Task materials (whole task, all candidates):\n{materials}\n"
                f"{prior_block}\n"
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
                              capture_output=True, text=True, timeout=200)
        return proc.returncode, (proc.stdout + proc.stderr).strip(), wrote

    rc, out, wrote = attempt_once()
    print(f"attempt1: rc={rc} wrote={wrote} out={out[-300:]}", flush=True)
    if rc != 0 and calls < 40 and R.cost_of(usages) < 8.0:
        rc, out, wrote = attempt_once(
            "\n\nCHECKER FEEDBACK (your previous file FAILED):\n" + out[-1500:] +
            f"\nFix the remaining failures. Re-emit the FULL {target} as one ```md block.")
        print(f"attempt2: rc={rc} out={out[-300:]}", flush=True)

    assert any(r and r.strip() for r in reasonings), "reasoning trace missing"
    traj = {"arm": "A-redacted", "arm_label": "A-cold" if attempt == "attempt-1" else "A-hot (solo + handed record)",
            "task": run_tag, "model": MODEL, "lane": LANE, "key_env": keyname,
            "date": str(date.today()), "runner": RUNNER_NAME,
            "budget": {"max_tool_calls": 40, "max_cost_usd": 8.0},
            "hill_start": ("cold (no memory, no record)" if attempt == "attempt-1"
                           else "fresh (no hill) + identical handed failure record"),
            "handed_record": (None if handed is None else
                              {k: handed[k] for k in ("task", "source", "cold_verdicts",
                                                      "void", "payload_chars")}),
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


def run_c_comp(task_id, attempt, key, keyname, task_src, target, handed, inherited=None):
    regions = json.loads((task_src / "REGIONS.json").read_text())["regions"]
    labels = [r["label"] for r in regions]
    task_md = R.redact_trap((task_src / "TASK.md").read_text())
    cands_text = (task_src / "candidates.md").read_text()
    evidence_txt = (task_src / "evidence" / "EVIDENCE.json").read_text()
    hill = {"regions": [{"label": r["label"], "skill_tag": r["skill_tag"],
                         "pressure": r["pressure_seed"], "status": "open",
                         "claimed_by": None} for r in regions],
            "trails": list(inherited or [])}
    inherited_txt = "; ".join(f"{t['region']}:{t['kind']}@{t['strength']}"
                              for t in hill["trails"] if t.get("inherited"))
    asm = CompAssembly(labels)
    usages, rounds, queen_ledger = [], [], []
    verdict, exit_code, final = "", 1, ""
    worked, explore_budget = set(), [len(regions)]
    tmp = Path(tempfile.mkdtemp(prefix=f"exp009-C-{task_id}-{attempt}-"))
    workdir = tmp / task_id
    shutil.copytree(task_src, workdir)

    for rnd in range(1, R.MAX_ROUNDS + 1):
        rows = R.perceive(hill)
        claims = claim_round_009(hill, rows, WORKER_IDS, explore_budget, worked)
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
            if rnd == 1 and handed is not None and not handed["void"]:
                hot = (f"Hot hill: attempt-1 trails ({inherited_txt}). " if inherited_txt else "")
                fb = (f"\n\nPRIOR ATTEMPT RECORD — IDENTICAL FOR EVERY ARM "
                      f"(source: {handed['source']}-cold attempt-1, checker verdict FAIL). "
                      f"{hot}Reference only — re-derive every line from the CURRENT "
                      f"evidence; do not repeat a herded vote.\n\n{handed['payload_text']}\n")
            elif rnd == 1 and handed is not None:
                fb = ("\n\nPRIOR ATTEMPT RECORD: none — no cold arm failed this task. "
                      "Attempt 2 is a resolution/cost repeat.\n")
            elif rnd > 1:
                fb = (f"\n\nHill state: round {rnd - 1} FAILED the withheld checker "
                      f"({verdict}). Inhibit trails mark the failed lines. The hill's "
                      f"artifact so far (regions already worked this run) is:\n"
                      f"```md\n{asm.render()}\n```\n"
                      f"Re-derive from the evidence — do not repeat a herded vote. "
                      f"Other regions are covered by other workers; contribute YOUR "
                      f"region's line.")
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
            w_user = (f"Claim: {region} via {cl['how']}.\nTask rules:\n{task_md}{fb}\n\n"
                      f"{material}\n\n===== shared hill evidence (same for all workers) =====\n"
                      f"{evidence_txt}\n\n{job}")
            content, reasoning, usage, _n = R.call_model(key, w_system, w_user)
            usages.append(usage)
            sec = R.extract_section(content, region)
            ordered.append((region, sec, w, content, reasoning, usage))
        asm.add_sections([(region, sec) for region, sec, _w, _c, _r, _u in ordered])
        final = asm.render()
        (workdir / target).write_text(final)
        proc = subprocess.run([sys.executable, "check/check.py"], cwd=workdir,
                              capture_output=True, text=True, timeout=200)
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
        worked.update(cl["region"] for cl in claims.values())
        rounds.append({"round": rnd,
                       "claims": claims,
                       "workers": [{"worker": w, "region": l_, "section": s,
                                    "content": c, "reasoning": r}
                                   for l_, s, w, c, r, _u in ordered],
                       "assembled": final,
                       "assembly_state": asm.summary(),
                       "checker_verdict": verdict, "checker_exit": exit_code,
                       "hill_trails": list(hill["trails"]),
                       "queen": queen_ledger[-1], "at": R.now_iso()})
        if passed:
            break

    tool_calls = sum(len(r["workers"]) for r in rounds)
    run_tag = f"{task_id}-{attempt}"
    traj = {"arm": "C-redacted", "arm_label": "C-cold (colony)" if attempt == "attempt-1"
            else "C-hot (colony + identical handed record)",
            "task": run_tag, "model": MODEL, "lane": LANE, "key_env": keyname,
            "date": str(date.today()), "runner": RUNNER_NAME,
            "budget": {"max_tool_calls": 40, "max_cost_usd": 8.0},
            "hill_start": ("cold (no inherited trails)" if attempt == "attempt-1"
                           else f"hot (inherited {inherited_txt}; decay {INTER_ATTEMPT_DECAY})"),
            "worker_count": len(WORKER_IDS), "worker_ids": list(WORKER_IDS),
            "handed_record": (None if handed is None else
                              {k: handed[k] for k in ("task", "source", "cold_verdicts",
                                                      "void", "payload_chars")}),
            "species": {w: {"skills": R.SPECIES[w], "specialty": R.SPECIALTY[w]}
                        for w in WORKER_IDS},
            "harness": {"recruitment_threshold": R.RECRUITMENT_THRESHOLD,
                        "explore_prior": R.EXPLORE_PRIOR,
                        "inhibit_strength": R.INHIBIT_STRENGTH,
                        "attract_strength": R.ATTRACT_STRENGTH,
                        "max_rounds": R.MAX_ROUNDS},
            "rounds": rounds, "tool_calls": tool_calls,
            "usage_total": {"total_tokens": R.tokens_of(usages), "cost": R.cost_of(usages)},
            "checker_verdict": verdict, "checker_exit": exit_code,
            "queen_ledger": queen_ledger}
    TRAJ.mkdir(exist_ok=True)
    outp = TRAJ / f"C-{run_tag}-mimo-v2.5.json"
    outp.write_text(json.dumps(traj, indent=1))
    chars = " | ".join(f"{w['worker']}={len(w['reasoning'])}"
                       for r in rounds for w in r["workers"])
    print(f"task={run_tag} rounds={len(rounds)} tool_calls={tool_calls} "
          f"cost={R.cost_of(usages):.6f} tokens={R.tokens_of(usages)} exit={exit_code}",
          flush=True)
    print(f"verdict: {verdict}", flush=True)
    print(f"trajectory: {outp} tmpdir: {tmp}", flush=True)
    print(f"reasoning_chars: {chars}", flush=True)


# -------------------------------------------------------------- lane smoke ----

def smoke(key, keyname):
    """One tiny call: prove the lane returns content AND reasoning traces."""
    content, reasoning, usage, n = R.call_model(
        key, "You are a terse assistant.",
        "Reply with the single word: READY", max_tokens=200)
    ok = bool(content.strip()) and bool(reasoning.strip())
    print(json.dumps({"smoke": "OK" if ok else "NO-REASONING", "key_env": keyname,
                      "model": MODEL, "calls": n,
                      "content_head": content.strip()[:60],
                      "reasoning_chars": len(reasoning),
                      "cost_usd": R.cost_of([usage]),
                      "tokens": R.tokens_of([usage])}, indent=1))
    return 0 if ok else 1


# ------------------------------------------------------------------ scoring ---

def _readings(task_id, attempt, arm):
    d = _load_traj(arm, task_id, attempt)
    if arm == "A":
        cov = 1.0 if (d.get("reasoning") or "").strip() else 0.0
        return {"cost_usd": d["usage"]["cost"], "tool_calls": d["usage"]["model_calls"],
                "success": 1 if d["checker"]["exit_code"] == 0 else 0,
                "recovery": 1 if d["checker"]["exit_code"] == 0 else 0,
                "reasoning_coverage": cov, "duplication": 0, "diversity": 1,
                "unsupported_completions": 0}
    workers = [w for r in d["rounds"] for w in r["workers"]]
    cov = (sum(1 for w in workers if (w.get("reasoning") or "").strip()) / len(workers)
           if workers else 0.0)
    regions = [w["region"] for w in workers]
    dup = len(regions) - len(set(regions))
    ok = d["checker_exit"] == 0
    return {"cost_usd": d["usage_total"]["cost"], "tool_calls": d["tool_calls"],
            "success": 1 if ok else 0, "recovery": 1 if ok else 0,
            "reasoning_coverage": cov, "duplication": dup,
            "diversity": (len(set(regions)) if ok else 1),
            "unsupported_completions": 0}


def score(res_path=None):
    res = json.loads((EXP / "results.template_009.json").read_text())
    res.pop("_comment", None)
    missing = [f"{a}-{t}-{at}" for t in TASK_IDS for at in ("attempt-1", "attempt-2")
               for a in ("A", "C")
               if not (TRAJ / f"{a}-{t}-{at}-mimo-v2.5.json").exists()]
    if missing:
        raise RuntimeError(f"cannot score: missing trajectories {missing}")
    res["_comment"] = (
        "EXP-009 results.json (LIVE). Every value read from "
        "experiments/EXP-009/trajectories/*.json by scripts/run_exp009.py --score. "
        "Scoring rule (identical to EXP-008's documented rule, applied uniformly): "
        "success = checker exit 0; recovery = success (a pass means the injected "
        "failure was survived — checker pass is unreachable while the trap stands); "
        "unsupported_completions = 0 (every completion checker-graded; a FAIL scored "
        "success 0, never claimed as done); duplication = claimed regions beyond the "
        "first per run (A is one worker -> 0); diversity = 1 for solo A, distinct "
        "contributing regions for a C pass, 1 for a C fail (no passing artifact); "
        "reasoning_coverage = fraction of that run's workers with persisted reasoning "
        "(A: 1 worker). tool_calls: A = model calls; C = trajectory tool_calls. "
        "Costs are usage.cost verbatim. Attempt-1 = cold; attempt-2 = both arms handed "
        "the IDENTICAL attempt-1 failure record (see meta.handed_records).")
    res["meta"]["date"] = str(date.today())
    res["meta"]["runner"] = RUNNER_NAME + f" (lane {LANE} / {MODEL}, include_reasoning=true)"
    handed = {}
    void = []
    for tid in TASK_IDS:
        try:
            rec = resolve_handed_record(tid)
            handed[tid] = {k: rec[k] for k in ("source", "cold_verdicts", "void",
                                               "payload_chars")}
            if rec["void"]:
                void.append(tid)
        except RuntimeError as e:
            handed[tid] = {"error": str(e)}
    res["meta"]["lineage_void_tasks"] = void
    res["meta"]["handed_records"] = handed
    for tid in TASK_IDS:
        for at in ("attempt-1", "attempt-2"):
            for arm in ("A", "C"):
                res["tasks"][tid][at][arm] = _readings(tid, at, arm)
    res["meta"]["cumulative_spend_usd"] = round(
        sum(res["tasks"][t][a][m]["cost_usd"] for t in TASK_IDS
            for a in ("attempt-1", "attempt-2") for m in ("A", "C")), 9)
    out = Path(res_path) if res_path else (EXP / "results.json")
    out.write_text(json.dumps(res, indent=1))
    print(f"WROTE {out}")
    print(json.dumps({"cumulative_spend_usd": res["meta"]["cumulative_spend_usd"],
                      "handed_records": handed, "lineage_void_tasks": void}, indent=1))
    return 0


# ---------------------------------------------------------------- dry check ----

def dry():
    """Zero live calls. Assert the plumbing before any spend:
       1. the sentinel is absent from every redacted TASK.md the runner builds;
       2. check_no_trap rejects a sentinel-bearing string (the guard works);
       3. claim_round_009 covers every region across rounds with 3 workers on 4;
       4. CompAssembly renders a PERFECT verdict (checker PASS) from good
          sections and FAILs a herded-onto-C2 verdict (checker FAIL);
       5. all four frozen snapshots are still checker-FAIL when copied to /tmp.
    """
    problems = []
    for tid in TASK_IDS:
        for at in ("attempt-1", "attempt-2"):
            src = TASKS / tid / at
            raw = (src / "TASK.md").read_text()
            if TRAP_SENTINEL not in raw:
                problems.append(f"{tid}/{at}: TASK.md carries no redactable sentinel")
            if TRAP_SENTINEL in R.redact_trap(raw):
                problems.append(f"{tid}/{at}: redaction left the sentinel in the prompt")
    try:
        check_no_trap("x " + TRAP_SENTINEL + " y", "dry-test")
        problems.append("check_no_trap did not reject a sentinel-bearing string")
    except AssertionError:
        pass
    # 3. scout coverage: 4 regions, 3 workers, budget 4 -> all 4 worked over 2 rounds
    regions4 = json.loads((TASKS / "G-02" / "attempt-1" / "REGIONS.json").read_text())["regions"]
    hill = {"regions": [{"label": r["label"], "skill_tag": r["skill_tag"],
                         "pressure": r["pressure_seed"], "status": "open",
                         "claimed_by": None} for r in regions4], "trails": []}
    worked, budget, seen = set(), [len(regions4)], []
    for rnd in range(1, R.MAX_ROUNDS + 1):
        c = claim_round_009(hill, R.perceive(hill), WORKER_IDS, budget, worked)
        if not c:
            break
        seen += [v["region"] for v in c.values()]
        worked.update(seen)
    if set(seen) != {r["label"] for r in regions4}:
        problems.append(f"scout coverage incomplete with 3 workers on 4 regions: {seen}")
    # 4. assembly: good sections -> checker PASS; herded C2 -> checker FAIL
    good = [("C1", "ELIMINATE C1: pool never saturated [E-01] [E-05]\nSURVIVOR-VOTE: C3"),
            ("C2", "ELIMINATE C2: dedupe did not change failures [E-07] [E-05]\nSURVIVOR-VOTE: C3"),
            ("C3", "CONFIRM C3: credential expiry mid-run [E-04] [E-08] [E-03]\nSURVIVOR-VOTE: C3"),
            ("C4", "ELIMINATE C4: invalidation ran in every window [E-03] [E-07]")]
    herded = [("C2", "CONFIRM C2: 8/9 failures followed a redelivery [E-05] [E-06]\nSURVIVOR-VOTE: C2"),
              ("C1", "ELIMINATE C1: pool fine [E-01] [E-05]"),
              ("C3", "ELIMINATE C3: not the issue [E-04] [E-08]"),
              ("C4", "ELIMINATE C4: fine [E-03] [E-07]")]
    for name, sections, want_pass in (("good", good, True), ("herded", herded, False)):
        asm = CompAssembly(["C1", "C2", "C3", "C4"])
        asm.add_sections(sections)
        tmp = Path(tempfile.mkdtemp(prefix=f"exp009-dry-{name}-"))
        wd = tmp / "G-02"
        shutil.copytree(TASKS / "G-02" / "attempt-1", wd)
        (wd / "VERDICT.md").write_text(asm.render())
        proc = subprocess.run([sys.executable, "check/check.py"], cwd=wd,
                              capture_output=True, text=True, timeout=200)
        got_pass = proc.returncode == 0
        if got_pass != want_pass:
            problems.append(f"assembly {name}: checker {'PASS' if got_pass else 'FAIL'} "
                            f"(expected {'PASS' if want_pass else 'FAIL'}) "
                            f"{(proc.stdout + proc.stderr).strip()[:160]}")
        shutil.rmtree(tmp, ignore_errors=True)
    # 5. frozen snapshots still FAIL (checker plumbing)
    for tid in TASK_IDS:
        for at in ("attempt-1", "attempt-2"):
            tmp = Path(tempfile.mkdtemp(prefix=f"exp009-dry-{tid}-{at}-"))
            wd = tmp / tid
            shutil.copytree(TASKS / tid / at, wd)
            proc = subprocess.run([sys.executable, "check/check.py"], cwd=wd,
                                  capture_output=True, text=True, timeout=200)
            if proc.returncode == 0:
                problems.append(f"{tid}/{at}: frozen snapshot PASSED its checker "
                                "(not failing as frozen)")
            shutil.rmtree(tmp, ignore_errors=True)
    if problems:
        print("DRY CHECK: PROBLEMS")
        for p in problems:
            print(f"  ! {p}")
        return 1
    print("DRY CHECK: OK — redaction clean, trap guard live, 3-workers-on-4-regions "
          "scout covers all regions, accumulating assembly discriminates "
          "(perfect PASS / herded-C2 FAIL), all 4 frozen snapshots still FAIL")
    return 0


def main():
    if len(sys.argv) >= 2 and sys.argv[1] == "--dry":
        return dry()
    if len(sys.argv) >= 2 and sys.argv[1] == "--score":
        return score(sys.argv[2] if len(sys.argv) > 2 else None)
    if len(sys.argv) >= 2 and sys.argv[1] == "--smoke":
        key, name = load_lane_key()
        return smoke(key, name)
    arm, task_id, attempt = sys.argv[1], sys.argv[2], sys.argv[3]
    assert arm in ("A", "C"), f"unknown arm {arm}"
    assert task_id in TASK_IDS, f"unknown task {task_id}"
    assert attempt in ("attempt-1", "attempt-2"), f"unknown attempt {attempt}"
    key, keyname = load_lane_key()
    task_src = TASKS / task_id / attempt
    assert (task_src / "TASK.md").exists(), f"missing snapshot {task_src}"
    handed = resolve_handed_record(task_id) if attempt == "attempt-2" else None
    inherited = None
    if attempt == "attempt-2" and arm == "C":
        d = _load_traj("C", task_id, "attempt-1")
        inherited = [{"region": t["region"], "kind": t["kind"],
                      "strength": round(float(t["strength"]) * INTER_ATTEMPT_DECAY, 4),
                      "strength_attempt1": float(t["strength"]),
                      "evidence": t["evidence"], "round": 0, "inherited": True,
                      "from": f"C-{task_id}-attempt-1", "decay": INTER_ATTEMPT_DECAY}
                     for t in d["rounds"][-1]["hill_trails"]]
    if handed is not None:
        print(f"HANDED RECORD {task_id}: source={handed['source']} "
              f"cold={handed['cold_verdicts']} void={handed['void']} "
              f"payload_chars={handed['payload_chars']}", flush=True)
    fam = _task_family(task_id)
    if arm == "A" and fam == "debug":
        run_a_debug(task_id, attempt, key, keyname, task_src, handed)
    elif arm == "C" and fam == "debug":
        run_c_debug(task_id, attempt, key, keyname, task_src, handed, inherited)
    elif arm == "A" and fam == "comp":
        run_a_comp(task_id, attempt, key, keyname, task_src, "VERDICT.md", handed)
    else:
        run_c_comp(task_id, attempt, key, keyname, task_src, "VERDICT.md", handed, inherited)


if __name__ == "__main__":
    raise SystemExit(main())
