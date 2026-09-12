#!/usr/bin/env python3
"""power_bars.py — EXP-012 design-time power bars (DESIGN ARTIFACT, $0.00).

Why this exists: EXP-012's gate must fix its acceptance bar *before* any live
call (LAB_RULES §9). The bar for the gating contrast is

    (a) p_conv(colony) >= CONV_FLOOR, and
    (b) one-sided Fisher exact p < ALPHA that colony conversion > solo conversion

on N draws per arm. This script prints, for every candidate solo count, the
minimum colony count that clears the bar — so the design doc can state in
advance exactly how many of 15 draws the treated colony must convert.

It is not the gate (that is `experiments/EXP-012/benchmark_gate_012.py`, and its
fixtures assert the numbers below). No model calls, no lane key, no network,
frozen trees read-only.

  python3 experiments/EXP-012/design/power_bars.py > experiments/EXP-012/design/power_bars.txt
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
CONV_FLOOR = 0.30       # p_conv absolute floor (pre-registered)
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
    print(f"rule: colony p_conv >= {CONV_FLOOR:.2f} AND one-sided Fisher p < {ALPHA:.2f}")
    print("solo_k/n -> minimum colony_k/n that clears the bar")
    for s in range(0, n // 4 + 1):
        passing = [k for k in range(n + 1)
                   if k / n >= CONV_FLOOR and fisher_greater(k, n - k, s, n - s) < ALPHA]
        if passing:
            k = passing[0]
            print(f"  solo {s:>2}/{n}: colony >= {k:>2}/{n} = {k / n:.3f} "
                  f"(one-sided p={fisher_greater(k, n - k, s, n - s):.4f}); "
                  f"colony wilson {fmt(wilson_ci(k, n))} vs solo wilson {fmt(wilson_ci(s, n))}")
        else:
            print(f"  solo {s:>2}/{n}: NO colony count clears the bar "
                  f"(ceiling: p_conv <= 0.30 cannot reach significance at this N)")
    print()


def main() -> int:
    print("EXP-012 power bars — pre-registered gate arithmetic (design artifact)")
    print("Wilson / Clopper-Pearson from evaluations/stats.py; exact test from math.comb.\n")
    print("--- conversion-rate intervals at N=15 (what a result will look like) ---")
    for k in range(0, 11):
        print(f"  {k:>2}/15 = {k / 15:.3f}  wilson95 {fmt(wilson_ci(k, 15))}  "
              f"cp95 {fmt(clopper_pearson_ci(k, 15))}")
    print(f"\n  rule of three: 0/15 admits a true rate up to {rule_of_three(15):.2f}\n")
    bars(N_PRIMARY)
    bars(N_COHORT2)
    print("--- CLOSE route: solo conversion significantly greater than colony (N=15) ---")
    for s in (5, 6, 7, 8):
        print(f"  solo {s}/15 vs colony 0/15: one-sided p={fisher_greater(s, 15 - s, 0, 15):.4f}"
              f"{'  <-- refutation fires' if fisher_greater(s, 15 - s, 0, 15) < ALPHA else ''}")
    print("\n--- sanity: the exact test is symmetric when counts are swapped ---")
    for a, b, c, d in ((5, 10, 0, 15), (3, 12, 3, 12), (7, 8, 4, 11)):
        print(f"  table [[{a},{b}],[{c},{d}]]: p={fisher_greater(a, b, c, d):.4f}")
    print("\n--- boundary cases the gate fixtures must cover ---")
    for a, b, c, d in ((0, 15, 0, 15), (5, 10, 0, 15), (4, 11, 0, 15), (15, 0, 0, 15)):
        print(f"  [[{a},{b}],[{c},{d}]]: p={fisher_greater(a, b, c, d):.6f} "
              f"(floor_ok={a / (a + b) >= CONV_FLOOR})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
