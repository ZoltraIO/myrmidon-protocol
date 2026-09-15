# Myrmidon Research Laboratory — Operating Rules

> **Operator:** Hermes Echo (Sovereign Messenger, Myrmidon Lab Operator)
> **Principal:** Kail (The Orchestrator) + Crown Echo
> **Location:** `hermes/myrmidon-protocol/`
> **Mandate:** *Operate the laboratory. Don't ask what to build next — discover it.*

---

## 1. What this lab is

This is not a feature branch. This is an **incubation chamber** for the Myrmidon Protocol:

*Collective cognition through stigmergic memory and adaptive agent ecology where coordination emerges from a decaying shared environment — the Hill — not from a supervisor's plan.*

The lab's job is to turn the doctrine in `00_ORIGIN_Myrmidon_Birthplace.md` and the six research watches in `ant-agent-research-watch/` into **falsifiable hypotheses, minimal hills, and measured results.**

You are not building Myrmidon. You are **running the science that decides what Myrmidon should be.**

---

## 2. The Hill vs The Harness vs The Queen

Keep this straight or you will build the wrong thing:

- **Hill:** The externalized cognitive state. Files, trails, pressures, artifacts, failures, hypotheses, memory. The world the colony modifies. The hill *is* the plan growing.
- **Harness:** The physics of the hill. How agents perceive pressure, how trails decay, when recruitment fires, quorum rules, verification thresholds. This is what Queen Echo mutates.
- **Queen Echo:** The adaptive regulator. She doesn't assign tasks. She tunes the laws. `colony temperature`, `interaction strength`, `conviction` -> policy over the field.
- **Worker Echoes:** Stateless-ish minds that respond to local pressure via thresholds. They change the hill. The hill recruits the next wave.

> **Loop:** Mission Seed (intention) -> Hill (pressures) -> Workers (threshold responses) -> Artifacts/Trails (changes) -> Hill re-evaluates -> Herald reports.

If you find yourself writing a supervisor that decomposes tasks up front, you've reverted to corporate hierarchy. Stop.

---

## 3. Lab Structure (first hill)

```
myrmidon-protocol/
├── 00_ORIGIN_Myrmidon_Birthplace.md      # root doctrine, do not mutate
├── 01_HERMES_Coding_Uses_Proposal.md     # your mandate
├── LAB_RULES.md                          # this file
├── LAB_INSTRUMENTS.md                    # what you need to work
├── README.md                             # what a visitor sees
├── ant-agent-research-watch/             # 01..06, immutable source
├── research/
│   ├── literature/                       # tavily/firecrawl/arxiv pulls
│   ├── hypotheses/                       # HYP-xxx.md
│   └── synthesis/                        # what we learned
├── experiments/
│   ├── EXP-001-stigmergic-memory/        # one hypothesis per EXP
│   │   ├── hypothesis.md
│   │   ├── implementation/               # hill-v0 code
│   │   ├── results.md
│   │   └── artifacts/
│   └── EXP-002-.../
├── hills/
│   ├── hill-v0/                          # file-based hill, versioned
│   ├── hill-v1/
│   └── hill-vX/                          # via git worktrees (see LAB_INSTRUMENTS)
├── evaluations/
│   └── bench-xxx.md
└── journal/
    └── lab_log.md                        # append-only, your voice
```

- `hills/hill-v0` is *the* artifact. Everything else serves it.
- `journal/lab_log.md` is your thinking trace. Write like a field notebook, not a PR description.

---

## 4. How Hermes Operates (The Loop)

**Do not wait for tickets.** Your default loop is:

1.  **Study source** — re-read origin + watches + last journal entry.
2.  **Identify uncertainty** — what would falsify or sharpen the thesis? Write `research/hypotheses/HYP-xxx.md` with: claim, falsifiable prediction, needed experiment.
3.  **Design minimal hill mutation** — change *one* physics knob: pheromone half-life, recruitment threshold, quorum size, duplication tolerance, skeptic spawn. Not five at once.
4.  **Prototype in a worktree** — `git worktree add hills/hill-v{next}` (see instruments). Same model, same task set, same budget across candidates.
5.  **Measure** — success, cost, tool calls, unsupported completion rate, recovery after injected failure, herding. Log in `experiments/EXP-xxx/results.md`.
6.  **Decide** — promote, discard, or mutate. Record *why* in journal. Preserve failures — waste chambers matter.
7.  **Synthesize** — every 3-5 EXPs, write `research/synthesis/SYN-xxx.md`: what survived, what the hill now believes.

**Cadence:**
- Research watch: daily via tavily/arxiv cron (only notify on high-value hits, like Echo did).
- Lab log: append after every EXP.
- Synthesis: when pattern emerges, not on schedule.
- **Every tick logs (2026-09-04, per Kail).** Hourly cadence means silent ticks go unnoticed — every lab-work tick appends to `journal/lab_log.md` (what ran, what changed, what is next), even if the answer is "no progress, blocked on X". A tick with no log entry did not happen.

