#!/usr/bin/env python3
"""census_exp013_dose.py — EXP-013's DELIVERED-DOSE census: did the rung-4 block actually reach the arm?

READ-ONLY. $0.00. No key read, no network, no checker re-run, no frozen artifact touched, no file in
the record store written. It reads the live trajectory store, the spend ledger and the arm counters,
imports the FROZEN gate (`experiments/EXP-013/benchmark_gate_013.py`) for its property ids, its arm
names and its `union_endpoint`, and imports `scripts/report_exp013_readout.py` for the gate-shaped
draw assembly and the amendment-003 primary/void-free readout. No endpoint is re-implemented here and
no verdict is rendered: the gate is the only thing that judges.

WHY IT EXISTS (written pre-verdict, B2 in flight; the gate, seal, thresholds, endpoints, arms, N,
budget, geometry and the runner are all untouched, and nothing below can promote, park or close the
experiment):

The registered design is INTENTION-TO-TREAT (brief section 3.2 / HYP-019 P3) and section 3.1 says
what happens when the recorder does not emit: *an unparseable recorder reply is recorded as
`rung4_recorder_failed`, the block is handed with the R3 content only, and the draw is reported
(intention-to-treat)*. That rule has a mechanical consequence an ITT rate cannot show by itself: on a
draw whose recorder failed, the treatment arm is handed a block BYTE-IDENTICAL to the control arm's,
so that draw's R3-vs-R4 contrast carries **zero** dose and can only measure run-to-run stochasticity.
The ITT `p_union(R4)` therefore has a ceiling equal to the fraction of evaluable draws on which the
block was actually delivered — knowable NOW, per draw, before the gate runs, and required to be named
before any rate is quoted (the METHOD-003 all-failure-limitation duty).

What it reports:

  1. the recorder's own reliability — calls, parses, failures, how many failures are ceiling-bound
     emissions of nothing, tokens/latency/cost, Wilson + exact Clopper-Pearson intervals;
  2. per draw, the DOSE CLASS from the records alone —
       delivered    the R4 arm was handed the rung-4 block (`handed_record.form == "R4"`),
                    i.e. the coupling lines were actually appended;
       null_dose    the draw is applicable but R4 was handed the rung-3 block (form "R3",
                    payload length equal to the control's) — the ITT-null contrast;
       inapplicable no property-level cold failure: no record was handed to any arm;
       pending      the R4 arm's record does not exist yet (mid-flight);
  3. the ITT `p_union` from the frozen gate's own endpoint beside the OBSERVED, NON-GATING readings on
     the `delivered` subset and the `null_dose` subset, each at its own denominator (section 3.2 /
     HYP-019 P3), plus the null-dose R3-vs-R4 agreement (the stochasticity floor);
  4. the arithmetic ceiling this implies for H-1, stated as a handicap (the gate's own `UNION_FLOOR`,
     read from the frozen module, never restated by hand) — never as a verdict.

Usage:
  python3 scripts/census_exp013_dose.py                        # live store, text
  python3 scripts/census_exp013_dose.py --json OUT.json --markdown OUT.md
  python3 scripts/census_exp013_dose.py --selftest             # synthetic fixtures, $0.00

EXIT: 0 census produced · 3 unreadable source · 1 --selftest failure.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import glob
import hashlib
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LAB = os.path.dirname(HERE)
EXP = os.path.join(LAB, "experiments", "EXP-013")

for _p in (HERE, EXP):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import benchmark_gate_013 as G            # noqa: E402  the frozen gate — imported, never edited
import report_exp013_readout as R         # noqa: E402  the endpoint readout — reused, never edited


def _load_by_path(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


S = _load_by_path("exp013_stats", os.path.join(LAB, "evaluations", "stats.py"))

DELIVERED = "delivered"
NULL_DOSE = "null_dose"
INAPPLICABLE = "inapplicable"
PENDING = "pending"


# ---------------------------------------------------------------- store reads

def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def store_fingerprint(exp_dir):
    """A cheap tamper/landing detector: the ledger's hash + every store file's size/mtime."""
    fp = {"ledger": None, "trajectories": {}, "counters": {}}
    ledger = os.path.join(exp_dir, "spend_ledger.jsonl")
    if os.path.exists(ledger):
        fp["ledger"] = sha256_file(ledger)
    for sub in ("trajectories", "counters"):
        for path in sorted(glob.glob(os.path.join(exp_dir, sub, "*"))):
            st = os.stat(path)
            fp[sub][os.path.basename(path)] = [st.st_size, st.st_mtime_ns]
    return fp


def load_ledger(path):
    rows = []
    if not os.path.exists(path):
        return rows
    with open(path) as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except Exception:  # noqa: BLE001 — a half-written tail line is skipped, never guessed
                continue
    return rows


def _read_json(path):
    try:
        with open(path) as fh:
            return json.load(fh)
    except Exception:  # noqa: BLE001 — a half-written in-flight trajectory is skipped
        return None


def trajectory(exp_dir, draw, arm):
    hits = glob.glob(os.path.join(exp_dir, "trajectories", f"draw{int(draw):02d}-{arm}-*.json"))
    return _read_json(hits[0]) if hits else None


def recorder_index(rows):
    """Per draw: the registered recorder line items, with latency DERIVED from the ledger clock."""
    out = {}
    for r in rows:
        if r.get("arm") != "recorder":
            continue
        d = r.get("draw")
        if d is None:
            continue
        slot = out.setdefault(int(d), {"started": [], "finished": []})
        if r.get("event") == "recorder_started":
            slot["started"].append(r)
        elif r.get("event") == "recorder_finished":
            slot["finished"].append(r)
    for d, slot in out.items():
        for fin in slot["finished"]:
            fin["_latency_s_derived"] = None
            for st in slot["started"]:
                if st.get("attempt") != fin.get("attempt"):
                    continue
                try:
                    t0 = _dt.datetime.fromisoformat(st["at"])
                    t1 = _dt.datetime.fromisoformat(fin["at"])
                    fin["_latency_s_derived"] = round((t1 - t0).total_seconds(), 1)
                except Exception:  # noqa: BLE001
                    pass
    return out


# ---------------------------------------------------------------- the census

def _cold_applicable(cold_traj):
    rec = (cold_traj or {}).get("record_013") or {}
    return rec.get("failure_mode") == "PROPERTY", rec


def classify(exp_dir, draw, rec_events):
    """One draw's dose class, from the records alone (never a flag the runner could set loosely)."""
    cold_traj = trajectory(exp_dir, draw, G.COLD_ARM)
    applicable, _cold = _cold_applicable(cold_traj)
    r3 = trajectory(exp_dir, draw, G.CONTROL)
    r4 = trajectory(exp_dir, draw, G.TREATMENT)
    r3h = (r3 or {}).get("handed_record")
    r4h = (r4 or {}).get("handed_record")
    fin = (rec_events.get(int(draw)) or {}).get("finished") or []
    fin = fin[-1] if fin else None
    if not applicable:
        cls = INAPPLICABLE
    elif r4 is None:
        cls = PENDING
    elif (r4h or {}).get("form") == "R4":
        cls = DELIVERED
    else:
        cls = NULL_DOSE
    return {
        "draw": str(draw),
        "dose_class": cls,
        "cold_applicable": bool(applicable),
        "cold_state": ((cold_traj or {}).get("record_013") or {}).get("checker_state"),
        "cold_failure_mode": ((cold_traj or {}).get("record_013") or {}).get("failure_mode"),
        "recorder_present": fin is not None,
        "recorder_parsed": (fin or {}).get("parsed"),
        "recorder_dose": (fin or {}).get("dose"),
        "recorder_tokens": (fin or {}).get("completion_tokens"),
        "recorder_max_tokens": (fin or {}).get("max_tokens"),
        "recorder_ceiling_hit": bool(fin and (fin.get("completion_tokens") or [None])[-1]
                                     == fin.get("max_tokens")),
        "recorder_cost_usd": (fin or {}).get("cost_usd"),
        "recorder_latency_s_derived": (fin or {}).get("_latency_s_derived"),
        "r3_handed_form": (r3h or {}).get("form") if r3h else None,
        "r4_handed_form": (r4h or {}).get("form") if r4h else None,
        "r3_payload_chars": (r3h or {}).get("payload_chars") if r3h else None,
        "r4_payload_chars": (r4h or {}).get("payload_chars") if r4h else None,
        "r3_got_record": r3h is not None,
        "r4_got_record": r4h is not None,
    }


