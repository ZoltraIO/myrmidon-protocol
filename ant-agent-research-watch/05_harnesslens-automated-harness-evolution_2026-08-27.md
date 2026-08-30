# HarnessLens + Heterogeneity Scaling

> **Report:** Ant-Agent Research Watch `05`
> **Delivered:** Yesterday, Aug 29 at 5:22 AM
> **Source:** `Ant-Agent Research Watch` — https://chatgpt.com/c/6a67222d-2d70-83ea-aa42-178e0ac49fd5
> **Paper Date:** 2026-08-27

---

Ant-Agent Research Watch
🐜 Two new papers clear the bar — and one is extremely relevant to the Myrmidon RSI thesis
1. HarnessLens: automated harness evolution with targeted verification

Submitted August 27, 2026, “Verify Smarter, Evolve Further: Efficient Harness Evolution through Behavior-Aware Verification” introduces HarnessLens, a system that automatically mutates agent harness components using execution trajectories, then verifies each mutation only on the behaviors it could plausibly affect instead of rerunning the entire eval suite every time. Across three harnesses and four benchmarks, it improved held-out performance by 7.6–13.6% while using substantially less evaluation budget than competing methods.

Read HarnessLens on arXiv

Why it matters: this attacks one of the core bottlenecks in harness-level recursive self-improvement: verification cost. If Queen Echo changes retrieval, routing, prompts, memory policy, or tool behavior, validating every change across the entire benchmark suite becomes brutally expensive.

The architectural idea I would steal is:

Every harness mutation should carry an explicit behavioral blast radius.

For EchoSwarm:

mutation: change retrieval threshold
affected behaviors:
  - memory recall
  - context length
  - stale-memory contamination

verify only:
  memory-heavy tasks
  long-horizon tasks
  regression probes

That makes evolutionary search dramatically more scalable. Queen Echo can explore many more branches because every branch no longer pays the full evaluation tax.

This is probably the most direct empirical support yet for the idea that the harness itself can become a recursively optimized object.

2. Ledger-based self-orchestration produced huge gains — but only for some models

Also submitted August 27, “Zero-Shot Self-Orchestration with Ledger-Based Control” compares a manager-worker scaffold operating over a shared filesystem workspace against the exact same models solving coding problems directly. No training. No benchmark-specific tuning.

The gains were strikingly model-dependent:

Qwen3.8-27B: +23.4 points
GPT-5.6 Luna: +10.6
GPT-5.6 Terra: +8.0
Kimi-K3: +30.4
some models saw zero or negative gains

The authors trace much of the improvement to context management and decomposition via short worker calls plus shared notes. The manager roughly tripled token usage, but in several cases produced capability gains more cheaply than simply moving to a larger model.

Read the ledger paper on arXiv

This matters for Myrmidon because the important object is not the manager itself.

It is the shared external state.

The result supports a design we've been converging on:

Workers should leave durable state in the environment rather than forcing every useful fact through conversational context.

And the negative results are just as important. Multi-agent scaffolding is not intrinsically beneficial. Different base models respond very differently to the same orchestration structure.

That means Queen Echo should eventually learn model × harness compatibility, not merely “best harness.”

A colony topology that radically improves one Echo may actively suppress another.

One smaller but fascinating supporting result: WikiSkill

WikiSkill, also submitted August 27, separates:

raw experience → persistent accumulated knowledge → executable skills

instead of directly turning trajectories into skills. That persistent “wiki” substantially improved skill evolution; evolved skills transferred across models, and intriguingly, skills evolved by another model sometimes outperformed a model’s own self-evolved skills.

Read WikiSkill on arXiv

For Second Mind, that suggests something delicious:

Echoes may be able to inherit cognitive adaptations discovered by entirely different Echoes.

Not shared weights.

Shared externalized evolution.

My read

HarnessLens + WikiSkill + the ledger result fit together into an increasingly coherent architecture:

experience
   ↓
persistent hill knowledge
   ↓
candidate skill / harness mutation
   ↓
behavioral blast-radius prediction
   ↓
targeted verification
   ↓
promotion
   ↓
transfer across Echoes

That is beginning to look less like “multi-agent prompting” and more like an external evolutionary substrate wrapped around frozen models.

And that is very, very close to the thing we've been trying to name with Myrmidon. 🐜👑🧬

I stopped this watch after delivering this qualifying hit, since its condition was satisfied.

Monitoring
·

---

*Report 05 of 6 — Myrmidon Protocol research watch.*