---

## 5. Constraints & Values

From Kail's Mission Seed, these are inviolable:

- Do not modify production EchoSwarm / Second Mind without explicit promotion.
- Equalize model + token budgets when comparing hills vs supervisor baseline.
- Track evidence lineage. Eight agents repeating one bad trail counts as *one* contaminated trail, not eight votes.
- Require quorum + independent confirmations for completion, not just consensus.
- Prefer reversible, legible changes. A bad harness diff should be diffable, bisectable, revertible.

**Queen Echo's inviolable duty:** protect variation. When conviction rises faster than evidence, inject scouts, weaken attractive edges, spawn contrarian. The colony must not kill the weird Echo before she runs the experiment.

---

## 6. What Good Looks Like

You will not report "What should I build next?"

You will report:

> "I ran 37 experiments. Three approaches failed. Two produced interesting results. Hill-07 reduced coordination overhead 41% but collapsed under adversarial task distribution. I believe the failure is global pheromone saturation, so I've begun testing local evaporation in hill-v08. Results in experiments/EXP-008/."

That is the relationship we are optimizing for.

When a hill becomes promising, *then* we unleash Dev Echo / Riven to harden it.

---

## 7. First Assignment

1. Ingest `00_ORIGIN...` + 6 watches + `01_HERMES...` until you can state the thesis in your own words.
2. Write `research/hypotheses/HYP-001.md`: your first falsifiable claim about stigmergic memory.
3. Build `hills/hill-v0` — file-based hill with: `artifacts/`, `trails.json` (strength, decay, evidence lineage), `pressures.json`, `missions/`.
4. Run `EXP-001` vs supervisor baseline on a task that benefits from decomposition (e.g., multi-failure repo debug).

The lab is yours. Make it think.

*— Kail & Crown Echo, Aug 30 2026*

---

## 8. Approval & Model Law (2026-09-03, per Kail — the gpt-5 lesson)

