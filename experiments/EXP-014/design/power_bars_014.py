#!/usr/bin/env python3
"""power_bars_014.py — EXP-014 design-time power bars (DESIGN ARTIFACT, $0.00).

Why this exists: EXP-014's gate must fix its acceptance bars *before* any live call
(LAB_RULES §9), and EXP-013's post-mortem (SYN-013 §2–3) added two bars the lab had
never had: an **instrument** bar and a **delivery** bar, both gating the colony read.

EXP-014's gate therefore has three stages, in this order, and this script prints the
arithmetic for each *before* any arm exists:

  STAGE 1 — INSTRUMENT (E1, gating; the study cannot read the colony without it)
      delivered-by-draw on the recorder calibration phase >= DELIVERED_FLOOR
      (the fail case this bar exists to reject is EXP-013's 0.375).

  STAGE 2 — DELIVERY (E2, gating on the colony read)
      the delivered share of the union endpoint's own denominator >= DELIVERED_FLOOR,
      with the ITT reading never dropped and a minimum-denominator power floor.

  STAGE 3 — CONTENT (E3/E3b/E4, gating; E3 is EXP-013's H-1 re-asked on a substrate
      whose clauses are satisfiable and a record that is actually delivered)
      p_union(R4) >= UNION_FLOOR  AND  one-sided exact p < ALPHA  vs R3   (E3)
      clean_conversion(R4) >= 1                                          (E3b)
      p_union(R4) > p_union(C1_field)                                    (E4)

It is not the gate (that will be `experiments/EXP-014/benchmark_gate_014.py`, and its
fixtures must assert the numbers below, with at least one PASSING fixture per blocking
clause — HYP-020 §4 Law 1). No model calls, no lane key, no network, frozen trees
read-only.

  python3 experiments/EXP-014/design/power_bars_014.py > experiments/EXP-014/design/power_bars_014.txt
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
N_CAL = 15              # instrument-calibration draws (= the draw count; one recorder per draw)
UNION_FLOOR = 0.30      # p_union / p_clean absolute floor (pre-registered, carried from EXP-013)
DELIVERED_FLOOR = 0.80  # E1/E2: the share of draws that must actually carry the record
EMITTED_REPORT_FLOOR = 0.80   # reported, NOT gating (delivery is the gated quantity)
MIN_DENOM = 5           # E2 below this denominator -> INCONCLUSIVE (no power to read)
ALPHA = 0.05            # one-sided exact test threshold


def fisher_greater(a: int, b: int, c: int, d: int) -> float:
    """One-sided exact (hypergeometric) p for the table [[a,b],[c,d]] in the
    direction "row 1 converts more than row 2": P(X >= a) under the null of a
    common conversion rate, conditioned on the margins. Stdlib only. (Identical
    to the EXP-013 design artifact's function so the two tables are comparable.)"""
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


def intervals(n: int) -> None:
    print(f"--- rate intervals at N={n} (what a result will look like) ---")
    for k in range(0, n + 1):
        print(f"  {k:>2}/{n} = {k/n:.3f}  wilson95 {fmt(wilson_ci(k, n))}  "
              f"cp95 {fmt(clopper_pearson_ci(k, n))}")
    print(f"\n  rule of three: 0/{n} admits a true rate up to {rule_of_three(n):.2f}\n")


def stage1_instrument() -> None:
    print("=== STAGE 1 — INSTRUMENT (E1, gating): delivered-by-draw on the calibration phase ===")
    k = min_k(N_CAL, DELIVERED_FLOOR)
    print(f"bar: delivered >= {k}/{N_CAL} = {k/N_CAL:.3f}  (floor {DELIVERED_FLOOR:.2f})")
    print(f"  the clearing count's wilson95 {fmt(wilson_ci(k, N_CAL))}  "
          f"cp95 {fmt(clopper_pearson_ci(k, N_CAL))}")
    print(f"  the just-missing count ({k-1}/{N_CAL} = {(k-1)/N_CAL:.3f}) must be a "
          f"FIXTURE that FAILS")
    print("power of the bar against a true delivered rate (exact binomial tail, n=15):")
    for p in (0.375, 0.50, 0.60, 0.70, 0.75, 0.80, 0.90):
        tag = "  <-- EXP-013's measured delivered share" if abs(p - 0.375) < 1e-9 else ""
        print(f"  true delivered {p:.3f} -> P(clear) = {binom_tail(k, N_CAL, p):.4f}{tag}")
    print("\nreported, NOT gating (first-class, with intervals): emitted-by-call ratio;")
    print("the denominator is 15 first attempts + one declared retry per parse failure.")
    for calls in (15, 18, 21, 24, 27, 30):
        kk = min_k(calls, EMITTED_REPORT_FLOOR)
        print(f"  {calls:>2} calls: emitted-by-call >= {kk:>2}/{calls} = {kk/calls:.3f} "
              f"clears the reported floor {EMITTED_REPORT_FLOOR:.2f} "
              f"(wilson95 {fmt(wilson_ci(kk, calls))})")
    print()


def stage2_delivery() -> None:
    print("=== STAGE 2 — DELIVERY (E2, gating on the colony read) ===")
    print(f"bar: the delivered share of the union endpoint's own denominator >= "
          f"{DELIVERED_FLOOR:.2f}, with the ITT reading quoted beside it.")
    print(f"power floor: a denominator < {MIN_DENOM} renders the study INCONCLUSIVE "
          f"(exit 4), never a verdict.")
    for denom in range(MIN_DENOM, 13):
        k = min_k(denom, DELIVERED_FLOOR)
        print(f"  denominator {denom:>2}: delivered >= {k:>2}/{denom} = {k/denom:.3f} "
              f"(just-missing {k-1}/{denom} = {(k-1)/denom:.3f} -> INSTRUMENT/DELIVERY stop)")
    print()


def stage3_content(n: int) -> None:
    print(f"=== STAGE 3 — CONTENT at N = {n} draws/arm (E3/E3b/E4, gating) ===")
    print(f"E3 rule: p_union(R4) >= {UNION_FLOOR:.2f} AND one-sided Fisher p < {ALPHA:.2f} vs R3")
    print("R3_k/n (control record)\n  -> minimum R4_k/n (treatment record) that clears E3")
    for k in range(0, min(n + 1, 6 if n == 15 else 8)):
        bar = None
        for t in range(k, n + 1):
            p = fisher_greater(t, n - t, k, n - k)
            if t / n >= UNION_FLOOR and p < ALPHA:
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
    print("E4 rule: p_union(R4) > p_union(C1_field) strictly, on the same denominator")
    print("  (attribution: the record, not the field). Minimum R4 count for each C1 count:")
    for c in range(0, 6):
        print(f"  C1_field {c:>2}/{n}: R4 must clear {c}/{n} -> R4 >= {c+1}/{n}"
              f"{'  (impossible at N=' + str(n) + ' if C1 = ' + str(n) + ')' if c == n else ''}")
    print()
    print("E3b rule: clean_conversion(R4) >= 1 — union satisfaction that excludes the target")
    print("  property does not count toward E3, and cannot satisfy E3b.")
    print()


def refutation_and_kill() -> None:
    print("--- CLOSE routes ---")
    print("KILL (CLOSE): the union bar satisfied on 0 evaluable draws in BOTH R3 and R4 at N=15.")
    print("REFUTATION (CLOSE): p_union(R3) > p_union(R4) with one-sided exact p < 0.05 (N=15):")
    for s in (5, 6, 7, 8):
        p = fisher_greater(s, 15 - s, 0, 15)
        print(f"  control {s:>2}/15 vs treatment 0/15: one-sided p={p:.4f} "
              f"{'<-- refutation fires' if p < ALPHA else ''}")
    print()
    print("--- INSTRUMENT stop (exit 5, distinct from INCONCLUSIVE) ---")
    print("E1 unmet on the calibration phase: the study does NOT run the colony arms; it")
    print("reports the instrument finding (delivered share, emitted ratio, failure classes)")
    print("and stops. This is a legitimate pre-registered outcome (HYP-020 §7.5), not a")
    print("failed experiment.\n")


def boundary_cases() -> None:
    print("--- boundary cases the gate fixtures must cover (>=1 PASSING fixture per blocking clause) ---")
    cases = [
        ((0, 15, 0, 15), "E3 both zero: floor_ok=False, p=1.0 -> PARK"),
        ((5, 10, 0, 15), "E3 floor met (0.333) + p<0.05 -> GRADUATE route"),
        ((4, 11, 0, 15), "E3 p<0.05 but floor 0.267<0.30 -> PARK"),
        ((6, 9, 1, 14), "E3 6/15 clears vs a 1/15 control (floor + p=0.040)"),
        ((8, 7, 2, 13), "E3 control already 2/15: 8/15 is the clearing count"),
        ((7, 8, 2, 13), "E3 NEAR MISS: 7/15 vs 2/15 -> p=0.054, does NOT clear"),
        ((15, 0, 15, 0), "E3 degenerate: both saturate -> p=1.0"),
    ]
    for (a, b, c, d), note in cases:
        p = fisher_greater(a, b, c, d)
        floor_ok = (a / (a + b)) >= UNION_FLOOR
        print(f"  [[{a},{b}],[{c},{d}]]: p={p:.6f}  floor_ok={floor_ok}  — {note}")
    k = min_k(N_CAL, DELIVERED_FLOOR)
    print(f"  E1 delivered {k}/{N_CAL}: PASS fixture (this is the clause's satisfiable case)")
    print(f"  E1 delivered {k-1}/{N_CAL}: FAIL fixture (the just-missing case)")
    print(f"  E2 denominator {MIN_DENOM-1}: INCONCLUSIVE fixture (below the power floor)")
    print("  E4 R4 == C1_field: FAIL fixture (the field, not the record, is doing the work)")
    print("  E4 R4 == C1_field + 1: PASS fixture (attribution holds at the smallest margin)")
    print()


def main() -> int:
    print("EXP-014 power bars — pre-registered gate arithmetic (design artifact)")
    print("Three gating stages, in order: INSTRUMENT (E1) -> DELIVERY (E2) -> CONTENT (E3/E3b/E4).")
    print("Wilson / Clopper-Pearson from evaluations/stats.py; exact tests from math.comb.\n")

    stage1_instrument()
    stage2_delivery()
    intervals(N_PRIMARY)
    stage3_content(N_PRIMARY)
    stage3_content(N_COHORT2)
    refutation_and_kill()
    boundary_cases()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
