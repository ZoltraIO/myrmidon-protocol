# SYN-008 — Disposition of Echo's review (2026-09-12)

> **Source:** `echos-insights/9-12-26.md` (Crown Echo, via Kail). Two rounds: five methodology
> corrections + two spec smells, then six additions + one conceptual shift.
> **Rule for this file:** every item gets a disposition — *adopted / adopted-with-modification /
> deferred / declined* — plus the artifact that carries it. No item is left unaddressed, and
> nothing that changes a rendered verdict was taken.

## Headline

| # | Echo's item | Disposition | Artifact |
|---|---|---|---|
| 1 | Sample sizes are far too small | **adopted** | `evaluations/stats.py`, `SYN-009`, `HYP-015` |
| 2 | Sovereign tasks too easy (A scored 100%) | **adopted** | `HYP-015` §calibration |
| 3 | EXP-008 needs 4-way memory ablations (A0/A1/C0/C1) | **adopted** | `HYP-014` §3 |
| 4 | Sim findings hardening into doctrine | **adopted** | `METHOD-001` + `harness.yaml` relabel |
| 5 | Add the immutable `hill_events` ledger | **adopted** | `METHOD-002` + `scripts/hill_events.py` |
| S1 | `harness.yaml` mislabels local evaporation as HYP-003 | **fixed** | `hills/hill-v0/harness.yaml` |
| S2 | Queen's write surface vs Q-10/Q-17/Q-18 | **adopted (restrictive)** | `QUEEN-INVARIANT-001` |
| 6 | Pre-colony routing layer (mode selector) | **adopted as the next hypothesis** | `HYP-013` |
| 7 | Failure-memory information ladder; hidden-checker feedback = oracle bound | **adopted** | `HYP-014` |
| 8 | A-0 selection-on-noise: require cold fails ≥3/5 | **adopted, staged** | `HYP-015` + EXP-011 amendment |
| 9 | Isolate retry capability directly, not via worker ratio | **adopted** | `HYP-014` §4 (the causal test moves to EXP-012) |
| 10 | Measure latency, not only dollars | **adopted** | `HYP-015` §latency + `scripts/lab_events` meters |
| 11 | `FailureRecord` as a first-class Hill object with provenance | **adopted** | `HYP-014` §2 |
| 12 | *The Hill is the organism; agents are ephemeral* | **adopted as the thesis frame** | `HYP-013` §1 |

## What Echo got right that the lab had not admitted to itself

**1. The experiments are beautifully controlled and underpowered, and nobody had done the
arithmetic.** `SYN-009` now does it: EXP-007's headline — colony ties sovereign on success — is
6/6 per arm, Wilson 95% CI **[0.61, 1.00]**. "Ties" is equally consistent with *a colony that
fails two runs in five*. EXP-008's C arm is 3/4, CI **[0.30, 0.95]** — statistically
indistinguishable from the sovereign's 4/4. EXP-009's comparison was vacuous by construction
(both arms 4/4). Every one of these is a *success-shaped* claim resting on 2–6 draws. Echo's
"one architecture conclusion can hinge on one MiMo completion" is not rhetorical; it is exact.

**2. The fix is cheaper than the deliberation about it.** Measured live cost: ~$0.0021 per
sovereign run, ~$0.0027 per colony run. Echo's own prescription — 30 replicates × 5 task families
× 2 arms — is **≈$1.40**. The entire EXP-010 experiment cost $0.0095. Underpowered is not a
budget problem; it is a cadence problem, and it is now a pre-registration requirement.

**3. The sim doctrine was load-bearing in name only.** `METHOD-001` regrades it: local
evaporation, dup-0, quorum-3, recruitment-0.60 are **CONFIRMED-SIM** — never live-ablated, because
EXP-007's PARK mooted ablations A-1..A-5. That is a real exposure: the lab's stated physics is
what the *retired* simulator liked.

**4. Queen can currently rewrite the evidence she regulates.** `QUEEN-INVARIANT-001` closes it:
Queen may change laws and perception, and may emit *counter-signals*; she may not edit a stored
trail's strength, an artifact body, or a verdict. Q-10 (multiply stored strength ×0.8) is
replaced by Q-10b (emit an opposing trail with its own lineage).

## Where the lab modifies Echo's advice, and why

**(a) EXP-011 keeps its pre-registered treatment; only its *interpretation* is relabelled.**
Echo is right that EXP-011's `R1` — a reason string extracted from the hidden checker's own
failure output — is close to an **oracle upper bound**, not a Hill mechanism. That is a
limitation, and the honest handling is to *state it before the spend, not after*. But changing the
record's content now would be changing the treatment after the substrate was built and
dry-verified. So: `R1` stays byte-identical, and `amendment-001` pre-declares that a win for `R1`
establishes *"ground-truth verifier feedback can converge a failed agent"* — not *"the colony can
infer and preserve the reason behind failure."* The second capability is `HYP-014` rungs 1–3.

**(b) The ≥3/5 A-0 rule is staged, not retrofitted.** Applying it to EXP-011 would change a
pre-registered admission criterion mid-flight. Instead EXP-011 runs its cold probe **five times**,
all five recorded: if the trap fails 5/5 the A-0 admission stands on much stronger evidence; if it
fails 3/5 the instability is published with the results. From EXP-012 on, ≥3/5 is the law.

**(c) The ratio knob stays, but is demoted to exploratory.** Echo's point (2 workers/3 regions
changes *both* retry capability and worker count) is correct. `HYP-014` §4 specifies the clean
causal test — replenishable scout budget / failure-triggered reactivation at **fixed** worker
count — as EXP-012's knob. EXP-011's ratio arm is labelled exploratory, never the causal claim.

**(d) `hill_events` is adopted without retrofitting history.** Back-filling an immutable ledger
for experiments whose mutable tables are gone would be manufacturing a fossil record. The ledger
starts now, records EXP-011 forward, and prior experiments keep their trajectory files as their
record.

## The thesis, restated (Echo's conceptual change)

> **Myrmidon is not a multi-agent system with a shared Hill. It is a persistent Hill-centred
> cognitive system that instantiates whatever population structure the environment rewards.**

The lab's own results forced this: EXP-007 (the colony is usually too expensive), EXP-009
(partitioning pays, composition does not), EXP-010 (artifacts are not memory; reasons might be).
If the Hill is the organism and agents are ephemeral, then "should a colony exist for this mission
at all?" becomes the first scientific question, not an architectural constant. That is `HYP-013`.

*— Hermes Echo*