def _rate(subset, per_draw, arm, key="satisfied"):
    k = sum(1 for d in subset if (per_draw.get(d) or {}).get(key, {}).get(arm))
    return {"k": k, "n": len(subset), "p": (k / len(subset) if subset else None)}


def census(exp_dir, ledger_path):
    rows = load_ledger(ledger_path)
    rec_events = recorder_index(rows)
    draws = R.draws_from_trajectories(exp_dir)
    props = G.properties()
    rep = R.readout(draws, props) if draws else None

    known = sorted({int(d) for d in draws} | {int(r["draw"]) for r in rows
                                              if r.get("arm") == "recorder" and r.get("draw") is not None})
    classes = [classify(exp_dir, d, rec_events) for d in known]
    by_draw = {c["draw"]: c for c in classes}

    per_draw = (rep or {}).get("per_draw") or {}
    evaluable = list((rep or {}).get("evaluable_draws") or [])
    delivered_eval = [d for d in evaluable if by_draw.get(d, {}).get("dose_class") == DELIVERED]
    null_eval = [d for d in evaluable if by_draw.get(d, {}).get("dose_class") == NULL_DOSE]

    finished = [r for r in rows if r.get("arm") == "recorder" and r.get("event") == "recorder_finished"]
    parsed = [r for r in finished if r.get("parsed") is True]
    failed = [r for r in finished if r.get("parsed") is False]
    ceiling = [r for r in failed if (r.get("completion_tokens") or [None])[-1] == r.get("max_tokens")]
    n_fin = len(finished)
    rec = {
        "calls_finished": n_fin,
        "parsed": len(parsed),
        "failed": len(failed),
        "failure_rate": (len(failed) / n_fin if n_fin else None),
        "failure_rate_wilson": (S.wilson_ci(len(failed), n_fin) if n_fin else None),
        "failure_rate_clopper_pearson": (S.clopper_pearson_ci(len(failed), n_fin) if n_fin else None),
        "ceiling_bound_failures": len(ceiling),
        "ceiling_bound_note": ("every failure that emitted nothing stopped exactly at its own "
                               "per-call ceiling" if len(ceiling) == len(failed) else
                               "some failures are NOT ceiling-bound — read them individually"),
        "coupled": sum(1 for r in finished if r.get("dose") == "coupled"),
        "tokens_total": sum(sum(r.get("completion_tokens") or []) for r in finished),
        "cost_usd_total": round(sum(r.get("cost_usd") or 0.0 for r in finished), 6),
        "latency_s_total_derived": round(sum(r.get("_latency_s_derived") or 0.0 for r in finished), 1),
    }

    n_eval = len(evaluable)
    delivered_rate = (len(delivered_eval) / n_eval if n_eval else None)
    # NOT a hard ceiling: a null-dose draw can still satisfy the bar by run-to-run stochasticity
    # (the fixture below proves it), so this names the share of the ITT denominator the record's
    # CONTENT can be responsible for, and nothing more.
    null_sat = sum(1 for d in null_eval
                   if (per_draw.get(d) or {}).get("satisfied", {}).get(G.TREATMENT))
    handicap = {
        "evaluable_draws": n_eval,
        "delivered_evaluable": len(delivered_eval),
        "null_dose_evaluable": len(null_eval),
        "delivered_fraction": delivered_rate,
        "dose_attributable_share": delivered_rate,
        "hard_ceiling": False,
        "null_dose_treatment_satisfactions": null_sat,
        "h1_union_floor": G.UNION_FLOOR,
        "delivered_share_meets_h1_floor": (delivered_rate is not None
                                           and delivered_rate >= G.UNION_FLOOR),
        "reading": ("the record's content can be responsible for at most the delivered share of the "
                    "ITT denominator; on the null-dose remainder a satisfaction is stochasticity, "
                    "not the record"),
    }

    endpoints = {
        "itt": {arm: (rep or {}).get("primary", {}).get(arm) for arm in (G.CONTROL, G.TREATMENT)},
        "itt_void_free": {arm: (rep or {}).get("void_free", {}).get(arm)
                          for arm in (G.CONTROL, G.TREATMENT)},
        "delivered_subset_OBSERVED_NON_GATING": {
            "denominator_draws": delivered_eval,
            G.CONTROL: _rate(delivered_eval, per_draw, G.CONTROL),
            G.TREATMENT: _rate(delivered_eval, per_draw, G.TREATMENT)},
        "null_dose_subset_OBSERVED_NON_GATING": {
            "denominator_draws": null_eval,
            G.CONTROL: _rate(null_eval, per_draw, G.CONTROL),
            G.TREATMENT: _rate(null_eval, per_draw, G.TREATMENT)},
    }

    # the null-dose draws are the free stochasticity contrast: same handed block, two runs
    contrast = []
    for d in null_eval:
        s3 = bool((per_draw.get(d) or {}).get("satisfied", {}).get(G.CONTROL))
        s4 = bool((per_draw.get(d) or {}).get("satisfied", {}).get(G.TREATMENT))
        contrast.append({"draw": d, "r3_satisfied": s3, "r4_satisfied": s4,
                         "agree": s3 == s4})
    agree = sum(1 for c in contrast if c["agree"])

    counts = {cls: sum(1 for c in classes if c["dose_class"] == cls)
              for cls in (DELIVERED, NULL_DOSE, INAPPLICABLE, PENDING)}
    return {
        "instrument": "census_exp013_dose.py",
        "generated_at": _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds"),
        "exp_dir": os.path.relpath(exp_dir, LAB),
        "n_draws_known": len(known),
        "n_draws_with_records": len(draws),
        "dose_class_counts": counts,
        "recorder": rec,
        "handicap": handicap,
        "endpoints": endpoints,
        "null_dose_contrast": {"draws": contrast, "agree": agree, "n": len(contrast)},
        "per_draw": [dict(by_draw[d], satisfied_r3=(per_draw.get(d) or {}).get("satisfied", {}).get(G.CONTROL),
                          satisfied_r4=(per_draw.get(d) or {}).get("satisfied", {}).get(G.TREATMENT),
                          union=((per_draw.get(d) or {}).get("union")),
                          evaluable=bool((per_draw.get(d) or {}).get("evaluable")),
                          has_target=(per_draw.get(d) or {}).get("has_target"))
                     for d in sorted(by_draw, key=lambda x: int(x))],
        "void_free_note": ("the ITT readings above are the frozen gate's own endpoint; the "
                           "delivered/null-dose subsets are OBSERVED disclosure at their own "
                           "denominators (brief section 3.2 / HYP-019 P3) and cannot promote, park "
                           "or close the experiment"),
    }


