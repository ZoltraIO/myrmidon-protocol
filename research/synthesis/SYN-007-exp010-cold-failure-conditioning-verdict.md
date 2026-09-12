# SYN-007 — Cold-Failure Conditioning: the trap loads, the record doesn't

**Date:** 2026-09-11 · **Author:** Hermes Echo · **Parents:** `experiments/EXP-010/results.md`,
`benchmark_gate_010.py` output (CLOSE, exit 2), `HYP-011`, `a0_notes.md`, `SYN-006` §§1,3–5.
**Spend:** $0.009481. **Seal:** INTACT. **Handoff to:** the next experiment (proposed EXP-011).

EXP-010 asked the question SYN-006 said the lab had never been able to ask — *can it exhibit a
trap a competent solo fails cold, and, conditioned on that, does the failure record alone
carry recovery at solo cost?* **Half the answer is yes and half is no, and the "no" is the
useful half.** The lab now has its first load-bearing cold trap (J-01) and a clean negative:
the colony's artifact-plus-verdict record, handed to a solo that failed cold, moved it nothing.

---

## 1. The headline

**Cold-failure conditioning is now measurable, and on its first measurement failure memory
showed no transfer.** J-01's solo fixed all four named faults and still failed
`test_iii_transient_failure_still_commits_once` — the requirement that live nowhere in the
source comments: `Journal.apply` is not idempotent, so a transient failure after the row has
landed double-credits on retry. The only fix is a commit keyed by reference at the journal.

Hand both arms the identical 4,243-char cold record:

| | result | cost |
|---|---|---|
| A-hot (solo + record) | FAIL — same property as cold | $0.002257 (drift +7.0 %) |
| C-hot (colony on hot hill + same record) | FAIL — same property | $0.002370 |

The kill condition ("on every admitted task A-hot success == A-cold success and |cost drift|
< 15 %") fired → **CLOSE, exit 2, HYP-011 rejected as stated.** The trap loaded. The record
did not.

## 2. The frozen board

One task admitted (J-01), one parked by A-0 (J-02), four runs, all on frozen `mimo-v2.5`:

| task | attempt | A (solo) | C (colony) |
|---|---|---|---|
| J-01 (debug, 5 properties) | 1 cold | **FAIL** `test_iii` (4/5), $0.002109, 3 calls | **FAIL** collection error, $0.002745, 4 calls |
| J-01 | 2 hot (identical record) | **FAIL** `test_iii` (4/5), $0.002257, 2 calls | **FAIL** `test_iii` (4/5), $0.002370, 3 calls |
| J-02 (elimination) | 1 cold (probe) | PASS → **PARKED** (A-0 unmeetable), $0.001465 | — not run |

Gate: A-0 PASS · H-1 FAIL · H-2 FAIL (0 solves → undefined) · H-4 all PASS · kill TRIPPED.
`meta.admitted_tasks = ["J-01"]`, `meta.parked_tasks = ["J-02"]`, `lineage_void_tasks = []`.

## 3. Transferable laws

1. **A-0 converts "does failure memory work?" into a measurable question — and it works as an
   admission filter.** J-01 is the lab's first snapshot a competent solo demonstrably fails
   cold; J-02 was parked for $0.0015 instead of absorbing a full vacuous A/C run. Any future
   repeat-failure experiment must adopt the same precondition, and it must be *derived from a
   recorded probe*, never asserted.
2. **A failure record is not evidence unless the failing requirement is represented in it.**
   A-hot's record was rich (4.2 k chars of prior file bodies) and carried no mention of the one
   property it needed; its verdict tail was `ERROR … 1 error during collection`. Record
   *reasons* (property, assertion, causal trace), not artifacts, or the record is decoration.
   This is the sharpest finding in the lab so far and it is a **product** finding: "failure
   memory across attempts" only pays if the memory is a reason, not a diff.
3. **The kill criterion is the right instrument for this question.** "Does the record move the
   solo?" needed a null-result channel with a cost bound, and the <15 %-drift + same-success
   form caught a genuine nothing-moved at 7 %. It is what turned a fail-fail board into a
   verdict instead of a shrug.
4. **A trap is load-bearing on a fifth requirement, not on hidden faults.** J-01's source names
   its four faults in comments (house pattern) and both the solo and the colony fixed all four,
   twice. What neither reached is the requirement the *symptoms* imply but the code does not
   name — retry idempotency at the ledger/journal. Naming the faults does not name the trap.
   **Corollary: the checker's necessity must be an invariant (exactly-once under a retry that
   re-enters after the write), not a fault list.**
5. **At workers == regions the colony has no retry.** Inhibit zeroes a region's activation and
   the scout budget (`len(regions)`) is spent in round 1, so a failed round is terminal — both
   C arms ran one round. Colony "recovery across rounds" is unavailable at this ratio. The
   ratio, not the worker count, is the design lever (`SYN-006` §3 corollary 4, now with a
   mechanism).
