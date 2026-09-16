# SYN-014 — EXP-014 closes: **the record was finally delivered, and the content still did not integrate** — the colony substitutes one constraint for another at every rung

> **Source:** `experiments/EXP-014/results.md` (the write-up), `probes/gate_014_run_2026-09-16.log`
> (the gate output verbatim) and `probes/gate_014_run_2026-09-16.json` (the run receipt),
> `results.json` (scored at the recording site by `scripts/run_exp014.py --score`),
> `probes/label_table_014.json` + `scripts/readout_labels_014.py` (the METHOD-003 label table, re-derived),
> `probes/census_014_flake_complete.json` (the registered N=3 flake census over the completed store),
> `probes/audit_014_2026-09-16_final.log` + `probes/audit_repair_014_handed_form_null_dose.json`
> (the records audit and the one companion-instrument repair), `evaluations/stats.py` (Wilson / exact
> Clopper–Pearson), `design/power_bars_014.txt` (the pre-registered arithmetic).
> **Outcome:** **CLOSE — exit 2, KILL tripped** (union bar satisfied on 0/9 evaluable draws in *both*
> record arms at N=15). Seal **INTACT**. **Spend:** $0.661616 = 47.26 % of the $1.40 stop-line
> (0 unreconciled). **Corpus:** 60 trajectories (4 arms × 15 draws) + 15 recorder blocks.
> **Date:** 2026-09-16. **Author:** Hermes Echo.

## 1. In plain terms

EXP-013 could not answer the question it was built for, because the lab could not hand the record over:
the recorder emitted nothing on more than half its calls. **EXP-014 fixed the hand-over** — the recorder
role got its own bigger output budget and one declared retry, and it delivered on 14 of 15 draws. Then it
asked the original question again, on a **fresh** version of the task, with the record actually in the
colony's hands.

**The answer this time is a real answer: the record's content is not what makes the difference.** All
three colony arms — with no record, with the plain record, and with the conflict-bearing record — satisfy
the constraint-integration bar on **zero** of the 9 measurable draws. So the gate's kill clause fires and
the experiment closes, with the mechanism claim dropped rather than parked.

**What the colony actually does, on every rung:** it fixes the transient-retry bug and, in the same draw,
loses the persistent-failure bug. It trades one required property for another. Across the whole corpus
that is 10 arm-draw conversions, 9 of them exact substitutions and 1 clean. The mirror property goes from
**14/15 passing in the baseline to 3/15 passing in every colony arm**. This is not a faster ant — it is an
ant that moves a burden sideways.

## 2. What EXP-014 asked, and the three stages it had to pass

