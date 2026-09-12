#!/usr/bin/env python3
"""stats.py — interval estimation for the Myrmidon lab.

Why this exists (2026-09-12, Echo review item 1): every success-shaped claim the
lab has made rests on an effective N of 2–6 independent draws, and the lab has
never reported an interval. "C ties A on success" (EXP-007) is a claim about a
proportion estimated from 6 runs. This module makes that quantifiable, so the
lab can say *how much* a result supports instead of only that it happened.

No dependencies beyond the stdlib. No model calls, no lane key, no network.

  from stats import wilson_ci, clopper_pearson_ci, bootstrap_ci, rule_of_three
  python3 evaluations/stats.py --audit   # interval audit of the closed experiments
  python3 evaluations/stats.py --selftest
"""
from __future__ import annotations

import argparse
import json
import math
import random
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent
Z95 = 1.959963984540054


def wilson_ci(k: int, n: int, z: float = Z95) -> tuple[float, float]:
    """Wilson score interval for a binomial proportion. Preferred over
    normal-approx at the tiny Ns this lab runs, and well behaved at k=0 and k=n."""
    if n <= 0:
        raise ValueError("n must be > 0")
    if not 0 <= k <= n:
        raise ValueError("k must be in [0, n]")
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return ((c - half) / d, (c + half) / d)


def _binom_cdf(k: int, n: int, p: float) -> float:
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k + 1))


def clopper_pearson_ci(k: int, n: int, alpha: float = 0.05) -> tuple[float, float]:
    """Exact (Clopper–Pearson) interval via bisection on the binomial CDF.
    Used as an independent cross-check of Wilson in --selftest: two different
    derivations agreeing is evidence the interval code is not wrong."""
    if n <= 0:
        raise ValueError("n must be > 0")
    if k == 0:
        lo = 0.0
    else:
        # lower bound: largest p with P(X >= k | p) still above alpha/2.
        # The upper tail is increasing in p, so an overshoot means p is too big.
        a, b = 0.0, k / n
        for _ in range(200):
            m = (a + b) / 2
            if 1 - _binom_cdf(k - 1, n, m) > alpha / 2:
                b = m
            else:
                a = m
        lo = (a + b) / 2
    if k == n:
        hi = 1.0
    else:
        # upper bound: largest p with P(X <= k | p) still above alpha/2.
        # The lower tail is decreasing in p, so an overshoot means p is too small.
        a, b = k / n, 1.0
        for _ in range(200):
            m = (a + b) / 2
            if _binom_cdf(k, n, m) > alpha / 2:
                a = m
            else:
                b = m
        hi = (a + b) / 2
    return (lo, hi)


def bootstrap_ci(xs: list[float], iters: int = 10000, alpha: float = 0.05,
                 seed: int = 0) -> tuple[float, float]:
    """Percentile bootstrap of the mean. Use for continuous quantities where a
    proportion interval is the wrong shape (cost, latency, tokens)."""
    if not xs:
        raise ValueError("empty sample")
    rng = random.Random(seed)
    n = len(xs)
    means = sorted(sum(rng.choices(xs, k=n)) / n for _ in range(iters))
    lo = means[int((alpha / 2) * iters)]
    hi = means[min(iters - 1, int((1 - alpha / 2) * iters))]
    return (lo, hi)


def rule_of_three(n: int) -> float:
    """Upper bound on a rate that produced zero events in n trials (95%)."""
    return 3.0 / n if n else float("inf")


def fmt(ci: tuple[float, float]) -> str:
    return f"[{ci[0]:.2f}, {ci[1]:.2f}]"


