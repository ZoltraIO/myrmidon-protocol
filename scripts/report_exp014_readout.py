#!/usr/bin/env python3
"""EXP-014 readout — the UNION ENDPOINT of record, read through the FROZEN gate's own code.

READ-ONLY. $0.00. No key read, no network, no checker re-run, no frozen file touched, no live
call. It imports the FROZEN gate (`experiments/EXP-014/benchmark_gate_014.py`) and calls that
module's own `union_endpoint` — the endpoint is NEVER re-implemented here, so what this prints is
what the gate will render at verdict time.

WHY IT EXISTS (operator, `LAB_RULES` §9 — an internal artifact, no signature needed; authored
while `B1` is live, and it edits no instrument under a live run):
`scripts/audit_exp014_records.py` prints a **union-input census** and labels it NON-AUTHORITATIVE,
saying the gate's own union endpoint is the endpoint of record. It is — but the census counts as
"evaluable" every draw with a comparable PROPERTY-level cold baseline and >=1 colony arm present,
**including draws whose union is EMPTY**. The frozen gate does not:

    evaluable = comparable AND union is non-empty            (benchmark_gate_014.union_endpoint)

and THAT `n_eval` is the denominator of the endpoint — `p_union(a) = satisfied / n_eval` — and of
`E2` (`delivered share of the union endpoint's own denominator`) and of §6.8's power floor
(`a denominator < 5 renders the study INCONCLUSIVE, never a verdict`). Two different numbers carry
the same word. This instrument prints both side by side and names the difference, so the power
floor can never be read off the looser count.

WHAT IT REPORTS (all of it derived from the gate's own `union_endpoint` output):
  * per draw — comparable / union (as a SET) / has_target / evaluable / satisfied per present arm;
  * the gate's own denominator: `evaluable draws (comparable AND non-empty union)  n_eval`;
  * the N/A classes NAMED, never silently dropped — the EMPTY-union class and the
    non-comparable-baseline class, each listed draw by draw (§5.3, §6.4 H-4u);
  * the union's **cardinality distribution**, `p_union_multi`, and the H-4u singleton disclosure
    (a singleton on every evaluable draw is labelled a SINGLE-PROPERTY READING);
  * `p_union` per present arm over the gate's own denominator;
  * the DIVERGENCE: `n_eval` (gate) versus the looser baseline+arm count (the auditor's class);
  * the E2 basis — the count of gate-evaluable draws whose recorder block reads `parsed is True`,
    i.e. the exact field `evaluate()` reads — reported, NOT judged (the gate renders E2 itself).

SOURCES: the live `trajectories/` store (prospective, before `--score` — the `record_014` block of
each trajectory), or `results.json` when it exists. `HOT_ARMS` is narrowed per draw to the arms that
draw actually carries (R4 is absent through phase B1), so a mid-write store cannot KeyError; the
module global is always restored. Because the union is the union OVER THE ARMS THAT EXIST, a
satisfaction count taken before all arms land is an UPPER BOUND (brief §8) — named in the output.

USAGE
  python3 scripts/report_exp014_readout.py                      # live trajectories (or results.json)
  python3 scripts/report_exp014_readout.py --results PATH
  python3 scripts/report_exp014_readout.py --from-trajectories
  python3 scripts/report_exp014_readout.py --json OUT.json --markdown OUT.md
  python3 scripts/report_exp014_readout.py --selftest           # prove the flags fire ($0.00)

EXIT: 0 readout produced · 3 unreadable source · 1 --selftest failure.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LAB = os.path.dirname(HERE)
EXP = os.path.join(LAB, "experiments", "EXP-014")

if EXP not in sys.path:
    sys.path.insert(0, EXP)
import benchmark_gate_014 as G  # noqa: E402  (the frozen gate — imported, never edited)

HOT_ORDER = ("C1_field", "R3", "R4")
COLD_ARM = "A0_cold"


# ---------------------------------------------------------------- store readers

def _rec_from_traj(obj):
    r = obj.get("record_014") or {}
    return {"recorded_vector": r.get("recorded_vector") or {},
            "checker_state": r.get("checker_state"),
            "failure_mode": r.get("failure_mode"),
            "conversion": r.get("conversion"),
            "cost_usd": r.get("cost_usd") or 0.0}


def draws_from_trajectories(root):
    """Build the gate's draw shape from the live trajectory store (prospective)."""
    recs = {}
    for path in sorted(glob.glob(os.path.join(root, "trajectories", "*.json"))):
        try:
            with open(path) as fh:
                d = json.load(fh)
        except Exception:  # noqa: BLE001 - a half-written in-flight trajectory is skipped
            continue
        if not isinstance(d, dict) or d.get("draw") is None or not d.get("arm"):
            continue
        recs[(d["arm"], str(d["draw"]))] = _rec_from_traj(d)
    draws = {}
    for (arm, draw), rec in recs.items():
        if arm == COLD_ARM:
            draws.setdefault(draw, {}).setdefault("cold", {})[COLD_ARM] = rec
        elif arm in HOT_ORDER:
            draws.setdefault(draw, {}).setdefault("hot", {})[arm] = rec
    return {d: v for d, v in draws.items() if (v.get("cold") or {}).get(COLD_ARM)}


