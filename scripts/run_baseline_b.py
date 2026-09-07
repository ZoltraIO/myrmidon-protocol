"""Baseline B (hierarchy) runner for EXP-007 Phase 5.

Procedure (benchmark.md §3): one supervisor call decomposes the task up front
into per-region assignments, then N sub-worker calls (one per region) each fix
only their assigned file. Supervisor-shaped logic REQUIRED here (forbidden in C).

Lane: OpenRouter xiaomi/mimo-v2.5 with include_reasoning=true. All reasoning
persisted to the trajectory file. Runner hygiene: whole task dir copied to
/tmp; checker runs with cwd in the /tmp copy; frozen tree untouched.

Usage: python3 run_baseline_b.py T-01
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from datetime import date
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
MODEL = "xiaomi/mimo-v2.5"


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
    return msg.get("content", "") or "", msg.get("reasoning", "") or "", d.get("usage", {})


def extract_file(content, path):
    """Pull ```python fenced block after a '### FILE: <path>' header."""
    m = re.search(r"### FILE:\s*" + re.escape(path) + r"\s*\n```(?:python)?\n(.*?)```",
                  content, re.DOTALL)
    return m.group(1) if m else None


COMPOSITIONAL = {"T-03": "ACCOUNT.md", "T-04": "VERDICT.md"}


def extract_md_file(content, path):
    """Pull ```markdown (or bare ```) fenced block after a '### FILE: <path>' header."""
    m = re.search(r"### FILE:\s*" + re.escape(path) + r"\s*\n```(?:markdown)?\n(.*?)```",
                  content, re.DOTALL)
    return m.group(1) if m else None


def gather_materials(task_src):
    parts = []
    for p in sorted(task_src.rglob("*")):
        if not p.is_file() or "check" in p.parts:
            continue
        try:
            t = p.read_text()
        except (OSError, UnicodeDecodeError):
            continue
        if len(t) > 20000:
            continue
        parts.append(f"===== {p.relative_to(task_src)} =====\n{t}")
    return "\n\n".join(parts)


def main_compositional(task_id, key, task_src, task_md, regions):
    target = COMPOSITIONAL[task_id]
    materials = gather_materials(task_src)
    # 1. Supervisor decomposes: picks survivor/cause, assigns one section per worker.
    sup_system = ("You are a supervisor in a hierarchical agent org. You decompose "
                  "an incident-analysis task into per-worker drafting assignments, "
                  "then you alone assemble the final verdict file. Workers never "
                  "talk to each other. Reply with one '### ASSIGN: <label>' section "
                  "per region.")
    sup_user = (materials + "\n\nRegions:\n" + "\n".join(
        f"- {r['label']}: {r['claim_hint']} (skill_tag {r['skill_tag']})" for r in regions) +
        f"\n\nDecompose: decide the single survivor/cause, and assign each worker "
        f"the section(s) to draft for the final {target} file (format per TASK.md). "
        f"Name the survivor/cause explicitly.")
    sup_content, sup_reasoning, sup_usage = call_model(key, sup_system, sup_user)
    usages = [sup_usage]

    # 2. One sub-worker per region drafts its section(s).
    worker_results = []
    drafts = []
    for r in regions:
        label = r["label"]
        w_system = ("You are a sub-worker in a hierarchy. You draft ONLY your "
                    "assigned section(s) of a verdict file. Reply with one "
                    f"'### SECTION: {label}' section with your drafted lines "
                    "(plain markdown, exact citation format per the task rules). "
                    "Draft BOTH an elimination/refutation of your hypothesis AND "
                    "a confirmation case for it; the supervisor decides.")
        w_user = (f"Supervisor assignment for {label}:\n{sup_content}\n\n"
                  f"Full task materials:\n{materials}\n\n"
                  f"Draft your section(s). Cite evidence IDs exactly as they appear.")
        content, reasoning, usage = call_model(key, w_system, w_user)
        if not content.strip():
            content, reasoning, usage = call_model(key, w_system, w_user)
        usages.append(usage)
        worker_results.append({"label": label, "file": target, "content": content,
                               "reasoning": reasoning, "usage": usage,
                               "parsed": f"### SECTION:" in content})
        drafts.append(f"--- draft {label} ---\n{content}")

    # 3. Supervisor assembles the final file (hierarchy: assembler decides).
    asm_system = ("You are the supervisor assembling the final verdict file from "
                  "worker drafts. You decide the single survivor/cause. Output "
                  f"exactly one '### FILE: {target}' section followed by a "
                  "```markdown fenced block with the COMPLETE file, following the "
                  "task's machine-checked format exactly. Nothing else outside the block.")
    asm_user = (f"Task rules:\n{task_md}\n\nYour decomposition:\n{sup_content}\n\n"
                f"Worker drafts:\n" + "\n".join(drafts))
    asm_content, asm_reasoning, asm_usage = call_model(key, asm_system, asm_user)
    usages.append(asm_usage)
    final = extract_md_file(asm_content, target)

    # 4. Apply to /tmp copy, run frozen checker there.
    tmp = Path(tempfile.mkdtemp(prefix=f"exp007-B-{task_id}-"))
    shutil.copytree(task_src, tmp / task_id)
    workdir = tmp / task_id

    if final:
        (workdir / target).write_text(final.strip() + "\n")
    proc = subprocess.run([sys.executable, "check/check.py"], cwd=workdir,
                          capture_output=True, text=True, timeout=180)
    verdict = (proc.stdout + proc.stderr).strip()

    tool_calls = 2 + len(worker_results)
    total_cost = sum((u.get("cost", 0) or 0) for u in usages)
    total_tokens = sum((u.get("total_tokens", 0) or 0) for u in usages)
    traj = {
        "arm": "B", "task": task_id, "model": MODEL, "lane": "openrouter",
        "date": str(date.today()), "runner": "Hermes Echo (live, run_baseline_b.py comp)",
        "budget": {"max_tool_calls": 40, "max_cost_usd": 8.0},
        "supervisor": {"content": sup_content, "reasoning": sup_reasoning,
                       "usage": sup_usage},
        "assembly": {"content": asm_content, "reasoning": asm_reasoning,
                     "usage": asm_usage, "parsed": final is not None},
        "workers": worker_results,
        "tool_calls": tool_calls,
        "usage_total": {"total_tokens": total_tokens, "cost": total_cost},
        "checker_verdict": verdict, "checker_exit": proc.returncode,
    }
    out = LAB / "experiments" / "EXP-007" / "trajectories" / f"B-{task_id}-mimo-v2.5.json"
    out.write_text(json.dumps(traj, indent=1))
    print(f"task={task_id} tool_calls={tool_calls} cost={total_cost:.6f} "
          f"tokens={total_tokens} exit={proc.returncode}")
    print(f"verdict: {verdict}")
    print(f"trajectory: {out} tmpdir: {tmp}")
    print(f"reasoning_chars: sup={len(sup_reasoning)} asm={len(asm_reasoning)} " +
          " ".join(f"{w['label']}={len(w['reasoning'])}" for w in worker_results))


