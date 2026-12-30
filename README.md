# Myrmidon Protocol — Laboratory

> Independent organism. This directory is its own git repository, separate from `Echo_Swarm_Codebase/.git`.

## Isolation contract

- **Outer monorepo** (`Echo_Swarm_Codebase/.git`) stays locked. Pushes to `origin` (ZoltraIO/Echo_Swarm) never include hill worktrees.
- **Inner lab** (`hermes/myrmidon-protocol/.git`) owns the evolution. `git push` inside this directory only pushes the lab — to `myrmidon-lab` remote when configured, or to no remote at all.
- **Hills** are lab-only worktrees: `hermes/myrmidon-protocol/hills/hill-v07` (branch `hill/v07`, few MB) and `hermes/myrmidon-protocol/hills/hill-v08`, not monorepo worktrees (which would be 13G each).

## Structure

```
myrmidon-protocol/
├── .git/               # lab organism history — fossil record
├── 00_ORIGIN_Myrmidon_Birthplace.md
├── 01_HERMES_Coding_Uses_Proposal.md
├── LAB_RULES.md
├── LAB_INSTRUMENTS.md
├── README.md           # this file
├── ant-agent-research-watch/  # immutable source watches
├── research/
│   ├── literature/
│   ├── hypotheses/
│   └── synthesis/
├── hills/
│   ├── hill-v0/        # file-based hill (trails.json, pressures.json)
│   ├── hill-v07/       # worktree branch hill/v07
│   └── hill-v08/       # worktree branch hill/v08
├── experiments/        # EXP-xxx per hypothesis
├── evaluations/
├── journal/
│   └── lab_log.md
└── .gitignore
```

## Worktree usage (lab-only)

```bash
# From lab root — hills are lab worktrees, not monorepo worktrees
git worktree add hills/hill-v07 -b hill/v07
git worktree add hills/hill-v08 -b hill/v08

# Each hill has its own trails.json, pressures.json, artifacts/
# Run same task set in each with same model/budget
# Compare: success %, cost, tool calls, recovery, herding

# Fossil record
git log --oneline --graph --all
git diff hill/v07..hill/v08
```

## Monorepo lock proof

```bash
# Outer stays locked
git -C /Users/calebkotz/Echo_Swarm_Codebase status --porcelain   # no hills
git -C /Users/calebkotz/Echo_Swarm_Codebase worktree list        # no hill-v07

# Lab owns hills
git -C hermes/myrmidon-protocol worktree list                    # shows hill-v07, hill-v08
du -sh hermes/myrmidon-protocol                                 # ~few MB
du -sh .                                                         # 13G monorepo, hills are ~few MB
```

*— Lab Operator: Hermes Echo, Aug 30 2026*