def recorder_from_store(root):
    """draw -> the recorder block the gate's E2 reads (field-for-field: `parsed`, `dose`)."""
    out = {}
    for path in sorted(glob.glob(os.path.join(root, "recorder", "*.json"))):
        try:
            with open(path) as fh:
                d = json.load(fh)
        except Exception:  # noqa: BLE001
            continue
        if not isinstance(d, dict) or d.get("draw") is None:
            continue
        out[str(d["draw"])] = d.get("recorder") or {}
    return out


def draws_from_results(path):
    with open(path) as fh:
        res = json.load(fh)
    out = {}
    for _tid, blk in (res.get("tasks") or {}).items():
        for k, d in (blk.get("draws") or {}).items():
            out[str(k)] = d
    return out


def _sorted_draws(mapping):
    return sorted(mapping, key=lambda x: int(x) if str(x).isdigit() else 0)


# ---------------------------------------------------------------- the divergent class

def auditor_class(draws, props):
    """The looser class `audit_exp014_records.union_census` counts as 'evaluable': a PROPERTY-level
    FAIL with at least one failing property, plus >=1 colony arm present. An EMPTY union is INSIDE
    this class, which is the whole divergence from the gate (gate: non-empty union required)."""
    out = []
    for k in _sorted_draws(draws):
        cold = (draws[k].get("cold") or {}).get(COLD_ARM) or {}
        vec = cold.get("recorded_vector") or {}
        failing = {p for p in props if vec.get(p) is False}
        if not failing or cold.get("checker_state") != "FAIL" \
                or cold.get("failure_mode") != "PROPERTY":
            continue
        if not (draws[k].get("hot") or {}):
            continue
        out.append(k)
    return out


# ---------------------------------------------------------------- the readout