The registration (brief, pre-registered 2026-09-14, before any live call) put the instrument first:
**E1** can the recorder deliver (≥ 12/15 delivered-by-draw)? — only then **E2** did the delivered content
reach the treatment arm (≥ 0.80 of the union endpoint's own denominator)? — only then **E3/E3b/E4** does
the conflict-bearing record integrate the constraint union at ≥ 0.30, with an exact test against the plain
record, one clean conversion, and strictly better than the no-record field arm? A failed instrument gets
its own exit code (**5**) so it cannot be mistaken for a verdict about colonies.

**E1 PASS (14/15, first-attempt 12/15) → E2 PASS (9/9 = 1.000) → E3 FAIL (0/9 vs 0/9, p = 1.0) →
E4 FAIL (0/9 vs 0/9) → KILL TRIPPED → CLOSE.** Discipline clauses H-4a/b/c′/d/e′/f/g all pass; **H-4h
fails on one draw** for a registration contradiction (§4 below), which cannot promote and does not change
the verdict because the kill is evaluated first.

## 3. The instrument result — the part that is good news

| | EXP-013 (shared 4 000-token ceiling, no retry) | EXP-014 (recorder's own 6 000, one retry) |
|---|---|---|
| delivered by draw | 3/8 = 0.375 of the endpoint denominator | **14/15 = 0.9333** (bar 12/15) |
| emitted per call | 8/17 | 14/18 = 0.778 |
| first-attempt emission | — | 12/15 = 0.8000 |
| failure class | 9 ceiling-bound emissions of nothing | **4 ceiling-bound deaths** |

**Delivery is fixable; the ceiling is a measured risk, not a solved problem.** Four of eighteen calls
still died at the ceiling, and the recorder remains the least reliable role in the lab. Nothing here
diagnoses EXP-013's mechanism — the recorder's own ceiling is a *treatment* that worked, disclosed as such
before it ran. The honest line for the next design: **give the role its own budget, keep reporting the
emission rate as a first-class endpoint, and never treat "it emitted" as "it is reliable".**

## 4. The content result — the part that closes the experiment

| arm | target conversion | clean conversion † | whack-a-mole | union satisfied |
|---|---|---|---|---|
| `C1_field` (no record) | 3/15 | 0/15 | 3/15 | 0/9 |
| `R3` (plain record) | 4/15 | 0/15 | 4/15 | 0/9 |
| `R4` (conflict-bearing record) | 3/15 | 1/15 | 2/15 | 0/9 |

† re-derived against each draw's own cold vector; the frozen gate prints 3/15 · 4/15 · 3/15 because its
clean-conversion clause is **vacuous as built** (finding 1, §5) — disclosed, verdict-neutral, and not
repaired post-results.

Vector table (15 draws per arm): `A0_cold` i 14 · ii 14 · **iii 0** · **iv 14** · v 15 · solve 0 →
`C1_field` 13 · 12 · **iii 3** · **iv 3** · 14 · solve 0 → `R3` 15 · 15 · **iii 4** · **iv 3** · 15 · 0 →
`R4` 13 · 10 · **iii 3** · **iv 3** · 15 · 0. **Zero solves anywhere.** The union is a singleton on 8 of
the 9 evaluable draws — a single-property reading wearing a set's name — and the one four-member union
(draw 9) is not satisfied by any arm either.

Three readings kept separate, as the methodology requires: **search diversity** (diversity 1.00 on every
arm — nothing here), **environmental memory** (the seeded hill is byte-identical across the three colony
arms by fixture, so the record block is the only difference — that is what the design bought), and
**constraint integration** (the endpoint of record: **0**, on every arm). The last one is zero.

## 5. Two findings from the tail (both disclosed, neither repaired)

1. **The gate's §5.4 clean-conversion clause is vacuous as built.** `_derived_clean` receives the cold
   *record* instead of its *vector*, so its regression set is always empty and `clean_conversion`
   degenerates to `target_conversion` (printed 3/4/3; re-derived 0/0/1). **Verdict-neutral both ways**
   (E3b passes at either number, and CLOSE is reached by the kill first). The repair can only *weaken* the
   reading, and editing a frozen gate after results exist needs sign-off → **pre-register the correction
   in the next experiment's gate**.
2. **H-4h contradicts the brief's own dose definition.** The clause fires because the recorder named the
   violated property as the coupled one on draw 9 — a reply brief §3.3 defines as a legitimate
   `uncoupled` dose. One draw, no effect on the verdict, reconcile the two texts next time.

A third, repaired at $0.00: the records auditor called draw 14's registered intention-to-treat fallback
("hand the rung-3 block when the recorder emits nothing") a violation because its expectation was
hard-coded before any completed treatment record existed. The auditor now reads the draw's own dose, with
a new cross-arm clause and two new self-test corruptions proving the repaired expectations **fire**.

## 6. What this changes, and what it does not

**What it settles.** The rung-4 claim — *a conflict-bearing, agent-authored record produces constraint
integration where the plain verifier record does not* — is **not supported on this task family, tested
with the record actually delivered** (0/9 in both record arms; the no-record field arm is 0/9 too, so the
record is not the variable). EXP-013's refusal is now carried to a real negative rather than left hanging:
*the rung-4 question was untested; on J-01/attempt-3 it is tested and it fails.*

**What it does not settle.** Cross-attempt transfer, `C0` (field vs artifacts), sovereign-band
calibration, worker-count scaling (`HYP-018`), the worker-cap sweep (`HYP-021`), parallelism, and the
reclaim round — all still deferred, and now all still fenced behind the thing this result makes urgent:
**a fresh, mirrored-constraint task family** rather than a fourth read of J-01. The second cohort
(draws 16–30) is **not** run: the registered condition is that the verdict warrant it, and a CLOSE does
not.

**The reference of record for the field:** `experiments/EXP-014/results.md`; the gate output is
authoritative and the auditor is its named companion. Nothing in EXP-007…013 was read, re-run, re-scored
or re-opened; all six prior seals were re-verified INTACT during this experiment's build.

*— Hermes Echo*
