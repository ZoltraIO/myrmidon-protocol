"""Baseline A (sovereign) runner for compositional tasks (T-03/T-04/H-02 family).

One worker, whole task, full TASK.md + all reports/candidates + evidence.
Emits the single graded file (ACCOUNT.md / VERDICT.md) as one ```md fence.
Checker + one feedback retry inside 40-call/$8 budget. /tmp copy only —
never run with workdir inside a frozen or sealed tree.

Usage: python3 run_compositional_a.py H-02 /tmp/h02A_run2 A-H-02-mimo-v2.5.json
"""
import json
import re
import subprocess
import sys
import urllib.request
from datetime import date
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
MODEL = "xiaomi/mimo-v2.5"
HOLDOUT = Path("/Users/calebkotz/.hermes/myrmidon-holdout/EXP-007")
TARGET = {"T-03": "ACCOUNT.md", "T-04": "VERDICT.md", "H-02": "ACCOUNT.md"}

SYSTEM = ("You are a sovereign synthesis worker. You see the whole task: "
          "all reports, all evidence. Produce the single required file. "
          "Output it as exactly one fenced block:\n```md\n<entire file content>\n```\n"
          "Follow the task's format spec exactly (CAUSE/CLAIM/REFUTES lines, "
          "evidence citations). Support every claim with >=2 independent "
          "evidence sources; never lean on a single-source trail. "
          "No explanation outside the fence except a 2-line summary after it.")


def load_key():
    for env in (LAB.parent.parent / ".env", LAB.parent / ".env"):
        try:
            for line in open(env):
                line = line.strip()
                if line.startswith("ECHO_SWARM_OPEN_ROUTER_API_KEY="):
                    return line.split("=", 1)[1].strip().strip("'\"")
        except OSError:
            continue
    raise RuntimeError("OpenRouter key not found")


def call_model(key, system, user, max_tokens=6000):
    body = json.dumps({"model": MODEL,
                       "messages": [{"role": "system", "content": system},
                                    {"role": "user", "content": user}],
                       "include_reasoning": True,
                       "max_tokens": max_tokens}).encode()
    req = urllib.request.Request(
        OPENROUTER_URL, data=body,
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as resp:
        d = json.load(resp)
    msg = d["choices"][0]["message"]
    content = msg.get("content", "") or ""
    if not content.strip():
        with urllib.request.urlopen(req, timeout=300) as resp2:
            d2 = json.load(resp2)
        msg2 = d2["choices"][0]["message"]
        return (msg2.get("content", "") or "", msg2.get("reasoning", "") or "",
                d2.get("usage", {}), 2)
    return content, msg.get("reasoning", "") or "", d.get("usage", {}), 1


def extract_md(content):
    m = re.search(r"```md\s*\n(.*?)```", content, re.DOTALL)
    if m:
        return m.group(1)
    m = re.search(r"### FILE:\s*(\S+)\s*\n```(?:\w+)?\n(.*?)```", content, re.DOTALL)
    if m:
        return m.group(2)
    return None


def run_checker(workdir):
    proc = subprocess.run([sys.executable, "check/check.py"], cwd=workdir,
                          capture_output=True, text=True, timeout=180)
    return proc.returncode, (proc.stdout + proc.stderr).strip()[-1500:]


def main():
    tid, workdir, traj_name = sys.argv[1], Path(sys.argv[2]), sys.argv[3]
    assert "tmp" in str(workdir), "workdir must be a /tmp copy (runner hygiene)"
    src = HOLDOUT / tid if tid.startswith("H-") else LAB / "experiments" / "EXP-007" / "tasks" / tid
    task_md = (src / "TASK.md").read_text()
    mats = [f"\n--- TASK.md ---\n{task_md}"]
    for pat in ("reports/*.md", "candidates.md", "evidence/*.json"):
        for f in sorted(src.glob(pat)):
            mats.append(f"\n--- {f.relative_to(src)} ---\n{f.read_text()}")
    materials = "".join(mats)
    target = TARGET[tid]

    key = load_key()
    calls, total_cost, total_tokens = 0, 0.0, 0
    contents, reasonings = [], []

    def attempt(extra_feedback=""):
        nonlocal calls, total_cost, total_tokens
        user = (f"Task materials (whole task, all regions):\n{materials}\n\n"
                f"Write the file {target} now, as one ```md fenced block."
                + extra_feedback)
        content, reasoning, usage, n = call_model(key, SYSTEM, user)
        calls += n
        total_cost += float(usage.get("cost", 0) or 0)
        total_tokens += int(usage.get("total_tokens", 0) or 0)
        contents.append(content)
        reasonings.append(reasoning)
        body = extract_md(content)
        wrote = False
        if body is not None:
            (workdir / target).write_text(body)
            wrote = True
        return run_checker(str(workdir)), wrote

    (rc, out), wrote = attempt()
    print(f"attempt1: rc={rc} wrote={wrote} out={out[-300:]}")
    if rc != 0 and calls < 40 and total_cost < 8.0:
        (rc, out), wrote = attempt(
            "\n\nCHECKER FEEDBACK (your previous file FAILED):\n" + out +
            f"\nFix the remaining failures. Re-emit the FULL {target} as one ```md block.")
        print(f"attempt2: rc={rc} out={out[-300:]}")

    assert any(r and r.strip() for r in reasonings), "reasoning trace missing — lane violates traces rule"
    traj = {"arm": "A", "task": tid, "model": MODEL, "lane": "openrouter",
            "date": str(date.today()), "runner": "Hermes Echo (live)",
            "budget": {"max_tool_calls": 40, "max_cost_usd": 8.0},
            "usage": {"total_tokens": total_tokens, "cost": total_cost,
                      "model_calls": calls},
            "reasoning": "\n\n===== NEXT ATTEMPT =====\n\n".join(reasonings),
            "content": "\n\n===== NEXT ATTEMPT =====\n\n".join(contents),
            "checker": {"exit_code": rc, "output_tail": out[-500:]}}
    (LAB / "experiments" / "EXP-007" / "trajectories" / traj_name).write_text(
        json.dumps(traj, indent=1))
    print(f"SAVED {traj_name} calls={calls} cost={total_cost:.6f} "
          f"tokens={total_tokens} rc={rc} reasoning_chars={sum(map(len, reasonings))}")


main()