def readout(draws, props, recorder):
    present = tuple(a for a in HOT_ORDER if any(a in (d.get("hot") or {}) for d in draws.values()))
    saved = G.HOT_ARMS

    def ep(draw):
        """Call the FROZEN gate's own endpoint on one draw, with HOT_ARMS set to the arms that
        draw actually carries (R4 is absent through B1; a draw may also be mid-write)."""
        arms = tuple(a for a in HOT_ORDER if a in (draw.get("hot") or {}))
        G.HOT_ARMS = arms
        return G.union_endpoint(draw, props)

    per = {}
    try:
        for k in _sorted_draws(draws):
            if not (draws[k].get("hot") or {}):
                continue
            per[k] = ep(draws[k])
    finally:
        G.HOT_ARMS = saved

    evaluable = [k for k in _sorted_draws(per) if per[k]["evaluable"]]
    n_eval = len(evaluable)
    empty = [k for k in _sorted_draws(per) if per[k]["comparable"] and not per[k]["union"]]
    noncomp = [k for k in _sorted_draws(per) if not per[k]["comparable"]]
    loose = auditor_class(draws, props)

    primary = {}
    for arm in present:
        s = sum(1 for k in evaluable if per[k]["satisfied"].get(arm))
        primary[arm] = {"satisfied": s, "n_eval": n_eval, "p": (s / n_eval if n_eval else None)}

    sizes = [len(per[k]["union"]) for k in evaluable]
    card = {}
    for s in sizes:
        card[s] = card.get(s, 0) + 1
    multi = sum(1 for s in sizes if s >= 2)
    singleton_all = bool(sizes) and multi == 0
    incl_target = [k for k in evaluable if per[k]["has_target"]]
    excl_target = [k for k in evaluable if not per[k]["has_target"]]

    delivered = [k for k in evaluable if (recorder.get(k) or {}).get("parsed") is True]
    doses = {}
    for k in evaluable:
        d = (recorder.get(k) or {}).get("dose")
        doses[d] = doses.get(d, 0) + 1

    per_draw = {k: {"comparable": per[k]["comparable"], "evaluable": per[k]["evaluable"],
                    "union": per[k]["union"], "has_target": per[k]["has_target"],
                    "satisfied": per[k]["satisfied"]}
                for k in _sorted_draws(per)}
    return {"present_arms": list(present), "arms_absent": [a for a in HOT_ORDER if a not in present],
            "evaluable_draws": evaluable, "n_eval": n_eval,
            "empty_union_draws": empty, "non_comparable_draws": noncomp,
            "loose_baseline_arm_draws": loose, "divergence": len(loose) - n_eval,
            "primary": primary, "cardinality": card, "p_union_multi": multi,
            "singleton_every_evaluable_draw": singleton_all,
            "union_incl_target": incl_target, "union_excl_target": excl_target,
            "denominator_floor": G.MIN_DENOM, "floor_ok": bool(n_eval >= G.MIN_DENOM),
            "delivered_evaluable": delivered, "delivered_share": (len(delivered) / n_eval if n_eval else None),
            "delivered_floor": G.DELIVERED_FLOOR, "dose_census_evaluable": doses,
            "per_draw": per_draw, "union_per_evaluable_draw": {k: per[k]["union"] for k in evaluable}}


def _pct(x):
    return "n/a" if x is None else f"{x:.4f}"


def _union_label(u):
    return "EMPTY (N/A, never a pass)" if not u else ", ".join(u)