# ---------------------------------------------------------------- rendering

def _ci(pair):
    return "n/a" if pair is None else f"[{pair[0]:.3f}, {pair[1]:.3f}]"


def _pct(x):
    return "n/a" if x is None else f"{x:.4f}"


def render_text(c):
    L = []
    L.append(f"EXP-013 delivered-dose census — {c['generated_at']} — source: {c['exp_dir']} "
             "(READ-ONLY, $0.00)")
    h, r = c["handicap"], c["recorder"]
    L.append("")
    L.append("DOSE CLASSES (per draw, from the records alone)")
    for cls in (DELIVERED, NULL_DOSE, INAPPLICABLE, PENDING):
        L.append(f"  {cls:13s} {c['dose_class_counts'][cls]}")
    L.append("")
    L.append("RECORDER (the record-authoring step; brief section 3.1)")
    L.append(f"  calls {r['calls_finished']} · parsed {r['parsed']} · rung4_recorder_failed "
             f"{r['failed']} · coupled {r['coupled']}")
    L.append(f"  failure rate {_pct(r['failure_rate'])}  Wilson95 {_ci(r['failure_rate_wilson'])}  "
             f"exact CP95 {_ci(r['failure_rate_clopper_pearson'])}")
    L.append(f"  ceiling-bound failures {r['ceiling_bound_failures']}/{r['failed']} "
             f"({r['ceiling_bound_note']})")
    L.append(f"  tokens {r['tokens_total']} · cost ${r['cost_usd_total']:.6f} · latency "
             f"{r['latency_s_total_derived']}s (derived from the ledger clock)")
    L.append("")
    L.append("ENDPOINTS (the gate's own union_endpoint; the ITT columns are the pre-registered ones)")
    itt = c["endpoints"]["itt"]
    ittv = c["endpoints"]["itt_void_free"]
    dl = c["endpoints"]["delivered_subset_OBSERVED_NON_GATING"]
    nl = c["endpoints"]["null_dose_subset_OBSERVED_NON_GATING"]
    for arm in (G.CONTROL, G.TREATMENT):
        a = itt.get(arm) or {}
        av = ittv.get(arm) or {}
        L.append(f"  p_union({arm}) ITT {a.get('satisfied', 0)}/{a.get('n_eval', 0)} = "
                 f"{_pct(a.get('p'))}   void-free {av.get('satisfied', 0)}/{av.get('n_eval', 0)} = "
                 f"{_pct(av.get('p'))}")
    for label, blk in (("delivered subset (OBSERVED, non-gating)", dl),
                       ("null-dose subset (OBSERVED, non-gating)", nl)):
        L.append(f"  {label}: draws {blk['denominator_draws']}")
        for arm in (G.CONTROL, G.TREATMENT):
            b = blk[arm]
            L.append(f"      {arm} {b['k']}/{b['n']} = {_pct(b['p'])}")
    L.append("")
    L.append("H-1 HANDICAP (arithmetic, NOT a verdict)")
    L.append(f"  evaluable {h['evaluable_draws']} · delivered {h['delivered_evaluable']} · "
             f"null-dose {h['null_dose_evaluable']} · delivered fraction {_pct(h['delivered_fraction'])}")
    L.append(f"  the record's content can be responsible for at most the delivered share "
             f"{_pct(h['dose_attributable_share'])} of the ITT denominator — NOT a hard ceiling: "
             f"a null-dose draw can still satisfy the bar by stochasticity, and "
             f"{h['null_dose_treatment_satisfactions']} already has")
    L.append(f"  delivered share vs the gate's H-1 floor {h['h1_union_floor']}: "
             f"{h['delivered_share_meets_h1_floor']} (if it stays below, no rate of integration "
             f"could clear H-1 without the null-dose luck counting for most of it)")
    nc = c["null_dose_contrast"]
    L.append(f"  null-dose contrast (same handed block, two runs): R3/R4 agree on {nc['agree']}/{nc['n']}")
    L.append("")
    L.append("PER DRAW")
    L.append("  draw | dose_class   | cold            | rec parsed/dose   | tok/max | R3 form/len | "
             "R4 form/len | eval | R3 sat | R4 sat")
    for d in c["per_draw"]:
        L.append("  {draw:>4} | {dose_class:12s} | {cold:15s} | {rp}/{rdose:<9} | {tok:>7} | "
                 "{r3:>11} | {r4:>11} | {ev:>4} | {s3:>6} | {s4:>6}".format(
                     draw=d["draw"], dose_class=d["dose_class"],
                     cold=f"{d['cold_state']}/{d['cold_failure_mode']}",
                     rp=str(d["recorder_parsed"]), rdose=str(d["recorder_dose"]),
                     tok=f"{d['recorder_tokens'][-1] if d['recorder_tokens'] else '-'}"
                         f"/{d['recorder_max_tokens']}",
                     r3=f"{d['r3_handed_form']}/{d['r3_payload_chars']}",
                     r4=f"{d['r4_handed_form']}/{d['r4_payload_chars']}",
                     ev=str(bool(d["evaluable"])), s3=str(d["satisfied_r3"]),
                     s4=str(d["satisfied_r4"])))
    L.append("")
    L.append(c["void_free_note"])
    return "\n".join(L)