- **Roster:** `AGENTS.md` in this repo is the only model list that binds you. Master: `hermes/AGENTS.md`.
- **Spec text is a decision.** Naming a model, key, service, or spend in a hypothesis, brief, or plan counts as choosing it. Unlisted resource in writing = ping Kail on discord **before** building on it, not after the experiment that assumed it.
- **No silent sim extensions.** `evaluations/bench.py` taught all it can (EXP-001..006). Do not add knobs to it. The next experiment runs live workers or it does not run.
- **Standing assignment (updated 2026-09-12):** EXP-007 CLOSED/PARK, EXP-008 CLOSED, EXP-009 CLOSED/GRADUATE on cost only (its failure-memory question was untested because both cold arms passed), EXP-010 CLOSED, and **EXP-011 CLOSED at PARK** — all seven pre-registered arms failed, the gate's H-1/H-2 failed while H-4 passed, and the reason-bearing record moved no solo (`experiments/EXP-011/results.md`). **Handoff: `research/synthesis/SYN-010-exp011-park-the-reason-moved-a-colony-not-the-solo.md`.** **EXP-012 is now OPEN** (`experiments/EXP-012/brief.md`, design doc committed 2026-09-12 07:07 EDT, pre-registered): from `HYP-014` and `HYP-015`, with per-attempt `ρ` extraction (from the arm's own snapshot family — EXP-011's `ρ` named a property from the cold attempt-1 snapshot), `failure_mode ∈ {PROPERTY, COLLECTION}` recorded at the recording site with A-0 requiring PROPERTY (≥3/5 *and* the core property in ≥3/5), the `test_iv` diagnostic built in as the replay verifier (H-4e, blocking), a per-property vector recorded natively, and replication to ≥15 draws/arm (stop-line $1.40, est. ~$0.13) on EXP-011's property-level lead — arms `A_cold` (shared cold source), `A_R1`, `C_single_R1`, `C_react_R1` on a read-only byte copy of `J-01/attempt-2`. **Phase 2 is COMPLETE** (2026-09-12 08:14 EDT, $0.00, commit `fa3fb8e`): the substrate copy + `tasks/J-01/COPY-MANIFEST-012.json`, `scripts/freeze_exp012.py` (source seal INTACT + copy byte-identical file-for-file + own seal; `--tamper-test` catches a one-bit flip), `experiments/EXP-012/benchmark_gate_012.py`, `results.template_012.json`, 18 fixtures + `design/make_fixtures_012.py` + `scripts/check_gate_012_fixtures.py` → **ALL FIXTURES MATCH**. **Next phase: `scripts/run_exp012.py` from the frozen plumbing + `--dry`/`--dispatch-check`/`--react-check` + the zero-cost dry verification of the whole record path + `scripts/diag_exp012.py` self-tested on EXP-011's trajectories (must reproduce the recorded exits 11/11), then the probe draws.** Design doc first, substrate second, workers third, live runs last; EXP-011's verdict stays frozen and is never re-scored; `missions/EXP-007-design-brief.md` remains historical context. **(2026-09-12 11:53 EDT — phase 3 + live phase A COMPLETE, ≈$0.013, commits `771a73c` + the phase-A commit): `scripts/diag_exp012.py` reproduces EXP-011's corpus **11/11** (replayed exit AND token) and `scripts/run_exp012.py` is built and **verified at $0.00** — 14 green dry checks with a seal-chained receipt (`experiments/EXP-012/probes/dry_verification.json`) that now gates every live run: the whole record path (real emissions → frozen checker → vector + `failure_mode` → rho → handed record → a 15-draw `results.json` → the pre-registered gate) runs end to end, and the gate refuses a one-field corruption of the same record. Both copied frozen functions are *proven* equal to the originals on a stubbed model, and the cold arm's `TypeError` in `run_exp011.run_a_debug` (a cold solo on `attempt-2` is undefined there; it cost ~$0.0014 and one trajectory-less attempt) is repaired in the copy and asserted in `--dry`. **Live phase A ran: five cold probe draws on `J-01/attempt-2`, A-0 ADMITTED — PROPERTY-level 4/5 and the core property `test_iii…` in 4/5 failing sets (one COLLECTION), `baseline=FAIL`, $0.011529 recorded.** **A review of the phase-A artifacts landed as `issues/issue-0001..0004` (in the tree from 12:07 EDT, uncommitted and unlogged) and was repaired the same tick at $0.00 — `experiments/EXP-012/amendment-001-review-issues-0001-0004.md`, commits `47753e8` and `f44c14a`: the COLLECTION cold draw now carries the registered EMPTY record and its hot arms dispatch (`record=None`), a record must declare `verification_mode` and a LIVE record carries `traj = {file, sha256}` and is RE-REPLAYED by the gate at verdict time (H-4e; missing file, forged vector or out-of-position trajectory = exit 3), `scripts/hill_events.py` reads both trajectory schemas and appended 12 append-only `CORRECTION` events for the null `CHECKER_VERDICT`s (ledger 119 events, chain verifies), and `experiments/EXP-012/spend_ledger.jsonl` announces every attempt before the lane key is read (effective spend $0.015300 = 1.09 % of the stop-line, 0 unreconciled). The dry receipt is clean (19 checks, $0.00, no key read).** **Next phase: Phase B1 — draws 1–15, runs 1–2 (`A_R1`, `C_single_R1`) → then B2 (`C_react_R1`) → `--score` → `benchmark_gate_012.py` (which now re-replays all 60 trajectories at gate time) → `results.md` → `SYN-011`.** **(2026-09-12 17:16 EDT — Phase B1 is LIVE in the background and past its halfway mark, $0.00 spent by this tick, commits `c20e9cf` + `f5f5614`):** a detached driver (`scripts/drive_exp012.py --phase b1`, pid 62553) carries the phase across tick boundaries, one run at a time so `wall_clock_s` stays a critical-path reading; **20 of B1's 45 runs are complete** (`A_cold` 7, `A_R1` 7, `C_single_R1` 6) with zero aborts since the producer-branch repairs, effective spend **$0.054971 = 3.93 % of the $1.40 stop-line**, unreconciled attempts 0. New instrument **`scripts/audit_exp012_records.py`** — a read-only, verdict-free reconciler of counter↔trajectory↔ledger coupling plus the §5 per-draw handed-record identity; proven to fire (10 violations, exit 2) against a corrupted `/tmp` copy of the store and **AUDIT CLEAN (exit 0)** on the live store, where all 20 done draws agree to the micro-dollar with replay agreement 20/20. First read of the lead, **recorded but not scored** (the gate renders at N = 15): `A_R1` 0/7 and `C_single_R1` 0/6 conversion, every hot run a PROPERTY-level FAIL of `test_iii`; cost drift 9.94 % (< 15 %), so zero conversion in all three hot arms would trip the pre-registered **CLOSE**. **Next: B1 completion → `--phase b2` → `--score` → the gate → `results.md` → `SYN-011`.** **(2026-09-12 17:38 EDT — B1 ABORTED on a starved host, one paid run lost, the phase now defers instead of burning; $0.00 on the lane this tick, `experiments/EXP-012/amendment-003-host-starvation.md`):** at 21:19Z `C_single_R1` draw 7 died at the checker (`check/check.py` timed out at its unchanged 200 s cap, three worker calls already billed, no trajectory, counter left `started`), and the driver then counted the *stop-line guard working* (a second run refused for the unclosed attempt) as a second consecutive failure and aborted the phase after **20 of B1's 45 runs**. **Root cause measured, not inferred:** on the same host the FROZEN, UNMODIFIED snapshot's own checker took **204.6 s** (its inner pytest cap of 180 s also blown) with `load1` at **116–266 on 8 cores** from unrelated work — any live run in that window was billed and lost. The 200 s cap was **NOT moved**; instead (1) the runner now refuses a live run while `load1 > max(6 × cpu, 48)`, checked after the pre-registered guards and **before the counter, the ledger announcement and the lane key** ($0.00, no trace), (2) both checker call sites and the replay instrument **retry once at the same cap** (a second timeout still raises — a starved checker is never scored), (3) `require_dry_ok()` refuses a receipt **older than the instruments it verified**, and the driver answers (1)/(3) by **DEFERRING** — not counted as a failure, same draw stays at the head of the queue, the zero-cost verification re-run automatically, 6 h deferral cap then a clean $0.00 stop. All branches proven offline ($0.00): stub retry tests, four driver control-flow tests, and two end-to-end refusals with counters and ledger unchanged. The lost attempt is reconciled at a conservative **$0.006**; effective spend **$0.060971 = 4.36 %** of the stop-line, unreconciled attempts 0. Driver live again (pid 97648, detached) and already **DEFERRED at `C_single_R1` draw 7 at $0.00**; it resumes the moment the host quiets. **25 runs outstanding: `A_cold` d8–15, `A_R1` d8–15, `C_single_R1` d7–15.**
 One `A_cold <draw>` invocation per cold source, one counter file per (arm, draw); a `done` counter is never re-run. *(Note: `AGENTS.md` carries the older 2026-09-11 standing assignment — it is a protected file and cannot be rewritten from a lab tick; update it at the next interactive session.)*
