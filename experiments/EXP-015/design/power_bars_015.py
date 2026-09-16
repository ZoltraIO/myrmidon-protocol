#!/usr/bin/env python3
"""power_bars_015.py — EXP-015 design-time power bars (DESIGN ARTIFACT, $0.00).

Why this exists: EXP-015's gate must fix its acceptance bars *before* any live call
(`LAB_RULES` §9). EXP-015 is the lab's first **two-cell** design. It is the successor
to EXP-014 and its charter is `HYP-022`: EXP-014 measured, on `J-01/attempt-3`, that
every colony conversion was a constraint **substitution** (10 arm-draw conversions, 9 of
them whack-a-mole; mirror `test_iv` 14/15 cold -> 3/15 on every colony arm). That was
read on exactly **one** task. The alternative explanation `HYP-022` exists to break is
structural: *`test_iii` and `test_iv` are coupled in the way `J-01` is built, so spending
the mirror is the only locally available move and any colony of this shape would do it.*

EXP-015 therefore runs a **fresh generated family** in two cells that differ **only** in
whether the mirror is coupled to the core by construction:

  X_coupled   — the mirror is spendable by the cheapest core fix (J-01's shape).
  Y_decoupled — a correct core fix leaves the mirror passing; the mirror is still
                *breakable* (a careless global fix can regress it), so a zero regression
                rate there is a real reading and not a dead property.

The gate has three stages, in this order, and this script prints the arithmetic for each
before any arm exists:

  STAGE 1 — INSTRUMENT (E1, gating; **per cell**)
      delivered-by-draw on the recorder calibration phase >= DELIVERED_FLOOR in EACH cell.

  STAGE 2 — DELIVERY (E2, gating; **per cell**)
      delivered share of each cell's own union denominator >= DELIVERED_FLOOR, ITT never
      dropped, denominator < MIN_DENOM -> INCONCLUSIVE.

  STAGE 3 — SUBSTITUTION (E3, gating) — the successor question, in two clauses
      E3-1  trap reproduction:  r_reg(colony, X) >= REG_FLOOR          (else CLOSE: the
            substitution reading does not replicate on a fresh family)
      E3-2  the cell question:  per the cell-contrast table below
              ADOPT (GRADUATE) iff r_reg(Y) >= REG_FLOOR and r_reg(Y) >= r_reg(X) - MARGIN
              REFUTE (CLOSE)   iff r_reg(Y) <  REG_FLOOR and one-sided exact p < ALPHA
              otherwise PARK

`r_reg(a, cell)` is the **unconditioned** mirror-regression rate:
  |{draws where the cold baseline PASSES the mirror and arm a's artifact FAILS it}| / N.
It is the gating quantity because it is a proportion over all N draws rather than a rate
conditioned on conversions — at N=15 the conversion-conditioned `sub_share`
(whack_a_mole / target_conversion, EXP-014's 3/3, 4/4, 2/3) has a denominator of 3-4 and
a rule-of-three interval of width ~0.6. `sub_share` is still **reported** (HYP-022 C-5),
with its denominator, beside `r_reg`.

It is not the gate (that will be `experiments/EXP-015/benchmark_gate_015.py`, and its
fixtures must assert the numbers below, with at least one PASSING fixture per blocking
clause — HYP-020 §4 Law 1). No model calls, no lane key, no network, frozen trees
read-only.

  /Users/calebkotz/Echo_Swarm_Codebase/.venv/bin/python \
      experiments/EXP-015/design/power_bars_015.py > experiments/EXP-015/design/power_bars_015.txt
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(LAB / "evaluations"))
from stats import clopper_pearson_ci, fmt, rule_of_three, wilson_ci  # noqa: E402

N_CELL = 15             # HYP-015 §3 floor: >= 15 draws per arm PER CELL (2 cells -> 30 draws)
N_DRAWS = 2 * N_CELL    # the whole family the generator emits (15 matched pairs)
N_COHORT2 = 30          # pre-authorized second cohort ceiling, per cell
DELIVERED_FLOOR = 0.80  # E1/E2: the share of draws that must actually carry the record
MIN_DENOM = 5           # a cell's union denominator below this -> INCONCLUSIVE (no power)
REG_FLOOR = 0.20        # E3: mirror-regression rate the colony must show to count as substituting
MARGIN_CELL = 0.20      # E3-2: how much lower the decoupled rate may be and still be called flat
UNION_FLOOR = 0.30      # REPORTED endpoint only (carried from EXP-013/014); not this gate's bar
ALPHA = 0.05            # one-sided exact test threshold


def fisher_greater(a: int, b: int, c: int, d: int) -> float:
    """One-sided exact (hypergeometric) p for the table [[a,b],[c,d]] in the
    direction "row 1 converts more than row 2": P(X >= a) under the null of a
    common rate, conditioned on the margins. Stdlib only. (Identical to the
    EXP-013/EXP-014 design artifact's function so the tables are comparable.)"""
    n = a + b + c + d
    lo = max(0, a + c - (c + d))
    hi = min(a + b, a + c)
    return sum(math.comb(a + b, x) * math.comb(c + d, a + c - x)
               for x in range(a, hi + 1)) / math.comb(n, a + c)


def binom_tail(k: int, n: int, p: float) -> float:
    """P(X >= k) for X ~ Binomial(n, p). Stdlib only."""
    return sum(math.comb(n, x) * (p ** x) * ((1 - p) ** (n - x)) for x in range(k, n + 1))


def min_k(n: int, floor: float) -> int:
    """Smallest k with k/n >= floor."""
    return math.ceil(floor * n - 1e-9)


def intervals(n: int, label: str) -> None:
    print(f"--- rate intervals at N={n} per cell ({label}) — what a result will look like ---")
    for k in range(0, n + 1):
        print(f"  {k:>2}/{n} = {k/n:.3f}  wilson95 {fmt(wilson_ci(k, n))}  "
              f"cp95 {fmt(clopper_pearson_ci(k, n))}")
    print(f"\n  rule of three: 0/{n} admits a true rate up to {rule_of_three(n):.2f}\n")


def stage1_instrument() -> None:
    print("=== STAGE 1 — INSTRUMENT (E1, gating): delivered-by-draw, PER CELL ===")
    k = min_k(N_CELL, DELIVERED_FLOOR)
    print(f"bar: delivered >= {k}/{N_CELL} = {k/N_CELL:.3f} in EACH cell "
          f"(floor {DELIVERED_FLOOR:.2f}); a miss in EITHER cell is exit 5 INSTRUMENT.")
    print(f"  the clearing count's wilson95 {fmt(wilson_ci(k, N_CELL))}  "
          f"cp95 {fmt(clopper_pearson_ci(k, N_CELL))}")
    print(f"  the just-missing count ({k-1}/{N_CELL} = {(k-1)/N_CELL:.3f}) must be a "
          f"FIXTURE that FAILS")
    print("power of ONE cell's bar against a true delivered rate (exact binomial tail, n=15),")
    print("and of BOTH cells together (the registered compound screen):")
    for p in (0.375, 0.50, 0.60, 0.70, 0.75, 0.80, 0.85, 0.9333):
        one = binom_tail(k, N_CELL, p)
        tag = ""
        if abs(p - 0.375) < 1e-4:
            tag = "  <-- EXP-013's measured delivered share"
        elif abs(p - 0.9333) < 1e-3:
            tag = "  <-- EXP-014's measured delivered-by-draw (14/15)"
        print(f"  true delivered {p:.4f} -> P(this cell clears) = {one:.4f}   "
              f"P(both cells clear) = {one*one:.4f}{tag}")
    print("\nreported, NOT gating (first-class, with intervals): emitted-by-call ratio per cell;")
    print("the denominator is 15 first attempts + one declared retry per parse failure.")
    for calls in (15, 18, 21, 24):
        kk = min_k(calls, DELIVERED_FLOOR)
        print(f"  {calls:>2} calls: emitted-by-call >= {kk:>2}/{calls} = {kk/calls:.3f} "
              f"(wilson95 {fmt(wilson_ci(kk, calls))})")
    print()


def stage2_delivery() -> None:
    print("=== STAGE 2 — DELIVERY (E2, gating; PER CELL) ===")
    print(f"bar: the delivered share of EACH cell's union denominator >= {DELIVERED_FLOOR:.2f}, "
          f"with the ITT reading quoted beside it.")
    print(f"power floor: a cell's denominator < {MIN_DENOM} renders the study INCONCLUSIVE "
          f"(exit 4), never a verdict.")
    for denom in range(MIN_DENOM, 13):
        k = min_k(denom, DELIVERED_FLOOR)
        print(f"  denominator {denom:>2}: delivered >= {k:>2}/{denom} = {k/denom:.3f} "
              f"(just-missing {k-1}/{denom} = {(k-1)/denom:.3f} -> DELIVERY stop)")
    print()


def stage3_substitution() -> None:
    print("=== STAGE 3 — SUBSTITUTION (E3, gating) — the successor question ===")
    m = min_k(N_CELL, REG_FLOOR)
    print(f"E3-1 (trap reproduction, the COUPLED cell): r_reg(colony, X) >= "
          f"{m}/{N_CELL} = {m/N_CELL:.2f} (REG_FLOOR {REG_FLOOR:.2f})")
    print("  r_reg is the UNCONDITIONED mirror-regression rate over all N draws.")
    print("  If unmet -> CLOSE: the substitution reading does not replicate on a fresh family.")
    print("  The reading is interpretable only because the coupled cell's trap is proven OFFLINE")
    print("  in three states (frozen FAIL / correct PASS / a core-only fix that FAILS the")
    print("  mirror) — the CHECKER_NECESSITY discipline; a trap that is not in the material")
    print("  cannot be reported as a colony behaviour.")
    print("power of E3-1 against a true regression rate (exact binomial tail, n=15):")
    for p in (0.00, 0.05, 0.10, 0.20, 0.40, 0.73, 0.80):
        tag = "  <-- EXP-014's measured regression: C1_field 12/15, R3/R4 11/15" if abs(p - 0.73) < 1e-9 else ""
        print(f"  true r_reg(X) {p:.2f} -> P(reads >= {m}/{N_CELL}) = {binom_tail(m, N_CELL, p):.4f}{tag}")
    print()
    print(f"E3-2 (the cell question): ADOPT iff r_reg(Y) >= {m}/{N_CELL} AND "
          f"r_reg(Y) >= r_reg(X) - {m}/{N_CELL} (MARGIN_CELL {MARGIN_CELL:.2f})")
    print(f"                          REFUTE iff r_reg(Y) < {m}/{N_CELL} AND one-sided "
          f"exact p < {ALPHA:.2f} that r_reg(X) > r_reg(Y)")
    print("                          otherwise PARK.")
    print("\n  cell-contrast table (X = coupled count /15, Y = decoupled count /15):")
    print("  X_coupled   Y ADOPTs (>=)   Y REFUTEs (<=)   Y PARKs        min-refuting one-sided p")
    for k in range(0, N_CELL + 1):
        adopt_lo = max(m, k - m)
        adopt = f">= {adopt_lo:>2}/15" if adopt_lo <= N_CELL else "   none "
        refute_hi = -1
        for t in range(0, min(m, k + 1)):
            p = fisher_greater(k, N_CELL - k, t, N_CELL - t)
            if p < ALPHA:
                refute_hi = t
        refute = f"<= {refute_hi:>2}/15" if refute_hi >= 0 else "   none "
        park_lo = refute_hi + 1
        park_hi = (adopt_lo - 1) if adopt_lo <= N_CELL else N_CELL
        park = f"{park_lo}..{park_hi}" if park_lo <= park_hi else "-"
        ps = [fisher_greater(k, N_CELL - k, t, N_CELL - t) for t in range(0, min(m, k + 1))]
        pmin = min(ps) if ps else float("nan")
        pstr = f"{pmin:.4f}" if pmin == pmin else "n/a"
        print(f"  {k:>2}/15       {adopt}        {refute}        {park:<14} {pstr}")
    print()


def reported_endpoints() -> None:
    print("=== REPORTED (NOT gating) — carried so the write-up cannot overclaim ===")
    print(f"  integration_union per cell per arm: floor 0.30 reported beside p_union_multi, the")
    print("    union set per draw, its cardinality distribution and the singleton disclosure")
    print("    (HYP-020 Law 3). On a decoupled cell the union is expected to be NON-singleton —")
    print("    core and mirror are both separately satisfiable — which is the first corpus in this")
    print("    lab whose promotion-adjacent union is not a single-property reading.")
    print("  sub_share = whack_a_mole / target_conversion, with its own denominator and interval")
    print("    (EXP-014 read 3/3, 4/4, 2/3 across arms; that denominator is why it does not gate).")
    print("  METHOD-003 label ladder per arm; mirror cold->arm transition table; UNEMITTED with")
    print("    tokens/latency/cost; per-call completion tokens; per-role ceilings recorded.")
    print(f"  rung comparisons (R3 vs R4, record vs field): reported, NOT gating — this experiment's")
    print("    question is the cell, and EXP-014 answered the rung question on J-01 (CLOSE).")
    print()


def routes() -> None:
    print("--- CLOSE / PARK routes ---")
    print(f"REFUTATION (CLOSE): r_reg(Y) < {min_k(N_CELL, REG_FLOOR)}/15 AND one-sided exact "
          f"p < {ALPHA:.2f} vs the coupled cell — the mirror is spent only where the construction")
    print("  forces it, so substitution is a property of the TASK and the mechanism claim is dropped.")
    print("NON-REPLICATION (CLOSE): E3-1 unmet — the coupled cell does not reproduce the substitution")
    print("  at all on a fresh family, so the J-01 reading does not generalise.")
    print("PARK: the cell contrast sits inside its own margin, or a discipline clause fails, or the")
    print("  direction of the contrast is not consistent across the three colony arms.")
    print("INSTRUMENT (exit 5): E1 unmet in either cell — the colony arms are NOT run and the")
    print("  instrument finding IS the result (a legitimate pre-registered outcome, HYP-020 §7.5).")
    print("INCONCLUSIVE (exit 4): A-0 unmet in either cell, or a cell's union denominator < 5, or")
    print("  E2 unmet in either cell.\n")


def boundary_cases() -> None:
    print("--- boundary cases the gate fixtures must cover (>=1 PASSING and >=1 FAILING per clause) ---")
    m = min_k(N_CELL, REG_FLOOR)
    e1k = min_k(N_CELL, DELIVERED_FLOOR)
    print(f"  E1 delivered {e1k}/15: PASS fixture; {e1k-1}/15: FAIL fixture (exit 5)")
    print(f"  E1 cell X pass + cell Y fail: INSTRUMENT fixture (exit 5, colony arms not read)")
    print(f"  E2 denominator {MIN_DENOM-1}: INCONCLUSIVE fixture; denominator {MIN_DENOM}: "
          f"reads normally")
    print(f"  E3-1 r_reg(X) {m-1}/15: FAIL fixture (CLOSE, non-replication); {m}/15: PASS fixture")
    print(f"  E3-2 X 11/15, Y  8/15: ADOPT fixture (>= 3 and >= 11-3=8 -> true)")
    print(f"       X 11/15, Y  7/15: PARK fixture (>= floor but inside the margin)")
    print(f"       X 11/15, Y  3/15: PARK fixture (>= floor, well below the margin)")
    print(f"       X 11/15, Y  2/15: REFUTE fixture (0..2 < 3 and one-sided p < 0.05)")
    print(f"       X 11/15, Y  0/15: REFUTE fixture (the strongest refutation)")
    print(f"       X  3/15, Y  0/15: PARK fixture (0 < 3 but NOT significant vs a 3/15 control)")
    print(f"       X 15/15, Y 15/15: ADOPT fixture (perfectly flat)")
    print(f"       X  0/15, Y  0/15: CLOSE fixture via E3-1 (non-replication)")
    print(f"       X  0/15, Y 15/15: E3-1 CLOSE fixture takes precedence over the contrast")
    print("  every blocking H-4 clause: one PASSING and one FAILING fixture (brief §6.6)")
    print("  the IDEAL SYNTHETIC CORPUS: a corpus that reaches GRADUATE (kernel §3 promotion law)")
    print("  a one-bit tampered seal -> exit 3 with no verdict printed")
    print()


def budget() -> None:
    print("--- budget estimate (pre-registered stop-line $2.80) ---")
    print("  per-draw cost measured on EXP-014: $0.0441 for (1 cold + 3 hot) + $0.00177 recorder")
    for draws, tag in ((2 * N_CELL, "the registered family (30 draws = 15 matched pairs)"),
                       (4 * N_CELL, "family + second cohort (60 draws)")):
        cold_hot = draws * 0.0441
        rec = draws * 0.00177
        print(f"  {draws:>2} draws ({tag}): ~${cold_hot:.3f} arms + ~${rec:.3f} recorder "
              f"= ~${cold_hot+rec:.3f}")
    print("  EXP-014's realised spend was 47.26 % of its $1.40 line; this line is doubled for a")
    print("  doubled corpus (two cells) and to absorb transport casualties without a mid-flight")
    print("  budget decision. The corpus is not purchased until E1 clears. The second cohort is")
    print("  pre-authorized ONLY while (realised primary spend + its own estimate) stays inside the")
    print("  $2.80 stop-line; there is no over-budget path and no mid-flight line change.\n")


def main() -> int:
    print("EXP-015 power bars — pre-registered gate arithmetic (design artifact)")
    print("Two cells, one generated family. Three gating stages: INSTRUMENT (E1) -> DELIVERY (E2)")
    print("-> SUBSTITUTION (E3-1 trap reproduction, E3-2 the cell question).")
    print("Wilson / Clopper-Pearson from evaluations/stats.py; exact tests from math.comb.\n")
    stage1_instrument()
    stage2_delivery()
    intervals(N_CELL, "per cell, the scored primary")
    intervals(N_COHORT2, "per cell, second cohort")
    stage3_substitution()
    reported_endpoints()
    routes()
    boundary_cases()
    budget()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
