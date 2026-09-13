#!/usr/bin/env python3
"""EXP-013 amendment-003 readout — the PRIMARY union endpoint beside a VOID-FREE secondary.

READ-ONLY. $0.00. No key read, no network, no checker re-run, no frozen file touched. It imports
the FROZEN gate (`experiments/EXP-013/benchmark_gate_013.py`) and calls that module's own
`union_endpoint` — the endpoint is never re-implemented here, so the primary numbers this prints
are the numbers the gate will render at verdict time.

WHY IT EXISTS (amendment-003 §4; written pre-results; `benchmark_gate_013.py` untouched):
`union_endpoint` reads a hot arm's `recorded_vector` unconditionally — it has no CRASHED guard — so
a CRASHED arm whose void render is ALL-TRUE satisfies §5.1 clause 4 outright (live instance: R3
draw 6). Amendment-003 forbids a gate edit (the registration is silent on a hot-arm void, so the
frozen reading *is* the registered reading) and requires instead:

  §4.2  every void-derived satisfaction is NAMED (draw + cost) before any rate is quoted;
  §4.3  a secondary reading, `p_union_void_free`, computed by the gate's own `union_endpoint` with
        each non-rendering arm's vector forced all-false, reported beside the primary.

This instrument is that reporting path. It changes no threshold, no verdict mapping, no fixture,
no frozen artifact, and it does not pick a winner: the primary stays exactly as pre-registered and
the secondary is disclosure.

NON-RENDERING (the forced set): a record whose `checker_state` is not PASS/FAIL (CRASHED), or a
FAIL whose `failure_mode` is null — exactly the class `scripts/audit_exp013_records.py` censuses as
"carrying no readable failure information". Force-all-false is a no-op on an already all-false
void, so on today's corpus this class and the amendment's literal CRASHED-only set give identical
numbers; the wider class is used so a future all-true FAIL-void cannot move a rate unlabelled.
(Operator clarification, pre-results.)

SOURCES: `experiments/EXP-013/results.json` when it exists (the scored artifact the gate reads);
otherwise the live `trajectories/` store (prospective, before `--score` exists). A prospective
union is computed over the arms that EXIST, and R4 is absent through phase B1 — the union can only
GROW when R4 lands, which makes a satisfaction strictly harder, so every count printed before
`--score` is an UPPER BOUND (brief §8). The header always names the source used.

USAGE
  python3 scripts/report_exp013_readout.py                     # live trajectories (or results.json)
  python3 scripts/report_exp013_readout.py --results PATH
  python3 scripts/report_exp013_readout.py --from-trajectories
  python3 scripts/report_exp013_readout.py --json OUT.json --markdown OUT.md
  python3 scripts/report_exp013_readout.py --selftest          # prove it FIRES (and stays quiet)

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
EXP = os.path.join(LAB, "experiments", "EXP-013")

if EXP not in sys.path:
    sys.path.insert(0, EXP)
import benchmark_gate_013 as G  # noqa: E402  (the frozen gate — imported, never edited)

HOT_ORDER = ("C1_field", "R3", "R4")
COLD_ARM = "A0_cold"


# ---------------------------------------------------------------- record helpers

def is_non_rendering(rec):
    """A record that carries no readable failure information (the void class)."""
    state, mode = rec.get("checker_state"), rec.get("failure_mode")
    return state == "CRASHED" or (state == "FAIL" and mode is None)


def vec_shape(vec):
    vals = list((vec or {}).values())
    if not vals:
        return "empty"
    if all(v is True for v in vals):
        return "ALL-TRUE"
    if not any(vals):
        return "all-FALSE"
    return f"MIXED ({sum(1 for v in vals if v)}/{len(vals)} true)"


def _rec_from_traj(obj):
    r = obj.get("record_013") or {}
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


def draws_from_results(path):
    with open(path) as fh:
        res = json.load(fh)
    out = {}
    for _tid, blk in (res.get("tasks") or {}).items():
        for k, d in (blk.get("draws") or {}).items():
            out[str(k)] = d
    return out


# ---------------------------------------------------------------- the readout

def _sorted_draws(draws):
    return sorted(draws, key=lambda x: int(x) if str(x).isdigit() else 0)


def readout(draws, props):
    present = tuple(a for a in HOT_ORDER if any(a in (d.get("hot") or {}) for d in draws.values()))
    saved = G.HOT_ARMS

    def ep(draw):
        """Call the FROZEN gate's own endpoint on one draw, with HOT_ARMS set to the arms that
        draw actually carries (R4 is absent through B1; a draw may also be mid-write)."""
        arms = tuple(a for a in HOT_ORDER if a in (draw.get("hot") or {}))
        G.HOT_ARMS = arms
        return G.union_endpoint(draw, props)

    per, per_alt = {}, {}
    try:
        for k in _sorted_draws(draws):
            if not (draws[k].get("hot") or {}):
                continue
            per[k] = ep(draws[k])
        alt = json.loads(json.dumps(draws))
        for _k, d in alt.items():
            for _a, rec in (d.get("hot") or {}).items():
                if is_non_rendering(rec):
                    rec["recorded_vector"] = {p: False for p in props}
        for k in per:
            per_alt[k] = ep(alt[k])
    finally:
        G.HOT_ARMS = saved

    evaluable = [k for k in per if per[k]["evaluable"]]
    n_eval = len(evaluable)
    primary, void_free = {}, {}
    for arm in present:
        s = sum(1 for k in evaluable if per[k]["satisfied"].get(arm))
        sf = sum(1 for k in evaluable if per_alt[k]["satisfied"].get(arm))
        primary[arm] = {"satisfied": s, "n_eval": n_eval, "p": (s / n_eval if n_eval else None)}
        void_free[arm] = {"satisfied": sf, "n_eval": n_eval,
                          "p": (sf / n_eval if n_eval else None)}

    flags, non_rendering = [], []
    for k in _sorted_draws(per):
        for arm in present:
            rec = (draws[k].get("hot") or {}).get(arm) or {}
            if is_non_rendering(rec):
                non_rendering.append({"draw": k, "arm": arm,
                                      "checker_state": rec.get("checker_state"),
                                      "failure_mode": rec.get("failure_mode"),
                                      "vector_shape": vec_shape(rec.get("recorded_vector")),
                                      "cost_usd": rec.get("cost_usd") or 0.0,
                                      "union": per[k]["union"] if per[k]["evaluable"] else None,
                                      "evaluable": per[k]["evaluable"]})
            if per[k]["satisfied"].get(arm) and not per_alt[k]["satisfied"].get(arm):
                flags.append({"draw": k, "arm": arm,
                              "checker_state": rec.get("checker_state"),
                              "failure_mode": rec.get("failure_mode"),
                              "vector_shape": vec_shape(rec.get("recorded_vector")),
                              "cost_usd": rec.get("cost_usd") or 0.0,
                              "union": per[k]["union"]})
    per_draw = {k: {"comparable": per[k]["comparable"], "evaluable": per[k]["evaluable"],
                    "has_target": per[k]["has_target"], "union": per[k]["union"],
                    "satisfied": per[k]["satisfied"],
                    "satisfied_void_free": per_alt[k]["satisfied"]}
                for k in _sorted_draws(per)}
    return {"present_arms": list(present), "evaluable_draws": evaluable,
            "n_eval": n_eval, "primary": primary, "void_free": void_free,
            "void_derived_satisfactions": flags, "non_rendering_records": non_rendering,
            "union_per_evaluable_draw": {k: per[k]["union"] for k in evaluable},
            "per_draw": per_draw,
            "arms_absent": [a for a in HOT_ORDER if a not in present]}


def _pct(x):
    return "n/a" if x is None else f"{x:.4f}"


def render_text(rep, source):
    L = []
    L.append(f"EXP-013 amendment-003 readout — source: {source}")
    L.append(f"  hot arms present: {', '.join(rep['present_arms']) or '(none)'}"
             + (f"   absent: {', '.join(rep['arms_absent'])}" if rep["arms_absent"] else ""))
    L.append(f"  evaluable draws (cold comparable AND non-empty union): "
             f"{rep['evaluable_draws']}  (n={rep['n_eval']})")
    if rep["union_per_evaluable_draw"]:
        for k, u in rep["union_per_evaluable_draw"].items():
            L.append(f"    draw {k}: union = {u}")
    L.append("  per arm:")
    for arm in rep["present_arms"]:
        pr, vf = rep["primary"][arm], rep["void_free"][arm]
        delta = "" if pr["satisfied"] == vf["satisfied"] else \
                f"   <== void moves this arm by {vf['satisfied'] - pr['satisfied']:+d}"
        L.append(f"    {arm:<9} p_union {pr['satisfied']}/{pr['n_eval']} = {_pct(pr['p'])}"
                 f"   |   p_union_void_free {vf['satisfied']}/{vf['n_eval']} = {_pct(vf['p'])}{delta}")
    L.append(f"  VOID-DERIVED SATISFACTIONS (amendment-003 §4.2 — a satisfaction the arm did not "
             f"render): {len(rep['void_derived_satisfactions'])}")
    for f in rep["void_derived_satisfactions"]:
        L.append(f"    * {f['arm']} draw {f['draw']} — checker_state={f['checker_state']}, "
                 f"failure_mode={f['failure_mode']}, vector={f['vector_shape']}, "
                 f"cost=${f['cost_usd']:.6f}, union={f['union']}  "
                 f"(NOT a rendered reading: the §5.1 bar is met by the void render)")
    L.append("  REACHABILITY (amendment-004, added 2026-09-13 18:3x EDT): not one of these is "
             "reachable in a VERDICT. Every CRASHED record is a SCHEMA ERROR in the frozen gate "
             "(REC_FIELDS demands a non-null checker_token; the CRASHED clause demands a null one), "
             "so a corpus containing one exits 3 with no verdict — before union_endpoint is consulted.")
    L.append(f"  non-rendering records on the corpus (CRASHED, or FAIL with mode null): "
             f"{len(rep['non_rendering_records'])}")
    for r in rep["non_rendering_records"]:
        L.append(f"    ~ {r['arm']} draw {r['draw']} state={r['checker_state']} "
                 f"mode={r['failure_mode']} vector={r['vector_shape']} cost=${r['cost_usd']:.6f} "
                 f"evaluable_draw={r['evaluable']}"
                 + (f" union={r['union']}" if r["evaluable"] else " (draw not evaluable — N/A)"))
    if rep["arms_absent"]:
        L.append("  CAVEAT (brief §8): the union is computed over the arms that exist; "
                 f"{', '.join(rep['arms_absent'])} absent ⇒ the union can only GROW, so these "
                 "satisfaction counts are an UPPER BOUND.")
    return "\n".join(L)


def render_markdown(rep, source):
    L = [f"### EXP-013 amendment-003 readout (source: {source})", ""]
    L.append(f"- hot arms present: {', '.join(rep['present_arms']) or '(none)'}"
             + (f" (absent: {', '.join(rep['arms_absent'])})" if rep["arms_absent"] else ""))
    L.append(f"- evaluable draws: {rep['evaluable_draws']} (n={rep['n_eval']})")
    for k, u in rep["union_per_evaluable_draw"].items():
        L.append(f"  - draw {k}: union = {u}")
    L.append("")
    L.append("| arm | p_union | p_union_void_free | void delta |")
    L.append("|---|---|---|---|")
    for arm in rep["present_arms"]:
        pr, vf = rep["primary"][arm], rep["void_free"][arm]
        d = vf["satisfied"] - pr["satisfied"]
        L.append(f"| {arm} | {pr['satisfied']}/{pr['n_eval']} = {_pct(pr['p'])} "
                 f"| {vf['satisfied']}/{vf['n_eval']} = {_pct(vf['p'])} | {d:+d} |")
    L.append("")
    if rep["void_derived_satisfactions"]:
        L.append("**Void-derived satisfactions (named before any rate, amendment-003 §4.2):**")
        for f in rep["void_derived_satisfactions"]:
            L.append(f"- `{f['arm']}` draw {f['draw']} — state={f['checker_state']}, "
                     f"vector={f['vector_shape']}, cost=${f['cost_usd']:.6f}, union={f['union']}")
    else:
        L.append("**Void-derived satisfactions:** none.")
    L.append("")
    L.append("> **Reachability (amendment-004):** none of these is reachable in a *verdict*. Every "
             "CRASHED record is a **schema error** in the frozen gate (`REC_FIELDS` demands a "
             "non-null `checker_token`; the CRASHED clause demands a null one), so a corpus "
             "containing one exits 3 with **no verdict**, before `union_endpoint` is consulted.")
    if rep["arms_absent"]:
        L.append("")
        L.append(f"> Upper bound only: {', '.join(rep['arms_absent'])} absent — the union can only "
                 "grow, which makes a satisfaction strictly harder (brief §8).")
    return "\n".join(L) + "\n"


# ---------------------------------------------------------------- self-test

def selftest():
    """PROVE the flag FIRES on a void-derived satisfaction, and stays quiet on a safe void.

    Synthetic draws only; nothing on disk is read beyond the frozen spec's property ids, and
    nothing is written.
    """
    props = G.properties()
    ok = True

    def rec(vec, state, mode, cost=0.007):
        return {"recorded_vector": vec, "checker_state": state, "failure_mode": mode,
                "cost_usd": cost}

    target = G.CONV_PROPERTY
    base_t = {p: (p != target) for p in props}              # cold FAILs ONLY the named property
    full = {p: True for p in props}                         # a complete pass
    void_true = {p: True for p in props}                    # the all-true void render
    void_false = {p: False for p in props}                  # the union-safe void render

    def draw(cold_state, cold_mode, base, hot):
        return {"cold": {COLD_ARM: rec(base, cold_state, cold_mode, 0.002)}, "hot": hot}

    def hot(field_vec, field_state, field_mode, void):
        return {"C1_field": rec(field_vec, field_state, field_mode),
                "R3": rec(void, "CRASHED", None)}

    # (1) the live shape (R3 d6): cold fails only the target, the field arm solves it cleanly,
    #     the CRASHED control renders ALL-TRUE -> the void satisfies the union for free.
    d1 = draw("FAIL", "PROPERTY", base_t, hot(full, "PASS", None, void_true))
    # (2) same draw, the void renders all-false -> union-safe, no satisfaction, no flag.
    d2 = draw("FAIL", "PROPERTY", base_t, hot(full, "PASS", None, void_false))
    # (3) a non-evaluable draw (COLLECTION cold) with the same all-true void -> N/A, never a pass.
    d3 = draw("FAIL", "COLLECTION", {p: False for p in props}, hot(full, "PASS", None, void_true))
    # (4) the sharper branch: NO arm renders the target, the void alone MANUFACTURES the union
    #     (it is the only arm passing a property the cold failed) and then satisfies it.
    d4 = draw("FAIL", "PROPERTY", base_t, hot(void_false, "FAIL", "PROPERTY", void_true))

    rep = readout({"1": d1, "2": d2, "3": d3, "4": d4}, props)
    print(render_text(rep, "SELFTEST (synthetic, no file read, $0.00)"))
    pd = rep["per_draw"]

    checks = []
    checks.append(("the union is read on the live-shaped draw (union = [target])",
                   pd["1"]["union"] == [target] and pd["1"]["evaluable"]))
    checks.append(("exactly 2 void-derived satisfactions named, both R3 (draws 1 and 4)",
                   [f["arm"] for f in rep["void_derived_satisfactions"]] == ["R3", "R3"]
                   and [f["draw"] for f in rep["void_derived_satisfactions"]] == ["1", "4"]
                   and all(f["vector_shape"] == "ALL-TRUE"
                           for f in rep["void_derived_satisfactions"])))
    checks.append(("p_union(R3) 2/3 = 0.6667 vs p_union_void_free(R3) 0/3 = 0.0000",
                   rep["primary"]["R3"]["satisfied"] == 2 and rep["n_eval"] == 3
                   and rep["void_free"]["R3"]["satisfied"] == 0))
    checks.append(("the field arm's genuine solves are untouched by the void-free reading "
                   "(C1_field 2/3 both ways)",
                   rep["primary"]["C1_field"]["satisfied"] == 2
                   and rep["void_free"]["C1_field"]["satisfied"] == 2))
    checks.append(("the all-false void (draw 2) satisfies nothing and raises no flag",
                   not pd["2"]["satisfied"]["R3"] and not pd["2"]["satisfied_void_free"]["R3"]
                   and pd["2"]["evaluable"]))
    checks.append(("a CRASHED all-true arm on a non-evaluable draw is N/A in BOTH readings "
                   "(draw 3)",
                   not pd["3"]["evaluable"] and not pd["3"]["satisfied"]["R3"]
                   and not pd["3"]["satisfied_void_free"]["R3"]))
    checks.append(("a void can MANUFACTURE evaluability (draw 4: union = [target] supplied by "
                   "the void, R3 satisfied, C1_field not)",
                   pd["4"]["union"] == [target] and pd["4"]["evaluable"]
                   and pd["4"]["satisfied"]["R3"] and not pd["4"]["satisfied"]["C1_field"]
                   and not pd["4"]["satisfied_void_free"]["R3"]))
    checks.append(("R4 is reported absent, so the caveat is honest",
                   rep["arms_absent"] == ["R4"]))
    checks.append(("the gate module is not mutated: HOT_ARMS restored",
                   G.HOT_ARMS == ("C1_field", "R3", "R4")))

    for label, passed in checks:
        print(f"  [{'PASS' if passed else 'FAIL'}] {label}")
        ok = ok and passed
    print("SELFTEST: " + ("OK — the flag fires on a void-derived satisfaction and stays quiet "
                          "on a union-safe void" if ok else "PROBLEMS"))
    return 0 if ok else 1


# ---------------------------------------------------------------- main

def main() -> int:
    ap = argparse.ArgumentParser(description="EXP-013 amendment-003 primary/void-free readout")
    ap.add_argument("--results", default=None, help="results.json to read (default: EXP-013's)")
    ap.add_argument("--from-trajectories", action="store_true",
                    help="build the readout from the live trajectory store")
    ap.add_argument("--json", dest="json_out", default=None, help="write the readout as JSON")
    ap.add_argument("--markdown", dest="md_out", default=None, help="write a results.md fragment")
    ap.add_argument("--selftest", action="store_true", help="prove the flag fires ($0.00)")
    args = ap.parse_args()

    if args.selftest:
        return selftest()

    res_path = args.results or os.path.join(EXP, "results.json")
    if args.from_trajectories or not os.path.exists(res_path):
        source = "live trajectories (prospective, pre --score)"
        draws = draws_from_trajectories(EXP)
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
    rep = readout(draws, props)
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
