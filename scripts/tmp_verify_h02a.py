import json
import re

d = json.load(open("experiments/EXP-007/trajectories/A-H-02-mimo-v2.5.json"))
assert d["reasoning"].strip(), "reasoning missing"
print("reasoning_chars:", len(d["reasoning"]), "calls:",
      d["usage"]["model_calls"], "cost:", round(d["usage"]["cost"], 6))
last = d["content"].split("===== NEXT ATTEMPT =====")[-1]
m = re.search(r"```md\s*\n(.*?)```", last, re.DOTALL)
assert m, "no md fence in last attempt"
open("/tmp/h02A_verify/ACCOUNT.md", "w").write(m.group(1))
print("wrote ACCOUNT.md from trajectory,", len(m.group(1)), "chars")