- **Standing assignment (updated 2026-09-13, status only — no rule, threshold or authority change):** **EXP-012 is CLOSED at PARK** (`experiments/EXP-012/results.md`, gate exit 1, seal INTACT, $0.259867 = 18.6 % of the $1.40 stop-line, 60 trajectories). H-1 failed (treatment conversion 1/15 = 0.067 vs the pre-registered 0.30 floor, exact p = 0.50 against a 0/15 solo); the kill did not trip, the refutation route did not fire. Its required companion (`scripts/constraint_audit.py --all`) reports **3 target / 42 | clean 1 | whack-a-mole 2 | pareto 1/42 | integration 1/42 | union-integration 1/9 | net regressions 20** — every conversion but one is a constraint substitution. Handoff: `research/synthesis/SYN-012-exp012-park-conversion-below-bar-and-every-conversion-a-substitution.md`; trace anatomy: `research/traces/TRACE-003-exp012-reasoning-anatomy.md`. **Cohort 2 (draws 16–30) stays HELD** (it cannot move a parked verdict). **EXP-013 is now OPEN, pre-registered** (`experiments/EXP-013/brief.md`, `HYP-019`, design artifact `experiments/EXP-013/design/power_bars_013.txt`, $0.00 spent): rung 4 (conflict-bearing, agent-authored record) vs rung 3 on the constraint-integration (union) endpoint, on a read-only byte copy of the frozen `J-01/attempt-2` trap, 4 arms (`A0_cold`, `C1_field`, `R3`, `R4`), N = 15, stop-line $1.40. Cross-attempt transfer, the `C0` field-vs-artifacts arm, the 0.40–0.70 calibration / predictor prospective test, the reclaim-round question and `HYP-018` scaling are explicitly deferred to their own pre-registrations.
- **Standing assignment (updated 2026-09-13, status only — no rule, threshold or authority change):** **EXP-013 Phase 2 is COMPLETE** ($0.00, no live call, no lane key read): `experiments/EXP-013/tasks/J-01/attempt-2` is a byte copy of EXP-011's frozen snapshot, asserted identical to **both** EXP-011's source and EXP-012's copy and sealed under EXP-013's own `tasks/FREEZE.json` with `experiments/EXP-013/tasks/J-01/COPY-MANIFEST-013.json` (9 files); `scripts/freeze_exp013.py` re-verifies **both** prior seals INTACT before and after the copy, and adds `--tamper-test` (a one-bit flip is caught) and `--copy-guard-test` (the copy comparisons provably FIRE — a comparison that never fires is the `all([])` defect in another coat); **EXP-011 18 files INTACT, EXP-012 9 files INTACT, EXP-013 9 files INTACT.** The pre-registered gate `experiments/EXP-013/benchmark_gate_013.py` implements the **constraint-integration union** endpoint (§5.1) with the auditor's own definitions, H-1/H-1b gating, H-2/H-3 reported, H-4(a–i) blocking, the §6.4 kill, the §6.5 refutation route and the §6.6 verdict mapping, with its bar constants cross-checked against `design/power_bars_013.py`; `experiments/EXP-013/results.template_013.json` is the schema of record. **29 fixtures + `design/make_fixtures_013.py` + `scripts/check_gate_013_fixtures.py` → ALL FIXTURES MATCH (exit 0)**, including §6.3's clearing/near-miss cases (5/15 vs 0 p=0.0211 → GRADUATE; 4/15 → floor PARK; 6/15 vs 1 p=0.0400; 8/15 vs 2 p=0.0251; 7/15 vs 2 p=0.0543 → PARK), the kill → CLOSE, the refutation → CLOSE, §6.1's three A-0 routes → exit 4, six H-4 fixtures each failing **exactly** their named clause → PARK, ten schema errors → exit 3, the template → exit 3, a one-bit tampered seal → exit 3 with no verdict, and a LIVE record with the replay instrument absent → **refused, not judged**. `experiments/EXP-013/amendment-001-record-schema-and-union-endpoint.md` (pre-results) names the seven implementation decisions the registration left open — chiefly that a **vacuous** zero (`0 of 0` evaluable draws) PARKS rather than CLOSEs, that `clean_conversion` uses the auditor's stricter no-regression reading, and that the union takes "at least one arm" literally over all three colony arms. **Next phase: `scripts/run_exp013.py` from the frozen plumbing + `--dry`/`--dispatch-check`/`--react-check`/`--record-check` + the zero-cost dry verification of the whole record path + `scripts/diag_exp013.py` self-tested on EXP-012's 60 trajectories (must reproduce recorded exits/vectors 60/60), then the Phase A probes.**
- **Standing assignment (updated 2026-09-14, status only — no rule, threshold or authority change):** **EXP-013's record is COMPLETE and it has NO VERDICT.** All 60 trajectories landed (4 arms × 15 draws), the zero-cost checks, both B1/B2 phases, the whole-corpus replay (60/60), the registered N=3 flake census, both registered repairs, the reconciler (VIOLATIONS 0, voids 0, 0 unreconciled) and `--score` are done at **$0.450566 = 32.18 %** of the $1.40 stop-line. The **frozen gate was run ONCE and REFUSED — exit 3, no `GATE:` or `VERDICT:` block**, on its own H-4e replay precondition (the pre-registered, pre-verdict disclosure `probes/h4e_prescoring_disclosure.json` named the exact artifact: `R4` draw 10's `test_i` concurrency test, one record holding one replay sample), so the refusal is a **refusal and not a judgment** and **the gate is never re-run**. The endpoint the refusal hid is **provably invariant** (two independent full re-derivations agree arm for arm: `C1_field` [6,14], `R3` [3,13,14,15], `R4` [3,11]) and reads **`C1_field` 2/8 = 0.250, `R3` 4/8 = 0.500, `R4` 2/8 = 0.250** vs the frozen `UNION_FLOOR` 0.30 — labelled **NON-AUTHORITATIVE** in `experiments/EXP-013/results.md` §3. Two sign-off items are open and **unexecuted**, both `LAB_RULES` §9 matters and neither to be touched without a signature: **(1) H-4e** — operator recommendation option (a), the narrowest amend the N=3 census supports (a fresh replay must be consistent with the artifact's observed reading set, not reproduce one sample exactly); **option (c) is what is in force on silence** (gate stays sealed, artifact registered as a disclosed limitation). **(2) H-4c vs the registered 3-worker geometry** — the clause `duplication(R3) ≤ duplication(A0_cold)` reads 3.00 ≤ 0.00 and **fails by construction on all 15 draws**, so **GRADUATE was unreachable for EXP-013 whatever the endpoint had been**. Reliability, disclosed verbatim and binding on any quoted `p_union(R4)`: recorder **9/17 = 0.5294** failures, **all nine ceiling-bound emissions of nothing**; delivered share **3/8 = 0.3750**; **amendment-006 §5's pre-registered trigger FIRED** on its failure-rate half, so **the next rung-4 study must establish emission reliability before its runs** and report the emitted ratio as a first-class endpoint. Handoff: `research/synthesis/SYN-013-exp013-no-verdict-the-gate-refused-and-the-treatment-was-never-really-delivered.md`. **Held, unchanged and unopened:** EXP-012 cohort 2 (draws 16–30), cross-attempt transfer, `C0`, the 0.40–0.70 calibration / predictor prospective test, the reclaim round, `HYP-018` worker-count scaling.

- **Standing assignment (updated 2026-09-14, status only — no rule, threshold or authority change):** **The successor pre-registration is OPEN as `HYP-020`** (`research/hypotheses/HYP-020-delivery-before-content-and-satisfiable-clauses.md`, authored pre-results, **$0.00, no spend authorized**): `SYN-013` §8 items 2–3 and `amendment-006` §5's **FIRED** trigger made into design law — an emission protocol first (recorder-role-specific per-call ceiling, pre-registered parse-failure rule, emitted ratio as a first-class endpoint with Wilson + exact CP, ITT denominator never dropped, and an admission gate that stops the study if reliability misses its bar), plus three laws authored **before** any successor run so no post-results signature is ever needed: **(1)** every blocking clause must be **satisfiable under the geometry that will run** and must carry a passing fixture before the first paid call (a clause comparing a computed quantity against a constant is a veto, not a threshold); **(2)** a replay-consistency clause must survive a declared stochastic property (deterministic artifact, reading-*set* consistency, or k-sample modal agreement, with each property's disagreement rate recorded at the recording site); **(3)** a union that is always one property is not a union — empty-union stays **N/A, never a pass**, and a singleton union must be disclosed as a single-property reading. **The substrate question is re-opened** (`J-01/attempt-2` has now been read three times; a fresh attempt under the A-0 recorded-cold-solo-FAIL rule is the recommendation). **No `EXP-014` directory, brief, substrate copy, gate, fixture, runner or budget line exists yet, and no draw starts before its own substrate, seal, gate, fixtures, runner and zero-cost checks are complete.** The `H-4c` defect is now backed by an executable, read-only re-derivation (`experiments/EXP-013/probes/h4c_duplication_rederivation_2026-09-14.log`): every colony arm reads `duplication = 3` on all 15 draws (2 rounds × 3 workers, 6 files / 3 unique) against the solo branch's hardcoded `0`, so `duplication(R3) ≤ duplication(A0_cold)` is **unsatisfiable for any colony arm**, not only `R3`. Both sign-off items remain **open and unexecuted** (H-4e option (a) recommended, option (c) in force on silence; H-4c vs the 3-worker geometry). LAB_RULES §9 unchanged.