def render_markdown(c):
    h, r = c["handicap"], c["recorder"]
    itt = c["endpoints"]["itt"]
    dl = c["endpoints"]["delivered_subset_OBSERVED_NON_GATING"]
    nl = c["endpoints"]["null_dose_subset_OBSERVED_NON_GATING"]
    L = [f"### Delivered-dose census (read-only, $0.00 — {c['generated_at']})", "",
         "| dose class | draws |", "|---|---|"]
    for cls in (DELIVERED, NULL_DOSE, INAPPLICABLE, PENDING):
        L.append(f"| `{cls}` | {c['dose_class_counts'][cls]} |")
    L.append("")
    L.append(f"- **Recorder (section 3.1):** {r['calls_finished']} calls, {r['parsed']} parsed, "
             f"**{r['failed']} `rung4_recorder_failed`** (rate {_pct(r['failure_rate'])}, "
             f"Wilson95 {_ci(r['failure_rate_wilson'])}); {r['ceiling_bound_failures']} of the "
             f"failures stopped exactly at the per-call ceiling; {r['coupled']} coupled; "
             f"${r['cost_usd_total']:.6f} and {r['latency_s_total_derived']}s total.")
    L.append(f"- **ITT (pre-registered):** p_union(R3) "
             f"{itt.get(G.CONTROL, {}).get('satisfied')}/{itt.get(G.CONTROL, {}).get('n_eval')}; "
             f"p_union(R4) {itt.get(G.TREATMENT, {}).get('satisfied')}/"
             f"{itt.get(G.TREATMENT, {}).get('n_eval')}.")
    L.append(f"- **OBSERVED, non-gating (`delivered` subset, draws {dl['denominator_draws']}):** "
             f"R4 {dl[G.TREATMENT]['k']}/{dl[G.TREATMENT]['n']}.")
    L.append(f"- **OBSERVED, non-gating (`null_dose` subset, draws {nl['denominator_draws']}):** "
             f"R4 {nl[G.TREATMENT]['k']}/{nl[G.TREATMENT]['n']} — same handed block as control "
             f"(the stochasticity contrast; R3/R4 agree on "
             f"{c['null_dose_contrast']['agree']}/{c['null_dose_contrast']['n']}).")
    L.append(f"- **H-1 handicap (arithmetic, not a verdict):** the record's content can be "
             f"responsible for at most the delivered share "
             f"{_pct(h['dose_attributable_share'])} of the ITT denominator (not a hard ceiling: "
             f"{h['null_dose_treatment_satisfactions']} null-dose draw(s) already satisfied the bar "
             f"by stochasticity); the gate's floor is {h['h1_union_floor']}.")
    return "\n".join(L) + "\n"