def _selftest() -> int:
    """Check the interval code against published reference values rather than a
    soft self-consistency check: Wilson and exact (Clopper–Pearson) intervals are
    genuinely different shapes at tiny n, so they are cross-checked by their real
    ordering property (exact is conservative: lower <= wilson lower, upper >=
    wilson upper) plus hard-coded published values. An earlier version of this
    test asserted they agree within 0.05, which is false at n=4 — that assertion
    was itself the bug."""
    bad = []
    refs = {
        # k/n: (wilson lo, wilson hi, exact lo, exact hi) at 95%
        (4, 4): (0.5101, 1.0, 0.3976, 1.0),
        (6, 6): (0.6097, 1.0, 0.5407, 1.0),
        (1, 4): (0.0456, 0.6994, 0.0063, 0.8059),
        (3, 4): (0.3006, 0.9544, 0.1941, 0.9937),
        (5, 10): (0.2366, 0.7634, 0.1871, 0.8129),
    }
    for (k, n), (wl, wh, cl, ch) in refs.items():
        w, cp = wilson_ci(k, n), clopper_pearson_ci(k, n)
        for got, want, name in ((w[0], wl, "wilson lo"), (w[1], wh, "wilson hi"),
                                (cp[0], cl, "exact lo"), (cp[1], ch, "exact hi")):
            if abs(got - want) > 0.002:
                bad.append(f"{name} for {k}/{n}: got {got:.4f}, reference {want}")
        if not (0.0 <= w[0] <= k / n <= w[1] <= 1.0):
            bad.append(f"wilson not bracketing p for {k}/{n}: {w}")
        if not (0.0 <= cp[0] <= k / n <= cp[1] <= 1.0):
            bad.append(f"exact not bracketing p for {k}/{n}: {cp}")
        if not (cp[0] <= w[0] + 1e-9 and cp[1] >= w[1] - 1e-9):
            bad.append(f"exact interval not conservative vs wilson for {k}/{n}: {cp} vs {w}")
    if not (wilson_ci(4, 4)[0] < wilson_ci(40, 40)[0]):
        bad.append("interval did not shrink with n")
    if not (clopper_pearson_ci(4, 4)[0] < clopper_pearson_ci(40, 40)[0]):
        bad.append("exact interval did not shrink with n")
    b = bootstrap_ci([1.0, 2.0, 3.0, 4.0] * 10)
    if not (1.0 <= b[0] <= 2.5 <= b[1] <= 4.0):
        bad.append(f"bootstrap mean CI unexpected: {b}")
    if abs(rule_of_three(5) - 0.6) > 1e-9:
        bad.append("rule_of_three(5) != 0.6")
    if bad:
        print("SELFTEST FAIL")
        for b_ in bad:
            print("  " + b_)
        return 1
    print("SELFTEST OK — 5 published reference intervals matched to 0.002, "
          "exact is conservative vs wilson, both bracket p, both shrink with n; "
          "4/4 wilson lower bound 0.51, exact 0.40")
    return 0


ARM_KEYS = {
    "EXP-007": [("open", "T-01"), ("open", "T-02"), ("open", "T-03"),
                ("open", "T-04"), ("holdout", "H-01"), ("holdout", "H-02")],
    "EXP-008": [("tasks", "F-01/attempt-1"), ("tasks", "F-01/attempt-2"),
                ("tasks", "F-02/attempt-1"), ("tasks", "F-02/attempt-2")],
    "EXP-009": [("tasks", "G-01/attempt-1"), ("tasks", "G-01/attempt-2"),
                ("tasks", "G-02/attempt-1"), ("tasks", "G-02/attempt-2")],
    "EXP-010": [("tasks", "J-01/attempt-1"), ("tasks", "J-01/attempt-2")],
}


def _get(d: dict, path: str):
    cur = d
    for part in path.split("/"):
        if not isinstance(cur, dict) or part not in cur:
            return None
        cur = cur[part]
    return cur


def audit() -> int:
    print("INTERVAL AUDIT — what each closed experiment's success claim is worth\n")
    for exp, keys in ARM_KEYS.items():
        p = LAB / "experiments" / exp / "results.json"
        if not p.exists():
            print(f"{exp}: no results.json — skipped\n")
            continue
        d = json.loads(p.read_text())
        print(f"--- {exp} ---")
        for scope, key in keys:
            row = _get(d, f"{scope}/{key}")
            if not isinstance(row, dict):
                continue
            cells = []
            for arm in ("A", "B", "C"):
                a = row.get(arm)
                if isinstance(a, dict) and a.get("success") is not None:
                    cells.append(f"{arm} success={a['success']}"
                                 + (f" ${a['cost']:.6f}" if isinstance(a.get('cost'), (int, float)) else ""))
            print(f"  {scope}/{key}: " + " | ".join(cells) if cells else f"  {scope}/{key}: -")
        # aggregate success per arm across the experiment's scored units
        agg: dict[str, list[int]] = {}
        for scope, key in keys:
            row = _get(d, f"{scope}/{key}")
            if not isinstance(row, dict):
                continue
            for arm in ("A", "B", "C"):
                a = row.get(arm)
                if isinstance(a, dict) and a.get("success") is not None:
                    agg.setdefault(arm, []).append(int(a["success"]))
        for arm, xs in sorted(agg.items()):
            k, n = sum(xs), len(xs)
            print(f"  TOTAL arm {arm}: {k}/{n} = {k/n:.2f}  wilson95 {fmt(wilson_ci(k, n))}"
                  + ("   <-- n too small for the point estimate to mean much" if n < 10 else ""))
        print()
    print("Rule of three: 0 events in n trials bounds the true rate at 3/n (95%).")
    print(f"  e.g. a 5-run arm that never fails admits a true failure rate up to {rule_of_three(5):.2f}.")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--audit", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()
    if args.selftest:
        return _selftest()
    if args.audit:
        return audit()
    ap.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
