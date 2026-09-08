"""H-01 Baseline A (sovereign) runner. One worker, whole task, full TASK.md
(incl. injected-failure paragraph, same as open-set A runs). /tmp copy only.
Usage: python3 run_holdout_a.py H-01 /tmp/h01A1 A-H-01-mimo-v2.5.json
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

SYSTEM = ("You are a sovereign debugging worker. Fix ALL bugs described. "
          "Output the COMPLETE fixed content of every file under app/ that needs "
          "a change, each as:\n### FILE: app/<name>.py\n```python\n<full file content>\n```\n"
          "Do not edit tests/ or check/. No explanation outside the files except "
          "a 2-line summary after the blocks.")

USER_TMPL = ("Task (you see the whole task, all regions):\n{TASK}\n\n"
             "Current file contents:\n{FILES}\n\n"
             "Fix every bug. Emit each fixed file as ### FILE: <path> + python fence.")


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


def extract_files(content):
    out = {}
    for m in re.finditer(r"### FILE:\s*(\S+)\s*\n```(?:python)?\n(.*?)```",
                         content, re.DOTALL):
        out[m.group(1)] = m.group(2)
    return out


def run_checker(workdir):
    proc = subprocess.run([sys.executable, "check/check.py"], cwd=workdir,
                          capture_output=True, text=True, timeout=180)
    return proc.returncode, (proc.stdout + proc.stderr).strip()[-1500:]


def main():
    tid, workdir, traj_name = sys.argv[1], Path(sys.argv[2]), sys.argv[3]
    src = HOLDOUT / tid
    task_md = (src / "TASK.md").read_text()
    app_files = {}
    for f in sorted((src / "app").glob("*.py")):
        app_files[f"app/{f.name}"] = f.read_text()
    files_txt = "".join(f"\n--- {p} ---\n{c}" for p, c in app_files.items())

    key = load_key()
    calls, total_cost, total_tokens = 0, 0.0, 0
    contents, reasonings = [], []

    def attempt(extra_feedback=""):
        nonlocal calls, total_cost, total_tokens
        user = USER_TMPL.format(TASK=task_md, FILES=files_txt) + extra_feedback
        content, reasoning, usage, n = call_model(key, SYSTEM, user)
        calls += n
        total_cost += float(usage.get("cost", 0) or 0)
        total_tokens += int(usage.get("total_tokens", 0) or 0)
        contents.append(content)
        reasonings.append(reasoning)
        fixed = extract_files(content)
        for p, c in fixed.items():
            (workdir / p).write_text(c)
        return run_checker(str(workdir)), fixed

    (rc, out), fixed = attempt()
    print(f"attempt1: rc={rc} files={sorted(fixed)} out={out[-300:]}")
    if rc != 0 and calls < 40 and total_cost < 8.0:
        (rc, out), fixed = attempt(
            "\n\nCHECKER FEEDBACK (your previous fix FAILED):\n" + out +
            "\nFix the remaining failures. Re-emit ALL app files as ### FILE blocks.")
        print(f"attempt2: rc={rc} out={out[-300:]}")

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