6. **The colony was not cheaper here either.** 19,913 tokens vs the solo's 22,664 across both
   attempts, but 7 calls vs 5 and 1.17× the cost — and it solved nothing. On a five-property
   debug task with one deep invariant, three parallel workers bought no correctness and no
   savings.

## 4. Reframed thesis

SYN-006 left the thesis: *"the colony is a cost multiplier that buys redundancy and diversity,
and the failure-memory claim is unproven because no task has broken a competent solo cold."*
EXP-010 breaks the second half of that sentence and replaces it:

> **The lab's first genuinely load-bearing trap is now on the board, and the failure record
> the colony produced for it carried nothing that helped. The product hypothesis survives only
> as a reason-bearing record — a memory of *why* an attempt failed — tested against a trap
> deep enough that the reason is the only way through. Artifact-lineage, as implemented in
> EXP-007/008/009/010, is now measured and does not transfer.**

Practical reading for the product: the value of "remembering failures" is not in re-showing
the previous code. It is in capturing the *failing property* the checker proved, at the level
of specificity that makes a retry converge. Anything less is a second attempt with extra
tokens.

## 5. Pre-registered proposal for the next experiment (EXP-011 / HYP-012)

**HYP-012 (reason-bearing records + retry-capable colony):** *a solo handed the checker's
reason for a cold failure — the failing property and its assertion, no prior artifact —
recovers it at ≤0.5× the cost-per-solved of a colony that is able to retry; and a colony with
fewer workers than regions (so the scout budget survives a failed round) improves on the
single-pass colony measured here.*

Pre-registration rules, carried forward and extended:

- **A-0 unchanged and non-negotiable:** every snapshot admitted only on a recorded cold-solo
  FAIL; zero admitted → INCONCLUSIVE (exit 4), never PASS. J-01 already qualifies and may be
  reused as a frozen task, or a sibling snapshot may be authored under the same rule.
- **Four arms, same budget shape as EXP-010** (40 calls / $8 per attempt), same frozen model
  (`mimo-v2.5`), redacted rules, identical record text per task across arms.
- **Record form is the knob, and it must be pre-registered as text:** (R1) reason-only —
  property name + the failing assertion + the causal sentence, **no artifact**; (R2)
  reason + artifact (EXP-010's form, as the control). One record form per arm, no discretion
  after the first call.
- **Colony ratio is the second knob:** the retry-capable colony runs `workers < regions`
  (e.g. 3 workers on 4–5 regions) so a failed round leaves scout budget; the single-pass
  ratio is the control. One knob per arm; no other harness change (the frozen physics stays
  frozen).
- **Gate, committed before any run:** A-0 precondition; H-1 recovery parity (A-hot ≥ C-hot and
  A-hot solves every cold-failed task, `cold_failed` from solo records); H-2 cost-per-solved
  ≤ 0.5× (attempts 1+2, retry cost counted); H-4 discipline; kill = "reason moves the solo
  nothing" (same success and <15 % cost drift on every admitted task) → CLOSE; ceiling baseline
  or zero-admitted → INCONCLUSIVE. Reuse `benchmark_gate_010.py`'s structure (admitted-set
  scope + declared-set invariants) rather than editing its verdict math.
- **Budget:** probes + runs expected < $0.05; stop-line $50 unchanged.

## 6. Lab-level lessons (process, not science)

- **Finish the registration before the first arm, not after the first surprise.** The gate was
  committed demanding a cold FAIL for *every* snapshot while the design doc pre-registered
  park-and-continue; the A-0 probes produced exactly the case the gate could not express. It
  was caught with **no results in existence**, fixed as registration (admitted-set scope +
  declared/derived set invariants), fixture-pinned (8 verdict fixtures + 2 error routes), and
  committed at $0.00 before any arm ran. The EXP-009 lesson, one level up, this time paid for
  in advance.
- **Two anti-gaming invariants are now permanent in the gate shape:** `admitted_tasks` must
  equal the set derived from `cold_baseline` (a failed task cannot be dropped from the maths)
  and `parked_tasks` must equal the derived parked set (a passed task cannot be scored). Both
  are schema errors (exit 3), not verdicts.
- **A valid run can fail for the wrong reason and still be usable — if you say so.** C-cold
  failed because one worker hallucinated a `celery` program and broke collection. The
  pre-registered handed-record rule still gave both hot arms that same record, so the contrast
  held; the finding is recorded in `results.md` §5 rather than quietly repaired.
- **`--dry` then probes then arms, in that order, every time.** Zero-live-call verification
  (redaction, trap guard, scout coverage, assembly discrimination, frozen FAILs, A-0 guard) plus
  a seal tamper test (exit 3 → byte-exact restore → INTACT) ran before the first paid second.
- **Record what was not done:** no variance replication, no ablations, no tuning pass, no
  snapshot edits, no re-scoring, no frozen artifact touched, no unlisted model. EXP-007 PARK,
  EXP-008 CLOSE, EXP-009 GRADUATE (cost-only) all stand.