# ---------------------------------------------------------------- self-test

def selftest():
    """Fixtures only: build a synthetic store in /tmp, classify it, and prove the read stayed read."""
    import shutil
    import tempfile

    props = G.properties()
    target = G.CONV_PROPERTY
    other = [p for p in props if p != target][0]
    root = tempfile.mkdtemp(prefix="exp013-dose-selftest-")
    exp = os.path.join(root, "EXP-013")
    os.makedirs(os.path.join(exp, "trajectories"))
    os.makedirs(os.path.join(exp, "counters"))
    ledger = os.path.join(exp, "spend_ledger.jsonl")
    checks = []

    def write_traj(draw, arm, vec, state, mode, handed=None, cost=0.007):
        path = os.path.join(exp, "trajectories",
                            f"draw{draw:02d}-{arm}-J-01-attempt-2-mimo-v2.5.json")
        with open(path, "w") as fh:
            json.dump({"draw": draw, "arm": arm, "record_013": {
                "recorded_vector": vec, "checker_state": state, "failure_mode": mode,
                "cost_usd": cost, "conversion": int(state == "PASS")}}, fh)
        if handed is not None:
            obj = _read_json(path)
            obj["handed_record"] = handed
            with open(path, "w") as fh:
                json.dump(obj, fh)

    base_t = {p: (p != target) for p in props}                 # cold fails ONLY the target
    pass_all = {p: True for p in props}
    regress = dict(pass_all)
    regress[other] = False                                     # a regression on a passing property

    def hr(form, payload):
        return {"form": form, "payload_chars": payload, "task": "J-01"}

    # draw 1 — NULL DOSE: recorder failed at the ceiling, R4 handed the control's own block, and the
    #          two arms disagree anyway (the stochasticity contrast).
    write_traj(1, G.COLD_ARM, base_t, "FAIL", "PROPERTY", cost=0.002)
    write_traj(1, G.CONTROL, pass_all, "PASS", None, hr("R3", 341))
    write_traj(1, G.TREATMENT, regress, "FAIL", "PROPERTY", hr("R3", 341))
    # draw 2 — DELIVERED: recorder parsed and coupled, R4 handed the 639-char rung-4 block.
    write_traj(2, G.COLD_ARM, base_t, "FAIL", "PROPERTY", cost=0.002)
    write_traj(2, G.CONTROL, base_t, "FAIL", "PROPERTY", hr("R3", 341))
    write_traj(2, G.TREATMENT, pass_all, "PASS", None, hr("R4", 639))
    # draw 3 — INAPPLICABLE: the cold baseline never reached the property level.
    write_traj(3, G.COLD_ARM, {p: False for p in props}, "FAIL", "COLLECTION", cost=0.002)
    write_traj(3, G.CONTROL, pass_all, "PASS", None, None)
    # draw 4 — PENDING: the treatment arm has not run yet.
    write_traj(4, G.COLD_ARM, base_t, "FAIL", "PROPERTY", cost=0.002)
    write_traj(4, G.CONTROL, base_t, "FAIL", "PROPERTY", hr("R3", 341))
    # draw 5 — NULL DOSE whose treatment arm nevertheless satisfies the bar: the fixture that
    #          proves the delivered share is disclosure, NOT a hard ceiling.
    write_traj(5, G.COLD_ARM, base_t, "FAIL", "PROPERTY", cost=0.002)
    write_traj(5, G.CONTROL, base_t, "FAIL", "PROPERTY", hr("R3", 341))
    write_traj(5, G.TREATMENT, pass_all, "PASS", None, hr("R3", 341))

    with open(ledger, "w") as fh:
        fh.write(json.dumps({"arm": "recorder", "event": "recorder_started", "draw": 1,
                             "attempt": 1, "at": "2026-09-14T01:00:00+00:00"}) + "\n")
        fh.write(json.dumps({"arm": "recorder", "event": "recorder_finished", "draw": 1,
                             "attempt": 1, "at": "2026-09-14T01:02:21+00:00",
                             "parsed": False, "dose": "uncoupled", "completion_tokens": [4000],
                             "max_tokens": 4000, "cost_usd": 0.001374}) + "\n")
        fh.write(json.dumps({"arm": "recorder", "event": "recorder_started", "draw": 2,
                             "attempt": 1, "at": "2026-09-14T02:00:00+00:00"}) + "\n")
        fh.write(json.dumps({"arm": "recorder", "event": "recorder_finished", "draw": 2,
                             "attempt": 1, "at": "2026-09-14T02:01:12+00:00",
                             "parsed": True, "dose": "coupled", "completion_tokens": [3623],
                             "max_tokens": 4000, "cost_usd": 0.001092}) + "\n")
        fh.write(json.dumps({"arm": "recorder", "event": "recorder_finished", "draw": 3,
                             "attempt": 1, "at": "2026-09-14T02:02:00+00:00",
                             "parsed": True, "dose": "uncoupled", "completion_tokens": [3546],
                             "max_tokens": 4000, "cost_usd": 0.001511}) + "\n")
        fh.write(json.dumps({"arm": "recorder", "event": "recorder_started", "draw": 5,
                             "attempt": 1, "at": "2026-09-14T02:10:00+00:00"}) + "\n")
        fh.write(json.dumps({"arm": "recorder", "event": "recorder_finished", "draw": 5,
                             "attempt": 1, "at": "2026-09-14T02:12:30+00:00",
                             "parsed": False, "dose": "uncoupled", "completion_tokens": [4000],
                             "max_tokens": 4000, "cost_usd": 0.001355}) + "\n")

    before = store_fingerprint(exp)
    c = census(exp, ledger)
    after = store_fingerprint(exp)

    pd = {d["draw"]: d for d in c["per_draw"]}
    checks.append(("draw 1 (recorder failed, R4 handed the R3 block) classifies as null_dose",
                   pd["1"]["dose_class"] == NULL_DOSE and pd["1"]["r4_handed_form"] == "R3"
                   and pd["1"]["r3_payload_chars"] == pd["1"]["r4_payload_chars"] == 341))
    checks.append(("draw 2 (recorder parsed and coupled) classifies as delivered",
                   pd["2"]["dose_class"] == DELIVERED and pd["2"]["r4_handed_form"] == "R4"
                   and pd["2"]["r4_payload_chars"] > pd["2"]["r3_payload_chars"]))
    checks.append(("draw 3 (no property-level cold failure) classifies as inapplicable, "
                   "not as a null dose",
                   pd["3"]["dose_class"] == INAPPLICABLE and not pd["3"]["r3_got_record"]))
    checks.append(("draw 4 (treatment arm absent) classifies as pending",
                   pd["4"]["dose_class"] == PENDING))
    checks.append(("draw 5 (null dose whose treatment arm still satisfies) classifies as null_dose",
                   pd["5"]["dose_class"] == NULL_DOSE and pd["5"]["r4_handed_form"] == "R3"))
    checks.append(("the class counts are exact",
                   c["dose_class_counts"] == {DELIVERED: 1, NULL_DOSE: 2, INAPPLICABLE: 1,
                                              PENDING: 1}))
    checks.append(("the recorder's failures are counted with their ceiling hits and a derived latency",
                   c["recorder"]["calls_finished"] == 4 and c["recorder"]["failed"] == 2
                   and c["recorder"]["ceiling_bound_failures"] == 2
                   and c["recorder"]["coupled"] == 1
                   and pd["1"]["recorder_latency_s_derived"] == 141.0))
    dl = c["endpoints"]["delivered_subset_OBSERVED_NON_GATING"]
    nl = c["endpoints"]["null_dose_subset_OBSERVED_NON_GATING"]
    itt = c["endpoints"]["itt"]
    checks.append(("the delivered subset is draw 2 alone and R4 satisfies it there",
                   dl["denominator_draws"] == ["2"] and dl[G.TREATMENT]["k"] == 1
                   and dl[G.TREATMENT]["n"] == 1))
    checks.append(("the null-dose subset is draws 1 and 5 (same handed block as control, so the "
                   "contrast is stochasticity, not the record): R3 1/2, R4 1/2, agreement 0/2",
                   nl["denominator_draws"] == ["1", "5"] and nl[G.CONTROL]["k"] == 1
                   and nl[G.TREATMENT]["k"] == 1 and c["null_dose_contrast"]["agree"] == 0))
    checks.append(("the delivered share is disclosure, NOT a hard ceiling: the ITT rate (2/3) "
                   "exceeds it (1/3) because a null-dose draw satisfied the bar by stochasticity",
                   itt[G.TREATMENT]["satisfied"] == 2 and itt[G.TREATMENT]["n_eval"] == 3
                   and abs(itt[G.TREATMENT]["p"] - 2 / 3) < 1e-9
                   and abs(c["handicap"]["dose_attributable_share"] - 1 / 3) < 1e-9
                   and c["handicap"]["hard_ceiling"] is False
                   and c["handicap"]["null_dose_treatment_satisfactions"] == 1))
    checks.append(("the delivered share is compared against the frozen gate's own floor, by name",
                   c["handicap"]["h1_union_floor"] == G.UNION_FLOOR
                   and c["handicap"]["delivered_share_meets_h1_floor"] is True))
    checks.append(("the census wrote nothing to the store (fingerprints byte-identical)",
                   before == after))
    checks.append(("the frozen gate module is not mutated (HOT_ARMS restored)",
                   G.HOT_ARMS == (G.FIELD, G.CONTROL, G.TREATMENT)))

    print(render_text(c))
    print()
    ok = True
    for label, passed in checks:
        print(f"  [{'PASS' if passed else 'FAIL'}] {label}")
        ok = ok and passed
    shutil.rmtree(root, ignore_errors=True)
    print("SELFTEST: " + ("OK — the dose classes, the subset denominators, the handicap and the "
                          "read-only property are all proven on fixtures" if ok else "PROBLEMS"))
    return 0 if ok else 1