def render_text(rep, source):
    L = []
    L.append(f"EXP-014 union-endpoint readout — source: {source}")
    L.append("  endpoint      : the FROZEN gate's own `union_endpoint` (imported, never re-implemented)")
    L.append(f"  hot arms present: {', '.join(rep['present_arms']) or '(none)'}"
             + (f"   absent: {', '.join(rep['arms_absent'])}" if rep["arms_absent"] else ""))
    L.append(f"  GATE DENOMINATOR — evaluable draws (cold comparable AND NON-EMPTY union): "
             f"{rep['n_eval']}   power floor: a denominator < {rep['denominator_floor']} is "
             f"INCONCLUSIVE, never a verdict  ->  {'OK' if rep['floor_ok'] else 'FLOOR NOT MET'}")
    L.append(f"  DIVERGENCE — the auditor's looser class (comparable PROPERTY FAIL + >=1 arm "
             f"present, EMPTY union INCLUDED) counts {len(rep['loose_baseline_arm_draws'])}; the "
             f"gate's denominator is {rep['n_eval']} (difference {rep['divergence']:+d}, the empty-"
             f"union class). The floor above reads the GATE's number, never the looser one.")
    L.append(f"  N/A classes, named (never dropped): EMPTY UNION on {len(rep['empty_union_draws'])} "
             f"{rep['empty_union_draws']}; NON-COMPARABLE cold baseline on "
             f"{len(rep['non_comparable_draws'])} {rep['non_comparable_draws']}")
    L.append(f"  union cardinality distribution: "
             + (", ".join(f"|union|={s} on {c} draw(s)" for s, c in sorted(rep["cardinality"].items()))
                or "no evaluable draw")
             + f";  p_union_multi = {rep['p_union_multi']}/{rep['n_eval']}")
    if rep["singleton_every_evaluable_draw"]:
        L.append("  SINGLETON DISCLOSURE (H-4u / HYP-020 Law 3): the union is a SINGLETON on EVERY "
                 "evaluable draw — this endpoint is a SINGLE-PROPERTY READING and must not be "
                 "described as constraint integration.")
    L.append(f"  union contains the CORE property on {len(rep['union_incl_target'])}/{rep['n_eval']} "
             f"evaluable draws {rep['union_incl_target']}; contains only other properties on "
             f"{len(rep['union_excl_target'])} {rep['union_excl_target']} (never counted, §5.3 cl.3)")
    L.append("  per arm (denominator = the gate's own n_eval):")
    for arm in rep["present_arms"]:
        pr = rep["primary"][arm]
        L.append(f"    {arm:<9} p_union {pr['satisfied']}/{pr['n_eval']} = {_pct(pr['p'])}")
    L.append(f"  E2 BASIS (reported, not judged — the gate renders E2 itself): recorder "
             f"`parsed is True` on {len(rep['delivered_evaluable'])}/{rep['n_eval']} gate-evaluable "
             f"draws = {_pct(rep['delivered_share'])} (need >= {rep['delivered_floor']:.2f}); "
             f"ITT dose census over those draws {rep['dose_census_evaluable'] or '{}'}")
    L.append("  per draw (gate endpoint):")
    for k in _sorted_draws(rep["per_draw"]):
        e = rep["per_draw"][k]
        flags = " ".join(f"{a}:" + ("Y" if e["satisfied"].get(a) else "n")
                         for a in rep["present_arms"] if a in e["satisfied"])
        state = ("EVALUABLE" if e["evaluable"] else
                 ("EMPTY UNION" if e["comparable"] else "N/A (not comparable)"))
        L.append(f"    draw {k:>2}: union={_union_label(e['union'])}  [{state}; target="
                 f"{'Y' if e['has_target'] else 'n'}]  {flags}")
    if rep["arms_absent"]:
        L.append(f"  CAVEAT (brief §8): the union is the union OVER THE ARMS THAT EXIST; "
                 f"{', '.join(rep['arms_absent'])} absent ⇒ the union can only GROW, which makes a "
                 f"satisfaction strictly harder, so every count above is an UPPER BOUND.")
    return "\n".join(L)


def render_markdown(rep, source):
    L = [f"### EXP-014 union-endpoint readout (source: {source})", ""]
    L.append(f"- frozen gate endpoint (`union_endpoint`), imported never re-implemented")
    L.append(f"- hot arms present: {', '.join(rep['present_arms']) or '(none)'}"
             + (f" (absent: {', '.join(rep['arms_absent'])})" if rep["arms_absent"] else ""))
    L.append(f"- **gate denominator** (comparable ∧ non-empty union): **{rep['n_eval']}** "
             f"(floor {rep['denominator_floor']}: {'OK' if rep['floor_ok'] else 'NOT MET'})")
    L.append(f"- auditor's looser class: {len(rep['loose_baseline_arm_draws'])} "
             f"(difference {rep['divergence']:+d} — the empty-union class)")
    L.append(f"- empty union (N/A, never a pass): {rep['empty_union_draws']}")
    L.append(f"- non-comparable cold baseline (N/A): {rep['non_comparable_draws']}")
    L.append("")
    L.append("| arm | p_union |")
    L.append("|---|---|")
    for arm in rep["present_arms"]:
        pr = rep["primary"][arm]
        L.append(f"| {arm} | {pr['satisfied']}/{pr['n_eval']} = {_pct(pr['p'])} |")
    L.append("")
    for k in _sorted_draws(rep["per_draw"]):
        e = rep["per_draw"][k]
        L.append(f"- draw {k}: union = {_union_label(e['union'])} "
                 f"(evaluable={e['evaluable']}, target={e['has_target']})")
    if rep["singleton_every_evaluable_draw"]:
        L.append("")
        L.append("> **Singleton disclosure (H-4u):** the union is a singleton on every evaluable "
                 "draw — a **single-property reading**, not constraint integration.")
    if rep["arms_absent"]:
        L.append("")
        L.append(f"> Upper bound only: {', '.join(rep['arms_absent'])} absent — the union can only "
                 "grow, which makes a satisfaction strictly harder (brief §8).")
    return "\n".join(L) + "\n"


