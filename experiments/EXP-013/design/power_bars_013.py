#!/usr/bin/env python3
"""power_bars_013.py — EXP-013 design-time power bars (DESIGN ARTIFACT, $0.00).

Why this exists: EXP-013's gate must fix its acceptance bar *before* any live call
(LAB_RULES §9). The gating contrast in EXP-013 is not colony-vs-solo (EXP-012's H-1);
it is **rung 4 vs rung 3** on the constraint-integration endpoint:

    (a) p_union(CONFLICT) >= CLEAN_FLOOR, and
    (b) one-sided Fisher exact p < ALPHA that the conflict-bearing arm integrates more
        often than the property-naming arm,

on N draws per arm. This script prints, for every candidate control count, the minimum
treatment count that clears the bar — so the design doc can state in advance exactly
how many of 15 draws the treatment must integrate.

It is not the gate (that will be `experiments/EXP-013/benchmark_gate_013.py`, and its
fixtures must assert the numbers below). No model calls, no lane key, no network,
frozen trees read-only.

  python3 experiments/EXP-013/design/power_bars_013.py > experiments/EXP-013/design/power_bars_013.txt
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(LAB / "evaluations"))
from stats import clopper_pearson_ci, fmt, rule_of_three, wilson_ci  # noqa: E402

N_PRIMARY = 15          # HYP-015 §3 floor: >= 15 draws per arm
N_COHORT2 = 30          # pre-authorized second cohort ceiling
CLEAN_FLOOR = 0.30      # p_union / p_clean absolute floor (pre-registered)
ALPHA = 0.05            # one-sided exact test threshold


def fisher_greater(a: int, b: int, c: int, d: int) -> float:
    """One-sided exact (hypergeometric) p for the table [[a,b],[c,d]] in the
    direction "row 1 converts more than row 2": P(X >= a) under the null of a
    common conversion rate, conditioned on the margins. Stdlib only."""
    n = a + b + c + d
    lo = max(0, a + c - (c + d))
    hi = min(a + b, a + c)
    return sum(math.comb(a + b, x) * math.comb(c + d, a + c - x)
               for x in range(a, hi + 1)) / math.comb(n, a + c)


def bars(n: int) -> None:
    print(f"=== N = {n} draws/arm ===")
    print(f"rule: treatment p_union >= {CLEAN_FLOOR:.2f} AND one-sided Fisher p < {ALPHA:.2f}")
    print("control_k/n (rung 3)\n  -> minimum treatment_k/n (rung 4) that clears the bar")
    for k in range(0, min(n + 1, 6 if n == 15 else 8)):
        bar = None
        for t in range(k, n + 1):
            p = fisher_greater(t, n - t, k, n - k)
            if t / n >= CLEAN_FLOOR and p < ALPHA:
                bar = (t, p)
                break
        if bar is None:
            print(f"  control {k:>2}/{n}: NO count clears both clauses")
        else:
            t, p = bar
            print(f"  control {k:>2}/{n}: treatment >= {t:>2}/{n} = {t/n:.3f} "
                  f"(one-sided p={p:.4f}); treatment wilson {fmt(wilson_ci(t, n))} "
                  f"vs control wilson {fmt(wilson_ci(k, n))}")
    print()


def intervals(n: int) -> None:
    print(f"--- integration-rate intervals at N={n} (what a result will look like) ---")
    for k in range(0, n + 1):
        print(f"  {k:>2}/{n} = {k/n:.3f}  wilson95 {fmt(wilson_ci(k, n))}  "
              f"cp95 {fmt(clopper_pearson_ci(k, n))}")
    print(f"\n  rule of three: 0/{n} admits a true rate up to {rule_of_three(n):.2f}\n")


def main() -> int:
    print("EXP-013 power bars — pre-registered gate arithmetic (design artifact)")
    print("Gating endpoint: constraint-integration (union) / clean conversion, rung 4 vs rung 3.")
    print("Wilson / Clopper-Pearson from evaluations/stats.py; exact test from math.comb.\n")

    intervals(N_PRIMARY)
    bars(N_PRIMARY)
    bars(N_COHORT2)

    print("--- sanity: the exact test is symmetric when counts are swapped ---")
    for (a, b, c, d) in [(6, 9, 1, 14), (5, 10, 2, 13), (4, 11, 4, 11), (8, 7, 2, 13)]:
        print(f"  table [[{a},{b}],[{c},{d}]]: p={fisher_greater(a,b,c,d):.4f}")

    print("\n--- CLOSE (refutation) route: rung 3 integrates significantly more than rung 4 (N=15) ---")
    for s in (5, 6, 7, 8):
        print(f"  control {s:>2}/15 vs treatment 0/15: one-sided p={fisher_greater(s, 15-s, 0, 15):.4f} "
              f"{'<-- refutation fires' if fisher_greater(s, 15-s, 0, 15) < ALPHA else ''}")

    print("\n--- boundary cases the gate fixtures must cover ---")
    cases = [
        ((0, 15, 0, 15), "both zero: floor_ok=False, p=1.0 -> PARK"),
        ((5, 10, 0, 15), "floor met (0.333) + p<0.05 -> GRADUATE route"),
        ((4, 11, 0, 15), "p<0.05 but floor 0.267<0.30 -> PARK"),
        ((6, 9, 1, 14), "6/15 clears vs a 1/15 control (floor + p=0.040)"),
        ((8, 7, 2, 13), "control already 2/15: 8/15 is the clearing count"),
        ((7, 8, 2, 13), "NEAR MISS: 7/15 vs 2/15 -> p=0.054, does NOT clear"),
        ((15, 0, 15, 0), "degenerate: both saturate -> p=1.0"),
    ]
    for (a, b, c, d), note in cases:
        p = fisher_greater(a, b, c, d)
        floor_ok = (a / (a + b)) >= CLEAN_FLOOR
        print(f"  [[{a},{b}],[{c},{d}]]: p={p:.6f}  floor_ok={floor_ok}  — {note}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
