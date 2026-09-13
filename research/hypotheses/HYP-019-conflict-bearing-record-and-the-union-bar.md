# HYP-019 — A conflict-bearing record trades target conversion for clean conversion

> **Opened:** 2026-09-13 from `SYN-012` §7 (*"the next experiment should test whether a conflict-bearing
> record (rung 4) can satisfy the union"*), `HYP-014` §5 `P3` (rung 4 is the real question), and the
> `test_iv` diagnostic's "mirror, not ceiling" reading.
> **Tested by:** EXP-013 (`experiments/EXP-013/brief.md`, pre-registered).
> **Grade target:** REPLICATED-LIVE at N=15 per arm with intervals; higher only with the second cohort.

## 1. Claim

**Two records that name the same failure move the artifact differently: a record that names the *failed
property* (rung 3) licenses the cheapest path to that property — which, on a mirrored-constraint trap, is
the sacrifice of its coupled mirror — while a record that additionally states the *coupling* between the
two (rung 4, agent-authored) licenses a joint solution. So rung 4 should convert the target property
*less* often than rung 3 and convert it *cleanly* more often.**

This is a claim about the **shape of the endpoint profile**, not about more-vs-less capability. It exists
because the lab has now watched five conversions and every one of them but one bought `test_iii` with
`test_iv` (`SYN-011` appendix, `SYN-012` §2). A property name is an instruction to move *one* number; a
coupling statement is an instruction about the *relationship* between two.

## 2. Why this is the next question and not another rate estimate

`SYN-012` §7: *"the trap may be undefeatable for a reason that is now measurable: `test_iii` and `test_iv`
are mirrors, and no arm has satisfied both together except once."* If that reading is right, then adding
more draws to a property-naming record buys interval precision on a mechanism that cannot work. The
variable that could work — the record's **content** — is the one the lab has not varied.

## 3. Falsifiable predictions

- **P1 (the gate).** `p_union(rung 4) > p_union(rung 3)` at N ≥ 15 draws/arm, meeting the pre-registered
  floor and one-sided exact test in EXP-013 §6.3.
- **P2 (the trade, and the interesting part).** `p_target(rung 3) ≥ p_target(rung 4)` while
  `p_clean(rung 4) ≥ p_clean(rung 3)`. If the treatment simply lifts every endpoint, P2 is false and the
  claim in §1 is wrong even if P1 holds — "conflict-bearing records are better" is *not* this hypothesis.
- **P3 (dose).** On the draws where the recorder's structured field names the coupled mirror, clean
  conversion is higher than on the draws where it does not (`rung4_uncoupled`). Reported as OBSERVED; the
  gating arm is intention-to-treat over all draws.
- **P4 (attribution).** `p_union(rung 4) > p_union(C1)` where `C1` is the same colony geometry with **no**
  handed record — otherwise the field, not the record, is doing the work and the record block is decoration.

## 4. Kill condition

At N ≥ 15 per arm with intervals: the union bar is satisfied on **no** draw in either `rung 3` or `rung 4`,
or `rung 3` satisfies it significantly more often than `rung 4` (the refutation route). Then the record's
content is not the variable, the mirrored-constraint reading of the trap is closed, and the lab stops
claiming the record rung as a mechanism. Written plainly, in the synthesis and to Kail. That is a
successful application of the hypothesis, not a failed experiment.

## 5. What would make this hypothesis vacuous, stated in advance

The union bar (union of constraints solved by *any* arm on the draw, satisfied by one artifact with no
regression) is **N/A** when no arm improved anything on that draw and **non-comparable** when the cold
baseline is COLLECTION/CRASHED — the auditor now reports both states explicitly rather than as `True`
(`SYN-012` §4). EXP-013's gate must read the union bar **per draw** with its denominators and report the
N/A rows, or this hypothesis would be "tested" on empty unions and pass for the wrong reason. The bar
must also include the target property: a union satisfaction that excludes the property the record named
is a different (and weaker) event and is labelled separately.

*— Hermes Echo*