# ---------------------------------------------------------------- self-test

def selftest():
    """PROVE the instrument's load-bearing readings, on synthetic draws only ($0.00, no file read).

    The point of the instrument is that the GATE's denominator is not the auditor's looser count.
    These checks make that fire, and prove the other flags can and do fire.
    """
    props = G.properties()
    core = G.CORE_PROPERTY
    other = next(p for p in props if p != core)
    ok = True

    def rec(vec, state, mode, cost=0.007):
        return {"recorded_vector": vec, "checker_state": state, "failure_mode": mode, "cost_usd": cost}

    def draw(cold_state, cold_mode, base, hot):
        return {"cold": {COLD_ARM: rec(base, cold_state, cold_mode, 0.002)}, "hot": hot}

    fails_only_core = {p: (p != core) for p in props}      # cold FAILS only the core property
    fails_only_other = {p: (p != other) for p in props}    # cold FAILS only `other` (not the core)
    fails_all_but_other = {p: (p == other) for p in props}  # cold FAILS everything but `other`
    full = {p: True for p in props}                         # a complete pass

    # 1: the divergence — a comparable PROPERTY FAIL whose union is EMPTY (no arm improves anything).
    d_empty = draw("FAIL", "PROPERTY", fails_only_core,
                   {"C1_field": rec(fails_only_core, "FAIL", "PROPERTY")})
    # 2: a singleton union = [core]; the field passes it and regresses nothing -> satisfied.
    d_single = draw("FAIL", "PROPERTY", fails_only_core, {"C1_field": rec(full, "PASS", None)})
    # 3: a 4-member union (core + 3), and an arm that passes every member but REGRESSES `other`
    #    (which the baseline passed) -> the regression blocks satisfaction.
    d_multi = draw("FAIL", "PROPERTY", fails_all_but_other,
                   {"R3": rec({p: (p != other) for p in props}, "FAIL", "PROPERTY")})
    # 4: a non-comparable cold baseline (COLLECTION) -> N/A, never a pass.
    d_noncomp = draw("FAIL", "COLLECTION", {p: False for p in props},
                     {"C1_field": rec(full, "PASS", None)})
    # 5: an evaluable union that EXCLUDES the core property -> counted, but never toward E3.
    d_excl = draw("FAIL", "PROPERTY", fails_only_other, {"C1_field": rec(full, "PASS", None)})

    draws = {"1": d_empty, "2": d_single, "3": d_multi, "4": d_noncomp, "5": d_excl}
    recorder = {"1": {"parsed": False, "dose": "null_dose"}, "2": {"parsed": True, "dose": "coupled"},
                "3": {"parsed": False, "dose": "null_dose"}, "4": {"parsed": True, "dose": "coupled"},
                "5": {"parsed": True, "dose": "coupled"}}
    rep = readout(draws, props, recorder)
    print(render_text(rep, "SELFTEST (synthetic, no file read, $0.00)"))

    pd = rep["per_draw"]
    checks = []
    checks.append(("the gate's denominator EXCLUDES the empty-union draw: n_eval == 3 "
                   "(draws 2, 3, 5); draw 1 is comparable but EMPTY-union N/A",
                   rep["n_eval"] == 3 and rep["empty_union_draws"] == ["1"]
                   and pd["1"]["comparable"] and not pd["1"]["evaluable"]))
    checks.append(("the DIVERGENCE fires: the looser baseline+arm class counts 4 while the gate "
                   "denominator is 3 (difference +1 = the empty-union class)",
                   rep["loose_baseline_arm_draws"] == ["1", "2", "3", "5"]
                   and rep["divergence"] == 1))
    checks.append(("a non-comparable cold baseline is N/A, not an empty union",
                   rep["non_comparable_draws"] == ["4"] and pd["4"]["comparable"] is False))
    checks.append(("the singleton disclosure is NOT raised by 2 singletons mixed with a 4-member "
                   "union (p_union_multi == 1)",
                   rep["p_union_multi"] == 1 and not rep["singleton_every_evaluable_draw"]))
    checks.append(("p_union is over the GATE's denominator: C1_field 1/3 (satisfied on draw 2 "
                   "only — draw 5's union EXCLUDES the core, so §5.3 clause 3 satisfies nobody)",
                   rep["primary"]["C1_field"]["satisfied"] == 1
                   and rep["primary"]["C1_field"]["n_eval"] == 3))
    checks.append(("a regression blocks satisfaction even when every union member passes (draw 3)",
                   pd["3"]["union"] == sorted(p for p in props if p != other)
                   and not pd["3"]["satisfied"]["R3"]))
    checks.append(("a union that EXCLUDES the core is counted evaluable, named separately, and "
                   "satisfies NO arm (draw 5, §5.3 clause 3)",
                   rep["union_incl_target"] == ["2", "3"]
                   and rep["union_excl_target"] == ["5"]
                   and pd["5"]["evaluable"] and not pd["5"]["has_target"]
                   and not pd["5"]["satisfied"]["C1_field"]))
    checks.append(("the E2 basis reads the recorder's own `parsed` field on gate-evaluable draws "
                   "only (2/3: draws 2 and 5)",
                   rep["delivered_evaluable"] == ["2", "5"]
                   and abs(rep["delivered_share"] - 2 / 3) < 1e-9))
    checks.append(("the gate module is not mutated: HOT_ARMS restored",
                   G.HOT_ARMS == ("C1_field", "R3", "R4")))
    # 5: a corpus whose every evaluable union is a singleton DOES raise the disclosure.
    rep2 = readout({"1": d_single, "2": d_single}, props, {"1": {"parsed": True}, "2": {"parsed": True}})
    checks.append(("the singleton disclosure FIRES when every evaluable union is a singleton",
                   rep2["singleton_every_evaluable_draw"] and rep2["p_union_multi"] == 0))

    for label, passed in checks:
        print(f"  [{'PASS' if passed else 'FAIL'}] {label}")
        ok = ok and passed
    print("SELFTEST: " + ("OK — the divergence and the flags fire on synthetic draws"
                          if ok else "PROBLEMS"))
    return 0 if ok else 1