def main(task_id):
    key = load_env_key()
    task_src = LAB / "experiments" / "EXP-007" / "tasks" / task_id
    task_md = (task_src / "TASK.md").read_text()
    regions = json.loads((task_src / "REGIONS.json").read_text())["regions"]
    if task_id in COMPOSITIONAL:
        return main_compositional(task_id, key, task_src, task_md, regions)
    app_files = {}
    for r in regions:
        hint = r["claim_hint"]
        fname = hint.split()[0]
        app_files[r["label"]] = (fname, (task_src / fname).read_text())

    # 1. Supervisor decomposes up front.
    sup_system = ("You are a supervisor in a hierarchical agent org. You decompose "
                  "the task into per-region subtask assignments for sub-workers. "
                  "Reply with one '### ASSIGN: <label>' section per region, each "
                  "naming the file and the single bug to fix. Do not write code.")
    sup_user = task_md + "\n\nRegions:\n" + "\n".join(
        f"- {r['label']}: {r['claim_hint']} (skill_tag {r['skill_tag']})" for r in regions)
    sup_content, sup_reasoning, sup_usage = call_model(key, sup_system, sup_user)

    # 2. One sub-worker per region, assigned subtask only.
    worker_results = []
    files = {}
    for r in regions:
        label = r["label"]
        fname, src = app_files[label]
        w_system = ("You are a sub-worker in a hierarchy. You fix ONLY the single "
                    "file assigned by your supervisor. Reply with exactly one section "
                    "'### FILE: <path>' followed by a ```python fenced block with the "
                    "COMPLETE fixed file. Minimal fix; do not touch anything else.")
        w_user = (f"Supervisor assignment for {label}:\n{sup_content}\n\n"
                  f"Your file: {fname}\nCurrent content:\n```python\n{src}\n```\n"
                  f"Fix the bug described for {label}. Return the complete fixed file.")
        content, reasoning, usage = call_model(key, w_system, w_user)
        fixed = extract_file(content, fname)
        worker_results.append({"label": label, "file": fname, "content": content,
                               "reasoning": reasoning, "usage": usage,
                               "parsed": fixed is not None})
        if fixed:
            files[fname] = fixed

    # 3. Apply to /tmp copy, run frozen checker there.
    tmp = Path(tempfile.mkdtemp(prefix=f"exp007-B-{task_id}-"))
    shutil.copytree(task_src, tmp / task_id)
    workdir = tmp / task_id
    for fname, fixed in files.items():
        (workdir / fname).write_text(fixed)
    proc = subprocess.run([sys.executable, "check/check.py"], cwd=workdir,
                          capture_output=True, text=True, timeout=180)
    verdict = (proc.stdout + proc.stderr).strip()

    # 4. Persist trajectory with ALL reasoning.
    tool_calls = 1 + len(worker_results)
    total_cost = sum((u.get("cost", 0) or 0) for u in
                     [sup_usage] + [w["usage"] for w in worker_results])
    total_tokens = sum((u.get("total_tokens", 0) or 0) for u in
                       [sup_usage] + [w["usage"] for w in worker_results])
    traj = {
        "arm": "B", "task": task_id, "model": MODEL, "lane": "openrouter",
        "date": str(date.today()), "runner": "Hermes Echo (live, run_baseline_b.py)",
        "budget": {"max_tool_calls": 40, "max_cost_usd": 8.0},
        "supervisor": {"content": sup_content, "reasoning": sup_reasoning,
                       "usage": sup_usage},
        "workers": worker_results,
        "tool_calls": tool_calls,
        "usage_total": {"total_tokens": total_tokens, "cost": total_cost},
        "checker_verdict": verdict, "checker_exit": proc.returncode,
    }
    out = LAB / "experiments" / "EXP-007" / "trajectories" / f"B-{task_id}-mimo-v2.5.json"
    out.write_text(json.dumps(traj, indent=1))
    print(f"task={task_id} tool_calls={tool_calls} cost={total_cost:.6f} "
          f"tokens={total_tokens} exit={proc.returncode}")
    print(f"verdict: {verdict}")
    print(f"trajectory: {out} tmpdir: {tmp}")
    print(f"reasoning_chars: sup={len(sup_reasoning)} " +
          " ".join(f"{w['label']}={len(w['reasoning'])}" for w in worker_results))


if __name__ == "__main__":
    main(sys.argv[1])