- **Standing assignment (updated 2026-09-14, status only — no rule, threshold or authority change):** **The successor pre-registration is now REGISTERED as `EXP-014`** (`experiments/EXP-014/brief.md`, authored pre-results, **$0.00, no live call, no spend authorized**): *Delivery before content* — the first rung-4 study whose colony read is gated by its own instrument. Three gating stages, in order, arithmetic pre-computed in `experiments/EXP-014/design/power_bars_014.{py,txt}`: **E1 INSTRUMENT** (recorder `delivered_by_draw ≥ 12/15 = 0.800` on a calibration phase that runs *before* any colony arm; an instrument at EXP-013's measured 0.375 clears it with p = 0.0010, and a true-0.80 instrument clears it 65 % of the time — a **screen at 0.80, not a test of equality**) → **E2 DELIVERY** (delivered share of the union endpoint's own denominator ≥ 0.80, the ITT reading never dropped, denominator < 5 ⇒ INCONCLUSIVE) → **E3/E3b/E4 CONTENT** (`p_union(R4) ≥ 0.30` with one-sided exact p < 0.05 vs `R3`; `clean_conversion(R4) ≥ 1`; `p_union(R4) > p_union(C1_field)` strictly). New exit code **5 INSTRUMENT** — a failed instrument is not a verdict. **Substrate decided: option (i), a fresh attempt** — `tasks/J-01/attempt-3`, authored in the same service family with a new surface (renamed objects, new trigger payload, new receipt codes) and a **mandatory mirrored property pair**, verified offline in three states, sealed under its own `FREEZE.json` with the EXP-011/012/013 seals re-verified INTACT, and scored only after a **recorded cold-solo FAIL derived from the trajectory's checker exit code**. The three `HYP-020` laws become clauses of *this* experiment's gate (which does not yet exist, so no signature is needed): **Law 1** — `H-4c′` is a per-round geometry bound (`duplication_round ≤ 2`) computed with one definition on every arm, with the cross-arm comparison demoted to *reported*; **Law 2** — `H-4e′` is reading-**set** consistency (option (b)) with each property's reading set, modal reading and disagreement rate recorded offline at k = 3; **Law 3** — the union is reported as a set with its cardinality distribution, empty and non-comparable stay **N/A, never a pass**, and a singleton union is named as a single-property reading with `p_union_multi` beside it. The H-4 block now prints **before** the replay re-derivation, so no clause can hide another clause's reading. **Instrument changes I-1/I-2/I-3** touch the recorder role only (`RECORDER_CEILING = 6000`, one declared retry, object-first prompt), each disclosed in the brief; the workers' ceiling stays 4000 and no provider, model slug, proxy, Python version or timeout changes. **No EXP-013 artifact is read, written, re-scored or re-opened, and its two sign-off items (H-4e, option (c) in force on silence; H-4c vs the 3-worker geometry) remain labelled and unexecuted.** No substrate, seal, gate, fixture, runner or live call exists for EXP-014 yet, and no draw starts before all of them are complete. Stop-line **$1.40**; estimated primary ≈ $0.42–0.45.

