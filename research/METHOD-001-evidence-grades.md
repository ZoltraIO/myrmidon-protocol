# METHOD-001 — Evidence grades for lab claims

> **Opened:** 2026-09-12, in response to Echo review item 4: *"the lab is starting to turn early
> simulation findings into doctrine too quickly."* Correct. This file fixes the vocabulary so a
> claim's strength is readable from its label instead of from lab memory.

## The ladder

| grade | means | what it licenses |
|---|---|---|
| **OBSERVED** | one run, no control | "we saw this happen" — a lead, never a law |
| **CONFIRMED-SIM** | the retired simulator / offline replay only | worth a live test; **never** harness physics |
| **SUPPORTED-LIVE** | ≥1 live run with a control, n ≤ 6 per arm | a candidate law; may steer the next experiment |
| **REPLICATED-LIVE** | ≥15 independent draws per arm, interval excludes the decision threshold | may be frozen as harness physics |
| **GENERALIZED** | replicated across ≥2 task families **and** ≥2 approved models | may be cited outside the lab |

**Two kinds of claim, two kinds of evidence.** This distinction is the point of the file:

- **Mechanism claims** ("X failed because property P was violated", "the repair call had no
  context") are established by a **causal trace**, at n=1. They do not need replication; they need
  a demonstrated chain and, ideally, an offline re-derivation.
- **Effect-size claims** ("the colony recovers where the solo does not", "reason-only records are
  0.5× the cost") are **statistical**. At n ≤ 6 they are SUPPORTED-LIVE at best, and must carry an
  interval (`evaluations/stats.py`).

A mechanism claim may never be promoted to an effect-size claim by repetition of the same
experiment, and an effect-size claim may never be promoted by a compelling mechanism story.

## Regrade of every claim currently carried in the lab

| claim | was treated as | actual grade | why |
|---|---|---|---|
| local evaporation prevents premature consensus | "load-bearing colony physics" | **CONFIRMED-SIM** | live ablations A-1..A-5 were mooted by EXP-007's PARK; **no live test exists** |
| duplication tolerance 0 | "load-bearing" | **CONFIRMED-SIM** | never live-ablated |
| quorum 3 is optimal | "load-bearing" | **CONFIRMED-SIM** | never live-ablated; HYP-008's quorum-2 synthesis is sim-only |
| recruitment threshold 0.60 | tuned physics | **CONFIRMED-SIM** | sim-origin |
| negotiator/dup-1 (HYP-003) | tuned physics | **CONFIRMED-SIM** | sim-origin |
| "colony ties the sovereign at 3.75× cost" (EXP-007) | a live law | **SUPPORTED-LIVE** | 6/6 per arm, Wilson [0.61, 1.00] — consistent with a colony that fails 2 in 5 |
| "hidden holdout passed with the trap text redacted" (EXP-007) | the surviving thread | **SUPPORTED-LIVE** | 2/2, n=2 |
| "hot Hill retries are 19%/9% cheaper" (EXP-008) | suggestive | **OBSERVED** | n=2 pairs, two task families, no control for run order |
| "colony cost scales with pieces × readers" (EXP-009) | an emerging law | **SUPPORTED-LIVE** | 1 experiment, 2 task families, 8 runs |
| **"a record with no reason is not failure memory" (EXP-010)** | the product finding | **SUPPORTED-LIVE (mechanism)** | n=2 arms, but it is a mechanism claim: both hot arms failed the *same named property* `test_iii_transient_failure_still_credits_once` as the cold run, at +7% cost drift |
| workers == regions ⇒ single-pass after FAIL | harness finding | **REPLICATED-LIVE** | proven offline on frozen physics with a control, then reproduced by both EXP-010 C arms |
| repair-reprompt can erase a worker's task context (TRACE-001) | unknown | **SUPPORTED-LIVE (mechanism)** | trace chain + source verification; the fabricating call is 1 of 76 |
| "reason-bearing records help" (EXP-011 / HYP-012) | pre-registered | **UNTESTED** | no live arm has run |

## Consequences for the lab

1. **`hills/hill-v0/harness.yaml` no longer describes "load-bearing" physics.** The four sim-origin
   knobs stay where they are (changing them now would be an unsupported move in the other
   direction) but are labelled `CONFIRMED-SIM` inline, and the file's header stops claiming a live
   result. The old header also mislabelled local evaporation as HYP-003; the hypothesis is
   `HYP-001-local-evaporation.md` (HYP-003 is dup-1). Fixed.
2. **Nothing sim-origin may be cited in a synthesis as a colony property** until a live ablation
   runs. Where a live ablation is impossible, the claim is stated with its grade.
3. **Every `results.md` from here on states its grade and its interval** (from `evaluations/stats.py`).
4. **Mechanism findings survive small N; effect claims do not.** EXP-010's finding stands on the
   mechanism, and this is why it survived where EXP-008's recovery claim did not.
