# HYP-014 — Failure memory is a ladder, and only the top rung has been tested

> **Opened:** 2026-09-12 · **Predecessor:** EXP-010 (`SYN-007`), HYP-012/EXP-011 (open, untested)
> **Source:** Echo review additions 2, 4 and 6.
> **One knob per EXP:** EXP-011 tests rung 4 (record form) × ratio. EXP-012 tests rungs 1–3.

## 1. The ladder

Failure memory is not one thing. Ordered from weakest to strongest:

| rung | what the Hill hands the next attempt | source visibility | who has tested it |
|---|---|---|---|
| **0** | nothing (cold retry) | — | EXP-007/008 baselines |
| **1** | artifact only — the previous attempt's code | public | EXP-010 (rung 1+2, and it moved nothing) |
| **2** | + raw public error text | public | EXP-010 (verdict tail was garbage: a `celery` collection error — see `TRACE-001`) |
| **3** | + the checker's own failure output (`PROPERTY` + assertion) | **verifier** | EXP-011 `R1`, pre-registered, untested |
| **4** | + an *independently inferred* causal lesson, stated as a property reality violated | agent-authored | **never tested** |
| **5** | + oracle: the reference fix, or a human-written cause | oracle | never tested, and should stay a control, not a treatment |

**The law this hypothesis carries forward:** *a record without a reason is not memory* (EXP-010,
mechanism-graded). The ladder asks: **which reason, from whose mouth, at what cost.**

## 2. `FailureRecord` — failure reasons become first-class Hill objects

Reasons stop being prose stuffed into trails (Echo addition 6). Schema, stored one file per record
under the hill's `failures/` directory, append-only, never rewritten:

```yaml
FailureRecord:
  id:                FR-0007
  mission:           J-01
  region:            R-commit
  violated_property: test_iii_transient_failure_still_credits_once   # the failing test node
  observed_assertion: "AssertionError: (iii) transient retry duplicated the credit"
  evidence_source:   verifier            # public | verifier | oracle | agent
  source_visibility: hidden-checker      # what the agent was actually allowed to see
  causal_hypothesis: null                # filled only at rung 4, by an agent, never by the lab
  confidence:        0.0
  artifact_refs:     [attempt-1/app/journal.py]
  lineage:           [FR-0006]           # this record supersedes/extends those
  independently_confirmed: false
  applicable_regions: [R-commit]
  created_at:        2026-09-12T00:00:00Z
```

Rules: the lab may write every field **except** `causal_hypothesis` and `confidence`, which are
agent-authored or null. `evidence_source` must name rung 3+ honestly — a record extracted from the
hidden checker is labelled `verifier`, never "the colony's memory."

## 3. EXP-012 design — the four-way memory ablation (Echo item 3)

On repeat-failure tasks where the cold solo fails ≥3/5 (see `HYP-015`):

| arm | what it gets | isolates |
|---|---|---|
| **A0** | fresh sovereign, no memory | baseline |
| **A1** | sovereign + prior artifacts/notes | rung 1 (external memory, no field) |
| **C0** | colony + artifacts, **pheromones reset** | rung 1 again, under colony plumbing |
| **C1** | colony + hot Hill | rung 1 + the stigmergic field |

- `C1 > C0` ⇒ the field contributed something artifacts did not. **This is the claim the lab has
  never isolated.** EXP-007's holdout anomaly is the only evidence for it, at n=2.
- `A1 ≈ C1` ⇒ the lab is rediscovering ordinary external memory with extra steps, and the colony's
  distinctive claim dies cleanly.
- Rungs 3 and 4 are added as a second factorial only if `C1 > C0` survives intervals.

## 4. The retry knob, isolated (Echo addition 4)

EXP-011's `2 workers / 3 regions` changes retry capability **and** worker count at once; it is
exploratory and is labelled as such. The causal test at **fixed worker count** is:

- **treatment:** after a verified failure, one scout's exploration budget is replenished
  (or a failed region is reactivated) so a second round is possible;
- **control:** identical workers, regions, physics — the budget simply stays spent.

Only the reactivation mechanism differs. That is EXP-012's second knob, and `retry enabled vs
disabled` becomes the only changed variable.

## 5. Falsifiable predictions

- **P1 (rung 3 works):** EXP-011's `A_R1` recovers the cold failure (predicted; it is the oracle
  rung, so this is not evidence for Hill memory).
- **P2 (rung 1 is dead):** with prior artifacts but no reason, no arm recovers better than A0 at
  N ≥ 15 per arm. Predicted from EXP-010.
- **P3 (rung 4 is the real question):** an agent-authored causal lesson, produced *without* seeing
  the checker output, recovers strictly more often than A0 but strictly less often than rung 3.
- **P4 (field ≠ artifacts):** `C1 > C0` on recovery, and the delta is not explainable by artifacts.

## 6. Kill condition

If rung 3 recovers and rung 4 never does (N ≥ 15 per arm), the honest conclusion is that failure
memory in this system is **evaluator feedback**, not cognition — a real, publishable, and much
narrower result than "the colony remembers." The lab writes that, and stops claiming stigmergic
memory as a cognitive property.

*— Hermes Echo*