# ---------------------------------------------------------------- main

def main() -> int:
    ap = argparse.ArgumentParser(description="EXP-014 union-endpoint readout (frozen gate, read-only)")
    ap.add_argument("--results", default=None, help="results.json to read (default: EXP-014's)")
    ap.add_argument("--from-trajectories", action="store_true",
                    help="build the readout from the live trajectory store")
    ap.add_argument("--root", default=EXP, help="EXP-014 directory to read (default: this repo's)")
    ap.add_argument("--json", dest="json_out", default=None, help="write the readout as JSON")
    ap.add_argument("--markdown", dest="md_out", default=None, help="write a results.md fragment")
    ap.add_argument("--selftest", action="store_true", help="prove the flags fire ($0.00)")
    args = ap.parse_args()

    if args.selftest:
        return selftest()

    res_path = args.results or os.path.join(args.root, "results.json")
    if args.from_trajectories or not os.path.exists(res_path):
        source = "live trajectories (prospective, pre --score)"
        draws = draws_from_trajectories(args.root)
    else:
        source = f"results.json ({os.path.relpath(res_path, LAB)})"
        try:
            draws = draws_from_results(res_path)
        except Exception as exc:  # noqa: BLE001
            print(f"FATAL: unreadable results file {res_path}: {exc}", file=sys.stderr)
            return 3
    if not draws:
        print("FATAL: no draws available (no trajectory store and no results.json)", file=sys.stderr)
        return 3

    props = G.properties()
    rep = readout(draws, props, recorder_from_store(args.root))
    rep["source"] = source
    rep["n_draws_loaded"] = len(draws)
    print(render_text(rep, source))

    if args.json_out:
        with open(args.json_out, "w") as fh:
            json.dump(rep, fh, indent=1, sort_keys=True)
            fh.write("\n")
        print(f"\nwrote {args.json_out}")
    if args.md_out:
        with open(args.md_out, "w") as fh:
            fh.write(render_markdown(rep, source))
        print(f"wrote {args.md_out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