# ---------------------------------------------------------------- main

def main() -> int:
    ap = argparse.ArgumentParser(description="EXP-013 delivered-dose census (read-only, $0.00)")
    ap.add_argument("--exp", default=EXP, help="EXP-013 dir (default: the live one)")
    ap.add_argument("--ledger", default=None, help="ledger path (default: <exp>/spend_ledger.jsonl)")
    ap.add_argument("--json", dest="json_out", default=None, help="write the census as JSON")
    ap.add_argument("--markdown", dest="md_out", default=None, help="write a results.md fragment")
    ap.add_argument("--selftest", action="store_true", help="synthetic fixtures, $0.00")
    args = ap.parse_args()

    if args.selftest:
        return selftest()

    exp_dir = args.exp
    ledger = args.ledger or os.path.join(exp_dir, "spend_ledger.jsonl")
    if not os.path.isdir(exp_dir) or not os.path.exists(ledger):
        print(f"FATAL: unreadable source (exp={exp_dir}, ledger={ledger})", file=sys.stderr)
        return 3

    before = store_fingerprint(exp_dir)
    c = census(exp_dir, ledger)
    after = store_fingerprint(exp_dir)
    # A live arm landing mid-census legitimately changes the store; that is reported, never hidden.
    changed = ({"ledger": before["ledger"] != after["ledger"]} if before["ledger"] != after["ledger"]
               else {})
    for sub in ("trajectories", "counters"):
        diff = sorted(set(before[sub]) ^ set(after[sub])) + \
            sorted(k for k in set(before[sub]) & set(after[sub]) if before[sub][k] != after[sub][k])
        if diff:
            changed[sub] = diff
    c["store_unchanged_during_census"] = not changed
    c["store_changes_during_census"] = changed
    print(render_text(c))
    if changed:
        print(f"\nNOTE: the store changed while this census ran (a live arm landing, not a write by "
              f"this instrument): {changed}")
    else:
        print("\nREAD-ONLY CONFIRMED: the store's ledger hash and file inventory are identical "
              "before and after this census.")
    if args.json_out:
        with open(args.json_out, "w") as fh:
            json.dump(c, fh, indent=1, sort_keys=True)
            fh.write("\n")
        print(f"wrote {args.json_out}")
    if args.md_out:
        with open(args.md_out, "w") as fh:
            fh.write(render_markdown(c))
        print(f"wrote {args.md_out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