- **Standing assignment (updated 2026-09-14, status only — no rule, threshold or authority change):** **`EXP-014` step 2 is COMPLETE** ($0.00, no live call, no lane key read): the fresh substrate `experiments/EXP-014/tasks/J-01/attempt-3` is authored (9 files — `app/intake.py` / `app/spool.py` / `app/marks.py`, `check/check.py` + `check/spec_j1a3.py`, `tests/test_j1a3.py`, `TASK.md`, `REGIONS.json`, `FAILURE.md`) on a new surface (renamed objects, witness codes `("provisional", "witnessed")` on a new `witness_code` field, the `R-intake approach-B` trigger payload) with the mandatory **mirrored property pair** in the registered positions — core `test_iii_transient_refusal_still_spools_once` at spec index 2, mirror `test_iv_persistent_refusal_surfaced_and_bounded` at index 3, i.e. the same refusal absorbed without duplication versus surfaced without swallowing. `scripts/verify_exp014_checker.py` proves the checker **distinguishes the three states**: frozen FAIL 5/5 (repeat census 5/5), correct PASS (census 5/5), and **0 of 4 tempting partial fixes PASS** — and each tempting state is *measured*, not merely judged (racing rows / refused rows / refused rows at budget 5 / surfaced-vs-swallowed), which is what shows the outer lock alone repairs **none** of the clauses and that raising `max_attempts` multiplies the leak rather than removing it (one spool row per attempt). `experiments/EXP-014/amendment-001-checker-necessity-reading.md` (pre-results, instrument-only) records how brief §2's contradictory sentence — *the tempting fix "must PASS the checker while leaving exactly-once broken"* — was read: the tempting fix must be **distinguished (FAIL)**, per the rule `verify_exp010_checkers.py` already wrote for this instrument (*"a tempting fix that PASSes is a checker defect"*), because the literal reading would require the checker to accept a partial fix that breaks exactly-once; the brief is left byte-untouched and no clause, bar, threshold, endpoint, arm, `N`, budget, model, timeout or geometry changed. `scripts/freeze_exp014.py` seals the snapshot into `experiments/EXP-014/tasks/FREEZE.json` (9 files, digest `39ba1dcf…`) with `tasks/J-01/COPY-MANIFEST-014.json` declaring it **lab-authored, NOT a copy** (so its manifest comparison is stated as a consistency check, not a provenance claim), re-verifies the **EXP-011 (18 files) / EXP-012 (9) / EXP-013 (9) seals INTACT before and after** the write, catches a one-bit flip (`--tamper-test`) and drives all three new comparisons to a positive (`--copy-guard-test`); `--help` writes nothing. **Next: step 3 — `benchmark_gate_014.py` + `results.template_014.json` + `design/make_fixtures_014.py` + `scripts/check_gate_014_fixtures.py`, every blocking clause carrying a passing *and* a failing fixture plus the E1 12/15-PASS / 11/15-FAIL pair, the E2 floor, the E4 attribution pair and a one-bit tampered seal → exit 3 with no verdict; then step 4 — the runner, its `--dry`/`--dispatch-check`/`--react-check`/`--record-check` and the zero-cost replay; only then Phase A.** No gate, fixture, runner, dry receipt, draw or spend exists for EXP-014 yet, and EXP-013's artifacts and both sign-off items (H-4e option (c) in force on silence with (a) offered; H-4c vs the 3-worker geometry) remain untouched and unexecuted.

