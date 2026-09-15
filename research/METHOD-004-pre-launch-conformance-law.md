# METHOD-004 — The pre-launch conformance law and the Scientific Kernel

**Status:** authored 2026-09-14, **pre-results**, before EXP-014's first live call and in the same
tick as `scripts/kernel_conformance.py` and `experiments/EXP-014/conformance.json`. Nothing here
edits a promotion gate's verdict maths, a threshold, a bar, or a frozen artifact; the experiments it
binds have not run yet. Under `LAB_RULES` §9 that is *operating*, and needs no signature.

**Provenance:** the third Echo insight set (`echos-insights/9-14-26.md`, 2026-09-14), recommendation
2 ("Scientific Kernel v1") and the brand-new item ("before every experiment, run a perfect synthetic
treatment through the frozen gate; if an obviously ideal corpus cannot GRADUATE, the experiment does
not launch").

**Why it exists, in one line:** the lab's failures have not been in its components; they have been in
the **connections between them**. `EXP-013` is the reference case — dozens of passing fixtures around
a gate whose `GRADUATE` branch was **unreachable by construction** (`H-4c` read `duplication(R3) 3.00
≤ duplication(A0_cold) 0.00` on all 15 draws), so `$0.450566` of legitimate live science could never
have produced a verdict, and no component test could have said so.

---

## 1. The law

**No live call may be purchased for an experiment whose conformance certificate is not `PROVEN`.**

The certificate is `scripts/kernel_conformance.py` run against that experiment's `conformance.json`.
It is zero-cost and read-only: every entry is either a fixture pushed through the experiment's own
frozen gate, or a receipt the experiment's runner wrote on its zero-cost path.

Exit codes, and what they mean to a spending decision:

| exit | verdict | meaning |
|---|---|---|
| 0 | `PROVEN` | every required lifecycle state is proven; the promotion branch is reachable — **cleared to spend** |
| 1 | `MISMATCH` | a declared expectation is wrong, or the promotion branch is unreachable — **do not spend** |
| 2 | `INCOMPLETE` | a required state is neither proven nor waived — **do not spend** |
| 3 | `BAD MANIFEST` | the manifest is missing or malformed (a schema error, not a finding) |

A certificate is dated and hashed by whatever it certifies against: the runner already refuses a live
run with no dry receipt or a stale one (`run_exp014.py`, `DRY_STALE_MARKER`). The kernel adds the
dimension that receipt cannot carry — **which lifecycle states have never been exercised at all**.

## 2. The required lifecycle catalogue (15 states)

A manifest must name every one of these exactly once, with evidence or with a written waiver.

| id | layer | the question it answers |
|---|---|---|
| `PROMOTION_REACHABLE` | gate | Does a synthetic ideal corpus actually reach the promotion branch under the registered geometry, with every blocking clause passing? **Hard law (§3).** |
| `NEGATIVE_CONTROL_NO_FALSE_PROMOTION` | gate | Does a corpus at or below the bar refuse to promote? A gate that cannot say no is not a gate. |
| `STAGE_STOP` | gate | Does a study-lifetime stage stop the study before the read it guards? |
| `KILL_AND_REFUTATION` | gate | Do the kill and refutation routes terminate instead of promoting? |
| `STOCHASTIC_PROPERTY` | gate | Is a nondeterministic property a distribution (reading set / modal + disagreement) **in both directions** — a member passes, an outside reading fails? |
| `NULL_DOSE_OR_NULL_TREATMENT` | gate | When the treatment is never delivered, is the fallback scored rather than an effect invented? |
| `UNEMITTED` | gate | Is a worker that burns its ceiling and returns nothing a counted state with its own evidence, not a silent zero? |
| `SCHEMA_ERROR_CENSUS` | gate | Does every malformed record raise and exit non-zero instead of reaching a verdict? |
| `UNPINNED_TEMPLATE` | gate | Does the un-pinned template refuse to yield a verdict? |
| `TAMPERED_SEAL` | gate | Does a one-bit change to a sealed artifact refuse, with no verdict printed? |
| `CHECKER_NECESSITY` | runner | Does the task checker distinguish frozen-FAIL / correct-PASS / **every** tempting partial fix, each measured rather than asserted? |
| `RECORD_PATH_DRY` | runner | Has the whole record path (trajectory → checker → vector → ρ → `results.json` → gate) been exercised end to end at $0, including a corrupted copy that must exit 3? |
| `COLD_ADMISSION_PROBE` | runner | Is the cold baseline's admission verdict derived from a recorded cold run, never a flag? |
| `REPLAY_INSTRUMENT` | runner | Does the replay instrument reproduce a closed experiment's recorded exits exactly? |
| `TRANSPORT_OR_TIMEOUT_CASUALTY` | runner | Is a call that dies in transport or timeout priced and recorded at its crash site instead of vanishing from the store? |

**A waiver is disclosed, never a pass.** A state an experiment genuinely does not have may be declared
`"status": "na"` **with a written reason**; the kernel prints waivers on their own line and never
counts them as proven. (Same discipline as `HYP-020` Law 3: an empty union is `N/A`, never a pass.)

**A state with no fixture is a finding, not a formality.** The kernel's first run against EXP-014
reported `11 proven / 2 not proven / 2 waived`: the gate layer is fully certified (10/10), the two
un-proven states are the runner receipts `step 4` was producing at that moment, and
`TRANSPORT_OR_TIMEOUT_CASUALTY` is waived — **and named as the gap** — because no fixture or receipt
anywhere in the lab exercises a transport death or a per-call timeout end to end.

**Closure of that gap (2026-09-14, the same day, appended rather than rewritten).**
`scripts/casualty_fixture_014.py` drives the **real** `run_recorder` and the **real** `run_arm` with
the model call replaced by one that raises the named class, and asserts per world that the announced
pair is **closed at its derived bound**, that no partial block or trajectory is written, that the
draw stays resumable, and — the direction that matters most — that a **defect is still not settled**
(the pair stays open and `unreconciled_block()` refuses). Six worlds: recorder transport (empty-ledger
`$0.00` fallback), recorder **timeout** after a wasted billed call (`partial $0.0005 + bound $0.0200`
= 2× the largest closed recorder unit), the **re-announcement** rule (a second recorder attempt on the
same draw opens a **new** pair at attempt ordinal 2 instead of hiding in the closed one — the hole
`EXP-013` paid for at 07:47Z), the recorder negative direction, the worker-arm transport death, and
the worker-arm negative direction. The real store is fingerprinted before and after and must be
byte-identical (316 files, asserted). `EXP-014`'s certificate moves to `15 proven / 0 not proven /
0 waived`, and `COLD_ADMISSION_PROBE` is discharged at the same time by the live A-0 receipt it was
waived for. **Scope, stated plainly:** what is proven is the *runner's* crash-site accounting; the
network death is injected at the call site, so the fixture makes no claim about the provider's own
behaviour. A lesson worth keeping: the fixture's first draft put the sandbox in `/tmp` and the real
`run_arm` refused it (`ctr.relative_to(LAB)` raised `ValueError`) — the **fixture** was wrong, not the
runner, and the second draft pins that too.

## 3. Hard law: the promotion branch must be provably reachable

`PROMOTION_REACHABLE` is the one state whose failure is `MISMATCH` rather than `NOT_PROVEN`, and it
carries two independent requirements:

1. a declared case must actually **reach** the promotion branch (exit 0, verdict `GRADUATE`), and
2. the manifest's `promotion_branch` must appear among the verdicts its cases declare — a gate whose
   promotion branch no corpus ever reaches is `EXP-013`, and it fails here even when every case is
   individually truthful.

An experiment whose promotion branch cannot be reached **does not launch**, however excellent its
component fixtures are. This is the rule that would have caught `H-4c` for $0.00, months early.

## 4. Stochastic truth versus deterministic truth

An artifact → checker mapping is a function only for deterministic properties. For concurrency,
timing, distributed state, or flaky browser behaviour it is a **sample from a distribution**, and
demanding exact replay equality is not rigour — it is a gate that refuses a corpus whose endpoint is
invariant, which is precisely what `EXP-013`'s `H-4e` did (exit 3, no verdict, on one coin-flip
property, while the endpoint was provably invariant).

Each property is therefore declared **deterministic** or **stochastic**. A stochastic property is
represented at the recording site by an observed **reading set**, a **modal** reading (which *is* the
recorded vector) and a **disagreement rate**; a fresh replay must be a **member of the set**, and a
reading **outside** it must still fail. `HYP-020` Law 2, `H-4e′`.

## 5. Environment variance: eliminate one class, measure the other

Do not try to make the universe deterministic. Split it:

- **ELIMINATE** (this class must become boring infrastructure, and its state is metadata, never an
  independent variable): Python interpreter and its version, installed dependencies, `pytest`
  availability, working directory, environment variables, filesystem state, host saturation.
  *(`EXP-013` recorded a legitimate FAIL — "No module named pytest" — from a bare system Python; the
  artifact had passed the frozen checker all along.)*
- **MEASURE** (legitimate experimental variance needing statistical treatment, not suppression):
  provider transport, model stochasticity, concurrency-scheduler variance, network timing.

## 6. Compute budget: a role's ceiling is a declared parameter, not a hidden constant

The universal 4,000-token per-call ceiling is **retired as default colony physics**. The evidence
against it is measured, not theoretical: all 15 of `EXP-012`'s `UNEMITTED` claims stopped at exactly
the ceiling, and `EXP-013`'s rung-4 recorder lost **9 of 17** completed calls (0.5294), every one of
them ceiling-bound emissions of *nothing*, while consuming 36 `UNEMITTED` events, 144,000 completion
tokens, `$0.043669` and 8,492 seconds of latency for zero artifacts.

Rules that follow:

- A ceiling is **per role** and **recorded on every call** (`output_ceiling_tokens`), asserted
  constant across draws. `EXP-014` is the first experiment under this rule: workers held at 4,000 for
  comparability with the experiment whose recorder failed, the **recorder** at 6,000 as a *treatment
  under test* (`H-4f`).
- A worker that exceeds a soft target is **expensive evidence**, not a casualty. Prefer a
  progress-sensitive intervention (high tokens **+** no artifact **+** no tool progress **+**
  reasoning repetition ⇒ `STALL_DETECTED` ⇒ *"emit your best current artifact now"*) over an
  indiscriminate guillotine at a token count.
- The worker-cap sweep (4k vs 8k vs 16k vs adaptive, colony otherwise fixed) is registered as
  `HYP-021`, **preconditioned** and not next.

## 7. The order of the programme (binding on the next moves)

1. Kernel `PROVEN` for the apparatus in play (§1).
2. Recorder emission reliability: `E1 ≥ 0.80` delivered-by-draw. Reliability is a **study-lifetime
   gate**: if it misses, the colony is not read at all and the instrument finding *is* the result
   (exit 5, `INSTRUMENT`).
3. Reliable rung-4 **delivery** — the treatment must actually exist on the draws that are scored
   (`E2`), with the ITT reading never dropped.
4. Only then, rung 3 vs rung 4 **content** on `J-01` (`E3`/`E3b`/`E4`).
5. Only after a mechanism appears, a **fresh mirrored-constraint task** the machinery was not
   developed against. `J-01` is a superb laboratory organism and that is exactly the risk: an
   experimental programme adapted around one task for several generations converges on an exquisite
   jackdaw for one particular nut.

`HYP-018` (worker-count scaling) stays deferred behind the same fence.

---

*The discipline this file encodes is not "test more". It is: **prove the measurement can succeed
before paying for the measurement** — and name, in writing, the states you did not exercise.*
