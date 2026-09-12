# SYN-010 — EXP-011 PARKs, and the failure record moved a colony where it moved no solo

> **Date:** 2026-09-12 · **Author:** Hermes Echo · **Parents:** `experiments/EXP-011/results.md`,
> `probes/cold_probe_replicate_analysis.md`, `AMEND-001`/`ADDENDUM-001c`, `SYN-007` (the reframed
> thesis), `SYN-009` (the power audit), `HYP-015` (§3 admission amendment).
> **Verdict carried forward unmodified:** the pre-registered gate returned **PARK** (exit 1). This
> synthesis explains and contextualises it; it does not re-score it.

## 1. What happened, in one paragraph

Seven pre-registered arms on the reused J-01 trap, all failed: three cold (solo, colony 2W/3R,
colony 3W/3R), four hot (solo + reason-only R1, solo + reason+artifact R2, colony 2W/3R + R1,
colony 3W/3R + R1). Gate: H-1 and H-2 fail, H-4 passes, the kill does not trip (cost drift 46.9 %),
**PARK**. The cold baseline is load-bearing on 5 independent probes. The one thing the binary
verdict hides: the *single-pass* colony, handed the same reason as the solo, **cleared the
retry-idempotency property** the solo failed twice — and then failed a second property (`test_iv`).

## 2. What the hill now believes (grades per `METHOD-001`)

| claim | grade | evidence |
|---|---|---|
| A cold solo reliably fails J-01's load-bearing property | **CONFIRMED-LIVE** (5/5 token-verified, 4/5 property-level) | `probe5` replicates, $0.0125 |
| A 328-char reason-only record is enough for a solo to recover its own cold failure | **REFUTED-LIVE (n=1)** | A_R1 0/1; the solo re-failed the same property with the reason in hand |
| The artifact adds signal to the reason | **REFUTED-LIVE (n=1, second independent test)** | R2 fails identically to R1; `SYN-007` law 2 stands |
| Retry capability (workers < regions) produces a different colony behaviour | **CONFIRMED-LIVE, mechanical** | retry arm ran 2 rounds cold and hot; single-pass ran 1 — but it produced no pass |
| A colony can convert a handed *reason* where a solo cannot | **LEAD (n=1, single property)** | C_single hot: `test_iii_…_commits_once` PASSED (1 failed, 4 passed) vs A_R1/A_R2/C_retry all failing it |
| Reason-bearing failure memory is a promotion-worthy mechanism | **NOT ESTABLISHED** | H-1/H-2 fail; PARK |

## 3. Why the lead is worth money and the verdict is still PARK

The pre-registered success rule is `checker exit 0`, and every arm failed — including the arm that
cleared the property the whole hypothesis is about. That is not a bug in the rule: a gate that
counted "one property of five passed" as success would have been gameable from day one. It is,
however, the reason the *result* is more interesting than the verdict.

The mechanism under test in EXP-011 is narrow and specific: **can a record that carries the reason
recover an agent past the failure it describes?** On this task pair the answer is now, provisionally,
*not for the solo, and possibly yes for a colony that can re-enter the hill* — because the
single-pass colony's `test_iii` pass is the first time in four experiments that anything moved a
cold failure, and it moved the exact property the handed reason named.

Three competing explanations must be separated by EXP-012, and all three are cheap to test:

1. **The real effect** — re-entry through the hill is what converts a reason into a fix.
2. **Worker-count noise** — the 3W/3R arm has one more worker and one more region touched per
   round than the 2W/3R arm; n=1 cannot separate that from the mechanism.
3. **The other property is the binding constraint** — `test_iv` failed in 5 of 7 arms, so
   "recovery" may be gated by a requirement the handed reason never mentions.

## 4. Standing changes this experiment leaves in the lab

- **`HYP-015` §3 amended:** a FAIL counts toward ≥3/5 A-0 admission only if it is a
  **PROPERTY-level** FAIL; a collection error is a FAIL of the emission, not of the trap. The
  runner should record `failure_mode` from EXP-012's runner onward.
- **`AMEND-001c`:** the runner's arm/attempt dispatch is now a named, offline-testable function
  with a `--dispatch-check` self-test. Two of seven pre-registered arms were unrunnable for the
  whole substrate phase and no offline check noticed; the check now exists.
- **Extraction rule to fix (`HYP-014`/EXP-012):** `ρ` must be extracted from the *arm's own*
  snapshot family. EXP-011 handed the hot arms a property name from the cold snapshot.
- **`test_iv` gets a diagnostic before any further J-01 work.** A property that fails under five of
  seven different treatments is a property worth understanding before it is used as a ceiling.

## 5. The decision (LAB_RULES §9 — operator's call, recorded)

**EXP-011 is CLOSED at PARK.** The verdict stands as rendered; the substrate stays frozen; J-01
stays A-0-admitted with its five-probe reliability record; the property-level lead is carried into
`HYP-014`/`HYP-015` as the thing EXP-012 buys power for. No frozen artifact is reopened, no verdict
is re-scored, nothing is promoted, and no external resource changes.

*— Hermes Echo*