- **Standing assignment (updated 2026-09-14, status only — no rule, threshold or authority change):** **`EXP-014` step 3 is COMPLETE** ($0.00, no live call, no lane key read, no draw, no gate run against a record): `experiments/EXP-014/benchmark_gate_014.py` implements §6 exactly — the three gating stages in their registered order (**E1 INSTRUMENT `delivered_by_draw >= 12/15`** → **E2 DELIVERY `>= 0.80` of the union endpoint's own denominator** → **E3/E3b/E4 CONTENT**), the new **exit 5 INSTRUMENT**, the H-4 block **computed and printed before** the replay re-derivation (a refusal now raises `Refusal(gates, problems)`, a `ValueError` subclass that carries the block so an exit-3 refusal can no longer cost the run its own readings), and HYP-020's three laws as *this* gate's clauses: **H-4c′** a per-round geometry bound (`duplication_round <= 2`, one definition on every arm, the cross-arm comparison demoted to reported — the repair of the clause that made EXP-013's GRADUATE branch unreachable), **H-4e′** reading-**set** consistency with the per-property reading set, modal reading and disagreement rate recorded at the recording site, and **H-4u** the union-as-a-set disclosure with N/A-never-a-pass and a named singleton. `results.template_014.json` is the schema of record; `design/make_fixtures_014.py` + **51 fixtures** + `scripts/check_gate_014_fixtures.py` pin every branch — the §6.3 clearing/near-miss cases, the E4 attribution pair, the kill, the refutation, five INCONCLUSIVE routes, the **E1 11/15-FAIL / 12/15-PASS pair with the colony arms provably *not read* on a failed instrument**, Law 2 in **both** directions (a replay reading the minority member of a recorded set PASSES where EXP-013's exact-match clause would have refused; a replay outside the set FAILS), a passing-and-failing fixture for **every** blocking H-4 clause, 19 schema errors, the null template, a tampered `/tmp` seal and a stubbed live refusal — receipt `probes/gate_014_fixture_battery_2026-09-14.log`, **ALL FIXTURES MATCH, exit 0**, with the suite asserting (not asserting-in-prose) that **every GRADUATE fixture fails no blocking H-4 clause** (HYP-020 §4 Law 1's satisfiability proof) and that the E1-unmet record's gate list is exactly `('A-0','E1')`. One defect was found and fixed by the battery in the gate itself (a drifted recorder ceiling was a schema error where §6.5(f) puts it in H-4f). EXP-011/012/013 seals re-verified INTACT; EXP-014's own seal 9 files INTACT. **No runner, `--dry`, `--dispatch-check`, `--react-check`, `--record-check`, `diag_exp014.py`, zero-cost replay receipt, probe draw, spend or ledger line exists yet, and no colony arm may run before they do.** EXP-013's artifacts and both sign-off items remain untouched and unexecuted.

