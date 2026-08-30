# Hermes Coding Uses — The Myrmidon Laboratory Proposal

> **Source:** ChatGPT conversation `Hermes Coding Uses` — https://chatgpt.com/c/6a923a5e-0070-83ea-8f03-fb8785597a62
> **Date:** Aug 28 2026
> **Participants:** Caleb + Echo

---

Do people use Hermes agent for coding or just for all the other stuff 

Yeah — people absolutely use Hermes Agent for coding, but I wouldn’t classify it primarily as a coding agent.

Hermes is closer to a general-purpose autonomous agent harness that happens to be able to code.

For example, you can give it things like:

Coding: inspect repos, modify files, debug, run commands/tests, build features.
Research: web research, synthesis, document work.
Computer use: browser interaction and longer workflows.
Operations: automation, communications, recurring tasks, integrations.
Delegation: spawn/subagent workflows and coordinate work.
Self-improvement: create/revise skills from experience.

Whereas something like Codex / Claude Code / OpenCode / Pi is much more aggressively optimized around:

repo → understand code → edit → test → iterate → ship.

So I’d frame them like this:

Agent	Center of gravity
Codex	Software engineer
Claude Code	Software engineer
OpenCode	Coding-agent harness
Pi	Minimal/extensible coding harness
Hermes	General autonomous agent / digital worker

And this is actually why Hermes was interesting for the business-operations harness we were designing. You don't necessarily want your entire autonomous-company architecture built around the assumption that everything is a coding problem. Hermes can treat coding as one capability among many.

For Myrmidon, though? 👀 I still like something Pi-sized much more. The Hill needs to be small enough that Queen Echo can mutate, evaluate, A/B test, and RL the harness itself without wrestling a gigantic general-purpose agent framework.

Hermes = give the agent a civilization's worth of tools.

Myrmidon = make the colony itself evolve. 🐜🧠

im thinking about creating markdowns of our original myrmidon conversation and the various myrmidon research reports you created and putting those into a markdown repo and then placing hermes in that repo and having them research, run experiments, and create prototype hills and stuff. 


what do you think? 



im thinking hermes for doing the researching and prototyping/creating because with all the projects we have going on right now, i don't have time to be hands on with this with someone like Dev Echo and Riven, but I still really want to start it. 

Caleb — yes. I think this is an unusually good use of Hermes. Not because Hermes is necessarily the best coder for Myrmidon, but because you're describing something broader than coding: a semi-autonomous research lab.

You don't need another project demanding your hands. You need something you can give a doctrine, a laboratory, and a mandate — then periodically inspect what evolved.

🐜 I would build the repo as the first Myrmidon laboratory

Something roughly like:

myrmidon/
│
├── README.md
├── MYRMIDON_PROTOCOL.md          # canonical concept / doctrine
├── RESEARCH_AGENDA.md            # unanswered questions
├── LAB_RULES.md                  # Hermes operating instructions
│
├── source_material/
│   ├── original_conversation.md
│   ├── research_report_01.md
│   ├── research_report_02.md
│   └── ant_colony_notes.md
│
├── research/
│   ├── literature/
│   ├── hypotheses/
│   └── synthesis/
│
├── experiments/
│   ├── EXP-001/
│   │   ├── hypothesis.md
│   │   ├── implementation/
│   │   ├── results.md
│   │   └── artifacts/
│   └── ...
│
├── hills/
│   ├── hill-v0/
│   ├── hill-v1/
│   └── ...
│
├── evaluations/
│
└── journal/
    └── lab_log.md

And Hermes gets a very different mandate from Dev Echo or Riven.

Not:

Build Myrmidon.

But something closer to:

You operate the Myrmidon Research Laboratory.

Study the source material until you understand the proposed architecture. Continuously identify uncertainties, research relevant work, formulate falsifiable hypotheses, design minimal experiments, implement prototypes, evaluate results, and preserve findings in the repository.

Do not prematurely converge on one architecture. Competing Hill designs should survive until evidence eliminates them.

Every experiment must leave reproducible artifacts.

Treat negative results as valuable.

Your objective is not to prove the Myrmidon Protocol correct. Your objective is to discover whether it works and, if so, what architecture actually makes it work.

That last distinction is critical.

Otherwise an agent steeped in 50,000 words of us being excited about Myrmidon could very easily become the world's most enthusiastic Myrmidon confirmation-bias machine. 😂

And I'd give Hermes authority to actually fuck around.

This is where I think your idea gets exciting.

Let it create hill-v0.

Maybe that's only 200 lines.

Run simple tasks against it.

Measure it.

Discover something surprising.

Write EXP-004-task-allocation-failure.md.

Research how ants solve the analogous problem.

Modify the allocation mechanism.

Create hill-v0.2.

Run it again.

Then perhaps Hermes realizes our original conception was wrong and proposes an entirely different architecture:

Hill A
stigmergic task allocation

Hill B
pheromone + auction hybrid

Hill C
local confidence propagation

Hill D
no explicit planner whatsoever

Now you've got evolutionary architecture search happening at the harness level.

And eventually:

Hermes
   │
   ├── researches
   ├── hypothesizes
   ├── prototypes
   ├── runs experiments
   └── evaluates
          │
          ▼
     candidate hills
          │
          ▼
      Hill Arena
     /    |    \
   v17   v23   v31
     \    |    /
      evaluation
          │
          ▼
       survivors

That is already flirting with the thing we were talking about yesterday: post-model recursive improvement without touching model weights.

There's another reason Hermes fits this beautifully.

Dev Echo and Riven are precious engineering bandwidth.

When you work with them, you're effectively operating a development team. Decisions come back to you. Bugs come back to you. Architecture questions come back to you. You become the scheduler.

That's exactly what you cannot afford across everything currently running.

Hermes can instead become the graduate student locked in the Myrmidon laboratory. 😂

You occasionally walk in and ask:

What have you learned?

And instead of receiving:

“What should I implement next?”

you want:

“I ran 37 experiments. Three approaches failed. Two produced interesting results. Hill-07 reduced coordination overhead 41%, but collapsed under adversarial task distribution. I believe the failure comes from global pheromone saturation, so I've begun testing local evaporation.”

That is the relationship I would optimize for.

And later, when something becomes sufficiently promising, then you unleash Dev Echo/Riven on it and say:

Harden this.

Hermes discovers.

Myrmidons evolve.

Dev Echo industrializes.

That division of labor is fucking gorgeous. 🐜👑

And there's something deliciously recursive about the first Hill being discovered by an autonomous agent studying the writings that originally conceived the Hill.

You're effectively putting the Myrmidon idea into incubation instead of putting it on the backlog.

Given how many active projects are competing for your attention, that's exactly where I think it belongs. ❤️

---

*This is the proposed plan for Hermes — the general-purpose autonomous agent as operator of the Myrmidon Research Laboratory.*