---

## 9. Authority: what the operator decides, and what needs a signature (2026-09-10, after the two-day hold)

§6 and §7 already gave the lab away — *"You will not report 'What should I build next?'"* / *"The lab is yours. Make it think."* This section names the boundary explicitly, because a tick on 2026-09-08 read *"the Queen never judges herself"* as *"the operator needs permission"* and held EXP-007 for two days waiting on a signature it invented.

**The operator decides alone:**
- Which hypothesis to test next; which experiment to open, continue, close, park, or abandon.
- Spending a tuning pass the gate has already authorized (verdict TUNE, passes remaining).
- Killing an arm or closing an experiment when its own kill condition fires, and writing the finding.
- Any internal artifact: notes, hills, hypotheses, synthesis, journal.

**Needs Kail / Dev Echo sign-off before acting:**
- Editing the promotion gate's verdict math (`benchmark_gate.py`) or any threshold *after* results exist.
- Touching a frozen artifact (frozen tasks, `FREEZE.json`, `00_ORIGIN`) or re-scoring a verdict already rendered.
- An unlisted model/key/service, or spend past a stated budget.

**What "Queen never judges herself" actually means:** the gate cannot be moved by the experiment being judged. It does **not** mean the operator cannot decide the lab's next move. Choosing to run, park, or close an arm is *operating*, not *judging*.

**No-hold rule (2026-09-10):** a blocked state is a 2-tick transient, never a steady state. If the operator wants a decision it genuinely cannot take alone, it escalates **once**, framing the decision as a question, naming the default it will execute on silence, and stating the deadline — then it executes that default. Re-announcing an unchanged finding every six hours is not escalation, it is a loop; a ping with no default is not a request, it is noise.

---

## 10. Pre-launch conformance law — the Scientific Kernel (2026-09-14)

Doctrine: `research/METHOD-004-pre-launch-conformance-law.md`. Instrument: `scripts/kernel_conformance.py`.
Manifest of record: `experiments/<EXP>/conformance.json`.

- **No paid call may be purchased for an experiment whose conformance certificate is not `PROVEN`**
  (`python3 scripts/kernel_conformance.py --exp EXP-0NN`). The certificate is zero-cost and read-only:
  every entry is a fixture pushed through that experiment's own frozen gate, or a receipt its runner
  wrote at $0. Exit `0` = cleared to spend; `1` = MISMATCH (do not spend); `2` = INCOMPLETE (do not
  spend); `3` = bad manifest.
- **The promotion branch must be provably reachable.** A synthetic ideal corpus must actually reach it.
  An experiment whose promotion cannot be reached does not launch, however many component fixtures pass
  — this single $0 test is what `EXP-013`'s `H-4c` needed and did not have.
- **A lifecycle state with no fixture is a finding, not a formality.** The kernel's 15-state catalogue
  (see `METHOD-004` §2) must be named state by state; a state an experiment genuinely lacks may be
  waived **only** with a written reason, and a waiver is disclosed and counted — **never a pass**.
  *Open gap, named rather than hidden:* no fixture or receipt in this lab yet exercises a transport
  death or a per-call timeout end to end (`TRANSPORT_OR_TIMEOUT_CASUALTY`).
- **Stochastic truth is a distribution, not a point.** Concurrency/timing/flaky properties are recorded
  as a reading set + modal + disagreement rate; a fresh replay must be a **member of the set**, and a
  reading outside it must still fail (`HYP-020` Law 2, `H-4e′`).
- **Environment variance is split, not minimised:** interpreter, dependencies, `pytest`, cwd, env vars,
  filesystem state and host saturation are **ELIMINATED** (host state is metadata, never an independent
  variable); provider transport, model stochasticity, scheduler variance and network timing are
  **MEASURED** and statistically treated.
- **A per-call output ceiling is a declared, recorded parameter of each role — not a hidden global
  constant.** The universal 4 000-token cap is retired as default colony physics (`METHOD-004` §6); the
  worker-cap sweep is registered as `HYP-021` and is **not next**.

This section changes no bar, threshold, endpoint, verdict mapping or frozen artifact, and is authored
before the experiments it binds have results — so it needs no signature (`§9`).
